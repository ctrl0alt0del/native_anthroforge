"""Inputs from the Piece 2 manual correction study, kept outside the application."""
import igl
import numpy as np

from anthroforge.application.studio import geometry

RIBS = ["292738f2-a473-4350-9e28-981c277d6f45", "5cabab54-84e3-4123-99d6-24543584f6f2",
        "953cff64-391d-41fc-b01e-2ae1a022d6e0"]
ARM = ["ed92c926-1113-4f81-95de-aed9d835597f"]
GROUPS = [dict(sources=RIBS, cut=dict(axis="Y", above=True, at=-55)),
          dict(sources=ARM, cut=dict(axis="X", above=True, at=-260))]
REQUEST = dict(groups=GROUPS, links=[dict(enabled=True, sections=[])],
               openings=[[[-188,-500,1190],[-188,500,1190]]])
HANDLES = [dict(index=1711, radius=60, delta=[-4.49,-1.17,.96]),
           dict(index=1027, radius=45, delta=[.55,-1.5,1.7]),
           dict(index=2182, radius=25, delta=[.65,.44,.9]),
           dict(index=743, radius=22, delta=[.2,-.5,1.55])]
CLOSE = dict(tool="close", ends=[2179, 2173],
             points=[[-73.48,7.95,1225.89],[-72.25,-.37,1224.89]])


def options():
    return dict(fill=REQUEST, projection=dict(axis=[-.28, 1, -.15], reach=32), strokes=[CLOSE],
                soften=True, elevation=dict(seedHandles=HANDLES), reduce=False)


# Measured positions and world displacements on the isolated G2 projection in mm.
ANCHORS = [([-242.102,-44.843,1339.254],[-.49868,1.00277,-4.60395]),
           ([-1.736,-1.188,1177.505],[-1.53867,1.74518,.17126]),
           ([-79.446,10.977,1218.662],[.15011,1.13435,-.34177]),
           ([-7.558,-8.688,1126.180],[-.61278,1.52003,.08063])]


def nearest(points, point):
    distance = np.linalg.norm(points-point, axis=1)
    print("correction distance mm", distance.min())
    if distance.min() > 8:
        raise ValueError("Review this correction on the rebuilt G2 material.")
    return int(distance.argmin())


def remap(session, draft):
    opts = options() | dict(preset=["EDGE_BAND",3],construction=dict(detail=0))
    session.command("studio.run",mesh=draft.id,step="footprint",options=dict(opts,strokes=[]))
    session.wait()
    if not session.studio.history:
        raise ValueError(session.studio.status()["error"])
    v, f = session.studio.history[0][1]["paint"]["seed"]
    rim = igl.boundary_loop(f)
    ends = [int(rim[nearest(v[rim],p)]) for p in CLOSE["points"]]
    rot = geometry.frames(v,f,geometry.incident(v,f))[0]
    edits = []
    for edit,(anchor,world) in zip(HANDLES,ANCHORS,strict=True):
        i = nearest(v,anchor)
        edits.append(dict(edit,index=i,delta=(rot[i].T @ world).tolist()))
    return dict(opts,strokes=notch(rim,ends),elevation=dict(seedHandles=edits))


def notch(rim, ends):
    i, j = np.flatnonzero(np.isin(rim, ends))
    if j-i in (1,len(rim)-1):
        print("Rebuilt notch endpoints share an edge. No closure applied.")
        return []
    return [dict(CLOSE,ends=ends)]
