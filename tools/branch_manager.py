"""AnthroForge branch comparison and portable build window."""

import json
import sys
from pathlib import Path

from branch_builds import MAIN
from PySide6.QtCore import QProcess, Qt, QTimer
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

TOOLS = Path(__file__).resolve().parent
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
        self.data = []
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh)
        self.status = label("Reading branches…", "muted")
        self.setCentralWidget(self.layout_window())
        self.connect_jobs()
        self.timer = QTimer(self, interval=60_000)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        QTimer.singleShot(0, self.refresh)

    def layout_window(self):
        self.branches = tree(["Branch", "Source", "Missing"], 0)
        self.branches.currentItemChanged.connect(self.selection_changed)
        split = QSplitter(Qt.Orientation.Horizontal)
        split.addWidget(panel(label("Recent branches · 21 days", "section"), self.branches))
        split.addWidget(self.details())
        split.setSizes([420, 660])
        heading = row(label("Branch builds", "title"), None, self.refresh_button)
        window = panel(heading, split, self.footer())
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
        self.quick = QPushButton("Quick build")
        self.quick.setObjectName("primary")
        self.full = QPushButton("Full build")
        self.quick.setToolTip("Incremental portable build. No tests.")
        self.full.setToolTip("Clean build, CTest, pytest, and packaged desktop qualification.")
        self.quick.clicked.connect(lambda: self.build("quick"))
        self.full.clicked.connect(lambda: self.build("full"))
        self.quick.setEnabled(False)
        self.full.setEnabled(False)
        return row(self.status, None, self.full, self.quick)

    def connect_jobs(self):
        self.fetch = process(self)
        self.worker = process(self, combined=True)
        self.fetch.finished.connect(self.refreshed)
        self.fetch.errorOccurred.connect(lambda _: self.status.setText(self.fetch.errorString()))
        self.worker.readyReadStandardOutput.connect(self.read_log)
        self.worker.finished.connect(self.built)
        self.worker.errorOccurred.connect(self.build_error)

    def refresh(self):
        if self.fetch.state() != QProcess.ProcessState.NotRunning or self.busy():
            return
        self.status.setText("Fetching branch tips…")
        start(self.fetch, "list")

    def busy(self):
        return self.worker.state() != QProcess.ProcessState.NotRunning

    def refreshed(self, code, _status):
        if code:
            error = bytes(self.fetch.readAllStandardError()).decode(errors="replace")
            self.status.setText("Refresh failed. See Build log.")
            self.log.appendPlainText(error)
            return
        info = json.loads(bytes(self.fetch.readAllStandardOutput()))
        prior = self.selected()
        self.data = info["branches"]
        self.fill_branches(prior["ref"] if prior else MAIN)
        missing = {c[0] for b in self.data for c in b["commits"]}
        self.status.setText(f"origin/main {info['main'][:8]}   ·   {len(missing)} missing commits")

    def fill_branches(self, ref):
        self.branches.clear()
        chosen = None
        for branch in self.data:
            values = [branch["name"], branch["scope"], str(branch["ahead"])]
            item = QTreeWidgetItem(self.branches, values)
            item.setData(0, Qt.ItemDataRole.UserRole, branch)
            if branch["ref"] == ref:
                chosen = item
        self.branches.setCurrentItem(chosen or self.branches.topLevelItem(0))

    def selected(self):
        item = self.branches.currentItem()
        return item.data(0, Qt.ItemDataRole.UserRole) if item else None

    def selection_changed(self):
        branch = self.selected()
        if not branch:
            return
        overview = branch["ref"] == MAIN
        self.selection.setText("Commits missing from origin/main" if overview else branch["name"])
        counts = f"{branch['ahead']} ahead   ·   {branch['behind']} behind origin/main"
        self.tip.setText(f"Build {branch['sha'][:12]}   ·   {counts}")
        self.show_commits(self.data if overview else [branch])
        self.quick.setEnabled(not self.busy())
        self.full.setEnabled(not self.busy())

    def show_commits(self, branches):
        self.commits.clear()
        commits = grouped_commits(branches)
        for sha, (subject, date, names) in commits.items():
            item = QTreeWidgetItem(
                self.commits, [sha[:8], subject, ", ".join(dict.fromkeys(names))]
            )
            item.setToolTip(0, sha + " · " + date)
            item.setToolTip(1, subject)
        self.empty.setText("All listed commits are included in origin/main.")
        self.empty.setVisible(not commits)
        self.commits.setVisible(bool(commits))

    def build(self, mode):
        branch = self.selected()
        if not branch or self.busy():
            return
        self.log.clear()
        self.tabs.setCurrentIndex(1)
        self.quick.setEnabled(False)
        self.full.setEnabled(False)
        self.status.setText(f"{mode.title()} build · {branch['name']} · {branch['sha'][:8]}")
        start(self.worker, mode, branch["ref"], branch["sha"])

    def read_log(self):
        data = bytes(self.worker.readAllStandardOutput()).decode("utf-8", errors="replace")
        cursor = self.log.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        cursor.insertText(data.replace("\r\n", "\n"))
        self.log.setTextCursor(cursor)

    def built(self, code, _status):
        self.read_log()
        self.status.setText(
            "Portable installed." if code == 0 else f"Build failed (exit {code}). See Build log."
        )
        self.selection_changed()

    def build_error(self, _error):
        self.log.appendPlainText(self.worker.errorString())
        self.status.setText("Could not run the build. See Build log.")
        self.selection_changed()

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
