"""Schedule K-2 Part IV and the K-3 shares (taxora/k2_part4.py) and the Part IV pages
(taxora/k2k3_part4_print.py). Synthetic values, hand-checked against i1065s23 (2025) Example 13 and
f1065sk2--2025.pdf page 9."""
import io
import unittest
from decimal import Decimal as D
from pathlib import Path

from taxora import k2_part4, k2k3_part4_print
from taxora.field_map_generated import field_for

REFS = Path(__file__).resolve().parents[1] / "references" / "federal" / "irs" / "2025"
HALF = {"numerator": 1, "denominator": 2}


def inputs(**changes):
    zero3 = {"a": "0.00", "b": "0.00", "c": "0.00"}
    s1 = {line: "0.00" for line in k2k3_part4_print.SECTION1}
    # Example 13: $200 receipts, $100 COGS, $50 deductions, $25 net DOGEI on line 6, $1,000 QBAI.
    s1.update({"2a": "200.00", "2b": "100.00", "2c": "50.00", "6": "25.00", "8": "1000.00"})
    s2 = {line: dict(zero3) for line in ("9", "10", "11")}
    s2["9"] = {"a": "10.00", "b": "20.00", "c": "30.00"}
    s2["12"] = {"d": "4.00"}
    s3 = {line: dict(zero3) for line in ("13A", "13B", "14A", "14B", "14C", "14D", "14E")}
    s3["13C"] = {"c": "8.00"}
    s3["14A"] = {"a": "600.00", "b": "400.00", "c": "1000.00"}
    s3["14E"] = {"a": "100.00", "b": "0.00", "c": "100.00"}
    for line in ("15A", "15B", "15C"):
        s3[line] = {"sic": "", **zero3}
    for line in ("16A", "16B", "16C"):
        s3[line] = {"sic": "", "amount": "0.00"}
    s3["16A"] = {"sic": "356", "amount": "60.00"}
    args = {"section1": s1, "section2": s2, "section3": s3, "shares": {"DC": HALF, "IND": HALF},
            "partner_kinds": {"DC": "domestic_corporation", "IND": "individual"},
            "partner_qbai_specific": {"DC": "0.00"}, "reviewed": True}
    args.update(changes)
    return args


class K2Part4(unittest.TestCase):
    def test_k2_is_the_partnership_total_and_k3_the_share(self):
        out = k2_part4.schedules_k3(**inputs())
        k2, k3 = out["k2"], out["k3"]
        self.assertEqual(list(k3), ["DC"])
        self.assertEqual((k2["section1"]["2a"], k2["section1"]["6"], k2["section1"]["8"]),
                         (D("200.00"), D("25.00"), D("1000.00")))
        dc = k3["DC"]
        self.assertEqual((dc["2a"], dc["2b"], dc["2c"], dc["6"], dc["8"]),
                         (D("100.00"), D("50.00"), D("25.00"), D("12.50"), D("500.00")))
        self.assertEqual(k2["section2"]["9"]["d"], D("60.00"))
        self.assertEqual(dc["9"]["d"], D("30.00"))
        self.assertEqual(k2["section3"]["14F"], {"a": D("500.00"), "b": D("400.00"), "c": D("900.00")})
        self.assertEqual(dc["14F"], k2["section3"]["14F"])   # 10% or more: inside basis
        self.assertEqual(dc["16A"], {"sic": "356", "amount": D("30.00")})

    def test_all_corporate_shares_add_to_k2(self):
        out = k2_part4.schedules_k3(**inputs(
            partner_kinds={"DC": "domestic_corporation", "IND": "unknown"},
            partner_qbai_specific={"DC": "0.00", "IND": "0.00"}))
        a, b = out["k3"]["DC"], out["k3"]["IND"]
        for line in k2k3_part4_print.SECTION1:
            self.assertEqual(a[line] + b[line], out["k2"]["section1"][line])
        self.assertEqual(a["9"]["d"] + b["9"]["d"], D("60.00"))

    def test_refusals(self):
        cases = [
            {"reviewed": False},
            {"shares": {"DC": HALF, "IND": {"numerator": 1, "denominator": 4}}},
            {"partner_kinds": {"DC": "domestic_corporation"}},
            {"partner_kinds": {"DC": "partnership_with_corporate_partner", "IND": "individual"}},
            {"partner_kinds": {"DC": "corporation?", "IND": "individual"}},
            {"partner_kinds": {"DC": "individual", "IND": "trust"}, "partner_qbai_specific": {}},
            {"partner_qbai_specific": {}},
            {"partner_qbai_specific": {"DC": "1.00"}},
            {"shares": {"DC": {"numerator": 1, "denominator": 20}, "IND": {"numerator": 19, "denominator": 20}}},
        ]
        for change in cases:
            with self.subTest(change=change), self.assertRaises(ValueError):
                k2_part4.schedules_k3(**inputs(**change))

    def test_field_maps_put_lines_in_their_cells(self):
        self.assertTrue(field_for("1065sk2", 2025, 9, "1").endswith("f9_3[0]"))
        self.assertTrue(field_for("1065sk2", 2025, 9, "13.C.c").endswith("f9_35[0]"))
        self.assertTrue(field_for("1065sk3", 2025, 10, "16.C").endswith("f10_73[0]"))
        for column in "ab":
            with self.assertRaises(ValueError):
                field_for("1065sk2", 2025, 9, f"13.C.{column}")


@unittest.skipUnless((REFS / "f1065sk2--2025.pdf").is_file() and (REFS / "f1065sk3--2025.pdf").is_file(),
                     "pinned 2025 PDFs are absent")
class K2Part4Print(unittest.TestCase):
    def test_pages(self):
        from pypdf import PdfReader
        out = k2_part4.schedules_k3(**inputs())
        k2 = k2k3_part4_print.k2_page(out["k2"], REFS, name="Test LP", ein="00-0000000")
        k3 = k2k3_part4_print.k3_page(out["k3"]["DC"], REFS, name="Test LP", ein="00-0000000",
                                      partner_name="Example Corp", partner_tin="00-0000001")
        for data, expected in ((k2, ("1000.00", "356")), (k3, ("500.00", "Example Corp"))):
            reader = PdfReader(io.BytesIO(data))
            self.assertEqual(len(reader.pages), 1)
            text = reader.pages[0].extract_text() + "".join(
                x.get_object().get_data().decode("latin-1") for x in
                reader.pages[0]["/Resources"].get("/XObject", {}).values())
            for value in expected:
                self.assertIn(value, text)
        with self.assertRaises(ValueError):
            k2k3_part4_print.k2_page(out["k2"], REFS, name="", ein="00-0000000")


if __name__ == "__main__":
    unittest.main()


class QbaiByProperty(unittest.TestCase):
    def test_line_8_from_property_detail(self):
        from decimal import Decimal
        from test_partnership_qbai import EX1
        out = k2_part4.schedules_k3(**inputs(partner_qbai_assets={"DC": EX1}))
        self.assertEqual(out["k3"]["DC"]["8"], Decimal("180.00"))   # Treas. Reg. 1.250(b)-2(g)(8) Example 1
        self.assertEqual(out["qbai_detail"]["DC"]["total"], Decimal("180.00"))
        with self.assertRaises(Exception):
            k2_part4.schedules_k3(**inputs(partner_qbai_assets={"IND": EX1}))
