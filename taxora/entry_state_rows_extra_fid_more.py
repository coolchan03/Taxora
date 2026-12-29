"""State entry screens for the fiduciary returns added in pass 4g: Illinois IL-1041 and Minnesota Form M2.

ROWS: (state code, printed form name, module after "state_", function). UNVERIFIED: none (both use pinned
official 2025 PDFs and instructions).
"""
ROWS = (
    ("IL", "IL-1041", "il_1041", "compute_il1041"),
    ("MN", "Form M2", "mn_m2", "compute_m2"),
)
UNVERIFIED = frozenset()
