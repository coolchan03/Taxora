"""Release scope switches for Taxora.

Tax year 2025 includes federal and state workpapers. State packages are active
review workpapers: no state return is filing-ready and no preparer sign-off is
recorded (see docs/STATE_REVIEW.md).

The switch is the environment variable ``TAXORA_STATES``. When it is unset,
states are active. Truthy values (``1``, ``true``, ``on`` or ``yes``, in any
case) also turn states on. Falsy values (``""``, ``0``, ``false``, ``off`` or
``no``) turn states off. An unknown value keeps states off (fail closed).
"""
from __future__ import annotations

import os

from taxora.diagnostics import refuse

V1_TAX_YEAR = 2025
V1_FEDERAL_ONLY = False
STATES_ENV_VAR = "TAXORA_STATES"
_TRUTHY = frozenset({"1", "true", "on", "yes"})
_FALSY = frozenset({"", "0", "false", "off", "no"})


def _switch(environ=None) -> tuple[str, bool]:
    """(state, active) for the TAXORA_STATES value; unset means on."""
    env = os.environ if environ is None else environ
    if STATES_ENV_VAR not in env:
        return "on", True
    text = str(env.get(STATES_ENV_VAR, "")).strip().lower()
    if text in _TRUTHY:
        return "on", True
    if text in _FALSY:
        return "off", False
    return "invalid", False


def states_active(environ=None) -> bool:
    """True when states are active (TAXORA_STATES is unset or truthy)."""
    return _switch(environ)[1]


def states_switch_state(environ=None) -> str:
    """Return 'on', 'off' or 'invalid' for the current TAXORA_STATES value."""
    return _switch(environ)[0]


def states_inactive_message() -> str:
    """Plain explanation used by state entry points when the switch is off."""
    return (
        "State returns are not active for this run. The 2025 state workpapers stay in the code base; "
        f"remove {STATES_ENV_VAR} or set {STATES_ENV_VAR}=1 to turn them back on."
    )


def require_states_active(environ=None) -> None:
    """Raise a structured refusal when state returns are switched off for this run."""
    if not states_active(environ):
        switch = states_switch_state(environ)
        suffix = f" (the current {STATES_ENV_VAR} value is not recognised)" if switch == "invalid" else ""
        raise refuse("State returns", "Release switch", states_inactive_message() + suffix,
                     f"Remove {STATES_ENV_VAR} or set {STATES_ENV_VAR}=1 to turn the 2025 state workpapers back on.")


def require_state_package(code: str) -> None:
    """Refuse a state workpaper call while state packages are switched off.

    State modules call this at the start of every public entry point. States are
    on by default; an explicit off value in TAXORA_STATES turns them off.
    """
    if states_active():
        return
    switch = states_switch_state()
    suffix = f" (the current {STATES_ENV_VAR} value is not recognised)" if switch == "invalid" else ""
    raise refuse("State returns", "Release switch",
                 f"{code} state workpaper is not active. " + states_inactive_message() + suffix,
                 f"Remove {STATES_ENV_VAR} or set {STATES_ENV_VAR}=1 to turn the 2025 state workpapers back on.")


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
