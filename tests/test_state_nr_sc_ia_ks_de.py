"""Hand-worked checks for the 2025 nonresident and part-year forms already in the tree.

Numbers come from the pinned 2025 forms and instructions in data/<state>-2025-sources-sha256.json:
South Carolina Schedule NR (Rev. 4/2/25) and its instructions, Iowa IA 126 (41-126a/b) with the IA 1040
expanded instructions, Kansas Schedule S Parts A and B (2025 booklet), and Delaware Form PIT-NON with its
2025 instructions and TY25 tax table. The print maps are SC-NR, IA-126, DE-NON, KS-SA and KS-SB.
"""
import hashlib
import io
import json
import os
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import entry_states, print_states
from taxora import state_ia_schedules as ia
from taxora.reference_files import reference_path
from taxora.state_de_schedules import compute_pit_non
from taxora.state_ia_1040 import compute_ia1040
from taxora.state_ks_k40 import compute_k40
from taxora.state_ks_schedules import compute_schedule_s_a, compute_schedule_s_b
from taxora.state_sc_schedule_nr import compute_sc1040_nr

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": ""})


def keys(function, **lines):
    """Short names (line_1a) for the long keyword names on the screen."""
    import inspect
    names = list(inspect.signature(function).parameters)
    out = {}
    for k, v in lines.items():
        found = [n for n in names if n == k or n.startswith(k + "_")]
        out[found[0] if found else k] = v
    return function(reviewed=True, **out)


def worked_sc_nr():
    """Single nonresident: federal wages 60,000 and alimony paid 1,000; South Carolina wages 30,000; deductions 14,600."""
    return compute_sc1040_nr(
        filing_status="single", residency="nonresident", federal={"1": "60000", "25": "1000"},
        south_carolina={"1": "30000"}, deductions="14600", reviewed=True)


def worked_ia_126():
    """Single nonresident: federal total income 60,000; wages 20,000 and unemployment 2,000 from Iowa."""
    return compute_ia1040(
        filing_status="single", residency="nonresident", federal_total_income="60000", federal_agi="59000",
        federal_taxable_income="46350", deduction_1d="12650", iowa_income={"1": "20000", "10": "2000"},
        all_adjustments={"18": "1000"}, iowa_adjustments={"18": "500"}, reviewed=True)


def worked_de_nonresident():
    """Single nonresident: federal wages 80,000, Delaware wages 40,000, one exemption, 2,100 withheld, 30 applied to 2026."""
    return keys(compute_pit_non, filing_status="1", line_1a="80000", line_1b="40000", exemptions=1,
                line_49="2100", line_58="30")


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with OFF:
            for call in (
                lambda: worked_sc_nr(),
                lambda: worked_ia_126(),
                lambda: keys(compute_schedule_s_a, line_a1="1"),
                lambda: keys(compute_pit_non, filing_status="1", line_1a="1"),
                lambda: ia.ia126("Iowa", iowa_income={"1": "1"}, all_adjustments={}, iowa_adjustments={}, one={"13": D(0)},
                                 total_income=D("1000"), tax=D("10"), credits=D(0), tax_after_credits=D("10"), lump_sum=D(0)),
                lambda: entry_states.compute("DE PIT-NON", {"filing_status": "1", "reviewed": "1"}),
                lambda: entry_states.compute("KS Schedule S Part A", {"reviewed": "1"}),
            ):
                with self.subTest(call=call), self.assertRaisesRegex(ValueError, "not active"):
                    call()


