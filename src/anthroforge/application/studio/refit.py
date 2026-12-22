"""Retain the projection of the original disk when a stroke changes its rim."""
import igl
import numpy as np
from scipy.optimize import minimize

from .chart import Chart, face_vectors, norm, unit, verify_chart
from .depth import Source
from .fitting import candidate, fit_base
from .quality import crossings, samples
from .transport import relax

# Convert the change in divergence to an angular change at this distance.
# The initial trial used a 170 mm lever arm. This is a study setting.
LEVER_MM = 170.


def constraints(a, f, origin, scale):
    normals = unit(face_vectors(a, f))
    centers = (a[f].mean(1)-origin)/scale
    return np.c_[normals, (normals*centers).sum(1)]


def closest(a, f, prior):
    # Scale divergence by a characteristic patch length before measuring change.
    scale = LEVER_MM
    matrix = constraints(a, f, prior.origin, scale)
    start = np.r_[prior.axis, prior.divergence*scale]
    limit = dict(type='ineq', fun=lambda x: matrix @ x-.07, jac=lambda x: matrix)
    opt = minimize(lambda x: norm(x-start)**2, start, jac=lambda x: 2*(x-start),
                   constraints=limit, method='SLSQP', bounds=[(None, None)]*3+[(0, None)])
    length = norm(opt.x[:3])
    if not opt.success or length < 1.e-8:
        raise ValueError('Cannot orient every painted triangle with the previous projection.')
    return Chart(prior.origin, unit(opt.x[:3]), opt.x[3]/(length*scale))


def continue_fit(a, f, reference, prior):
    chart = closest(a, f, prior)
    rim = igl.boundary_loop(f)
    verify_chart(chart.project(a), f, rim)
    moved = relax(a, f, chart, samples(*reference, 6400, 1741), 8)
    model = candidate(Source(*reference), moved, f, rim, chart)
    if crossings(*model.surface(f)):
        raise ValueError('The refitted shell crosses itself.')
    return model


def fit(a, f, reference, seed):
    if seed is None or a is seed[0]:
        return fit_base(a, f, *reference)
    try:
        prior = fit_base(*seed, *reference).chart
        return continue_fit(a, f, reference, prior)
    except ValueError:
        # The old chart can be unsuitable. Retry the full search on the same edited disk.
        return fit_base(a, f, *reference)
