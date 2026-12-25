"""Form 1065 (2025) Schedule K print model and the Analysis of Net Income (Loss) per Return.

Captions read 2026-12-14 from the IRS Assurance Testing System copy of Form 1065 (2025),
https://www.irs.gov/pub/irs-wi/ty25-f1065-ats-scenario-a.pdf. Analysis line 1 is printed
as "Net income (loss). Combine Schedule K, lines 1 through 11. From the result, subtract
the sum of Schedule K, lines 12 through 13e, and 21." Lines that only break out another
line (3a and 3b inside 3c, 4a and 4b inside 4c, 6b inside 6a, 9b and 9c inside 9a) are
not added again. Whether dividend equivalents on line 6c belong in that sum could not be
read from the instructions here, so a nonzero line 6c is refused for the analysis. Line
2 splits line 1 by partner type and must add up to it.

Amounts are the caller's computed or reviewed totals; this module adds only the printed
subtotals (3c, 4c) as checks and the analysis line. A missing line prints MISSING.
"""
from decimal import Decimal

from .form1065_print import build_page_print
from .money import money
from .diagnostics import refuse

SOURCE = "Form 1065 (2025) Schedule K and Analysis of Net Income (Loss), IRS ATS copy"
CAPTIONS = {
    "1": "Ordinary business income (loss) (page 1, line 23)",
    "2": "Net rental real estate income (loss) (attach Form 8825)",
    "3a": "Other gross rental income (loss)",
    "3b": "Expenses from other rental activities (attach statement)",
    "3c": "Other net rental income (loss). Subtract line 3b from line 3a",
    "4a": "Guaranteed payments: Services",
    "4b": "Guaranteed payments: Capital",
    "4c": "Total. Add lines 4a and 4b",
    "5": "Interest income",
    "6a": "Dividends and dividend equivalents: Ordinary dividends",
    "6b": "Qualified dividends",
    "6c": "Dividend equivalents",
    "7": "Royalties",
    "8": "Net short-term capital gain (loss) (attach Schedule D (Form 1065))",
    "9a": "Net long-term capital gain (loss) (attach Schedule D (Form 1065))",
    "9b": "Collectibles (28%) gain (loss)",
    "9c": "Unrecaptured section 1250 gain (attach statement)",
    "10": "Net section 1231 gain (loss) (attach Form 4797)",
    "11": "Other income (loss) (see instructions)",
    "12": "Section 179 deduction (attach Form 4562)",
    "13a": "Cash contributions",
    "13b": "Noncash contributions",
    "13c": "Investment interest expense",
    "13d": "Section 59(e)(2) expenditures",
    "13e": "Other deductions (see instructions)",
    "14a": "Net earnings (loss) from self-employment",
    "14b": "Gross farming or fishing income",
    "14c": "Gross nonfarm income",
    "15a": "Low-income housing credit (section 42(j)(5))",
    "15b": "Low-income housing credit (other)",
    "15c": "Qualified rehabilitation expenditures (rental real estate) (attach Form 3468, if applicable)",
    "15d": "Other rental real estate credits (see instructions)",
    "15e": "Other rental credits (see instructions)",
    "15f": "Other credits (see instructions)",
    "17a": "Post-1986 depreciation adjustment",
    "17b": "Adjusted gain or loss",
    "17c": "Depletion (other than oil and gas)",
    "17d": "Oil, gas, and geothermal properties—gross income",
    "17e": "Oil, gas, and geothermal properties—deductions",
    "17f": "Other AMT items (attach statement)",
    "18a": "Tax-exempt interest income",
    "18b": "Other tax-exempt income",
    "18c": "Nondeductible expenses",
    "19a": "Distributions of cash and marketable securities",
    "19b": "Distributions of other property",
    "20a": "Investment income",
    "20b": "Investment expenses",
    "20c": "Other items and amounts (attach statement)",
    "21": "Total foreign taxes paid or accrued",
}
CHECKBOXES = {
    "16a": "Attach Schedule K-2 (Form 1065), Partners' Distributive Share Items—International, and check this box "
           "to indicate that you are reporting items of international tax relevance",
    "16b": "Check this box if you qualified for an exception to filing Schedule K-2 (Form 1065)",
}
TYPED = ("11", "13e", "15d", "15e", "15f")
ANALYSIS_ADD = ("1", "2", "3c", "4c", "5", "6a", "7", "8", "9a", "10", "11")
ANALYSIS_SUBTRACT = ("12", "13a", "13b", "13c", "13d", "13e", "21")
ANALYSIS_LINE1 = ("Net income (loss). Combine Schedule K, lines 1 through 11. From the result, subtract the sum of "
                  "Schedule K, lines 12 through 13e, and 21.")
PARTNER_TYPES = ("corporate", "individual_active", "individual_passive", "partnership", "exempt_organization",
                 "nominee_other")
TYPE_HEADINGS = ("(i) Corporate", "(ii) Individual (active)", "(iii) Individual (passive)", "(iv) Partnership",
                 "(v) Exempt organization", "(vi) Nominee/Other")
ROW_LABELS = {"general": "a General partners", "limited": "b Limited partners"}


def _amt(label, v):
    if v is None:
        return None
    try:
        return money(v)
    except Exception:
        raise refuse('Form 1065', 'see message', f"Schedule K line {label} needs a dollar amount.", f"Schedule K line {label} needs a dollar amount.") from None


