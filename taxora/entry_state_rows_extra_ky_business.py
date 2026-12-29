"""Kentucky entry screens added with the 2025 Forms 720, PTE and 720U business returns.

ROWS: (state code, printed form name, module after "state_", function). UNVERIFIED: none (official pinned 2025
revenue.ky.gov PDFs and instructions).
"""
ROWS = (
    ("KY", "Form 720", "ky_720", "compute_ky_720"),
    ("KY", "Form PTE", "ky_pte", "compute_ky_pte"),
    ("KY", "Form 720U", "ky_720u", "compute_ky_720u"),
)
UNVERIFIED = frozenset()
