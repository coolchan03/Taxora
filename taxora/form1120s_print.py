"""Printable line summary for Form 1120-S (2025), page 1, plus a Schedule K-1 print block and an attachments list.

Captions for page 1 are the printed 2025 Form 1120-S line captions (IRS irs-prior f1120s--2025.pdf,
page 1, text extracted from the printed form; dot leaders removed). The Schedule K-1 caption table covers amount
boxes 1 through 13, codes for boxes 15, 16 and 17 (captions from the 2025 Schedule K-1 instructions, i1120ssk--2025.pdf,
and the printed form f1120ssk--2025.pdf). Boxes 14, 18 and 19 are not built and are refused. No field IDs are invented: a value whose key has no printed
caption is refused, never printed under a made-up label. Missing lines print MISSING, never 0.00.
The page is marked DRAFT unless the return is fileable; this renderer does not decide filing and
does not produce the official government copy.
"""
from taxora.money import money
from taxora.diagnostics import DiagnosticError, make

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

# Printed 2025 Box 13 credit-code captions from the IRS shareholder instructions.
K1_BOX13_CODES = {
    "13A": "Zero-emission nuclear power production credit",
    "13B": "Credit for production from advanced nuclear power facilities",
    "13C": "Low-income housing credit (section 42(j)(5)) from post-2007 buildings",
    "13D": "Low-income housing credit (other) from post-2007 buildings",
    "13E": "Qualified rehabilitation expenditures (rental real estate)",
    "13F": "Other rental real estate credits",
    "13G": "Other rental credits",
    "13H": "Undistributed capital gains credit",
    "13I": "Biofuel producer credit",
    "13J": "Work opportunity credit",
    "13K": "Disabled access credit",
    "13L": "Empowerment zone employment credit",
    "13M": "Credit for increasing research activities",
    "13N": "Credit for employer social security and Medicare taxes",
    "13O": "Backup withholding",
    "13P": "Unused investment credit from qualifying advanced coal or gasification project",
    "13Q": "Unused investment credit from qualifying advanced energy project",
    "13R": "Unused investment credit from advanced manufacturing investment",
    "13S": "Unused investment credit from clean electricity",
    "13T": "Unused investment credit from energy credit",
    "13U": "Unused investment credit from rehabilitation credit",
    "13V": "Advanced manufacturing production credit",
    "13W": "Clean electricity production credit",
    "13X": "Clean fuel production credit",
    "13Y": "Clean hydrogen production credit",
    "13Z": "Orphan drug credit",
    "13AA": "Enhanced oil recovery credit",
    "13AB": "Renewable electricity production credit",
    "13AC": "Biodiesel, renewable diesel, or sustainable aviation fuels credit",
    "13AD": "New markets credit",
    "13AE": "Credit for small employer pension plan startup costs",
    "13AF": "Credit for small employer auto-enrollment",
    "13AG": "Credit for military spouse participation",
    "13AH": "Credit for employer-provided childcare facilities and services",
    "13AI": "Low sulfur diesel fuel production credit",
    "13AJ": "Qualified railroad track maintenance credit",
    "13AK": "Credit for oil and gas production from marginal wells",
    "13AL": "Distilled spirits credit",
    "13AM": "Energy efficient home credit",
    "13AO": "Alternative fuel vehicle refueling property credit",
    "13AP": "Clean renewable energy bond credit",
    "13AQ": "New clean renewable energy bond credit",
    "13AR": "Qualified energy conservation bond credit",
    "13AS": "Qualified zone academy bond credit",
    "13AT": "Qualified school construction bond credit",
    "13AU": "Build America bond credit",
    "13AV": "Credit for employer differential wage payments",
    "13AW": "Carbon oxide sequestration credit",
    "13AX": "Carbon oxide sequestration credit recapture",
    "13AY": "New clean vehicle credit",
    "13AZ": "Qualified commercial clean vehicle credit",
    "13BA": "Credit for small employer health insurance premiums",
    "13BB": "Employer credit for paid family and medical leave",
    "13BC": "Eligible credits from transferor(s) under section 6418",
    "13ZZ": "Other credits",
}

