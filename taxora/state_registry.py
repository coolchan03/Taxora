"""Nationwide state and DC registry. Every jurisdiction starts unsupported.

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


# Item 85 draft: year-aware status for the pinned states. Packages named here are the modules that
# hold the reviewed arithmetic; they are not return producers.
PINNED_2025 = {
    "TX": ("taxora/state_tx_franchise.py", "franchise report, single entity (05-914 2025)"),
    "MS": ("taxora/state_ms_80105_2025.py, taxora/state_ms_corporate.py", "individual 80-105 and corporate 83-100 (2025)"),
    "LA": ("taxora/state_la.py, taxora/state_la_schedules.py",
           "IT-540 lines 7-11 and settlement; Schedule C other-state credit from reviewed R-10606 rows; CIT-620 Schedule H"),
}
PARTIAL_2026 = {"LA": ("taxora/state_la.py", "2026 IT-540 bounded; Louisiana 2026 individual rules not pinned")}


def jurisdiction_status(code: str, year=None) -> dict:
    if code not in STATE_CODES:
        raise StateRegistryError(f"Unknown jurisdiction code {code!r}.")
    base = {
        "code": code,
        "status": "unsupported",
        "priority": code in PRIORITY,
        "reason": "No reviewed, year-specific rule package exists for this jurisdiction; no return is produced.",
    }
    if year is None:
        return base
    if year == 2025 and code in PINNED_2025:
        module, scope = PINNED_2025[code]
        return {**base, "status": "partial", "year": 2025, "package": module, "scope": scope,
                "reason": "Reviewed 2025 arithmetic only; no return is produced and print is not supported."}
    if year == 2026 and code in PARTIAL_2026:
        module, scope = PARTIAL_2026[code]
        return {**base, "status": "partial_2026", "year": 2026, "package": module, "scope": scope,
                "reason": "Bounded 2026 status only; no return is produced."}
    return {**base, "year": year}
