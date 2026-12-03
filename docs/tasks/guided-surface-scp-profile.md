# End-to-end SCP update experiment

Status: execution authorized 3 December 2026; first measurements underway.

The previous study isolated VCP validation and did not establish progress on the user's 150+ second SCP update. This experiment measures a real SCP edit from the supplied accepted skeletal guide through application reevaluation and acceptance. Original inventory and installed binaries remain unchanged. Source: `tools/experiments/guided_surface_updates/scp_profile.py` and `scp_observation.py`; outputs under `E:/development/anthroforge/build/guided-surface-update-study/scp-end-to-end/`.

The supplied project has 58 physical SCP instances and an accepted root guide, but no retained AVBD reconstruction checkpoints. Test a 0.5% local-X Sternum scale edit, its reversal in the same session, and a late-stage Little_Toe edit. Retain worker output instead of deleting temporary directories, use existing stage/process receipts plus the built-in app profiler, and record command-to-idle wall time with all guide layers checked. Do not sum nested profiler spans as independent wall costs.

Next: execute the skeletal sequence, inspect invocation counts and stage timings, then measure propagation on the saved synthetic-muscle fixture if the same edit produces an accepted root guide. Identify cold versus warm checkpoint reuse and investigate the actual dominant work before choosing an optimization. No production optimization is authorized by this profiling experiment.
