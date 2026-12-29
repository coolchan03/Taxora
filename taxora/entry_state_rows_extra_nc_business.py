"""North Carolina entry screens added with the 2025 D-403 partnership and D-407 fiduciary returns.

ROWS: (state code, printed form name, module after "state_", function). UNVERIFIED: none (both use pinned
official 2025 NCDOR PDFs).
"""
ROWS = (
    ("NC", "D-403", "nc_partnership", "compute_d403"),
    ("NC", "D-407", "nc_fiduciary", "compute_d407"),
)
UNVERIFIED = frozenset()
