import json
import unittest
from datetime import date, datetime
from dataclasses import FrozenInstanceError
from state_local import (
    Scope, Clock, Tax, Rule, RULES, Result, Period, ReviewedAmount,
    LegalForm, TXContext, resolve, coverage_manifest, tx_threshold,
    corporate_income, la_franchise_repeal, InvalidInput, UnsupportedScope,
)


def amount(cents):
    return ReviewedAmount(cents, 'synthetic.workpaper.1', True)


def tx(year):
    return Scope('US-TX', Tax.TX_FRANCHISE_THRESHOLD, Clock.REPORT_YEAR, year)


def ms(year=2025):
    return Scope('US-MS', Tax.CORPORATE_INCOME, Clock.CALENDAR_TAX_YEAR, year)


def la(year=2025):
    return Scope('US-LA', Tax.CORPORATE_INCOME, Clock.PERIOD_START_YEAR, year)


def repeal(year=2026):
    return Scope('US-LA', Tax.CORPORATE_FRANCHISE_REPEAL, Clock.PERIOD_START_YEAR, year)


def calendar(year):
    return Period(date(year, 1, 1), date(year, 12, 31))


def context(form=LegalForm.LLC):
    return TXContext(form, True, True, True)


def calc(scope, cents, period=None, confirmed=True):
    return corporate_income(scope, period or calendar(scope.year), amount(cents),
                            ordinary_standalone_c_corp_confirmed=confirmed)


class RegistryTests(unittest.TestCase):
    def test_all_coverage_exact_and_serializable(self):
        rows = coverage_manifest()
        self.assertEqual(len(rows), 8)
        self.assertEqual(len({r['rule_id'] for r in rows}), 8)
        self.assertTrue(all(not r['complete_return'] and r['authority'] for r in rows))
        json.dumps(rows)

    def test_local_never_inherits_state(self):
        with self.assertRaises(UnsupportedScope):
            resolve(Scope('US-TX:HOUSTON', Tax.TX_FRANCHISE_THRESHOLD, Clock.REPORT_YEAR, 2025))

    def test_other_state_never_inherits(self):
        with self.assertRaises(UnsupportedScope):
            resolve(Scope('US-AL', Tax.CORPORATE_INCOME, Clock.CALENDAR_TAX_YEAR, 2025))

    def test_historical_and_future_no_fallback(self):
        for year in (2010, 2023, 2028):
            with self.subTest(year=year), self.assertRaises(UnsupportedScope):
                resolve(tx(year))

    def test_report_year_is_not_income_tax_year(self):
        with self.assertRaises(UnsupportedScope):
            resolve(Scope('US-TX', Tax.TX_FRANCHISE_THRESHOLD, Clock.CALENDAR_TAX_YEAR, 2025))

    def test_scope_validation(self):
        for j, y in [('tx', 2025), ('US-TX', 2009), ('US-TX', True), ('US-TX', 2025.0), ('US-TX:', 2025)]:
            with self.subTest(j=j, y=y), self.assertRaises(InvalidInput):
                Scope(j, Tax.CORPORATE_INCOME, Clock.CALENDAR_TAX_YEAR, y)
        with self.assertRaises(InvalidInput):
            Scope('US-TX', 'corporate_income', Clock.CALENDAR_TAX_YEAR, 2025)

    def test_rule_catalog_immutable(self):
        with self.assertRaises(TypeError):
            RULES[tx(2025)] = Rule('changed', (), 'bad')
        with self.assertRaises(FrozenInstanceError):
            resolve(tx(2025)).parameter = 0


