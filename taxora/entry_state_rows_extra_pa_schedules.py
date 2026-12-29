"""Pennsylvania entry screens added with the 2025 PA-40 schedules C, C-1, G-L, NRH and OC.

ROWS: (state code, printed form name, module after "state_", function). UNVERIFIED: none (all use pinned official 2025 forms).
"""
ROWS = (
    ("PA", "Schedule C", "pa_schedules", "compute_schedule_c"),
    ("PA", "Schedule C-1", "pa_schedules", "compute_schedule_c1"),
    ("PA", "Schedule G-L", "pa_schedules", "compute_schedule_gl"),
    ("PA", "Schedule NRH", "pa_schedules", "compute_schedule_nrh"),
    ("PA", "Schedule OC", "pa_schedules", "compute_schedule_oc"),
)
UNVERIFIED = frozenset()
