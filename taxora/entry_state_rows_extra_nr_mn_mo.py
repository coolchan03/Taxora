"""Entry screens for the 2025 Minnesota Schedule M1NR and Missouri Form MO-NRI (part-year and nonresident).

No additional rows are needed: Schedule M1NR is the `m1nr` table on the existing "MN Form M1" screen
(`state_mn_m1.compute_m1`, together with `part_year_or_nonresident` and `minnesota_gross_income`), and MO-NRI is
already the "MO MO-NRI" row in entry_state_rows_c.py (`state_mo_schedules.compute_mo_nri`). Both screens were
verified in tests/test_state_nr_mn_mo.py; this module keeps the extra-rows hook explicit for this pair of returns.
"""
ROWS = ()
UNVERIFIED = frozenset()
