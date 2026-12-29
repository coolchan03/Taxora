"""Philadelphia entry screens added with the 2025 Net Profits Tax and BIRT returns on the official city forms.

ROWS: (state code, printed form name, module after "state_", function). UNVERIFIED: none (pinned official 2025 forms).
The BIRT schedule helper functions (Schedules A-E and SC) and the NPT worksheets are API functions; these two screens
enter the return page amounts.
"""
ROWS = (
    ("PA", "Philadelphia NPT", "pa_phila_business", "compute_phila_npt"),
    ("PA", "Philadelphia BIRT", "pa_phila_business", "compute_phila_birt"),
)
UNVERIFIED = frozenset()
