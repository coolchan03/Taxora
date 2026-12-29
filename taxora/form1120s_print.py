"""Printable line summary for Form 1120-S (2025), page 1, plus a Schedule K-1 print block and an attachments list.

Captions for page 1 are the printed 2025 Form 1120-S line captions (IRS irs-prior f1120s--2025.pdf,
page 1, text extracted from the printed form; dot leaders removed). The Schedule K-1 caption table covers amount
boxes 1 through 13, codes for boxes 15, 16 and 17 (captions from the 2025 Schedule K-1 instructions, i1120ssk--2025.pdf,
and the printed form f1120ssk--2025.pdf). Boxes 14, 18 and 19 are not built and are refused. No field IDs are invented: a value whose key has no printed
caption is refused, never printed under a made-up label. Missing lines print MISSING, never 0.00.
The page is marked DRAFT unless the return is fileable; this renderer does not decide filing and
does not produce the official government copy.
"""
from taxora.diagnostics import DiagnosticError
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
# references/federal/irs/2025/f1120ssk--2025.pdf. Box 15 and 16 code captions are the code headings printed in
# references/federal/irs/2025/i1120ssk--2025.pdf (Instructions for Schedule K-1). Box 17 code captions are the
# code headings of the same instructions (Box 17, Other Information). Reserved codes are not printed.
# Boxes 14, 18 and 19 (checkboxes) are not in this table.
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
    ("17A", "Investment income"),
    ("17B", "Investment expenses"),
    ("17C", "Qualified rehabilitation expenditures (other than rental real estate)"),
    ("17D", "Basis of energy property"),
    ("17E", "Recapture of low-income housing credit (section 42(j)(5))"),
    ("17F", "Recapture of low-income housing credit (other)"),
    ("17G", "Recapture of investment credit"),
    ("17H", "Recapture of other credits"),
    ("17I", "Look-back interest--completed long-term contracts"),
    ("17J", "Look-back interest--income forecast method"),
    ("17K", "Dispositions of property with section 179 deductions"),
    ("17L", "Recapture of section 179 deduction"),
    ("17M", "Section 453(l)(3) information"),
    ("17N", "Section 453A(c) information"),
    ("17O", "Section 1260(b) information"),
    ("17P", "Interest allocable to production expenditures"),
    ("17Q", "Capital construction fund (CCF) nonqualified withdrawals"),
    ("17R", "Depletion information--oil and gas"),
    ("17U", "Net investment income"),
    ("17V", "Section 199A information"),
    ("17AA", "Excess taxable income"),
    ("17AB", "Excess business interest income"),
    ("17AC", "Gross receipts for section 448(c)"),
    ("17AJ", "Excess business loss limitation"),
    ("17AN", "Farming and fishing income"),
    ("17AP", "Inversion gain"),
    ("17AS", "Qualifying advanced coal project and gasification project property"),
    ("17AT", "Qualifying advanced energy project property"),
    ("17AU", "Advanced manufacturing investment property"),
    ("17AV", "Clean electricity investment"),
    ("17AW", "Reportable transactions"),
    ("17BA", "Domestic research or experimental expenditures"),
    ("17ZZ", "Other"),
)

# Printed 2025 Schedule K-1 checkboxes (captions from f1120ssk--2025.pdf, dot leaders removed).
# PARTIAL: box 14 prints the checkbox only; the Schedule K-3 it refers to is not built.
# PARTIAL: boxes 18 and 19 print the checkbox only; the attached statements they refer to are not built.
K1_CHECKBOXES = (
    ("14", "Schedule K-3 is attached if checked"),
    ("18", "More than one activity for at-risk purposes*"),
    ("19", "More than one activity for passive activity purposes*"),
)
K1_CHECKBOX_FOOTNOTE = "* See attached statement for additional information."

