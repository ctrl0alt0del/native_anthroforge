"""Resume the accepted tissue barrier at a fixed physical cursor, then audit each step."""
import os
import shutil
import subprocess

import numpy as np

from . import worker


def restore(run, settings, output):
    run.tissue = {}
    for record in settings.get("displacements", ()):
        slot = record["physical"]
        if not 0 < slot <= len(run.rows) or not record["members"]:
            raise ValueError("Displacement requires the matching accepted skeletal prefix.")
        if not record["instance"].isalnum() or not record["support"].isalnum():
            raise ValueError("Invalid displacement instance.")
        path = output.parent / ("pass-" + record["instance"])
        run.tissue.setdefault(slot, []).append((path, record))
        if slot == len(run.rows):
            apply(run, path, record)


def apply(run, path, record):
    parent = run.stages.parent
    if record.get("fill"):
        from .fill_restart import apply_fill
        return apply_fill(parent, path)
    source = path / "positions.bin"
    if source.stat().st_size != (parent / "validated/latest.bin").stat().st_size:
        raise ValueError("Displacement checkpoint changed vertex indexing.")
    if not np.isfinite(np.fromfile(source, "<f8")).all():
        raise ValueError("Invalid tissue displacement.")
    for target in ("validated/latest.bin", "solve/relaxation/latest.bin"):
        shutil.copyfile(source, parent / target)
    run.stages.obstacles.extend(proxies(path, record))


def proxies(path, record):
    if record.get("fill"):
        return
    reader = worker.module("capture_clavicle_l3").read_input
    for i in range(len(record["members"])):
        obstacle, = reader(path / f"obstacle{i}.bin")
        yield obstacle


def inserted(run, slot):
    for path, record in getattr(run, "tissue", {}).get(slot, ()):
        yield from proxies(path, record)


def audit(run):
    if not getattr(run, "tissue", None):
        return
    shell = run.stages.parent
    entries = [(p, r, i) for group in run.tissue.values() for p, r in group if not r.get("fill")
               for i in range(len(r["members"]))]
    if not entries:
        return
    folder = run.root / f"check-{len(run.rows)}"
    folder.mkdir()
    prepare(folder, run, shell, entries)
    execute(folder, entries)


def prepare(folder, run, shell, entries):
    for name in ("latest.bin", "faces.bin"):
        os.link(shell / "validated" / name, folder / name)
    path, record, _ = entries[0]
    frame = np.fromfile(run.stages.frame, "<f8")
    np.append(frame, record["clearance"]).astype("<f8").tofile(folder / "frame.bin")
    os.link(path / "tissue0.bin", folder / "muscle.bin")
    os.link(path / "base0.bin", folder / "base.bin")
    lines = [str(shell / "input.bin")] * 2
    for j, (p, _, i) in enumerate(entries[1:], 1):
        lines.extend((str(j), str(p / f"tissue{i}.bin")))
    (folder / "audit-list.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def execute(folder, entries):
    exe = worker.module("bone_group_audit").GEOMETRY
    subprocess.run([exe, "batch-audit", folder], check=True)
    issues = ("outside", "crossing_faces", "within_clearance_faces", "self",
        "degenerate_muscle_faces")
    if not worker.read(folder / "bones/audit.json")["valid"]:
        raise ValueError("Mixed enclosure failed skeletal validation.")
    for j, (_, record, i) in enumerate(entries):
        report = worker.read((folder / f"check-{j}" if j else folder) / "audit.json")
        failures = {key: report[key] for key in issues if report[key]}
        if failures:
            raise ValueError(f"Tissue {record['members'][i]} failed enclosure: {failures}")
