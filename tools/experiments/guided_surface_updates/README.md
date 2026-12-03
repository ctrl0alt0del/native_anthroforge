# Guided-surface validation study

Isolated step-1 experiment, not an application backend. Read the [results and integration limits](../../../docs/tasks/guided-surface-validation-step1-results.md) before using the timings.

## Environment

Run from the repository root with the existing Python 3.12 environment. The harness defaults to the user's 0.4.5 inventory and shipped runtime paths in `environment.py`. It temporarily selects that native library/runtime **inside its own process**. Python dependencies used here are the app dependencies plus NumPy, matplotlib and psutil. The native prototype requires the installed Visual Studio 2019 x64 Build Tools. `build_resident.py` extracts the bundled runtime source archive into the study output before compiling; it does not modify the runtime installation.

Choose a fresh output directory for each complete run. The output contains private copies of the inventory, large authored projects, frozen numerical inputs, compiler outputs and extracted dependencies. Keep it outside Git. `replay.py` deliberately refuses colliding audit directories, so an accidental rerun cannot silently replace the original capture series. A fresh output directory is also required for the worker-kill probe, whose completion marker must not be left over from an earlier run.

```powershell
$env:AF_GUIDE_STUDY_OUTPUT = 'E:/development/anthroforge/build/guided-surface-update-study-new'
$studyPython = 'E:/development/anthroforge/.venv/Scripts/python.exe'
& $studyPython tools/experiments/guided_surface_updates/inventory.py
& $studyPython tools/experiments/guided_surface_updates/fixture.py
& $studyPython tools/experiments/guided_surface_updates/inspect_fixture.py
& $studyPython tools/experiments/guided_surface_updates/replay.py
& $studyPython tools/experiments/guided_surface_updates/build_resident.py
& $studyPython tools/experiments/guided_surface_updates/benchmark.py
& $studyPython tools/experiments/guided_surface_updates/verify.py
& $studyPython tools/experiments/guided_surface_updates/adversarial.py
& $studyPython tools/experiments/guided_surface_updates/lifecycle.py
& $studyPython tools/experiments/guided_surface_updates/report.py
```

Run the performance benchmark without simultaneous geometry, compiler or lifecycle workloads. Inspect `synthetic-fixture.png` and the saved project's current layers before interpreting the benchmark. The scripts stop on failed authoring or reference mismatch. All native experiment modes use CPU checks; CUDA grid execution is intentionally unsupported by this executable.

## Evidence

| Output | Meaning |
| --- | --- |
| `manifest.json` | Input/runtime hashes, source revision, inventory counts |
| `synthetic-muscles.anthroforge`, `fixture.json` | Saved authored fixture and its construction specifications |
| `geometry-counts.json`, `synthetic-fixture.png` | Mesh sizes and inspectable geometry overlay |
| `captures/replay-*`, `replay.json` | Real app edits, complete full-audit inputs, receipts and timing boundaries |
| `resident-inputs/`, `resident-list.txt` | Content-addressed frozen source preparation; experimental provenance only |
| `resident-build.json`, `resident-audit.exe` | Standalone native compiler arguments and binary fingerprint |
| `benchmarks/query/round-*/results.json` | Three rounds of process, jobs, full, prepared and incremental measurements |
| `differential.json` | Comparison count and mismatches for those rounds |
| `holdout/results.json` | Invalid/recovery, topology, policy and membership cases |
| `lifecycle/results.json` | Separate memory, termination/restart and independent-worker evidence |
| `summary.json` | Aggregated app/audit categories and final experiment-source hashes |

The shipped auditor serves as the oracle. `verify.py` compares all acceptance-related receipt fields; timing and historical `candidate_pairs` work counts are excluded and documented in the results. No prototype output is installed into application resources. Only numerical validity advances its private accepted cache; production publication acknowledgement is not implemented.

## Remaining qualification

The experiment does not certify arbitrary meshes, large projects, application cancellation/publication, undo/redo, zero-tissue dispatch, stale provenance, GUI latency or packaging. The `support-count` epoch is specific to this sequential fixture and must be replaced by actual document/layer/revision identity before integration. Source blobs are trusted immutable experiment artifacts; a service must enforce owned-buffer identity and reject stale descriptors. Consult the results document for the concrete integration sequence.
