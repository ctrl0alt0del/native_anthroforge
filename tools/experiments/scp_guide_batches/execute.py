"""Entry point inside the isolated packaged AVBD interpreter."""

import json
import os
import sys
from pathlib import Path

runtime, folder, out = map(Path, sys.argv[1:])
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src/anthroforge"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(runtime))


def main():
    from avbd_runtime import worker

    settings = json.loads((folder / "study.json").read_text())
    if "edges" in settings:
        from fill import compare

        worker.module("skin_experiment").configure(folder / "frame.bin")
        os.environ["AF_REPLAY_BEND_MULTIPLIER"] = str(settings["bending_multiplier"])
        compare(folder, out, settings)
    else:
        from follow import replay

        replay(runtime, folder, out, settings["waves"])


if __name__ == "__main__":
    main()