K1_BOX10_CODES = {
    "10A": "Other portfolio income (loss)",
    "10B": "Involuntary conversions",
    "10C": "Section 1256 contracts and straddles",
    "10D": "Mining exploration costs recapture",
    "10E": "Section 951A(a) income inclusions",
    "10F": "Inclusions of subpart F income",
    "10G": "Section 951(a)(1)(B) inclusions",
    "10I": "Gain (loss) from disposition of oil, gas, geothermal, or other mineral properties",
    "10J": "Recoveries of tax benefit items",
    "10K": "Gambling gains and losses",
    "10M": "Gain eligible for section 1045 rollover (replacement stock purchased by the corporation)",
    "10N": "Gain eligible for section 1045 rollover (replacement stock not purchased by the corporation)",
    "10O": "Sale or exchange of QSB stock with section 1202 exclusion",
    "10S": "Non-portfolio capital gain (loss)",
    "10ZZ": "Other income (loss)",
}

K1_BOX12_CODES = {
    "12A": "Cash contributions (60%)",
    "12B": "Cash contributions (30%)",
    "12C": "Noncash contributions (50%)",
    "12D": "Noncash contributions (30%)",
    "12E": "Capital gain property to a 50% limit organization (30%)",
    "12F": "Capital gain property (20%)",
    "12G": "Contributions (100%)",
    "12H": "Investment interest expense",
    "12I": "Deductions—royalty income",
    "12J": "Section 59(e)(2) expenditures",
    "12L": "Deductions—portfolio income (other)",
    "12M": "Preproductive period expenses",
    "12O": "Reforestation expense deduction",
    "12W": "Soil and water conservation",
    "12X": "Film, television, theatrical, and qualified sound recording production expenditures",
    "12Y": "Expenditures for removal of barriers",
    "12Z": "Itemized deductions",
    "12AA": "Contributions to a capital construction fund (CCF)",
    "12AB": "Penalty on early withdrawal of savings",
    "12AC": "Interest expense allocated to debt-financed distributions",
    "12ZZ": "Other deductions",
}

# Printed 2025 Schedule K-1 checkboxes (captions from f1120ssk--2025.pdf, dot leaders removed).
# PARTIAL: box 14 prints the checkbox only; the Schedule K-3 it refers to is not built.
# PARTIAL: boxes 18 and 19 print the checkbox only; the attached statements they refer to are not built.
K1_CHECKBOXES = (
    ("14", "Schedule K-3 is attached if checked"),
    ("18", "More than one activity for at-risk purposes*"),
    ("19", "More than one activity for passive activity purposes*"),
)
K1_CHECKBOX_FOOTNOTE = "* See attached statement for additional information."


class PrintError(DiagnosticError):
    """Structured refusal when a value cannot be printed safely."""


def _refused(line, message, fix):
    raise PrintError(make("blocker", "Form 1120-S", line, message, fix))


def _value(lines, key):
    raw = lines.get(key)
    if raw is None:
        return "MISSING"
    return str(money(raw))


def _check_keys(lines, captions, label):
    for key in lines:
        if key not in captions:
            _refused(key, f"{label} line {key!r} has no printed caption; refusing to print it.",
                     "Provide the verified printed caption before rendering this line.")


def _attachments_block(attachments):
    if attachments is None:
        return []
    out = ["Attachments"]
    seen = set()
    for item in attachments:
        if not isinstance(item, str) or not item.strip():
            _refused("attachments", "Attachment names must be non-empty strings.",
                     "Provide a nonblank reviewed attachment name or remove the attachment entry.")
        item = item.strip()
        if item in seen:
            _refused("attachments", f"Duplicate attachment entry {item!r}.",
                     "List each reviewed attachment entry once.")
        seen.add(item)
        out.append(f"  - {item}")
    return out


