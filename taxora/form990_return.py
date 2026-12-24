"""Form 990 (2025) whole-return assembly: Parts I, IV-XII and Schedule O from the built parts.

Source (pinned): f990--2025.pdf. The parts are computed by the reviewed modules; this module feeds
one part's figures into the next and checks the ties the form prints:
  - Part I line 3 = Part VI line 1a; line 4 = Part VI line 1b; line 5 = Part V line 2a;
    line 6 = volunteers (entered); lines 7a-22 come from Parts VIII-X (``form990.form990``).
  - Part IV amounts are taken from Parts VIII, IX and X: Part X column (B) lines 5, 10a (any amount
    reported for land, buildings and equipment), 12, 13, 15, 16, 21, 22, 25; Part VIII lines 1c, 8a,
    9a; Part IX column (A) lines 1, 2, 6, 11e. Part IX line 3 combines grants to foreign
    organizations and to foreign individuals, so the caller splits it and the split must add up.
  - Part IV line 23 (Schedule J) must agree with Part VII Section A lines 3, 4 and 5 ("Did the
    organization list ... any former officer ...", "... greater than $150,000", "... any person
    who received or accrued compensation from any unrelated organization").
  - Schedule O must hold every explanation that Parts V, VI and XII call for.
  - Part III (Statement of Program Service Accomplishments): lines 4a-4c are the three largest
    program services and 4d the others, each with expenses, grants included in them and revenue;
    line 4e = total program service expenses. For section 501(c)(3) and 501(c)(4) organizations
    (Part IX in all columns) line 4e must equal Part IX line 25 column (B), and total grants on
    4a-4d can't exceed Part IX lines 1-3 column (B) (i990 2025, Part III lines 4a-4e). A Yes on
    line 2 or 3 and any line 4d amount need Schedule O.
Not built: Part II (the signature block; nothing to compute), Schedules A-R themselves (Part IV only lists which are required),
and printing. A broken tie raises ValueError; nothing is adjusted to force a tie.
"""
from decimal import Decimal

from taxora.form990 import form990
from taxora.form990_part4 import part4
from taxora.form990_part5_part6 import part5, part6
from taxora.form990_part7 import section_a, section_b
from taxora.form990_part12 import part12
from taxora.form990_schedule_o import schedule_o
from taxora.money import money

ZERO = Decimal("0.00")
FORM = "Form 990"


def _amt(label, value):
    amount = money(value if isinstance(value, str) else str(value))
    if amount < ZERO:
        raise ValueError(f"Form 990 {label} can't be negative.")
    return amount


def _count(label, value):
    if type(value) is not int or value < 0:
        raise ValueError(f"Form 990 {label} must be a whole number of 0 or more.")
    return value


def _refs(notes):
    return [note.split(":", 1)[0].strip() for note in notes]


def part3(*, mission, line2, line3, programs, other, all_columns):
    """Form 990 Part III. programs: up to three dicts {expenses, grants, revenue} (4a-4c);
    other: the same for line 4d."""
    if not isinstance(mission, str) or not mission.strip():
        raise ValueError("Form 990 Part III line 1 needs the organization's mission.")
    for label, answer in (("2", line2), ("3", line3)):
        if not isinstance(answer, bool):
            raise ValueError(f"Form 990 Part III line {label} needs a Yes or No answer.")
    if not isinstance(programs, list) or len(programs) > 3:
        raise ValueError("Form 990 Part III lines 4a-4c take at most three program services.")
    rows = {}
    for key, row in list(zip(("4a", "4b", "4c"), programs)) + [("4d", other)]:
        if not isinstance(row, dict):
            raise ValueError(f"Form 990 Part III line {key} needs expenses, grants and revenue.")
        r = {k: _amt(f"Part III line {key} {k}", row.get(k, "0")) for k in ("expenses", "grants", "revenue")}
        if r["grants"] > r["expenses"]:
            raise ValueError(f"Form 990 Part III line {key}: grants are included in expenses and "
                             "can't be more.")
        rows[key] = r
    expenses = [r["expenses"] for k, r in rows.items() if k != "4d"]
    if expenses != sorted(expenses, reverse=True):
        raise ValueError("Form 990 Part III lines 4a-4c list the largest program services first, "
                         "by expenses.")
    out = {"1": mission.strip(), "2": line2, "3": line3, **rows,
           "4e": sum((r["expenses"] for r in rows.values()), ZERO),
           "grants": sum((r["grants"] for r in rows.values()), ZERO),
           "all_columns": all_columns}
    notes = []
    if line2:
        notes.append("Part III line 2")
    if line3:
        notes.append("Part III line 3")
    if any(rows["4d"].values()):
        notes.append("Part III line 4d")
    out["schedule_o"] = notes
    return out


