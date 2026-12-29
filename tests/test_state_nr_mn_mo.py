"""Minnesota Schedule M1NR and Missouri Form MO-NRI (2025 part-year and nonresident returns).

Expected figures are worked by hand from the pinned 2025 official forms and instructions:
  references/state-local/US-MN/2025/m1nr-25.pdf (Schedule M1NR lines 1-30 and its line instructions) and m1-25.pdf
  (Form M1 lines 12, 13, 13a, 13b);
  references/state-local/US-MO/2025/mo-nri.pdf (Parts B and C) and MO-1040 Instructions_2025.pdf (lines 31-33).
"""
import inspect
import io
import os
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import entry_states, print_states
from taxora.state_mn_m1 import compute_m1
from taxora.state_mn_schedules import schedule_m1nr
from taxora.state_mo_1040 import compute_mo1040
from taxora.state_mo_schedules import compute_mo_nri

D = Decimal
ROOT = Path(__file__).resolve().parent.parent
MN_DIR = ROOT / "references/state-local/US-MN/2025"
MN_PDFS = all((MN_DIR / name).exists() for name in ("m1-25.pdf", "m1nr-25.pdf"))
MO_PDF = ROOT / "references/state-local/US-MO/2025/mo-nri.pdf"
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": "0"})

# Part-year resident: total (column A) and Minnesota (column B) amounts from the Schedule M1NR lines.
M1NR_AMOUNTS = {
    "1": {"a": "50000", "b": "20000"}, "2": {"a": "1000", "b": "400"}, "3": {"a": "2000", "b": "800"},
    "4": {"a": "3000", "b": "1200"}, "9": {"a": "300", "b": "120"}, "13": {"a": "200", "b": "80"},
    "16": {"a": "100", "b": "40"}, "17": {"a": "900", "b": "360"}, "19": {"a": "700", "b": "280"},
    "21": {"a": "50", "b": "20"}, "22": {"a": "150", "b": "60"}, "24": {"a": "400", "b": "160"},
    "25": {"a": "600", "b": "0"},
}


def mo_nri(**lines):
    """Call compute_mo_nri with short line names (a1, q1, 2y, ...)."""
    params = list(inspect.signature(compute_mo_nri).parameters)
    kw = {}
    for line, value in lines.items():
        found = [n for n in params if n == "line_" + line or n.startswith("line_" + line + "_")]
        if len(found) != 1:
            raise AssertionError(f"no single MO-NRI field for line {line}: {found}")
        kw[found[0]] = value
    return compute_mo_nri(reviewed=True, **kw)


