"""Coverage status of every state and DC jurisdiction (audit BUG-013).

The audit found that an unsupported state workpaper can look more complete than it is. This
module gives each jurisdiction one plain status row:

- status ``not_supported``: no 2025 workpaper package exists (NV, NH, SD, WY today). Entry
  forms and print maps may not exist; the jurisdiction is not active.
- status ``partial_unreviewed``: the older, narrower partial package (Louisiana 2025 today).
- status ``built_unreviewed``: a 2025 workpaper package exists and is an active review copy
  when states are on (the default). No preparer sign-off is recorded for it.

No row is ever filing-ready. Printing a state map stamps every page "not for filing".
"""
from taxora.release_scope import states_active
from taxora.state_registry import NO_INDIVIDUAL_INCOME_TAX_2025, STATE_CODES, jurisdiction_status

NOTE = ("No state return is filing-ready. State workpapers are active review copies by default and no preparer "
        "sign-off is recorded for any state package. Entry screens and print maps do not make a state return "
        "filing-ready.")
NOTE_2026 = ("No 2026 state package is built: no official 2026 state form, instruction or rule package is "
             "pinned, and the 2025 state workpapers are not reused for 2026. No 2026 state return is "
             "filing-ready; 2026 is not filing-ready. Entry screens and print maps do not make a state return "
             "filing-ready.")
NOTE_2024 = ("No 2024 state package is built except the partial Pennsylvania PA-40 and Schedule SP workpaper "
             "from pinned official 2024 pa.gov sources; the other jurisdictions have no official 2024 state "
             "form, instruction or rule package pinned, and the 2025 state workpapers are not reused for 2024. "
             "No 2024 state return is filing-ready; 2024 is not filing-ready. Entry screens and print maps do "
             "not make a state return filing-ready.")
BUILT_UNREVIEWED = "Built 2025 workpaper; not signed off by a preparer; not filing-ready"
PARTIAL_UNREVIEWED = "Partial workpaper; not signed off by a preparer; not filing-ready"
NOT_SUPPORTED = "No 2025 state workpaper package built; not filing-ready"
NOT_SUPPORTED_2026 = "No 2026 state package built (blocked source); not filing-ready"
NOT_SUPPORTED_2024 = "No 2024 state package built (blocked source); not filing-ready"


def coverage(year: int = 2025) -> dict:
    """One status row per state and DC, from the registry, entry screens and print maps."""
    from taxora import entry_states, print_states

    if year in (2024, 2026):
        rows = []
        for code in STATE_CODES:
            info = jurisdiction_status(code, year)
            if year == 2024 and info.get("engine_built"):
                rows.append({
                    "code": code,
                    "status": "partial_unreviewed",
                    "active": bool(info.get("active")),
                    "blocked_source": False,
                    "unverified_sources": False,
                    "entry_forms": 0,
                    "printing_forms": 0,
                    "resident_return_built": True,
                    "individual_income_tax_note": info.get("individual_income_tax_note", ""),
                    "reason": info["reason"],
                    "unblock": list(info["unblock"]),
                    "label": "Partial 2024 workpaper; not signed off by a preparer; not filing-ready",
                    "filing_ready": False,
                })
                continue
            rows.append({
                "code": code,
                "status": "not_supported",
                "active": False,
                "blocked_source": True,
                "unverified_sources": False,
                "entry_forms": 0,
                "printing_forms": 0,
                "resident_return_built": False,
                "individual_income_tax_note": info.get("individual_income_tax_note", ""),
                "reason": info["reason"],
                "unblock": list(info["unblock"]),
                "label": NOT_SUPPORTED_2024 if year == 2024 else NOT_SUPPORTED_2026,
                "filing_ready": False,
            })
        return {"year": year, "states_active": bool(states_active()), "filing_ready": False,
                "note": NOTE_2024 if year == 2024 else NOTE_2026, "states": rows}

    forms = {}
    for key, form in entry_states.FORMS.items():
        slot = forms.setdefault(form.code, {"count": 0, "printing": 0})
        slot["count"] += 1
        try:
            if print_states.printable(key) is not None:
                slot["printing"] += 1
        except Exception:      # a missing or unreadable map means no printing for that form
            pass

    rows = []
    for code in STATE_CODES:
        info = jurisdiction_status(code, year)
        slot = forms.get(code, {"count": 0, "printing": 0})
        raw_status = info.get("status")
        if raw_status == "partial":
            status, label = "partial_unreviewed", PARTIAL_UNREVIEWED
        elif raw_status == "built":
            status, label = "built_unreviewed", BUILT_UNREVIEWED
        else:
            status, label = "not_supported", NOT_SUPPORTED
        rows.append({
            "code": code,
            "status": status,
            "active": bool(info.get("active")),
            "unverified_sources": code in getattr(entry_states, "UNVERIFIED", frozenset()),
            "entry_forms": slot["count"],
            "printing_forms": slot["printing"],
            "resident_return_built": slot["count"] > 0 and raw_status in ("built", "partial"),
            "individual_income_tax_note": info.get("individual_income_tax_note") or (
                NO_INDIVIDUAL_INCOME_TAX_2025.get(code, "") if year == 2025 else ""),
            "label": label,
            "filing_ready": False,
        })
    return {"year": year, "states_active": bool(states_active()), "filing_ready": False, "note": NOTE, "states": rows}
