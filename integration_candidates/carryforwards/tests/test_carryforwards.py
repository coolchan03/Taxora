import dataclasses as dc
import hashlib
import unittest

from carryforwards import (
    Balance, ContinuityError, CreditRollforward2025, Evidence, Lot, Movement,
    Opening, Scope, YearClose, capital_loss_2024_to_2025, fingerprint, replay,
)

SCOPE = Scope('synthetic-client', 'US', 'regular')


def ev(name):
    return Evidence(hashlib.sha256(name.encode()).hexdigest(), 'row.1', 'review-' + name)


def lot(name='a', origin=2022, amount=100_000, expiry=None, category='credit.6765',
        activity='business.1', scope=SCOPE):
    return Lot(name, scope, category, activity, origin, amount, expiry, 'expiry-review', ev('lot-' + name))


def opening(*lots, first=2024):
    return Opening(SCOPE, first, tuple(lots), ev('opening'))


def move(name='a', used=20_000, adjustment=5_000, expired=0, closing=75_000, y=2024):
    return Movement(name, used, adjustment, expired, closing, ev(f'move-{name}-{y}'))


def close(start, *moves, new=(), y=2024):
    return YearClose(SCOPE, y, fingerprint(start), f'revision-{y}', tuple(moves), tuple(new), ev(f'close-{y}'))


class LedgerTests(unittest.TestCase):
    def test_empty_checkpoint_and_explicit_zero_year(self):
        op = opening()
        c = close(op)
        self.assertEqual(replay(op, (c,)).next_year, 2025)
        self.assertEqual(replay(op, (c,)).totals(), {})

    def test_two_year_rollforward(self):
        op = opening(lot())
        c1 = close(op, move(), new=(lot('b', origin=2024, amount=30_000),))
        c2 = close(c1, move(used=50_000, adjustment=0, closing=25_000, y=2025),
                   move('b', used=10_000, adjustment=0, closing=20_000, y=2025), y=2025)
        result = replay(op, (c1, c2))
        self.assertEqual(result.next_year, 2026)
        self.assertEqual(result.totals(), {('credit.6765', 'business.1'): 45_000})
        self.assertEqual([b.remaining for b in result.balances], [25_000, 20_000])
        self.assertEqual(result.predecessor_digest, fingerprint(c2))
        self.assertEqual(replay(op, (c1, c2)), result)
        self.assertEqual(op.lots[0].amount, 100_000)

    def test_legacy_origin_before_supported_year(self):
        self.assertEqual(replay(opening(lot(origin=2008), first=2010)).next_year, 2010)

    def test_pre2010_return_blocked(self):
        with self.assertRaises(ContinuityError):
            opening(first=2009)

    def test_future_origin_blocked(self):
        with self.assertRaises(ContinuityError):
            replay(opening(lot(origin=2025)))

    def test_same_year_origin_blocked_in_opening(self):
        with self.assertRaises(ContinuityError):
            replay(opening(lot(origin=2024)))

    def test_wrong_new_lot_origin(self):
        op = opening()
        with self.assertRaises(ContinuityError):
            replay(op, (close(op, new=(lot(origin=2023),)),))

    def test_new_lot_cannot_be_used_in_same_year(self):
        op = opening()
        with self.assertRaises(ContinuityError):
            replay(op, (close(op, move(), new=(lot(origin=2024),)),))

    def test_gap_rejected_even_if_empty(self):
        op = opening()
        with self.assertRaises(ContinuityError):
            replay(op, (close(op, y=2025),))

    def test_duplicate_year_rejected(self):
        op = opening()
        c = close(op)
        with self.assertRaises(ContinuityError):
            replay(op, (c, c))

    def test_amendment_invalidates_downstream(self):
        op = opening(lot())
        c1 = close(op, move())
        c2 = close(c1, move(used=10_000, adjustment=0, closing=65_000, y=2025), y=2025)
        amended = dc.replace(c1, return_revision='amended-2024')
        with self.assertRaisesRegex(ContinuityError, 'amended predecessor'):
            replay(op, (amended, c2))

    def test_changed_opening_invalidates_close(self):
        op = opening(lot())
        c = close(op, move())
        with self.assertRaises(ContinuityError):
            replay(dc.replace(op, evidence=ev('amended-opening')), (c,))

    def test_overspend(self):
        op = opening(lot())
        with self.assertRaises(ContinuityError):
            replay(op, (close(op, move(used=101_000, adjustment=0, closing=0)),))

    def test_unexplained_disappearance(self):
        op = opening(lot())
        with self.assertRaises(ContinuityError):
            replay(op, (close(op, move(closing=0)),))

    def test_missing_movement(self):
        op = opening(lot())
        with self.assertRaises(ContinuityError):
            replay(op, (close(op),))

    def test_duplicate_movement(self):
        op = opening(lot())
        with self.assertRaises(ContinuityError):
            replay(op, (close(op, move(), move()),))

    def test_duplicate_evidence_even_different_ids(self):
        a = lot()
        b = dc.replace(lot('b'), evidence=a.evidence)
        with self.assertRaises(ContinuityError):
            replay(opening(a, b))

    def test_retired_id_cannot_be_reused(self):
        op = opening(lot())
        with self.assertRaises(ContinuityError):
            replay(op, (close(op, move(used=100_000, adjustment=0, closing=0),
                              new=(lot(origin=2024),)),))

    def test_retired_evidence_cannot_be_reused(self):
        a = lot()
        op = opening(a)
        c1 = close(op, move(used=100_000, adjustment=0, closing=0))
        b = dc.replace(lot('b', origin=2025), evidence=a.evidence)
        with self.assertRaises(ContinuityError):
            replay(op, (c1, close(c1, new=(b,), y=2025)))

    def test_expiry_residual_explicit(self):
        op = opening(lot(expiry=2024))
        c = close(op, move(used=20_000, adjustment=0, expired=80_000, closing=0))
        self.assertEqual(replay(op, (c,)).balances, ())

    def test_expiry_cannot_be_ignored(self):
        op = opening(lot(expiry=2024))
        with self.assertRaises(ContinuityError):
            replay(op, (close(op, move()),))

    def test_expiry_cannot_be_early(self):
        op = opening(lot(expiry=2025))
        with self.assertRaises(ContinuityError):
            replay(op, (close(op, move(used=0, adjustment=0, expired=100_000, closing=0)),))

    def test_expired_opening_rejected(self):
        with self.assertRaises(ContinuityError):
            replay(opening(lot(expiry=2023)))

    def test_expired_new_lot_rejected(self):
        op = opening()
        with self.assertRaises(ContinuityError):
            replay(op, (close(op, new=(lot(origin=2024, expiry=2024),)),))

    def test_scope_isolation(self):
        for scope in (Scope('other-client', 'US', 'regular'), Scope('synthetic-client', 'US-TX', 'regular'),
                      Scope('synthetic-client', 'US', 'AMT')):
            with self.subTest(scope=scope), self.assertRaises(ContinuityError):
                replay(opening(lot(scope=scope)))

    def test_close_scope_isolation(self):
        op = opening()
        with self.assertRaises(ContinuityError):
            replay(op, (dc.replace(close(op), scope=Scope('other', 'US', 'regular')),))

    def test_category_activity_separation(self):
        op = opening(lot(), lot('b', category='capital.short'), lot('c', activity='business.2'))
        self.assertEqual(replay(op).totals(), {('credit.6765', 'business.1'): 100_000,
                         ('capital.short', 'business.1'): 100_000, ('credit.6765', 'business.2'): 100_000})

    def test_noninteger_negative_money(self):
        for value in (True, 1.0, '100', -1, None):
            with self.subTest(value=value), self.assertRaises(ContinuityError):
                move(used=value)

    def test_immutable_history(self):
        op = opening(lot())
        with self.assertRaises(ContinuityError):
            replay(op, [])
        with self.assertRaises(dc.FrozenInstanceError):
            op.first_year = 2025

    def test_invalid_evidence_digest(self):
        with self.assertRaises(ContinuityError):
            Evidence('not-hash', 'field', 'approval')


