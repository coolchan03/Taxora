"""Form 990-EZ (2025) Parts IV, V and VI: officers, other information and the section 501(c)(3) questions.

Source (pinned): f990ez--2025.pdf pages 2-4, as printed:
  Part IV: each officer, director, trustee and key employee, compensated or not, with (c) reportable
    compensation, (d) benefits and deferred compensation, (e) other compensation.
  Part V: 33 and 34 Yes need a Schedule O description; 35b No (after 35a Yes) needs a Schedule O explanation;
    35c Yes -> Schedule C Part III; 36 Yes -> Schedule N; 38a Yes -> Schedule L Part II with the total on 38b;
    39a and 39b (501(c)(7) only) are included on line 9; 40a section 4911, 4912 and 4955 taxes (501(c)(3) only);
    40b Yes -> Schedule L Part I; 40c and 40d (40d no more than 40c) for 501(c)(3), (c)(4) and (c)(29);
    40e Yes -> Form 8886-T; 44a or 44b Yes -> Form 990 must be filed instead; 44d No (after 44c Yes) needs
    Schedule O; 46 Yes -> Schedule C Part I.
  Part VI (501(c)(3), and section 4947(a)(1) trusts, which i990ez treats the same): 47 Yes -> Schedule C Part II; 48 Yes -> Schedule E; 49b asked when 49a is Yes;
    line 50, the five highest compensated employees other than those in Part IV, each over $100,000, and 50f
    the number of others over $100,000; line 51 likewise for independent contractors, with 51d; line 52 must be
    Yes ("All section 501(c)(3) organizations must attach a completed Schedule A").
Not built: the Part V lines 41-43 entries (states, books, foreign accounts and offices, 4947(a)(1) interest) beyond
being carried as given, and printing.
"""
from decimal import Decimal

from taxora.money import money

FORM = "Form 990-EZ"
ZERO = Decimal("0.00")
LIMIT = Decimal("100000")
PART5_YES_NO = ("33", "34", "35a", "35c", "36", "37b", "38a", "40b", "40e", "42b", "42c", "44a", "44b", "44c",
                "45a", "45b", "46")
C3_ONLY = ("c3",)


def _amt(label, value):
    try:
        v = money(value if isinstance(value, str) else str(value))
    except (ValueError, TypeError):
        raise ValueError(f"{FORM} {label} must be a dollar amount.")
    if v < ZERO:
        raise ValueError(f"{FORM} {label} can't be negative.")
    return v


def _yn(answers, line):
    v = answers.get(line)
    if type(v) is not bool:
        raise ValueError(f"{FORM} line {line} needs a Yes or No answer.")
    return v


def part4(persons):
    if type(persons) is not list:
        raise ValueError(f"{FORM} Part IV takes a list of officers, directors, trustees and key employees.")
    rows = []
    for n, p in enumerate(persons, 1):
        if type(p) is not dict or not str(p.get("name") or "").strip():
            raise ValueError(f"{FORM} Part IV row {n} needs a name and title.")
        rows.append({"name": p["name"], "hours": p.get("hours"),
                     **{c: _amt(f"Part IV row {n} column ({c})", p.get(c, "0")) for c in "cde"}})
    return {"rows": rows, "totals": {c: sum((r[c] for r in rows), ZERO) for c in "cde"}}


