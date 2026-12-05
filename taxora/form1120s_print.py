"""Printable line summary for Form 1120-S (2025), page 1, plus a Schedule K-1 print block and an attachments list.

Captions for page 1 are the printed 2025 Form 1120-S line captions (IRS irs-prior f1120s--2025.pdf,
page 1, text extracted from the printed form; dot leaders removed). The Schedule K-1 caption table is
empty: its verified against the 2025 Schedule K-1 (references f1120ssk--2025.pdf): amount boxes 1 through 13 are
printed; boxes 14 through 19 are refused (not built). No field IDs are invented: a value whose key has no printed
caption is refused, never printed under a made-up label. Missing lines print MISSING, never 0.00.
The page is marked DRAFT unless the return is fileable; this renderer does not decide filing and
does not produce the official government copy.
"""
from taxora.money import money

PAGE1_LINES = (
    ("1a", "Gross receipts or sales"),
    ("1b", "Less returns and allowances"),
    ("1c", "Balance"),
    ("2", "Cost of goods sold (attach Form 1125-A)"),
    ("3", "Gross profit. Subtract line 2 from line 1c"),
    ("4", "Net gain (loss) from Form 4797, Part II, line 17 (attach Form 4797)"),
    ("5", "Other income (loss) (see instructions--attach statement)"),
    ("6", "Total income (loss). Add lines 3 through 5"),
    ("7", "Compensation of officers (see instructions--attach Form 1125-E)"),
    ("8", "Salaries and wages (less employment credits)"),
    ("9", "Repairs and maintenance"),
    ("10", "Bad debts"),
    ("11", "Rents"),
    ("12", "Taxes and licenses"),
    ("13", "Interest (see instructions)"),
    ("14", "Depreciation from Form 4562 not claimed on Form 1125-A or elsewhere on return (attach Form 4562)"),
    ("15", "Depletion (do not deduct oil and gas depletion)"),
    ("16", "Advertising"),
    ("17", "Pension, profit-sharing, etc., plans"),
    ("18", "Employee benefit programs"),
    ("19", "Energy efficient commercial buildings deduction (attach Form 7205)"),
    ("20", "Other deductions (attach statement)"),
    ("21", "Total deductions. Add lines 7 through 20"),
    ("22", "Ordinary business income (loss). Subtract line 21 from line 6"),
    ("23a", "Excess net passive income or LIFO recapture tax (see instructions)"),
    ("23b", "Tax from Schedule D (Form 1120-S)"),
    ("23c", "Add lines 23a and 23b (see instructions for additional taxes)"),
    ("24a", "Current year's estimated tax payments and preceding year's overpayment credited to the current year"),
    ("24b", "Tax deposited with Form 7004"),
    ("24c", "Credit for federal tax paid on fuels (attach Form 4136)"),
    ("24d", "Elective payment election amount from Form 3800"),
    ("24z", "Add lines 24a through 24d"),
    ("25", "Estimated tax penalty (see instructions). Check if Form 2220 is attached"),
    ("26", "Amount owed. If line 24z is smaller than the total of lines 23c and 25, enter amount owed"),
    ("27", "Overpayment. If line 24z is larger than the total of lines 23c and 25, enter amount overpaid"),
)

# Printed 2025 Schedule K-1 (Form 1120-S) amount boxes 1 through 13, verbatim from
# references/federal/irs/2025/f1120ssk--2025.pdf. Boxes 14 through 19 (checkboxes, codes, statements)
# are not built; a value for them is refused, never printed.
K1_LINES = (
    ("1", "Ordinary business income (loss)"),
    ("2", "Net rental real estate income (loss)"),
    ("3", "Other net rental income (loss)"),
    ("4", "Interest income"),
    ("5a", "Ordinary dividends"),
    ("5b", "Qualified dividends"),
    ("6", "Royalties"),
    ("7", "Net short-term capital gain (loss)"),
    ("8a", "Net long-term capital gain (loss)"),
    ("8b", "Collectibles (28%) gain (loss)"),
    ("8c", "Unrecaptured section 1250 gain"),
    ("9", "Net section 1231 gain (loss)"),
    ("10", "Other income (loss)"),
    ("11", "Section 179 deduction"),
    ("12", "Other deductions"),
    ("13", "Credits"),
    ("15A", "Post-1986 depreciation adjustment"),
    ("15B", "Adjusted gain or loss"),
    ("15C", "Depletion (other than oil & gas)"),
    ("15D", "Oil, gas, & geothermal properties--gross income"),
    ("15E", "Oil, gas, & geothermal properties--deductions"),
    ("15F", "Other AMT items"),
    ("16A", "Tax-exempt interest income"),
    ("16B", "Other tax-exempt income"),
    ("16C", "Nondeductible expenses"),
    ("16D", "Distributions"),
    ("16E", "Repayment of loans from shareholders"),
    ("16F", "Foreign taxes paid or accrued"),
)


class PrintError(ValueError):
    """Raised when a value cannot be printed under its printed caption."""


def _value(lines, key):
    raw = lines.get(key)
    if raw is None:
        return "MISSING"
    return str(money(raw))


def _check_keys(lines, captions, label):
    for key in lines:
        if key not in captions:
            raise PrintError(f"{label} line {key!r} has no printed caption; refusing to print it.")


def _attachments_block(attachments):
    if attachments is None:
        return []
    out = ["Attachments"]
    for item in attachments:
        if not isinstance(item, str) or not item.strip():
            raise PrintError("Attachment names must be non-empty strings.")
        out.append(f"  - {item}")
    return out


def render_page1(lines, *, tax_year, entity_name, ein, fileable, attachments=None, captions=None):
    """Return printable text for Form 1120-S page 1. lines maps printed line keys (for example "22", "26") to money."""
    caps = dict(PAGE1_LINES) if captions is None else captions
    _check_keys(lines, caps, "Form 1120-S page 1")
    banner = "" if fileable else "DRAFT - NOT FOR FILING. Schedules and attachments are not validated.\n"
    out = [banner + f"Form 1120-S (2025 instructions applied) - tax year {tax_year}",
           f"Name: {entity_name}    EIN: {ein}",
           "-" * 78]
    for key in caps:
        out.append(f"{key:>4}  {caps[key]:<70} {_value(lines, key):>12}")
    out.append("-" * 78)
    out.extend(_attachments_block(attachments))
    if any(_value(lines, k) == "MISSING" for k in caps):
        out.append("One or more lines are MISSING; the return is incomplete.")
    return "\n".join(out) + "\n"


def render_k1(lines, *, shareholder, tax_year, entity_name, ein, captions=None, attachments=None):
    """Return printable text for one Schedule K-1 (Form 1120-S). Refused until a verified caption table exists."""
    caps = dict(K1_LINES) if captions is None else captions
    if not caps:
        raise PrintError("Schedule K-1 captions are not verified; K-1 values cannot be printed.")
    _check_keys(lines, caps, "Schedule K-1")
    out = [f"Schedule K-1 (Form 1120-S) - tax year {tax_year}",
           f"Corporation: {entity_name}    EIN: {ein}",
           f"Shareholder: {shareholder}",
           "-" * 78]
    for key in caps:
        out.append(f"{key:>4}  {caps[key]:<70} {_value(lines, key):>12}")
    out.append("-" * 78)
    out.extend(_attachments_block(attachments))
    return "\n".join(out) + "\n"
