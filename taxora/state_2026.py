"""Honest tax year 2026 state status layer.

No 2026 state or DC return package exists in this repository, and no official 2026
state form, instruction or rule source is pinned. Checked references/state-local on
2026-12-29: there is no 2026 state return package folder or pin file. A few files with
"2026" in the filename sit in 2025 folders (city or prior-year documents); none is a
pinned 2026 state return source.

Every 2026 jurisdiction is therefore blocked_source: inactive, not filing-ready, and
never silently calculated from the 2025 package. Use require_state_2026() for the
refusal and unblock steps, and status_rows_2026() for the machine-readable table.
"""
from __future__ import annotations

from taxora.state_registry import (
    NO_INDIVIDUAL_INCOME_TAX_2025,
    PRIORITY,
    STATE_CODES,
    StateRegistryError,
)

YEAR = 2026

UNBLOCK = (
    "Download the official 2026 state return form and instructions for this jurisdiction.",
    "Verify the documents and add their SHA-256 hashes to a pinned 2026 state source manifest.",
    "Implement the 2026 state rules from the pinned 2026 sources; do not reuse 2025 amounts.",
    "Add hand-checked 2026 tests and entry screens, then remove the blocked status.",
)


def _has_2025_package(code: str) -> bool:
    """True when a 2025 workpaper package exists; imported lazily to avoid an import cycle."""
    from taxora import state_registry
    return code in state_registry._PACKAGE_MODULES or code == "LA"


def jurisdiction_status_2026(code: str) -> dict:
    """Status row for one jurisdiction in tax year 2026. Unknown codes are refused."""
    if code not in STATE_CODES:
        raise StateRegistryError(f"Unknown jurisdiction code {code!r}.")
    note = NO_INDIVIDUAL_INCOME_TAX_2025.get(code)
    reason = (
        f"No 2026 {code} state return package is built: no official 2026 state form or "
        "instruction source is pinned for 2026. The 2025 package is not reused for 2026."
    )
    info = {
        "code": code,
        "year": YEAR,
        "status": "blocked_source",
        "active": False,
        "priority": code in PRIORITY,
        "has_2025_package": _has_2025_package(code),
        "filing_ready": False,
        "can_file": False,
        "can_efile": False,
        "source_year": None,
        "rules_tax_year": None,
        "blocker": "official 2026 state source not pinned",
        "reason": reason,
        "unblock": list(UNBLOCK),
    }
    if note:
        info["individual_income_tax_note"] = note
    return info


def require_state_2026(code: str) -> None:
    """Always refuse a 2026 state package request, naming the blocker and unblock steps."""
    info = jurisdiction_status_2026(code)
    steps = "; ".join(f"{index}) {step.rstrip('.')}" for index, step in enumerate(info["unblock"], 1))
    raise StateRegistryError(
        f"{code} tax year 2026 state return is blocked_source ({info['blocker']}): {info['reason']} "
        f"Unblock steps: {steps}."
    )


def status_rows_2026() -> list[dict]:
    """One 2026 status row per state and DC, in STATE_CODES order."""
    return [jurisdiction_status_2026(code) for code in STATE_CODES]
