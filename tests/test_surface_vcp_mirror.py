import numpy as np
import pytest

from anthroforge.application.surface_mirror import SurfaceMirror
from anthroforge.core.mirroring import MirrorRule


def prism(engine, variable=True):
    x = np.arange(-4.,5.)
    ring = [(0,.5),(2.5,.5),(2.5,-.5),(0,-.5),(-1,-.5),(-1,.5)]
    v = [(i,y if y>=0 else -(.25+.5*max(0,i)*variable),z) for i in x for y,z in ring]
    faces = []
    for i in range(len(x)-1):
        for j in range(6):
            a,b = 6*i+j,6*i+(j+1)%6
            faces.extend([[a,b,b+6],[a,b+6,a+6]])
    for j in (0, len(x)-1):
        center = len(v)
        v.append((x[j],0.,0.))
        faces.extend([[center,6*j+k,6*j+(k+1)%6][::1 if j else -1] for k in range(6)])
    f = np.asarray(faces)
    return engine.create_mesh(v, f.ravel(), np.arange(0,f.size+1,3))


def test_intrinsic_regular_point_and_seam(session):
    mirror = SurfaceMirror(prism(session.engine),MirrorRule("r",axis="Y"))
    source = [1.35,.2,.5]
    np.testing.assert_allclose(mirror.map(source),[1.35,-.2,.5],atol=1e-6)
    np.testing.assert_allclose(mirror.map(mirror.map(source)),source,atol=1e-6)
    np.testing.assert_array_equal(mirror.map([1.35,0,.5]),[1.35,0,.5])


def test_short_opposite_side_can_require_sliding_the_foot(session):
    mirror = SurfaceMirror(prism(session.engine),MirrorRule("r",axis="Y"))
    source = np.array([.11,1.25,.5])
    foot, distance = mirror.coordinate(source,0)
    dest = mirror.map(source)
    other, actual = mirror.coordinate(dest,0)
    assert dest[1] < 0 and np.linalg.norm(foot-other) > .05
    assert abs(actual-distance) < mirror.tolerance


def test_unreachable_surface_distance_is_reported(session):
    mirror = SurfaceMirror(prism(session.engine,False),MirrorRule("r",axis="Y"))
    with pytest.raises(ValueError,match="cannot realize"):
        mirror.map([.11,1.25,.5])
