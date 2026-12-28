"""Explicit 2025 full-year resident input links. Never allocate income or infer residency."""
from decimal import Decimal, InvalidOperation
from taxora.diagnostics import refuse
from taxora.entry_states import fields
from taxora.release_scope import states_active

# Named inputs of existing individual engines. No NR, fiduciary or schedule auto-routing.
RESIDENT = frozenset("""AZ Form 140
CA Form 540
CO DR 0104
CT CT-1040
DC D-40
DE PIT-RES
IA IA 1040
ID Form 40
IL IL-1040
IN IT-40
KS K-40
KY Form 740
MA Form 1
MD Form 502
ME Form 1040ME
MN Form M1
MO MO-1040
MT Form 2
ND ND-1
NE Form 1040N
NY IT-201
OH IT 1040
OR Form OR-40
UT TC-40
VT IN-111
WI Form 1
GA Form 500""".splitlines())
SOURCES = {"federal_total_income":"9", "federal_agi":"11a", "federal_taxable_income":"15"}


def link(federal, status, states, requests):
    """Copy only requested controls. Refuse inconsistent values without mutating the draft."""
    if type(requests) is not dict:
        raise refuse('State returns', 'resident_links', "resident_links must map form names to reviewed field lists.", 'Correct the request or the state draft, then run it again.')
    if not requests:
        return states, []
    if len(requests) != 1 or federal["tax_year"] != 2025 or federal.get("calculation_blockers"):
        raise refuse('State returns', 'resident_links', "Choose one reviewed full-year 2025 resident return per request.", 'Correct the request or the state draft, then run it again.')
    key, names = next(iter(requests.items()))
    if key not in RESIDENT or type(states.get(key)) is not dict:
        raise refuse('State returns', 'resident_links', "Choose a supported resident return already present in state_returns.", 'Correct the request or the state draft, then run it again.')
    if type(names) is not list or not names or any(type(n) is not str for n in names) or len(set(names)) != len(names):
        raise refuse('State returns', 'resident_links', "Supply a nonempty list of distinct federal input names.", 'Correct the request or the state draft, then run it again.')
    if not states_active():
        return states, []  # review_saved reports the release blocker for every requested form
    specs = {f.name:f for f in fields(key)}
    draft = dict(states[key])
    expected = "1" if key == "DE PIT-RES" else status
    if (status not in ("single", "mfj", "hoh") or (key == "DE PIT-RES" and status != "single")
            or draft.get("filing_status") != expected or expected not in specs["filing_status"].choices):
        raise refuse('State returns', 'resident_links', "Match federal and state filing status. Separate and surviving spouse cases require review.", 'Correct the request or the state draft, then run it again.')
    if any(draft.get(n) not in (None, "", "0", False) for n in (
            "part_year", "part_year_or_nonresident", "nonresident", "full_year_nonresident", "nr_is_nonresident")):
        raise refuse('State returns', 'resident_links', "Split-year and nonresident returns require separate review.", 'Correct the request or the state draft, then run it again.')
    if "residency" in specs and draft.get("residency", specs["residency"].default) not in ("resident", "full_year"):
        raise refuse('State returns', 'resident_links', "Only full-year resident transfers are supported.", 'Correct the request or the state draft, then run it again.')
    if "reviewed" in specs and draft.get("reviewed") not in ("1", True):
        raise refuse('State returns', 'resident_links', "Review the state inputs before requesting federal links.", 'Correct the request or the state draft, then run it again.')
    trace = []
    for name in names:
        if name not in SOURCES or name not in specs or specs[name].kind != "text":
            raise refuse('State returns', 'resident_links', f"{key} has no supported input link for {name}.", 'Correct the request or the state draft, then run it again.')
        line = SOURCES[name]
        value = federal["form1040"][line]
        if name in draft:
            try:
                matches = type(draft[name]) in (int, str, Decimal) and Decimal(draft[name]) == Decimal(value)
            except InvalidOperation:
                matches = False
            if not matches:
                raise refuse('State returns', 'resident_links', f"Reconcile {key} {name} to Form 1040 line {line}.", 'Correct the request or the state draft, then run it again.')
        draft[name] = value
        trace.append({"from": "1040 " + line, "to": "DE PIT-RES 1" if key == "DE PIT-RES" else f"{key} {name}",
                      "amount": value})
    return {**states, key:draft}, trace
