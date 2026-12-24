"""Form 8825 (Rev. December 2025): rental real estate income and expenses of a partnership or an
S corporation.

Sources (read 2026-12-14):
- Form 8825 (Rev. December 2025), IRS draft created 9/3/25 (irs.gov/pub/irs-dft/f8825--dft.pdf)
  for line numbers and captions: line 1 columns (a)-(e); 2a gross rents; 2b other income related
  to rental real estate activity; 2c = 2a + 2b; expense lines 3-14 and 17 (15 and 16 "Reserved for
  future use"); 18 = lines 3 through 17; 19 = 2c - 18; 20a and 20b the totals of 2c and 18 from all
  pages; 21 net gain (loss) from Form 4797, Part II, line 17, from rental real estate dispositions;
  22a net income (loss) from rental real estate activities of partnerships, estates and trusts
  (from Schedule K-1), with 22b naming each one and its EIN; 23 "Combine lines 20a through 22a",
  entered on Schedule K, line 2, of Form 1065 or 1120-S. The draft's wording should be checked
  against the final printed form.
- Instructions for Form 8825 and Schedule A (Rev. December 2025), irs.gov/pub/irs-prior/
  i8825--2025.pdf: property type codes 1-8 (8 "Other" needs a description); column (c) codes A-I
  with E reserved, only for a filer with a Schedule M-3 filing requirement and only where a code
  applies ("provide any applicable other information"; blank otherwise, with a review note); such a filer
  totals Schedule A (Form 8825) for each property on line 17; lines 1-19 per property, four
  properties to a page, lines 20a-23 once on page 1; line 8 interest may be limited (Form 8990);
  line 14 may need Form 4562; with more than one rental real estate activity for passive activity
  purposes, a statement of each activity's net income (loss) goes with Schedule K and each K-1.

Tax year 2024 (added 2026-12-24) uses Form 8825 (Rev. November 2018), irs.gov/pub/irs-prior/
f8825--2018.pdf (niche manifest f8825--rev11-2018.pdf, sha256 61d3cd18...), whose "Which Version To
Use" says it is for tax years beginning in 2018 or later until a later revision is issued, and whose
instructions are on its page 3: eight properties to a form (A-H), type codes 1-8 (8 with a
description), fair rental and personal-use days; line 2 gross rents; expense lines 3-15 (9 interest,
11 taxes, 14 depreciation, 15 other, listed); 16 = lines 3-15; 17 = 2 - 16; 18a and 18b the totals of
lines 2 and 16 for all forms (18b in parentheses); 19 net gain (loss) from Form 4797, Part II, line 17;
20a pass-through rental real estate income (loss) with 20b naming each source and its EIN; 21 "Combine
lines 18a through 20a", to Schedule K line 2. See `_calculate_2018`.

Line 23 combines 20a, the negative of 20b, 21 and 22a: the caption says to combine 20a through
22a, and 20b is an expense total, so it is subtracted. The 14-day / 10% personal-use test is only
flagged for review (section 280A); the limits themselves are not computed here.
"""
import re

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided

SOURCE = "Form 8825 (Rev. December 2025) IRS draft and its December 2025 instructions"
ROOT = ("tax_year", "filer", "schedule_m3_required", "properties", "form_4797_gains", "pass_through_items",
        "source_id", "reviewed")
PROPERTY = ("property_id", "activity_id", "address", "type_code", "type_description", "other_information_code",
            "fair_rental_days", "personal_use_days", "amounts", "schedule_a")
INCOME = ("2a", "2b")
EXPENSES = ("3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17")
CAPTIONS = {"2a": "Gross rents", "2b": "Other income related to rental real estate activity",
            "2c": "Total rental real estate income for each property. Add lines 2a and 2b",
            "3": "Advertising", "4": "Auto and travel", "5": "Cleaning and maintenance", "6": "Commissions",
            "7": "Insurance", "8": "Interest (see instructions)", "9": "Legal and other professional fees",
            "10": "Real estate taxes", "11": "Repairs", "12": "Utilities", "13": "Wages and salaries",
            "14": "Depreciation (see instructions)", "15": "Reserved for future use",
            "16": "Reserved for future use", "17": "Other deductions (attach Schedule A (Form 8825))",
            "18": "Total rental real estate expenses for each property. Add lines 3 through 17",
            "19": "Income or (loss) from each rental real estate property. Subtract line 18 from line 2c",
            "20a": "Total rental real estate income. Add total rental real estate income from line 2c",
            "20b": "Total rental real estate expenses. Add total rental real estate expenses from line 18",
            "21": "Net gain (loss) from Form 4797, Part II, line 17, from the disposition of property from rental "
                  "real estate activities",
            "22a": "Net income (loss) from rental real estate activities from partnerships, estates, and trusts in "
                   "which this partnership or S corporation is a partner or beneficiary (from Schedule K-1)",
            "23": "Net rental real estate income (loss). Combine lines 20a through 22a"}
