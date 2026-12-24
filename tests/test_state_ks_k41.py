"""Hand-checked tests for Kansas 2025 Form K-41 (taxora/state_ks_k41.py).

Sources (data/ks-2025-sources-sha256.json): k-4125.pdf (form and tax computation schedule) and k-41inst25.pdf.
"""
import unittest

from taxora import release_scope
from taxora.state_ks_k41 import compute_k41, tax


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class K41Tests(unittest.TestCase):
    def test_schedule(self):
        # 5.2% to $23,000; $1,196 plus 5.58% over: 50,000 -> 1,196 + 1,506.60 = 2,703.
        self.assertEqual((tax(20000), tax(23000), tax(50000), tax(-5)), (1040, 1196, 2703, 0))

    def test_resident_with_nonresident_beneficiary(self):
        # Part I: 3,000 - 1,000 = 2,000; fiduciary 20% -> line 2 = 400; line 3 = 50,400;
        # tax 1,196 + 5.58% x 27,400 = 2,724.92 -> 2,725. Part IV: 20% of 30,000 = 6,000, 2.5% = 150 (line 6).
        # Line 7 = 2,875; 1,000 withheld -> 1,875 due.
        r = compute_k41(federal_taxable_income="50000", modifications={"25a": "3000", "26a": "1000"},
                        shares={"resident": [60], "nonresident": [20], "fiduciary": 20},
                        kansas_source_income="30000", nonresident_beneficiaries=[20], payments={"12": "1000"},
                        reviewed=True)
        self.assertEqual((r["27"], r["2"], r["3"], r["4"], r["IV_a_E"], r["6"], r["7"], r["23"]),
                         (2000, 400, 50400, 2725, 150, 150, 2875, 1875))
        # Withholding under $5 isn't paid with the return.
        small = compute_k41(federal_taxable_income="1000", kansas_source_income="100", nonresident_beneficiaries=[50],
                            reviewed=True)
        self.assertEqual((small["IV_E_total"], small["6"]), (1, 0))

    def test_nonresident(self):
        # Exemption 100 x 20,000 / 80,000 = 25; 49D = 20,000 - 5,000 - 25 = 14,975; tax 5.2% = 778.70 -> 779.
        r = compute_k41(residency="nonresident", part3={"44B": "80000", "44D": "20000", "45D": "5000",
                                                         "federal_exemption": "100"}, reviewed=True)
        self.assertEqual((r["III_47D"], r["1"], r["4"]), (25, 14975, 779))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(shares={"resident": [50], "fiduciary": 40}),
                   dict(residency="nonresident", modifications={"25a": "1"}),
                   dict(residency="nonresident", credits={"8": "1"}), dict(modifications={"99": "1"})):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compute_k41(**dict(dict(federal_taxable_income="1000", reviewed=True), **kw))
