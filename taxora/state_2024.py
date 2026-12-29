"""Honest tax year 2024 state status layer.

Pennsylvania has a partial 2024 workpaper: the official 2024 PA-40 form,
instruction booklet and PA Schedule SP are pinned in
``data/pa-2024-sources-sha256.json`` and ``taxora/state_pa_2024.py`` builds
PA-40 line arithmetic and Schedule SP from those 2024 sources only. It has no
2024 entry screen or official-form printing, keeps other schedules and credits
entered, and is never filing-ready.

The other 50 jurisdictions and DC remain blocked_source: no official 2024 state
form, instruction or rule source is pinned for them, and the 2025 packages are
never reused for 2024. Use require_state_2024() for the refusal or activation
check and status_rows_2024() for the machine-readable table.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from taxora.release_scope import states_active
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

_PA_UNBLOCK = (
    "Add a 2024 entry screen and Calculate wiring for the Pennsylvania PA-40 and Schedule SP workpaper.",
    "Add official-form printing from the pinned 2024 PA-40 and Schedule SP PDFs.",
    "Build the remaining 2024 Pennsylvania schedules and credits from pinned official 2024 sources.",
    "Obtain a preparer second review and keep the no-filing-readiness claim.",
)
_PA_MANIFEST = Path(__file__).resolve().parent.parent / "data" / "pa-2024-sources-sha256.json"
_PA_REQUIRED = ("2024_pa-40.pdf", "2024_pa-40in.pdf", "2024_pa-40sp.pdf")
_PA_SCOPE = ("2024 Pennsylvania PA-40 resident, part-year resident and nonresident line arithmetic and "
             "Schedule SP; no entry screen, no printing, remaining schedules and credits entered by the reviewer")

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


def _pa_2024_pinned() -> list[str]:
    """Required official 2024 PA PDF pins that are present with an official URL and SHA-256."""
    if not _PA_MANIFEST.is_file():
        return []
    try:
        data = json.loads(_PA_MANIFEST.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    records = data.get("files", []) if isinstance(data, dict) else []
    by_name = {item.get("file"): item for item in records if isinstance(item, dict)}
    present = []
    for name in _PA_REQUIRED:
        record = by_name.get(name)
        if not isinstance(record, dict):
            continue
        if not str(record.get("url", "")).startswith("https://www.pa.gov/"):
            continue
        if not re.fullmatch(r"[0-9a-f]{64}", str(record.get("sha256", ""))):
            continue
        present.append(name)
    return present if len(present) == len(_PA_REQUIRED) else []


def _pa_2024_status(pinned: list[str]) -> dict:
    active = bool(states_active())
    if active:
        note = ("2024 Pennsylvania PA-40 and Schedule SP workpapers are active review copies. "
                "No 2024 state return is filing-ready and no preparer sign-off is recorded.")
    else:
        note = ("State returns are switched off. Remove TAXORA_STATES or set TAXORA_STATES=1 "
                "to turn the state workpapers on.")
    return {
        "code": "PA",
        "year": YEAR,
        "status": "partial",
        "active": active,
        "priority": "PA" in PRIORITY,
        "has_2025_package": _has_2025_package("PA"),
        "has_2024_package": True,
        "engine_built": True,
        "blocked_source": False,
        "filing_ready": False,
        "can_file": False,
        "can_efile": False,
        "source_year": 2024,
        "rules_tax_year": 2024,
        "package": "taxora/state_pa_2024.py",
        "sources": "data/pa-2024-sources-sha256.json",
        "pinned_sources": list(pinned),
        "scope": _PA_SCOPE,
        "return_complete": False,
        "blocker": None,
        "reason": ("Partial 2024 Pennsylvania workpaper only: PA-40 line arithmetic and Schedule SP "
                   "from pinned official 2024 pa.gov forms and instructions. No 2024 entry screen, "
                   "printing, remaining schedules or filing; not signed off and not filing-ready."),
        "unblock": list(_PA_UNBLOCK),
        "states_switch_on": bool(states_active()),
        "activation_note": note,
    }


def jurisdiction_status_2024(code: str) -> dict:
    """Status row for one jurisdiction in tax year 2024. Unknown codes are refused."""
    if code not in STATE_CODES:
        raise StateRegistryError(f"Unknown jurisdiction code {code!r}.")
    if code == "PA":
        pinned = _pa_2024_pinned()
        if pinned:
            return _pa_2024_status(pinned)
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
        "has_2024_package": False,
        "engine_built": False,
        "blocked_source": True,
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
    """Allow the partial PA 2024 workpaper when states are active; refuse every other 2024 request."""
    if code not in STATE_CODES:
        raise StateRegistryError(f"Unknown jurisdiction code {code!r}.")
    info = jurisdiction_status_2024(code)
    if info.get("engine_built"):
        if not info["active"]:
            raise StateRegistryError(
                "PA 2024 state workpaper is not active. State returns are switched off; "
                "remove TAXORA_STATES or set TAXORA_STATES=1 to turn the state workpapers on."
            )
        return
    steps = "; ".join(f"{index}) {step.rstrip('.')}" for index, step in enumerate(info["unblock"], 1))
    raise StateRegistryError(
        f"{code} tax year 2024 state return is blocked_source ({info['blocker']}): {info['reason']} "
        f"Unblock steps: {steps}."
    )


def status_rows_2024() -> list[dict]:
    """One 2024 status row per state and DC, in STATE_CODES order."""
    return [jurisdiction_status_2024(code) for code in STATE_CODES]
