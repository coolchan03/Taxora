"""Non-operative template for a state package. Copy this file to taxora/state_<code>_<form>.py to start a state.

This module calculates nothing. Every public entry point calls ``require_state_package`` first, so it refuses
while TAXORA_STATES is off (the v1.0 default), and it refuses with a "not built" message when the switch is on.
It is not listed in the state registry and must not be wired into any screen, print set or return package.

See docs/STATE_PACKAGE_TEMPLATE.md for the required pieces of a real state package.
"""
from taxora.release_scope import require_state_package
from .diagnostics import refuse

STATE_CODE = "XX"  # replace with the two-letter code in the copy
TEMPLATE_STATUS = "template"  # a real package uses its own reviewed status


def template_rate_schedule(taxable_income):
    """Stub for a rate schedule. A real package pins the source and cites the rule here."""
    require_state_package(STATE_CODE)
    raise refuse('State Template', 'n/a', f"{STATE_CODE} state template: the rate schedule is not built. "
        "Copy this module, pin the 2025 instructions and cite the rule before calculating.", f"{STATE_CODE} state template: the rate schedule is not built. "
        "Copy this module, pin the 2025 instructions and cite the rule before calculating.")


def compute_state_return(*, reviewed=False, **inputs):
    """Stub for the return calculation. Refuses unreviewed input, then refuses the calculation itself."""
    require_state_package(STATE_CODE)
    if not reviewed:
        raise refuse('State Template', 'n/a', f"{STATE_CODE} state template input must be reviewed.", f"{STATE_CODE} state template input must be reviewed.")
    raise refuse('State Template', 'n/a', f"{STATE_CODE} state template: the return calculation is not built. "
        "This is a template only and has no tax numbers.", f"{STATE_CODE} state template: the return calculation is not built. "
        "This is a template only and has no tax numbers.")
