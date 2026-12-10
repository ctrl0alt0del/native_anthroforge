"""Actor-independent attachment descriptions and deterministic dependency waves."""

from dataclasses import dataclass
from enum import IntEnum
from typing import Any


class Response(IntEnum):
    FRAME = 0
    POINT = 1
    PIN = 2
    SUM = 3


class FrameRule(IntEnum):
    """The kernel's frame rules. Milestone 3 removed HINT (1), FLOW (2) and EDGE_FLOW (4) with
    SCP surface attachment; the kernel refuses those numbers."""

    ORIGIN = 0
    EDGE = 3
    SMOOTH_EDGE = 5
    GRAPH = 6  # Graph-to-graph joint: four published points per parent control.


class OffsetTransport(IntEnum):
    RIGID = 0
    SOURCE_AFFINE = 1


@dataclass(frozen=True)
class Source:
    key: str
    pose: str
    vertices: Any
    before: Any
    after: Any
    domain: str = ""
    normals: Any = None


@dataclass(frozen=True)
class Consumer:
    key: str
    outputs: tuple[str, ...]
    source: str
    records: Any
    response: Response
    rule: FrameRule
    follow: bool = False
    domain: str = ""
    anchor: str = ""
    offset_transport: OffsetTransport = OffsetTransport.RIGID


@dataclass(frozen=True)
class PointSum:
    key: str
    outputs: tuple[str, ...]
    inputs: tuple[str, ...]
    offsets: Any
    weights: Any
    references: Any
    baseline: Any


@dataclass(frozen=True)
class Gathered:
    poses: dict[str, Any]
    sources: tuple[Source, ...]
    consumers: tuple[Consumer, ...]
    failed: frozenset[str] = frozenset()
    sums: tuple[PointSum, ...] = ()


def point_response(key: str, outputs: tuple[str, ...], source: Source, records: Any,
                   offset_transport: OffsetTransport = OffsetTransport.RIGID,
                   rule: FrameRule = FrameRule.EDGE) -> Consumer:
    return Consumer(
        key, outputs, source.key, records, Response.POINT, rule,
        domain=source.domain, offset_transport=offset_transport
    )


def unique(items: Any, label: str) -> dict[str, Any]:
    result = {row.key: row for row in items}
    if len(result) != len(items):
        raise ValueError(f"Duplicate attachment {label}.")
    return result


def dependencies(data: Gathered) -> dict[str, set[str]]:
    sources = unique(data.sources, "source")
    unique(nodes(data), "consumer")
    writers = output_writers(data)
    result = {r.key: source_dependencies(r, sources, writers, data.poses) for r in data.consumers}
    for row in data.sums:
        result[row.key] = input_producers(row.inputs, writers, data.poses)
    return result


def source_dependencies(row: Consumer, sources: Any, writers: Any, poses: Any) -> set[str]:
    if row.source not in sources:
        raise ValueError("Attachment source is missing.")
    source = sources[row.source]
    if source.pose not in poses or source.domain != row.domain:
        raise ValueError("Attachment source or fixed domain changed; recapture required.")
    return producers(row, source, writers, poses)


def producers(row: Consumer, source: Source, writers: Any, poses: Any) -> set[str]:
    inputs = (source.pose, row.anchor) if row.anchor else (source.pose,)
    return input_producers(inputs, writers, poses)


def input_producers(inputs: Any, writers: Any, poses: Any) -> set[str]:
    if any(value not in poses for value in inputs):
        raise ValueError("Attachment input slot is missing.")
    return {writers[value] for value in inputs if value in writers}


def output_writers(data: Gathered) -> dict[str, str]:
    result: dict[str, str] = {}
    for row in nodes(data):
        for output in row.outputs:
            if output not in data.poses or output in result:
                raise ValueError("Attachment output needs exactly one writer and a baseline.")
            result[output] = row.key
    return result


def nodes(data: Gathered) -> tuple[Consumer | PointSum, ...]:
    return (*data.consumers, *data.sums)


def waves(data: Gathered) -> tuple[tuple[str, ...], ...]:
    pending = dependencies(data)
    result = []
    while pending:
        ready = tuple(sorted(key for key, reads in pending.items() if not reads))
        if not ready:
            raise ValueError("Cyclic attachment dependency.")
        result.append(ready)
        pending = {key: reads - set(ready) for key, reads in pending.items() if key not in ready}
    return tuple(result)