def part5(*, answers, line9, section, schedule_l_part2_total=None, amounts=None, schedule_o=()):
    """section: the 501(c) paragraph ("3", "4", "7", ...). amounts: 37a, 38b, 39a, 39b, 40a_4911, 40a_4912,
    40a_4955, 40c, 40d. schedule_o: the Part V line references explained in Schedule O."""
    a = {line: _yn(answers, line) for line in PART5_YES_NO}
    if a["35a"]:
        a["35b"] = _yn(answers, "35b")
    if a["44c"]:
        a["44d"] = _yn(answers, "44d")
    if a["44a"] or a["44b"]:
        raise ValueError(f"{FORM} line 44a or 44b is Yes (donor advised funds or a hospital): file Form 990 instead.")
    amt = {k: _amt(f"line {k}", (amounts or {}).get(k, "0"))
           for k in ("37a", "38b", "39a", "39b", "40a_4911", "40a_4912", "40a_4955", "40c", "40d")}
    if section != "7" and (amt["39a"] or amt["39b"]):
        raise ValueError(f"{FORM} line 39 is for section 501(c)(7) organizations only.")
    if (amt["39a"] or amt["39b"]) and amt["39a"] + amt["39b"] > money(str(line9)):
        raise ValueError(f"{FORM} lines 39a and 39b are included on line 9, so they can't total more.")
    # i990ez Part VI and line 43: a section 4947(a)(1) nonexempt charitable trust completes what a 501(c)(3) does.
    c3 = section in ("3", "4947(a)(1)")
    if a["35c"] and section not in ("4", "5", "6"):
        raise ValueError(f"{FORM} line 35c is Yes only for section 501(c)(4), (c)(5) or (c)(6) organizations.")
    if not c3 and any(amt[k] for k in ("40a_4911", "40a_4912", "40a_4955")):
        raise ValueError(f"{FORM} line 40a is for section 501(c)(3) organizations only.")
    if not c3 and section not in ("4", "29") and (a["40b"] or amt["40c"] or amt["40d"]):
        raise ValueError(f"{FORM} lines 40b-40d are for section 501(c)(3), (c)(4) and (c)(29) organizations.")
    if amt["40d"] > amt["40c"]:
        raise ValueError(f"{FORM} line 40d (tax reimbursed) can't be more than line 40c.")
    if a["38a"]:
        if schedule_l_part2_total is None or _amt("Schedule L Part II total", schedule_l_part2_total) != amt["38b"]:
            raise ValueError(f"{FORM} line 38b must equal the Schedule L Part II total.")
    elif amt["38b"]:
        raise ValueError(f"{FORM} line 38b goes with a Yes on line 38a.")
    needs_o = [line for line, cond in (("33", a["33"]), ("34", a["34"]), ("35b", a["35a"] and not a.get("35b")),
                                       ("44d", a["44c"] and not a.get("44d"))) if cond]
    missing = [line for line in needs_o if line not in set(schedule_o)]
    if missing:
        raise ValueError(f"{FORM} Schedule O needs explanations for Part V line(s) " + ", ".join(missing) + ".")
    schedules = [s for s, cond in (("Schedule C Part III", a["35c"]), ("Schedule N", a["36"]),
                                   ("Schedule L Part II", a["38a"]), ("Schedule L Part I", a["40b"]),
                                   ("Form 8886-T", a["40e"]), ("Schedule C Part I", a["46"])) if cond]
    return {"answers": a, "amounts": amt, "required": schedules, "schedule_o_lines": needs_o,
            "note_45b": a["45b"]}


def part6(*, answers, employees=(), other_employees_over_100k=0, contractors=(), other_contractors_over_100k=0):
    a = {line: _yn(answers, line) for line in ("47", "48", "49a", "52")}
    if a["49a"]:
        a["49b"] = _yn(answers, "49b")
    if not a["52"]:
        raise ValueError(f"{FORM} line 52: every section 501(c)(3) organization must attach a completed Schedule A.")
    rows = {}
    for label, items, keys in (("50", employees, "cde"), ("51", contractors, "c")):
        if len(items) > 5:
            raise ValueError(f"{FORM} line {label} lists the five highest compensated; count the rest on "
                             f"line {label}{'f' if label == '50' else 'd'}.")
        out = []
        for n, p in enumerate(items, 1):
            if type(p) is not dict or not str(p.get("name") or "").strip():
                raise ValueError(f"{FORM} line {label} row {n} needs a name.")
            r = {c: _amt(f"line {label} row {n} column ({c})", p.get(c, "0")) for c in keys}
            total = sum(r.values(), ZERO) if label == "50" else r["c"]
            if total <= LIMIT:
                raise ValueError(f"{FORM} line {label} lists only those who received more than $100,000.")
            out.append({"name": p["name"], **r})
        rows[label] = out
    for label, count in (("50f", other_employees_over_100k), ("51d", other_contractors_over_100k)):
        if type(count) is not int or count < 0:
            raise ValueError(f"{FORM} line {label} is a whole number of people.")
        listed = len(rows["50" if label == "50f" else "51"])
        if count and listed < 5:
            raise ValueError(f"{FORM} line {label} counts others only after five are listed.")
    required = [s for s, cond in (("Schedule C Part II", a["47"]), ("Schedule E", a["48"])) if cond] + ["Schedule A"]
    return {"answers": a, "50": rows["50"], "50f": other_employees_over_100k, "51": rows["51"],
            "51d": other_contractors_over_100k, "required": required}
