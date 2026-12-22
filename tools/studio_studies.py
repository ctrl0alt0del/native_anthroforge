"""Companion evidence for topology, rejection and fixed-support editing."""
import argparse
from dataclasses import replace
from pathlib import Path
from time import perf_counter

import numpy as np
from qualify_studio import fixture, options, prepare

from anthroforge.application import skin_topology_capture
from anthroforge.application.mesh_fit import checkpoint, placement, review
from anthroforge.application.studio import transaction
from anthroforge.core.skin_sources import Source
from anthroforge.native.mesh import NativeCancellation


def outlines(s, draft, cancel):
    for i in [1,2]:
        target = checkpoint.target(s,s.document.guiding_surface.layers[i].id)
        guide = checkpoint.surface(s.resources, target)
        for label in ['original','dock']:
            try:
                pose = draft.pose if label == 'original' else placement.dock(guide,draft.rig,draft.pose)
                trial = replace(draft,target=target,pose=pose)
                result = review.preview(s.document,s.resources,trial,cancel)
                preview = transaction.automatic(result)
                print(i,label,"one valid outline",preview.mesh.counts[0])
            except ValueError as e:
                print(i,label,str(e))


def run(s, draft, opts, step):
    start = perf_counter()
    s.command('studio.run',mesh=draft.id,options=opts,step=step)
    s.wait()
    elapsed = perf_counter()-start
    status = s.command('studio.status')
    print(step,round(elapsed,3),status['error'] or 'ready',status.get('p95'))
    if status['error'] or not status['published']:
        return None
    return s.studio.history[-1]


def compare(s,draft,cancel,opts):
    neutral = None
    for mode in ["Shared","Grouped","Separate"]:
        settings = dict(opts,directions=dict(opts['directions'],mode=mode))
        result = run(s,draft,settings,"customize")
        if not result:
            continue
        _, state, stage = result
        source = Source(state["key"], "TISSUE")
        flow = skin_topology_capture.tissue(s.engine,stage.document,stage.resources,source,cancel.handle)
        samples = flow.data.samples
        print(mode,len(samples),"FLOW samples",np.isfinite(samples).all())
        if neutral is not None:
            np.testing.assert_array_equal(neutral,state['shell'][0])
        neutral = state['shell'][0]


def sweep(s,draft,opts):
    for gain in (1,.5,.75,1.25,1.5,0,1):
        print("gain",gain)
        config = dict(opts,morphology=dict(gain=gain))
        if run(s, draft, config,"customize"):
            run(s, draft, config,"review")


def study(args):
    with fixture(args.root) as s:
        cancel = NativeCancellation(s.engine)
        draft,_ = prepare(s,args.root,args.case,cancel)
        s.begin()
        s.mesh_fit.replace(None,draft)
        s.commit()
        opts = options(args.case)
        if args.case == "serratus":
            outlines(s,draft,cancel)
            compare(s,draft,cancel,opts)
        if args.sweep:
            sweep(s, draft, opts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("case")
    parser.add_argument("--sweep",action="store_true")
    study(parser.parse_args())