class TXTests(unittest.TestCase):
    def test_thresholds_and_exact_edges(self):
        for year, threshold in ((2024, 247_000_000), (2025, 247_000_000),
                                (2026, 265_000_000), (2027, 265_000_000)):
            with self.subTest(year=year):
                for cents in (0, threshold - 1, threshold):
                    r = tx_threshold(tx(year), amount(cents), context())
                    self.assertEqual((r.status, r.gross_tax_cents, r.information_report),
                                     ('threshold_no_tax_due', 0, '05-102'))
                    self.assertFalse(r.filing_ready)
                r = tx_threshold(tx(year), amount(threshold + 1), context())
                self.assertEqual(r.status, 'franchise_computation_required')
                self.assertIsNone(r.gross_tax_cents)
                self.assertEqual(r.information_report, '05-102')

    def test_report_year_switch(self):
        self.assertIsNone(tx_threshold(tx(2025), amount(250_000_000), context()).gross_tax_cents)
        self.assertEqual(tx_threshold(tx(2026), amount(250_000_000), context()).gross_tax_cents, 0)

    def test_pir_and_oir_for_each_legal_form(self):
        for form in LegalForm:
            with self.subTest(form=form):
                expected = '05-102' if form in (LegalForm.CORPORATION, LegalForm.LLC,
                    LegalForm.LIMITED_PARTNERSHIP, LegalForm.PROFESSIONAL_ASSOCIATION,
                    LegalForm.FINANCIAL_INSTITUTION) else '05-167'
                self.assertEqual(tx_threshold(tx(2025), amount(0), context(form)).information_report, expected)

    def test_special_cases_fail_closed(self):
        for flags in ((False, True, True), (True, False, True), (True, True, False), (1, True, True)):
            with self.subTest(flags=flags), self.assertRaises(UnsupportedScope):
                tx_threshold(tx(2025), amount(0), TXContext(LegalForm.LLC, *flags))

    def test_unknown_legal_form_rejected(self):
        with self.assertRaises(InvalidInput):
            tx_threshold(tx(2025), amount(0), TXContext('llc', True, True, True))

    def test_source_trace(self):
        r = tx_threshold(tx(2025), amount(100), context())
        self.assertEqual(r.evidence_ids, ('synthetic.workpaper.1',))
        self.assertEqual(r.scope, tx(2025))
        self.assertIn('2025', r.rule_id)
        self.assertEqual(len(r.authority), 3)

    def test_wrong_tax_rejected(self):
        with self.assertRaises(UnsupportedScope):
            tx_threshold(ms(), amount(0), context())


