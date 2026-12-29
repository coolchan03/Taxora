"""State entry screens added with the 2025 local and business forms (MO Schedule PTE-BD, MO St. Louis E-1CR,
NM Form PTE).

ROWS: (state code, printed form name, module after "state_", function). UNVERIFIED: none (all use pinned
official 2025 PDFs). The Texas Form 05-169 and New Mexico Form CIT-1 screens already exist in the main rows.
"""
ROWS = (
    ("MO", "Schedule PTE-BD", "mo_pte_bd", "compute_pte_bd"),
    ("MO", "St. Louis E-1CR", "mo_e1cr", "compute_st_louis_e1cr"),
    ("NM", "Form PTE", "nm_pte", "compute"),
    ("PA", "Philadelphia SIT", "pa_philadelphia", "compute_philadelphia_sit"),
    ("PA", "Philadelphia Earnings", "pa_philadelphia", "compute_philadelphia_earnings"),
)
UNVERIFIED = frozenset()
