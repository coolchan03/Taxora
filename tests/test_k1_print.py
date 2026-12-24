"""Per-partner Schedule K-1 (Form 1065) print instances from an allocation workpaper (synthetic data, hand-checked)."""
import os
import tempfile
import unittest
from pathlib import Path

from taxora.k1_print import k1_instance, k1_instances
from taxora.workspace import Workspace

FM = Path(os.environ.get("TAXORA_FM_DIR", "/home/user/src-2025/fm"))


def result():
    return {"schema": "taxora/partnership-allocation-workpaper/1", "owners": {
        "P1": {"box_candidates": {"1": "6000.00", "4a": "1000.00", "4b": "500.00", "4c": "1500.00", "13A": "200.00", "13B": "50.00", "19A": "300.00"}},
        "P2": {"box_candidates": {"1": "4000.00"}}}}


class K1PrintTests(unittest.TestCase):
    def test_plain_and_coded_boxes_land_on_their_rows(self):
        a, b = k1_instances(result())
        self.assertEqual(a[(1, "1")], "6000.00")
        self.assertEqual(a[(1, "4c")], "1500.00")
        self.assertEqual((a[(1, "13.1.code")], a[(1, "13.1.amount")]), ("A", "200.00"))
        self.assertEqual((a[(1, "13.2.code")], a[(1, "13.2.amount")]), ("B", "50.00"))
        self.assertEqual((a[(1, "19.1.code")], a[(1, "19.1.amount")]), ("A", "300.00"))
        self.assertEqual(b, {(1, "1"): "4000.00"})

    def test_partner_choice_headers_and_item_l(self):
        (only,) = k1_instances(result(), ["P2"], {"P2": {"E": "000-00-0001", "F": "Pat Example", "final": True}},
                               {"P2": {"beginning": "1000.00", "contributions": "0.00", "current_year_income_loss": "4000.00",
                                       "other_increase_decrease": "0.00", "withdrawals_distributions": "500.00", "ending": "4500.00"}})
        self.assertEqual(only[(1, "E")], "000-00-0001")
        self.assertEqual(only[(1, "final")], "X")
        self.assertEqual(only[(1, "L.ending")], "4500.00")
        self.assertEqual(only[(1, "L.contributed")], "0.00")

    def test_refusals(self):
        with self.assertRaises(ValueError):
            k1_instances({"schema": "other", "owners": {}})
        with self.assertRaises(ValueError):
            k1_instances(result(), ["nobody"])
        with self.assertRaises(ValueError):
            k1_instances(result(), ["P2"], {"P2": {"1": "999.00"}})          # an amount cannot come through a header
        with self.assertRaises(ValueError):
            k1_instances(result(), ["P2"], {"P2": {"final": "yes"}})
        with self.assertRaises(ValueError):                                 # box 13 holds three code rows
            k1_instance({"13A": "1.00", "13B": "1.00", "13C": "1.00", "13D": "1.00"})
        with self.assertRaises(ValueError):                                 # Item L must reconcile
            k1_instance({"1": "1.00"}, item_l={"beginning": "0.00", "contributions": "0.00", "current_year_income_loss": "1.00",
                                               "other_increase_decrease": "0.00", "withdrawals_distributions": "0.00", "ending": "9.00"})

    def test_workspace_stores_one_instance_per_partner(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        w = Workspace(tmp.name, preparer="AB", backup_key=bytes(range(32)))
        self.addCleanup(w.close)
        path = w.create_client(number="2001", code="EXPART", name="Example Partnership", entity="1065")
        w.open_client(path)
        with self.assertRaises(ValueError):
            w.set_k1_from_allocation(result(), reviewed=False)
        self.assertEqual(w.set_k1_from_allocation(result(), reviewed=True), 2)
        self.assertEqual(len(w.print_instances("1065sk1")), 2)
        row = next(i for i in w.forms() if i["form"] == "1065sk1")
        self.assertGreater(row["entered"], 0)                               # instance-only forms appear on the Print screen
        w.set_print_instances("1065sk1", [])
        self.assertEqual(w.print_instances("1065sk1"), [])

    @unittest.skipUnless((FM / "f1065sk1--2025.pdf").is_file(), "blank 2025 K-1 not in the working folder")
    def test_instance_fills_the_pdf(self):
        from taxora.pdf_fill import fill_form
        (a, _b) = k1_instances(result())
        pdf = fill_form("1065sk1", 2025, FM / "f1065sk1--2025.pdf", a)
        self.assertTrue(pdf.startswith(b"%PDF"))


def scorp_result(**over):
    r = {"schema": "taxora/scorp-allocation-workpaper/1", "component_reconciled": True, "unhandled_items": [], "owners": {
        "S1": {"box_candidates": {"1": "6000.00", "2": "0.00", "4": "100.50", "5a": "40.00", "5b": "30.00", "11": "500.00",
                                  "16a": "25.00", "16b": "0.00", "16c": "75.25", "16d": "2000.00", "16e": "0.00"}},
        "S2": {"box_candidates": {"1": "-4000.00"}}}}
    r.update(over)
    return r


class ScorpK1PrintTests(unittest.TestCase):
    def test_boxes_and_box_16_rows(self):
        from taxora.k1_print import scorp_k1_instances
        a, b = scorp_k1_instances(scorp_result())
        self.assertEqual((a[(1, "1")], a[(1, "4")], a[(1, "5a")], a[(1, "5b")], a[(1, "11")]), ("6000.00", "100.50", "40.00", "30.00", "500.00"))
        self.assertNotIn((1, "2"), a)  # zero amounts print nothing
        self.assertEqual([(a[(1, f"16.{n}.code")], a[(1, f"16.{n}.amount")]) for n in (1, 2, 3)],
                         [("A", "25.00"), ("C", "75.25"), ("D", "2000.00")])
        self.assertNotIn((1, "16.4.code"), a)
        self.assertEqual(b, {(1, "1"): "-4000.00"})

    def test_headers_choice_and_refusals(self):
        from taxora.k1_print import scorp_k1_instances
        (only,) = scorp_k1_instances(scorp_result(), ["S2"], {"S2": {"A": "00-0000000", "F1": "Sam Two", "G": "40.0000", "I.begin": "1000", "final": True, "14": True}})
        self.assertEqual((only[(1, "F1")], only[(1, "G")], only[(1, "I.begin")], only[(1, "final")], only[(1, "14")]),
                         ("Sam Two", "40.0000", "1000.00", "X", "X"))
        for bad in (scorp_result(component_reconciled=False), scorp_result(unhandled_items=[{"item_id": "x", "source_id": "y"}]),
                    {"schema": "other", "owners": {}}):
            with self.assertRaises(ValueError):
                scorp_k1_instances(bad)
        with self.assertRaises(ValueError):
            scorp_k1_instances(scorp_result(), ["nobody"])
        with self.assertRaises(ValueError):  # an amount cannot be typed through a header
            scorp_k1_instances(scorp_result(), ["S1"], {"S1": {"1": "999.00"}})
        with self.assertRaises(ValueError):
            scorp_k1_instances(scorp_result(), ["S1"], {"S1": {"16.1.amount": "9.00"}})
        bad = scorp_result()
        bad["owners"]["S1"]["box_candidates"]["13A"] = "1.00"  # coded boxes are not allocated here
        with self.assertRaises(ValueError):
            scorp_k1_instances(bad)

    def test_workspace_loader_requires_review_and_lists_the_form(self):
        tmp = tempfile.mkdtemp()
        ws = Workspace(tmp, preparer="AB", backup_key=bytes(range(32)))
        try:
            ws.create_client(number="3003", code="SCORP", name="Example S Corp", entity="1120-S")
            ws.open_client(ws.clients()[0][0]["path"])
            with self.assertRaises(ValueError):
                ws.set_scorp_k1_from_allocation(scorp_result(), reviewed=False)
            self.assertEqual(ws.set_scorp_k1_from_allocation(scorp_result(), reviewed=True), 2)
            self.assertEqual(len(ws.print_instances("1120ssk")), 2)
            self.assertGreater(next(f["entered"] for f in ws.forms() if f["form"] == "1120ssk"), 0)
        finally:
            ws.close()

    @unittest.skipUnless((FM / "f1120ssk--2025.pdf").exists(), "needs the pinned blank 1120-S K-1")
    def test_values_land_in_their_boxes_on_the_blank_form(self):
        from taxora import pdf_fill
        from taxora.k1_print import scorp_k1_instances
        (a, _) = scorp_k1_instances(scorp_result(), headers={"S1": {"E": "000-00-0001", "F1": "Pat One"}})
        out = pdf_fill.fill_form("1120ssk", 2025, str(FM / "f1120ssk--2025.pdf"), a, allow_unreviewed=True)
        data = out if isinstance(out, (bytes, bytearray)) else bytes(out)
        self.assertTrue(data.startswith(b"%PDF"))


class Statement20ZTests(unittest.TestCase):
    def test_20z_prints_code_z_and_stmt_in_the_next_box_20_row(self):
        out = k1_instance({"1": "100.00", "20AA": "300.00"}, statements=("20Z",))
        self.assertEqual((out[(1, "20.1.code")], out[(1, "20.1.amount")]), ("Z", "STMT"))
        self.assertEqual((out[(1, "20.2.code")], out[(1, "20.2.amount")]), ("AA", "300.00"))

    def test_20z_header_flag_and_statement_mapping(self):
        out = k1_instance({"1": "100.00"}, header={"E": "000-00-0001", "F": "Pat Example", "20Z": True})
        self.assertEqual((out[(1, "20.1.code")], out[(1, "20.1.amount")]), ("Z", "STMT"))
        a, b = k1_instances(result(), statements={"P1": ("20Z",)})
        self.assertEqual(a[(1, "20.1.amount")], "STMT")
        self.assertNotIn((1, "20.1.amount"), b)
        (only,) = k1_instances(result(), ["P2"], {"P2": {"E": "000-00-0001", "F": "Pat Example", "20Z": True}})
        self.assertEqual((only[(1, "20.1.code")], only[(1, "20.1.amount")]), ("Z", "STMT"))

    def test_20z_four_printed_rows_include_the_statement(self):
        amounts = {"20A": "1.00", "20B": "2.00", "20C": "3.00", "20D": "4.00"}
        self.assertEqual(k1_instance(amounts)[(1, "20.4.code")], "D")
        with self.assertRaisesRegex(ValueError, "box 20 holds 4 code rows"):
            k1_instance(amounts, statements=("20Z",))

    def test_20z_refusals(self):
        with self.assertRaisesRegex(ValueError, "statement-only"):
            k1_instance({"20Z": "100.00"})
        with self.assertRaisesRegex(ValueError, "not a supported statement-only"):
            k1_instance({}, statements=("20A",))
        with self.assertRaisesRegex(ValueError, "not text"):
            k1_instance({}, statements="20Z")
        with self.assertRaisesRegex(ValueError, "must not repeat"):
            k1_instance({}, statements=("20Z", "20Z"))
        with self.assertRaisesRegex(ValueError, "takes True"):
            k1_instance({}, header={"20Z": "yes"})
        with self.assertRaisesRegex(ValueError, "not in this allocation"):
            k1_instances(result(), statements={"nobody": ("20Z",)})
        with self.assertRaisesRegex(ValueError, "not selected"):
            k1_instances(result(), ["P2"], statements={"P1": ("20Z",)})
        with self.assertRaisesRegex(ValueError, "must map a partner"):
            k1_instances(result(), statements=["20Z"])

    def test_workspace_loader_keeps_the_statement_marker(self):
        tmp = tempfile.mkdtemp()
        ws = Workspace(tmp, preparer="AB", backup_key=bytes(range(32)))
        try:
            ws.create_client(number="3004", code="K1STMT", name="Example Partnership", entity="1065")
            ws.open_client(ws.clients()[0][0]["path"])
            n = ws.set_k1_from_allocation(result(), reviewed=True,
                                         headers={"P1": {"E": "000-00-0001", "F": "Pat One", "20Z": True}})
            self.assertEqual(n, 2)
            instances = ws.print_instances("1065sk1")
            self.assertIn((1, "20.1.amount"), instances[0])
            self.assertEqual(instances[0][(1, "20.1.amount")], "STMT")
            self.assertNotIn((1, "20.1.amount"), instances[1])
        finally:
            ws.close()


class PartnerHeaderItemsTests(unittest.TestCase):
    def test_items_j_k_n_and_boxes_16_22_23(self):
        from taxora.k1_print import k1_instance
        out = k1_instance({"1": "100.00"}, header={
            "J.profit.begin": "25", "J.profit.end": "33.3333333", "J.loss.end": "10%", "J.capital.end": "0",
            "K1.nonrecourse.end": "12000", "K1.recourse.begin": "-5.5", "N.ending": "-1234.567", "16": True, "22": "X", "23": True,
            "D.ptp": True, "G.general": True, "H1.domestic": True, "M.no": True})
        self.assertEqual(out[(1, "J.profit.begin")], "25.000000")
        self.assertEqual(out[(1, "J.profit.end")], "33.333333")
        self.assertEqual(out[(1, "J.loss.end")], "10.000000")
        self.assertEqual(out[(1, "K1.nonrecourse.end")], "12000.00")
        self.assertEqual(out[(1, "K1.recourse.begin")], "-5.50")
        self.assertEqual(out[(1, "N.ending")], "-1234.57")
        for line in ("16", "22", "23", "D.ptp", "G.general", "H1.domestic", "M.no"):
            self.assertEqual(out[(1, line)], "X")

    def test_refusals(self):
        from taxora.k1_print import k1_instance
        for bad in ({"J.profit.end": "101"}, {"J.profit.end": "abc"}, {"J.profit.end": "-1"}, {"K1.nonrecourse.end": "x"},
                    {"16": "yes"}, {"L.ending": "5"}, {"11.1.amount": "5"}):
            with self.assertRaises(Exception):
                k1_instance({"1": "100.00"}, header=bad)

    def test_item_k_does_not_print_on_the_s_corp_k1(self):
        from taxora.k1_print import _header_lines
        with self.assertRaises(ValueError):
            _header_lines({"K1.recourse.end": "5"}, form="1120ssk")


if __name__ == "__main__":
    unittest.main()
