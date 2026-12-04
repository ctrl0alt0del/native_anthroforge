"""Measure a real SCP edit propagating through the saved 16-muscle fixture."""
# ruff: noqa: E402 -- isolated runtime selection precedes app imports.

import shutil

from environment import OUTPUT, configure, wait_ready

configure()
import scp_observation as observation
from scp_profile import edit, reference

from anthroforge.application.session import Session


def main():
    observation.ROOT = OUTPUT / "scp-with-tissues"
    observation.install(detailed=True)
    path = observation.ROOT / "fixture-copy.anthroforge"
    shutil.copyfile(OUTPUT / "synthetic-muscles.anthroforge", path)
    session = Session("SCP edit with dependent muscles")
    try:
        session.command("open", path=str(path))
        wait_ready(session)
        value = session.command("property.get", reference=reference(session, "Sternum"))["value"]
        edit(session, "01-sternum-with-muscles", "Sternum", value * 1.005)
    finally:
        session.close()


if __name__ == "__main__":
    main()
