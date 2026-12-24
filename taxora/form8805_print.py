"""Form 8805 (Rev. November 2019) text statements built from a taxora.form8804 result.

Sources (read 2026-12-14):
- Form 8805 (Rev. November 2019), https://www.IRS.GOV/pub/irs-access/f8805_accessible.pdf: printed
  captions of lines 1a-10 and Schedule T lines 11-13 (as shown below).
- Instructions for Forms 8804, 8805 and 8813, https://www.irs.gov/instructions/i8804: line 3 the type
  of partner (for example individual, corporation, partnership, trust, estate); line 4 the two-letter
  code of the country where the partner is resident for tax purposes; line 8b checked when ECTI is not
  allocable to the partner because a treaty, reciprocal exemption or Code provision exempts it; line 9
  is before the state and local and Form 8804-C reductions; line 10 is ECTI less the reductions times
  the applicable percentage (-0- when a Form 8804-C certificate means nothing was paid); Schedule T line
  12 is the line 9 ECTI included in the beneficiary's income and line 13 the credit it may claim; each
  Form 8805 is attached to Form 8804, and each foreign partner gets a copy by the partnership return's
  due date with extensions.

The December 2026 revision removes Copies B, C and D; this module prints one statement per partner
and says which revision it follows.
"""
import re

from .individual_payroll import WorkpaperError, shape, ident, cents, usd, guided

SOURCE = "Form 8805 (Rev. November 2019); Instructions for Forms 8804, 8805 and 8813"
CAPTIONS = (("1a", "Foreign partner's name"), ("1b", "U.S. identifying number"),
            ("1c", "Address (if a foreign address, see instructions)"),
            ("2", "Account number assigned by partnership (if any)"),
            ("3", "Type of partner (specify—see instructions)"),
            ("4", "Country code of partner (enter two-letter code—see instructions)"),
            ("5a", "Name of partnership"), ("5b", "U.S. Employer Identification Number (EIN)"),
            ("5c", "Address (if a foreign address, see instructions)"),
            ("6", "Withholding agent's name. If partnership is also the withholding agent, enter \"SAME\" and do "
                  "not complete line 7."),
            ("7", "Withholding agent's U.S. EIN"),
            ("8a", "Check if the partnership identified on line 5a owns an interest in one or more partnerships"),
            ("8b", "Check if any of the partnership's effectively connected taxable income (ECTI) is exempt from "
                   "U.S. tax for the partner identified on line 1a"),
            ("9", "Partnership's ECTI allocable to partner for the tax year (see instructions)"),
            ("10", "Total tax credit allowed to partner under section 1446 (see instructions). Individual and "
                   "corporate partners: Claim this amount as a credit against your U.S. income tax on Form 1040-NR, "
                   "Form 1120-F, etc."))
SCHEDULE_T = (("11a", "Name of beneficiary"), ("11b", "U.S. identifying number of beneficiary"),
              ("11c", "Address (if a foreign address, see instructions)"),
              ("12", "Amount of ECTI on line 9 to be included in the beneficiary's gross income (see instructions)"),
              ("13", "Amount of tax credit on line 10 that the beneficiary is entitled to claim on its return "
                     "(see instructions)"))
PARTNERSHIP = ("name", "ein", "address", "withholding_agent_name", "withholding_agent_ein", "owns_partnership_interests")
PARTNER = ("partner_id", "name", "us_identifying_number", "address", "account_number", "partner_type", "country_code",
           "ecti_exempt_in_part", "beneficiaries")
BENEFICIARY = ("name", "us_identifying_number", "address", "ecti", "credit")


def _text(v, label, optional=False):
    if optional and v is None:
        return ""
    if type(v) is not str or not v.strip() or len(v) > 200:
        raise guided("Form 8805", label,
            f"Form 8805 {label} is required.",
            "Enter " + label + ".")
    return v.strip()