class SouthCarolinaScheduleNrTests(unittest.TestCase):
    def test_nonresident_worksheet_and_sc1040_line_5(self):
        with ON:
            r = worked_sc_nr()
        s = r["schedule_nr"]
        # Column B: wages 30,000 of 60,000 = half; alimony paid is shared by the income ratio: 1,000 x 0.5 = 500.
        # 31A = 60,000 - 1,000 = 59,000; 31B = 30,000 - 500 = 29,500; 29,500 / 59,000 = 0.50 -> line 45 = 50%.
        # Line 47 = 14,600 x 0.50 = 7,300; line 48 = 29,500 - 7,300 = 22,200 = SC1040 line 5.
        expected = {"16a": 60000, "16b": 30000, "25b": 500, "30a": 1000, "30b": 500, "31a": 59000, "31b": 29500,
                    "42": 0, "43": 0, "44": 29500, "45": 50, "46": 14600, "47": 7300, "48": 22200}
        self.assertEqual({k: s.get(k) for k in expected}, {k: D(v) for k, v in expected.items()})
        self.assertEqual(r["line5"], 22200)

    def test_refusals(self):
        base = dict(filing_status="single", residency="nonresident", federal={"1": "60000", "25": "1000"},
                    south_carolina={"1": "30000"}, deductions="14600", reviewed=True)
        for kw, words in (
            (dict(reviewed=False), "reviewed"),
            (dict(residency="x"), "residency"),
            (dict(dependents=1, dependents_under_6=1), "part of the year"),
            (dict(other_states=[dict(state="NC")]), "nonresident cannot"),
            (dict(south_carolina={"4": "5"}), "no typed line 4"),
            (dict(south_carolina={"1": "30000", "14": "5"}), "no typed line 14"),
            (dict(south_carolina={"24": "5"}), "more than the federal"),
            (dict(consumer_protection="400"), "line 40"),
        ):
            with self.subTest(words), self.assertRaisesRegex(ValueError, words):
                compute_sc1040_nr(**{**base, **kw})


class IowaIA126Tests(unittest.TestCase):
    def test_nonresident_credit(self):
        with ON:
            r = worked_ia_126()
        n = r["ia126"]
        # Tax 3.8% x 46,350 = 1,761; credit 40; balance 1,721. Iowa income 22,000; adjustments 500 of 1,000.
        # 27 = 21,500; 28 = 60,000 - 1,000 = 59,000; 29 = 36.4407%; 30 = 63.5593%; 34 = 1,721 x 63.5593% = 1,094.
        expected = {"13": 22000, "14": 60000, "15": 0, "16": 60000, "26a": 1000, "26b": 500, "27": 21500,
                    "28": 59000, "29": D("36.4407"), "30": D("63.5593"), "31": 1761, "32": 40, "33": 1721, "34": 1094}
        self.assertEqual({k: n.get(k) for k in expected}, expected)
        self.assertEqual((r["12"], r["13"], r["14"]), (1721, 1094, 627))

    def test_line_15_removes_the_federal_nol(self):
        # Schedule 1 line 13 includes the line 10 addition (500); IA 126 line 15 takes that federal NOL out again.
        with ON:
            n = ia.ia126("Iowa", iowa_income={"1": "1000"}, all_adjustments={}, iowa_adjustments={},
                         one={"13": D("500"), "10a": D("500")}, total_income=D("50000"), tax=D("1900"), credits=D(0),
                         tax_after_credits=D("1900"), lump_sum=D(0))
        self.assertEqual((n["15"], n["16"]), (0, 50000))

    def test_one_thousand_dollar_threshold_and_lump_sum(self):
        base = dict(iowa_income={"1": "500"}, all_adjustments={}, iowa_adjustments={}, one={"13": D(0)},
                    total_income=D("20000"), tax=D("760"), credits=D(0), tax_after_credits=D("760"), lump_sum=D(0))
        with ON:
            below = ia.ia126("Iowa", **base)
            self.assertEqual((below["27"], below["28"], below["29"], below["30"], below["34"]), (500, 20000, D("2.5"), 100, 760))
            # Married separate filers combine Iowa income for the $1,000 threshold: 500 + 600 = 1,100.
            combined = ia.ia126("Iowa", **base, spouse_iowa="600")
            self.assertEqual((combined["30"], combined["34"]), (D("97.5"), 741))
            # 500 + 400 = 900 stays under the threshold.
            under = ia.ia126("Iowa", **base, spouse_iowa="400")
            self.assertEqual((under["30"], under["34"]), (100, 760))
            # Lump-sum tax takes the case out of the exempt rule.
            lump = ia.ia126("Iowa", **{**base, "lump_sum": D("5")})
            self.assertEqual((lump["30"], lump["34"]), (D("97.5"), 741))

    def test_refusals(self):
        base = dict(filing_status="single", federal_agi="50000", federal_taxable_income="38000", reviewed=True)
        for kw, words in (
            (dict(federal_total_income="", residency="nonresident", iowa_income={"1": "5000"}), "line 1a"),
            (dict(federal_total_income="60000", iowa_income={"1": "5000"}), "nonresidents and part-year"),
            (dict(federal_total_income="60000", residency="nonresident", iowa_income={"1": "5000"},
                  other_states={"1": {"a": "100"}}), "cannot claim"),
            (dict(federal_total_income="60000", residency="nonresident", iowa_income={"13": "1"}), "no line 13"),
            (dict(federal_total_income="60000", residency="nonresident", iowa_income=["1"]), "income by line"),
        ):
            with self.subTest(words), self.assertRaisesRegex(ValueError, words):
                compute_ia1040(**{**base, **kw})


