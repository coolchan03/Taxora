"""Printable Form 1120 (2025) print model: page 1, Schedule J, Schedule L, M-1, M-2 and attachments.

Captions are transcribed from the printed 2025 Form 1120 (irs-prior/f1120--2025.pdf, pages 1-6)
and are the only text this module prints. Rules enforced here:
- Only printed line keys are accepted. Unknown keys are refused; no field IDs are invented.
- A printed line with no caption in the caption table is refused.
- A line with no supplied value prints MISSING, never 0.00.
- Amounts are exact Decimal money strings via taxora.money.
- An attachment is listed only when a printed caption on the cited line names that form.
This is a print model, not the official government copy, and it does not decide filing.
"""
from taxora.money import amount, money
from taxora.diagnostics import refuse

# Page 1 lines, printed order (lines 37c-37e bank routing/account fields are intentionally not printed).
PAGE1_LINES = (
    ("1a", "Gross receipts or sales"),
    ("1b", "Returns and allowances"),
    ("1c", "Balance. Subtract line 1b from line 1a"),
    ("2", "Cost of goods sold (attach Form 1125-A)"),
    ("3", "Gross profit. Subtract line 2 from line 1c"),
    ("4", "Dividends and inclusions (Schedule C, line 23)"),
    ("5", "Interest"),
    ("6", "Gross rents"),
    ("7", "Gross royalties"),
    ("8", "Capital gain net income (attach Schedule D (Form 1120))"),
    ("9", "Net gain or (loss) from Form 4797, Part II, line 17 (attach Form 4797)"),
    ("10", "Other income (see instructions--attach statement)"),
    ("11", "Total income. Add lines 3 through 10"),
    ("12", "Compensation of officers (see instructions--attach Form 1125-E)"),
    ("13", "Salaries and wages (less employment credits)"),
    ("14", "Repairs and maintenance"),
    ("15", "Bad debts"),
    ("16", "Rents"),
    ("17", "Taxes and licenses"),
    ("18", "Interest (see instructions)"),
    ("19", "Charitable contributions"),
    ("20", "Depreciation from Form 4562 not claimed on Form 1125-A or elsewhere on return "
           "(attach Form 4562)"),
    ("21", "Depletion"),
    ("22", "Advertising"),
    ("23", "Pension, profit-sharing, etc., plans"),
    ("24", "Employee benefit programs"),
    ("25", "Energy efficient commercial buildings deduction (attach Form 7205)"),
    ("26", "Other deductions (attach statement)"),
    ("27", "Total deductions. Add lines 12 through 26"),
    ("28", "Taxable income before net operating loss deduction and special deductions. "
           "Subtract line 27 from line 11."),
    ("29a", "Net operating loss deduction (see instructions)"),
    ("29b", "Special deductions (Schedule C, line 24)"),
    ("29c", "Add lines 29a and 29b"),
    ("30", "Taxable income. Subtract line 29c from line 28. See instructions"),
    ("31", "Total tax (Schedule J, line 12)"),
    ("32", "First installment of section 1062 applicable net tax liability. "
           "Enter amount from Form 1062, line 15"),
    ("33", "Total payments, credits, and section 1062 applicable net tax liability "
           "(Schedule J, line 23)"),
    ("34", "Estimated tax penalty. See instructions. Check if Form 2220 is attached"),
    ("35", "Amount owed. If line 33 is smaller than the total of lines 31, 32, and 34, "
           "enter amount owed"),
    ("36", "Overpayment. If line 33 is larger than the total of lines 31, 32, and 34, "
           "enter amount overpaid"),
    ("37a", "Credited to 2026 estimated tax"),
    ("37b", "Refunded"),
)