# Printed 2025 Schedule K (Form 1120-S) amount lines and captions.
SCHEDULE_K_LINES = (
    ("1", "Ordinary business income (loss) (page 1, line 22)"),
    ("2", "Net rental real estate income (loss) (attach Form 8825)"),
    ("3a", "Other gross rental income (loss)"),
    ("3b", "Expenses from other rental activities (attach statement)"),
    ("3c", "Other net rental income (loss). Subtract line 3b from line 3a"),
    ("4", "Interest income"),
    ("5a", "Ordinary dividends"),
    ("5b", "Qualified dividends"),
    ("6", "Royalties"),
    ("7", "Net short-term capital gain (loss) (attach Schedule D (Form 1120-S))"),
    ("8a", "Net long-term capital gain (loss) (attach Schedule D (Form 1120-S))"),
    ("8b", "Collectibles (28%) gain (loss)"),
    ("8c", "Unrecaptured section 1250 gain (attach statement)"),
    ("9", "Net section 1231 gain (loss) (attach Form 4797)"),
    ("10", "Other income (loss) (see instructions)"),
    ("11", "Section 179 deduction (attach Form 4562)"),
    ("12a", "Cash charitable contributions"),
    ("12b", "Noncash charitable contributions"),
    ("12c", "Investment interest expense"),
    ("12d", "Section 59(e)(2) expenditures"),
    ("12e", "Other deductions (see instructions)"),
    ("16f", "Foreign taxes paid or accrued"),
    ("18", "Income (loss) reconciliation"),
)

SCHEDULE_M1_LINES = (
    ("1", "Net income (loss) per books"),
    ("2", "Income included on Schedule K, lines 1, 2, 3c, 4, 5a, 6, 7, 8a, 9, and 10, not recorded on books this year"),
    ("3a", "Expenses recorded on books not included on Schedule K: Depreciation"),
    ("3b", "Expenses recorded on books not included on Schedule K: Travel and entertainment"),
    ("4", "Add lines 1 through 3"),
    ("5a", "Income recorded on books not included on Schedule K: Tax-exempt interest"),
    ("6a", "Deductions included on Schedule K not charged against book income: Depreciation"),
    ("7", "Add lines 5 and 6"),
    ("8", "Income (loss) (Schedule K, line 18). Subtract line 7 from line 4"),
)

SCHEDULE_M2_LINES = (
    ("1", "Balance at beginning of tax year"),
    ("2", "Ordinary income from page 1, line 22"),
    ("3", "Other additions"),
    ("4", "Loss from page 1, line 22"),
    ("5", "Other reductions"),
    ("6", "Combine lines 1 through 5"),
    ("7", "Distributions"),
    ("8", "Balance at end of tax year. Subtract line 7 from line 6"),
)
SCHEDULE_M2_COLUMNS = (
    ("a", "Accumulated adjustments account"),
    ("b", "Shareholders' undistributed taxable income previously taxed"),
    ("c", "Accumulated earnings and profits"),
    ("d", "Other adjustments account"),
)


class PrintError(DiagnosticError):
    """Raised when a value cannot be printed under its printed caption."""
    default_form = 'Form 1120-S'
    default_fix = 'Supply the reviewed Form 1120-S allocation or 2025 caption named in the message, then print.'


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
    """Return printable text for Form 1120-S page 1. lines maps printed line keys (for example "22", "26") to money.

    Printed 2024 and 2025 page 1 lines 1a-27 captions are identical
    (f1120s--2024.pdf and f1120s--2025.pdf page 1 differ only in the tax year,
    address wording and the 2024 single line 28 vs 2025 lines 28a-28e direct
    deposit fields, which are not in this caption table).
    """
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise PrintError("Form 1120-S page 1 printing supports tax years 2024 and 2025.")
    caps = dict(PAGE1_LINES) if captions is None else captions
    _check_keys(lines, caps, "Form 1120-S page 1")
    banner = "" if fileable else "DRAFT - NOT FOR FILING. Schedules and attachments are not validated.\n"
    out = [banner + f"Form 1120-S ({tax_year} instructions applied) - tax year {tax_year}",
           f"Name: {entity_name}    EIN: {ein}",
           "-" * 78]
    for key in caps:
        out.append(f"{key:>4}  {caps[key]:<70} {_value(lines, key):>12}")
    out.append("-" * 78)
    out.extend(_attachments_block(attachments))
    if any(_value(lines, k) == "MISSING" for k in caps):
        out.append("One or more lines are MISSING; the return is incomplete.")
    return "\n".join(out) + "\n"


