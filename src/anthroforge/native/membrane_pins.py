"""Positive, twice-screened point responses with zero correction on every rim."""

import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import splu


def diffusion(operators):
    mass, stiffness = operators
    if not np.all(mass > 0):
        raise ValueError("Constrained field needs positive vertex areas.")
    # Negative cotangent edge weights can turn a depression into a nearby lift.
    edges = (-stiffness).maximum(0)
    edges.setdiag(0)
    edges.eliminate_zeros()
    return mass, diags(np.asarray(edges.sum(axis=1)).ravel()) - edges


def system(mass, stiffness, free, spread):
    matrix = (diags(mass) + spread**2 * stiffness)[free][:, free].tocsc()
    try:
        factor = splu(matrix)
    except RuntimeError as error:
        raise ValueError("Cannot factor the constrained field. Check the sheet.") from error

    def solve(rhs):
        result = factor.solve(rhs)
        error = np.linalg.norm(matrix @ result - rhs)
        if not np.isfinite(result).all() or not error <= 1e-8 * np.linalg.norm(rhs):
            raise ValueError("Constrained field failed to converge. Check the sheet and spread.")
        return result

    return solve


def response(solve, mass, load, check):
    first = solve(load)
    check()
    values = solve(mass * first)
    check()
    peak = values.max()
    if peak <= 0 or values.min() < -1e-8 * peak:
        raise ValueError("Invalid constrained field response. Check the pin and mesh.")
    return np.maximum(values / peak, 0.0)


def relative_change(operators, free, groups, check):
    mass, stiffness = diffusion(operators)
    change = np.zeros_like(mass)
    for spread, loads in groups.items():
        check()
        solve = system(mass, stiffness, free, spread)
        for corners, weights, lift in loads:
            check()
            load = np.zeros_like(mass)
            load[corners] = weights
            change[free] += lift * response(solve, mass[free], load[free], check)
    return np.maximum(change, -1.0)
