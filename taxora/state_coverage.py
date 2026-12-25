"""Coverage status of every state and DC jurisdiction (audit BUG-013).

The audit found that an unsupported state workpaper can look more complete than it is. This
module gives each jurisdiction one plain status row:

- status ``not_supported``: no reviewed, year-specific package exists. Entry forms and print
  maps may exist from earlier work, but the jurisdiction is off and unreviewed.
- status ``partial_unreviewed``: a partial package exists (Louisiana 2025 today). It is still
  switched off by default and no line rules have had a second-person review.
- status ``unsupported``: kept for compatibility with taxora.state_registry values.

No row is ever filing-ready. Printing a state map stamps every page "not for filing".
"""
from taxora.release_scope import states_active
from taxora.state_registry import NO_INDIVIDUAL_INCOME_TAX_2025, STATE_CODES, jurisdiction_status

NOTE = ("No state return is filing-ready. State workpapers are switched off by default and no line rules have had "
        "a second-person review. Entry screens and print maps do not make a state return supported.")
NOT_REVIEWED = "Switched off; no line rules reviewed by a second person"
PARTIAL_UNREVIEWED = "Partial workpaper; not reviewed by a second person"


def coverage(year: int = 2025) -> dict:
    """One status row per state and DC, from the registry, entry screens and print maps."""
    from taxora import entry_states, print_states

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
        partial = info.get("status") == "partial"
        rows.append({
            "code": code,
            "status": "partial_unreviewed" if partial else "not_supported",
            "active": bool(info.get("active")),
            "unverified_sources": code in getattr(entry_states, "UNVERIFIED", frozenset()),
            "entry_forms": slot["count"],
            "printing_forms": slot["printing"],
            "resident_return_built": slot["count"] > 0 and partial,
            "individual_income_tax_note": info.get("individual_income_tax_note") or (
                NO_INDIVIDUAL_INCOME_TAX_2025.get(code, "") if year == 2025 else ""),
            "label": PARTIAL_UNREVIEWED if partial else NOT_REVIEWED,
            "filing_ready": False,
        })
    return {"year": year, "states_active": bool(states_active()), "filing_ready": False, "note": NOTE, "states": rows}
