"""State entry screens for the 2025 fiduciary returns (IN IT-41, AZ 141AZ, CO DR 0105, OR OR-41).

ROWS: (state code, printed form name, module after "state_", function). UNVERIFIED: none (official pinned sources).
"""
ROWS = (
    ("IN", "IT-41", "in_fiduciary", "compute_it41"),
    ("AZ", "Form 141AZ", "az_fiduciary", "compute_141az"),
    ("CO", "DR 0105", "co_fiduciary", "compute_dr0105"),
    ("OR", "Form OR-41", "or_fiduciary", "compute_or41"),
)
UNVERIFIED = frozenset()
