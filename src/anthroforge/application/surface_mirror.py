"""Transfer landmarks by their closest section point and shortest intrinsic distance."""

import numpy as np

from anthroforge.native import guide_section as geodesic

from . import guide_section
from .guide_section_arcs import components
from .guide_mirror_rays import Rays


class SurfaceMirror:
    def __init__(self, guide, rule):
        self.axis = "XYZ".index(rule.axis)
        self.shift = rule.shift
        self.mesh = guide_section.surface(guide, self.axis, self.shift)
        self.rays = Rays(self.mesh, self.axis, self.shift)
        self.tolerance = np.linalg.norm(np.ptp(self.rays.v, axis=0)) * 1e-7
        self.arcs = components(self.rays)
        self.spacing = np.median(np.linalg.norm(self.rays.b-self.rays.a,axis=1))*.08

    def coordinate(self, point, cancel):
        return geodesic.coordinate(self.mesh, self.axis, self.shift, point, self.tolerance, cancel)

    def map(self, position, cancel=0, previous=None):
        p = np.asarray(position)
        offset = p[self.axis] - self.shift
        if abs(offset) <= self.tolerance * 1e-4:
            return p.copy()
        foot, distance = self.coordinate(p, cancel)
        side = -np.sign(offset)
        direct = self.matches(foot, distance, side, cancel)
        if direct:
            return self.choose(direct, p, previous)
        return self.slide(foot,distance,side,p,previous,cancel)

    def matches(self, foot, distance, side, cancel):
        matches = []
        for face, direction in self.rays.starts(foot, side, self.tolerance * 0.01):
            dest = self.rays.trace(face, foot, direction, distance, self.tolerance * .01)
            if dest is not None and (dest[self.axis] - self.shift) * side > 0:
                self.admit(matches, dest, foot, distance, cancel)
        return matches

    def admit(self, matches, dest, foot, distance, cancel):
        bound, = geodesic.upper_bound(self.mesh,self.axis,self.shift,self.spacing,[dest],cancel)
        if bound < distance - self.tolerance:
            return
        try:
            actual, length = self.coordinate(dest, cancel)
        except (RuntimeError, ValueError) as error:
            if "More than one closest" not in str(error):
                raise
            return
        if np.linalg.norm(actual - foot) > self.tolerance or abs(length - distance) > self.tolerance:
            return
        if all(np.linalg.norm(dest - other) > self.tolerance for other in matches):
            matches.append(dest)

    def choose(self, matches, source, previous):
        target = source.copy()
        target[self.axis] = 2*self.shift - target[self.axis]
        if previous is not None:
            target = previous
        return min(matches,key=lambda p:np.linalg.norm(p-target))

    def slide(self, foot, distance, side, source, previous, cancel):
        gap, s, arc = min(((*a.nearest(foot),a) for a in self.arcs), key=lambda x:x[0])
        if gap > self.tolerance:
            raise ValueError("Cannot recover the symmetry-curve component.")
        matches = self.nearest_slide(arc,s,distance,side,cancel)
        if not matches:
            raise ValueError("The opposite side cannot realize this distance on the same symmetry curve.")
        return self.choose(matches,source,previous)

    def nearest_slide(self, arc, s, distance, side, cancel):
        events = sorted((step,sign) for sign in (-1,1) for step in arc.scan(s,sign)[1:])
        low, best, matches = {-1:0.,1:0.}, np.inf, []
        for step,sign in events:
            if min(low.values()) >= best:
                break
            if low[sign] >= best:
                continue
            high = min(step,best+self.tolerance)
            def check(delta):
                return self.matches(arc.at(s+sign*delta),distance,side,cancel)
            found = check(high)
            if found:
                best,matches = self.nearer(check, low[sign], high, found, best, matches)
            low[sign] = high
        return matches

    def nearer(self, check, low, high, found, best, matches):
        slide, result = self.refine(check,low,high,found)
        if slide < best-self.tolerance:
            return slide,result
        return best,matches+result

    def refine(self, check, low, high, candidates):
        while high-low > self.tolerance:
            middle = (low+high)*.5
            inside = check(middle)
            if inside:
                high, candidates = middle, inside
            else:
                low = middle
        return high,candidates
