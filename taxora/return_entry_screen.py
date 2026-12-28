"""Generic headless return-entry model built from verified field specifications.

This layer owns screen behavior only. Form adapters must supply the official
form, line, caption, kind, and choices; no tax fields are invented here.
"""
from dataclasses import asdict, dataclass
from collections.abc import Mapping
import re

from .diagnostics import make
from .diagnostics import refuse

_MONEY = re.compile(r"(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,2})?\Z")
_SIGNED_MONEY = re.compile(r"-?(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,2})?\Z")


@dataclass(frozen=True)
class EntryField:
    name: str
    caption: str
    form: str
    line: str
    kind: str = "money"
    required: bool = True
    choices: tuple = ()
    allow_negative: bool = False


@dataclass(frozen=True)
class EntrySection:
    key: str
    title: str
    fields: tuple


@dataclass(frozen=True)
class EntryFieldView:
    name: str
    caption: str
    form: str
    line: str
    value: str
    status: str


@dataclass(frozen=True)
class EntryDiagnostic:
    severity: str
    form: str
    line: str
    message: str
    fix: str
    field: str


@dataclass(frozen=True)
class EntrySectionView:
    key: str
    title: str
    status: str
    fields: tuple


@dataclass(frozen=True)
class EntryScreenModel:
    tax_year: int
    sections: tuple
    diagnostics: tuple
    ready: bool
    focus: str | None

    def to_dict(self):
        return asdict(self)


def _validate_specs(sections):
    if not isinstance(sections, tuple):
        sections = tuple(sections)
    names = set()
    for section in sections:
        if not isinstance(section, EntrySection) or not section.key or not section.title:
            raise refuse('Return Entry Screen', 'n/a', "Entry sections require non-empty keys and titles.", "Entry sections require non-empty keys and titles.")
        for field in section.fields:
            if (not isinstance(field, EntryField) or not field.name or field.name in names
                    or not field.caption or not field.form or not field.line):
                raise refuse('Return Entry Screen', 'n/a', "Entry fields require unique names and verified captions.", "Entry fields require unique names and verified captions.")
            if field.kind not in ("money", "choice", "text"):
                raise refuse('Return Entry Screen', 'n/a', "Entry field kind must be money, choice or text.", "Entry field kind must be money, choice or text.")
            if field.kind == "choice" and (not field.choices or any(not isinstance(x, str) for x in field.choices)):
                raise refuse('Return Entry Screen', 'n/a', "Choice fields require non-empty string choices.", "Choice fields require non-empty string choices.")
            names.add(field.name)
    return sections


def build_entry_screen(source: Mapping, *, tax_year: int, sections) -> EntryScreenModel:
    """Build an immutable entry model from verified caller-supplied specifications."""
    if not isinstance(source, Mapping):
        raise TypeError("Return entry values must be a mapping.")
    if type(tax_year) is not int or tax_year < 2010:
        raise refuse('Return Entry Screen', 'n/a', "Return entry tax year must be a supported integer.", "Return entry tax year must be a supported integer.")
    sections = _validate_specs(sections)
    fields = tuple(field for section in sections for field in section.fields)
    values = {field.name: "" if source.get(field.name) is None else str(source.get(field.name)).strip()
              for field in fields}
    diagnostics = []
    for field in fields:
        value = values[field.name]
        if not value:
            if field.required:
                diagnostics.append(EntryDiagnostic("blocker", field.form, field.line,
                    f"{field.caption} is blank.", f"Enter {field.caption.lower()}.", field.name))
            continue
        money_pattern = _SIGNED_MONEY if field.allow_negative else _MONEY
        if field.kind == "money" and not money_pattern.fullmatch(value):
            diagnostics.append(EntryDiagnostic("blocker", field.form, field.line,
                f"{field.caption} must be {'an' if field.allow_negative else 'a non-negative'} amount with up to two decimals.",
                f"Re-enter {field.caption.lower()} as digits such as 1200.50.", field.name))
        elif field.kind == "text" and (len(value) > 120 or any(ord(c) < 32 for c in value)):
            diagnostics.append(EntryDiagnostic("blocker", field.form, field.line,
                f"{field.caption} must be one line of at most 120 characters.",
                f"Shorten {field.caption.lower()} and remove line breaks.", field.name))
        elif field.kind == "choice" and value not in field.choices:
            diagnostics.append(EntryDiagnostic("blocker", field.form, field.line,
                f"{field.caption} must be one of: {', '.join(field.choices)}.",
                f"Choose one of: {', '.join(field.choices)}.", field.name))
    by_field = {field.name: tuple(d for d in diagnostics if d.field == field.name) for field in fields}
    views = []
    for section in sections:
        field_views = []
        section_diags = [d for field in section.fields for d in by_field[field.name]]
        for field in section.fields:
            value = values[field.name]
            status = "missing" if not value and field.required else "empty" if not value else "invalid" if by_field[field.name] else "ok"
            field_views.append(EntryFieldView(field.name, field.caption, field.form, field.line, value, status))
        status = "blocked" if any(d.severity == "blocker" for d in section_diags) else "ok"
        views.append(EntrySectionView(section.key, section.title, status, tuple(field_views)))
    return EntryScreenModel(tax_year, tuple(views), tuple(diagnostics), not diagnostics,
                            diagnostics[0].field if diagnostics else None)