TYPE_CODES = {1: "Single-family residence", 2: "Multi-family residence", 3: "Vacation or short-term rental",
              4: "Commercial", 5: "Land", 6: "Royalties", 7: "Self-rental", 8: "Other"}
OTHER_CODES = {"A": "Nontaxable contribution (sections 721 and 351)",
               "B": "Other exchange (sections 1031, 1033, etc.)", "C": "Taxable acquisition (section 1012)",
               "D": "New construction/renovation or other basis addition/subtraction",
               "F": "Nontaxable distribution (section 731)", "G": "Taxable disposition (section 1001 gain/loss)",
               "H": "Abandonment", "I": "Other/supplement"}
EIN = re.compile(r"[0-9]{2}-[0-9]{7}")
PER_PAGE = 4


def _days(v, label):
    if type(v) is not int or isinstance(v, bool) or not 0 <= v <= 366:
        raise guided("Form 8825", label,
            f"Form 8825 {label} must be a whole number of days from 0 to 366.",
            "Enter " + label + " as a whole number of days from 0 to 366.")
    return v


def _text(v, label, limit=200):
    if type(v) is not str or not v.strip() or len(v) > limit:
        raise guided("Form 8825", label,
            f"Form 8825 {label} needs an entry.",
            "Enter " + label + " within the allowed length.")
    return v.strip()