def render_chain_page1(inputs, *, entity_name, ein, attachments=None, tax_year=2025):
    """Recompute and print the supported 2024 or 2025 Form 1120-S page-1 chain as a draft."""
    from taxora.form1120s_chain import compute
    from taxora.form1120_year_sources import business_source, validate_business_year

    if type(inputs) is not dict:
        raise PrintError("Form 1120-S chain print inputs must be an object.")
    validate_business_year(tax_year)
    business_source("f1120s", tax_year)
    business_source("i1120s", tax_year)
    result = compute(tax_year=tax_year, **inputs)
    source_values = {
        "1a": "gross_receipts", "1b": "returns_allowances", "2": "cost_of_goods_sold",
        "4": "gain_form_4797", "5": "other_income", "7": "compensation_officers",
        "8": "salaries", "9": "repairs", "10": "bad_debts", "11": "rents",
        "12": "taxes_licenses", "13": "interest", "14": "depreciation", "15": "depletion",
        "16": "advertising", "17": "pension", "18": "employee_benefits",
        "19": "energy_efficient_buildings", "20": "other_deductions",
        "24a": "estimated_payments", "24b": "tax_deposited_7004", "24c": "fuel_credit",
        "24d": "elective_payment_3800", "25": "estimated_penalty",
    }
    lines = {line: inputs[field] for line, field in source_values.items()}
    lines.update({line: str(result[line]) for line in
                  ("1c", "3", "6", "21", "22", "23a", "23b", "23c", "24z", "26", "27")})
    return render_page1(lines, tax_year=tax_year, entity_name=entity_name, ein=ein,
                        fileable=False, attachments=attachments)


def _checkbox_block(checkboxes):
    if checkboxes is None:
        return []
    caps = dict(K1_CHECKBOXES)
    for key, value in checkboxes.items():
        if key not in caps:
            raise PrintError(f"Schedule K-1 checkbox {key!r} has no printed caption; refusing to print it.")
        if value is not None and not isinstance(value, bool):
            raise PrintError(f"Schedule K-1 checkbox {key!r} must be True, False or None.")
    out = []
    for key, caption in K1_CHECKBOXES:
        value = checkboxes.get(key)
        state = "MISSING" if value is None else ("[X]" if value else "[ ]")
        out.append(f"{key:>4}  {caption:<70} {state:>12}")
    out.append(K1_CHECKBOX_FOOTNOTE)
    return out


def render_k1(lines, *, shareholder, tax_year, entity_name, ein, captions=None, attachments=None,
              checkboxes=None, box13_credits=None):
    """Return printable text for one Schedule K-1 (Form 1120-S), including optional box 13 details."""
    caps = dict(K1_LINES) if captions is None else captions
    if not caps:
        raise PrintError("Schedule K-1 captions are not verified; K-1 values cannot be printed.")
    _check_keys(lines, caps, "Schedule K-1")
    if box13_credits is not None and "13" not in lines:
        raise PrintError("Schedule K-1 box 13 credit details require the printed box 13 amount row.")
    out = [f"Schedule K-1 (Form 1120-S) - tax year {tax_year}",
           f"Corporation: {entity_name}    EIN: {ein}",
           f"Shareholder: {shareholder}",
           "-" * 78]
    for key in caps:
        out.append(f"{key:>4}  {caps[key]:<70} {_value(lines, key):>12}")
    if box13_credits is not None:
        from taxora.form1120s_box13_codes import box13_rows
        try:
            rows = box13_rows(box13_credits)
        except ValueError as exc:
            raise PrintError(str(exc)) from None
        out.append("Box 13 credit detail (attached statement)")
        for code, caption, amount in rows:
            out.append(f"13{code:>2}  {caption:<70} {str(amount):>12}")
    out.extend(_checkbox_block(checkboxes))
    out.append("-" * 78)
    out.extend(_attachments_block(attachments))
    return "\n".join(out) + "\n"


