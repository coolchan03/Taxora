"""Form 1041 (2025) page 1, lines 1 through 24: printed captions and a print model for the existing chain.

Sources and licence:
- Line numbers and captions: the printed 2025 Form 1041 page 1 (references/federal/irs/2025/f1041--2025.pdf).
  U.S. government work. Captions were read from the extracted PDF text and match its wording.
- OpenTaxSolver has no Form 1041 code; nothing is copied from it.
- The arithmetic lives in taxora/form1041_chain.py (compute_page1); this module prints it. It does not compute.

Rules:
- Only printed line keys are accepted. A line with no value prints MISSING, never 0.00.
- Lines 25 onward (payments and tax) are not in this module.
"""
from taxora.money import money

PAGE1_LINES = (
    ("1", "Interest income"),
    ("2a", "Total ordinary dividends"),
    ("2b", "Qualified dividends allocable to: (1) Beneficiaries, (2) Estate or trust"),
    ("3", "Business income or (loss). Attach Schedule C (Form 1040)"),
    ("4", "Capital gain or (loss). Attach Schedule D (Form 1041)"),
    ("5", "Rents, royalties, partnerships, other estates and trusts, etc. Attach Schedule E (Form 1040)"),
    ("6", "Farm income or (loss). Attach Schedule F (Form 1040)"),
    ("7", "Ordinary gain or (loss). Attach Form 4797"),
    ("8", "Other income. List type and amount"),
    ("9", "Total income. Combine lines 1, 2a, and 3 through 8"),
    ("10", "Interest. Check if Form 4952 is attached"),
    ("11", "Taxes"),
    ("12", "Fiduciary fees. If only a portion is deductible under section 67(e), see instructions"),
    ("13", "Charitable deduction (from Schedule A, line 7)"),
    ("14", "Attorney, accountant, and return preparer fees. If only a portion is deductible under section 67(e), "
           "see instructions"),
    ("15a", "Other deductions (attach schedule). See instructions for deductions allowable under section 67(e)"),
    ("15b", "Net operating loss deduction. See instructions"),
    ("16", "Add lines 10 through 15b"),
    ("17", "Adjusted total income or (loss). Subtract line 16 from line 9"),
    ("18", "Income distribution deduction (from Schedule B, line 15). Attach Schedules K-1 (Form 1041)"),
    ("19", "Estate tax deduction including certain generation-skipping taxes (attach computation)"),
    ("20", "Qualified business income deduction. Attach Form 8995 or 8995-A"),
    ("21", "Exemption"),
    ("22", "Add lines 18 through 21"),
    ("23", "Taxable income. Subtract line 22 from line 17. If a loss, see instructions"),
    ("24", "Total tax (from Schedule G, Part I, line 9)"),
)

_KEYS = {k for k, _ in PAGE1_LINES}
# Keys the existing chain (taxora/form1041_chain.py compute_page1) returns for page 1 lines.
CHAIN_PAGE1_KEYS = ("9", "16", "17", "18", "19", "20", "21", "22", "23", "24")


class Form1041PrintError(ValueError):
    """Raised for a key that is not a printed page 1 line."""


def _money(value):
    return money(value) if isinstance(value, str) else money(str(value))


def render_page1(values, *, estate_or_trust_name, ein):
    """Return printable text for Form 1041 page 1, lines 1 through 24. values maps printed keys to money."""
    unknown = [k for k in values if k not in _KEYS]
    if unknown:
        raise Form1041PrintError(f"Form 1041 page 1 line {unknown[0]!r} is not a printed line; refusing it.")
    out = [
        "Form 1041 (2025) - page 1, lines 1 through 24",
        f"Name of estate or trust: {estate_or_trust_name}    EIN: {ein}",
        "-" * 110,
    ]
    for key, caption in PAGE1_LINES:
        raw = values.get(key)
        shown = "MISSING" if raw is None else format(_money(raw), ".2f")
        out.append(f"{key:>4}  {caption:<92} {shown:>12}")
    return "\n".join(out) + "\n"
