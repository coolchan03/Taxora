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
Schedules D (Parts V, VI, XI, XII), F (Parts I-IV; Parts II and III must total the Part IX line 3
split), G (Parts II, III), H (Part I line 7 and Part II, against Part IX line 25 column (A)), I (Parts II,
III), L (Parts I-IV), M, N and R Part VI are figured when given in
``schedules``, each fed the return's own figures: Part X lines 10a-10c, Part I lines 12 and 18, Part IX
lines 1 and 2 column (A), Part VIII lines 1g and 12, Part X lines 5, 6, 16, 22 and 26, the Part IV
answers on lines 31 and 32, and for Schedule G Part VIII lines 9a, 9b and 9c, which
Part III line 1 column (d), line 7 and line 8 must equal (i990sg Rev. 12-2024, Part III TIP). Schedule G
Part II lists only events over $5,000, so its line 3 column (d) can't be more than Part VIII line 8a and
its line 2 can't be more than line 1c. A required part that this assembly figures but wasn't
given is listed in ``required_not_figured`` (by Part IV line; line 12a needs both Parts XI and XII, and lines
21 and 22 cover Schedule I Part I only by the separate narrative); every other required schedule part is
listed in ``required_outside_this_return``.
Not built: Part II (the signature block; nothing to compute), the other Schedules A-R in this assembly,
and printing. A broken tie raises ValueError; nothing is adjusted to force a tie.
"""
from decimal import Decimal

from taxora.form990 import form990
from taxora.form990_part4 import part4
from taxora.form990_part5_part6 import part5, part6
from taxora.form990_part7 import section_a, section_b
from taxora.form990_part12 import part12
from taxora import form990_schedule_d as sched_d
from taxora import form990_schedule_g as sched_g
from taxora import form990_schedule_i as sched_i
from taxora.form990_schedule_m import schedule_m as sched_m
from taxora import form990_schedule_l as sched_l
from taxora import form990_schedule_r as sched_r
from taxora.form990_schedule_n import schedule_n as sched_n
from taxora import form990_schedule_f as sched_f
from taxora import form990_schedule_h_parts1_3 as sched_h
from taxora import form990_schedule_j as sched_j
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
                  volunteers, schedule_o_entries, reviewed, name=None, ein=None, schedules=None):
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
    figured = _schedules(schedules, part1=part1, p8=p8, p9=p9, p10=p10, p4=p4,
                         foreign=(foreign_orgs, foreign_ind), part7_persons=part7_section_a["persons"],
                         all_columns=bool(core.get("all_columns")))
    required_not_figured = [s for s in p4["schedules"]
                            if s["line"] in LINE_KEYS and not LINE_KEYS[s["line"]] <= set(figured)]
    figured_elsewhere = [s for s in p4["schedules"] if s["line"] not in LINE_KEYS and s["schedule"] != "O"]
    return {"form": FORM, "tax_year": 2025, "part1": part1, "schedules": figured,
            "required_not_figured": required_not_figured, "required_outside_this_return": figured_elsewhere, "part3": p3, "part4": p4, "part5": p5, "part6": p6,
            "part7": {"section_a": p7a, "section_b": p7b}, "part8": p8, "part9": p9,
            "part10": p10, "part11": c["part11"], "part12": p12, "schedule_o": o,
            "required_schedules": p4["schedules"]}


# Part IV line -> the schedule keys that complete it here (Part IV lists the schedule part per line).
LINE_KEYS = {"10": {"D_part5"}, "11a": {"D_part6"}, "12a": {"D_part11", "D_part12"}, "18": {"G_part2"}, "19": {"G_part3"},
             "21": {"I_part2"}, "22": {"I_part3"}, "29": {"M"}, "30": {"M"},
             "25a": {"L"}, "25b": {"L"}, "26": {"L"}, "27": {"L_part3"}, "28a": {"L_part4"}, "28b": {"L_part4"},
             "28c": {"L_part4"}, "31": {"N"}, "32": {"N"}, "37": {"R_part6"},
             "23": {"J_part1_and_3", "J_part2"}, "14b": {"F_part1", "F_part4"}, "15": {"F_part2", "F_part4"}, "16": {"F_part3", "F_part4"}}
SCHEDULE_KEYS = ("D_part5", "D_part6", "D_part11", "D_part12", "G_part2", "G_part3", "I_part2", "I_part3", "M",
                 "L", "L_part3", "L_part4", "N", "R_part6", "F_part1", "F_part2", "F_part3", "F_part4",
                 "H_part1", "H_part2", "J_part1_and_3", "J_part2")


def _schedules(schedules, *, part1, p8, p9, p10, p4, foreign, part7_persons, all_columns):
    if schedules is None:
        return {}
    if type(schedules) is not dict or not set(schedules) <= set(SCHEDULE_KEYS):
        raise ValueError("Form 990 schedules takes only " + ", ".join(SCHEDULE_KEYS) + ".")
    for key, value in schedules.items():
        if type(value) is not dict or "reviewed" in value:
            raise ValueError(f"Form 990 {key}: give its inputs as a dict, without reviewed (the return's applies).")
    out = {}
    b = p10["B"]
    s = schedules
    if "D_part5" in s:
        out["D_part5"] = sched_d.part5(**s["D_part5"], reviewed=True)
    if "D_part6" in s:
        out["D_part6"] = sched_d.part6(**s["D_part6"], form990_10a=str(b["10a"]), form990_10b=str(b["10b"]),
                                       form990_10c_b=str(b["10c"]), reviewed=True)
    if "D_part11" in s:
        out["D_part11"] = sched_d.part11(**s["D_part11"], form990_part1_line12=str(part1["12"]), reviewed=True)
    if "D_part12" in s:
        out["D_part12"] = sched_d.part12(**s["D_part12"], form990_part1_line18=str(part1["18"]), reviewed=True)
    if "G_part2" in s:
        g2 = out["G_part2"] = sched_g.part2(**s["G_part2"], reviewed=True)
        if g2["line3_total"] > p8["8"]["a"] or g2["line2_total"] > p8["1c"]:
            raise ValueError("Schedule G Part II lists only events over $5,000, so its gross income (line 3) and "
                             "contributions (line 2) can't be more than Form 990 Part VIII lines 8a and 1c.")
    if "G_part3" in s:
        g3 = out["G_part3"] = sched_g.part3(**s["G_part3"], reviewed=True)
        if (g3["line1_total"], g3["line7"], g3["line8"]) != (p8["9"]["a"], p8["9"]["b"], p8["9"]["c"]):
            raise ValueError("Schedule G Part III line 1 column (d), line 7 and line 8 must equal Form 990 "
                             "Part VIII lines 9a, 9b and 9c.")
    if "I_part2" in s:
        out["I_part2"] = sched_i.part2(**s["I_part2"], form990_part9_line1_a=str(p9["1"]["A"]), reviewed=True)
    if "I_part3" in s:
        out["I_part3"] = sched_i.part3(**s["I_part3"], form990_part9_line2_a=str(p9["2"]["A"]), reviewed=True)
    if "M" in s:
        out["M"] = sched_m(**s["M"], part8_line_1g=str(p8["1g"]), reviewed=True)
    if "L" in s:
        out["L"] = sched_l.schedule_l(**s["L"], part_x_lines={k: str(b[k]) for k in ("5", "6", "22")},
                                      part2_required=p4["answers"]["26"], reviewed=True)
    if "L_part3" in s:
        out["L_part3"] = sched_l.part3(**s["L_part3"], reviewed=True)
    if "L_part4" in s:
        out["L_part4"] = sched_l.part4(**s["L_part4"], total_revenue=str(p8["12"]["A"]), reviewed=True)
    if "N" in s:
        a = p4["answers"]
        out["N"] = sched_n(**s["N"], part4_line31=a["31"], part4_line32=a["32"],
                           part10_eoy_total_assets=str(b["16"]), part10_eoy_total_liabilities=str(b["26"]),
                           reviewed=True)
    if "F_part1" in s:
        out["F_part1"] = sched_f.part1(**s["F_part1"], reviewed=True)
    if "F_part2" in s:
        f2 = out["F_part2"] = sched_f.part2(**s["F_part2"], reviewed=True)
        total = sum((r["cash"] + r["noncash"] for r in f2["rows"] + f2["5000_or_less"]), ZERO)
        if total != foreign[0]:
            raise ValueError("Schedule F Part II grants (listed and $5,000 or less) must total the Form 990 Part IX "
                             "line 3 amount to foreign organizations and governments.")
    if "F_part3" in s:
        f3 = out["F_part3"] = sched_f.part3(**s["F_part3"], reviewed=True)
        if f3["total"] != foreign[1]:
            raise ValueError("Schedule F Part III assistance must total the Form 990 Part IX line 3 amount to "
                             "foreign individuals.")
    if "F_part4" in s:
        out["F_part4"] = sched_f.part4(**s["F_part4"], reviewed=True)
    for key, fn in (("H_part1", sched_h.part1_line7), ("H_part2", sched_h.part2)):
        if key in s:
            # i990sh Worksheets 1 and 3: Part IX line 25 column (A) less bad debt expense included there, plus the
            # organization's share of joint venture expenses.
            args = dict(s[key])
            try:
                bad_debt = _amt(f"{key} bad_debt_expense", args.pop("bad_debt_expense"))
                joint = _amt(f"{key} joint_venture_expense", args.pop("joint_venture_expense"))
            except KeyError:
                raise ValueError(f"Form 990 {key} needs bad_debt_expense (in Part IX line 25) and "
                                 "joint_venture_expense (0 if none) to figure the total expense.")
            if bad_debt > p9["25"]["A"]:
                raise ValueError(f"Form 990 {key}: bad debt expense can't be more than Part IX line 25.")
            out[key] = fn(**args, total_expense=str(p9["25"]["A"] - bad_debt + joint), reviewed=True)
    if "J_part1_and_3" in s:
        if all_columns and s["J_part1_and_3"].get("section_501c3_c4_c29") is not True:
            # Part IX all columns is for 501(c)(3) and (c)(4) organizations, which answer Schedule J lines 5-9.
            raise ValueError("Form 990 Schedule J: this return completes all Part IX columns (a section 501(c)(3) or "
                             "(c)(4) organization), so section_501c3_c4_c29 must be True.")
        out["J_part1_and_3"] = sched_j.part1_and_3(**s["J_part1_and_3"], reviewed=True)
    if "J_part2" in s:
        # Columns (B) tie to the person's own Part VII Section A columns (D) and (E), taken from the return.
        by_name = {}
        for person in part7_persons:
            by_name.setdefault(str(person.get("name") or "").strip(), []).append(person)
        persons = []
        for p in s["J_part2"].get("persons") or []:
            if type(p) is not dict or "part7_d" in p or "part7_e" in p or not {"i", "ii"} <= set(p):
                raise ValueError("Form 990 J_part2: give each person's rows i and ii, without part7_d or part7_e; "
                                 "those come from Part VII.")
            match = by_name.get(str(p.get("name") or "").strip(), [])
            if len(match) != 1:
                raise ValueError(f"Form 990 Schedule J person {p.get('name')!r} must match exactly one Part VII "
                                 "Section A name.")
            persons.append({**p, "part7_d": match[0].get("d"), "part7_e": match[0].get("e")})
        if set(s["J_part2"]) - {"persons"}:
            raise ValueError("Form 990 J_part2 takes only persons.")
        out["J_part2"] = sched_j.part2(persons, reviewed=True)
    if "R_part6" in s:
        out["R_part6"] = sched_r.part6(**s["R_part6"], total_assets=str(b["16"]), total_revenue=str(p8["12"]["A"]),
                                       reviewed=True)
    return out
