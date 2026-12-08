"""Graph stage of graph SCPs: prepared raw graphs, pruning order and built skeletons.

Slid handles are rules too: a handle moved along its branch is stored on raw graph edges, so it
survives rebuilds at other detail levels. PreparedGraph.slide turns a dragged handle into such a
rule.
PreparedGraph.mirrored makes a graph exactly mirror-symmetric in twin pairs (specification §5.3)."""

import ctypes as c
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from typing import Any

import numpy as np
from numpy.typing import NDArray

from .mesh import INT64, D, GeometryEngine, U, doubles, pointer
from .skeleton import RawGraph

VP = c.c_void_p
# Built-graph arrays in AfBoneGraphArrays order: name, rows (a size letter, "+" for one more row),
# columns (0 for a vector) and kind (integer or float).
_LAYOUT = (
    ("branch_keys", "b", 2, "i"),
    ("branch_kind", "b", 0, "i"),
    ("branch_length", "b", 0, "f"),
    ("branch_importance", "b", 2, "f"),
    ("sample_offsets", "b+", 0, "i"),
    ("samples", "s", 3, "f"),
    ("arc", "s", 0, "f"),
    ("tangents", "s", 3, "f"),
    ("path_offsets", "b+", 0, "i"),
    ("paths", "p", 0, "i"),
    ("path_arc", "p", 0, "f"),
    ("key_nodes", "k", 0, "i"),
    ("key_points", "k", 3, "f"),
    ("key_degree", "k", 0, "i"),
    ("control_points", "c", 3, "f"),
    ("control_kind", "c", 0, "i"),
    ("control_owner", "c", 0, "i"),
    ("control_offsets", "b+", 0, "i"),
    ("control_arc", "e", 0, "f"),
    ("control_ids", "e", 0, "i"),
    ("vertex_nodes", "v", 0, "i"),
)
ARRAYS = [name for name, *_ in _LAYOUT]


class _Rules(c.Structure):
    _fields_ = [
        ("rank", c.c_int),
        ("tidy", c.c_double),
        ("step", c.c_double),
        ("smooth", c.c_int),
        ("control_spacing", c.c_double),
        ("protect", INT64),
        ("protect_count", c.c_int64),
        ("suppress", INT64),
        ("suppress_count", c.c_int64),
        ("collapse", INT64),
        ("collapse_count", c.c_int64),
        ("slide_nodes", INT64),
        ("slide_t", D),
        ("slide_count", c.c_int64),
    ]


class _Input(c.Structure):
    _fields_ = [
        ("nodes", D),
        ("node_count", c.c_int64),
        ("edges", INT64),
        ("edge_count", c.c_int64),
        ("offsets", INT64),
        ("correspondence", INT64),
        ("vertices", D),
        ("vertex_count", c.c_int64),
        ("triangles", INT64),
        ("triangle_count", c.c_int64),
    ]


class _Arrays(c.Structure):
    _fields_ = [(name, VP) for name in ARRAYS]


Edge = tuple[int, int, float]  # A point on a raw graph edge: node a, node b (a < b), t from a.
Slide = tuple[Edge, Edge]  # A slid handle: the edge it sits on, and the edge of its even position.


@dataclass(frozen=True)
class Rules:
    """Designer rules on raw node ids; rank 0 scores length over thickness, 1 surface share."""

    rank: int = 0
    tidy: float = 2.0
    step: float = 0.012
    smooth: int = 6
    control_spacing: float = 0.09
    protect: tuple[int, ...] = ()
    suppress: tuple[int, ...] = ()
    collapse: tuple[int, ...] = ()
    slides: tuple[Slide, ...] = ()


DEFAULT_RULES = Rules()


@dataclass(frozen=True)
class Order:
    start: int
    forced: int
    max: int
    min: int
    scores: NDArray[Any]  # -inf marks removed branches.
    branches: NDArray[Any]


@dataclass
class BuiltGraph:
    """Branches, keys and controls of a graph built at one detail threshold."""

    engine: GeometryEngine
    handle: int
    arrays: dict[str, NDArray[Any]] = field(default_factory=dict)

    def __del__(self) -> None:
        if getattr(self, "handle", 0):
            self.engine.library.af_bone_graph_release(self.handle)

    def control_twins(self) -> NDArray[Any]:
        """Each control's twin in a mirrored graph, itself on the midline."""
        output = np.empty(len(self.arrays["control_kind"]), np.int64)
        self.engine.check(self.engine.library.af_bone_graph_control_twins(self.handle, _p(output)))
        return output


def configure(engine: GeometryEngine) -> None:
    _configure_preparation(engine)
    _configure_built(engine)