def _validate_page1_reconciliations(lines):
    checks = (
        ("1c", ("1a", "1b"), lambda v: v[0] - v[1]),
        ("3", ("1c", "2"), lambda v: v[0] - v[1]),
        ("6", ("3", "4", "5"), lambda v: sum(v)),
        ("21", tuple(str(n) for n in range(7, 21)), lambda v: sum(v)),
        ("22", ("6", "21"), lambda v: v[0] - v[1]),
        ("23c", ("23a", "23b"), lambda v: sum(v)),
        ("24z", ("24a", "24b", "24c", "24d"), lambda v: sum(v)),
        ("26", ("23c", "25", "24z"), lambda v: max(v[0] + v[1] - v[2], money("0"))),
        ("27", ("24z", "23c", "25"), lambda v: max(v[0] - v[1] - v[2], money("0"))),
    )
    for target, components, calculate in checks:
        if target not in lines or any(key not in lines for key in components):
            continue
        try:
            actual = money(lines[target])
            expected = calculate([money(lines[key]) for key in components])
        except (TypeError, ValueError):
            continue
        if actual != expected:
            _refused(target, f"Form 1120-S line {target} does not reconcile to its printed components.",
                     "Reconcile the supplied Form 1120-S page-one lines before printing.")


def render_page1(lines, *, tax_year, entity_name, ein, fileable, attachments=None, captions=None):
    """Return printable text for Form 1120-S page 1. lines maps printed line keys (for example "22", "26") to money."""
    caps = dict(PAGE1_LINES) if captions is None else captions
    _check_keys(lines, caps, "Form 1120-S page 1")
    _validate_page1_reconciliations(lines)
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


def _checkbox_block(checkboxes):
    if checkboxes is None:
        return []
    caps = dict(K1_CHECKBOXES)
    for key, value in checkboxes.items():
        if key not in caps:
            _refused(key, f"Schedule K-1 checkbox {key!r} has no printed caption; refusing to print it.",
                     "Use a printed Schedule K-1 checkbox key.")
        if value is not None and not isinstance(value, bool):
            _refused(key, f"Schedule K-1 checkbox {key!r} must be True, False or None.",
                     "Enter True, False, or None for the printed checkbox.")
    out = []
    for key, caption in K1_CHECKBOXES:
        value = checkboxes.get(key)
        state = "MISSING" if value is None else ("[X]" if value else "[ ]")
        out.append(f"{key:>4}  {caption:<70} {state:>12}")
    out.append(K1_CHECKBOX_FOOTNOTE)
    return out


def render_k1(lines, *, shareholder, tax_year, entity_name, ein, captions=None, attachments=None,
              checkboxes=None):
    """Return printable text for one Schedule K-1 (Form 1120-S). Refused until a verified caption table exists."""
    caps = dict(K1_LINES)
    if captions is None:
        caps.update(K1_BOX13_CODES)
        caps.update(K1_BOX10_CODES)
        caps.update(K1_BOX12_CODES)
    else:
        caps = captions
    if not caps:
        _refused("K-1", "Schedule K-1 captions are not verified; K-1 values cannot be printed.",
                 "Supply the verified printed caption table before rendering Schedule K-1 values.")
    _check_keys(lines, caps, "Schedule K-1")
    out = [f"Schedule K-1 (Form 1120-S) - tax year {tax_year}",
           f"Corporation: {entity_name}    EIN: {ein}",
           f"Shareholder: {shareholder}",
           "-" * 78]
    for key in caps:
        out.append(f"{key:>4}  {caps[key]:<70} {_value(lines, key):>12}")
    out.extend(_checkbox_block(checkboxes))
    out.append("-" * 78)
    out.extend(_attachments_block(attachments))
    return "\n".join(out) + "\n"
