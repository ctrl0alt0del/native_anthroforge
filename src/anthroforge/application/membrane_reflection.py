"""Resample the accepted local fields on the independently clipped reflected sheet."""
from dataclasses import replace

import numpy as np

from . import membrane_directions, membrane_elevation, membrane_field


def support(ctx, surface):
    mesh = ctx.assets[surface.result.asset].mesh
    return membrane_field.sheet(ctx.document, ctx.resources, surface, mesh, ctx.cancel.handle)[1]


def pullback(ctx, first, second):
    matrix = np.asarray(ctx.mirror.frame).reshape(4,4)
    inverse = np.linalg.inv(matrix)
    points = second.array(0) @ inverse[:3,:3].T + inverse[:3,3]
    hits, ids, weights = membrane_directions.projected(first, points, ctx.cancel.handle)
    faces = first.array(0)[ids]
    lengths = np.linalg.norm(faces-np.roll(faces,1,axis=1),axis=2).max(1)
    if np.any(np.linalg.norm(hits-points,axis=1) > lengths):
        raise ValueError("The reflected support departs from the original sheet. Review the mirror.")
    return matrix[:3,:3], ids, weights


def placement(ctx, item, source, first, second, binding, samples):
    transform, ids, weights = samples
    original = ctx.assets[source.result.asset].mesh
    key = membrane_elevation.binding(ctx.document,source,original)
    vertices = first.array(0)
    points, rays = membrane_elevation.resolve(key,vertices,first.array(3),item.placement)
    delta = np.einsum("ijk,ij->ik",(points-vertices)[ids],weights) @ transform.T
    if rays is not None:
        rays = np.einsum("ijk,ij->ik",rays[ids],weights) @ transform.T
        norm = np.linalg.norm(rays,axis=1)
        if (norm < 1.e-10).any():
            raise ValueError("A reflected inflation direction collapsed.")
        rays /= norm[:,None]
    return membrane_elevation.encode(binding,second.array(0),second.array(3),delta,rays)


def profile(neutral, binding, samples):
    _, ids, weights = samples
    thickness = np.einsum("ij,ij->i",np.asarray(neutral.thickness)[ids],weights)
    station = np.einsum("ij,ij->i",np.asarray(neutral.station)[ids],weights)
    return replace(neutral,binding=binding,thickness=tuple(thickness.tolist()),
                   station=tuple(station.clip(0,1).tolist()))


def transfer(ctx, item, original):
    source = ctx.document.object(item.source)
    binding = membrane_elevation.binding(ctx.document,source,ctx.assets[source.result.asset].mesh)
    first, second = support(ctx,original), support(ctx,source)
    samples = pullback(ctx,first,second)
    changes = {}
    if item.placement:
        changes["placement"] = placement(ctx,item,original,first,second,binding,samples)
    if item.neutral:
        changes["neutral"] = profile(item.neutral,binding,samples)
    return replace(item,**changes)