class MinnesotaM1NR(unittest.TestCase):
    def test_part_year_schedule_lines(self):
        # 15A = 50000+1000+2000+3000+300+200 = 56500; 15B = 20000+400+800+1200+120+80 = 22600.
        # 27A = 100+900+700+50+150+400+600 = 2900; 27B = 40+360+280+20+60+160 = 920.
        # 28 = 22600-920 = 21680; 29 = 56500-2900 = 53600; 30 = 21680/53600 = 0.4044776 -> 0.40448.
        s = schedule_m1nr(M1NR_AMOUNTS, minnesota_gross_income="20000")
        self.assertEqual([s[k] for k in ("15_A", "15_B", "27_A", "27_B", "28", "29")], [D(56500), D(22600), D(2900), D(920), D(21680), D(53600)])
        self.assertEqual(s["30"], D("0.40448"))
        self.assertEqual(s["ratio_full"], D("0.40448"))
        self.assertEqual((s["25_A"], "25_B" in s), (D(600), False))

    def test_part_year_form_m1(self):
        # Form M1: 50000 - 14950 = 35050 taxable; tax 1742.495 + 2480 x 6.8% = 1911.135 -> 1911.
        # M1NR line 31 = 1911; line 32 = 1911 x 0.40448 = 772.96 -> 773 (Form M1 line 13).
        r = compute_m1(filing_status="single", federal_agi="50000", part_year_or_nonresident=True,
                       minnesota_gross_income="20000", m1nr=M1NR_AMOUNTS, withholding="1500", reviewed=True)
        nr = r["schedule_m1nr"]
        self.assertEqual([r[k] for k in ("10", "12", "13", "13a", "13b", "24")], [D(1911), D(1911), D(773), D(21680), D(53600), D(727)])
        self.assertEqual([nr[k] for k in ("30", "31", "32")], [D("0.40448"), D(1911), D(773)])
        self.assertEqual([p.get("title") for p in print_states.needed("MN Form M1", r)], [None, "Schedule M1NR"])

    def test_full_year_nonresident(self):
        # Wages 60000 total and 20000 Minnesota-source; 45050 taxable -> tax 2591; 20000/60000 = 0.33333; 2591 x .33333 = 863.66 -> 864.
        r = compute_m1(filing_status="single", federal_agi="60000", part_year_or_nonresident=True, full_year_nonresident=True,
                       minnesota_gross_income="20000", m1nr={"1": {"a": "60000", "b": "20000"}}, reviewed=True)
        self.assertEqual([r[k] for k in ("9", "10", "13", "13a", "13b")], [D(45050), D(2591), D(864), D(20000), D(60000)])
        self.assertEqual([r["schedule_m1nr"][k] for k in ("28", "29", "30", "32")], [D(20000), D(60000), D("0.33333"), D(864)])
        # No Minnesota-source income: below the $14,950 minimum -> line 28 zero, line 30 zero, no Minnesota tax.
        z = compute_m1(filing_status="single", federal_agi="60000", part_year_or_nonresident=True, full_year_nonresident=True,
                       minnesota_gross_income="0", m1nr={"1": {"a": "60000", "b": "0"}}, reviewed=True)
        self.assertEqual([z["schedule_m1nr"][k] for k in ("15_A", "15_B", "28", "29", "30")], [D(60000), D(0), D(0), D(60000), D(0)])
        self.assertEqual(z["13"], D(0))

    def test_below_minimum(self):
        # Instructions: if Minnesota gross income is below $14,950, line 28 is 0 and line 29 is line 15A less line 27A
        # (line 15A when lines 16-26 are skipped). 20000-14950 = 5050; tax 270.175 -> 270, but line 13 is 0.
        a = compute_m1(filing_status="single", federal_agi="20000", part_year_or_nonresident=True, minnesota_gross_income="10000",
                       m1nr={"1": {"a": "20000", "b": "10000"}}, withholding="500", reviewed=True)
        self.assertEqual([a[k] for k in ("10", "13", "13a", "13b", "24")], [D(270), D(0), D(0), D(20000), D(500)])
        self.assertEqual([a["schedule_m1nr"][k] for k in ("28", "29", "30")], [D(0), D(20000), D(0)])
        # Credit-only completion: lines 1-27 done. 27A = 500+300 = 800; 27B = 250+300 = 550; 15A = 20000; 15B = 10000.
        # line 29 = 20000-800 = 19200; ratio for the credit worksheet = (10000-550)/19200 = 0.4921875 -> 0.49219.
        b = compute_m1(filing_status="single", federal_agi="20000", part_year_or_nonresident=True, minnesota_gross_income="10000",
                       m1nr={"1": {"a": "20000", "b": "10000"}, "16": {"a": "500", "b": "250"}, "20": {"a": "300", "b": "300"}},
                       withholding="500", reviewed=True)
        self.assertEqual([b["schedule_m1nr"][k] for k in ("27_A", "27_B", "28", "29", "30")],
                         [D(800), D(550), D(0), D(19200), D(0)])
        self.assertEqual([b["13"], b["13a"], b["13b"]], [D(0), D(0), D(19200)])
        direct = schedule_m1nr({"1": {"a": "20000", "b": "10000"}, "16": {"a": "500", "b": "250"}, "20": {"a": "300", "b": "300"}},
                               minnesota_gross_income="10000")
        self.assertEqual(direct["ratio_full"], D("0.49219"))

    def test_ratio_edges_and_threshold(self):
        # $14,950 or more is not below the minimum; $14,949 is.
        at = schedule_m1nr({"1": {"a": "14950", "b": "14950"}}, minnesota_gross_income="14950")
        below = schedule_m1nr({"1": {"a": "14950", "b": "14950"}}, minnesota_gross_income="14949")
        self.assertEqual([at[k] for k in ("28", "29", "30")], [D(14950), D(14950), D(1)])
        self.assertEqual([below[k] for k in ("28", "29", "30")], [D(0), D(14950), D(0)])
        # Line 28 more than line 29: 1.0 (column B above column A in the example).
        cap = schedule_m1nr({"1": {"a": "10000", "b": "12000"}}, minnesota_gross_income="14950")
        self.assertEqual([cap[k] for k in ("28", "29", "30")], [D(12000), D(10000), D(1)])
        # Line 28 zero with line 29 negative: ratio is 0 (instructions: if line 28 is zero, enter 0).
        zero = schedule_m1nr({"1": {"a": "1000", "b": "0"}, "16": {"a": "1500", "b": "0"}}, minnesota_gross_income="20000")
        self.assertEqual([zero[k] for k in ("28", "29", "30")], [D(0), D(-500), D(0)])
        loss = schedule_m1nr({"4": {"a": "-3000", "b": "-1200"}}, minnesota_gross_income="15000")
        self.assertEqual([loss[k] for k in ("15_A", "15_B", "28", "29", "30")], [D(-3000), D(-1200), D(0), D(-3000), D(0)])
        # Five decimal places, rounded half up: 1/3 = 0.33333; 2/3 = 0.66667.
        self.assertEqual(schedule_m1nr({"1": {"a": "30000", "b": "10000"}}, minnesota_gross_income="15000")["30"], D("0.33333"))
        self.assertEqual(schedule_m1nr({"1": {"a": "30000", "b": "20000"}}, minnesota_gross_income="15000")["30"], D("0.66667"))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "has no entry line 26"):
            schedule_m1nr({"26": {"a": "1", "b": "0"}}, minnesota_gross_income="0")
        with self.assertRaisesRegex(ValueError, "has no entry line 23"):
            schedule_m1nr({"23": {"a": "1", "b": "0"}}, minnesota_gross_income="0")
        with self.assertRaisesRegex(ValueError, "line 20 is the same in both columns"):
            schedule_m1nr({"1": {"a": "100", "b": "50"}, "20": {"a": "10", "b": "5"}}, minnesota_gross_income="15000")
        with self.assertRaisesRegex(ValueError, "line 25 is column A only"):
            schedule_m1nr({"1": {"a": "100", "b": "50"}, "25": {"a": "0", "b": "10"}}, minnesota_gross_income="15000")
        with self.assertRaisesRegex(ValueError, "line 16A cannot be negative"):
            schedule_m1nr({"16": {"a": "-5", "b": "0"}}, minnesota_gross_income="15000")
        base = dict(filing_status="single", federal_agi="50000", reviewed=True)
        with self.assertRaisesRegex(ValueError, "needs the Minnesota gross income"):
            compute_m1(**base, part_year_or_nonresident=True, m1nr={"1": {"a": "1", "b": "1"}})
        with self.assertRaisesRegex(ValueError, "for part-year residents and nonresidents only"):
            compute_m1(**base, m1nr={"1": {"a": "1", "b": "1"}}, minnesota_gross_income="15000")
        with self.assertRaisesRegex(ValueError, "line 20 is zero in both columns for a full-year nonresident"):
            compute_m1(filing_status="single", federal_agi="60000", reviewed=True, part_year_or_nonresident=True,
                       full_year_nonresident=True, minnesota_gross_income="20000",
                       m1nr={"1": {"a": "60000", "b": "20000"}, "20": {"a": "100", "b": "100"}})
        with OFF:
            with self.assertRaisesRegex(ValueError, "not active"):
                schedule_m1nr({"1": {"a": "1", "b": "1"}}, minnesota_gross_income="15000")
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_m1(**base, part_year_or_nonresident=True, minnesota_gross_income="15000", m1nr={"1": {"a": "1", "b": "1"}})

    def test_m1nr_print_map(self):
        maps = [p for p in print_states.parts("MN Form M1") if p.get("section") == "schedule_m1nr"]
        self.assertEqual(len(maps), 1)
        part = maps[0]
        self.assertEqual((part["file"], part["title"], part.get("keep")), ("m1nr-25.pdf", "Schedule M1NR", [1, 2]))
        # Column amounts carry a letter suffix; result keys are lower-cased by print_states.line_values.
        for line in ("1_a", "1_b", "15_a", "15_b", "16_a", "20_a", "20_b", "25_a", "27_a", "27_b", "28", "29", "30", "31", "32"):
            self.assertIn(line, part["lines"])
        self.assertEqual(len(part["lines"]), 54)
        for line in ("25_b", "23_a", "23_b", "26_a", "26_b"):
            self.assertNotIn(line, part["lines"])
        self.assertTrue(all(box[0] in (1, 2) for box in part["lines"].values()))

    @unittest.skipUnless(MN_PDFS, "pinned Minnesota PDFs are not present in references/")
    def test_m1nr_printed_on_official_form(self):
        r = compute_m1(filing_status="single", federal_agi="50000", part_year_or_nonresident=True,
                       minnesota_gross_income="20000", m1nr=M1NR_AMOUNTS, withholding="1500", reviewed=True)
        with ON:
            out, printed, missing = print_states.fill_set("MN Form M1", sorted(MN_DIR.glob("*.pdf")), r)
        self.assertEqual(missing, [])
        self.assertEqual(len(printed["Schedule M1NR"]), 54)
        for line in ("1_a", "1_b", "15_a", "15_b", "25_a", "30", "31", "32"):
            self.assertIn(line, printed["Schedule M1NR"])
        reader = PdfReader(io.BytesIO(out))
        self.assertEqual(len(reader.pages), 4)             # Form M1 pages 1-2, then Schedule M1NR pages 1-2
        self.assertIn("TAXORA REVIEW COPY", reader.pages[0].extract_text())
        text = reader.pages[2].extract_text() + "\n" + reader.pages[3].extract_text()
        for value in ("50000", "20000", "56500", "22600", "600", "2900", "920", "21680", "53600", "0.40448", "1911", "773"):
            self.assertIn(value, text)
        with OFF:
            with self.assertRaisesRegex(ValueError, "not active"):
                print_states.fill_set("MN Form M1", sorted(MN_DIR.glob("*.pdf")), r)

    def test_entry_screen_computes_m1nr(self):
        fields = {f.name: f for f in entry_states.fields("MN Form M1")}
        self.assertIn("m1nr", fields)
        self.assertEqual((fields["m1nr"].kind, fields["m1nr"].table.shape), ("table", "grid"))
        self.assertEqual([n for n, _c in fields["m1nr"].table.lines], [str(k) for k in range(1, 15)] + ["16", "17", "18", "19", "20", "21", "22", "24", "25"])
        values = {"filing_status": "single", "federal_agi": "50000", "part_year_or_nonresident": "1",
                  "minnesota_gross_income": "20000", "withholding": "1500", "reviewed": "1"}
        for line, columns in M1NR_AMOUNTS.items():
            for column, amount in columns.items():
                values[f"m1nr.{line}.{column}"] = amount
        with ON:
            r = entry_states.compute("MN Form M1", values)
        self.assertEqual([r[k] for k in ("13", "13a", "13b", "24")], [D(773), D(21680), D(53600), D(727)])
        self.assertEqual(r["schedule_m1nr"]["30"], D("0.40448"))


