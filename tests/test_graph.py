import pytest

from taxora.graph import MISSING, ComputedNode, Graph, GraphError, InputNode, Source, ValueOverride
from taxora.money import Money

# A synthetic toy graph. These are NOT tax rules; citations are placeholders.
CITE = "synthetic test rule"
SRC = Source("preparer", "prep-1")


def toy():
    return Graph([
        InputNode("a"),
        InputNode("b"),
        ComputedNode("sum", ("a", "b"), lambda a, b: a + b, CITE),
        ComputedNode("floor", ("sum",), lambda s: s.clamp_floor_zero(), CITE),
        ComputedNode("double", ("floor",), lambda f: f * 2, CITE),
    ], version="test-1")


def test_evaluates_in_dependency_order():
    ev = toy().evaluate({"a": (Money(5), SRC), "b": (Money(-8), SRC)})
    assert ev["sum"] == Money(-3)
    assert ev["floor"] == Money(0)
    assert ev["double"] == Money(0)


def test_missing_propagates_never_guessed():
    ev = toy().evaluate({"a": (Money(5), SRC)})
    assert ev["sum"] is MISSING and ev["double"] is MISSING
    codes = {(d.code, d.target) for d in ev.diagnostics()}
    assert ("MISSING", "b") in codes and ("MISSING", "double") in codes


def test_incremental_recompute_only_dirty():
    g = Graph([
        InputNode("x"), InputNode("y"),
        ComputedNode("fx", ("x",), lambda x: x + 1, CITE),
        ComputedNode("fy", ("y",), lambda y: y + 1, CITE),
    ])
    ev = g.evaluate({"x": (Money(1), SRC), "y": (Money(1), SRC)})
    assert ev.computations == 2
    ev.set_input("x", Money(10), SRC)
    assert ev["fx"] == Money(11)
    assert ev.computations == 3  # fy was not recomputed


def test_cycle_and_unknown_dep_detected():
    with pytest.raises(GraphError):
        Graph([ComputedNode("p", ("q",), lambda q: q, CITE), ComputedNode("q", ("p",), lambda p: p, CITE)]).order()
    with pytest.raises(GraphError):
        Graph([ComputedNode("p", ("nope",), lambda q: q, CITE)]).order()


def test_citation_and_source_required():
    with pytest.raises(GraphError):
        ComputedNode("c", (), lambda: 1, "")
    ev = toy().evaluate()
    with pytest.raises(GraphError):
        ev.set_input("a", Money(1), None)
    with pytest.raises(GraphError):
        ev.set_input("sum", Money(1), SRC)


def test_floats_rejected():
    g = Graph([InputNode("a"), ComputedNode("f", ("a",), lambda a: 0.5, CITE)])
    with pytest.raises(GraphError):
        g.evaluate({"a": (1.5, SRC)})
    with pytest.raises(GraphError):
        g.evaluate({"a": (Money(1), SRC)})


def test_override_documented_and_traced():
    ev = toy().evaluate({"a": (Money(5), Source("document", "doc-9", page=2, box="1")), "b": (Money(1), SRC)})
    ev.set_override(ValueOverride("floor", Money(100), "per signed client statement", "prep-1"))
    assert ev["double"] == Money(200)
    t = ev.trace("double")
    assert t["citation"] == CITE
    floor = t["inputs"][0]
    assert floor["override"]["preparer"] == "prep-1"
    assert floor["inputs"][0]["inputs"][0]["source"] == "document:doc-9 p2 box 1"
    assert any(d.code == "OVERRIDDEN" for d in ev.diagnostics())
    with pytest.raises(GraphError):
        ValueOverride("floor", Money(1), "short", "p")


def test_fingerprint_stable_and_sensitive():
    assert toy().fingerprint() == toy().fingerprint()
    g = toy()
    g2 = Graph([InputNode("a"), InputNode("b"),
                ComputedNode("sum", ("a", "b"), lambda a, b: a + b, CITE, formula_version="2"),
                ComputedNode("floor", ("sum",), lambda s: s, CITE),
                ComputedNode("double", ("floor",), lambda f: f * 2, CITE)], version="test-1")
    assert g.fingerprint() != g2.fingerprint()


def test_order_is_deterministic():
    g = toy()
    assert g.order() == ["a", "b", "sum", "floor", "double"]