def _configure_preparation(engine: GeometryEngine) -> None:
    engine.bind("af_bone_graph_default_rules", [c.POINTER(_Rules)], None)
    engine.bind("af_bone_graph_prepare", [c.POINTER(_Input)], U)
    engine.bind("af_bone_graph_vertex_nodes", [U, INT64])
    engine.bind("af_bone_graph_mirror", [U, D, c.c_int], U)
    engine.bind("af_bone_graph_twins", [U, INT64], c.c_int64)
    engine.bind("af_bone_graph_control_twins", [U, INT64])
    engine.bind("af_bone_graph_order", [U, c.POINTER(_Rules), INT64, D, INT64, c.c_int64])
    engine.bind("af_bone_graph_build", [U, c.c_double, c.POINTER(_Rules)], U)
    slide = [U, c.c_double, c.POINTER(_Rules), c.c_int64, D, INT64, INT64, D]
    engine.bind("af_bone_graph_slide", slide)


def _configure_built(engine: GeometryEngine) -> None:
    engine.bind("af_bone_graph_sizes", [U, INT64])
    engine.bind("af_bone_graph_copy", [U, c.POINTER(_Arrays)])
    restore = [c.POINTER(_Arrays), INT64, INT64, c.POINTER(_Input)]
    engine.bind("af_bone_graph_restore", restore, U)
    engine.bind("af_bone_graph_release", [U], None)


