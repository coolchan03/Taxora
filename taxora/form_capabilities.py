"""Plain-language capability of each entry screen (audit BUG-019).

The audit found that an entry screen can look like full preparation support when it only
records and prints. Each capability below says what the screen itself does:

- ``enters_and_prints``: the screen checks the format and prints entries onto the official
  PDF; it does not calculate on the screen.
- ``calculates_standalone``: the screen has a Calculate button backed by taxora.form_calcs.
  That calculation figures the form only; it does not make the whole return complete.
- ``record_only``: a screen that only stores entries with no printed fields (none today).
- ``flows_into_return`` and ``validated``: reserved. No screen earns them until a whole
  return runs end to end from screens and passes independent review.

No capability is filing-ready. A calculated amount is not a filing-ready return.
"""
from functools import lru_cache

LEVELS = ("record_only", "enters_and_prints", "calculates_standalone", "flows_into_return", "validated")

# Screens that store entries only. Kept explicit so a future record-only screen is never implied to calculate.
RECORD_ONLY = frozenset()

LABELS = {
    "record_only": "Records entries only. Nothing is calculated or printed. Not filing-ready.",
    "enters_and_prints": "Enter and print only: this screen does not calculate. Values here are checked for format and printed; figures come from the calculation workpapers. Not filing-ready.",
    "calculates_standalone": "Has a Calculate button that figures this form only. Other lines are entered by hand, and nothing here makes the whole return filing-ready.",
    "flows_into_return": "Calculates and flows into the return.",
    "validated": "Fully reviewed and filing-ready.",
}
TAGS = {
    "record_only": "record only",
    "enters_and_prints": "entry + print only",
    "calculates_standalone": "calculate + print",
    "flows_into_return": "flows into return",
    "validated": "validated",
}


@lru_cache(maxsize=None)
def _calcs() -> frozenset:
    from taxora import form_calcs
    return frozenset(form_calcs.CALCS)


@lru_cache(maxsize=None)
def _screens() -> frozenset:
    from taxora import form_screens
    return frozenset(form_screens.available_forms())


def capability(form: str) -> dict:
    """What the entry screen for `form` can do, in plain words. Never filing-ready."""
    forms = _screens()
    if form not in forms:
        return {"form": form, "level": "unknown", "tag": "not an entry screen", "calculates": False,
                "filing_ready": False, "label": "This form has no entry screen in this version. It is never shown as calculated or validated."}
    if form in _calcs():
        level = "calculates_standalone"
    elif form in RECORD_ONLY:
        level = "record_only"
    else:
        level = "enters_and_prints"
    return {"form": form, "level": level, "tag": TAGS[level], "calculates": level == "calculates_standalone",
            "filing_ready": False, "label": LABELS[level]}


def all_capabilities() -> dict:
    """Capability of every entry screen, keyed by form."""
    return {form: capability(form) for form in sorted(_screens())}
