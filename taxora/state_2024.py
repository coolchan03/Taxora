"""Honest tax year 2024 state status layer.

No 2024 state or DC return package exists in this repository, and no official 2024
state form, instruction or rule source is pinned. State modules and state source
manifests are 2025-only; there is no 2024 state return package folder or pin file.
The 2025 state workpapers are never reused for 2024.

Every 2024 jurisdiction is therefore blocked_source: inactive, not filing-ready, and
never silently calculated from the 2025 package. Use require_state_2024() for the
refusal and unblock steps, and status_rows_2024() for the machine-readable table.
"""
from __future__ import annotations

from taxora.state_registry import (
    NO_INDIVIDUAL_INCOME_TAX_2025,
    PRIORITY,
    STATE_CODES,
    StateRegistryError,
)

YEAR = 2024

UNBLOCK = (
    "Download the official 2024 state return form and instructions for this jurisdiction.",
    "Verify the documents and add their SHA-256 hashes to a pinned 2024 state source manifest.",
    "Implement the 2024 state rules from the pinned 2024 sources; do not reuse 2025 amounts.",
    "Add hand-checked 2024 tests and entry screens, then remove the blocked status.",
)

# The 2025 no-income-tax notes are historical notes. New Hampshire is different for
# 2024 because the Interest and Dividends Tax repeal applies only to periods beginning
# after December 31, 2024; keep that caution instead of calling 2024 a no-tax year.
_NO_TAX_NOTES_2024 = dict(NO_INDIVIDUAL_INCOME_TAX_2025)
_NO_TAX_NOTES_2024["NH"] = (
    "No wage income tax (unverified). The Interest and Dividends Tax repeal applies to taxable "
    "periods beginning after December 31, 2024; verify any 2024 interest and dividends tax "
    "against the official 2024 New Hampshire form and instructions."
)


def _has_2025_package(code: str) -> bool:
    """True when a 2025 workpaper package exists; imported lazily to avoid an import cycle."""
    from taxora import state_registry
    return code in state_registry._PACKAGE_MODULES or code == "LA"


def jurisdiction_status_2024(code: str) -> dict:
    """Status row for one jurisdiction in tax year 2024. Unknown codes are refused."""
    if code not in STATE_CODES:
        raise StateRegistryError(f"Unknown jurisdiction code {code!r}.")
    note = _NO_TAX_NOTES_2024.get(code)
    reason = (
        f"No 2024 {code} state return package is built: no official 2024 state form or "
        "instruction source is pinned for 2024. The 2025 package is not reused for 2024."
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
        "blocker": "official 2024 state source not pinned",
        "reason": reason,
        "unblock": list(UNBLOCK),
    }
    if note:
        info["individual_income_tax_note"] = note
    return info


def require_state_2024(code: str) -> None:
    """Always refuse a 2024 state package request, naming the blocker and unblock steps."""
    info = jurisdiction_status_2024(code)
    steps = "; ".join(f"{index}) {step.rstrip('.')}" for index, step in enumerate(info["unblock"], 1))
    raise StateRegistryError(
        f"{code} tax year 2024 state return is blocked_source ({info['blocker']}): {info['reason']} "
        f"Unblock steps: {steps}."
    )


def status_rows_2024() -> list[dict]:
    """One 2024 status row per state and DC, in STATE_CODES order."""
    return [jurisdiction_status_2024(code) for code in STATE_CODES]
