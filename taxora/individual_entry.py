"""The fill-in form for a simple 2025 Form 1040, shared by the desktop and web screens.

build() turns what was typed into the return file taxora.individual_filing takes; that module does all the
checking, so nothing is validated twice here.
"""
from taxora.individual_filing import CONFIRM_NOT, DEPENDENT, INCOME, RELATIONS

# kind: "text", "bool" (a check box), or a tuple of choices.
NONE_APPLY = ("None of these apply: claimed as someone's dependent; itemizing; foreign accounts or trusts; claiming "
              "the earned income credit; any other income, adjustment or credit; tips, overtime or car loan deduction; "
              "marketplace insurance; household employee; tax-exempt interest; dependent care or employer HSA; "
              "deceased filer; identity protection PIN; nonresident or dual-status alien; main home outside the U.S.")

_PERSON = [("first", "First name and middle initial", "text"), ("last", "Last name", "text"),
           ("ssn", "Social security number", "text"), ("occupation", "Occupation", "text"),
           ("born_before_1961", "Born before January 2, 1961", "bool"), ("blind", "Blind", "bool")]
_INCOME = {"wages": "Wages (W-2 box 1)", "medicare_wages": "Medicare wages (W-2 box 5)", "interest": "Taxable interest",
           "dividends": "Ordinary dividends", "qualified_dividends": "Qualified dividends",
           "ss_medicare_withheld": "Social security and Medicare tax withheld (W-2 boxes 4 and 6)",
           "pensions": "Pensions and annuities (1099-R box 1)", "pensions_taxable": "Taxable pensions (box 2a)",
           "ira_distributions": "IRA distributions (1099-R box 1)", "ira_taxable": "Taxable IRA amount (box 2a)",
           "social_security": "Social Security benefits (SSA-1099 box 5)"}
_DEPENDENT = {"first": "First name", "last": "Last name", "ssn": "Social security number",
              "relationship": "Relationship", "birth_date": "Birth date (YYYY-MM-DD)",
              "lived_with_you_over_half_year": "Lived with you more than half of 2025", "lived_in_us": "In the U.S.",
              "full_time_student": "Full-time student", "disabled": "Permanently and totally disabled",
              "us_citizen_or_resident": "U.S. citizen, national or resident",
              "meets_dependent_tests": "I checked that this person meets the dependency tests"}
_BOOLS = ("lived_with_you_over_half_year", "lived_in_us", "full_time_student", "disabled", "us_citizen_or_resident",
          "meets_dependent_tests")
DEPENDENT_ROWS, PAYER_ROWS = 4, 5


def _person(who, title):
    return (title, [(f"{who}.{name}", label, kind) for name, label, kind in _PERSON])


SECTIONS = (
    [("Filing status", [("filing_status", "Filing status", ("single", "mfj", "hoh")),
                        ("paid_over_half_cost_of_home", "Head of household: I paid over half the cost of the home", "bool")]),
     _person("taxpayer", "You"), _person("spouse", "Spouse (joint returns)"),
     ("Address", [("address.street", "Street", "text"), ("address.apt", "Apartment", "text"),
                  ("address.city", "City", "text"), ("address.state", "State", "text"), ("address.zip", "ZIP", "text")]),
     ("Income", [(f"income.{name}", _INCOME[name], "text") for name in INCOME]),
     ("Payments", [("payments.w2_withholding", "Federal tax withheld on W-2s", "text"),
                   ("payments.form1099_withholding", "Federal tax withheld on 1099s and SSA-1099", "text"),
                   ("payments.estimated_payments", "Estimated tax payments for 2025", "text")])]
    + [(f"Dependent {n + 1}", [(f"dependents.{n}.{name}", _DEPENDENT[name],
                                "bool" if name in _BOOLS else RELATIONS if name == "relationship" else "text")
                               for name in DEPENDENT]) for n in range(DEPENDENT_ROWS)]
    + [(f"{title} payers (only over $1,500)",
        [(f"{part}.{n}.{key}", f"Payer {n + 1} {key}", "text") for n in range(PAYER_ROWS) for key in ("name", "amount")])
       for part, title in (("interest_payers", "Interest"), ("dividend_payers", "Dividend"))]
    + [("Questions", [("digital_assets", "Did you receive, sell or exchange a digital asset in 2025?", ("no", "yes")),
                      ("none_apply", NONE_APPLY, "bool")])]
)


def build(values):
    """The return file for what was typed: {field name: text}, check boxes "1" when ticked."""
    given = {k: str(v).strip() for k, v in values.items() if str(v).strip()}
    on = lambda name: given.get(name) == "1"
    part = lambda prefix: {k[len(prefix):]: v for k, v in given.items() if k.startswith(prefix)}

    def person(who):
        out = part(f"{who}.")
        for flag in ("born_before_1961", "blind"):
            if flag in out:
                out[flag] = out[flag] == "1"
        return out

    q = {"filing_status": given.get("filing_status", ""), "taxpayer": person("taxpayer"),
         "address": part("address."), "income": part("income."), "payments": part("payments.")}
    if q["filing_status"] == "mfj":
        q["spouse"] = person("spouse")
    if "digital_assets" in given:
        q["digital_assets"] = given["digital_assets"] == "yes"
    if q["filing_status"] == "hoh":
        q["paid_over_half_cost_of_home"] = on("paid_over_half_cost_of_home")
    dependents = []
    for n in range(DEPENDENT_ROWS):
        row = part(f"dependents.{n}.")
        if row.get("first"):
            dependents.append({name: on(f"dependents.{n}.{name}") if name in _BOOLS else row.get(name, "")
                               for name in DEPENDENT})
    if dependents:
        q["dependents"] = dependents
    for payers in ("interest_payers", "dividend_payers"):
        rows = [[given.get(f"{payers}.{n}.name", ""), given.get(f"{payers}.{n}.amount", "0")]
                for n in range(PAYER_ROWS) if given.get(f"{payers}.{n}.name")]
        if rows:
            q[payers] = rows
    q["confirm"] = {}
    if on("none_apply"):
        listed = {"has_dependents": bool(dependents),
                  "age_65_or_blind": any(q.get(w, {}).get(f) for w in ("taxpayer", "spouse")
                                         for f in ("born_before_1961", "blind"))}
        q["confirm"] = {name: listed.get(name, False) for name in CONFIRM_NOT}
    return q