class CreditTests(unittest.TestCase):
    def test_row(self):
        self.assertEqual(CreditRollforward2025(10_000, 40_000, 12_000, 3_000, 35_000, False, False).validate(), 35_000)

    def test_row_mismatch(self):
        with self.assertRaises(ContinuityError):
            CreditRollforward2025(0, 40_000, 12_000, 3_000, 35_000, False, False).validate()

    def test_overuse(self):
        with self.assertRaises(ContinuityError):
            CreditRollforward2025(0, 40_000, 41_000, 0, 0, False, False).validate()

    def test_carryback_or_upward_adjustment_rejected(self):
        for a, b in ((True, False), (False, True), (None, False)):
            with self.subTest(a=a, b=b), self.assertRaises(ContinuityError):
                CreditRollforward2025(0, 100, 0, 0, 100, a, b).validate()


class CapitalTests(unittest.TestCase):
    def calculate(self, st, lt, ti, deduction, status='single', confirmed=True):
        return capital_loss_2024_to_2025(short_net=st, long_net=lt, taxable_income=ti,
                                        deduction=deduction, filing_status=status,
                                        standard_case_confirmed=confirmed)

    def test_mixed_losses_short_first(self):
        self.assertEqual(self.calculate(-200_000, -500_000, 2_000_000, 300_000), (0, 400_000))

    def test_short_loss_offset_long_gain(self):
        self.assertEqual(self.calculate(-800_000, 200_000, 2_000_000, 300_000), (300_000, 0))

    def test_long_loss_offset_short_gain(self):
        self.assertEqual(self.calculate(200_000, -800_000, 2_000_000, 300_000), (0, 300_000))

    def test_negative_taxable_income_partial_absorption(self):
        self.assertEqual(self.calculate(-400_000, -300_000, -200_000, 300_000), (300_000, 300_000))

    def test_no_absorption(self):
        self.assertEqual(self.calculate(-400_000, -300_000, -400_000, 300_000), (400_000, 300_000))

    def test_mfs(self):
        self.assertEqual(self.calculate(-500_000, 0, 100_000, 150_000, 'mfs'), (350_000, 0))

    def test_no_loss(self):
        self.assertEqual(self.calculate(-100_000, 150_000, 0, 0), (0, 0))

    def test_small_loss(self):
        self.assertEqual(self.calculate(0, -100_000, 0, 100_000), (0, 0))

    def test_missing_or_incorrect_deduction(self):
        with self.assertRaises(ContinuityError):
            self.calculate(-500_000, 0, 100_000, 0)

    def test_special_cases_blocked(self):
        with self.assertRaises(ContinuityError):
            self.calculate(-500_000, 0, 100_000, 300_000, confirmed=False)

    def test_crosscheck_conservation_grid(self):
        # Independent net-loss conservation, across positive/negative character totals.
        for st in (-800_000, -100_000, 0, 250_000):
            for lt in (-600_000, -50_000, 0, 400_000):
                for income in (-500_000, -150_000, 0, 1_000_000):
                    net = max(0, -st-lt)
                    ded = min(net, 300_000)
                    actual = self.calculate(st, lt, income, ded)
                    self.assertEqual(sum(actual), net - min(ded, max(0, income+ded)))
                    self.assertGreaterEqual(min(actual), 0)


if __name__ == '__main__':
    unittest.main()