def schedule_k(amounts, *, types=None, checkboxes=None, tax_year=2025):
    """Return the Schedule K print model, refusing printed subtotals that don't add up.

    The 2024 printed Schedule K (f1065--2024.pdf page 5) has the same amount
    lines, captions and line numbers as 2025; its line 16 is one checkbox
    ("Attach Schedule K-2... check this box...") with no 16b exception box.
    """
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise refuse('Form 1065', 'n/a', "Form 1065 Schedule K supports tax years 2024 and 2025.", "Form 1065 Schedule K supports tax years 2024 and 2025.")
    if type(amounts) is not dict or set(amounts) - set(CAPTIONS):
        raise refuse('Form 1065', 'n/a', "Schedule K amounts use the printed line numbers only.", "Schedule K amounts use the printed line numbers only.")
    values = {k: _amt(k, amounts.get(k)) for k in CAPTIONS}
    for total, parts in (("3c", ("3a", "3b")), ("4c", ("4a", "4b"))):
        a, b = (values[p] for p in parts)
        if a is not None and b is not None:
            expect = a - b if total == "3c" else a + b
            if values[total] is None:
                values[total] = expect
            elif values[total] != expect:
                raise refuse('Form 1065', 'see message', f"Schedule K line {total} does not equal its printed computation.", f"Schedule K line {total} does not equal its printed computation.")
    types = types or {}
    if set(types) - set(TYPED):
        raise refuse('Form 1065', '11', "Only lines 11, 13e, 15d, 15e and 15f take a type.", "Only lines 11, 13e, 15d, 15e and 15f take a type.")
    for k in TYPED:
        if values[k] not in (None, Decimal("0.00")) and not (type(types.get(k)) is str and types[k].strip()):
            raise refuse('Form 1065', 'see message', f"Schedule K line {k} needs its type.", f"Schedule K line {k} needs its type.")
    checkboxes = checkboxes or {}
    if set(checkboxes) - set(CHECKBOXES) or any(type(v) is not bool for v in checkboxes.values()):
        raise refuse('Form 1065', 'n/a', "Schedule K checkboxes are 16a and 16b.", "Schedule K checkboxes are 16a and 16b.")
    if checkboxes.get("16a") and checkboxes.get("16b"):
        raise refuse('Form 1065', '16a', "Schedule K lines 16a and 16b are not both checked.", "Schedule K lines 16a and 16b are not both checked.")
    if tax_year == 2024 and checkboxes.get("16b"):
        raise refuse('Form 1065', '16b', "2024 Form 1065 Schedule K has no line 16b exception checkbox.", "2024 Form 1065 Schedule K has no line 16b exception checkbox.")
    captions = {k: c + (f" Type: {types[k]}" if k in types else "") for k, c in CAPTIONS.items()}
    model = build_page_print(f"Form 1065 ({tax_year}) Schedule K", tuple(CAPTIONS),
                             {k: None if v is None else f"{v:.2f}" for k, v in values.items()}, captions)
    source = (SOURCE if tax_year == 2025 else
              "Form 1065 (2024) Schedule K and Analysis of Net Income (Loss), printed f1065--2024.pdf")
    return {"print": model, "values": values, "checkboxes": {k: checkboxes.get(k, False) for k in CHECKBOXES},
            "source": source}


def analysis(schedule_k_model, by_partner_type):
    """Analysis of Net Income (Loss) per Return lines 1 and 2."""
    v = schedule_k_model["values"]
    needed = ANALYSIS_ADD + ANALYSIS_SUBTRACT + ("6c",)
    missing = [k for k in needed if v[k] is None]
    if missing:
        raise refuse('Form 1065', '1', f"Analysis line 1 needs Schedule K line {missing[0]}.", f"Analysis line 1 needs Schedule K line {missing[0]}.")
    if v["6c"] != 0:
        raise refuse('Form 1065', '1', "Analysis line 1 with dividend equivalents on line 6c is not built.", "Analysis line 1 with dividend equivalents on line 6c is not built.")
    line1 = sum((v[k] for k in ANALYSIS_ADD), Decimal("0.00")) - sum((v[k] for k in ANALYSIS_SUBTRACT),
                                                                    Decimal("0.00"))
    if type(by_partner_type) is not dict or set(by_partner_type) != set(ROW_LABELS):
        raise refuse('Form 1065', '2', "Analysis line 2 needs rows a (general) and b (limited partners).", "Analysis line 2 needs rows a (general) and b (limited partners).")
    rows, total = {}, Decimal("0.00")
    for row, cols in by_partner_type.items():
        if type(cols) is not dict or set(cols) != set(PARTNER_TYPES):
            raise refuse('Form 1065', '2', "Analysis line 2 needs all six partner-type columns.", "Analysis line 2 needs all six partner-type columns.")
        rows[row] = {c: money(cols[c]) for c in PARTNER_TYPES}
        total += sum(rows[row].values(), Decimal("0.00"))
    if total != line1:
        raise refuse('Form 1065', '2', f"Analysis line 2 adds up to {total}, not line 1 {line1}.", f"Analysis line 2 adds up to {total}, not line 1 {line1}.")
    return {"line1": line1, "line2": rows, "source": SOURCE}


def render_analysis(model):
    out = ["Analysis of Net Income (Loss) per Return", f"1  {ANALYSIS_LINE1}  {model['line1']:.2f}",
           "2  Analysis by partner type: " + " | ".join(TYPE_HEADINGS)]
    for row, label in ROW_LABELS.items():
        out.append(f"   {label}: " + " | ".join(f"{model['line2'][row][c]:.2f}" for c in PARTNER_TYPES))
    return "\n".join(out) + "\n"
