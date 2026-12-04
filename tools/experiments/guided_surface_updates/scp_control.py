"""Repeat the same SCP edit with the built-in profiler disabled."""
# ruff: noqa: E402 -- isolated runtime selection precedes app imports.

import shutil

from environment import OUTPUT, configure, wait_ready

configure()
import scp_observation as observation
from scp_profile import edit, reference

from anthroforge.application.session import Session


def main():
    observation.ROOT = OUTPUT / "scp-control"
    observation.install()
    path = observation.ROOT / "inventory-copy.anthroforge"
    shutil.copyfile(OUTPUT / "synthetic-muscles.anthroforge", path)
    session = Session("SCP update timing control")
    try:
        session.command("open", path=str(path))
        wait_ready(session)
        value = session.command("property.get", reference=reference(session, "Sternum"))["value"]
        edit(session, "01-sternum-unprofiled-with-muscles", "Sternum", value * 1.005, profile=False)
    finally:
        session.close()


if __name__ == "__main__":
    main()