def personal_return_sections():
    """Adapt the existing verified Form 1040 screen specs to this generic model."""
    from .personal_return_screen import SECTIONS as PERSONAL_SECTIONS

    return tuple(EntrySection(
        section.key,
        section.title,
        tuple(EntryField(field.name, field.label, field.form, field.line,
                         field.kind, field.required, field.choices, getattr(field, "allow_negative", False))
              for field in section.fields),
    ) for section in PERSONAL_SECTIONS)


def form1040_chain_sections():
    """Adapt the reviewed Form 1040 line-9-through-37 chain inputs."""
    from .form1040_chain import INPUTS
    from .form1040_print import LINE_CAPTIONS
    captions = dict(LINE_CAPTIONS)
    return line_entry_sections(
        "Form 1040",
        tuple((line, f"line {line} {captions[line]}") for line in INPUTS),
        section_key="form1040_chain", section_title="Form 1040 reviewed calculation chain",
    )


def package_entry_sections(package, *, section_key="return", section_title=None):
    """Adapt a verified calculation package's inputs to entry-field specs.

    Package labels are the authoritative captions.  The leading printed line
    token is retained as the line target; inputs without a printed line are
    refused instead of being assigned an invented mapping.
    """
    if package is None or not hasattr(package, "form") or not hasattr(package, "inputs"):
        raise TypeError("A verified calculation package is required.")
    if not isinstance(package.form, str) or not package.form.strip():
        raise refuse('Return Entry Screen', 'n/a', "The calculation package needs a form identifier.", "The calculation package needs a form identifier.")
    fields = []
    for spec in package.inputs:
        label = getattr(spec, "label", None)
        name = getattr(spec, "name", None)
        kind = getattr(spec, "kind", "money")
        choices = tuple(getattr(spec, "choices", ()) or ())
        if not isinstance(name, str) or not name.strip() or not isinstance(label, str) or not label.strip():
            raise refuse('Return Entry Screen', 'n/a', "Package inputs require non-empty names and captions.", "Package inputs require non-empty names and captions.")
        match = re.match(r"^\s*(?:line\s+)?([0-9]+(?:[a-z])?)\b", label, re.IGNORECASE)
        if match is None:
            raise refuse('Return Entry Screen', 'n/a', f"Package input {name!r} has no verified printed line.", f"Package input {name!r} has no verified printed line.")
        line = match.group(1)
        fields.append(EntryField(
            name=name, caption=re.sub(r"^\s*(?:line\s+)?[0-9]+(?:[a-z])?\s+", "", label, count=1,
                                      flags=re.IGNORECASE) or label.strip(),
            form=f"Form {package.form}", line=line, kind=kind,
            choices=choices, allow_negative=bool(getattr(spec, "allow_negative", False))))
    return (EntrySection(section_key, section_title or f"{package.form} inputs", tuple(fields)),)


def form1120h_sections(tax_year):
    """Adapt Form 1120-H inputs, including its non-line association checkbox control."""
    from .rules import package_1120h
    package = package_1120h(tax_year)
    line_inputs = tuple(spec for spec in package.inputs if spec.name != "association_type")
    package = type(package)(package.tax_year, package.jurisdiction, package.form,
                           package.version, line_inputs, package.rules, package.sources)
    section = package_entry_sections(package, section_key="form1120h",
                                     section_title="Form 1120-H inputs")[0]
    checkbox = EntryField("association_type", "Association type", "Form 1120-H", "checkbox",
                          kind="choice", choices=("condominium", "residential", "timeshare"))
    return (EntrySection(section.key, section.title, (checkbox,) + section.fields),)