SCHEDULE_J_LINES = (
    ("1a", "Income tax (see instructions)"),
    ("1b", "Tax from Form 1120-L (see instructions)"),
    ("1c", "Section 1291 tax from Form 8621"),
    ("1d", "Tax adjustment from Form 8978"),
    ("1e", "Additional tax under section 197(f)"),
    ("1f", "Base erosion minimum tax from Form 8991"),
    ("1g", "Amount from Form 4255, Part I, line 3, column (q)"),
    ("1z", "Other chapter 1 tax"),
    ("2", "Total income tax. Add lines 1a through 1z"),
    ("3", "Corporate alternative minimum tax from Form 4626, Part II, line 13 (attach Form 4626)"),
    ("4", "Add lines 2 and 3"),
    ("5a", "Foreign tax credit (attach Form 1118)"),
    ("5b", "Credit from Form 8834 (see instructions)"),
    ("5c", "General business credit (see instructions--attach Form 3800)"),
    ("5d", "Credit for prior year minimum tax (attach Form 8827)"),
    ("5e", "Bond credits from Form 8912"),
    ("5f", "Adjustment from Form 8978"),
    ("6", "Total credits. Add lines 5a through 5f"),
    ("7", "Subtract line 6 from line 4"),
    ("8", "Personal holding company tax (attach Schedule PH (Form 1120))"),
    ("9a", "Amount from Form 4255, Part I, line 3, column (r)"),
    ("9b", "Recapture of low-income housing credit (attach Form 8611)"),
    ("9c", "Completed long-term contract look-back interest due (attach Form 8697)"),
    ("9d", "Interest due under the look-back method--income forecast method (attach Form 8866)"),
    ("9e", "Alternative tax on qualifying shipping activities (attach Form 8902)"),
    ("9f", "Interest/tax due under section 453A(c)"),
    ("9g", "Interest/tax due under section 453(l)"),
    ("9z", "Other (see instructions--attach statement)"),
    ("10", "Total. Add lines 9a through 9z"),
    ("11a", "Total tax before deferred taxes. Add lines 7, 8, and 10"),
    ("11b", "Deferred tax on the corporation's share of undistributed earnings of a qualified "
            "electing fund"),
    ("11c", "Deferred LIFO recapture tax (section 1363(d))"),
    ("12", "Total tax. Subtract the sum of lines 11b and 11c from 11a. Enter here and on "
           "page 1, line 31"),
    ("13", "Preceding year's overpayment credited to the current year"),
    ("14", "Current year's estimated tax payments"),
    ("15", "Current year's refund applied for on Form 4466"),
    ("16", "Reserved for future use"),
    ("17", "Tax deposited with Form 7004"),
    ("18", "Withholding (see instructions)"),
    ("19", "Total payments. Combine lines 13 through 18"),
    ("20a", "Refundable credits from: Form 2439"),
    ("20b", "Refundable credits from: Form 4136"),
    ("20c", "Refundable credits from: Credit for tax withheld under chapter 3 or 4 from "
            "Form 1042-S, Form 8805, or Form 8288 (attach the applicable form)"),
    ("20z", "Refundable credits from: Other (attach statement--see instructions)"),
    ("21", "Total credits. Add lines 20a through 20z"),
    ("22a", "Elective payment election amount from Form 3800"),
    ("22b", "Section 1062 applicable net tax liability. Enter amount from Form 1062, line 14"),
    ("23", "Total payments, credits, and section 1062 net tax liability. Add lines 19, 21, 22a, "
           "and 22b. Enter here and on page 1, line 33"),
)

