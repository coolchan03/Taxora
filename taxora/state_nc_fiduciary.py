"""North Carolina 2025 Form D-407 (Estates and Trusts Income Tax Return): page 1 lines 1-17 with Schedules A and B.

Pinned official sources (references/state-local/US-NC/2025/, SHA-256 in data/nc-2025-sources-sha256.json):
  2025-d-407-web-fill-version.pdf (D-407 Web-Fill 9-25) and
  2025-d-407a-instructions-estates-and-trusts-income-tax-return.pdf (D-407A, Web 1-26).

Rules from the 2025 form and D-407A instructions (pp. 1-5):
  line 1 = federal taxable income including ESBT income; line 2 = Schedule A fiduciary column line 4;
  line 3 = 1 + 2; line 4 = Schedule A fiduciary column line 5; line 5 = 3 - 4;
  line 6 = Schedule B line 5 (income not taxable to North Carolina; can be negative);
  line 7 = 5 - 6; line 8 = 4.25% of line 7 when line 7 is positive (zero for a loss);
  line 9a-9e = tax credits (D-407TC line 14), paid with extension, paid by partnerships or S corporations,
  N.C. tax withheld reported on Form 1099, and other payments; line 10 = 9a + 9b + 9c + 9d + 9e;
  line 11 = 8 - 10 when positive; line 14 = 10 - 8 when positive;
  line 12a = penalties, line 12b = interest, line 12c = 12a + 12b; line 13 = 11 + 12c;
  line 15 + line 16 cannot be more than line 14; line 17 = 14 - 15 - 16.
  Schedule A: fiduciary column lines 3-5 (net N.C. source income, additions, deductions) and up to three
  beneficiary columns (lines 1-5); line 3 is entered (D-407A: it should reflect the D-407 NC K-1 lines 6 + 7 - 8).
  Schedule B: lines 1-2 (intangible and non-North Carolina source income for nonresident beneficiaries) and
  lines 3-4 (undistributed income for resident beneficiaries that meets Kaestner); line 5 = lines 1-4 = line 6.
Entered, not computed: the federal starting figure, Schedule A lines 3-5 and beneficiary columns, Schedule B
lines 1-4, credits and payments (9a-9e), penalties and interest (12a-12b), and fund contributions (15-16).
The ESBT tax worksheet, D-407TC and Form NC K-1 are not built here.
Refused: unreviewed input, bad amounts, more than three beneficiary columns (attach a separate schedule),
tax credits above line 8 tax, and contributions above the line 14 overpayment.
"""
from decimal import Decimal

from taxora._state_business import over, read, reviewed_only, times, total
from taxora.entry_state_tables import Box, record, rows
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, signed
from .diagnostics import refuse

STATE = "North Carolina"
REFUSE_FORM = "State NC D-407"
RATE = Decimal("0.0425")

SCHEDULE_A = (("3", "Fiduciary column line 3: net N.C. source income (from D-407 NC K-1 lines 6 + 7 - 8)"),
              ("4", "Fiduciary column line 4: additions to income (from Form NC-PE)"),
              ("5", "Fiduciary column line 5: deductions from income (from Form NC-PE)"))
SCHEDULE_B = (("1", "Line 1: intangible income for the benefit of nonresident beneficiaries"),
              ("2", "Line 2: nonresident beneficiaries' income from sources outside North Carolina"),
              ("3", "Line 3: intangible income for the benefit of resident beneficiaries (Kaestner)"),
              ("4", "Line 4: resident beneficiaries' income from sources outside North Carolina (Kaestner)"))
PAYMENTS = (("9a", "Line 9a: tax credits (Form D-407TC, line 14)"), ("9b", "Line 9b: tax paid with extension"),
            ("9c", "Line 9c: tax paid by partnerships or S corporations"), ("9d", "Line 9d: North Carolina tax withheld reported on Form 1099"),
            ("9e", "Line 9e: other payments"), ("12a", "Line 12a: penalties"), ("12b", "Line 12b: interest"),
            ("15", "Line 15: N.C. Nongame and Endangered Wildlife Fund contribution"), ("16", "Line 16: N.C. Education Endowment Fund contribution"))
BENEFICIARY_BOXES = ("id", "name", "income", "additions", "deductions")

ENTRY_TABLES = {
    "schedule_a": record(Box("3", SCHEDULE_A[0][1]), Box("4", SCHEDULE_A[1][1]), Box("5", SCHEDULE_A[2][1])),
    "beneficiaries": rows(Box("id", "Line 1: identifying number"), Box("name", "Line 2: beneficiary name"),
                          Box("income", "Line 3: net N.C. source income"), Box("additions", "Line 4: additions"),
                          Box("deductions", "Line 5: deductions")),
    "schedule_b": record(*SCHEDULE_B),
    "payments": record(*PAYMENTS),
}
ENTRY_CAPTIONS = {
    "federal_taxable_income": "Line 1: federal taxable income including ESBT income (Form 1041)",
    "schedule_a": "Schedule A: fiduciary column (lines 3-5)", "beneficiaries": "Schedule A: beneficiary columns (up to three)",
    "schedule_b": "Schedule B: income not taxable to North Carolina", "payments": "Page 1 lines 9a-9e, 12a-12b, 15-16",
}