class MissouriNRI(unittest.TestCase):
    def test_mo_nri_single_column(self):
        # A-O total 30200; R = 30200-500 = 29700; U = 29700+100-50 = 29750; 29750/60000 = 49.5833% -> 50%.
        r = mo_nri(a1="30000", b1="500", c1="200", f1="-2000", g1="1500", q1="500", s1="100", t1="50", **{"2y": "60000"})
        self.assertEqual([r[k] for k in ("p1", "r1", "q1", "s1", "t1", "u1", "1y", "2y")], [D(30200), D(29700), D(500), D(100), D(50), D(29750), D(29750), D(60000)])
        self.assertEqual(r["3y"], D(50))

    def test_mo_nri_two_columns(self):
        # Spouse: A-O = 20000; R = 19700; U = 19700; 19700/40000 = 49.25% -> 49%.
        r = mo_nri(a1="30000", f1="-2000", q1="500", **{"2y": "60000"}, a2="20000", q2="300", **{"2s": "40000"})
        self.assertEqual([r[k] for k in ("p1", "r1", "u1", "1y", "3y")], [D(28000), D(27500), D(27500), D(27500), D(46)])
        self.assertEqual([r[k] for k in ("p2", "r2", "q2", "u2", "1s", "2s", "3s")], [D(20000), D(19700), D(300), D(19700), D(19700), D(40000), D(49)])

    def test_percent_rounding_and_edges(self):
        # Whole percent above one half percent; exact percentage (four places) below one half percent.
        self.assertEqual(mo_nri(a1="100", **{"2y": "60000"})["3y"], D("0.1667"))
        self.assertEqual(mo_nri(a1="300", **{"2y": "60000"})["3y"], D(1))          # 0.5% is not less than 0.5%
        self.assertEqual(mo_nri(a1="299", **{"2y": "60000"})["3y"], D("0.4983"))  # 0.49833...% < 0.5%
        # Never above 100 percent.
        self.assertEqual(mo_nri(a1="60001", **{"2y": "60000"})["3y"], D(100))
        # No Missouri income: 0 percent, with or without line 2.
        self.assertEqual(mo_nri(a1="0", **{"2y": "60000"})["3y"], D(0))
        self.assertEqual(mo_nri()["3y"], D(0))
        # A loss in the Missouri column is limited to zero on line 1.
        loss = mo_nri(a1="10000", f1="-15000", **{"2y": "60000"})
        self.assertEqual([loss["u1"], loss["1y"], loss["3y"]], [D(-5000), D(0), D(0)])

    def test_mo_nri_refusals_and_switch(self):
        with self.assertRaisesRegex(ValueError, "line 2 needs the total adjusted gross income"):
            mo_nri(a1="30000")
        with OFF:
            with self.assertRaisesRegex(ValueError, "not active"):
                mo_nri(a1="30000", **{"2y": "60000"})

    def test_mo1040_part_year_and_combined(self):
        full = compute_mo1040(filing_status="single", federal_agi="60000", reviewed=True)
        self.assertEqual(full["30Y"], D(1904))             # 60000 - 15750 = 44250; 256 + (44250 - 9191) x 4.7% = 1903.77 -> 1904
        part = compute_mo1040(filing_status="single", federal_agi="60000", reviewed=True,
                              part_year_or_nonresident=True, mo_nri_percent_you="50")
        self.assertEqual([part["30Y"], part["32Y"], part["33Y"]], [D(1904), D(50), D(952)])
        # One spouse uses MO-NRI and the other the resident credit (allowed on a combined return).
        c = compute_mo1040(filing_status="mfj", federal_agi="60000", spouse_federal_agi="40000", reviewed=True,
                           part_year_or_nonresident=True, mo_nri_percent_you="46", resident_credit=("0", "300"))
        self.assertEqual([c[k] for k in ("6", "29Y", "29S", "30Y", "30S", "31S", "32Y", "33Y", "33S")],
                         [D(100000), D(41100), D(27400), D(1756), D(1112), D(300), D(46), D(808), D(812)])
        for kw, words in (({"part_year_or_nonresident": True}, "needs the MO-NRI"),
                          ({"mo_nri_percent_you": "101"}, "0 to 100 percent"),
                          ({"mo_nri_percent_you": "50", "resident_credit": ("5", "0")}, "not both")):
            with self.assertRaisesRegex(ValueError, words):
                compute_mo1040(filing_status="single", federal_agi="60000", reviewed=True, **kw)

    def test_mo_nri_print_map(self):
        part = print_states.printable("MO MO-NRI")
        self.assertEqual((part["file"], part.get("keep")), ("mo-nri.pdf", [2]))
        self.assertEqual(len(part["lines"]), 48)
        for line in ("a1", "a2", "o1", "o2", "p1", "p2", "q1", "r1", "s1", "t1", "u1", "u2", "1y", "1s", "2y", "2s", "3y", "3s"):
            self.assertIn(line, part["lines"])
        self.assertTrue(all(box[0] == 2 for box in part["lines"].values()))

    @unittest.skipUnless(MO_PDF.exists(), "pinned Missouri PDF is not present in references/")
    def test_mo_nri_printed_on_official_form(self):
        # 28000 - 500 = 27500; 27500/60000 = 45.8333% -> 46%.
        r = mo_nri(a1="30000", f1="-2000", q1="500", **{"2y": "60000"})
        with ON:
            out, printed = print_states.fill("MO MO-NRI", MO_PDF, r)
        self.assertEqual(len(printed), 48)
        reader = PdfReader(io.BytesIO(out))
        self.assertEqual(len(reader.pages), 1)             # booklet page 2 only
        text = reader.pages[0].extract_text()
        self.assertIn("TAXORA REVIEW COPY", text)
        for value in ("28000", "27500", "30000", "60000"):
            self.assertIn(value, text)
        self.assertRegex(text, r"\b46\b")
        with OFF:
            with self.assertRaisesRegex(ValueError, "not active"):
                print_states.fill("MO MO-NRI", MO_PDF, r)

    def test_entry_screens_compute_mo_nri(self):
        with ON:
            m = entry_states.compute("MO MO-NRI", {
                "line_a1_wages": "30000", "line_b1_interest": "500", "line_c1_dividends": "200",
                "line_f1_business_income": "-2000", "line_g1_capital_gain_or_loss": "1500",
                "line_q1_federal_adjustments": "500", "line_s1_missouri_additions": "100",
                "line_t1_missouri_subtractions": "50", "line_2y_total_missouri_agi": "60000", "reviewed": "1"})
            p = entry_states.compute("MO MO-1040", {
                "filing_status": "single", "federal_agi": "60000", "part_year_or_nonresident": "1",
                "mo_nri_percent_you": "50", "reviewed": "1"})
        self.assertEqual([str(m[k]) for k in ("p1", "r1", "u1", "1y", "2y", "3y")], ["30200", "29700", "29750", "29750", "60000", "50"])
        self.assertEqual([str(p[k]) for k in ("30Y", "32Y", "33Y")], ["1904", "50", "952"])
        names = [f.name for f in entry_states.fields("MO MO-NRI")]
        self.assertEqual(len(names), 39)                   # 36 Part B amounts, 2 line-2 amounts, reviewed
        self.assertIn("MO MO-NRI", entry_states.FORMS)
        self.assertIn("MN Form M1", entry_states.FORMS)
        self.assertEqual((entry_states.FORMS["MO MO-NRI"].module, entry_states.FORMS["MO MO-NRI"].function),
                         ("taxora.state_mo_schedules", "compute_mo_nri"))


if __name__ == "__main__":
    unittest.main()