SCHEDULE_C_SUPPORTED_LINES = (
    ("1a", "Dividends from less-than-20%-owned domestic corporations"),
    ("1c", "Special deduction, 50%"),
    ("2a", "Dividends from 20%-or-more-owned domestic corporations"),
    ("2c", "Special deduction, 65%"),
    ("3a", "Dividends on certain debt-financed stock of domestic and foreign corporations"),
    ("3c", "Special deduction on line 3 dividends (section 246A)"),
    ("4a", "Dividends from less-than-20%-owned taxable public utilities"),
    ("4c", "Special deduction, 23.3%"),
    ("5a", "Dividends from 20%-or-more-owned taxable public utilities"),
    ("5c", "Special deduction, 26.7%"),
    ("6a", "U.S.-source dividends from less-than-20%-owned foreign corporations"),
    ("6c", "Special deduction, 50% under section 245(a)"),
    ("7a", "U.S.-source dividends from 20%-or-more-owned foreign corporations"),
    ("7c", "Special deduction, 65% under sections 243 and 245(a)"),
    ("14a", "Dividends from foreign corporations not included on line 3, 6, 7, 8, 11, 12, or 13"),
    ("8a", "Dividends from wholly owned foreign subsidiaries"),
    ("8c", "Special deduction, 100% under section 245(b)"),
    ("10a", "Dividends received by a licensed small business investment company"),
    ("10c", "Special deduction, 100% for qualifying SBIC dividends"),
    ("11a", "Dividends qualifying under section 243(b)"),
    ("11c", "Special deduction, 100% for qualifying affiliated-group dividends"),
    ("12a", "FSC dividends attributable to foreign trade income"),
    ("12c", "Special deduction, 100% under section 245(c)(1)(A)"),
    ("13a", "Specified foreign-source dividends eligible under section 245A"),
    ("13c", "Special deduction, 100% under section 245A"),
    ("16aa", "Subpart F inclusions from a CFC's sale of lower-tier foreign corporation stock"),
    ("16ac", "Special deduction, 100% under section 245A"),
    ("16ba", "Subpart F inclusions from hybrid dividends of tiered corporations"),
    ("16ca", "Other inclusions from CFCs under subpart F"),
    ("17a", "Global intangible low-taxed income (GILTI)"),
    ("18a", "Gross-up for foreign taxes deemed paid"),
    ("19a", "IC-DISC and former DISC dividends not included on line 1, 2, or 3"),
    ("20a", "Other dividends"),
    ("21", "Deduction for dividends paid on certain preferred stock of public utilities"),
    ("22", "Section 250 deduction from Form 8993 after section 246(b) limitation"),
    ("9", "Dividends-received deduction after section 246(b) limitation"),
    ("23", "Total dividends and inclusions (Form 1120, line 4)"),
    ("24", "Total special deductions (Form 1120, line 29b)"),
)

SCHEDULE_L_LINES = (
    ("1", "Cash"),
    ("2a", "Trade notes and accounts receivable"),
    ("2b", "Less allowance for bad debts"),
    ("3", "Inventories"),
    ("4", "U.S. government obligations"),
    ("5", "Tax-exempt securities (see instructions)"),
    ("6", "Other current assets (attach statement)"),
    ("7", "Loans to shareholders"),
    ("8", "Mortgage and real estate loans"),
    ("9", "Other investments (attach statement)"),
    ("10a", "Buildings and other depreciable assets"),
    ("10b", "Less accumulated depreciation"),
    ("11a", "Depletable assets"),
    ("11b", "Less accumulated depletion"),
    ("12", "Land (net of any amortization)"),
    ("13a", "Intangible assets (amortizable only)"),
    ("13b", "Less accumulated amortization"),
    ("14", "Other assets (attach statement)"),
    ("15", "Total assets"),
    ("16", "Accounts payable"),
    ("17", "Mortgages, notes, bonds payable in less than 1 year"),
    ("18", "Other current liabilities (attach statement)"),
    ("19", "Loans from shareholders"),
    ("20", "Mortgages, notes, bonds payable in 1 year or more"),
    ("21", "Other liabilities (attach statement)"),
    ("22a", "Capital stock: a Preferred stock"),
    ("22b", "Capital stock: b Common stock"),
    ("23", "Additional paid-in capital"),
    ("24", "Retained earnings--Appropriated (attach statement)"),
    ("25", "Retained earnings--Unappropriated"),
    ("26", "Adjustments to shareholders' equity (attach statement)"),
    ("27", "Less cost of treasury stock"),
    ("28", "Total liabilities and shareholders' equity"),
)
SCHEDULE_L_COLUMNS = {"c": "beginning", "d": "end"}

SCHEDULE_M1_LINES = (
    ("1", "Net income (loss) per books"),
    ("2", "Federal income tax per books"),
    ("3", "Excess of capital losses over capital gains"),
    ("4", "Income subject to tax not recorded on books this year (itemize)"),
    ("5a", "Expenses recorded on books this year not deducted on this return: Depreciation"),
    ("5b", "Expenses recorded on books this year not deducted on this return: Charitable "
           "contributions"),
    ("5c", "Expenses recorded on books this year not deducted on this return: Travel and "
           "entertainment"),
    ("6", "Add lines 1 through 5"),
    ("7", "Income recorded on books this year not included on this return (itemize)"),
    ("8a", "Deductions on this return not charged against book income this year: Depreciation"),
    ("8b", "Deductions on this return not charged against book income this year: Charitable "
           "contributions"),
    ("9", "Add lines 7 and 8"),
    ("10", "Income (page 1, line 28)--line 6 less line 9"),
)