def _beneficiary(i, raw):
    if not isinstance(raw, dict):
        raise refuse(REFUSE_FORM, "n/a", f"North Carolina D-407 Schedule A beneficiary {i} must be an object.", f"North Carolina D-407 Schedule A beneficiary {i} must be an object.")
    unknown = sorted(set(raw) - set(BENEFICIARY_BOXES))
    if unknown:
        raise refuse(REFUSE_FORM, "n/a", f"North Carolina D-407 Schedule A beneficiary {i}: no such box: {', '.join(unknown)}.", f"North Carolina D-407 Schedule A beneficiary {i}: no such box: {', '.join(unknown)}.")
    return {"id": str(raw.get("id") or "").strip(), "name": str(raw.get("name") or "").strip(),
            "3": signed(str(raw.get("income") or "0")),
            "4": amount(STATE, f"Schedule A beneficiary {i} line 4", str(raw.get("additions") or "0")),
            "5": amount(STATE, f"Schedule A beneficiary {i} line 5", str(raw.get("deductions") or "0"))}


def compute_d407(*, federal_taxable_income="0", schedule_a=None, beneficiaries=None, schedule_b=None, payments=None, reviewed=False):
    """North Carolina 2025 Form D-407 page 1 lines 1-17 with Schedule A and Schedule B."""
    require_state_package("NC")
    reviewed_only("North Carolina", "Form D-407", reviewed)
    out = {}
    if schedule_a is not None and not isinstance(schedule_a, dict):
        raise refuse(REFUSE_FORM, "n/a", "North Carolina D-407 Schedule A fiduciary column must be a table of lines 3 to 5.", "North Carolina D-407 Schedule A fiduciary column must be a table of lines 3 to 5.")
    sa = schedule_a or {}
    unknown = sorted(set(sa) - {"3", "4", "5"})
    if unknown:
        raise refuse(REFUSE_FORM, "n/a", "North Carolina D-407 Schedule A fiduciary column: no such line: " + ", ".join(unknown) + ".",
                     "North Carolina D-407 Schedule A fiduciary column: no such line.")
    if beneficiaries is not None and not isinstance(beneficiaries, (list, tuple)):
        raise refuse(REFUSE_FORM, "n/a", "North Carolina D-407 Schedule A beneficiaries must be a list of beneficiary rows.", "North Carolina D-407 Schedule A beneficiaries must be a list of beneficiary rows.")
    beneficiaries = list(beneficiaries or [])
    if len(beneficiaries) > 3:
        raise refuse(REFUSE_FORM, "n/a", "North Carolina D-407 Schedule A prints three beneficiary columns; attach a separate schedule for additional beneficiaries.",
                     "North Carolina D-407 Schedule A prints three beneficiary columns; attach a separate schedule for additional beneficiaries.")
    out["schedule_a"] = {"fiduciary": {"3": signed(str(sa.get("3") or "0")),
                                       "4": amount(STATE, "Schedule A fiduciary line 4", str(sa.get("4") or "0")),
                                       "5": amount(STATE, "Schedule A fiduciary line 5", str(sa.get("5") or "0"))},
                         "beneficiaries": [_beneficiary(i, raw) for i, raw in enumerate(beneficiaries, 1)]}
    if schedule_b is not None and not isinstance(schedule_b, dict):
        raise refuse(REFUSE_FORM, "n/a", "North Carolina D-407 Schedule B must be a table of lines 1 to 4.", "North Carolina D-407 Schedule B must be a table of lines 1 to 4.")
    sb = read(STATE, schedule_b, SCHEDULE_B, negative=True)
    sb["5"] = total(sb, ("1", "2", "3", "4"))
    out["schedule_b"] = sb
    out["1"] = signed(str(federal_taxable_income or "0"))
    out["2"] = out["schedule_a"]["fiduciary"]["4"]
    out["3"] = out["1"] + out["2"]
    out["4"] = out["schedule_a"]["fiduciary"]["5"]
    out["5"] = out["3"] - out["4"]
    out["6"] = sb["5"]
    out["7"] = out["5"] - out["6"]
    out["8"] = times(max(out["7"], ZERO), RATE)
    out.update(read(STATE, payments, PAYMENTS))
    if out["9a"] > out["8"]:
        raise refuse(REFUSE_FORM, "n/a", "North Carolina D-407 line 9a tax credits cannot be more than the line 8 income tax.", "North Carolina D-407 line 9a tax credits cannot be more than the line 8 income tax.")
    out["10"] = total(out, ("9a", "9b", "9c", "9d", "9e"))
    out["11"], out["14"] = over(out["8"], out["10"]), over(out["10"], out["8"])
    out["12c"] = out["12a"] + out["12b"]
    out["13"] = out["11"] + out["12c"]
    if out["15"] + out["16"] > out["14"]:
        raise refuse(REFUSE_FORM, "n/a", "North Carolina D-407 lines 15 and 16 cannot be more than the line 14 overpayment.", "North Carolina D-407 lines 15 and 16 cannot be more than the line 14 overpayment.")
    out["17"] = out["14"] - out["15"] - out["16"]
    return out
