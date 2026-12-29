"""New York City business tax entry screens (2026-12-29).

ROWS: (state code, printed form name, module after "state_", function). UNVERIFIED: empty; the forms cite
official nyc.gov 2025 PDFs pinned in data/ny-2025-sources-sha256.json.
"""
ROWS = (
    ("NY", "NYC-202S", "ny_business", "compute_nyc_202s"),
    ("NY", "NYC-202", "ny_business", "compute_nyc_202"),
    ("NY", "NYC-204", "ny_business", "compute_nyc_204"),
    ("NY", "NYC-2", "ny_business", "compute_nyc_2"),
    ("NY", "NYC-2S", "ny_business", "compute_nyc_2s"),
)
UNVERIFIED = frozenset()
