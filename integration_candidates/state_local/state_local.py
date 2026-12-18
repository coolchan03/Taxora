"""Scoped state tax workpapers, not complete tax returns or filing authorization."""
from dataclasses import dataclass
from datetime import date
from enum import Enum
from types import MappingProxyType
import re


class UnsupportedScope(ValueError):
    """No verified rule exists for the exact requested scope."""


class InvalidInput(ValueError):
    """A reviewed input is missing, malformed, or inconsistent."""


class Clock(str, Enum):
    REPORT_YEAR = 'report_year'
    PERIOD_START_YEAR = 'period_start_year'
    CALENDAR_TAX_YEAR = 'calendar_tax_year'


class Tax(str, Enum):
    TX_FRANCHISE_THRESHOLD = 'franchise_threshold'
    CORPORATE_INCOME = 'corporate_income'
    CORPORATE_FRANCHISE_REPEAL = 'corporate_franchise_repeal'


@dataclass(frozen=True)
class Scope:
    jurisdiction: str
    tax: Tax
    clock: Clock
    year: int

    def __post_init__(self):
        if not isinstance(self.jurisdiction, str) or not re.fullmatch(
                r'US-[A-Z]{2}(?::[A-Z0-9-]{1,64})?', self.jurisdiction):
            raise InvalidInput('Use an exact US state or explicitly scoped local identifier.')
        if not isinstance(self.tax, Tax) or not isinstance(self.clock, Clock):
            raise InvalidInput('Tax and year basis must be explicitly selected.')
        if type(self.year) is not int or not 2010 <= self.year <= 9998:
            raise InvalidInput('Unsupported tax year range.')


@dataclass(frozen=True)
class Rule:
    rule_id: str
    authority: tuple[str, ...]
    coverage: str
    parameter: int | None = None


TX_RATE = 'https://comptroller.texas.gov/taxes/franchise/'
TX_FILING = 'https://comptroller.texas.gov/taxes/franchise/filing-requirements.php'
TX_INFO = 'https://comptroller.texas.gov/taxes/franchise/faq/reports-payments.php'
MS_FAQ = 'https://www.dor.ms.gov/business/business-tax-frequently-asked-questions'
MS_2025 = 'https://www.dor.ms.gov/node/6383'
LA_CIT = 'https://revenue.louisiana.gov/businesses/widely-used-tax-types/corporate-income-franchise-tax'


def _catalog():
    rules = {}
    for year, threshold_dollars in ((2024, 2470000), (2025, 2470000),
                                    (2026, 2650000), (2027, 2650000)):
        rules[Scope('US-TX', Tax.TX_FRANCHISE_THRESHOLD, Clock.REPORT_YEAR, year)] = Rule(
            f'TX-ordinary-threshold-{year}-v1', (TX_RATE, TX_FILING, TX_INFO),
            'Ordinary standalone taxable entity; annualized revenue already established.',
            threshold_dollars * 100)
    rules[Scope('US-MS', Tax.CORPORATE_INCOME, Clock.CALENDAR_TAX_YEAR, 2025)] = Rule(
        'MS-calendar-corporate-income-2025-v1', (MS_FAQ, MS_2025),
        'Ordinary standalone C corporation; reviewed Mississippi taxable income; gross tax only.')
    for year in (2025, 2026):
        rules[Scope('US-LA', Tax.CORPORATE_INCOME, Clock.PERIOD_START_YEAR, year)] = Rule(
            f'LA-corporate-income-{year}-v1', (LA_CIT,),
            'Ordinary standalone C corporation; reviewed Louisiana taxable income; gross tax only.', 55)
    rules[Scope('US-LA', Tax.CORPORATE_FRANCHISE_REPEAL, Clock.PERIOD_START_YEAR, 2026)] = Rule(
        'LA-franchise-repeal-2026-v1', (LA_CIT,),
        'Franchise tax period begins in 2026; does not settle prior-period obligations.')
    return MappingProxyType(rules)


RULES = _catalog()


def resolve(scope: Scope) -> Rule:
    if not isinstance(scope, Scope):
        raise InvalidInput('Expected an explicit Scope.')
    try:
        return RULES[scope]
    except KeyError:
        raise UnsupportedScope('No verified rule for exact jurisdiction, tax and year basis.') from None


def coverage_manifest():
    return tuple({'jurisdiction': s.jurisdiction, 'tax': s.tax.value,
                  'year_basis': s.clock.value, 'year': s.year,
                  'rule_id': r.rule_id, 'authority': r.authority,
                  'coverage': r.coverage, 'complete_return': False}
                 for s, r in sorted(RULES.items(), key=lambda kv: (
                     kv[0].jurisdiction, kv[0].tax.value, kv[0].year)))


@dataclass(frozen=True)
class ReviewedAmount:
    cents: int
    evidence_id: str
    reviewed: bool

    def __post_init__(self):
        if type(self.cents) is not int or self.cents < 0:
            raise InvalidInput('Provide nonnegative integer cents; no float or implicit zero.')
        if not isinstance(self.evidence_id, str) or not re.fullmatch(
                r'[A-Za-z0-9_.:-]{1,128}', self.evidence_id):
            raise InvalidInput('Provide an opaque source reference, not taxpayer data.')
        if self.reviewed is not True:
            raise InvalidInput('Input must be reviewed before calculation.')


