"""One path from entered data to an assembled 2025 Form 1065 return set (text preview).

Joins the pieces Taxora already builds, in order:

1. Page 1 lines 1a-23 from taxora.form1065_chain.compute, and lines 24-32a from
   taxora.form1065_chain_print.tax_and_payment.
2. The reviewed partner allocation workpaper (taxora.partnership_workpapers.allocate),
   which must use the same page 1 line 23 and list the same partners as header item I.
3. Schedule K from the allocation's Schedule K figures, moved to the printed line numbers
   (K-1 box 13 codes A and B are both cash contributions, line 13a; code H is investment
   interest expense, line 13c; box 18 codes A-C are lines 18a-18c; box 19 code A is
   line 19a). Lines the allocation does not carry come from `schedule_k_other_lines`.
   In this path each of them must be zero, except lines 3a and 3b, which must add to 3c.
4. One Schedule K-1 per partner from the allocation. A K-1 box whose Schedule K lines are
   all zero is entered as 0.00 or, for a coded or checkbox box, as reviewed "none".
5. With `section_199a`, each K-1's box 20 code Z statement from
   taxora.partnership_199a_statement (box 20 prints STMT and the statements follow).
6. Schedule B, the Analysis of Net Income (Loss), Schedules L, M-1 and M-2, and the
   package checks in taxora.form1065_package.

Nothing is inferred beyond those steps. What this path cannot finish yet is returned in
`open_items` and keeps `ready_for_review` False. The result is never a filing
authorization: `can_file` stays False until a fileable copy and e-file path exist.
"""
from decimal import Decimal

from .form1065_chain import compute as compute_page1
from .form1065_chain_print import build_k1_print, build_page1_print
from .form1065_header import header as build_header
from .form1065_package import assemble
from .form1065_schedule_b import schedule_b as build_schedule_b
from .form1065_schedule_b10 import question_10
from .form1065_schedule_k_print import CAPTIONS as K_CAPTIONS, analysis, schedule_k
from .form1065_schedule_print import schedule_l_print, schedule_m1_print, schedule_m2_print
from .individual_payroll import WorkpaperError
from .money import money
from .partnership_workpapers import allocate
from . import partnership_199a_statement as qbi_statement

ZERO = Decimal("0.00")
ROOT = {"header", "page1", "tax_payment", "schedule_b", "allocation", "schedule_k_other_lines", "net_income_analysis"}
OPTIONAL = {"schedule_l", "schedule_m1", "schedule_m2", "item_l", "page1_attachments", "section_199a"}

# Allocation key -> Schedule K printed line. 13A and 13B both feed 13a.
DIRECT = {"1": "1", "2": "2", "3": "3c", "4a": "4a", "4b": "4b", "4c": "4c", "5": "5", "6a": "6a",
          "6b": "6b", "6c": "6c", "7": "7", "8": "8", "9a": "9a", "10": "10", "12": "12",
          "13A": "13a", "13B": "13a", "13H": "13c", "18A": "18a", "18B": "18b", "18C": "18c",
          "19A": "19a"}
NOT_ON_K = {"19D"}
FROM_ALLOCATION = set(DIRECT.values())
OTHER_LINES = tuple(k for k in K_CAPTIONS if k not in FROM_ALLOCATION)

# K-1 boxes filled in this path when their Schedule K lines are all zero.
K1_ZERO_AMOUNT = {"9b": ("9b",), "9c": ("9c",)}
K1_NONE = {"11": ("11",), "15": ("15a", "15b", "15c", "15d", "15e", "15f"),
           "16": (), "17": ("17a", "17b", "17c", "17d", "17e", "17f"), "21": ("21",),
           "22": (), "23": ()}
SE_LINES = ("14a", "14b", "14c")
INFO_LINES = ("20a", "20b", "20c")


def _dec(value):
    return value if isinstance(value, Decimal) else money(value)


def _need(q, key, kind):
    if key not in q or type(q[key]) is not kind:
        raise WorkpaperError(f"The Form 1065 return input needs {key}.")
    return q[key]


def schedule_k_from_allocation(result, other_lines):
    """Return (Schedule K model, review notes) from an allocation result."""
    candidates = result["schedule_k_candidates"]
    unknown = set(candidates) - set(DIRECT) - NOT_ON_K
    if unknown:
        raise WorkpaperError(f"Allocation Schedule K item {sorted(unknown)[0]} has no Schedule K line in this path.")
    if type(other_lines) is not dict or set(other_lines) != set(OTHER_LINES):
        raise WorkpaperError("schedule_k_other_lines needs exactly these lines: " + ", ".join(OTHER_LINES) + ".")
    amounts = {}
    for key, line in DIRECT.items():
        if key in candidates:
            amounts[line] = amounts.get(line, ZERO) + money(candidates[key])
    for line, value in other_lines.items():
        amount = money(value)
        if line not in ("3a", "3b") and amount != ZERO:
            raise WorkpaperError(f"Schedule K line {line} is not built in the return path yet; it must be zero.")
        amounts[line] = amount
    notes = []
    if money(candidates.get("19D", "0")) != ZERO:
        notes.append("K-1 box 19 code D (deemed distributions from decreases in liability shares) is "
                     "printed on the K-1s; where it goes on Schedule K is not confirmed from the "
                     "instructions yet, so Schedule K line 19a shows code A only.")
    model = schedule_k({k: f"{v:.2f}" for k, v in amounts.items()})
    return model, notes