def line_entry_sections(form, field_specs, *, section_key="return", section_title=None):
    """Build an entry section from verified ``(name, caption[, signed])`` rows."""
    if not isinstance(form, str) or not form.strip():
        raise refuse('Return Entry Screen', 'n/a', "A verified form identifier is required.", "A verified form identifier is required.")
    fields = []
    for row in field_specs:
        if not isinstance(row, tuple) or len(row) not in (2, 3):
            raise refuse('Return Entry Screen', 'n/a', "Verified line fields need a name, caption, and optional sign flag.", "Verified line fields need a name, caption, and optional sign flag.")
        name, label = row[:2]
        if not isinstance(name, str) or not name.strip() or not isinstance(label, str) or not label.strip():
            raise refuse('Return Entry Screen', 'n/a', "Verified line fields need non-empty names and captions.", "Verified line fields need non-empty names and captions.")
        match = re.match(r"^\s*(?:line\s+)?([0-9]+(?:[a-z])?)\b", label, re.IGNORECASE)
        if match is None:
            raise refuse('Return Entry Screen', 'n/a', f"Line field {name!r} has no verified printed line.", f"Line field {name!r} has no verified printed line.")
        caption = re.sub(r"^\s*(?:line\s+)?[0-9]+(?:[a-z])?\s+", "", label,
                         count=1, flags=re.IGNORECASE) or label.strip()
        fields.append(EntryField(name, caption, form, match.group(1),
                                 allow_negative=(len(row) == 3 and row[2] is True)))
    return (EntrySection(section_key, section_title or f"{form} inputs", tuple(fields)),)


def form1120s_sections():
    """Adapt the verified Form 1120-S page-1 input rows."""
    from .form1120s_chain import DEDUCTION_FIELDS, INCOME_FIELDS, PAYMENT_FIELDS, REFUSED_TAX_FIELDS
    rows = list(INCOME_FIELDS + DEDUCTION_FIELDS + PAYMENT_FIELDS + REFUSED_TAX_FIELDS)
    rows.append(("estimated_penalty", "line 25 estimated tax penalty"))
    page = line_entry_sections("Form 1120-S", tuple(rows),
                               section_key="form1120s", section_title="Form 1120-S page 1")[0]
    enpi_rows = (
        ("enpi_gross_receipts", "line 1 gross receipts for excess net passive income tax"),
        ("enpi_passive_investment_income", "line 2 passive investment income"),
        ("enpi_directly_connected_deductions", "line 5 deductions directly connected with passive income"),
        ("enpi_taxable_income", "line 9 taxable income for excess net passive income tax"),
    )
    enpi = line_entry_sections("Form 1120-S", enpi_rows, section_key="form1120s_enpi",
                               section_title="Excess net passive income tax worksheet")[0]
    gains_rows = (
        ("built_in_gain_line16", "line 16 net recognized built-in gain"),
        ("built_in_gain_line17", "line 17 taxable income for built-in gains tax"),
        ("built_in_gain_schedule_b_line8", "line 8 Schedule B accumulated earnings and profits"),
        ("built_in_gain_line19", "line 19 section 1374(b)(2) deduction"),
        ("built_in_gain_line22", "line 22 credit carryforwards from C corporation years"),
    )
    gains = line_entry_sections("Schedule D (Form 1120-S)", gains_rows,
                                section_key="form1120s_builtin_gains",
                                section_title="Built-in gains tax worksheet")[0]
    return (page, enpi, gains)


def form1065_sections():
    """Adapt the verified Form 1065 page-1 input rows and loss rules."""
    from .form1065_chain import LOSS_ALLOWED, REQUIRED_INPUTS
    rows = tuple((name, label, name in LOSS_ALLOWED)
                 for name, label in REQUIRED_INPUTS.items())
    return line_entry_sections("Form 1065", rows,
                               section_key="form1065", section_title="Form 1065 page 1")


def form1120_sections():
    """Adapt the reviewed Form 1120 page-1 and Schedule J input rows."""
    from .form1120_chain import PAGE_ROWS
    rows = [
        ("gross_receipts", "line 1a gross receipts"),
        ("returns_allowances", "line 1b returns and allowances"),
        ("cost_of_goods_sold", "line 2 cost of goods sold"),
    ]
    rows.extend((name, f"line {line} {name.replace('_', ' ')}")
                for line, name in PAGE_ROWS.items())
    rows.extend((
        ("nol_deduction", "line 29a net operating loss deduction"),
        ("special_deductions", "line 29b special deductions"),
        ("credits", "line 5a Schedule J credits"),
        ("other_taxes", "line 9 Schedule J other taxes"),
        ("payments", "line 33 total payments"),
    ))
    return line_entry_sections("Form 1120", tuple(rows),
                               section_key="form1120", section_title="Form 1120 page 1")


