"""Release scope switches for Taxora v1.0.

v1.0 is tax year 2025, federal first. State return code stays in the repository
(registry, workpapers and rule packages are importable and tested), but state
returns are not active in v1.0 unless the owner turns them on for a run.

The switch is the environment variable ``TAXORA_STATES``. Only an explicit
truthy value (``1``, ``true``, ``on`` or ``yes``, in any case) turns states on.
Anything else, including an unknown value, keeps states off (fail closed).
"""
from __future__ import annotations

import os

from taxora.diagnostics import refuse

V1_TAX_YEAR = 2025
V1_FEDERAL_ONLY = True
STATES_ENV_VAR = "TAXORA_STATES"
_TRUTHY = frozenset({"1", "true", "on", "yes"})
_FALSY = frozenset({"", "0", "false", "off", "no"})


def states_active(environ=None) -> bool:
    """True only when states are explicitly switched on with TAXORA_STATES."""
    env = os.environ if environ is None else environ
    raw = env.get(STATES_ENV_VAR, "")
    text = str(raw).strip().lower()
    return text in _TRUTHY


def states_switch_state(environ=None) -> str:
    """Return 'on', 'off' or 'invalid' for the current TAXORA_STATES value."""
    env = os.environ if environ is None else environ
    raw = env.get(STATES_ENV_VAR, "")
    text = str(raw).strip().lower()
    if text in _TRUTHY:
        return "on"
    if text in _FALSY:
        return "off"
    return "invalid"


def states_inactive_message() -> str:
    """Plain explanation used by state entry points when the switch is off."""
    return (
        "State returns are built and kept in the code base, but they are not active in "
        f"Taxora v1.0 (tax year {V1_TAX_YEAR} is federal only). Set {STATES_ENV_VAR}=1 "
        "to activate reviewed state packages for testing."
    )


def require_states_active(environ=None) -> None:
    """Raise a structured refusal when state returns are not active for this run."""
    if not states_active(environ):
        switch = states_switch_state(environ)
        suffix = f" (the current {STATES_ENV_VAR} value is not recognised)" if switch == "invalid" else ""
        raise refuse("State returns", "Release switch", states_inactive_message() + suffix,
                     f"Set {STATES_ENV_VAR}=1 to activate reviewed state packages for testing, or clear it to keep federal only.")


def require_state_package(code: str) -> None:
    """Refuse a state workpaper call while state packages are not active.

    State modules call this at the start of every public entry point, so v1.0
    stays federal only unless TAXORA_STATES is set to a truthy value.
    """
    if states_active():
        return
    switch = states_switch_state()
    suffix = f" (the current {STATES_ENV_VAR} value is not recognised)" if switch == "invalid" else ""
    raise refuse("State returns", "Release switch",
                 f"{code} state workpaper is not active. " + states_inactive_message() + suffix,
                 f"Set {STATES_ENV_VAR}=1 to activate reviewed state packages for testing, or clear it to keep federal only.")


def scope_label(environ=None) -> str:
    """Short footer text for the status bar."""
    annual = f"Tax year {V1_TAX_YEAR}"
    if states_active(environ):
        return f"{annual} · Federal and states"
    return f"{annual} · Federal"


def scope_dict(environ=None) -> dict:
    """Machine-readable release scope for diagnostics and tests."""
    active = states_active(environ)
    return {
        "tax_year": V1_TAX_YEAR,
        "federal_only": not active,
        "states_active": active,
        "states_switch": STATES_ENV_VAR,
        "states_switch_state": states_switch_state(environ),
        "scope": "federal-and-states" if active else "federal",
        "label": scope_label(environ),
    }
