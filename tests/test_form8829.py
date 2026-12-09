"""Form 8829 (2025) Parts I-IV against OpenTaxSolver 2025's Form 8829 example 1 and the printed
form structure. Expected values are OpenTaxSolver's printed numbers; no OpenTaxSolver files
are copied. Line 8 is OpenTaxSolver's Schedule C line 29 (2028.03)."""
import unittest

from taxora.form8829 import form8829, Form8829Error

EXAMPLE_1 = {"1": "400", "2": "2650", "5": "8760", "8": "2028.03",
             "9a": "10", "10a": "20", "11a": "30", "16a": "40", "17a": "50", "18a": "60",
             "19a": "70", "20a": "80", "21a": "90", "22a": "100",
             "9b": "200", "10b": "210", "11b": "220", "16b": "230", "17b": "240", "18b": "250",
             "19b": "260", "20b": "270", "21b": "280", "22b": "290",
             "25": "1000", "29": "17", "37": "250000", "38": "75000", "41": "2.651"}


class OpenTaxSolverForm8829Example1(unittest.TestCase):
    def test_example_1_lines_match(self):
        r = form8829(EXAMPLE_1)
        expected = {"3": "15.09", "7": "15.09", "12a": "60.00", "12b": "630.00", "13": "95.09",
                    "14": "155.09", "15": "1872.94", "23a": "490.00", "23b": "1820.00",
                    "24": "274.72", "26": "1764.72", "27": "1764.72", "28": "108.22",
                    "30": "700.26", "32": "717.26", "33": "108.22", "34": "2028.03",
                    "36": "2028.03", "40": "26415.09", "42": "700.26", "43": "0.00",
                    "44": "609.05"}
        for line, value in expected.items():
            self.assertEqual(r[line], value, line)


class Form8829Refusals(unittest.TestCase):
    def test_area_larger_than_home_refused(self):
        with self.assertRaises(Form8829Error) as ctx:
            form8829({"1": "3000", "2": "2650", "8": "0"})
        self.assertEqual(ctx.exception.diagnostic.form, "Form 8829")
        self.assertEqual(ctx.exception.diagnostic.line, "workpaper")

    def test_unknown_line_refused(self):
        with self.assertRaises(Form8829Error):
            form8829({"1": "1", "2": "2", "99": "1"})

    def test_percentage_with_too_many_decimals_refused(self):
        with self.assertRaises(Form8829Error):
            form8829({"1": "1", "2": "2", "41": "2.65123"})


if __name__ == "__main__":
    unittest.main()