def form990ez_sections():
    """Adapt the reviewed 2025 Form 990-EZ Part I and Part II rows."""
    rows = (
        ("contributions", "line 1 contributions, gifts, grants, and similar amounts received"),
        ("program_service", "line 2 program service revenue"),
        ("membership", "line 3 membership dues and assessments"),
        ("investment", "line 4 investment income"),
        ("other_revenue", "line 8 other revenue"),
        ("total_revenue", "line 9 total revenue"),
        ("grants", "line 10 grants and similar amounts paid"),
        ("salaries", "line 12 salaries, other compensation, and employee benefits"),
        ("professional_fees", "line 13 professional fees and other payments to independent contractors"),
        ("occupancy", "line 14 occupancy, rent, utilities, and maintenance"),
        ("other_expenses", "line 16 other expenses"),
        ("total_expenses", "line 17 total expenses"),
        ("excess_or_deficit", "line 18 excess or (deficit) for the year", True),
        ("beginning_net_assets", "line 19 net assets or fund balances at beginning of year"),
        ("other_changes", "line 20 other changes in net assets or fund balances", True),
        ("ending_net_assets", "line 21 net assets or fund balances at end of year"),
        ("cash", "line 22 cash, savings, and investments"),
        ("land_buildings_equipment", "line 23 land and buildings"),
        ("other_assets", "line 24 other assets"),
        ("total_assets", "line 25 total assets"),
        ("liabilities", "line 26 total liabilities"),
        ("net_assets", "line 27 net assets or fund balances"),
    )
    return line_entry_sections("Form 990-EZ", rows,
                               section_key="form990ez", section_title="Form 990-EZ Parts I-II")


def form990n_sections():
    """Adapt the reviewed Form 990-N eligibility facts (not PDF widgets)."""
    return (EntrySection("form990n", "Form 990-N eligibility", (
        EntryField("organization_type", "Organization type", "Form 990", "eligibility",
                   kind="choice", choices=(
                       "other_exempt_organization", "private_foundation",
                       "supporting_organization", "church",
                       "church_controlled_organization", "integrated_auxiliary",
                       "government_instrumentality")),
        EntryField("gross_receipts", "Gross receipts", "Form 990", "eligibility"),
        EntryField("terminated", "Terminated during tax year", "Form 990", "eligibility",
                   kind="choice", choices=("no", "yes")),
    )),)


def form1041_sections():
    """Adapt the reviewed 2025 Form 1041 page-1 monetary inputs."""
    from .form1041_chain import LINE_1_TO_8, LINE_10_TO_15B, REQUIRED_PAGE1, SCHEDULE_B_FIELDS
    captions = {
        **dict(zip(LINE_1_TO_8, ("line 1 interest", "line 2a ordinary dividends",
                                 "line 3 business income", "line 4 capital gain",
                                 "line 5 rents, royalties, partnerships, other estates and trusts, etc.",
                                 "line 6 farm income", "line 7 ordinary gain or loss",
                                 "line 8 other income"))),
        **dict(zip(LINE_10_TO_15B, ("line 10 interest", "line 11 taxes", "line 12 fiduciary fees",
                                    "line 13 charitable deduction", "line 14 attorney, accountant, and return preparer fees",
                                    "line 15a other deductions", "line 15b net operating loss deduction"))),
        "qualified_dividends_beneficiaries": "line 2b(2) qualified dividends distributed to beneficiaries",
        "qualified_dividends_estate": "line 2b(2) qualified dividends retained by the estate or trust",
        "estate_tax_deduction": "line 19 estate tax deduction",
        "qbi_deduction": "line 20 qualified business income deduction",
        "inversion_gain": "line 22a inversion gain",
        "excess_inclusions": "line 22b excess inclusions",
        "other_schedule_g_taxes": "line 24 other Schedule G taxes",
    }
    rows = tuple((name, captions[name], name in {
        "capital_gain", "ordinary_gain", "other_changes", "inversion_gain", "excess_inclusions"
    }) for name in REQUIRED_PAGE1 if name != "other_changes")
    entity = EntryField("entity_type", "Entity type", "Form 1041", "checkbox",
                        kind="choice", choices=("decedent_estate", "simple_trust",
                                                 "qualified_disability_trust", "other_trust"))
    distribution_mode = EntryField(
        "distribution_mode", "Beneficiary distributions", "Form 1041", "line 18",
        kind="choice", choices=("no_distributions", "schedule_b_required"))
    schedule_d_status = EntryField(
        "schedule_d_status", "Schedule D (Form 1041)", "Form 1041", "tax calculation review",
        kind="choice", choices=("required", "not_required"))
    investment_interest = EntryField(
        "investment_interest_deduction", "Form 4952 line 4g investment interest",
        "Form 1041", "4952 line 4g")
    schedule_b_lines = ("1", "2", "3", "4", "5", "6", "8", "9", "10", "12")
    schedule_b_rows = tuple(
        (f"schedule_b_{name}", f"{line} Schedule B {name.replace('_', ' ')}")
        for name, line in zip(SCHEDULE_B_FIELDS, schedule_b_lines)
    )
    return (
        EntrySection("form1041", "Form 1041 page 1", (entity,) +
                     (distribution_mode, schedule_d_status, investment_interest) +
                     line_entry_sections("Form 1041", rows)[0].fields),
        EntrySection("form1041_schedule_b", "Form 1041 Schedule B support",
                     line_entry_sections("Form 1041 Schedule B", schedule_b_rows)[0].fields),
    )