SCHEDULE_M2_LINES = (
    ("1", "Balance at beginning of year"),
    ("2", "Net income (loss) per books"),
    ("3", "Other increases (itemize)"),
    ("4", "Add lines 1, 2, and 3"),
    ("5a", "Distributions: a Cash"),
    ("5b", "Distributions: b Stock"),
    ("5c", "Distributions: c Property"),
    ("6", "Other decreases (itemize)"),
    ("7", "Add lines 5 and 6"),
    ("8", "Balance at end of year (line 4 less line 7)"),
)

# Printed caption on Schedule K, line 24, which names Form 8990 as the attachment.
SCHEDULE_K24_CAPTION = ('Does the corporation satisfy one or more of the following? If "Yes," complete '
                        "and attach Form 8990.")

# Printed captions that may cite an attachment, by printed line reference.
_CITING = {
    **{("Page 1", k): c for k, c in PAGE1_LINES},
    **{("Schedule J", k): c for k, c in SCHEDULE_J_LINES},
    **{("Schedule C", k): c for k, c in SCHEDULE_C_SUPPORTED_LINES},
    ("Schedule K", "K24"): SCHEDULE_K24_CAPTION,
}
_CITING_LOCATION = {
    "Page 1": "Page 1, line {}",
    "Schedule J": "Schedule J, line {}",
    "Schedule C": "Schedule C, line {}",
    "Schedule K": "Schedule K, line {}",
}


def _check_captions(keys, captions):
    for key in keys:
        if key not in captions or not str(captions[key]).strip():
            raise refuse("Form 1120", 'n/a', f"Missing printed caption for line {key}; refusing to print.", 'Add a printed caption for this line in the caption table before printing.')


def _value(raw):
    if raw is None:
        return "MISSING"
    return amount(money(raw))


def build_section(title, lines, values, *, captions=None):
    """Return ordered printed lines for one section. values: printed key -> money string."""
    captions = dict(lines) if captions is None else captions
    keys = [k for k, _ in lines]
    _check_captions(keys, captions)
    unknown = [k for k in values if k not in keys]
    if unknown:
        raise refuse("Form 1120", 'n/a', f"{title}: no printed caption for line(s) {unknown}; refusing.", 'Remove the unknown line keys, or add captions for them.')
    out = []
    for key in keys:
        value = _value(values.get(key))
        out.append({"key": key, "caption": captions[key], "value": value})
    missing = [l["key"] for l in out if l["value"] == "MISSING"]
    return {"title": title, "lines": out, "missing": missing, "complete": not missing}


def build_page1(values):
    return build_section("Page 1", PAGE1_LINES, values)


