"""Arclength and component identity on a closed indexed plane section."""

import numpy as np


def ordered_loops(edges):
    links = {}
    for a,b in edges:
        links.setdefault(a, []).append(b)
        links.setdefault(b, []).append(a)
    if any(len(row) != 2 for row in links.values()):
        raise ValueError("The symmetry curve branches or ends on this guide.")
    while links:
        yield take_loop(links, next(iter(links)))


def take_loop(links, start):
    current, previous, path = start, -1, []
    while current in links:
        path.append(current)
        a, b = links.pop(current)
        previous, current = current, b if a == previous else a
    if current != start:
        raise ValueError("Open symmetry curve on this guide.")
    return path


class Arc:
    def __init__(self, vertices):
        self.points = vertices
        self.edges = np.roll(vertices,-1,axis=0) - vertices
        self.length = np.linalg.norm(self.edges,axis=1)
        self.offset = np.r_[0.,np.cumsum(self.length)]

    def nearest(self, p):
        frac = np.clip(np.sum((p-self.points)*self.edges,axis=1)/self.length**2,0,1)
        gaps = np.linalg.norm(self.points + frac[:,None]*self.edges - p,axis=1)
        i = int(np.argmin(gaps))
        return gaps[i], self.offset[i]+frac[i]*self.length[i]

    def at(self, s):
        pos = s % self.offset[-1]
        i = min(np.searchsorted(self.offset,pos,side="right")-1,len(self.edges)-1)
        return self.points[i] + self.edges[i]*((pos-self.offset[i])/self.length[i])

    def scan(self, s, sign):
        half = self.offset[-1]/2
        ticks = [0.,half]
        for fraction in (0.,.125,.25,.375,.5,.625,.75,.875):
            marks = self.offset[:-1]+self.length*fraction
            relative = (sign*(marks-s)) % self.offset[-1]
            ticks.extend(relative[(relative > 0) & (relative < half)])
        return np.unique(ticks)

    def slide_events(self, s):
        return sorted((step, sign) for sign in (-1, 1) for step in self.scan(s, sign)[1:])


def components(rays):
    faces, idx = rays.boundary, rays.opposite
    a,b = rays.f[faces,(idx+1)%3],rays.f[faces,(idx+2)%3]
    edges = np.unique(np.sort(np.column_stack((a,b)),axis=1),axis=0)
    return [Arc(rays.v[ids]) for ids in ordered_loops(edges)]
