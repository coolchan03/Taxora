"""State entry screens for the 2025 fiduciary nonresident schedules.

ROWS: (state code, printed form name, module after "state_", function). UNVERIFIED: none (official pinned
sources). The KS K-41 Parts II-IV, WV Schedule NR and NM FID-B/FID-CR/FID-D schedules are pages or schedules
of existing forms and plug into their existing screens through the resident function parameters (part2,
part3, part4, schedule_nr, nm_percentage), so only the separate Delaware FID-BEN form gets its own row.
"""
ROWS = (
    ("DE", "FID-BEN", "de_fid_ben", "compute_fid_ben"),
)
UNVERIFIED = frozenset()