class KansasScheduleSTests(unittest.TestCase):
    def test_part_a(self):
        with ON:
            r = keys(compute_schedule_s_a, line_a1="120", line_a2="80", line_a10="1500", line_a21="25")
        # Additions 200; subtractions 1,525; net modification 200 - 1,525 = -1,325.
        self.assertEqual((r["a9"], r["a26"], r["a27"]), (200, 1525, -1325))

    def test_part_b_and_k40_percentage(self):
        with ON:
            r = keys(compute_schedule_s_b, line_b1k="10000", line_b2k="2000", line_b13k="500", line_b20="-300",
                     line_b22="30000", line_b1f="12000", line_b2f="2500")
            # Kansas income 12,000 - 500 = 11,500; plus -300 = 11,200; 11,200 / 30,000 = 37.3333%.
            self.assertEqual((r["b12"], r["b18"], r["b19"], r["b21"], r["b23"]),
                             (12000, 500, 11500, 11200, D("37.3333")))
            capped = keys(compute_schedule_s_b, line_b1k="9", line_b22="5")
            self.assertEqual(capped["b23"], 100)
            loss = keys(compute_schedule_s_b, line_b1k="100", line_b20="-20000", line_b22="1000")
            self.assertEqual(loss["b23"], 0)
            mixed = keys(compute_schedule_s_b, line_b1k="500", line_b6k="-200", line_b22="1000")
            self.assertEqual((mixed["b12"], mixed["b23"]), (300, D("30.0000")))
            base = dict(filing_status="single", federal_agi="50000", reviewed=True)
            full, part = compute_k40(**base), compute_k40(**base, part_year_or_nonresident=True, schedule_s_percentage_line_b23="37.3333")
            self.assertEqual((full["8"], part["9"], part["10"], part["12"]), (1990, D("37.3333"), 743, 743))

    def test_refusals(self):
        with ON:
            for kw, words in (
                (dict(line_b1k="9"), "B22"),
                (dict(line_b1k="9", line_b22="0"), "B22"),
                (dict(line_b1k="9", line_b22="-5"), "B22"),
            ):
                with self.subTest(words), self.assertRaisesRegex(ValueError, words):
                    keys(compute_schedule_s_b, **kw)


