"""Exercise downstream construction and the real six-stage prefix in a private project."""
import argparse
from pathlib import Path
from time import perf_counter

import studio_latissimus
from qualify_studio import CASES, accept, adopt, fixture, prepare

from anthroforge.application import guide_attachment_audit, guide_layers, guide_move_candidate
from anthroforge.application.candidate_evaluation import EvaluationContext
from anthroforge.application.studio import audit, support, transaction
from anthroforge.native.mesh import NativeCancellation


def settle(session, cancel):
    doc = session.document
    context = EvaluationContext(session.engine, doc, session.resources.snapshot(), session.preferences.value,
                                cancel, session.profiler, doc)
    start = perf_counter()
    guide_move_candidate.settle(context)
    rows = context.document.guiding_surface.layers
    print("settled", perf_counter()-start, [(row.kind, row.count) for row in rows])
    assert guide_layers.current(context.document, context.resources, rows[-1].id)
    assert len([r for r in rows if r.enclosure]) == 6
    return context


def inspect(session, key, cancel):
    doc = session.document
    rows = doc.guiding_surface.layers
    source = doc.object(doc.object(key).source)
    i = doc.guiding_surface.index(source.support_layer)
    base = next(r for r in reversed(rows[:i+1]) if r.enclosure)
    request = support.capture(session, base, cancel.handle)
    for row in rows[doc.guiding_surface.index(base.id):i+2]:
        mesh = session.assets[row.stage.asset].mesh
        audit = guide_attachment_audit.run(request, mesh)
        print(row.kind, [(k,r['strict_valid'], r.get('outside'), r.get('crossings')) for k,r in audit.items()])


def check(session, case, key, cancel):
    stage = transaction.Candidate(session.engine, session.document, session.resources)
    source = session.document.object(session.document.object(key).source)
    audit.publish_guide(stage, source.support_layer, cancel)
    session.resources.skin.update(stage.resources.skin)
    session.assets.update(stage.assets)
    session.replace_document(guiding_surface=stage.document.guiding_surface)
    inspect(session, key, cancel)
    context = settle(session, cancel)
    session.resources.skin.update(context.resources.skin)
    session.assets.update(context.assets)
    session.replace_document(guiding_surface=context.document.guiding_surface)


def place_case(session, root, case, cancel, index, resume):
    path = Path("build")/(case+"-checkpoint.anthroforgex")
    if resume and index == 0:
        adopt(session, path)
        return next(o.id for o in session.document.objects if o.name == case)
    draft, _ = prepare(session, root, case, cancel)
    corrections = studio_latissimus.remap if index and case == "latissimus" else None
    key = accept(session, draft, corrections)
    if index:
        path = path.with_name("combined-"+path.name)
    session.command("save", path=str(path.resolve()), blocked_policy="wait")
    return key


def run(root, cases, resume):
    with fixture(root) as session:
        cancel = NativeCancellation(session.engine)
        for index, case in enumerate(cases):
            key = place_case(session, root, case, cancel, index, resume)
            check(session, case, key, cancel)
            if case == "serratus":
                output = Path("build/rebuilt-g2.anthroforgex").resolve()
                session.command("save", path=str(output), blocked_policy="wait")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('cases', nargs='+', choices=CASES)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    run(args.root, args.cases, args.resume)
