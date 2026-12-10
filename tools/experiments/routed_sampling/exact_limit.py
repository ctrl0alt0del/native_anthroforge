"""Regression for the former exact-consumer failure, using actual shared API bindings."""

import json

import scene

from anthroforge.application.session import Session


def check(session):
    objects = scene.create(session)
    tissue = session.command("tissue.create", source=objects["exact"], preset="CUSTOM")
    session.wait()
    child = scene.static_tissue(session)
    goal, _ = scene.goal(session, child, tissue, "TISSUE_BASE")
    scene.move(session, objects["supports"][-1], [0, 0, 0])
    after = session.document.object(child)
    assert after.intrinsic_result.status == "ready", after.intrinsic_result.error
    assert goal in after.constraints
    return dict(binding_preserved=True, source_errors=session.scheduler.errors)


def main():
    session = Session()
    try:
        print(json.dumps(check(session), indent=2))
    finally:
        session.close()


if __name__ == "__main__":
    main()