class DelawarePitNonTests(unittest.TestCase):
    def test_nonresident_refund_with_carryover(self):
        with ON:
            r = worked_de_nonresident()
        # 80,000 - 3,250 = 76,750; 2,943.50 + 16,750 x 6.6% = 4,049; 40,000 / 80,000 = 0.5000.
        # Tax 4,049 x 0.5 = 2,024.5 -> 2,025; personal credit 110 x 1 x 0.5 = 55; balance 1,970.
        # Payments 2,100 -> overpayment 130; 30 carried to 2026 -> refund 100.
        self.assertEqual({k: r[k] for k in ("30a", "30b", "42", "43x", "43", "decimal", "44a", "47", "48", "54", "55", "56", "58", "60", "61")},
                         {"30a": 40000, "30b": 80000, "42": 76750, "43x": 4049, "43": 2025, "decimal": D("0.5000"),
                          "44a": 55, "47": 55, "48": 1970, "54": 2100, "55": 0, "56": 130, "58": 30, "60": 0, "61": 100})

    def test_joint_itemized_with_senior_credits(self):
        with ON:
            r = keys(compute_pit_non, filing_status="2", line_1a="50000", line_1b="50000", itemize=True, line_31="9000",
                     line_36="1000", age_60_boxes=2, exemptions=4)
        # Itemized 9,000 - 1,000 = 8,000; taxable 50,000 - 8,000 = 42,000; tax table row 42,000-42,050 = 1,946.
        # Proration decimal 1.0000; 44a = 4 x $110 = 440; 44b = 2 x $110 = 220; balance 1,946 - 660 = 1,286.
        self.assertEqual({k: r[k] for k in ("37", "39", "40", "41", "42", "43x", "43", "44a", "44b", "47", "48")},
                         {"37": 8000, "39": 8000, "40": 0, "41": 8000, "42": 42000, "43x": 1946, "43": 1946,
                          "44a": 440, "44b": 220, "47": 660, "48": 1286})

    def test_line_45_is_part_year_only(self):
        with ON:
            with self.assertRaisesRegex(ValueError, "part-year"):
                keys(compute_pit_non, filing_status="1", line_1a="50000", line_1b="5000", exemptions=1, line_45="100")
            r = keys(compute_pit_non, filing_status="1", line_1a="50000", line_1b="5000", exemptions=1, line_45="100", part_year=True)
        # Tax on 46,750 = 2,210; 5,000 / 50,000 = 0.1000; 43 = 221; 44a = 11; 47 = 11 + 100 = 111; balance 110.
        self.assertEqual((r["43"], r["44a"], r["45"], r["47"], r["48"]), (221, 11, 100, 111, 110))
        with ON, self.assertRaisesRegex(ValueError, "part-year"):
            entry_states.compute("DE PIT-NON", {"filing_status": "1", "line_1a_federal_wages": "50000", "line_1b_delaware_wages": "5000",
                                                 "exemptions": "1", "line_45_other_state_tax_credit": "100", "reviewed": "1"})
        with ON:
            screen = entry_states.compute("DE PIT-NON", {"filing_status": "1", "line_1a_federal_wages": "50000", "line_1b_delaware_wages": "5000",
                                                          "exemptions": "1", "line_45_other_state_tax_credit": "100", "part_year": "1", "reviewed": "1"})
        self.assertEqual((screen["45"], screen["47"]), (100, 111))

    def test_refusals(self):
        with ON:
            for kw, words in (
                (dict(filing_status="4"), "status must be"),
                (dict(claimed_as_dependent=True, exemptions=1), "no personal credit"),
                (dict(itemize=True, age_65_or_blind_boxes=1), "not allowed with itemized"),
                (dict(line_29a="2001"), "line 29"),
                (dict(line_58="1"), "line 58"),
            ):
                with self.subTest(words), self.assertRaisesRegex(ValueError, words):
                    keys(compute_pit_non, **{"filing_status": "1", **kw})


class ScreenTests(unittest.TestCase):
    def test_screens_exist_and_compute(self):
        with ON:
            self.assertTrue(entry_states.fields("SC SC1040 with Schedule NR"))
            self.assertTrue(entry_states.fields("IA IA 1040"))
            self.assertIn("part_year", [f.name for f in entry_states.fields("DE PIT-NON")])
            sc = entry_states.compute("SC SC1040 with Schedule NR", {
                "filing_status": "single", "residency": "nonresident", "federal.1": "60000", "federal.25": "1000",
                "south_carolina.1": "30000", "deductions": "14600", "reviewed": "1"})
            ks = entry_states.compute("KS Schedule S Part A", {
                "line_a1_state_and_municipal_bond_interest": "120", "line_a2_kpers_contributions": "80",
                "line_a10_social_security": "1500", "line_a21_able_contributions": "25", "reviewed": "1"})
            de = entry_states.compute("DE PIT-NON", {
                "filing_status": "1", "line_1a_federal_wages": "80000", "line_1b_delaware_wages": "40000",
                "exemptions": "1", "line_49_withholding": "2100", "line_58_applied_to_2026": "30", "reviewed": "1"})
        self.assertEqual((sc["line5"], sc["schedule_nr"]["45"], sc["schedule_nr"]["48"]), (22200, 50, 22200))
        self.assertEqual((ks["a9"], ks["a26"], ks["a27"]), (200, 1525, -1325))
        self.assertEqual((de["43"], de["61"]), (2025, 100))


