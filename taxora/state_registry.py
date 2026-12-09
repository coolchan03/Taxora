"""Nationwide state and DC registry with explicit year-aware package status.

No state form is supported until a reviewed, year-specific rule package exists. The
registry never falls back to another state or year. Unknown codes are refused.
"""

class StateRegistryError(ValueError):
    pass

STATE_CODES = (
    "AL","AK","AZ","AR","CA","CO","CT","DE","FL","GA","HI","ID","IL","IN","IA","KS","KY","LA",
    "ME","MD","MA","MI","MN","MS","MO","MT","NE","NV","NH","NJ","NM","NY","NC","ND","OH","OK",
    "OR","PA","RI","SC","SD","TN","TX","UT","VT","VA","WA","WV","WI","WY","DC",
)
PRIORITY = ("TX", "MS", "LA")  # MASTER_PLAN.md: prioritize TX/MS/LA, then nationwide.
PINNED_2025 = {
    "TX": ("Texas Franchise Tax Information and Instructions, report year 2025",),
    "MS": ("Mississippi CIT Instructions 83-100, tax year 2025",),
    "LA": ("Louisiana IT-540 and CIT-620 instructions/forms, tax year 2025",),
}
PINNED_2026 = {
    "LA": ("Louisiana 2026 IT-540ES rate", "Louisiana corporate income tax rate and franchise-tax repeal",),
}


def jurisdiction_status(code: str, *, year=None) -> dict:
    if code not in STATE_CODES:
        raise StateRegistryError(f"Unknown jurisdiction code {code!r}.")
    if year == 2025 and code in PINNED_2025:
        return {
            "code": code,
            "year": year,
            "status": "pinned_2025",
            "priority": code in PRIORITY,
            "sources": PINNED_2025[code],
        }
    if year == 2026 and code in PINNED_2026:
        return {
            "code": code,
            "year": year,
            "status": "partial_2026",
            "priority": code in PRIORITY,
            "sources": PINNED_2026[code],
            "scope": "bounded rate/tax slices only; no complete annual return package",
        }
    return {
        "code": code,
        "year": year,
        "status": "unsupported",
        "priority": code in PRIORITY,
        "reason": "No reviewed, year-specific rule package exists for this jurisdiction; no return is produced.",
    }
