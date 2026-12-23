"""Nationwide state and DC registry. Every jurisdiction starts unsupported.

No state form is supported until a reviewed, year-specific rule package exists. The
registry never falls back to another state or year. Unknown codes are refused.

v1.0 is federal first: state packages stay registered and importable, but they are
not active unless the owner sets TAXORA_STATES=1 (see taxora/release_scope.py).
"""
from taxora.release_scope import STATES_ENV_VAR, states_active


class StateRegistryError(ValueError):
    pass

STATE_CODES = (
    "AL","AK","AZ","AR","CA","CO","CT","DE","FL","GA","HI","ID","IL","IN","IA","KS","KY","LA",
    "ME","MD","MA","MI","MN","MS","MO","MT","NE","NV","NH","NJ","NM","NY","NC","ND","OH","OK",
    "OR","PA","RI","SC","SD","TN","TX","UT","VT","VA","WA","WV","WI","WY","DC",
)
PRIORITY = ("TX", "MS", "LA")  # MASTER_PLAN.md: prioritize TX/MS/LA, then nationwide.

_ACTIVE_ALLOWED_STATUSES = ("partial",)

# No resident individual income tax return is built for these (tax year 2025). This is a note, not a support
# status. NH: official revenue.nh.gov pages seen only as web search results on 2026-12-22 (the site answers 403);
# the others are not verified against an official source in this repository.
NO_INDIVIDUAL_INCOME_TAX_2025 = {
    "AK": "No individual income tax (unverified). The corporation net income tax is a separate workpaper.",
    "NV": "No individual income tax (unverified).",
    "NH": ("The Interest and Dividends Tax is repealed for taxable periods beginning after December 31, 2024; "
           "no tax on wages (unverified)."),
    "SD": "No individual income tax (unverified).",
    "WA": "No wage income tax (unverified). The capital gains tax is calculated separately; its return is filed only online.",
    "WY": "No individual income tax (unverified).",
}


def _activation(active_switch: bool, status: str) -> dict:
    active = bool(active_switch and status in _ACTIVE_ALLOWED_STATUSES)
    if active_switch:
        note = ("State return packages are switched on "
                f"({STATES_ENV_VAR} is set); only states with a reviewed package are active.")
    else:
        note = ("State code stays in the repository but is not active in Taxora v1.0 "
                f"(federal first). Set {STATES_ENV_VAR}=1 to activate reviewed state packages.")
    return {"active": active, "states_switch_on": bool(active_switch), "activation_note": note}


def jurisdiction_status(code: str, year: int | None = None) -> dict:
    if code not in STATE_CODES:
        raise StateRegistryError(f"Unknown jurisdiction code {code!r}.")
    if code == "LA" and year == 2025:
        info = {
            "code": code, "year": year, "status": "partial",
            "priority": True,
            "package": "taxora/state_la.py",
            "scope": ("2025 IT-540 bounded line arithmetic and reviewed R-10606 credit; "
                      "CIT-620 Schedule H corporate tax and lines 2-12 reviewed settlement"),
            "sources": ("references/state-local/US-LA/2025/IT540i-WEB-2025-Revised-7-26.pdf",
                        "references/state-local/US-LA/2025/R-10606i-1-26.pdf",
                        "references/state-local/US-LA/2025/Cit620i-2025-revised 4-10-2026 FINAL.pdf",
                        "references/state-local/US-LA/2025/Cit620WEB-BC-2025-revised 4-10-26-F FINAL.pdf"),
            "return_complete": False,
            "reason": ("Partial 2025 Louisiana workpapers only; source schedules, full return "
                       "composition, desktop review, official print, and filing are incomplete."),
        }
        info.update(_activation(states_active(), info["status"]))
        return info
    info = {
        "code": code, "year": year,
        "status": "unsupported",
        "priority": code in PRIORITY,
        "reason": "No reviewed, year-specific rule package exists for this jurisdiction; no return is produced.",
    }
    if code in NO_INDIVIDUAL_INCOME_TAX_2025 and year in (None, 2025):
        info["individual_income_tax_note"] = NO_INDIVIDUAL_INCOME_TAX_2025[code]
    info.update(_activation(states_active(), info["status"]))
    return info


def require_jurisdiction(code: str, year: int | None = None) -> dict:
    """Return the status for a state that may be used now; refuse otherwise.

    Refuses an unknown code, a state whose package is unsupported, and every state
    while the v1.0 federal-only switch (TAXORA_STATES) is off.
    """
    info = jurisdiction_status(code, year)
    if not info["active"]:
        if not states_active():
            raise StateRegistryError(
                f"{code} state return is not active. State returns are kept in the code base but are "
                f"not active in Taxora v1.0 (federal first). Set {STATES_ENV_VAR}=1 to activate "
                "reviewed state packages for testing."
            )
        raise StateRegistryError(
            f"{code} {year if year is not None else ''} has {info['status']} status: {info['reason']}".strip()
        )
    return info


def available_states(year: int | None = None) -> tuple:
    """State codes whose reviewed packages are active for this run (empty when off)."""
    if not states_active():
        return ()
    out = []
    for code in STATE_CODES:
        try:
            info = jurisdiction_status(code, year)
        except StateRegistryError:
            continue
        if info["active"]:
            out.append(code)
    return tuple(out)