@dataclass(frozen=True)
class Period:
    start: date
    end: date

    def __post_init__(self):
        if type(self.start) is not date or type(self.end) is not date:
            raise InvalidInput('Use dates, not timestamps or strings.')
        if self.start > self.end or (self.end - self.start).days > 365:
            raise InvalidInput('Invalid or unsupported accounting period.')

    def check(self, scope: Scope):
        if scope.clock == Clock.PERIOD_START_YEAR:
            if self.start.year != scope.year:
                raise InvalidInput('Period start year disagrees with scope.')
        elif scope.clock == Clock.CALENDAR_TAX_YEAR:
            if (self.start, self.end) != (date(scope.year, 1, 1), date(scope.year, 12, 31)):
                raise UnsupportedScope('Only full calendar tax years are covered for this rule.')
        else:
            raise InvalidInput('Report year is not determined by the accounting period here.')


class LegalForm(str, Enum):
    CORPORATION = 'corporation'
    LLC = 'llc'
    LIMITED_PARTNERSHIP = 'limited_partnership'
    PROFESSIONAL_ASSOCIATION = 'professional_association'
    FINANCIAL_INSTITUTION = 'financial_institution'
    GENERAL_PARTNERSHIP = 'general_partnership'
    TRUST = 'trust'
    ASSOCIATION = 'association'
    OTHER = 'other_reviewed_taxable_entity'


@dataclass(frozen=True)
class TXContext:
    legal_form: LegalForm
    ordinary_standalone_confirmed: bool
    taxable_nexus_confirmed: bool
    report_year_confirmed: bool


@dataclass(frozen=True)
class Result:
    scope: Scope
    rule_id: str
    authority: tuple[str, ...]
    status: str
    gross_tax_cents: int | None
    information_report: str | None
    evidence_ids: tuple[str, ...]
    notes: tuple[str, ...]
    # A component workpaper can never release a return for filing.
    filing_ready: bool = False


def tx_threshold(scope: Scope, annualized_revenue: ReviewedAmount, context: TXContext) -> Result:
    rule = resolve(scope)
    if scope.jurisdiction != 'US-TX' or scope.tax != Tax.TX_FRANCHISE_THRESHOLD:
        raise UnsupportedScope('Expected a Texas threshold rule.')
    if not isinstance(context, TXContext) or not isinstance(context.legal_form, LegalForm):
        raise InvalidInput('Reviewed Texas legal form and context required.')
    if not all(v is True for v in (context.ordinary_standalone_confirmed,
                                  context.taxable_nexus_confirmed, context.report_year_confirmed)):
        raise UnsupportedScope('Combined groups, exempt/passive/veteran or unreviewed cases require separate analysis.')
    if not isinstance(annualized_revenue, ReviewedAmount):
        raise InvalidInput('Reviewed annualized total revenue required.')
    pir = {LegalForm.CORPORATION, LegalForm.LLC, LegalForm.LIMITED_PARTNERSHIP,
           LegalForm.PROFESSIONAL_ASSOCIATION, LegalForm.FINANCIAL_INSTITUTION}
    report = '05-102' if context.legal_form in pir else '05-167'
    if annualized_revenue.cents <= rule.parameter:
        return Result(scope, rule.rule_id, rule.authority, 'threshold_no_tax_due', 0, report,
                      (annualized_revenue.evidence_id,),
                      ('No separate No Tax Due report for this scope; information report remains required.',))
    return Result(scope, rule.rule_id, rule.authority, 'franchise_computation_required', None, report,
                  (annualized_revenue.evidence_id,),
                  ('Above threshold does not establish positive tax liability; complete applicable computation.',))


def _round_ratio(numerator: int, denominator: int) -> int:
    # Half-up to cents for workpaper output; not form-specific whole-dollar rounding.
    q, r = divmod(numerator, denominator)
    return q + int(2 * r >= denominator)


def corporate_income(scope: Scope, period: Period, taxable_income: ReviewedAmount,
                     *, ordinary_standalone_c_corp_confirmed: bool) -> Result:
    rule = resolve(scope)
    if scope.tax != Tax.CORPORATE_INCOME or scope.jurisdiction not in ('US-MS', 'US-LA'):
        raise UnsupportedScope('Expected a supported corporate income tax scope.')
    if ordinary_standalone_c_corp_confirmed is not True:
        raise UnsupportedScope('Entity classification or special filing treatment requires review.')
    if not isinstance(period, Period) or not isinstance(taxable_income, ReviewedAmount):
        raise InvalidInput('Reviewed state taxable income and accounting period required.')
    period.check(scope)
    income = taxable_income.cents
    if scope.jurisdiction == 'US-MS':
        middle = min(max(income - 500_000, 0), 500_000)
        top = max(income - 1_000_000, 0)
        gross = _round_ratio(middle * 4 + top * 5, 100)
    else:
        gross = _round_ratio(income * rule.parameter, 1000)
    return Result(scope, rule.rule_id, rule.authority, 'gross_tax_workpaper_only', gross, None,
                  (taxable_income.evidence_id,),
                  ('Before credits, payments and other adjustments. State taxable base must be independently established.',
                   'Apply official form-level rounding in the production adapter.'))


def la_franchise_repeal(scope: Scope, period: Period) -> Result:
    rule = resolve(scope)
    if scope.jurisdiction != 'US-LA' or scope.tax != Tax.CORPORATE_FRANCHISE_REPEAL:
        raise UnsupportedScope('Expected Louisiana franchise repeal scope.')
    if not isinstance(period, Period):
        raise InvalidInput('Franchise tax period required; do not substitute income tax period.')
    period.check(scope)
    return Result(scope, rule.rule_id, rule.authority, 'tax_repealed_for_period', None, None, (),
                  ('Does not calculate or settle any earlier franchise tax obligation.',))