class PreparedGraph:
    """A raw graph merged, measured and ready to rank; owns its native handle."""

    def __init__(self, engine: GeometryEngine, raw: RawGraph, vertices: Any, triangles: Any):
        positions, faces = doubles(vertices).reshape(-1), _ints(triangles)
        nodes, edges = doubles(raw.nodes).reshape(-1), _ints(raw.edges)
        offsets, corr = _ints(raw.offsets), _ints(raw.correspondence)
        graph = (pointer(nodes), nodes.size // 3, _p(edges), edges.size // 2, _p(offsets), _p(corr))
        source = _Input(*graph, pointer(positions), positions.size // 3, _p(faces), faces.size // 3)
        handle = engine.library.af_bone_graph_prepare(c.byref(source))
        self._adopt(engine, handle, positions.size // 3)

    def _adopt(self, engine: GeometryEngine, handle: int, vertex_count: int) -> None:
        engine.check(not handle)
        self.engine, self.handle, self.vertex_count = engine, handle, vertex_count
        self.node_count = int(engine.library.af_bone_graph_twins(handle, None))
        engine.check(self.node_count < 0)

    def mirrored(self, plane: Any, side: int) -> "PreparedGraph":
        """The source side (+1: along the normal) and the midline with a reflected twin for every
        source node. Kept nodes keep their ids, so rules on them stay valid."""
        values = doubles(plane).reshape(6)
        handle = self.engine.library.af_bone_graph_mirror(self.handle, pointer(values), side)
        result = PreparedGraph.__new__(PreparedGraph)
        result._adopt(self.engine, handle, self.vertex_count)
        return result

    def twins(self) -> NDArray[Any]:
        """Each raw node's twin: itself on the midline, -1 when removed or not mirrored."""
        output = np.empty(self.node_count, np.int64)
        count = self.engine.library.af_bone_graph_twins(self.handle, _p(output))
        self.engine.check(count < 0)
        return output

    def __del__(self) -> None:
        if getattr(self, "handle", 0):
            self.engine.library.af_bone_graph_release(self.handle)

    def vertex_nodes(self) -> NDArray[Any]:
        output = np.empty(self.vertex_count, np.int64)
        self.engine.check(self.engine.library.af_bone_graph_vertex_nodes(self.handle, _p(output)))
        return output

    def order(self, rules: Rules = DEFAULT_RULES) -> Order:
        summary, capacity = np.zeros(5, np.int64), self.node_count
        scores, branches = np.empty(capacity), np.empty(capacity, np.int64)
        native, lists = _native_rules(rules)  # The lists stay alive during the call.
        status = self.engine.library.af_bone_graph_order(
            self.handle, c.byref(native), _p(summary), pointer(scores), _p(branches), capacity
        )
        self.engine.check(status)
        start, forced, most, least, steps = (int(value) for value in summary)
        return Order(start, forced, most, least, scores[:steps].copy(), branches[:steps].copy())

    def build(self, threshold: float, rules: Rules = DEFAULT_RULES) -> BuiltGraph:
        native, lists = _native_rules(rules)  # The lists stay alive during the call.
        handle = self.engine.library.af_bone_graph_build(self.handle, threshold, c.byref(native))
        self.engine.check(not handle)
        built = BuiltGraph(self.engine, handle)
        built.arrays = _copy(self.engine, handle)
        return built

    def slide(self, threshold: float, rules: Rules, control: int, target: Any) -> Rules:
        """Rules with mid-branch handle control of build(threshold, rules) slid along its branch to
        the point nearest target, kept between its neighbours, replacing its earlier slide."""
        native, lists = _native_rules(rules)  # The lists stay alive during the call.
        point, replaced = doubles(target).reshape(3), np.zeros(1, np.int64)
        nodes, t = np.zeros(4, np.int64), np.zeros(2)
        inputs = (self.handle, threshold, c.byref(native), control, pointer(point), _p(replaced))
        self.engine.check(self.engine.library.af_bone_graph_slide(*inputs, _p(nodes), pointer(t)))
        slide = (
            (int(nodes[0]), int(nodes[1]), float(t[0])),
            (int(nodes[2]), int(nodes[3]), float(t[1])),
        )
        return replace(rules, slides=_replaced(rules.slides, int(replaced[0]), slide))


def _replaced(slides: tuple[Slide, ...], index: int, slide: Slide) -> tuple[Slide, ...]:
    if index < 0:
        return (*slides, slide)
    return (*slides[:index], slide, *slides[index + 1 :])


def restore(
    engine: GeometryEngine, arrays: dict[str, Any], mesh: tuple[Any, Any], twins: Any = None
) -> BuiltGraph:
    """The built graph whose BuiltGraph.arrays were saved, without rebuilding it. mesh: the
    working vertices and triangles; twins: BuiltGraph.control_twins of a mirrored graph."""
    owned, (source, _kept) = _saved(arrays), _mesh_input(*mesh)  # Kept alive for the call.
    pairs = None if twins is None else _ints(twins)
    if pairs is not None and len(pairs) != len(owned["control_kind"]):
        raise ValueError("Each saved control needs its twin.")
    native = _Arrays(**{name: owned[name].ctypes.data for name in ARRAYS})
    call = (c.byref(native), _p(_sizes(owned)), None if pairs is None else _p(pairs), source)
    handle = engine.library.af_bone_graph_restore(*call)
    engine.check(not handle)
    return BuiltGraph(engine, handle, _copy(engine, handle))


def _mesh_input(vertices: Any, triangles: Any) -> tuple[_Input, list[NDArray[Any]]]:
    """An input carrying only a mesh, and the arrays it points into."""
    positions, faces = doubles(vertices).reshape(-1), _ints(triangles)
    source = _Input(None, 0, None, 0, None, None, pointer(positions), positions.size // 3)
    source.triangles, source.triangle_count = _p(faces), faces.size // 3
    return source, [positions, faces]


def _sizes(arrays: dict[str, NDArray[Any]]) -> NDArray[Any]:
    names = "branch_kind key_nodes control_kind arc paths control_ids vertex_nodes".split()
    return np.array([len(arrays[name]) for name in names], np.int64)


def _saved(arrays: dict[str, Any]) -> dict[str, NDArray[Any]]:
    """Contiguous copies of saved arrays, checked against the shapes their sizes imply."""
    owned = {name: np.ascontiguousarray(arrays[name]) for name in ARRAYS}
    for name, (shape, kind) in _shapes(int(size) for size in _sizes(owned)).items():
        if owned[name].shape != shape:
            raise ValueError(f"Saved graph array {name} has shape {owned[name].shape}.")
        owned[name] = owned[name].astype(kind, copy=False)
    return owned


def _ints(values: Any) -> NDArray[Any]:
    return np.ascontiguousarray(values, dtype=np.int64).reshape(-1)


def _p(array: NDArray[Any]) -> Any:
    return array.ctypes.data_as(INT64)


def _native_rules(rules: Rules) -> tuple[_Rules, list[NDArray[Any]]]:
    lists = [_ints(list(values)) for values in (rules.protect, rules.suppress, rules.collapse)]
    head = (rules.rank, rules.tidy, rules.step, rules.smooth, rules.control_spacing)
    tail: list[Any] = []
    for values in lists:
        tail += [_p(values), values.size]
    nodes = _ints([(at[0], at[1], home[0], home[1]) for at, home in rules.slides])
    fractions = doubles([(at[2], home[2]) for at, home in rules.slides] or np.zeros((0, 2)))
    tail += [_p(nodes), pointer(fractions), len(rules.slides)]
    return _Rules(*head, *tail), [*lists, nodes, fractions]


def _shapes(sizes: Iterable[int]) -> dict[str, tuple[tuple[int, ...], type]]:
    """Shape and type of every array, from the sizes B, K, C, S, P, E, V."""
    counts = dict(zip("bkcspev", sizes, strict=True))
    kinds: dict[str, type] = {"i": np.int64, "f": np.float64}
    shapes: dict[str, tuple[tuple[int, ...], type]] = {}
    for name, rows, columns, kind in _LAYOUT:
        count = counts[rows[0]] + rows.count("+")
        shapes[name] = ((count, columns) if columns else (count,), kinds[kind])
    return shapes


def _copy(engine: GeometryEngine, handle: int) -> dict[str, NDArray[Any]]:
    sizes = np.zeros(7, np.int64)
    engine.check(engine.library.af_bone_graph_sizes(handle, _p(sizes)))
    shapes = _shapes(int(size) for size in sizes)
    arrays: dict[str, NDArray[Any]] = {name: np.empty(*spec) for name, spec in shapes.items()}
    output = _Arrays(**{name: arrays[name].ctypes.data for name in ARRAYS})
    engine.check(engine.library.af_bone_graph_copy(handle, c.byref(output)))
    return arrays
