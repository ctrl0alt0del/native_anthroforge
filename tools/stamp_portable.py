"""Apply the published release version to the staged runtime and executable."""

import re
import sys
from pathlib import Path

from release_evidence import version_number


def replace_value(path, pattern, value):
    data = path.read_text("utf-8")
    updated, count = re.subn(pattern, lambda m: m[1] + value, data, flags=re.MULTILINE)
    if count != 1:
        raise ValueError(f"Expected one version field matching {pattern} in {path}")
    path.write_text(updated, encoding="utf-8")


def stamp(stage, version):
    version_number(version)
    replace_value(
        stage / "anthroforge/__init__.py", r"^(__version__\s*=\s*)[^\r\n]+$", repr(version)
    )
    for field in ("product-version", "file-version"):
        replace_value(stage / "pysidedeploy.spec", rf"(--{field}=)\S+", version)


if __name__ == "__main__":
    stamp(Path(sys.argv[1]), sys.argv[2])
