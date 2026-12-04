"""AnthroForge branch comparison and portable build window."""

import json
import sys
from pathlib import Path

from branch_builds import MAIN
from PySide6.QtCore import QProcess, Qt, QTimer
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

TOOLS = Path(__file__).resolve().parent
PHASES = {
    "quick": ("checkout", "environment", "native", "attachments", "package", "archive", "install"),
    "native": ("checkout", "environment", "native", "install"),
}
PHASES["full"] = (*PHASES["quick"][:-1], "tests", "desktop", "install")
LABELS = dict(
    checkout="Checking out the selected commit",
    environment="Preparing dependencies",
    native="Building native targets",
    attachments="Building attachment libraries",
    package="Packaging the portable app",
    archive="Creating the source archive",
    tests="Running acceptance tests",
    desktop="Checking the packaged desktop",
    install="Installing build outputs",
)
STYLE = """
QWidget { background:#f6f7f9; color:#243243; font-family:'Segoe UI'; font-size:14px }
QLabel#title { font-size:25px; font-weight:650 }
QLabel#section { font-size:17px; font-weight:600 }
QLabel#muted { color:#526477 }
QTreeWidget, QPlainTextEdit, QTabWidget::pane { background:white; border:1px solid #cdd6dc }
QTreeWidget::item { padding:5px 2px }
QTreeWidget::item:selected { background:#c8e7e2; color:#123e3c }
QHeaderView::section { background:#eef2f4; color:#46596b; padding:6px; border:0 }
QPushButton { background:white; border:1px solid #abb9c2; border-radius:4px; padding:7px 15px }
QPushButton:hover { border-color:#23817a } QPushButton#primary { background:#116d68; color:white }
QPushButton:disabled { color:#879397; background:#e3e8ea }
QTabBar::tab { padding:7px 14px } QTabBar::tab:selected { color:#116d68; font-weight:600 }
"""


def label(text, name):
    value = QLabel(text)
    value.setObjectName(name)
    value.setTextFormat(Qt.TextFormat.PlainText)
    return value


def tree(headers, stretch):
    view = QTreeWidget()
    view.setColumnCount(len(headers))
    view.setHeaderLabels(headers)
    view.setRootIsDecorated(False)
    view.setUniformRowHeights(True)
    view.header().setStretchLastSection(False)
    for column in range(len(headers)):
        size = QHeaderView.ResizeMode
        view.header().setSectionResizeMode(
            column, size.Stretch if column == stretch else size.ResizeToContents
        )
    return view


def panel(*widgets):
    pane = QWidget()
    layout = QVBoxLayout(pane)
    layout.setContentsMargins(0, 0, 0, 0)
    for widget in widgets:
        layout.addWidget(widget)
    return pane


def row(*widgets):
    pane = QWidget()
    layout = QHBoxLayout(pane)
    layout.setContentsMargins(0, 0, 0, 0)
    for widget in widgets:
        layout.addStretch() if widget is None else layout.addWidget(widget)
    return pane


def process(parent, combined=False):
    job = QProcess(parent)
    python = (
        Path(sys.executable).with_name("python.exe") if sys.platform == "win32" else sys.executable
    )
    job.setProgram(str(python))
    job.setWorkingDirectory(str(TOOLS.parent))
    if combined:
        job.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
    return job


def start(job, *args):
    job.setArguments(["-X", "utf8", "-u", str(TOOLS / "branch_builds.py"), *args])
    job.start()


def grouped_commits(branches):
    commits = {}
    for branch in branches:
        for sha, date, subject in branch["commits"]:
            entry = commits.setdefault(sha, (subject, date, []))
            entry[2].append(branch["name"])
    return commits