def render_allocated_k1(allocation, owner_id, *, shareholder, tax_year, entity_name, ein,
                        attachments=None, checkboxes=None):
    """Render the supported Schedule K amount candidates for one reviewed allocation.

    The allocation result intentionally remains non-fileable. In particular, the
    K-1 code boxes, basis limits, activity statements, and elections need separate
    workpapers before this can become a complete shareholder package.
    """
    if type(allocation) is not dict or allocation.get("tax_year") != tax_year:
        raise PrintError("A matching reviewed S-corporation allocation result is required.")
    if tax_year != 2025:
        raise PrintError("Only tax year 2025 S-corporation K-1 captions are supported.")
    if allocation.get("can_file") is not False or allocation.get("can_efile") is not False:
        raise PrintError("Only a review-only S-corporation allocation can be rendered by this draft bridge.")
    owners = allocation.get("owners")
    if type(owners) is not dict or owner_id not in owners:
        raise PrintError("The requested shareholder is absent from the reviewed allocation.")
    owner = owners[owner_id]
    if type(owner) is not dict or type(owner.get("box_candidates")) is not dict:
        raise PrintError("The reviewed shareholder allocation has no supported K-1 candidates.")
    candidates = owner["box_candidates"]
    line_to_box = {
        "1": "1", "2": "2", "3c": "3", "4": "4", "5a": "5a", "5b": "5b",
        "6": "6", "7": "7", "8a": "8a", "8b": "8b", "8c": "8c", "9": "9",
        "10": "10", "11": "11", "12": "12", "13": "13", "15a": "15A",
        "15b": "15B", "15c": "15C", "15d": "15D", "15e": "15E", "15f": "15F",
        "16a": "16A", "16b": "16B", "16c": "16C", "16d": "16D", "16e": "16E",
        "16f": "16F",
    }
    lines = {}
    for source_line, box in line_to_box.items():
        if source_line in candidates:
            lines[box] = candidates[source_line]
    # Allocation diagnostics are carried in the preview so a draft cannot be
    # mistaken for a clean, completed K-1 when upstream items remain unresolved.
    preview = render_k1(lines, shareholder=shareholder, tax_year=tax_year,
                        entity_name=entity_name, ein=ein, attachments=attachments,
                        checkboxes=checkboxes)
    diagnostics = allocation.get("diagnostics", [])
    if type(diagnostics) is not list:
        raise PrintError("Allocation diagnostics must be a reviewed list.")
    out = ["DRAFT - NOT FOR FILING. Allocation result is incomplete.", preview.rstrip(),
           "Allocation review diagnostics:"]
    if not diagnostics:
        out.append("  None supplied; other K-1 requirements remain unverified.")
    else:
        for item in diagnostics:
            if type(item) is not dict or type(item.get("code")) is not str or type(item.get("message")) is not str:
                raise PrintError("Malformed allocation diagnostic; refusing to render it.")
            out.append(f"  {item['code']}: {item['message']}")
    out.append("Upstream sources: 2025 Form 1120-S and Schedule K-1 are pinned in Taxora's source registry.")
    return "\n".join(out) + "\n"