class CorporateTests(unittest.TestCase):
    def test_ms_brackets_independent_examples(self):
        # $5,000 exempt; next $5,000 at 4%; remaining income at 5%.
        cases = [(0, 0), (499_999, 0), (500_000, 0), (600_000, 4_000),
                 (1_000_000, 20_000), (1_200_000, 30_000), (10_000_000, 470_000)]
        for base, expected in cases:
            with self.subTest(base=base):
                self.assertEqual(calc(ms(), base).gross_tax_cents, expected)

    def test_ms_round_once(self):
        # 13 cents in 4% bracket = 0.52 cents, rounds to 1 cent.
        self.assertEqual(calc(ms(), 500_013).gross_tax_cents, 1)
        self.assertEqual(calc(ms(), 500_012).gross_tax_cents, 0)

    def test_ms_other_years_unverified(self):
        for year in (2024, 2026, 2027):
            with self.subTest(year=year), self.assertRaises(UnsupportedScope):
                calc(ms(year), 100_000)

    def test_ms_fiscal_and_short_period_rejected(self):
        for period in (Period(date(2025, 7, 1), date(2026, 6, 30)),
                       Period(date(2025, 1, 1), date(2025, 6, 30))):
            with self.subTest(period=period), self.assertRaises(UnsupportedScope):
                calc(ms(), 100_000, period)

    def test_la_flat_rate(self):
        for year in (2025, 2026):
            for base, expected in ((0, 0), (1_000_000, 55_000), (12_345_600, 679_008)):
                with self.subTest(year=year, base=base):
                    self.assertEqual(calc(la(year), base).gross_tax_cents, expected)

    def test_la_half_cent_rounding(self):
        self.assertEqual(calc(la(), 100).gross_tax_cents, 6)
        self.assertEqual(calc(la(), 99).gross_tax_cents, 5)

    def test_la_fiscal_period_selected_by_start_not_end(self):
        period = Period(date(2025, 7, 1), date(2026, 6, 30))
        self.assertEqual(calc(la(), 2_000_000, period).gross_tax_cents, 110_000)
        with self.assertRaises(InvalidInput):
            calc(la(2026), 2_000_000, period)
        with self.assertRaises(UnsupportedScope):
            calc(la(2024), 2_000_000, Period(date(2024, 7, 1), date(2025, 6, 30)))

    def test_la_2027_not_certified(self):
        with self.assertRaises(UnsupportedScope):
            calc(la(2027), 1_000_000)

    def test_non_corporate_or_special_entity_rejected(self):
        for scope in (ms(), la()):
            for confirmed in (False, 1, None):
                with self.subTest(scope=scope, confirmed=confirmed), self.assertRaises(UnsupportedScope):
                    calc(scope, 100, confirmed=confirmed)

    def test_large_exact_integer(self):
        self.assertEqual(calc(la(), 10**20).gross_tax_cents, 55 * 10**17)

    def test_result_is_partial_and_immutable(self):
        for scope in (ms(), la()):
            r = calc(scope, 100_000)
            self.assertEqual(r.status, 'gross_tax_workpaper_only')
            self.assertFalse(r.filing_ready)
            self.assertTrue(r.authority and r.evidence_ids and r.notes)
            with self.assertRaises(FrozenInstanceError):
                r.filing_ready = True

    def test_no_cross_tax_dispatch(self):
        with self.assertRaises(UnsupportedScope):
            calc(tx(2025), 0)


class RepealTests(unittest.TestCase):
    def test_repeal_2026_period(self):
        r = la_franchise_repeal(repeal(), calendar(2026))
        self.assertEqual(r.status, 'tax_repealed_for_period')
        self.assertIsNone(r.gross_tax_cents)
        self.assertFalse(r.filing_ready)

    def test_prior_period_not_cleared(self):
        with self.assertRaises(UnsupportedScope):
            la_franchise_repeal(repeal(2025), calendar(2025))
        with self.assertRaises(InvalidInput):
            la_franchise_repeal(repeal(), Period(date(2025, 7, 1), date(2026, 6, 30)))

    def test_wrong_tax_rejected(self):
        with self.assertRaises(UnsupportedScope):
            la_franchise_repeal(la(2026), calendar(2026))


class InputTests(unittest.TestCase):
    def test_no_unreviewed_amounts_or_coercion(self):
        for cents, evidence, reviewed in ((-1, 'x', True), (1.0, 'x', True), (True, 'x', True),
            (None, 'x', True), (1, '', True), (1, 'not opaque', True), (1, 'x', False), (1, 'x', 1)):
            with self.subTest(cents=cents, evidence=evidence, reviewed=reviewed), self.assertRaises(InvalidInput):
                ReviewedAmount(cents, evidence, reviewed)

    def test_period_type_and_range(self):
        for start, end in ((date(2025, 2, 1), date(2025, 1, 1)),
                           (date(2025, 1, 1), date(2026, 1, 2)),
                           (datetime(2025, 1, 1), date(2025, 12, 31)),
                           ('2025-01-01', date(2025, 12, 31))):
            with self.subTest(start=start, end=end), self.assertRaises(InvalidInput):
                Period(start, end)

    def test_leap_year_valid(self):
        self.assertEqual(calendar(2024).end, date(2024, 12, 31))

    def test_absent_amount_not_zero(self):
        with self.assertRaises(InvalidInput):
            tx_threshold(tx(2025), None, context())
        with self.assertRaises(InvalidInput):
            corporate_income(ms(), calendar(2025), None, ordinary_standalone_c_corp_confirmed=True)


if __name__ == '__main__':
    unittest.main()
