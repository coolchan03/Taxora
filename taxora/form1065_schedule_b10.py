"""Form 1065 (2025) Schedule B question 10: section 754 election and basis adjustments.

Printed wording read 2026-12-14 from the IRS Assurance Testing System copy of Form 1065
(2025), https://www.irs.gov/pub/irs-wi/ty25-f1065-ats-scenario-a.pdf:
- 10a "Is the partnership making, or had it previously made (and not revoked), a section
  754 election?" with the election's effective date if "Yes".
- 10b "For this tax year, did the partnership make an optional basis adjustment under
  section 743(b)? If 'Yes,' enter the total aggregate net positive amount and the total
  aggregate net negative amount of such section 743(b) adjustments for all partners made
  in the tax year." with a statement of the computation and allocation.
- 10c the same for section 734(b) "for all partnership property".
- 10d "is the partnership required to adjust the basis of partnership property under
  section 743(b) or 734(b) because of a substantial built-in loss (as defined under
  section 743(d)) or substantial basis reduction (as defined under section 734(d))?" with
  "the total aggregate amount" of those adjustments.
- 10e "Reserved for future use".

Amounts come from taxora.section743b and taxora.section734b results. With the election
in effect an adjustment is reported as optional (10b, 10c); without it, only a mandatory
one is possible and goes on 10d. The 743(b) amounts are netted per partner and the 734(b)
amounts per property before the positive and negative totals are taken, following the
printed words "for all partners" and "for all partnership property". The 2025 i1065 (read
2026-12-24) defines the aggregate positive 743(b) amount as "the increase in the partners'
shares of basis in partnership property from all section 743(b) adjustments allocated to all the
partners" and the 734(b) one as "the increase in the basis of partnership property"; that fits
netting by partner and by property but doesn't say so outright, so it stays a review note.
Question 10d: "Enter the total aggregate amount ... in the space provided as a positive number",
so the basis reduction is shown without its sign.
"""
from datetime import date

from .individual_payroll import WorkpaperError, cents, usd, guided

SOURCE = "Form 1065 (2025) Schedule B question 10, IRS ATS copy ty25-f1065-ats-scenario-a.pdf"


def question_10(*, section_754_election, effective_date, section_743b_results=(), section_734b_results=()):
    """Return the answers and amounts for Schedule B question 10a-10d."""
    if type(section_754_election) is not bool:
        raise guided("Schedule B (Form 1065)", "10a",
            "Answer whether a section 754 election is in effect.",
            "Set section_754_election to true or false.")
    if section_754_election:
        try:
            eff = date.fromisoformat(effective_date) if type(effective_date) is str else None
        except ValueError:
            eff = None
        if eff is None or eff.isoformat() != effective_date or eff > date(2025, 12, 31):
            raise guided("Schedule B (Form 1065)", "10a",
                "Enter the section 754 election's effective date (YYYY-MM-DD).",
                "Enter effective_date as a real date in YYYY-MM-DD form, no later than 2025-12-31.")
    elif effective_date is not None:
        raise guided("Schedule B (Form 1065)", "10a",
            "An effective date is entered only when the election is in effect.",
            "Set effective_date to null, or set section_754_election to true if the election is in effect.")

    optional_743, mandatory = {}, 0
    mandatory_any = False
    for r in section_743b_results:
        trigger = r["trigger"]
        amount = cents(r["computation"]["section_743b_adjustment"], signed=True)
        if trigger == "section_754_election" and not section_754_election:
            raise guided("Schedule B (Form 1065)", "10b",
                "A section 743(b) result made under the election, but question 10a is No.",
                "Correct the section 754 election answer, or the section 743(b) workpaper whose trigger is the "
                "election.")
        if section_754_election:
            optional_743[r["transferee"]] = optional_743.get(r["transferee"], 0) + amount
        else:
            mandatory += amount
            mandatory_any = True
    optional_734 = {}
    for r in section_734b_results:
        if not r["adjustment_required"]:
            continue
        if not section_754_election and not r["substantial_basis_reduction"]:
            raise guided("Schedule B (Form 1065)", "10d",
                "A section 734(b) adjustment without the election needs a substantial basis reduction.",
                "Remove that section 734(b) result, or correct its election or substantial basis reduction facts.")
        for a in r["asset_allocation"]:
            amount = cents(a["adjustment"], signed=True)
            if section_754_election:
                optional_734[a["asset_id"]] = optional_734.get(a["asset_id"], 0) + amount
            else:
                mandatory += amount
                mandatory_any = True

    def totals(nets):
        return {"net_positive": usd(sum(v for v in nets.values() if v > 0)),
                "net_negative": usd(-sum(v for v in nets.values() if v < 0))}

    return {"10a": {"answer": section_754_election, "effective_date": effective_date},
            "10b": {"answer": bool(optional_743), **(totals(optional_743) if optional_743 else {}),
                    "statement_required": bool(optional_743)},
            "10c": {"answer": bool(optional_734), **(totals(optional_734) if optional_734 else {}),
                    "statement_required": bool(optional_734)},
            "10d": {"answer": mandatory_any, **({"total": usd(abs(mandatory))} if mandatory_any else {}),
                    "statement_required": mandatory_any},
            "10e": "Reserved for future use",
            "review": ["Netting per partner (10b) and per property (10c) follows the printed words and fits the "
                       "instructions' definitions of the aggregate amounts; confirm.",
                       "Attach the statement of each adjustment's computation and allocation "
                       "(the section 743(b) and 734(b) workpapers)."],
            "source": SOURCE}