def form1040nr_sections():
    """Adapt the reviewed 2025 Form 1040-NR income and ECI split inputs."""
    from .form1040nr_chain import ECI_FIELDS, WAGE_FIELDS
    wage_lines = dict(zip(WAGE_FIELDS, ("1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h")))
    eci_lines = dict(zip(ECI_FIELDS, ("2b", "3b", "4b", "5b", "7a", "8")))
    rows = []
    for name, line in wage_lines.items():
        rows.append((name, f"line {line} {name.replace('_', ' ')}"))
    rows.extend((name, f"line {line} {name.replace('_', ' ')}", name == "capital_gain")
                for name, line in eci_lines.items())
    rows.extend((f"{name}_eci", f"line {line} effectively connected portion of {name.replace('_', ' ')}",
                 name == "capital_gain")
                for name, line in eci_lines.items())
    rows.extend((
        ("qualified_dividends_3a", "line 3a qualified dividends"),
        ("treaty_exempt_1k", "line 1k treaty-exempt income"),
        ("reserved_line_6", "line 6 reserved"),
        ("adjustments_line10", "line 10 adjustments to income"),
        ("line_9", "line 9 effectively connected income"),
        ("line_11a", "line 11a adjusted effectively connected income"),
        ("line_11b", "line 11b taxable income"),
    ))
    return line_entry_sections("Form 1040-NR", tuple(rows),
                               section_key="form1040nr", section_title="Form 1040-NR income")


def form706_sections():
    """Adapt the reviewed 2025 Form 706 page-one tax lines."""
    rows = (
        ("gross_estate", "line 1 gross estate"),
        ("adjusted_taxable_gifts", "line 2 adjusted taxable gifts"),
        ("gift_tax_paid", "line 3a gift tax paid with gift tax returns"),
        ("gift_tax_included", "line 3b gift tax included in gross estate"),
        ("gift_tax_other", "line 3c gift tax other than lines 3a and 3b"),
        ("funeral_expenses", "line 4 funeral expenses"),
        ("administration_expenses", "line 5 administration expenses"),
        ("debts_and_mortgages", "line 6 debts and mortgages"),
        ("charitable_deductions", "line 7 charitable deductions"),
        ("marital_deduction", "line 8 marital deduction"),
        ("other_deductions", "line 9a other deductions"),
        ("special_deductions", "line 9b special deductions"),
        ("other_deductions_total", "line 9c other deductions total"),
        ("deductions_total", "line 9d total deductions"),
        ("taxable_estate", "line 9e taxable estate"),
        ("tentative_tax", "line 10 tentative tax"),
        ("adjusted_taxable_gifts_tax", "line 11 tax on adjusted taxable gifts"),
        ("total_tax", "line 12 total tax"),
    )
    page = line_entry_sections("Form 706", rows,
                              section_key="form706", section_title="Form 706 page 1")[0]
    gross_categories = ("real_estate", "stocks_and_bonds", "cash", "insurance",
                        "joint_property", "business_interests", "transfers",
                        "annuities", "trusts", "other_property")
    deduction_categories = ("debts", "mortgages", "funeral_expenses",
                            "administration_expenses", "charitable_deduction",
                            "marital_deduction", "other_deductions")
    workpaper_fields = tuple(
        EntryField(f"gross_estate_{name}", f"Gross estate - {name.replace('_', ' ')}",
                   "Form 706", "1") for name in gross_categories
    ) + tuple(
        EntryField(f"deductions_{name}", f"Deductions - {name.replace('_', ' ')}",
                   "Form 706", "9") for name in deduction_categories
    )
    tax_review_fields = tuple(
        EntryField(f"form706_{name}", label, "Form 706", line)
        for name, label, line in (
            ("gift_tax_payable", "Part II Line 7 worksheet result", "7"),
            ("state_death_tax_deduction", "Part II state death tax deduction", "3b"),
            ("dsue_amount", "Part II deceased spousal unused exclusion", "9b"),
            ("restored_exclusion_amount", "Part II restored exclusion amount", "9c"),
            ("applicable_credit_adjustment", "Part II applicable credit adjustment", "10"),
            ("foreign_death_tax_credit", "Part II foreign death tax credit", "13"),
            ("prior_transfer_credit", "Part II prior transfer credit", "14"),
            ("pre1977_gift_tax_credit", "Part II pre-1977 gift tax credit", "15"),
            ("canadian_protocol_credit", "Part II Canadian protocol credit", "16"),
            ("prior_payments", "Part II prior payments", "21"),
        )
    )
    workpaper = EntrySection("form706_workpaper", "Form 706 reviewed workpaper",
                             workpaper_fields + tax_review_fields)
    return (page, workpaper)