class PrintTests(unittest.TestCase):
    MAPS = {
        "SC-NR": ("SC SC1040 with Schedule NR", "SchNR_2025.pdf", 81, "sc"),
        "IA-126": ("IA IA 1040", "m4385.pdf", 44, "ia"),
        "DE-NON": ("DE PIT-NON", "pit-non.pdf", 104, "de"),
        "KS-SA": ("KS Schedule S Part A", "schs25.pdf", 27, "ks"),
        "KS-SB": ("KS Schedule S Part B", "schs25.pdf", 39, "ks"),
    }

    def test_maps_match_pins_and_boxes_are_unique(self):
        for key, (form, filename, count, state) in self.MAPS.items():
            with self.subTest(key):
                data = json.loads((ROOT / "data" / "state_print_maps" / f"{key}-2025.json").read_text(encoding="utf-8"))
                pins = json.loads((ROOT / "data" / f"{state}-2025-sources-sha256.json").read_text(encoding="utf-8"))
                self.assertEqual((data["form"], data["file"]), (form, filename))
                self.assertIn(data["sha256"], {row["sha256"] for row in pins["files"]})
                self.assertEqual(len(data["lines"]), count)
                self.assertEqual(len({json.dumps(box) for box in data["lines"].values()}), count)
                self.assertIn(form, entry_states.FORMS)
                pdf = reference_path("state-local", f"US-{state.upper()}", "2025", filename)
                if pdf.exists():
                    self.assertEqual(hashlib.sha256(pdf.read_bytes()).hexdigest(), data["sha256"])

    def test_rendered_de_nonresident(self):
        pdf = reference_path("state-local", "US-DE", "2025", "pit-non.pdf")
        if not pdf.exists():
            self.skipTest("official Delaware PDFs are not in this checkout (references/ is gitignored)")
        with ON:
            out, printed = print_states.fill("DE PIT-NON", pdf, worked_de_nonresident())
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(out)).pages)
        self.assertIn("TAXORA REVIEW COPY", text)
        self.assertEqual(printed, sorted(printed))
        for value in ("4049", "2025", "1970", "0.5000"):
            self.assertIn(value, text)

    def test_rendered_sc_schedule_nr(self):
        folder = reference_path("state-local", "US-SC", "2025")
        if not (folder / "SchNR_2025.pdf").exists():
            self.skipTest("official South Carolina PDFs are not in this checkout (references/ is gitignored)")
        with ON:
            out, printed, missing = print_states.fill_set("SC SC1040 with Schedule NR", folder.glob("*.pdf"), worked_sc_nr())
        reader = PdfReader(io.BytesIO(out))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        self.assertIn("Schedule NR", printed)
        self.assertEqual(missing, [])
        self.assertIn("TAXORA REVIEW COPY", text)
        for value in ("60000", "30000", "29500", "22200", "14600"):
            self.assertIn(value, text)

    def test_rendered_ia_126(self):
        folder = reference_path("state-local", "US-IA", "2025")
        if not (folder / "m4385.pdf").exists():
            self.skipTest("official Iowa PDFs are not in this checkout (references/ is gitignored)")
        with ON:
            out, printed, missing = print_states.fill_set("IA IA 1040", folder.glob("*.pdf"), worked_ia_126())
        reader = PdfReader(io.BytesIO(out))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        self.assertIn("IA 126", printed)
        self.assertEqual(missing, [])
        self.assertIn("TAXORA REVIEW COPY", text)
        for value in ("36.4407", "63.5593", "21500", "59000", "1094"):
            self.assertIn(value, text)

    def test_rendered_kansas_schedule_s(self):
        pdf = reference_path("state-local", "US-KS", "2025", "schs25.pdf")
        if not pdf.exists():
            self.skipTest("official Kansas PDFs are not in this checkout (references/ is gitignored)")
        with ON:
            a = keys(compute_schedule_s_a, line_a1="120", line_a2="80", line_a10="1500", line_a21="25")
            b = keys(compute_schedule_s_b, line_b1k="10000", line_b2k="2000", line_b13k="500", line_b20="-300",
                     line_b22="30000", line_b1f="12000", line_b2f="2500")
            out_a, printed_a = print_states.fill("KS Schedule S Part A", pdf, a)
            out_b, printed_b = print_states.fill("KS Schedule S Part B", pdf, b)
        text_a = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(out_a)).pages)
        text_b = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(out_b)).pages)
        self.assertEqual((len(PdfReader(io.BytesIO(out_a)).pages), len(PdfReader(io.BytesIO(out_b)).pages)), (1, 1))
        self.assertIn("TAXORA REVIEW COPY", text_a)
        self.assertIn("TAXORA REVIEW COPY", text_b)
        for value in ("1500", "1525", "1325"):
            self.assertIn(value, text_a)
        for value in ("11200", "30000", "37.3333"):
            self.assertIn(value, text_b)
        self.assertIn("a27", printed_a)
        self.assertIn("b23", printed_b)


if __name__ == "__main__":
    unittest.main()
