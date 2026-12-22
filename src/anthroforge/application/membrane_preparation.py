"""Job-local, lazy inputs shared by the enabled sides of one Membrane."""

from dataclasses import dataclass, field
from functools import cached_property

import numpy as np

from anthroforge.native import membrane_laws, membrane_profiles, membrane_sections
from anthroforge.native.mesh import NativeCancellation

from . import guide_correspondence, membrane_field, membrane_geometry


@dataclass(frozen=True)
class Prepared:
    source: object
    base: object
    guide: object
    sheet: object
    stage: object
    resources: object
    cancel: int
    placement: object = None
    _screens: dict = field(default_factory=dict, init=False, repr=False, compare=False)

    def check_cancelled(self):
        if self.cancel and NativeCancellation.event(self.cancel).is_set():
            raise ValueError("Cancelled Membrane inflation.")

    @cached_property
    def edges(self):
        return membrane_laws.sheet_edges(self.base.array(3))

    @cached_property
    def links(self):
        return membrane_field.graph(self.sheet, self.edges[0])

    @cached_property
    def rim(self):
        return self.edges[1]

    @cached_property
    def distance(self):
        if self.source.clearance_mm or self.placement:
            links = membrane_field.graph(self.base, self.edges[0])
        else:
            links = self.links
        self.check_cancelled()
        return membrane_laws.rim_distance(links, self.rim)

    @cached_property
    def progress(self):
        membrane_field.require_arrows(self.source)
        paths = membrane_field.samples(self.guide, self.source, self.cancel)
        return membrane_field.longitudinal(self.links, self.sheet, paths, self.cancel)

    @cached_property
    def outline(self):
        return np.asarray([point.hit.position for point in self.source.loops[0]])

    @cached_property
    def axis(self):
        if not self.source.arrows:
            xyz, faces = self.sheet.array(0), self.sheet.array(3)
            return membrane_profiles.principal_axis(xyz, faces, self.outline)
        arrow = self.source.arrows[0]
        if arrow.broken:
            raise ValueError("Repair the first direction before using Medial Spokes.")
        points = np.asarray([hit.position for hit in arrow.hits])
        delta = points - points[0]
        axis = delta[np.linalg.norm(delta, axis=1).argmax()]
        return -axis if arrow.reversed else axis

    @cached_property
    def stations(self):
        return membrane_profiles.stations(self.sheet.array(0), self.axis)

    @cached_property
    def lobe_stations(self):
        return self.progress if self.source.arrows else self.stations

    @cached_property
    def sections(self):
        membrane_field.require_strip(self.source)
        arrow = self.source.arrows[0]
        axis = np.asarray(arrow.hits[-1].position) - arrow.hits[0].position
        if arrow.reversed:
            axis = -axis
        xyz, faces = self.sheet.array(0), self.sheet.array(3)
        return membrane_sections.coordinates(xyz, faces, self.rim, axis)

    @cached_property
    def operators(self):
        return membrane_laws.operators(self.base.array(0), self.base.array(3))

    def screened(self, length):
        if length not in self._screens:
            operators, rim = self.operators, self.rim
            self.check_cancelled()
            values = membrane_laws.screened_poisson(operators, rim, length)
            self.check_cancelled()
            values.setflags(write=False)
            self._screens[length] = values
        return self._screens[length]

    def resolve_landmark(self, mark):
        hit = guide_correspondence.resolve(self.stage, self.resources, mark.hit, self.cancel)
        return hit.position


def prepare(doc, resources, item, cancel):
    source = membrane_geometry.current(doc, resources, doc.object(item.source), cancel)
    base = resources.meshes[item.base_result.asset].mesh
    guide, sheet = membrane_field.sheet(doc, resources, source, base, cancel)
    stage = doc.guiding_surface.layer(source.support_layer).stage
    return Prepared(source, base, guide, sheet, stage, resources, cancel, item.placement)
