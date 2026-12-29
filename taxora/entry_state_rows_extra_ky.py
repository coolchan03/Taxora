"""Kentucky entry screens added by the official-source pass (2026-12-29).

ROWS: (state code, printed form name, module after "state_", function). UNVERIFIED: empty; every KY form
now cites official revenue.ky.gov (or Secretary of State) pinned sources.
"""
ROWS = (
    ("KY", "Schedule P", "ky_schedules", "compute_schedule_p"),
    ("KY", "Schedule J", "ky_schedules", "compute_schedule_j"),
    ("KY", "Form 2210-K", "ky_2210k", "compute_2210k"),
    ("KY", "Form 741", "ky_741", "compute_741"),
)
UNVERIFIED = frozenset()
