"""Form 990 Part XII (taxora/form990_part12.py)."""
import unittest

from taxora.form990_part12 import part12

B = "Separate basis"


def run(**kw):
    a = dict(line1="Accrual", method_changed=False, line2a=False, basis2a=None, line2b=True, basis2b=B,
             line2c=True, oversight_changed=False, line3a=False, line3b=None, reviewed=True)
    a.update(kw)
    return part12(**a)


class Part12Tests(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(run()["schedule_o_explanations"], ())

    def test_explanations(self):
        r = run(line1="Other", oversight_changed=True, line3a=True, line3b=False)["schedule_o_explanations"]
        self.assertEqual(len(r), 3)

    def test_refusals(self):
        for kw in (dict(line1="Modified"), dict(basis2b=None), dict(line2a=False, basis2a=B),
                   dict(line2a=False, line2b=False, basis2b=None, line2c=True),
                   dict(line3a=False, line3b=True), dict(line3a=True, line3b=None),
                   dict(method_changed=None), dict(reviewed=False)):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
