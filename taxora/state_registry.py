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


def jurisdiction_status(code: str) -> dict:
    if code not in STATE_CODES:
        raise StateRegistryError(f"Unknown jurisdiction code {code!r}.")
    return {
        "code": code,
        "status": "unsupported",
        "priority": code in PRIORITY,
        "reason": "No reviewed, year-specific rule package exists for this jurisdiction; no return is produced.",
    }
