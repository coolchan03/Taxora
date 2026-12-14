"""Deterministic calculation graph kernel.

This is the host that a chosen tax engine's rules plug into; it contains no
tax rules itself. It provides:

* input nodes carrying a :class:`Source` (document page/box, import, preparer);
* computed nodes with declared dependencies, a pure formula, an authoritative
  citation and a formula version;
* deterministic evaluation (stable topological order, cycle detection,
  floats rejected) with dependency-driven recomputation;
* a source trace explaining every value back to its inputs and citations;
* missing values that propagate as :data:`MISSING` — never guessed;
* documented overrides of computed values, surfaced as diagnostics.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Callable, Iterable, Mapping

from .diagnostics import Diagnostic, Severity
from .money import Money

__all__ = ["MISSING", "Source", "InputNode", "ComputedNode", "Graph", "Evaluation", "GraphError", "ValueOverride"]


class GraphError(ValueError):
    pass


class _Missing:
    _inst = None

    def __new__(cls):
        if cls._inst is None:
            cls._inst = super().__new__(cls)
        return cls._inst

    def __repr__(self) -> str:
        return "MISSING"

    def __bool__(self) -> bool:
        return False


MISSING = _Missing()

_ALLOWED = (Money, Decimal, int, str, bool, type(None))


def _check_value(node_id: str, value: Any) -> Any:
    if value is MISSING:
        return value
    if isinstance(value, float):
        raise GraphError(f"{node_id}: floats are not allowed; use Money or Decimal")
    if isinstance(value, (list, tuple)):
        return tuple(_check_value(node_id, v) for v in value)
    if not isinstance(value, _ALLOWED):
        raise GraphError(f"{node_id}: unsupported value type {type(value).__name__}")
    return value


@dataclass(frozen=True)
class Source:
    kind: str  # "document" | "import" | "preparer" | "prior_year" | "linked_return"
    reference: str  # document id, import batch hash, preparer id, prior return id
    page: int | None = None
    box: str | None = None

    def __post_init__(self) -> None:
        if self.kind not in {"document", "import", "preparer", "prior_year", "linked_return"}:
            raise GraphError(f"unknown source kind {self.kind!r}")
        if not self.reference:
            raise GraphError("source reference required")

    def describe(self) -> str:
        parts = [f"{self.kind}:{self.reference}"]
        if self.page is not None:
            parts.append(f"p{self.page}")
        if self.box:
            parts.append(f"box {self.box}")
        return " ".join(parts)


@dataclass(frozen=True)
class InputNode:
    id: str
    description: str = ""


@dataclass(frozen=True)
class ComputedNode:
    id: str
    deps: tuple[str, ...]
    formula: Callable[..., Any] = field(compare=False)
    citation: str
    formula_version: str = "1"
    description: str = ""
    allow_missing: bool = False  # formula receives MISSING instead of short-circuiting

    def __post_init__(self) -> None:
        if not self.citation or not self.citation.strip():
            raise GraphError(f"{self.id}: computed nodes need an authoritative citation")
        object.__setattr__(self, "deps", tuple(self.deps))


@dataclass(frozen=True)
class ValueOverride:
    node_id: str
    value: Any
    reason: str
    preparer: str

    def __post_init__(self) -> None:
        if len(self.reason.strip()) < 10 or not self.preparer.strip():
            raise GraphError("value overrides need a written reason and the preparer's identity")


class Graph:
    def __init__(self, nodes: Iterable[InputNode | ComputedNode] = (), *, version: str = "0") -> None:
        self.version = version
        self._nodes: dict[str, InputNode | ComputedNode] = {}
        for n in nodes:
            self.add(n)
        self._order: list[str] | None = None

    def add(self, node: InputNode | ComputedNode) -> None:
        if node.id in self._nodes:
            raise GraphError(f"duplicate node {node.id}")
        self._nodes[node.id] = node
        self._order = None

    def node(self, node_id: str) -> InputNode | ComputedNode:
        return self._nodes[node_id]

    @property
    def ids(self) -> list[str]:
        return sorted(self._nodes)

    def order(self) -> list[str]:
        """Stable topological order (Kahn's algorithm, ties broken by id)."""
        if self._order is not None:
            return self._order
        indeg: dict[str, int] = {}
        users: dict[str, list[str]] = {i: [] for i in self._nodes}
        for nid, n in self._nodes.items():
            deps = n.deps if isinstance(n, ComputedNode) else ()
            for d in deps:
                if d not in self._nodes:
                    raise GraphError(f"{nid} depends on unknown node {d}")
                users[d].append(nid)
            indeg[nid] = len(set(deps))
        import heapq

        ready = [i for i, k in indeg.items() if k == 0]
        heapq.heapify(ready)
        out = []
        while ready:
            nid = heapq.heappop(ready)
            out.append(nid)
            for u in sorted(set(users[nid])):
                indeg[u] -= 1
                if indeg[u] == 0:
                    heapq.heappush(ready, u)
        if len(out) != len(self._nodes):
            cyc = sorted(i for i, k in indeg.items() if k > 0)
            raise GraphError(f"dependency cycle among: {', '.join(cyc)}")
        self._order = out
        return out

    def dependents(self, node_id: str) -> set[str]:
        """All nodes that transitively depend on ``node_id``."""
        out: set[str] = set()
        frontier = [node_id]
        while frontier:
            cur = frontier.pop()
            for nid, n in self._nodes.items():
                if isinstance(n, ComputedNode) and cur in n.deps and nid not in out:
                    out.add(nid)
                    frontier.append(nid)
        return out

    def fingerprint(self) -> str:
        """Hash of the graph's structure, citations and formula versions."""
        spec = []
        for nid in self.ids:
            n = self._nodes[nid]
            if isinstance(n, ComputedNode):
                spec.append([nid, "c", list(n.deps), n.citation, n.formula_version])
            else:
                spec.append([nid, "i"])
        blob = json.dumps({"version": self.version, "nodes": spec}, sort_keys=True).encode()
        return hashlib.sha256(blob).hexdigest()

    def evaluate(self, inputs: Mapping[str, tuple[Any, Source]] | None = None,
                 overrides: Iterable[ValueOverride] = ()) -> "Evaluation":
        ev = Evaluation(self)
        for nid, (value, source) in (inputs or {}).items():
            ev.set_input(nid, value, source)
        for o in overrides:
            ev.set_override(o)
        ev.recompute()
        return ev


class Evaluation:
    def __init__(self, graph: Graph) -> None:
        self.graph = graph
        self.values: dict[str, Any] = {}
        self.sources: dict[str, Source] = {}
        self.overrides: dict[str, ValueOverride] = {}
        self._dirty: set[str] = set(graph.ids)
        self.computations = 0

    def set_input(self, node_id: str, value: Any, source: Source) -> None:
        node = self.graph.node(node_id)
        if not isinstance(node, InputNode):
            raise GraphError(f"{node_id} is computed; use a documented override instead")
        if not isinstance(source, Source):
            raise GraphError(f"{node_id}: every input needs a Source")
        self.values[node_id] = _check_value(node_id, value)
        self.sources[node_id] = source
        self._dirty |= {node_id} | self.graph.dependents(node_id)

    def clear_input(self, node_id: str) -> None:
        self.values.pop(node_id, None)
        self.sources.pop(node_id, None)
        self._dirty |= {node_id} | self.graph.dependents(node_id)

    def set_override(self, override: ValueOverride) -> None:
        node = self.graph.node(override.node_id)
        if not isinstance(node, ComputedNode):
            raise GraphError("only computed nodes can be overridden")
        self.overrides[override.node_id] = ValueOverride(override.node_id, _check_value(override.node_id, override.value),
                                                         override.reason, override.preparer)
        self._dirty |= {override.node_id} | self.graph.dependents(override.node_id)

    def recompute(self) -> None:
        for nid in self.graph.order():
            if nid not in self._dirty:
                continue
            node = self.graph.node(nid)
            if isinstance(node, InputNode):
                self.values.setdefault(nid, MISSING)
                continue
            if nid in self.overrides:
                self.values[nid] = self.overrides[nid].value
                continue
            args = [self.values.get(d, MISSING) for d in node.deps]
            if not node.allow_missing and any(a is MISSING for a in args):
                self.values[nid] = MISSING
                continue
            self.computations += 1
            self.values[nid] = _check_value(nid, node.formula(*args))
        self._dirty.clear()

    def __getitem__(self, node_id: str) -> Any:
        if self._dirty:
            self.recompute()
        return self.values[node_id]

    def trace(self, node_id: str) -> dict:
        """Explain a value: its citation, source or override, and its inputs."""
        if self._dirty:
            self.recompute()
        node = self.graph.node(node_id)
        value = self.values.get(node_id, MISSING)
        entry: dict[str, Any] = {"id": node_id, "value": _display(value)}
        if isinstance(node, InputNode):
            src = self.sources.get(node_id)
            entry["source"] = src.describe() if src else None
            return entry
        entry["citation"] = node.citation
        entry["formula_version"] = node.formula_version
        if node_id in self.overrides:
            o = self.overrides[node_id]
            entry["override"] = {"reason": o.reason, "preparer": o.preparer}
        entry["inputs"] = [self.trace(d) for d in node.deps]
        return entry

    def diagnostics(self) -> list[Diagnostic]:
        if self._dirty:
            self.recompute()
        out = []
        for nid in self.graph.order():
            node = self.graph.node(nid)
            if self.values.get(nid, MISSING) is MISSING:
                sev = Severity.INFO if isinstance(node, InputNode) else Severity.WARNING
                out.append(Diagnostic("MISSING", sev, f"{nid} has no value", nid))
            if nid in self.overrides:
                o = self.overrides[nid]
                out.append(Diagnostic("OVERRIDDEN", Severity.WARNING,
                                      f"{nid} overridden by {o.preparer}: {o.reason}", nid))
        return out


def _display(value: Any) -> Any:
    if value is MISSING:
        return None
    if isinstance(value, Money):
        return value.to_json()
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, tuple):
        return [_display(v) for v in value]
    return value