def build_form990(*, core, part3_inputs, part4_answers, part9_line3_foreign_orgs, part9_line3_foreign_individuals,
                  part5_inputs, part6_inputs, part7_section_a, part7_section_b, part12_inputs,
                  volunteers, schedule_o_entries, reviewed, name=None, ein=None):
    """core: keyword arguments for ``form990.form990`` (Parts VIII-XI and I).
    part5_inputs, part6_inputs, part12_inputs, part7_section_a, part7_section_b: keyword arguments
    for those parts without ``reviewed``. schedule_o_entries: (reference, text) pairs."""
    if reviewed is not True:
        raise ValueError("Form 990 return assembly requires an explicitly reviewed input set.")
    c = form990(**core)
    p8, p9, p10 = c["part8"], c["part9"], c["part10"]
    if not isinstance(part3_inputs, dict) or "all_columns" in part3_inputs:
        raise ValueError("Form 990 Part III inputs are a dict without all_columns (it comes from the "
                         "Part IX core).")
    p3 = part3(**part3_inputs, all_columns=bool(core.get("all_columns")))
    if p3["all_columns"]:
        if p3["4e"] != p9["25"]["B"]:
            raise ValueError("Form 990 Part III line 4e must equal Part IX line 25 column (B) for a "
                             "section 501(c)(3) or 501(c)(4) organization.")
        grants_b = sum((p9[k].get("B", ZERO) for k in ("1", "2", "3")), ZERO)
        if p3["grants"] > grants_b:
            raise ValueError("Form 990 Part III grants can't be more than Part IX lines 1-3 "
                             "column (B).")

    foreign_orgs = _amt("Part IX line 3 foreign organizations", part9_line3_foreign_orgs)
    foreign_ind = _amt("Part IX line 3 foreign individuals", part9_line3_foreign_individuals)
    if foreign_orgs + foreign_ind != p9["3"]["A"]:
        raise ValueError("Form 990 Part IX line 3: the foreign organizations and foreign "
                         "individuals amounts must add up to column (A).")
    b = p10["B"]
    amounts = {"5": b["5"], "10": b["10a"], "12": b["12"], "13": b["13"], "15": b["15"],
               "16": b["16"], "21": b["21"], "22": b["22"], "25": b["25"],
               "1c": p8["1c"], "8a": p8["8"]["a"], "9a": p8["9"]["a"],
               "1": p9["1"]["A"], "2": p9["2"]["A"], "3_foreign_orgs": foreign_orgs,
               "3_foreign_individuals": foreign_ind, "6": p9["6"]["A"], "11e": p9["11e"]["A"]}
    p4 = part4(answers=part4_answers, amounts={k: str(v) for k, v in amounts.items()}, reviewed=True)

    p5 = part5(**part5_inputs, reviewed=True)
    p6 = part6(**part6_inputs, reviewed=True)
    p7a = section_a(**part7_section_a, reviewed=True)
    p7b = section_b(**part7_section_b, reviewed=True)
    if p4["answers"]["23"] != bool(p7a["part_iv_line_23"]):
        raise ValueError("Form 990 Part IV line 23 must agree with Part VII Section A lines 3, 4 "
                         "and 5 (Schedule J).")
    p12 = part12(**part12_inputs, reviewed=True)

    part1 = dict(c["part1"])
    part1.update({"3": p6["part1_line3"], "4": p6["part1_line4"], "5": p5["part1_line5"],
                  "6": _count("Part I line 6 (volunteers)", volunteers)})
    required = p3["schedule_o"] + _refs(p5["schedule_o"]) + _refs(p6["schedule_o"]) + _refs(
        p12["schedule_o_explanations"])
    o = schedule_o(form="990", entries=schedule_o_entries, required=required, name=name, ein=ein,
                   reviewed=True)
    return {"form": FORM, "tax_year": 2025, "part1": part1, "part3": p3, "part4": p4, "part5": p5, "part6": p6,
            "part7": {"section_a": p7a, "section_b": p7b}, "part8": p8, "part9": p9,
            "part10": p10, "part11": c["part11"], "part12": p12, "schedule_o": o,
            "required_schedules": p4["schedules"]}