def render_schedule_k_1120s(items, *, tax_year, entity_name, ein, attachments=None):
    """Render the printed Schedule K amount lines; calculate 3c and 18 from reviewed inputs."""
    from taxora.form1120s_schedules import schedule_k_1120s

    # Lines 5b, 8b and 8c are printed parts of 5a and 8a; they aren't in the line 18 formula.
    calculated = schedule_k_1120s({k: v for k, v in items.items() if k not in ("5b", "8b", "8c")})
    values = dict(items)
    values["3c"] = f"{calculated['3c']:.2f}"
    values["18"] = f"{calculated['18']:.2f}"
    caps = dict(SCHEDULE_K_LINES)
    _check_keys(values, caps, "Schedule K (Form 1120-S)")
    out = [f"Schedule K (Form 1120-S) - tax year {tax_year}",
           f"Corporation: {entity_name}    EIN: {ein}", "-" * 78]
    for key, caption in SCHEDULE_K_LINES:
        out.append(f"{key:>4}  {caption:<70} {_value(values, key):>12}")
    if any(_value(values, key) == "MISSING" for key, _ in SCHEDULE_K_LINES):
        out.append("One or more Schedule K lines are MISSING; the schedule is incomplete.")
    out.extend(_attachments_block(attachments))
    return "\n".join(out) + "\n"


def render_schedule_m1_1120s(inputs, *, tax_year, entity_name, ein):
    """Render computed 2025 Schedule M-1 lines 1-8 from the reviewed inputs."""
    from taxora.form1120s_schedules import m1_reconcile

    if type(inputs) is not dict:
        raise PrintError("Schedule M-1 inputs must be an object.")
    if "depreciation_books_not_k" not in inputs or "travel_entertainment_books_not_k" not in inputs:
        raise PrintError("Schedule M-1 print requires separate reviewed line 3a and 3b amounts.")
    result = m1_reconcile(**inputs)
    values = {"1": inputs["net_income_per_books"], "2": inputs["income_k_not_books"],
              "3a": f"{result['3a']:.2f}", "3b": f"{result['3b']:.2f}", "4": f"{result['4']:.2f}",
              "5a": inputs["income_books_not_k"], "6a": inputs["deductions_k_not_books"],
              "7": f"{result['7']:.2f}", "8": f"{result['result']:.2f}"}
    caps = dict(SCHEDULE_M1_LINES)
    out = [f"Schedule M-1 (Form 1120-S) - tax year {tax_year}",
           f"Corporation: {entity_name}    EIN: {ein}", "-" * 78]
    for key, caption in SCHEDULE_M1_LINES:
        out.append(f"{key:>4}  {caption:<70} {_value(values, key):>12}")
    out.append("Line 8 must equal Schedule K line 18; run the reconciliation gate before review.")
    return "\n".join(out) + "\n"


def render_schedule_m2_1120s(accounts, *, tax_year, entity_name, ein,
                             aaa_pre_distribution_balance=None, aaa_net_negative_adjustment="0.00"):
    """Render all four Schedule M-2 columns from reviewed line 1-5 and 7 inputs."""
    from taxora.form1120s_schedules import m2_four_columns

    results = m2_four_columns(
        aaa=accounts.get("a"), pttep=accounts.get("b"),
        accumulated_earnings_profits=accounts.get("c"), oaa=accounts.get("d"),
        aaa_pre_distribution_balance=aaa_pre_distribution_balance,
        aaa_net_negative_adjustment=aaa_net_negative_adjustment,
    )
    out = [f"Schedule M-2 (Form 1120-S) - tax year {tax_year}",
           f"Corporation: {entity_name}    EIN: {ein}", "-" * 78]
    for line, caption in SCHEDULE_M2_LINES:
        cells = [f"{results[col][line]:.2f}" for col, _ in SCHEDULE_M2_COLUMNS]
        out.append(f"{line:>2}  {caption:<52} " + "  ".join(f"{value:>12}" for value in cells))
    out.extend(["", "Columns: " + "; ".join(f"({col}) {caption}" for col, caption in SCHEDULE_M2_COLUMNS)])
    return "\n".join(out) + "\n"
