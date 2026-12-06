import unittest
from decimal import Decimal

from taxora import form1041_chain as chain
from taxora import form1041_schedule_b_print as p


BASE = {"adjusted_total_income": "1000.00", "tax_exempt_interest": "100.00", "net_gain_schedule_d": "50.00",
        "schedule_a_line4": "20.00", "schedule_a_line5": "10.00", "page1_line4_gain": "0.00",
        "accounting_income": "900.00", "required_current": "300.00", "other_distributions": "200.00",
        "tax_exempt_in_distributions": "40.00"}


class CaptionTests(unittest.TestCase):
    def test_lines_1_to_15_printed_in_order(self):
        self.assertEqual([k for k, _ in p.SCHEDULE_B_LINES], [str(i) for i in range(1, 16)])

    def test_printed_captions(self):
        caps = dict(p.SCHEDULE_B_LINES)
        self.assertEqual(caps["7"], "Distributable net income. Combine lines 1 through 6. If zero or less, enter -0-")
        self.assertEqual(caps["15"], "Income distribution deduction. Enter the smaller of line 13 or line 14 here "
                                     "and on page 1, line 18")

    def test_chain_outputs_have_captions(self):
        out = chain.schedule_b(**BASE)
        for key in out:
            self.assertIn(key, {k for k, _ in p.SCHEDULE_B_LINES})


class PrintedNoteTests(unittest.TestCase):
    def test_line_7_floors_at_zero(self):
        out = chain.schedule_b(**{**BASE, "adjusted_total_income": "-500.00", "net_gain_schedule_d": "0.00",
                                  "schedule_a_line4": "0.00", "schedule_a_line5": "0.00"})
        self.assertEqual(out["7"], Decimal("0.00"))

    def test_line_15_is_smaller_of_13_and_14(self):
        out = chain.schedule_b(**BASE)
        self.assertEqual(out["15"], min(out["13"], out["14"]))

    def test_line_14_subtracts_line_2(self):
        out = chain.schedule_b(**BASE)
        self.assertEqual(out["14"], out["7"] - Decimal("100.00"))

    def test_accumulation_refused(self):
        with self.assertRaises(ValueError):
            chain.schedule_b(**{**BASE, "required_current": "800.00", "other_distributions": "500.00"})


class RenderTests(unittest.TestCase):
    def test_renders_captions_values_and_missing(self):
        text = p.render_schedule_b({"7": "1000.00", "15": "250.00"}, estate_or_trust_name="Synthetic Trust",
                                   ein="00-0000000")
        self.assertIn("Distributable net income", text)
        self.assertIn("1000.00", text)
        self.assertIn("MISSING", text)

    def test_unknown_line_refused(self):
        with self.assertRaises(p.ScheduleBPrintError):
            p.render_schedule_b({"16": "1"}, estate_or_trust_name="X", ein="00-0000000")


if __name__ == "__main__":
    unittest.main()