def statements(form8804_result, partnership, partners):
    """Return one Form 8805 per foreign partner in the Form 8804 result."""
    shape(partnership, PARTNERSHIP)
    agent = _text(partnership["withholding_agent_name"], "line 6")
    if agent == "SAME":
        if partnership["withholding_agent_ein"] is not None:
            raise guided("Form 8805", "Lines 6 and 7",
                "When line 6 is SAME, leave line 7 blank.",
                "Leave line 7 blank when line 6 is SAME.")
    else:
        _text(partnership["withholding_agent_ein"], "line 7")
    if type(partnership["owns_partnership_interests"]) is not bool:
        raise guided("Form 8805", "Line 8a",
            "Line 8a is a yes or no.",
            "Answer line 8a yes or no.")
    by_id = {}
    for p in partners:
        shape(p, PARTNER)
        by_id[ident(p["partner_id"])] = p
    forms = form8804_result["forms_8805"]
    if set(by_id) != {f["partner_id"] for f in forms}:
        raise guided("Form 8805", "Partner identity",
            "Give identity details for exactly the partners on Form 8804.",
            "Give identity details for each partner on Form 8804 and no others.")
    out = []
    for f in forms:
        p = by_id[f["partner_id"]]
        if type(p["country_code"]) is not str or not re.fullmatch(r"[A-Z]{2}", p["country_code"]):
            raise guided("Form 8805", "Line 4",
                "Line 4 is a two-letter country code.",
                "Enter a two-letter country code.")
        if type(p["ecti_exempt_in_part"]) is not bool:
            raise guided("Form 8805", "Line 8b",
                "Line 8b is a yes or no.",
                "Answer line 8b yes or no.")
        line9 = sum(cents(v["ecti"]) for v in f["by_rate"].values())
        line10 = cents(f["line_10"])
        lines = {"1a": _text(p["name"], "line 1a"), "1b": _text(p["us_identifying_number"], "line 1b"),
                 "1c": _text(p["address"], "line 1c"), "2": _text(p["account_number"], "line 2", optional=True),
                 "3": _text(p["partner_type"], "line 3"), "4": p["country_code"],
                 "5a": _text(partnership["name"], "line 5a"), "5b": _text(partnership["ein"], "line 5b"),
                 "5c": _text(partnership["address"], "line 5c"), "6": agent,
                 "7": "" if agent == "SAME" else partnership["withholding_agent_ein"].strip(),
                 "8a": partnership["owns_partnership_interests"], "8b": p["ecti_exempt_in_part"],
                 "9": usd(line9), "10": usd(line10)}
        sched = []
        if p["beneficiaries"] is not None:
            if p["partner_type"].strip().lower() not in ("trust", "estate"):
                raise guided("Form 8805", "Schedule T",
                    "Schedule T is for a trust or estate partner.",
                    "Remove Schedule T for a partner that is not a trust or estate.")
            e = c = 0
            for b in p["beneficiaries"]:
                shape(b, BENEFICIARY)
                row = {"11a": _text(b["name"], "line 11a"), "11b": _text(b["us_identifying_number"], "line 11b"),
                       "11c": _text(b["address"], "line 11c"), "12": usd(cents(b["ecti"])),
                       "13": usd(cents(b["credit"]))}
                e += cents(b["ecti"])
                c += cents(b["credit"])
                sched.append(row)
            if e > line9 or c > line10:
                raise guided("Form 8805", "Schedule T",
                    "Schedule T amounts cannot be more than lines 9 and 10.",
                    "Lower the amounts to no more than lines 9 and 10.")
        out.append({"partner_id": f["partner_id"], "lines": lines, "schedule_t": sched,
                    "text": _render(lines, sched)})
    return {"revision": "Rev. November 2019", "forms": out,
            "review": ["Attach each Form 8805 to Form 8804 and give each foreign partner its copy by the "
                       "partnership return's due date, including extensions."],
            "source": SOURCE}


def _render(lines, sched):
    def show(v):
        return "[X]" if v is True else "[ ]" if v is False else v
    rows = ["Form 8805 (Rev. November 2019) Foreign Partner's Information Statement of Section 1446 Withholding Tax"]
    rows += [f"{k:>3}  {cap}: {show(lines[k])}" for k, cap in CAPTIONS]
    for b in sched:
        rows.append("Schedule T—Beneficiary Information")
        rows += [f"{k:>3}  {cap}: {b[k]}" for k, cap in SCHEDULE_T]
    return "\n".join(rows)
