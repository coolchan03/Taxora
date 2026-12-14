"""Form 1065 page 1 header (synthetic)."""
import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.form1065_header import header, render_text


def entries(**kw):
    e = {"A": "Consulting", "B": "Services", "C": "541600", "D": "00-0000001", "E": "2020-01-15",
         "F": "250000.00", "G": [], "H": "1", "H_other": None, "partners_during_year": ["P1", "P2", "P3"],
         "J": False}
    e.update(kw)
    return e


class Header(unittest.TestCase):
    def test_header_and_preview(self):
        m = header(entries(G=["2", "4"]))
        self.assertEqual(m["items"]["I"], 3)
        text = render_text(m)
        self.assertIn("(2) [X] Final return", text)
        self.assertIn("(1) [X] Cash", text)
        self.assertIn("I  Number of Schedules K-1.", text)
        self.assertTrue(text.endswith("See instructions for more information."))

    def test_other_method(self):
        m = header(entries(H="3", H_other="Hybrid"))
        self.assertIn("(3) [X] Other (specify): Hybrid", render_text(m))

    def test_refusals(self):
        for e in (entries(C="54160"), entries(D="000000001"), entries(E="2026-01-01"), entries(G=["6"]),
                  entries(G=["1", "1"]), entries(H="3"), entries(H_other="x"), entries(partners_during_year=["P1"]),
                  entries(partners_during_year=["P1", "P1"]), entries(J=None), entries(F="-1.00")):
            with self.assertRaises(WorkpaperError):
                header(e)


if __name__ == "__main__":
    unittest.main()