class Manager(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AnthroForge · Branch builds")
        self.resize(1120, 625)
        self.target = None
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh)
        self.status = label("Reading branches…", "muted")
        self.setCentralWidget(self.layout_window())
        self.connect_jobs()
        self.timer = QTimer(self, interval=60_000)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        QTimer.singleShot(0, self.refresh)

    def heading(self):
        self.source = QComboBox()
        self.source.addItems(["Main (origin/main)", "Current branch"])
        self.source.setEnabled(False)
        self.source.currentIndexChanged.connect(self.source_changed)
        return row(
            label("Branch builds", "title"),
            None,
            QLabel("Build from"),
            self.source,
            self.refresh_button,
        )

    def layout_window(self):
        self.progress = QProgressBar()
        self.progress.hide()
        window = panel(self.heading(), self.details(), self.progress, self.footer())
        window.layout().setContentsMargins(18, 16, 18, 14)
        window.layout().setSpacing(14)
        window.layout().setStretch(1, 1)
        return window

    def details(self):
        self.selection = label("Commits missing from origin/main", "section")
        self.tip = label("", "muted")
        self.commits = tree(["Commit", "Subject", "Branch"], 1)
        self.empty = label("", "muted")
        self.empty.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.empty.setContentsMargins(12, 12, 12, 0)
        self.log = QPlainTextEdit(readOnly=True)
        self.log.document().setMaximumBlockCount(5000)
        self.tabs = QTabWidget()
        self.tabs.addTab(panel(self.empty, self.commits), "Commits")
        self.tabs.addTab(self.log, "Build log")
        return panel(self.selection, self.tip, self.tabs)

    def footer(self):
        self.quick = self.action("Quick build", "quick", "Incremental portable build. No tests.")
        self.quick.setObjectName("primary")
        self.full = self.action("Full build", "full", "Clean build with full RC qualification.")
        self.native = self.action(
            "Rebuild dev binaries", "native", "Clean rebuild of build/dev/bin."
        )
        return row(self.status, None, self.native, self.full, self.quick)

    def action(self, title, mode, tip):
        button = QPushButton(title)
        button.setToolTip(tip)
        button.clicked.connect(lambda: self.build(mode))
        button.setEnabled(False)
        return button

    def enable_builds(self, enabled):
        for button in (self.native, self.full, self.quick):
            button.setEnabled(enabled)

    def connect_jobs(self):
        self.fetch = process(self)
        self.worker = process(self, combined=True)
        self.fetch.finished.connect(self.refreshed)
        self.fetch.errorOccurred.connect(lambda _: self.refresh_failed(self.fetch.errorString()))
        self.worker.readyReadStandardOutput.connect(self.read_log)
        self.worker.finished.connect(self.built)
        self.worker.errorOccurred.connect(self.build_error)

    def refresh(self):
        if self.fetch.state() != QProcess.ProcessState.NotRunning or self.busy():
            return
        self.enable_builds(False)
        self.source.setEnabled(False)
        self.status.setText("Fetching main and recent commits…")
        start(self.fetch, "list")

    def busy(self):
        return self.worker.state() != QProcess.ProcessState.NotRunning

    def refreshed(self, code, _status):
        if code:
            error = bytes(self.fetch.readAllStandardError()).decode(errors="replace")
            self.refresh_failed(error)
            return
        self.display(json.loads(bytes(self.fetch.readAllStandardOutput())))

    def display(self, info):
        self.info = info
        branch = info["current"]
        hint = branch["name"] if branch else "This worktree has a detached HEAD."
        self.source.setItemData(1, hint, Qt.ItemDataRole.ToolTipRole)
        self.source.model().item(1).setEnabled(bool(branch))
        if not branch:
            self.source.setCurrentIndex(0)
        self.source.setEnabled(True)
        self.source_changed()

    def source_changed(self):
        info = self.info
        branch = info["current"] if self.source.currentIndex() else None
        name, sha = (branch["name"], branch["sha"]) if branch else ("origin/main", info["main"])
        ref = branch["ref"] if branch else MAIN
        self.target = (ref, sha, info["main"], info["version"]) if info["version"] else None
        self.comparison(branch, name)
        version = info["version"] or "No release tag"
        self.tip.setText(f"{name}   ·   {sha[:12]}   ·   {version}")
        count = self.commits.topLevelItemCount()
        noun = "commit" if count == 1 else "commits"
        self.status.setText(info.get("error", f"{count} missing {noun}"))
        self.enable_builds(bool(self.target))

    def comparison(self, branch, name):
        if branch:
            self.selection.setText(f"Commits on origin/main missing from {name}")
            rows = [dict(name="origin/main", commits=branch["missing"])]
            empty = "This branch contains every commit on origin/main."
        else:
            self.selection.setText("Commits missing from origin/main")
            rows = self.info["branches"]
            empty = "All recent branch commits are included in origin/main."
        self.show_commits(rows, empty)

    def refresh_failed(self, error):
        self.target = None
        self.enable_builds(False)
        self.source.setEnabled(False)
        self.status.setText("Refresh failed. See Build log.")
        self.log.appendPlainText(error)

    def show_commits(self, branches, empty):
        self.commits.clear()
        commits = grouped_commits(branches)
        for sha, (subject, date, names) in commits.items():
            item = QTreeWidgetItem(
                self.commits, [sha[:8], subject, ", ".join(dict.fromkeys(names))]
            )
            item.setToolTip(0, sha + " · " + date)
            item.setToolTip(1, subject)
        self.empty.setText(empty)
        self.empty.setVisible(not commits)
        self.commits.setVisible(bool(commits))

    def build(self, mode):
        if not self.target or self.busy():
            return
        self.log.clear()
        self.tabs.setCurrentIndex(1)
        self.enable_builds(False)
        self.source.setEnabled(False)
        self.mode = mode
        self.progress.setRange(0, len(PHASES[mode]))
        self.progress.setValue(0)
        self.progress.setFormat("Checking the build source…")
        self.progress.show()
        self.status.setText(f"{mode.title()} build · {self.target[3]} · {self.target[1][:8]}")
        start(self.worker, mode, *self.target)

    def read_log(self):
        while self.worker.canReadLine():
            line = bytes(self.worker.readLine()).decode("utf-8", errors="replace").rstrip("\r\n")
            phase = line.removeprefix("AF_PROGRESS ")
            phases = PHASES[self.mode]
            if line.startswith("AF_PROGRESS ") and phase in phases:
                position = phases.index(phase)
                self.progress.setValue(position)
                self.progress.setFormat(f"Stage {position + 1}/{len(phases)} · {LABELS[phase]}")
            else:
                self.log.appendPlainText(line)

    def built(self, code, _status):
        self.read_log()
        tail = bytes(self.worker.readAllStandardOutput()).decode("utf-8", errors="replace")
        if tail:
            self.log.appendPlainText(tail)
        success = "Dev binaries rebuilt." if self.mode == "native" else "Portable is installed."
        result = success if code == 0 else f"Build failed (exit {code}). See Build log."
        if code == 0:
            self.progress.setValue(self.progress.maximum())
        self.progress.setFormat(result)
        self.status.setText(result)
        self.source.setEnabled(True)
        self.enable_builds(bool(self.target))

    def build_error(self, _error):
        self.log.appendPlainText(self.worker.errorString())
        self.status.setText("Could not run the build. See Build log.")
        self.progress.setFormat("Build failed")
        self.source.setEnabled(not self.busy())
        self.enable_builds(bool(self.target) and not self.busy())

    def closeEvent(self, event):
        if self.busy():
            self.status.setText("A build is running. This window can be minimized.")
            event.ignore()
        else:
            self.timer.stop()
            self.fetch.kill()
            self.fetch.waitForFinished(1500)
            event.accept()


if __name__ == "__main__":
    application = QApplication(sys.argv)
    application.setStyleSheet(STYLE)
    window = Manager()
    window.show()
    sys.exit(application.exec())
