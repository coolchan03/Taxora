"""Form 2441 (2025) Part I, checked against the printed form and the 2025 instructions.

Synthetic inputs only. Expected values are worked by hand from the printed 2025 form and the
2025 instructions (i2441--2025.pdf), not copied from the code.
"""
import unittest

from taxora.form2441_part1 import Form2441Part1Error, part1


def row(**kw):
    base = {"name": "Care Center", "address": "1 Main St, Anytown, ST 00000",
            "identifier": "123456789", "household": "No", "paid": "1200.00"}
    base.update(kw)
    return base


class Part1Tests(unittest.TestCase):
    def test_total_of_column_e(self):
        rows = [row(paid="1200.00"), row(name="Sitter", identifier="987654321", household="Yes", paid="300.50")]
        self.assertEqual(part1(rows), "1500.50")

    def test_special_identifiers_accepted(self):
        self.assertEqual(part1([row(identifier="Tax-Exempt"), row(identifier="LAFCP", name="X")]), "2400.00")

    def test_bad_identifier_refused(self):
        with self.assertRaises(Form2441Part1Error) as ctx:
            part1([row(identifier="12345")])
        self.assertEqual(ctx.exception.diagnostic.form, "Form 2441")
        self.assertEqual(ctx.exception.diagnostic.line, "Part I")

    def test_household_yes_no_required(self):
        with self.assertRaises(Form2441Part1Error):
            part1([row(household="Maybe")])

    def test_negative_amount_refused(self):
        with self.assertRaises(Form2441Part1Error):
            part1([row(paid="-1")])

    def test_more_than_three_needs_statement(self):
        rows = [row(name=f"P{i}", identifier=f"12345678{i}") for i in range(4)]
        with self.assertRaises(Form2441Part1Error):
            part1(rows)
        self.assertEqual(part1(rows, more_than_three_statement=True), "4800.00")

    def test_no_providers_requires_none_and_no_rows(self):
        self.assertEqual(part1([], no_providers=True), "0.00")
        with self.assertRaises(Form2441Part1Error):
            part1([])
        with self.assertRaises(Form2441Part1Error):
            part1([row()], no_providers=True)

    def test_employer_paid_rule(self):
        ok = {"name": "Your employer", "address": "See W-2", "identifier": "", "household": "No",
              "paid": "0"}
        self.assertEqual(part1([ok], employer_paid=True), "0.00")
        bad = dict(ok, household="Yes")
        with self.assertRaises(Form2441Part1Error):
            part1([bad], employer_paid=True)


if __name__ == "__main__":
    unittest.main()