def build(q):
    """Return the assembled return set and its gates."""
    if type(q) is not dict or not ROOT <= set(q) or set(q) - ROOT - OPTIONAL:
        raise WorkpaperError("The Form 1065 return input has missing or unknown parts.")
    page1_inputs = _need(q, "page1", dict)
    page1_values = compute_page1(**page1_inputs)
    page1 = build_page1_print(page1_inputs, q.get("page1_attachments"), _need(q, "tax_payment", dict))

    alloc = _need(q, "allocation", dict)
    if set(alloc) != {"workpaper", "digest"}:
        raise WorkpaperError("allocation needs the reviewed workpaper and its digest.")
    workpaper = alloc["workpaper"]
    result = allocate(workpaper, alloc["digest"])
    if money(workpaper["page1_line23"]["amount"]) != page1_values["23"]:
        raise WorkpaperError("The allocation's page 1 line 23 does not equal the computed page 1 line 23.")

    head = build_header(_need(q, "header", dict))
    partners = set(result["owners"])
    if set(head["partners"]) != partners:
        raise WorkpaperError("Header item I partners must be the allocation's partners.")

    b = _need(q, "schedule_b", dict)
    if set(b) != {"answers", "question_10"} or type(b["question_10"]) is not dict:
        raise WorkpaperError("schedule_b needs answers and question_10.")
    sched_b = build_schedule_b(b["answers"], question_10(**b["question_10"]))

    k_model, notes = schedule_k_from_allocation(result, _need(q, "schedule_k_other_lines", dict))
    k_values = k_model["values"]
    net_income = analysis(k_model, _need(q, "net_income_analysis", dict))

    open_items = list(notes)
    general_individuals = sum((_dec(net_income["line2"]["general"][c])
                               for c in ("individual_active", "individual_passive")), ZERO)
    se_open = general_individuals != ZERO and all(k_values[k] == ZERO for k in SE_LINES)
    if se_open:
        open_items.append("Self-employment earnings (Schedule K line 14a, K-1 box 14) for individual "
                          "general partners are not computed yet.")
    qbi = None
    if "section_199a" in q:
        s199a = q["section_199a"]
        if type(s199a) is not dict or set(s199a) != {"workpaper", "digest"}:
            raise WorkpaperError("section_199a needs the reviewed workpaper and its digest.")
        qbi = qbi_statement.calculate(s199a["workpaper"], s199a["digest"])
        if set(qbi["statements"]) != partners:
            raise WorkpaperError("The Section 199A statement must cover the allocation's partners.")
        if any(k_values[k] != ZERO for k in INFO_LINES):
            raise WorkpaperError("Schedule K lines 20a-20c are not built in the return path yet.")
    qbi_open = qbi is None and k_values["1"] != ZERO
    if qbi_open:
        open_items.append("Section 199A information for the K-1s (box 20, code Z statement) is not wired "
                          "into the return path yet.")

    item_l = q.get("item_l", {})
    if type(item_l) is not dict or set(item_l) - partners:
        raise WorkpaperError("item_l is keyed by partner.")
    k1s = {}
    for partner, owner in result["owners"].items():
        amounts = dict(owner["box_candidates"])
        for box, lines in K1_ZERO_AMOUNT.items():
            if all(k_values[k] == ZERO for k in lines):
                amounts[box] = "0.00"
        none = [box for box, lines in K1_NONE.items() if all(k_values[k] == ZERO for k in lines)]
        if not se_open and all(k_values[k] == ZERO for k in SE_LINES):
            none.append("14")
        if qbi is None and not qbi_open and all(k_values[k] == ZERO for k in INFO_LINES):
            none.append("20")
        k1s[partner] = build_k1_print(amounts, item_l=item_l.get(partner), none_reported=none,
                                      statements=("20Z",) if qbi is not None else ())

    sched_l = schedule_l_print(**q["schedule_l"]) if "schedule_l" in q else None
    sched_m1 = schedule_m1_print(**q["schedule_m1"]) if "schedule_m1" in q else None
    sched_m2 = schedule_m2_print(**q["schedule_m2"]) if "schedule_m2" in q else None
    if sched_l is not None and sched_m2 is not None:
        capital = next(r for r in sched_l["rows"] if r["line"] == "21")
        if _dec(capital["b"] or ZERO) != sched_m2["lines"]["1"]:
            open_items.append("Schedule M-2 line 1 does not equal Schedule L line 21, column (b).")
        if _dec(capital["d"] or ZERO) != sched_m2["lines"]["9"]:
            open_items.append("Schedule M-2 line 9 does not equal Schedule L line 21, column (d).")

    package = assemble(header=head, page1=page1, schedule_b=sched_b, k1s=k1s, schedule_k=k_model,
                       net_income_analysis=net_income, schedule_l=sched_l, schedule_m1=sched_m1,
                       schedule_m2=sched_m2)
    text = package["text"]
    if qbi is not None:
        text += "\n" + "\n".join(qbi_statement.render_text(qbi, p) for p in sorted(partners))
    if open_items:
        text += "\nNot finished in this return path:\n" + "\n".join("- " + item for item in open_items)
    return {"schema": "taxora/form1065-return-preview/1", "text": text,
            "complete": package["complete"], "open_parts": package["open_parts"],
            "open_items": open_items, "attachments": package["attachments"],
            "ready_for_review": package["complete"] and not open_items,
            "can_file": False, "page1_line23": f"{page1_values['23']:.2f}",
            "allocation_diagnostics": result["diagnostics"]}
