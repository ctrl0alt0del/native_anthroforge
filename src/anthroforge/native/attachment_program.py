"""Compile gathered descriptions to anonymous frame-pair and point-reduction tables."""

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from anthroforge.core.attachment_graph import (
    Consumer,
    FrameRule,
    Gathered,
    OffsetTransport,
    Response,
    waves,
)

from . import attachment_sums


def array(value: Any, columns: int, dtype: Any = np.float64) -> Any:
    result = np.array(value, dtype=dtype, copy=True).reshape((-1, columns))
    if not np.isfinite(result).all():
        raise ValueError("Attachment input contains non-finite values.")
    return result


def pair_flags(row: Consumer, follow: bool) -> int:
    policy = OffsetTransport(row.offset_transport)
    if policy == OffsetTransport.SOURCE_AFFINE and row.rule == FrameRule.ORIGIN:
        raise ValueError("An affine surface offset requires a triangle frame.")
    return int(follow) | (int(policy) << 1)


def validate_triangles(records: Any, count: int) -> None:
    indices = records[:, :3]
    if np.any(indices < 0) or np.any(indices >= count) or np.any(indices != np.floor(indices)):
        raise ValueError("Attachment indices left their captured domain.")
    if not np.allclose(records[:, 3:6].sum(axis=1), 1, atol=1e-12, rtol=0):
        raise ValueError("Invalid attachment barycentric weights.")


def validated_records(row: Any, source: Any) -> Any:
    if row.rule == FrameRule.SMOOTH_EDGE and source.normals is None:
        raise ValueError("Smooth frame requires one normal per surface vertex.")
    records = array(row.records, 28)
    if len(records) != len(row.outputs):
        raise ValueError("Attachment binding count does not match output rows.")
    if row.rule == FrameRule.GRAPH:
        validate_frames(records, len(source.vertices))
    elif row.rule and row.response != Response.PIN:
        validate_triangles(records, len(source.vertices))
    return records


def validate_frames(records: Any, count: int) -> None:
    """A graph rule names a published control frame: four points each."""
    index = records[:, 0]
    if np.any(index < 0) or np.any(4 * index + 4 > count) or np.any(index != np.floor(index)):
        raise ValueError("Joint control left its parent's published graph frames.")


@dataclass(frozen=True)
class AttachmentPlan:
    surfaces: Any
    pairs: Any
    pair_bindings: Any
    pins: Any
    pin_bindings: Any
    reductions: Any
    rest_points: Any
    waves: Any
    input_slots: Any
    contributions: Any

    def __post_init__(self) -> None:
        for owned in (self.surfaces, *self.buffers()):
            owned.flags.writeable = False

    def buffers(self) -> tuple[Any, ...]:
        return (self.pairs, self.pair_bindings, self.pins, self.pin_bindings, self.reductions,
                self.rest_points, self.waves, self.input_slots, self.contributions)


@dataclass
class Table:
    rows: list[Any] = field(default_factory=list)
    values: list[Any] = field(default_factory=list)

    def append(self, rows: Any, values: Any) -> None:
        self.rows.extend(rows)
        self.values.extend(values)


@dataclass
class Compiler:
    slots: dict[str, int]
    sources: dict[str, int]
    pairs: Table = field(default_factory=Table)
    pins: Table = field(default_factory=Table)
    reductions: Table = field(default_factory=Table)
    contributions: Table = field(default_factory=Table)
    boundaries: list[Any] = field(default_factory=lambda: [(0, 0, 0)])

    def pair(self, row: Consumer, records: Any) -> None:
        source = self.sources[row.source]
        flags = pair_flags(row, row.follow)
        rows = [(self.slots[k], source, self.slots[k], row.rule, flags) for k in row.outputs]
        self.pairs.append(rows, records)

    def point(self, row: Consumer, records: Any) -> None:
        # A point carries a canonical child frame at its origin and an identity pose seed.
        records[:, 18:27] = (0, 0, 0, 1, 0, 0, 0, 0, 1)
        source = self.sources[row.source]
        flags = pair_flags(row, True)
        rows = [(self.slots[k], source, -1, row.rule, flags) for k in row.outputs]
        self.pairs.append(rows, records)

    def pin(self, row: Consumer, records: Any) -> None:
        anchor = self.slots[row.anchor] if row.anchor else -1
        source = self.sources[row.source]
        self.pins.append([(self.slots[k], source, anchor) for k in row.outputs], records[:, :6])

    def reduction(self, row: Any) -> None:
        packed = attachment_sums.pack(row, self.slots, len(self.contributions.rows))
        self.reductions.append(*packed[:2])
        self.contributions.append(*packed[2:])

    def consumer(self, row: Consumer, data: Gathered) -> None:
        handlers = {Response.POINT: self.point, Response.FRAME: self.pair, Response.PIN: self.pin}
        if row.response not in handlers:
            raise ValueError("Unsupported attachment frame operation.")
        records = validated_records(row, data.sources[self.sources[row.source]])
        handlers[row.response](row, records)

    def finish_wave(self) -> None:
        tables = (self.pairs, self.pins, self.reductions)
        self.boundaries.append(tuple(len(table.rows) for table in tables))

    def freeze(self, surfaces: Any) -> AttachmentPlan:
        return AttachmentPlan(
            surfaces,
            array(self.pairs.rows, 5, np.int32), array(self.pairs.values, 28),
            array(self.pins.rows, 3, np.int32), array(self.pins.values, 6),
            array(self.reductions.rows, 3, np.int32), array(self.reductions.values, 3),
            array(self.boundaries, 3, np.int32), np.array(self.contributions.rows, np.int32),
            array(self.contributions.values, 4),
        )


def surface_table(data: Gathered, slots: dict[str, int]) -> Any:
    rows, start = [], 0
    for source in data.sources:
        count = len(source.vertices)
        rows.append((slots[source.pose], start, count))
        start += count * (2 if source.normals is not None else 1)
    return array(rows, 3, np.int32)


def compile_plan(data: Gathered, slots: dict[str, int]) -> AttachmentPlan:
    builder = Compiler(slots, {s.key: i for i, s in enumerate(data.sources)})
    consumers = {row.key: row for row in data.consumers}
    reductions = {row.key: row for row in data.sums}
    for wave in waves(data):
        for key in wave:
            if key in reductions:
                builder.reduction(reductions[key])
            else:
                builder.consumer(consumers[key], data)
        builder.finish_wave()
    return builder.freeze(surface_table(data, slots))
