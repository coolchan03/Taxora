"""Ohio 2025 CCA Form 120-17-BR Schedule Y Part B, business loss worksheet.

Pinned sources (references/state-local/US-OH/2025; SHA-256 in data/oh-2025-sources-sha256.json):
  cca-br.pdf - 2025 CCA Net Profit Tax Return (CCA 120-17-BR), page 2 Schedule Y Part B and the page 1 line 3C
      reference ("Less allowable and unexpired net operating loss (Complete Schedule Y-Part B)");
  cca-2025-np-instructions.pdf - 2025 CCA Net Profit Instruction Booklet (losses may be carried forward for a
      maximum of 5 years, may not be carried back, and for taxpayers paying multiple municipalities are
      allocated in the same manner as taxable net profits; line 3C and line 4 instructions).

Schedule Y Part B has one row for each CCA member municipality printed on the form (plus JEDD/JEDZ lines that
are not built here):
  Column (A) = 2025 unapportioned adjusted federal taxable income after Schedule X adjustments (footnote 1:
      for each municipality with apportionable income this amount should equal line 3A on the Net Profit
      return);
  Column (B) = 2020-2024 unapportioned net operating loss, entered as a negative amount (footnote 2: see
      ORC 718.01(D)(3));
  Column 3 "Sum(A) through (B)" = adjusted 2025 unapportioned AFTI; footnote 3 says to enter this amount in
      Schedule Y Part A and multiply by the apportionment ratio to determine taxable income for the
      municipality/JEDD/JEDZ.
The form prints no floor on column 3 and notes that NOL calculations are subject to adjustment pending
changes to ORC 718; the literal sum A + B is returned, and any negative sum is reported as an unused loss
that may be carried forward (five-year limit, no carryback).

Refused: unreviewed input, more than the 36 CCA member rows printed on the form, an unknown or repeated
municipality, a positive column (B) amount (the form requires the prior-year NOL as a negative amount), and
JEDD/JEDZ lines (not built). Entered, not computed: which prior-year losses are unexpired under the 5-year
rule, and the Schedule Y Part A apportionment percentages.
"""
import re
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO
from taxora.entry_state_tables import Box, rows
from taxora.money import money
from taxora.release_scope import require_state_package
from taxora.state_oh_local import CCA
from .diagnostics import refuse

FORM = "OH CCA loss worksheet"
CENT = Decimal("0.01")
MEMBERS = tuple(CCA)
SOURCES = {
    "form": "references/state-local/US-OH/2025/cca-br.pdf",
    "instructions": "references/state-local/US-OH/2025/cca-2025-np-instructions.pdf",
}
ENTRY_TABLES = {
    "members": rows(Box("municipality", "CCA member municipality printed on Schedule Y Part B", "text", True),
                    Box("income_2025", "Column (A): 2025 unapportioned adjusted federal taxable income (after Schedule X)"),
                    Box("prior_nol", "Column (B): 2020-2024 unapportioned NOL (enter as negative)"), limit=len(MEMBERS)),
}
ENTRY_CAPTIONS = {"members": "Schedule Y Part B rows: CCA member, column (A) income, column (B) prior-year NOL (negative)"}


def _slug(name):
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def _member_name(value):
    text = " ".join(str(value or "").split())
    if not text:
        raise refuse(FORM, "Municipality", f"{FORM}: each row needs a CCA member municipality name.", "Use a name printed on Schedule Y Part B, such as Cleveland.")
    key = text.lower().replace("county", "cnty")
    for member in MEMBERS:
        if member.lower().replace("county", "cnty") == key:
            return member
    raise refuse(FORM, "Municipality", f"{FORM}: {text!r} is not a CCA member municipality printed on Schedule Y Part B.",
                 "Use a CCA member name printed on the form, such as Burton, Cleveland or West Milton. JEDD/JEDZ lines are not built.")


def _amount(value, label, *, signed=False):
    try:
        raw = money("0" if value in (None, "") else str(value))
    except Exception:
        raise refuse(FORM, label, f"{FORM} {label} is not a dollar amount.", "Enter a dollar amount, for example 100000.00.") from None
    amount = raw.quantize(CENT, rounding=ROUND_HALF_UP)
    if amount < 0 and not signed:
        raise refuse(FORM, label, f"{FORM} {label} cannot be negative.", f"Enter {label} as zero or more.")
    return amount


def compute_cca_loss_worksheet(*, members=None, reviewed=False):
    """CCA Form 120-17-BR Schedule Y Part B: per-member columns (A), (B) and Sum(A) through (B)."""
    require_state_package("OH")
    if not reviewed:
        raise refuse(FORM, "Review", f"{FORM} input must be reviewed.", "Review every entered amount before calculating.")
    if members is None:
        members = []
    if not isinstance(members, (list, tuple)):
        raise refuse(FORM, "Members", f"{FORM}: members must be a list of rows.", "Use one row per CCA member municipality.")
    if not members:
        raise refuse(FORM, "Members", f"{FORM}: enter at least one CCA member row.", "Enter the municipality, column (A) income and column (B) prior-year NOL.")
    if len(members) > len(MEMBERS):
        raise refuse(FORM, "Members", f"{FORM} has {len(MEMBERS)} CCA member rows on the form.", "Combine or remove extra rows.")
    out, detail, seen = {}, [], set()
    total_a = total_b = total_sum = ZERO
    for index, row in enumerate(members, 1):
        if type(row) is not dict or not set(row) <= {"municipality", "income_2025", "prior_nol"} or "municipality" not in row:
            raise refuse(FORM, f"Row {index}", f"{FORM} row {index} must have a municipality, column (A) income and column (B) prior-year NOL.", "Use the member boxes.")
        name = _member_name(row.get("municipality"))
        if name in seen:
            raise refuse(FORM, f"Row {index}", f"{FORM}: {name} appears more than once.", "Combine the amounts for one municipality on one row.")
        seen.add(name)
        income = _amount(row.get("income_2025"), f"{name} column (A) 2025 unapportioned adjusted federal taxable income", signed=True)
        prior = _amount(row.get("prior_nol", "0"), f"{name} column (B) prior-year unapportioned NOL", signed=True)
        if prior > 0:
            raise refuse(FORM, f"{name} column (B)", f"{FORM}: {name} column (B) 2020-2024 unapportioned NOL must be entered as a negative amount or zero.",
                         "Enter the prior-year NOL with a minus sign, for example -30000.00.")
        adjusted = income + prior
        slug = _slug(name)
        out[f"{slug}_a"], out[f"{slug}_b"], out[f"{slug}_sum"] = income, prior, adjusted
        detail.append({"municipality": name, "a": income, "b": prior, "sum": adjusted, "unused_loss": max(ZERO, -adjusted)})
        total_a += income
        total_b += prior
        total_sum += adjusted
    out.update({"total_a": total_a, "total_b": total_b, "total_sum": total_sum, "rows": detail,
                "verification": "Official pinned 2025 CCA Form 120-17-BR page 2 Schedule Y Part B and 2025 CCA Net Profit Instruction Booklet.",
                "note": "Column 3 enters Schedule Y Part A and is multiplied by the apportionment ratio (form footnote 3). The form prints no floor on column 3; NOL calculations are subject to adjustment pending changes to ORC 718.",
                "sources": dict(SOURCES)})
    return out