def build_calculated_form1120(result, *, schedule_l, m1, m2, attachments,
                              tax_year=2025, entity_name="", ein=""):
    """Build the existing draft print set from a computed Form 1120/Schedule J result.

    The printed form's line 31 must agree with Schedule J line 12. Unsupported or
    incomplete corporate schedules continue to print as MISSING in the normal model.
    """
    if type(result) is not dict or type(result.get("schedule_j")) is not dict:
        raise refuse("Form 1120", 'n/a', "A calculated Form 1120 result with Schedule J is required.", 'Pass a computed Form 1120 result that includes Schedule J.')
    schedule_j = result["schedule_j"]
    if result.get("31") != schedule_j.get("12"):
        raise refuse("Form 1120", '31', "Form 1120 line 31 does not reconcile to Schedule J line 12.", 'Correct line 31 or Schedule J line 12 so they agree.')
    page1 = {key: result.get(key) for key, _ in PAGE1_LINES}
    page1["33"] = result.get("payments")
    page1 = {key: None if value is None else f"{value:.2f}" for key, value in page1.items()}
    # Computed workpapers (Form 1118, 3800, 8827) travel inside schedule_j; only printed lines here.
    schedule_j_keys = {key for key, _ in SCHEDULE_J_LINES}
    form_1118 = result.get("form_1118") or schedule_j.get("form_1118")
    schedule_j = {key: f"{value:.2f}" for key, value in schedule_j.items() if key in schedule_j_keys}
    attachments = list(attachments)
    if result.get("form_8611"):
        attachments.append(("Form 8611", "9b"))
    if form_1118:
        attachments.append(("Form 1118", "5a"))
    form_4626 = result["schedule_j"].get("form_4626")
    if form_4626 and form_4626.get("applicable"):
        attachments.append(("Form 4626", "3"))
    if result.get("form_8993"):
        attachments.append(("Form 8993", "22"))
    schedule_c = None
    if result.get("schedule_c") is not None:
        c = result["schedule_c"]
        schedule_c = {"1a": f"{c['line1a']:.2f}", "1c": f"{c['line1c']:.2f}",
                      "2a": f"{c['line2a']:.2f}", "2c": f"{c['line2c']:.2f}",
                      "3a": f"{c['line3a']:.2f}", "3c": f"{c['line3c']:.2f}",
                      "14a": f"{c['line14a']:.2f}",
                      "4a": f"{c['line4a']:.2f}", "4c": f"{c['line4c']:.2f}",
                      "5a": f"{c['line5a']:.2f}", "5c": f"{c['line5c']:.2f}",
                      "6a": f"{c['line6a']:.2f}", "6c": f"{c['line6c']:.2f}",
                      "7a": f"{c['line7a']:.2f}", "7c": f"{c['line7c']:.2f}",
                      "8a": f"{c['line8a']:.2f}", "8c": f"{c['line8c']:.2f}",
                      "10a": f"{c['line10a']:.2f}", "10c": f"{c['line10c']:.2f}",
                      "11a": f"{c['line11a']:.2f}", "11c": f"{c['line11c']:.2f}",
                      "12a": f"{c['line12a']:.2f}", "12c": f"{c['line12c']:.2f}",
                      "13a": f"{c['line13a']:.2f}", "13c": f"{c['line13c']:.2f}",
                      **{k: f"{c.get('line' + k, 0):.2f}" for k in ("16aa", "16ac", "16ba", "16ca", "17a", "18a",
                                                                       "19a", "20a", "21")},
                      "22": f"{c['line22']:.2f}",
                      "9": f"{c['line9']:.2f}", "23": f"{c['line23']:.2f}",
                      "24": f"{c['line24']:.2f}"}
    doc = build_form1120(page1=page1, schedule_j=schedule_j, schedule_l=schedule_l,
                         m1=m1, m2=m2, attachments=attachments, tax_year=tax_year,
                         entity_name=entity_name, ein=ein, fileable=False, schedule_c=schedule_c)
    # i1120 2025 Schedule C lines 3 and 14: "Attach a statement" (how line 3 column (c) was figured; each
    # line 14 dividend and the provision that allows no deduction).
    statements = []
    if result.get("schedule_c") is not None:
        c = result["schedule_c"]
        if c.get("line3_statement"):
            statements.append({"title": "Schedule C, line 3: section 246A computation", "cited_on": "Schedule C, line 3",
                               "rows": c["line3_statement"]})
        if c.get("line14_statement"):
            statements.append({"title": "Schedule C, line 14: dividends with no deduction", "cited_on":
                               "Schedule C, line 14", "rows": c["line14_statement"]})
    if statements:
        doc["statements"] = statements
    return doc


def build_schedule_j(values):
    return build_section("Schedule J", SCHEDULE_J_LINES, values)


def build_schedule_c_supported(values):
    """Print only the domestic-dividend Schedule C lines computed by this workpaper."""
    return build_section("Schedule C - supported domestic dividend lines",
                         SCHEDULE_C_SUPPORTED_LINES, values)


def build_schedule_m1(values):
    return build_section("Schedule M-1", SCHEDULE_M1_LINES, values)


def build_schedule_m2(values):
    return build_section("Schedule M-2", SCHEDULE_M2_LINES, values)


