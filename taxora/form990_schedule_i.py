"""Schedule I (Form 990) Part II (grants to domestic organizations and governments) counts and totals, and Part III
(grants to domestic individuals) totals.

Source: Schedule I (Form 990) and instructions, Rev. 12-2024 (irs.gov/pub/irs-pdf/f990si.pdf, i990si.pdf; hashes in
data/irs-990-schedules-pdf-sha256.json); no 2025-named file is posted, so this is the latest posting, to be confirmed
against the 2025 revision.
  Part II line 1: "Enter information only for each recipient ... that received more than $5,000 aggregate of grants or
    assistance"; (d) cash grants, (e) noncash assistance; line 2 = the number of listed recipients that are section
    501(c)(3) organizations, churches, integrated auxiliaries of churches or domestic governments; line 3 = the number
    that aren't (including tax-exempt organizations under other 501(c) sections and taxable ones);
  Part III: (c) cash grant and (d) noncash assistance by type of assistance.
  Tie used: the listed Part II recipients are a subset of Form 990 Part IX line 1 column (A), so their (d)+(e) total
    cannot exceed it; Part III's (c)+(d) total cannot exceed Form 990 Part IX line 2 column (A).
Refused (ValueError): a listed recipient whose cash plus noncash is $5,000 or less, a recipient kind other than
"exempt_or_government" or "other", a negative amount, a listed total above the Part IX amount, and an unreviewed set.
Not built: columns (a)-(c), (f)-(h) text, Part I narratives, Part IV, and the grants-to-foreign Schedule F.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
THRESHOLD = Decimal("5000.00")
KINDS = ("exempt_or_government", "other")


def _a(label, v):
    if v is None:
        raise refuse('Form 990', 'n/a', f"Schedule I {label} is missing; enter 0 if none.", f"Schedule I {label} is missing; enter 0 if none.")
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 990', 'n/a', f"Schedule I {label} cannot be negative.", f"Schedule I {label} cannot be negative.")
    return m


def part2(*, recipients, form990_part9_line1_a, reviewed):
    """recipients: [{"kind": ..., "cash": amount, "noncash": amount}]. Returns lines 2, 3 and the totals."""
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Schedule I requires an explicitly reviewed input set.", "Schedule I requires an explicitly reviewed input set.")
    exempt = other = 0
    cash = noncash = ZERO
    for r in recipients:
        if r.get("kind") not in KINDS:
            raise refuse('Form 990', 'n/a', "Schedule I Part II recipient kind must be exempt_or_government or other.", "Schedule I Part II recipient kind must be exempt_or_government or other.")
        c, n = _a("Part II column (d)", r["cash"]), _a("Part II column (e)", r["noncash"])
        if c + n <= THRESHOLD:
            raise refuse('Form 990', 'n/a', "Schedule I Part II lists only recipients that received more than $5,000; remove this "
                             "recipient.", "Schedule I Part II lists only recipients that received more than $5,000; remove this "
                             "recipient.")
        exempt += r["kind"] == "exempt_or_government"
        other += r["kind"] == "other"
        cash += c
        noncash += n
    if cash + noncash > _a("Form 990 Part IX line 1(A)", form990_part9_line1_a):
        raise refuse('Form 990', '1', "Schedule I Part II listed recipients exceed Form 990 Part IX line 1 column (A).", "Schedule I Part II listed recipients exceed Form 990 Part IX line 1 column (A).")
    return {"line2": exempt, "line3": other, "total_cash": cash, "total_noncash": noncash}


def part3(*, rows, form990_part9_line2_a, reviewed):
    """rows: [{"cash": amount, "noncash": amount}] by type of assistance."""
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Schedule I requires an explicitly reviewed input set.", "Schedule I requires an explicitly reviewed input set.")
    cash = sum((_a("Part III column (c)", r["cash"]) for r in rows), ZERO)
    noncash = sum((_a("Part III column (d)", r["noncash"]) for r in rows), ZERO)
    if cash + noncash > _a("Form 990 Part IX line 2(A)", form990_part9_line2_a):
        raise refuse('Form 990', '2', "Schedule I Part III totals exceed Form 990 Part IX line 2 column (A).", "Schedule I Part III totals exceed Form 990 Part IX line 2 column (A).")
    return {"total_cash": cash, "total_noncash": noncash}
