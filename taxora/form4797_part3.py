"""Form 4797 Part III (sections 1245, 1250, 1252, 1254 and 1255) and Part IV (sections 179 and 280F(b)(2)), 2024 and 2025.

Captions read from the printed 2025 Form 4797 (https://www.irs.gov/pub/irs-prior/f4797--2025.pdf, created
4/16/25; the same file pinned by SHA-256 in taxora/form4797.py) on 2026-12-14.  The 2024 printed Form 4797
(https://www.irs.gov/pub/irs-prior/f4797--2024.pdf, sha256 713742c771b87bfa0d0b5fea12db14fbe75197d6a600bdd198836dfb69f595e0)
has the same Part III and Part IV line captions and wording (word-for-word comparison, year strings aside), so
the same rules are used for 2024. Rules from the 2025
Instructions for Form 4797 (irs.gov, read 2026-12-14):
- line 26b uses 100% generally, or the percentage section 1250(a)(1)(B)(i)-(iv) gives for low-income
  rental housing (a reviewed entry here);
- line 26f, for corporations only: 20% of the excess of the amount that would be ordinary income if the
  property were section 1245 property over the section 1250 amount (line 26g before 26f); an S
  corporation that was a C corporation in any of the 3 prior years figures it too (section 1363(b)(4))
  when the optional reviewed flag s_corp_c_corp_3_years is true;
- line 27b: 100% of line 27a, or 80%, 60%, 40% or 20% for a disposition in the 6th, 7th, 8th or 9th year
  after acquisition, nothing in the 10th year or later; partnerships skip line 27 (their partners figure it);
- line 31 goes on line 13; line 32 goes on Form 4684 line 33 for the casualty or theft part and on Form
  4797 line 6 for the rest.
Part III is for gains on property held more than 1 year; a loss or a short holding period is refused.
Reviewed entries: line 22, 26a and 26d amounts, the 26b and 29a percentages, line 28a and Part IV line 34.
"""
import datetime
from fractions import Fraction

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided

SOURCE = "2025 Form 4797 Part III and Part IV; 2025 Instructions for Form 4797"
CAPTIONS = {
    "19a": "(a) Description of section 1245, 1250, 1252, 1254, or 1255 property:",
    "19b": "(b) Date acquired (mo., day, yr.)", "19c": "(c) Date sold (mo., day, yr.)",
    "20": "Gross sales price (Note: See line 1a before completing.)",
    "21": "Cost or other basis plus expense of sale",
    "22": "Depreciation (or depletion) allowed or allowable",
    "23": "Adjusted basis. Subtract line 22 from line 21.",
    "24": "Total gain. Subtract line 23 from line 20",
    "25a": "Depreciation allowed or allowable from line 22", "25b": "Enter the smaller of line 24 or 25a",
    "26a": "Additional depreciation after 1975. See instructions",
    "26b": "Applicable percentage multiplied by the smaller of line 24 or line 26a. See instructions",
    "26c": ("Subtract line 26a from line 24. If residential rental property or line 24 isn't more than "
            "line 26a, skip lines 26d and 26e"),
    "26d": "Additional depreciation after 1969 and before 1976", "26e": "Enter the smaller of line 26c or 26d",
    "26f": "Section 291 amount (corporations only)", "26g": "Add lines 26b, 26e, and 26f",
    "27a": "Soil, water, and land clearing expenses",
    "27b": "Line 27a multiplied by applicable percentage. See instructions",
    "27c": "Enter the smaller of line 24 or 27b",
    "28a": ("Intangible drilling and development costs, expenditures for development of mines and other "
            "natural deposits, mining exploration costs, and depletion. See instructions"),
    "28b": "Enter the smaller of line 24 or 28a",
    "29a": "Applicable percentage of payments excluded from income under section 126. See instructions",
    "29b": "Enter the smaller of line 24 or 29a. See instructions",
    "30": "Total gains for all properties. Add property columns A through D, line 24",
    "31": "Add property columns A through D, lines 25b, 26g, 27c, 28b, and 29b. Enter here and on line 13",
    "32": "Subtract line 31 from line 30.",
    "33": "Section 179 expense deduction or depreciation allowable in prior years",
    "34": "Recomputed depreciation. See instructions",
    "35": "Recapture amount. Subtract line 34 from line 33. See the instructions for where to report",
}
ROOT = ("tax_year", "filer", "properties", "part_iv", "source_id", "reviewed")
OPTIONAL = ("s_corp_c_corp_3_years",)
PROPERTY = ("property_id", "description", "date_acquired", "date_sold", "section", "casualty_or_theft",
            "line_20", "line_21", "line_22", "detail")