def build_schedule_l(values):
    """values: printed key -> {"c": beginning, "d": end}; either column may be omitted (MISSING)."""
    keys = [k for k, _ in SCHEDULE_L_LINES]
    _check_captions(keys, dict(SCHEDULE_L_LINES))
    unknown = [k for k in values if k not in keys]
    if unknown:
        raise refuse("Schedule L", 'n/a', f"Schedule L: no printed caption for line(s) {unknown}; refusing.", 'Remove the unknown Schedule L line keys, or add their captions.')
    out = []
    for key, caption in SCHEDULE_L_LINES:
        cols = values.get(key, {})
        bad = [c for c in cols if c not in SCHEDULE_L_COLUMNS]
        if bad:
            raise refuse("Schedule L", 'n/a', f"Schedule L line {key}: unknown column {bad}; refusing.", 'Use only Schedule L columns c and d.')
        row = {"key": key, "caption": caption}
        for col, name in SCHEDULE_L_COLUMNS.items():
            row[name] = _value(cols.get(col))
        out.append(row)
    missing = [f"{r['key']}({c})" for r in out for c, n in SCHEDULE_L_COLUMNS.items()
               if r[n] == "MISSING"]
    return {"title": "Schedule L", "lines": out, "missing": missing, "complete": not missing}


def build_attachments(requests):
    """requests: list of (form_name, cited_line_key). Form must be named by that printed caption.

    Forms not named by a printed caption (for example Form 8949, which Form 1120 page 1 does not
    cite) are refused rather than listed. Output is de-duplicated and kept in request order.
    """
    out, seen = [], set()
    for form, cited in requests:
        location = None
        for (section, key), caption in _CITING.items():
            if key == cited and form in caption:
                location = (section, key, caption)
                break
        if location is None:
            raise refuse("Form 1120", 'Attachments', f"Attachment {form}: line {cited} is not a printed caption; refusing.", 'Cite a printed line that names this form, or remove the attachment.')
        section, key, caption = location
        if form in seen:
            continue
        seen.add(form)
        where = _CITING_LOCATION[section].format(key) if section != "Schedule K" \
            else f"Schedule K, line {key[1:]}"
        out.append({"form": form, "cited_on": where})
    return out


def build_form1120(*, page1, schedule_j, schedule_l, m1, m2, attachments, tax_year=2025,
                   entity_name="", ein="", fileable=False, schedule_c=None):
    """Assemble the printable set. attachments: list of (form_name, cited_line_key)."""
    sections = [build_page1(page1)]
    if schedule_c is not None:
        sections.append(build_schedule_c_supported(schedule_c))
    sections.extend((build_schedule_j(schedule_j), build_schedule_l(schedule_l),
                     build_schedule_m1(m1), build_schedule_m2(m2)))
    atts = build_attachments(attachments)
    complete = all(s["complete"] for s in sections)
    return {"tax_year": tax_year, "entity_name": entity_name, "ein": ein,
            "draft": not fileable, "sections": sections, "attachments": atts,
            "complete": complete}


def render_text(doc):
    lines = []
    if doc["draft"]:
        lines.append("DRAFT - NOT FOR FILING. Captions are printed 2025 Form 1120 captions.")
    lines.append(f"Form 1120 (tax year {doc['tax_year']})  {doc['entity_name']}  EIN {doc['ein']}")
    for section in doc["sections"]:
        lines.append("-" * 78)
        lines.append(section["title"])
        for row in section["lines"]:
            if "value" in row:
                lines.append(f"{row['key']:>4}  {row['caption']:<60} {row['value']:>12}")
            else:
                lines.append(f"{row['key']:>4}  {row['caption']:<60} "
                             f"{row['beginning']:>12} {row['end']:>12}")
    lines.append("-" * 78)
    lines.append("Attachments:")
    for att in doc["attachments"]:
        lines.append(f"  {att['form']} (cited on {att['cited_on']})")
    if not doc["attachments"]:
        lines.append("  none")
    if not doc["complete"]:
        lines.append("One or more printed lines are MISSING; the return is incomplete.")
    return "\n".join(lines) + "\n"
