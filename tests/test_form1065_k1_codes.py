"""Coded Schedule K-1 (Form 1065) boxes 11, 13, 14, 18 and 19."""
import unittest
from decimal import Decimal

from taxora import form1065_k1_codes as codes
from taxora.form1065_chain_print import build_k1_print
from taxora.form1065_print import render_text
from taxora.form1065_schedules import build_k1_print as validate_k1


class K1CodeTableTests(unittest.TestCase):
    def test_captions_match_the_2025_partner_instructions_headings(self):
        self.assertEqual(codes.caption("13A"), "Box 13, code A: Cash contributions (60%)")
        self.assertEqual(codes.caption("13K"), "Box 13, code K: Excess business interest expense (EBIE)")
        self.assertEqual(codes.caption("14A"), "Box 14, code A: Net earnings (loss) from self-employment")
        self.assertEqual(codes.caption("18C"), "Box 18, code C: Nondeductible expenses")
        self.assertEqual(codes.caption("19D").split(": ", 1)[1],
                         "Deemed distributions of money—decreases in partner's share of liabilities")
        self.assertIn("i1065sk1", codes.SOURCE)

    def test_unverified_codes_are_refused(self):
        for key in ("11G", "11T", "13Q", "13AF", "19E", "14D", "18D", "15C", "15P", "15BD", "17D", "20F", "20BA"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "not built"):
                codes.caption(key)
        for key in ("16A", "21A", "13", "13a", 13, "13AAA"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                codes.split_key(key)

    def test_boxes_15_17_and_20_captions(self):
        self.assertEqual(codes.caption("15J"), "Box 15, code J: Work opportunity credit")
        self.assertEqual(codes.caption("17A"), "Box 17, code A: Post-1986 depreciation adjustment")
        self.assertEqual(codes.caption("20Z"), "Box 20, code Z: Section 199A information")
        self.assertEqual(codes.caption("20AA"), "Box 20, code AA: Section 704(c) information")
        self.assertEqual(sorted(["20ZZ", "15A", "20AA", "17F"], key=codes.order_key), ["15A", "17F", "20AA", "20ZZ"])

    def test_codes_keep_instruction_order(self):
        keys = ["13AA", "13Z", "13B", "13A", "13ZZ"]
        self.assertEqual(sorted(keys, key=codes.order_key), ["13A", "13B", "13Z", "13AA", "13ZZ"])


class K1CodedPrintTests(unittest.TestCase):
    AMOUNTS = {
        "1": "1000.00", "13A": "250.00", "13H": "40.00", "14A": "1000.00",
        "14C": "5000.00", "18C": "12.50", "19A": "600.00", "19D": "75.00", "11ZZ": "-30.00",
    }

    def test_coded_rows_print_in_box_then_code_order(self):
        model = validate_k1(self.AMOUNTS)
        boxes = [row.box for row in model.rows]
        self.assertEqual(boxes, ["1", "11ZZ", "13A", "13H", "14A", "14C", "18C", "19A", "19D"])
        self.assertEqual({row.box: row.amount for row in model.rows}["18C"], Decimal("12.50"))

    def test_chain_bridge_prints_code_captions_in_place_of_bare_box(self):
        text = render_text(build_k1_print(self.AMOUNTS))
        self.assertIn("13A  Box 13, code A: Cash contributions (60%)", text)
        self.assertIn("19D  Box 19, code D: Deemed distributions of money", text)
        self.assertIn("11ZZ  Box 11, code ZZ: Other", text)
        self.assertIn("-30.00", text)
        self.assertNotIn("\n13  ", text)

    def test_negative_amounts_refused_where_the_code_cannot_be_negative(self):
        for key in ("13A", "18A", "19A", "14B"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "cannot be negative"):
                validate_k1({key: "-1.00"})
        self.assertEqual(validate_k1({"14A": "-5.00"}).rows[0].amount, Decimal("-5.00"))

    def test_bare_coded_box_is_refused(self):
        with self.assertRaisesRegex(ValueError, "reported by code"):
            validate_k1({"19": "1.00"})


if __name__ == "__main__":
    unittest.main()


class K1FromAllocationTests(unittest.TestCase):
    def test_allocation_box_candidates_print_with_code_captions(self):
        from tests.test_partnership_workpapers import allocation
        from taxora.form1065_chain_print import build_k1_print_from_allocation
        result = allocation()
        text = render_text(build_k1_print_from_allocation(result, "A"))
        owner = result["owners"]["A"]["box_candidates"]
        self.assertIn("13A  Box 13, code A: Cash contributions (60%)", text)
        self.assertIn(owner["13A"], text)
        self.assertIn("19D  Box 19, code D: Deemed distributions of money", text)
        self.assertIn(owner["19D"], text)
        self.assertIn("18C  Box 18, code C: Nondeductible expenses", text)

    def test_allocation_bridge_refuses_unknown_partner_or_input(self):
        from tests.test_partnership_workpapers import allocation
        from taxora.form1065_chain_print import build_k1_print_from_allocation
        with self.assertRaisesRegex(ValueError, "not in this allocation"):
            build_k1_print_from_allocation(allocation(), "Z")
        with self.assertRaisesRegex(ValueError, "allocation workpaper result"):
            build_k1_print_from_allocation({"owners": {}}, "A")