def calculate(q, expected_digest):
    """Return the per-property lines 2a-19, lines 20a-23, pages, activity statement and review flags."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Form 8825", "Review digest",
            "Form 8825 input changed after review.",
            "Review the changed input again and recompute its digest.")
    if type(q) is dict and q.get("tax_year") == 2024:
        shape(q, ROOT_2018)
        reviewed(q["reviewed"])
        ident(q["source_id"])
        return _calculate_2018(q)
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if q["tax_year"] != 2025:
        raise guided("Form 8825", "Tax year",
            "Form 8825 is supported for tax years 2024 (Rev. November 2018) and 2025 (Rev. December 2025).",
            "Use tax_year 2024 or 2025.")
    if q["filer"] not in ("partnership", "s_corporation"):
        raise guided("Form 8825", "Filer",
            "Form 8825 is filed by a partnership or an S corporation.",
            "Set the filer to a partnership or an S corporation.")
    if type(q["schedule_m3_required"]) is not bool:
        raise guided("Form 8825", "Schedule M-3 requirement",
            "Form 8825 needs whether the filer has a Schedule M-3 filing requirement.",
            "Answer true or false for the Schedule M-3 filing requirement.")
    m3 = q["schedule_m3_required"]
    props, seen, review, activities = [], set(), [], {}
    for p in rows(q["properties"], 2000):
        shape(p, PROPERTY)
        pid = ident(p["property_id"])
        if pid in seen:
            raise guided("Form 8825", "Line 1",
                "Form 8825 lists a property twice.",
                "List each property once.")
        seen.add(pid)
        act = ident(p["activity_id"])
        if type(p["type_code"]) is not int or p["type_code"] not in TYPE_CODES:
            raise guided("Form 8825", "Line 1(b)",
                "Form 8825 line 1(b) type is code 1 through 8.",
                "Enter a type code from 1 through 8.")
        desc = None
        if p["type_code"] == 8:
            desc = _text(p["type_description"], "type 8 'Other' description")
        elif p["type_description"] is not None:
            raise guided("Form 8825", "Line 1(b)",
                "Form 8825 line 1(b) description is entered only for type 8 'Other'.",
                "Remove the description, or use type 8.")
        code_c = p["other_information_code"]
        if code_c == "E":
            raise guided("Form 8825", "Line 1(c)",
                "Form 8825 line 1(c) code E is reserved for future use.",
                "Choose a code other than E.")
        if code_c is not None and code_c not in OTHER_CODES:
            raise guided("Form 8825", "Line 1(c)",
                "Form 8825 line 1(c) is code A through I.",
                "Enter a code from A through I.")
        if m3 and code_c is None:
            # i8825 (2025), column (c): "provide any applicable other information outlined by the following
            # codes", so it stays blank when no code applies (IRS ATS 1065 scenario 1 leaves it blank).
            review.append(f"Property {p['property_id']}: line 1(c) is blank; confirm that no other-information "
                          "code A-I applies (Schedule M-3 filer).")
        fair, personal = _days(p["fair_rental_days"], "fair rental days"), _days(p["personal_use_days"],
                                                                                 "personal-use days")
        if fair + personal > 366:
            raise guided("Form 8825", "Line 2",
                "Form 8825 fair rental and personal-use days cannot exceed the year.",
                "Lower the fair rental or personal-use days to fit within the year.")
        a = p["amounts"]
        shape(a, INCOME + EXPENSES)
        n = {k: cents(a[k]) for k in INCOME + EXPENSES}
        if n["15"] or n["16"]:
            raise guided("Form 8825", "Lines 15 and 16",
                "Form 8825 lines 15 and 16 are reserved for future use.",
                "Leave lines 15 and 16 empty.")
        sched_a = None
        if m3:
            sched_a = []
            for r in rows(p["schedule_a"], 200):
                shape(r, ("description", "amount"))
                sched_a.append({"description": _text(r["description"], "Schedule A description"),
                                "amount": cents(r["amount"])})
            if sum(r["amount"] for r in sched_a) != n["17"]:
                raise guided("Form 8825", "Line 17",
                    "Form 8825 line 17 must equal the property's Schedule A (Form 8825) total.",
                    "Make line 17 equal the Schedule A total for this property.")
            sched_a = [dict(r, amount=usd(r["amount"])) for r in sched_a]
        elif p["schedule_a"] is not None:
            raise guided("Form 8825", "Schedule A (Form 8825)",
                "Schedule A (Form 8825) is completed only by a filer with a Schedule M-3 "
                                 "filing requirement; others enter all other deductions on line 17.",
                "Remove Schedule A and enter the other deductions on line 17.")
        n["2c"] = n["2a"] + n["2b"]
        n["18"] = sum(n[k] for k in EXPENSES)
        n["19"] = n["2c"] - n["18"]
        if p["type_code"] in (1, 2, 3) and personal > max(14, fair // 10):
            review.append(f"Property {pid}: personal-use days exceed the greater of 14 days or 10% of fair "
                          "rental days; review the section 280A dwelling-unit limits.")
        if n["8"]:
            review.append(f"Property {pid}: line 8 interest may be limited; see Form 8990.")
        if n["14"]:
            review.append(f"Property {pid}: confirm whether Form 4562 is required for line 14 depreciation.")
        activities[act] = activities.get(act, 0) + n["19"]
        props.append({"property_id": pid, "activity_id": act, "address": _text(p["address"], "address"),
                      "type_code": p["type_code"], "type_description": desc, "other_information_code": code_c,
                      "fair_rental_days": fair, "personal_use_days": personal, "schedule_a": sched_a,
                      "lines": {k: usd(v) for k, v in n.items()}, "_n": n})
    if not props:
        raise guided("Form 8825", "Line 1",
            "Form 8825 needs at least one rental real estate property.",
            "Add at least one rental real estate property.")
    line21 = 0
    for g in rows(q["form_4797_gains"], 500):
        shape(g, ("activity_id", "amount"))
        act = ident(g["activity_id"])
        if act not in activities:
            raise guided("Form 8825", "Line 21",
                "Form 8825 line 21 gain must belong to a listed rental real estate activity.",
                "Assign the gain to a listed rental real estate activity.")
        amt = cents(g["amount"], signed=True)
        line21 += amt
        activities[act] += amt
    line22, sources = 0, []
    for s in rows(q["pass_through_items"], 500):
        shape(s, ("name", "ein", "activity_id", "amount"))
        ein = s["ein"]
        if type(ein) is not str or not EIN.fullmatch(ein):
            raise guided("Form 8825", "Line 22b",
                "Form 8825 line 22b needs each partnership, estate or trust's EIN (NN-NNNNNNN).",
                "Enter each entity's EIN as NN-NNNNNNN.")
        act = ident(s["activity_id"])
        amt = cents(s["amount"], signed=True)
        line22 += amt
        activities[act] = activities.get(act, 0) + amt
        sources.append({"name": _text(s["name"], "line 22b name"), "ein": ein, "activity_id": act,
                        "amount": usd(amt)})
    l20a = sum(p["_n"]["2c"] for p in props)
    l20b = sum(p["_n"]["18"] for p in props)
    l23 = l20a - l20b + line21 + line22
    if sum(activities.values()) != l23:
        raise guided("Form 8825", "Line 23",
            "Form 8825 activity statement does not add up to line 23.",
            "Correct the activity statement rows so they add up to line 23.")
    for p in props:
        del p["_n"]
    pages = [props[i:i + PER_PAGE] for i in range(0, len(props), PER_PAGE)]
    statement = ([{"activity_id": k, "net_income_loss": usd(v)} for k, v in sorted(activities.items())]
                 if len(activities) > 1 else [])
    if statement:
        review.append("More than one rental real estate activity: attach the per-activity statement to "
                      "Schedule K and each partner's or shareholder's share to each K-1.")
    return {"properties": props, "pages": [[p["property_id"] for p in page] for page in pages],
            "summary": {"20a": usd(l20a), "20b": usd(l20b), "21": usd(line21), "22a": usd(line22),
                        "23": usd(l23)},
            "totals": {"income": usd(l20a), "form_4797": usd(line21), "pass_through": usd(line22),
                       "net": usd(l23)}, "revision": "Rev. December 2025", "tax_year": 2025,
            "line_22b": sources, "schedule_k_line_2": usd(l23),
            "schedule_k_form": "Form 1065" if q["filer"] == "partnership" else "Form 1120-S",
            "activity_statement": statement, "review": review, "source": SOURCE}


ROOT_2018 = ("tax_year", "filer", "properties", "form_4797_gains", "pass_through_items", "source_id", "reviewed")
PROPERTY_2018 = ("property_id", "activity_id", "address", "type_code", "type_description", "fair_rental_days",
                 "personal_use_days", "amounts", "other_list")
EXPENSES_2018 = tuple(str(n) for n in range(3, 16))
CAPTIONS_2018 = {"2": "Gross rents", "3": "Advertising", "4": "Auto and travel", "5": "Cleaning and maintenance",
                 "6": "Commissions", "7": "Insurance", "8": "Legal and other professional fees",
                 "9": "Interest (see instructions)", "10": "Repairs", "11": "Taxes", "12": "Utilities",
                 "13": "Wages and salaries", "14": "Depreciation (see instructions)", "15": "Other (list)",
                 "16": "Total expenses for each property. Add lines 3 through 15",
                 "17": "Income or (loss) from each property. Subtract line 16 from line 2",
                 "18a": "Total gross rents. Add gross rents from line 2, columns A through H",
                 "18b": "Total expenses. Add total expenses from line 16, columns A through H",
                 "19": "Net gain (loss) from Form 4797, Part II, line 17, from the disposition of property from "
                       "rental real estate activities",
                 "20a": "Net income (loss) from rental real estate activities from partnerships, estates, and trusts "
                        "in which this partnership or S corporation is a partner or beneficiary (from Schedule K-1)",
                 "21": "Net rental real estate income (loss). Combine lines 18a through 20a"}
PER_FORM_2018 = 8


def _calculate_2018(q):
    """Form 8825 (Rev. November 2018), for tax year 2024: lines 2-17 per property, 18a-21 once."""
    shape(q, ROOT_2018)
    if q["filer"] not in ("partnership", "s_corporation"):
        raise guided("Form 8825", "Filer",
            "Form 8825 is filed by a partnership or an S corporation.",
            "Set the filer to a partnership or an S corporation.")
    props, seen, review, activities = [], set(), [], {}
    for p in rows(q["properties"], 2000):
        shape(p, PROPERTY_2018)
        pid = ident(p["property_id"])
        if pid in seen:
            raise guided("Form 8825", "Line 1", "Form 8825 lists a property twice.", "List each property once.")
        seen.add(pid)
        act = ident(p["activity_id"])
        if type(p["type_code"]) is not int or p["type_code"] not in TYPE_CODES:
            raise guided("Form 8825", "Line 1", "Form 8825 line 1 type is code 1 through 8.",
                "Enter a type code from 1 through 8.")
        desc = None
        if p["type_code"] == 8:
            desc = _text(p["type_description"], "type 8 'Other' description")
        elif p["type_description"] is not None:
            raise guided("Form 8825", "Line 1", "Form 8825 line 1 description is entered only for type 8 'Other'.",
                "Remove the description, or use type 8.")
        fair, personal = _days(p["fair_rental_days"], "fair rental days"), _days(p["personal_use_days"],
                                                                                 "personal-use days")
        if fair + personal > 366:
            raise guided("Form 8825", "Line 1",
                "Form 8825 fair rental and personal-use days cannot exceed the year.",
                "Lower the fair rental or personal-use days to fit within the year.")
        a = p["amounts"]
        shape(a, ("2",) + EXPENSES_2018)
        n = {k: cents(a[k]) for k in ("2",) + EXPENSES_2018}
        other = []
        for r in rows(p["other_list"], 200):
            shape(r, ("description", "amount"))
            other.append({"description": _text(r["description"], "line 15 description"), "amount": cents(r["amount"])})
        if sum(r["amount"] for r in other) != n["15"] or (n["15"] and not other):
            raise guided("Form 8825", "Line 15",
                "Form 8825 line 15 (Other) must equal the listed other expenses.",
                "List each other expense on line 15 so the list adds up to the line.")
        n["16"] = sum(n[k] for k in EXPENSES_2018)
        n["17"] = n["2"] - n["16"]
        if p["type_code"] in (1, 2, 3) and personal > max(14, fair // 10):
            review.append(f"Property {pid}: personal-use days exceed the greater of 14 days or 10% of fair "
                          "rental days; review the section 280A dwelling-unit limits.")
        if n["9"]:
            review.append(f"Property {pid}: line 9 interest may be limited; see Form 8990.")
        if n["14"]:
            review.append(f"Property {pid}: confirm whether Form 4562 is required for line 14 depreciation.")
        activities[act] = activities.get(act, 0) + n["17"]
        props.append({"property_id": pid, "activity_id": act, "address": _text(p["address"], "address"),
                      "type_code": p["type_code"], "type_description": desc, "fair_rental_days": fair,
                      "personal_use_days": personal,
                      "other_list": [dict(r, amount=usd(r["amount"])) for r in other],
                      "lines": {k: usd(v) for k, v in n.items()}, "_n": n})
    if not props:
        raise guided("Form 8825", "Line 1", "Form 8825 needs at least one rental real estate property.",
            "Add at least one rental real estate property.")
    line19 = 0
    for g in rows(q["form_4797_gains"], 500):
        shape(g, ("activity_id", "amount"))
        act = ident(g["activity_id"])
        if act not in activities:
            raise guided("Form 8825", "Line 19",
                "Form 8825 line 19 gain must belong to a listed rental real estate activity.",
                "Assign the gain to a listed rental real estate activity.")
        amt = cents(g["amount"], signed=True)
        line19 += amt
        activities[act] += amt
    line20, sources = 0, []
    for s_ in rows(q["pass_through_items"], 500):
        shape(s_, ("name", "ein", "activity_id", "amount"))
        if type(s_["ein"]) is not str or not EIN.fullmatch(s_["ein"]):
            raise guided("Form 8825", "Line 20b",
                "Form 8825 line 20b needs each partnership, estate or trust's EIN (NN-NNNNNNN).",
                "Enter each entity's EIN as NN-NNNNNNN.")
        act = ident(s_["activity_id"])
        amt = cents(s_["amount"], signed=True)
        line20 += amt
        activities[act] = activities.get(act, 0) + amt
        sources.append({"name": _text(s_["name"], "line 20b name"), "ein": s_["ein"], "activity_id": act,
                        "amount": usd(amt)})
    l18a = sum(p["_n"]["2"] for p in props)
    l18b = sum(p["_n"]["16"] for p in props)
    l21 = l18a - l18b + line19 + line20
    for p in props:
        del p["_n"]
    statement = ([{"activity_id": k, "net_income_loss": usd(v)} for k, v in sorted(activities.items())]
                 if len(activities) > 1 else [])
    if statement:
        review.append("More than one rental real estate activity: attach the per-activity statement to "
                      "Schedule K and each partner's or shareholder's share to each K-1.")
    forms = [props[i:i + PER_FORM_2018] for i in range(0, len(props), PER_FORM_2018)]
    return {"properties": props, "pages": [[p["property_id"] for p in f] for f in forms],
            "summary": {"18a": usd(l18a), "18b": usd(l18b), "19": usd(line19), "20a": usd(line20), "21": usd(l21)},
            "totals": {"income": usd(l18a), "form_4797": usd(line19), "pass_through": usd(line20), "net": usd(l21)},
            "line_20b": sources, "schedule_k_line_2": usd(l21),
            "schedule_k_form": "Form 1065" if q["filer"] == "partnership" else "Form 1120-S",
            "activity_statement": statement, "review": review, "revision": "Rev. November 2018", "tax_year": 2024,
            "source": "Form 8825 (Rev. November 2018) and its instructions, irs.gov/pub/irs-prior/f8825--2018.pdf"}


def _render_2018(model):
    out = ["Form 8825 (Rev. November 2018)  Rental Real Estate Income and Expenses of a Partnership or an "
           "S Corporation - preview, not a filing copy"]
    by_id = {p["property_id"]: p for p in model["properties"]}
    for i, form in enumerate(model["pages"], 1):
        out.append(f"Form {i}")
        for j, pid in enumerate(form):
            p = by_id[pid]
            kind = TYPE_CODES[p["type_code"]] + (f" ({p['type_description']})" if p["type_description"] else "")
            out.append(f"  {'ABCDEFGH'[j]}  {p['address']} | type {p['type_code']} {kind} | fair rental days "
                       f"{p['fair_rental_days']} | personal-use days {p['personal_use_days']}")
        for k in ("2",) + EXPENSES_2018 + ("16", "17"):
            out.append(f"  {k:>3}  {CAPTIONS_2018[k]}  " + " | ".join(by_id[pid]["lines"][k] for pid in form))
    for k in ("18a", "18b", "19", "20a"):
        out.append(f"{k}  {CAPTIONS_2018[k]}  {model['summary'][k]}")
    for s_ in model["line_20b"]:
        out.append(f"20b  {s_['name']} | {s_['ein']}")
    out.append(f"21  {CAPTIONS_2018['21']}  {model['summary']['21']}  (Schedule K, line 2, of {model['schedule_k_form']})")
    return "\n".join(out)


def render_text(model):
    """Plain-text preview: properties four to a page, then lines 20a-23 once."""
    if model.get("tax_year") == 2024:
        return _render_2018(model)
    out = ["Form 8825 (Rev. December 2025)  Rental Real Estate Income and Expenses of a Partnership or an "
           "S Corporation - preview, not a filing copy"]
    by_id = {p["property_id"]: p for p in model["properties"]}
    letters = "ABCD"
    for i, page in enumerate(model["pages"], 1):
        out.append(f"Page {i}")
        for j, pid in enumerate(page):
            p = by_id[pid]
            kind = TYPE_CODES[p["type_code"]] + (f" ({p['type_description']})" if p["type_description"] else "")
            out.append(f"  {letters[j]}  {p['address']} | type {p['type_code']} {kind} | "
                       f"{p['other_information_code'] or ''} | fair rental days {p['fair_rental_days']} | "
                       f"personal-use days {p['personal_use_days']}")
        for k in ("2a", "2b", "2c") + EXPENSES + ("18", "19"):
            out.append(f"  {k:>3}  {CAPTIONS[k]}  " + " | ".join(by_id[pid]["lines"][k] for pid in page))
    for k in ("20a", "20b", "21", "22a"):
        out.append(f"{k}  {CAPTIONS[k]}  {model['summary'][k]}")
    for s in model["line_22b"]:
        out.append(f"22b  {s['name']} | {s['ein']}")
    out.append(f"23  {CAPTIONS['23']}  {model['summary']['23']}  (Schedule K, line 2, of {model['schedule_k_form']})")
    return "\n".join(out)
