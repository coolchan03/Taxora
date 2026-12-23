import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_ct_1040 import compute_ct1040, property_tax_credit, tax_calculation


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "ct-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 2)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in ((tax_calculation, dict(filing_status="single", ct_agi="0")),
                           (property_tax_credit, dict(filing_status="single", ct_agi="0", property_tax_paid="0",
                                                      tax_before_credit="0")),
                           (compute_ct1040, dict(filing_status="single", federal_agi="0"))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class CtTests(unittest.TestCase):
    def test_printed_examples(self):
        for st, agi, taxable, initial in (("single", "525000", 525000, 32998), ("single", "13000", 0, 0),
                                          ("mfj", "1100000", 1100000, 69490), ("hoh", "825000", 825000, 51748)):
            s = tax_calculation(filing_status=st, ct_agi=agi)
            self.assertEqual((s["3"], s["4"]), (D(taxable), D(initial)), (st, agi))

    def test_printed_table_rows(self):
        a = lambda st, agi: tax_calculation(filing_status=st, ct_agi=agi)
        self.assertEqual((a("single", "31000")["2"], a("single", "44000")["2"], a("single", "44001")["2"]),
                         (D(14000), D(1000), D(0)))
        self.assertEqual((a("mfj", "60000")["2"], a("hoh", "56001")["2"]), (D(12000), D(0)))
        self.assertEqual((a("single", "101501")["5"], a("hoh", "82500")["5"]), (D(250), D(40)))
        for st, agi, amount in (("single", "200000", 250), ("single", "345001", 2950), ("single", "540001", 3400),
                                ("mfj", "690001", 5900), ("mfj", "1080001", 6800), ("hoh", "552001", 4600),
                                ("hoh", "864001", 5320)):
            self.assertEqual(a(st, agi)["6"], D(amount), (st, agi))
        for st, agi, dec in (("single", "18800", "0.75"), ("single", "60000", "0.10"), ("mfj", "100500", "0.01"),
                             ("mfs", "25000", "0.15"), ("hoh", "78501", "0")):
            self.assertEqual(a(st, agi)["8"], D(dec), (st, agi))

    def test_property_credit(self):
        f = lambda agi: property_tax_credit(filing_status="single", ct_agi=agi, property_tax_paid="500",
                                            tax_before_credit="1000")
        self.assertEqual((f("49500"), f("49501"), f("109501")), (D(300), D(255), D(0)))

    def test_return(self):
        r = compute_ct1040(filing_status="single", federal_agi="60000", withholding="3000",
                           residence_property_tax="5000", reviewed=True)
        # tax 2,550 + 25 add-back, less 10% credit (258); property 300 less 30%
        self.assertEqual((r["6"], r["11"], r["14"], r["25"]), (D(2317), D(210), D(2107), D(893)))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(part_year_or_nonresident=True), dict(filing_status="x"),
                   dict(second_vehicle_tax="1"), dict(filing_status="mfs", federal_eic="1"),
                   dict(apply_to_estimates="1"), dict(use_tax="-1")):
            base = dict(filing_status="single", federal_agi="0", reviewed=True)
            base.update(kw)
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_ct1040(**base)
