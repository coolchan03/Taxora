"""State entry screens for the 2025 fiduciary returns (KS K-41, DE FID-TAX, WV IT-141, NM FID-1).

ROWS: (state code, printed form name, module after "state_", function). UNVERIFIED: none (official pinned sources).
"""
ROWS = (
    ("KS", "K-41", "ks_fiduciary", "compute_k41"),
    ("DE", "FID-TAX", "de_fiduciary", "compute_fid_tax"),
    ("WV", "IT-141", "wv_fiduciary", "compute_it141"),
    ("NM", "FID-1", "nm_fiduciary", "compute_fid1"),
)
UNVERIFIED = frozenset()
