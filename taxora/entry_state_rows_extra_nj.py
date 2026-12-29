"""New Jersey entry screens for the 2025 partnership returns and missing schedules.

ROWS: (state code, printed form name, module after "state_", function). UNVERIFIED: none (official pinned 2025 sources).
"""
ROWS = (
    ("NJ", "NJ-1065", "nj_1065", "compute_nj_1065"),
    ("NJ", "Schedule NJK-1", "nj_1065", "compute_njk1"),
    ("NJ", "NJ-CBT-1065", "nj_1065", "compute_cbt1065"),
    ("NJ", "Schedule NJ-BUS-1", "nj_schedules", "compute_nj_bus1"),
    ("NJ", "Schedule NJ-BUS-2", "nj_schedules", "compute_nj_bus2"),
    ("NJ", "Schedule NJ-COJ", "nj_schedules", "compute_nj_coj"),
    ("NJ", "Schedule NJ-DOP", "nj_schedules", "compute_nj_dop"),
    ("NJ", "Schedule NJ-HCC", "nj_schedules", "compute_nj_hcc"),
    ("NJ", "NJ-2210", "nj_schedules", "compute_nj_2210"),
)
UNVERIFIED = frozenset()
