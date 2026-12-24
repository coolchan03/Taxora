"""Schedule N (taxora/form990_schedule_n.py)."""
import unittest

from taxora.form990_schedule_n import schedule_n

NO = dict(a=False, b=False, c=False, d=False)


def p1(**kw):
    a = dict(line2=dict(NO), line2e=None, line3=True, line4a=True, line4b=True, line5=True, line6a=False,
             line6b=None)
    a.update(kw)
    return a


def run(**kw):
    a = dict(part4_line31=True, part4_line32=False, part1=p1(), part2=None, distributed_all_assets=True,
             part10_eoy_total_assets="0", part10_eoy_total_liabilities="0", reviewed=True)
    a.update(kw)
    return schedule_n(**a)


class NTests(unittest.TestCase):
    def test_clean_liquidation(self):
        self.assertEqual(run()["part_iii_explanations"], ())

    def test_explanations(self):
        r = run(part1=p1(line2=dict(NO, a=True), line2e=True, line3=False, line6a=True, line6b=False))
        self.assertEqual(len(r["part_iii_explanations"]), 3)

    def test_part2_only(self):
        r = run(part4_line31=False, part4_line32=True, part1=None, part2=dict(line2=dict(NO), line2e=None),
                distributed_all_assets=None)
        self.assertEqual(r["part_iii_explanations"], ())

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "Part X"):
            run(part10_eoy_total_assets="1.00")
        with self.assertRaisesRegex(ValueError, "Part X"):
            run(part10_eoy_total_liabilities="50")
        for kw in (dict(part4_line31=False), dict(part4_line32=True),
                   dict(part1=p1(line2=dict(NO, b=True))),            # 2e missing
                   dict(part1=p1(line4a=False, line4b=True)),
                   dict(part1=p1(line6a=False, line6b=True)),
                   dict(part1=p1(line5=None)), dict(reviewed=False)):
            with self.assertRaises(ValueError):
                run(**kw)
        with self.assertRaises(ValueError):
            run(part4_line31=False, part1=None, distributed_all_assets=True)


if __name__ == "__main__":
    unittest.main()
