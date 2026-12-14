"""Form 1065, U.S. Return of Partnership Income: page 1, Schedule K, the
Analysis of Net Income (Loss), and Schedules L, M-1 and M-2.

Line labels and thresholds come from the year package, copied from the
year's Form 1065. Every amount the form asks the partnership to enter is
an input; every amount the form computes ("Subtract", "Add", "Combine")
is a cited formula here. Self-employment earnings (Schedule K line 14a)
and credits stay inputs for now.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from ..coverage import CoverageEntry, CoverageLevel
from ..diagnostics import Diagnostic, Severity
from ..graph import MISSING, ComputedNode, Evaluation, Graph, InputNode
from ..money import Money
from ._packages import load_json, years_with

__all__ = ["load", "build_graph", "diagnostics", "due_date", "coverage_entries", "COMPUTED"]

FILE = "partnership_1065.json"
V = "1"

# Lines the form computes; everything else in the labels is an input.
COMPUTED = {
    "p1_1c", "p1_3", "p1_8", "p1_16c", "p1_22", "p1_23", "p1_28", "p1_31", "p1_32",
    "k_1", "k_3c", "k_4c", "anl_1",
    "m1_5", "m1_8", "m1_9", "m2_5", "m2_8", "m2_9",
    "l_14_boy", "l_22_boy", "l_14_eoy", "l_22_eoy",
}
L_ASSETS = ["1", ("2a", "2b"), "3", "4", "5", "6", "7a", "7b", "8", ("9a", "9b"), ("10a", "10b"), "11",
            ("12a", "12b"), "13"]
L_LIABS = ["15", "16", "17", "18", "19a", "19b", "20", "21"]
K_INCOME = ["k_1", "k_2", "k_3c", "k_4c", "k_5", "k_6a", "k_7", "k_8", "k_9a", "k_10", "k_11"]
K_DEDUCT = ["k_12", "k_13a", "k_13b", "k_13c", "k_13d", "k_13e", "k_21"]


def load(year: int) -> tuple[dict, str]:
    data, pkg = load_json(year, FILE)
    if data["tax_year"] != year or data["form"] != "1065":
        raise ValueError("package does not hold Form 1065 for this year")
    return data, pkg.package_hash


def input_ids(year: int) -> list[str]:
    d, _ = load(year)
    ids = []
    for prefix, part in (("p1", "page1"), ("k", "schedule_k"), ("m1", "schedule_m1"), ("m2", "schedule_m2")):
        ids += [f"{prefix}_{n}" for n in d["labels"][part] if f"{prefix}_{n}" not in COMPUTED]
    for n in d["labels"]["schedule_l"]:
        for col in ("boy", "eoy"):
            if f"l_{n}_{col}" not in COMPUTED:
                ids.append(f"l_{n}_{col}")
    return ids


def build_graph(year: int) -> Graph:
    d, h = load(year)
    form = d["sources"][f"f1065-{year}"]

    def total(*xs):
        return Money.sum(xs)

    def c(nid, deps, f, where):
        return ComputedNode(nid, tuple(deps), f, f"{form}, {where}", V)

    def l_total(col, parts):
        deps, signs = [], []
        for p in parts:
            if isinstance(p, tuple):
                deps += [f"l_{p[0]}_{col}", f"l_{p[1]}_{col}"]
                signs += [1, -1]
            else:
                deps.append(f"l_{p}_{col}")
                signs.append(1)
        return deps, lambda *xs: Money.sum(x if s > 0 else -x for x, s in zip(xs, signs))

    p1_deductions = ["p1_9", "p1_10", "p1_11", "p1_12", "p1_13", "p1_14", "p1_15", "p1_16c", "p1_17", "p1_18",
                     "p1_19", "p1_20", "p1_21"]
    nodes = [InputNode(i) for i in input_ids(year)] + [
        c("p1_1c", ("p1_1a", "p1_1b"), lambda a, b: a - b, "page 1, line 1c"),
        c("p1_3", ("p1_1c", "p1_2"), lambda a, b: a - b, "page 1, line 3"),
        c("p1_8", ("p1_3", "p1_4", "p1_5", "p1_6", "p1_7"), total, "page 1, line 8"),
        c("p1_16c", ("p1_16a", "p1_16b"), lambda a, b: a - b, "page 1, line 16c"),
        c("p1_22", p1_deductions, total, "page 1, line 22"),
        c("p1_23", ("p1_8", "p1_22"), lambda a, b: a - b, "page 1, line 23"),
        c("p1_28", ("p1_24", "p1_25", "p1_26", "p1_27"), total, "page 1, line 28"),
        c("p1_31", ("p1_28", "p1_29", "p1_30"), lambda due, e, p: (due - e - p).clamp_floor_zero(), "page 1, line 31"),
        c("p1_32", ("p1_28", "p1_29", "p1_30"), lambda due, e, p: (e + p - due).clamp_floor_zero(), "page 1, line 32"),
        c("k_1", ("p1_23",), lambda x: x, "Schedule K, line 1"),
        c("k_3c", ("k_3a", "k_3b"), lambda a, b: a - b, "Schedule K, line 3c"),
        c("k_4c", ("k_4a", "k_4b"), total, "Schedule K, line 4c"),
        c("anl_1", K_INCOME + K_DEDUCT, lambda *xs: Money.sum(xs[:len(K_INCOME)]) - Money.sum(xs[len(K_INCOME):]),
          "Analysis of Net Income (Loss) per Return, line 1"),
        c("m1_5", ("m1_1", "m1_2", "m1_3", "m1_4a", "m1_4b", "m1_4other"), total, "Schedule M-1, line 5"),
        c("m1_8", ("m1_6a", "m1_6other", "m1_7a", "m1_7other"), total, "Schedule M-1, line 8"),
        c("m1_9", ("m1_5", "m1_8"), lambda a, b: a - b, "Schedule M-1, line 9"),
        c("m2_5", ("m2_1", "m2_2a", "m2_2b", "m2_3", "m2_4"), total, "Schedule M-2, line 5"),
        c("m2_8", ("m2_6a", "m2_6b", "m2_7"), total, "Schedule M-2, line 8"),
        c("m2_9", ("m2_5", "m2_8"), lambda a, b: a - b, "Schedule M-2, line 9"),
    ]
    for col in ("boy", "eoy"):
        deps, f = l_total(col, L_ASSETS)
        nodes.append(c(f"l_14_{col}", deps, f, "Schedule L, line 14"))
        nodes.append(c(f"l_22_{col}", [f"l_{n}_{col}" for n in L_LIABS], total, "Schedule L, line 22"))
    return Graph(nodes, version=f"us-1065-{year}-{h[:12]}")


def schedules_lm_required(year: int, total_receipts: Money, total_assets_eoy: Money, k1s_timely: bool,
                          files_m3: bool) -> bool:
    """False only when all four Schedule B question 4 conditions are met."""
    q = load(year)[0]["schedule_b_q4"]
    small = (total_receipts < Money(q["receipts_below"]) and total_assets_eoy < Money(q["assets_below"])
             and k1s_timely and not files_m3)
    return not small


def diagnostics(year: int, ev: Evaluation, lm_required: bool = True) -> list[Diagnostic]:
    form = load(year)[0]["sources"][f"f1065-{year}"]
    out: list[Diagnostic] = []

    def cmp(a, b, code, msg, sev=Severity.CRITICAL):
        va, vb = ev[a], ev[b]
        if va is MISSING or vb is MISSING:
            return
        if va != vb:
            out.append(Diagnostic(code, sev, f"{msg}: {va} vs {vb}.", a, citation=form))

    if ev["k_6b"] is not MISSING and ev["k_6a"] is not MISSING and ev["k_6b"] > ev["k_6a"]:
        out.append(Diagnostic("K_QUALIFIED_DIVIDENDS", Severity.ERROR,
                              "Qualified dividends exceed ordinary dividends.", "k_6b", citation=form))
    cmp("k_4c", "p1_10", "K_GUARANTEED_PAYMENTS",
        "Schedule K guaranteed payments differ from page 1 line 10 (allowed only when some are capitalized "
        "or deducted elsewhere)", Severity.WARNING)
    if lm_required:
        cmp("m1_9", "anl_1", "M1_MISMATCH", "Schedule M-1 line 9 must equal Analysis of Net Income line 1")
        cmp("l_14_eoy", "l_22_eoy", "L_OUT_OF_BALANCE", "Schedule L end-of-year totals differ")
        cmp("l_14_boy", "l_22_boy", "L_OUT_OF_BALANCE_BOY", "Schedule L beginning-of-year totals differ")
        cmp("m2_9", "l_21_eoy", "M2_VS_L", "Schedule M-2 ending capital differs from Schedule L line 21",
            Severity.ERROR)
        cmp("m2_1", "l_21_boy", "M2_BOY_VS_L", "Schedule M-2 beginning capital differs from Schedule L line 21",
            Severity.ERROR)
    return out


def due_date(year: int, year_end: date) -> date:
    due = load(year)[0]["due"]
    m = year_end.month + due["month_after_year_end"]
    return date(year_end.year + (m - 1) // 12, (m - 1) % 12 + 1, due["day"])


def coverage_entries() -> list[CoverageEntry]:
    out = []
    for y in years_with(FILE):
        d, h = load(y)
        out.append(CoverageEntry(y, "US", "1065", CoverageLevel.IN_DEVELOPMENT, tuple(d["sources"].values()),
                                 "Page 1, Schedule K, Analysis of Net Income, Schedules L, M-1, M-2 arithmetic; "
                                 "K-1s, K-2/K-3, M-3, SE earnings and other schedules not yet complete"))
    return out
