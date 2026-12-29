"""State entry screens for the 2025 fiduciary gaps (PA-41 Schedule N/RK-1/NRK-1, MO-NRF, OK 513-NR, WI Schedule NR/2K-1).

ROWS: (state code, printed form name, module after "state_", function). UNVERIFIED: the two Wisconsin schedules
(rules read from the official revenue.wi.gov pages, but the PDFs are not pinned because the download times out).
"""
ROWS = (
    ("PA", "PA-41 Schedule N", "pa_fiduciary", "compute_schedule_n"),
    ("PA", "PA-41 Schedule RK-1", "pa_fiduciary", "compute_rk1"),
    ("PA", "PA-41 Schedule NRK-1", "pa_fiduciary", "compute_nrk1"),
    ("MO", "Form MO-NRF", "mo_fiduciary", "compute_mo_nrf"),
    ("OK", "Form 513-NR", "ok_fiduciary", "compute_513_nr"),
    ("WI", "Form 2 Schedule NR", "wi_form2", "compute_wi_schedule_nr"),
    ("WI", "Form 2 Schedule 2K-1", "wi_form2", "compute_wi_2k1"),
)
UNVERIFIED = frozenset({"WI Form 2 Schedule NR", "WI Form 2 Schedule 2K-1"})