def form709_sections():
    """Adapt the reviewed 2025 Form 709 page-one Part II tax lines."""
    rows = (
        ("total_gifts", "line 1 total gifts"),
        ("annual_exclusions", "line 2 annual exclusions"),
        ("taxable_gifts", "line 3 taxable gifts"),
        ("prior_period_gifts", "line 4 prior-period taxable gifts"),
        ("total_taxable_gifts", "line 5 total taxable gifts"),
        ("tentative_tax", "line 6 tentative tax"),
        ("prior_gift_tax", "line 7 prior gift tax"),
        ("applicable_credit", "line 8 applicable credit"),
        ("net_tentative_tax", "line 9 net tentative tax"),
        ("gift_tax_on_prior_transfers", "line 10 gift tax on prior transfers"),
        ("total_gift_tax", "line 11 total gift tax"),
        ("gift_tax_paid", "line 12 gift tax paid"),
        ("balance_due", "line 13 balance due"),
        ("overpayment", "line 14 overpayment"),
        ("credit_to_next_year", "line 15 credit to next year"),
        ("generation_skipping_tax", "line 16 generation-skipping transfer tax"),
        ("total_tax", "line 17 total tax"),
        ("payments", "line 18 payments"),
        ("balance_due_or_overpayment", "line 19 balance due or overpayment"),
        ("overpayment_refund", "line 20a overpayment refund"),
    )
    return line_entry_sections("Form 709", rows,
                               section_key="form709", section_title="Form 709 Part II")


def verified_sections(form, tax_year):
    """Return entry sections for a form/year with verified field metadata.

    Unsupported combinations fail explicitly; callers must not fall back to
    guessed line identifiers or generic labels.
    """
    if type(form) is not str or not form.strip() or type(tax_year) is not int:
        raise refuse('Return Entry Screen', 'n/a', "A form and integer tax year are required.", "A form and integer tax year are required.")
    if form == "1040" and tax_year == 2025:
        return personal_return_sections()
    if form == "1065" and tax_year == 2025:
        return form1065_sections()
    if form == "1120" and tax_year == 2025:
        return form1120_sections()
    if form == "1120-S" and tax_year == 2025:
        return form1120s_sections()
    if form == "1120-H" and tax_year in (2024, 2025):
        return form1120h_sections(tax_year)
    if form == "990-EZ" and tax_year == 2025:
        return form990ez_sections()
    if form == "990-N" and tax_year == 2025:
        return form990n_sections()
    if form == "1041" and tax_year == 2025:
        return form1041_sections()
    if form == "1040-NR" and tax_year == 2025:
        return form1040nr_sections()
    if form == "706" and tax_year == 2025:
        return form706_sections()
    if form == "709" and tax_year == 2025:
        return form709_sections()
    raise refuse('Return Entry Screen', 'n/a', f"No verified entry metadata is installed for {tax_year} Form {form}.", f"No verified entry metadata is installed for {tax_year} Form {form}.")
