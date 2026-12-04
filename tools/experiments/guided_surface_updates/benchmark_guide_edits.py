"""Time normal edits in a running standalone app and report which layers publish."""

import argparse
import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from zipfile import ZipFile

CASES = (("Little_Toe", 1), ("Little_Toe", 10), ("Sternum", 1), ("Sternum", 5), ("Sternum", 10))


def command(app, operation, **arguments):
    app.stdin.write(json.dumps(dict(operation=operation, arguments=arguments)) + "\n")
    app.stdin.flush()
    line = app.stdout.readline()
    if not line:
        raise RuntimeError(f"Application exited during {operation}: {app.poll()}")
    return json.loads(line)


def value(app, operation, **arguments):
    response = command(app, operation, **arguments)
    if not response["ok"]:
        raise RuntimeError(response["error"])
    return response["result"]


def launch(args, log):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("ANTHROFORGE_", "PYTHON"))}
    env.update(ANTHROFORGE_ATTACHMENT_BACKEND=args.backend, QT_QPA_PLATFORM="offscreen",
               ANTHROFORGE_PREFERENCES_PATH=str(args.output / "preferences.json"))
    return subprocess.Popen([args.app, "--cli", "serve"], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=log, text=True, env=env, cwd=args.output)


def layer_state(app):
    return [{k: row[k] for k in ("number", "current", "state", "asset", "revision", "reason")}
            for row in value(app, "guide.inspect")["layers"]]


def publication(app, prior, started, timeout):
    while time.perf_counter() - started < timeout:
        root = layer_state(app)[0]
        if root != prior and (root["current"] or root["state"] == "failed"):
            return time.perf_counter() - started
        if root == prior and command(app, "wait", timeout=0)["ok"]:
            return time.perf_counter() - started if layer_state(app)[0] != prior else None
        time.sleep(0.025)
    return None


def recorded_jobs(app, before):
    prior = {j["id"] for j in before}
    fields = ("state", "label", "elapsed", "error")
    new = (j for j in value(app, "inspect")["jobs"] if j["id"] not in prior)
    return [{k: j[k] for k in fields} for j in new]


def timed(app, ref, target, timeout):
    before = value(app, "inspect")["jobs"]
    root = layer_state(app)[0]
    started = time.perf_counter()
    value(app, "property.set", reference=ref, value=target)
    root_seconds = publication(app, root, started, timeout)
    settled = command(app, "wait", timeout=max(0.01, timeout - (time.perf_counter() - started)))
    seconds = time.perf_counter() - started
    layers = layer_state(app)
    jobs = recorded_jobs(app, before)
    accepted = settled["ok"] and all(layer["current"] for layer in layers)
    accepted &= all(j["state"] == "succeeded" for j in jobs) and bool(jobs)
    return dict(seconds=seconds, root_seconds=root_seconds, settled=settled["ok"],
                accepted=accepted, layers=layers, jobs=jobs)


def trials(app, args, ref, bone, delta):
    start = value(app, "property.get", reference=ref)["value"]
    target = start + delta if bone == "Spine" else start * (1 + delta / 100)
    for trial in range(args.repeats + 1):
        for direction, position in (("forward", target), ("return", start)):
            row = timed(app, ref, position, args.timeout)
            row.update(bone=bone, change=delta, trial=trial, direction=direction,
                       backend=args.backend)
            with (args.output / "timings.jsonl").open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(row) + "\n")
            print(bone, delta, trial, direction, round(row["seconds"], 3),
                  row["accepted"], flush=True)
            if not row["settled"]:
                return


def run_case(args, project, bone, delta):
    with ZipFile(project) as archive:
        entities = json.loads(archive.read("manifest.json"))["document"]["entities"]
    entity = next(e for e in entities if e["name"] == bone)
    field = "position" if bone == "Spine" else "scale"
    ref = dict(target=entity["id"], path=["transform", field], component=0)
    with (args.output / "application.log").open("a") as log, launch(args, log) as app:
        try:
            value(app, "open", path=str(project))
            value(app, "wait", timeout=args.timeout)
            trials(app, args, ref, bone, delta)
        finally:
            app.stdin.close()
            app.wait(timeout=60)


def main(args):
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=False)
    project = args.output / "working.anthroforge"
    shutil.copyfile(args.project, project)
    cases = (("Spine", 0.01),) if args.root else CASES
    if args.case:
        cases = [(name, delta) for name, delta in cases if f"{name}:{delta}" in args.case]
    for bone, delta in cases:
        run_case(args, project, bone, delta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("app", "project", "output"):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    parser.add_argument("--backend", choices=("cpu", "cuda"), default="cuda")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument("--root", action="store_true")
    parser.add_argument("--case", action="append", help="Select a case such as Little_Toe:10")
    main(parser.parse_args())