DETAIL = {
    "1245": (),
    "1250": ("straight_line", "residential_rental", "line_26a", "applicable_percentage", "line_26d"),
    "1252": ("line_27a",),
    "1254": ("line_28a",),
    "1255": ("line_29a",),
}
FILERS = ("individual", "partnership", "s_corporation", "corporation", "estate_or_trust")


def _date(v, label):
    try:
        return datetime.date.fromisoformat(v)
    except (TypeError, ValueError):
        raise guided("Form 4797", label,
            f"{label} must be a date like 2025-06-30.",
            "Enter " + label + " as YYYY-MM-DD.") from None


def _year_of_disposition(acquired, sold):
    """1 for a disposition within a year of acquisition, 2 in the second year, and so on."""
    n = sold.year - acquired.year - ((sold.month, sold.day) <= (acquired.month, acquired.day))
    return n + 1


def _pct(n, p):
    f = Fraction(n) * p / 100
    return int(f + Fraction(1, 2))


def calculate(q, expected_digest):
    """Return Part III lines per property, the summary lines 30-32 and Part IV lines 33-35."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Form 4797", "Review digest",
            "Form 4797 Part III input changed after review.",
            "Review the changed input again and recompute its digest.")
    if type(q) is not dict or not set(ROOT) <= set(q) or set(q) - set(ROOT) - set(OPTIONAL):
        raise guided("Form 4797", "Workpaper fields",
            "Missing or unknown reviewed workpaper fields.",
            "Supply the required fields and no unknown ones.")
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if type(q["tax_year"]) is not int or q["tax_year"] not in (2024, 2025):
        raise guided("Form 4797", "Tax year",
            "These Form 4797 Part III captions are for 2024 and 2025 only.",
            "Use tax_year 2024 or 2025.")
    tax_year = q["tax_year"]
    filer = q["filer"]
    if filer not in FILERS:
        raise guided("Form 4797", "Filer",
            "Say who files the Form 4797.",
            "Set filer to one of the supported return types.")
    s_corp_c_history = q.get("s_corp_c_corp_3_years", False)
    if type(s_corp_c_history) is not bool:
        raise guided("Form 4797", "S corporation history",
            "s_corp_c_corp_3_years must be true or false.",
            "Set s_corp_c_corp_3_years to true or false.")
    if s_corp_c_history and filer != "s_corporation":
        raise guided("Form 4797", "S corporation history",
            "s_corp_c_corp_3_years applies only to an S corporation.",
            "Remove s_corp_c_corp_3_years for a filer that is not an S corporation.")
    props, ids, review = [], set(), []
    total = {"30": 0, "31": 0, "6": 0, "4684_33": 0, "unrecaptured": 0}
    for p in rows(q["properties"], 400):
        shape(p, PROPERTY)
        pid = ident(p["property_id"])
        if pid in ids:
            raise guided("Part III", "Line 19",
                "Enter each property once.",
                "Give each property a unique property_id.")
        ids.add(pid)
        if type(p["description"]) is not str or not 0 < len(p["description"].strip()) <= 120:
            raise guided("Part III", "Line 19(a)",
                "Describe each property in 120 characters or fewer.",
                "Enter a property description of 1 to 120 characters.")
        acquired, sold = _date(p["date_acquired"], "Date acquired"), _date(p["date_sold"], "Date sold")
        if sold.year != tax_year:
            raise guided("Part III", "Line 19(c)",
                f"{pid} was not sold in {tax_year}.",
                "Move the property to the return for the year it was sold.")
        if _year_of_disposition(acquired, sold) < 2 or (sold - acquired).days <= 365:
            raise guided("Part III", "Holding period",
                f"{pid} was not held more than 1 year; it belongs in Part II.",
                "Report this property in Part II instead of Part III.")
        if type(p["casualty_or_theft"]) is not bool:
            raise guided("Part III", "Casualty or theft",
                "Say whether each disposition was a casualty or theft.",
                "Set casualty_or_theft to true or false.")
        sec = p["section"]
        if sec not in DETAIL:
            raise guided("Part III", "Property section",
                "Section must be 1245, 1250, 1252, 1254 or 1255.",
                "Set section to 1245, 1250, 1252, 1254 or 1255.")
        l20, l21, l22 = cents(p["line_20"]), cents(p["line_21"]), cents(p["line_22"])
        if l22 > l21:
            raise guided("Part III", "Line 22",
                f"{pid}: depreciation cannot exceed the cost or other basis.",
                "Lower line 22 depreciation to no more than the line 21 basis, or correct line 21.")
        l23 = l21 - l22
        l24 = l20 - l23
        if l24 <= 0:
            raise guided("Part III", "Line 24",
                f"{pid} has no gain; Part III is for gains only.",
                "Remove the property from Part III; report a loss in Part I or II.")
        d = p["detail"]
        shape(d, DETAIL[sec])
        lines = {"20": l20, "21": l21, "22": l22, "23": l23, "24": l24}
        if sec == "1245":
            lines["25a"] = l22
            lines["25b"] = recap = min(l24, l22)
        elif sec == "1250":
            if type(d["straight_line"]) is not bool or type(d["residential_rental"]) is not bool:
                raise guided("Part III", "Line 26",
                    f"{pid}: say whether straight line was used and whether it is residential rental.",
                    "Set straight_line and residential_rental to true or false.")
            a, dd = cents(d["line_26a"]), cents(d["line_26d"])
            try:
                pct = Fraction(d["applicable_percentage"])
            except (TypeError, ValueError, ZeroDivisionError):
                raise guided("Part III", "Line 26b",
                    f"{pid}: the applicable percentage must be a number string.",
                    "Enter the applicable percentage as a number string.") from None
            if not 0 <= pct <= 100:
                raise guided("Part III", "Line 26b",
                    f"{pid}: the applicable percentage is 0 to 100.",
                    "Enter an applicable percentage from 0 to 100.")
            if d["straight_line"] and (a or dd):
                raise guided("Part III", "Line 26a",
                    f"{pid}: straight line leaves no additional depreciation.",
                    "Remove the additional depreciation, or set straight_line to false.")
            if a + dd > l22:
                raise guided("Part III", "Line 26a",
                    f"{pid}: additional depreciation cannot exceed line 22.",
                    "Lower the additional depreciation to no more than line 22.")
            b = _pct(min(l24, a), pct)
            c = max(0, l24 - a)
            skip = d["residential_rental"] or l24 <= a
            e = 0 if skip else min(c, dd)
            f = 0
            if filer == "corporation" or (filer == "s_corporation" and s_corp_c_history):
                # Section 291 (i4797 line 26f): 20% of the excess of the section 1245
                # ordinary amount (depreciation, limited to the gain) over the section 1250 amount.
                f = _pct(max(0, min(l24, l22) - (b + e)), 20)
            elif filer == "s_corporation":
                review.append(f"{pid}: an S corporation that was a C corporation in any of the 3 prior years "
                              "figures a section 291 amount (section 1363(b)(4)); set s_corp_c_corp_3_years "
                              "to true if that applies.")
            lines.update({"26a": a, "26b": b, "26c": c, "26d": None if skip else dd, "26e": None if skip else e,
                          "26f": f, "26g": b + e + f})
            recap = b + e + f
        elif sec == "1252":
            if filer == "partnership":
                raise guided("Part III", "Line 27",
                    "Partnerships skip line 27; each partner figures section 1252 recapture.",
                    "Leave section 1252 recapture to each partner; remove it from the partnership's Part III.")
            a = cents(d["line_27a"])
            year = _year_of_disposition(acquired, sold)
            pct = 100 if year <= 5 else {6: 80, 7: 60, 8: 40, 9: 20}.get(year, 0)
            b = _pct(a, pct)
            lines.update({"27a": a, "27b": b, "27c": min(l24, b)})
            recap = lines["27c"]
        elif sec == "1254":
            a = cents(d["line_28a"])
            lines.update({"28a": a, "28b": min(l24, a)})
            recap = lines["28b"]
        else:
            a = cents(d["line_29a"])
            lines.update({"29a": a, "29b": min(l24, a)})
            recap = lines["29b"]
        total["30"] += l24
        total["31"] += recap
        total["4684_33" if p["casualty_or_theft"] else "6"] += l24 - recap
        if sec == "1250" and not p["casualty_or_theft"] and l24 > recap:
            # Unrecaptured section 1250 gain from business assets (2025 i1065 line 9c; i1120s line 8c):
            # "for each section 1250 property ... for which you had an entry in Form 4797, Part I. Subtract
            # Form 4797, line 26g, from the smaller of line 22 or line 24." Part III takes no installment sales.
            total["unrecaptured"] += max(0, min(l22, l24) - lines["26g"])
        props.append({"property_id": pid, "description": p["description"].strip(), "section": sec,
                      "date_acquired": acquired.isoformat(), "date_sold": sold.isoformat(),
                      "lines": {k: (None if v is None else usd(v)) for k, v in lines.items()}})
    part_iv = []
    for r in rows(q["part_iv"], 100):
        shape(r, ("property_id", "column", "line_33", "line_34"))
        rid = ident(r["property_id"])
        if r["column"] not in ("section_179", "section_280f_b_2"):
            raise guided("Form 4797", "Part IV",
                "Part IV column is section_179 or section_280f_b_2.",
                "Set column to section_179 or section_280f_b_2.")
        a, b = cents(r["line_33"]), cents(r["line_34"])
        if b > a:
            raise guided("Part IV", "Line 34",
                f"{rid}: recomputed depreciation cannot exceed the amount on line 33.",
                "Lower line 34 to no more than line 33.")
        part_iv.append({"property_id": rid, "column": r["column"], "33": usd(a), "34": usd(b), "35": usd(a - b)})
    if not props and not part_iv:
        raise guided("Form 4797", "Parts III and IV",
            "Enter at least one Part III property or Part IV row.",
            "Add at least one Part III property or Part IV row.")
    pages = [[x["property_id"] for x in props[i:i + 4]] for i in range(0, len(props), 4)]
    return {"tax_year": tax_year, "properties": props, "pages": pages, "part_iv": part_iv,
            "summary": {"30": usd(total["30"]), "31": usd(total["31"]),
                        "32": usd(total["30"] - total["31"])},
            "form_4797_line_13": usd(total["31"]), "form_4797_line_6": usd(total["6"]),
            "unrecaptured_1250_business_assets": usd(total["unrecaptured"]),
            "form_4684_line_33": usd(total["4684_33"]), "captions": CAPTIONS, "review": review,
            "source": SOURCE if tax_year == 2025 else f"{tax_year} Form 4797 Part III and Part IV; {tax_year} Instructions for Form 4797"}


def render_text(result):
    out = [f"Form 4797 ({result['tax_year']}) Part III and Part IV (review copy, not for filing)"]
    for n, page in enumerate(result["pages"], 1):
        out.append(f"Page {n}: properties " + ", ".join(f"{chr(65 + i)} = {pid}" for i, pid in enumerate(page)))
    for p in result["properties"]:
        out.append(f"{p['property_id']} (section {p['section']}): {p['description']}, "
                   f"acquired {p['date_acquired']}, sold {p['date_sold']}")
        for k, v in p["lines"].items():
            if v is not None:
                out.append(f"  {k} {CAPTIONS[k]}: {v}")
    for k in ("30", "31", "32"):
        out.append(f"{k} {CAPTIONS[k]}: {result['summary'][k]}")
    for r in result["part_iv"]:
        out.append(f"Part IV {r['property_id']} ({r['column']}): 33 {r['33']}, 34 {r['34']}, 35 {r['35']}")
    return "\n".join(out)
