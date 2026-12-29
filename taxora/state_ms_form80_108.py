"""Mississippi 2025 Form 80-108, Adjustments and Contributions.

Pinned source (references/state-local/US-MS/2025/80108258.pdf, SHA-256 in
data/ms-2025-sources-sha256.json): Form 80-108-25-8-1-000 (Rev. 09/25), pages
1-2; 2025 Form 80-100 instructions pages 15-16 and 22.

Parts:
  Part I, Schedule A, itemized deductions (lines 1-8): medical over 7.5% of
    federal AGI; taxes less state income tax; interest; charitable gifts;
    casualty loss; other miscellaneous deductions less Mississippi gaming
    losses. Computed by taxora.state_ms_form80_105.itemized_deductions.
  Part II, Schedule B, interest and dividend income (lines 1-6): line 3 =
    line 1 minus line 2; line 6 = line 4 minus line 5; lines 3 and 6 feed
    Form 80-105 lines 43-44 (Form 80-205 lines 44-45).
  Part III, voluntary contribution check-offs (residents only, at least $1
    per fund): lines total feeds Form 80-105 line 33.
  Part IV, income (loss) from rents, royalties, partnerships, S corporations,
    estates and trusts: A3 = A1 + A2; C = A3 + B1; feeds Form 80-105 line 41
    (Form 80-205 line 42).
  Part V, Schedule N, other income (loss) and supplemental income (lines
    1-10): line 10 = sum of lines 1-9; feeds Form 80-105 line 48 (Form 80-205
    line 49).

Refused: unreviewed input; unknown keys; a subtraction larger than its income;
a check-off between $0 and $1; a negative check-off. Amounts are whole dollars.
The Form 80-108 K-1 rows in Part IV are entered as their total on line B1.
"""
from taxora.entry_state_tables import Box, grid, record, rows
from taxora.money import money
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, signed, whole
from .diagnostics import refuse

YEAR = 2025
FORM_SHA256 = "91fd67c2c1402671f1eea524abe98f10bf338d6cf05c8001d8efa68068fd86ed"
SOURCES = {
    "form_80_108": "references/state-local/US-MS/2025/80108258.pdf",
    "form_80_108_sha256": FORM_SHA256,
    "instructions": "references/state-local/US-MS/2025/80100251.pdf",
    "instructions_sha256": "f0d2eb70d26f0934dba9d7dbceb21ee519d038061210f703c084cfcc85f85824",
}

ITEMIZED_BOXES = (
    Box("federal_agi", "Line 1: federal adjusted gross income", "text", True),
    Box("medical", "Line 2a: medical and dental expenses", "text"),
    Box("taxes", "Line 3a: total taxes paid", "text"),
    Box("state_income_tax", "Line 3b: state income taxes or taxes in lieu (subtracted)", "text"),
    Box("interest", "Line 4: total interest paid", "text"),
    Box("gifts", "Line 5: charitable contributions", "text"),
    Box("casualty", "Line 6: casualty or theft loss", "text"),
    Box("other", "Line 7a: other miscellaneous deductions", "text"),
    Box("gaming", "Line 7b: Mississippi gambling losses (subtracted)", "text"),
)
CHECKOFF_BOXES = (
    Box("military_family", "Military Family Relief Fund", "text"),
    Box("burn_care", "Burn Care Fund", "text"),
    Box("wildlife_heritage", "Wildlife Heritage Fund", "text"),
    Box("education_trust", "Educational Trust Fund", "text"),
    Box("wildlife_fisheries", "Wildlife Fisheries and Parks Foundation", "text"),
    Box("volunteer_service", "Commission for Volunteer Service Fund", "text"),
)
SCHEDULE_IV_BOXES = (
    Box("rental_royalties", "Line A1: rental real estate and royalty income (loss)", "text", True),
    Box("depletion", "Line A2: depletion claimed in excess of cost basis", "text"),
    Box("partnership_income", "Line B1: partnerships, S corporations, estates and trusts income (loss)", "text"),
)
SCHEDULE_N_BOXES = tuple(
    Box(str(line), f"Line {line}: " + (
        "net operating loss" if line == 1 else
        "first-time home buyer unqualified expenses" if line == 2 else
        "catastrophe savings taxable distribution" if line == 3 else
        f"other income (loss) item {line - 3}"), "text")
    for line in range(1, 10)
)

ENTRY_TABLES = {
    "itemized": record(*ITEMIZED_BOXES),
    "schedule_b": grid((("1", "Line 1: interest income from all sources"),
                        ("2", "Line 2: Mississippi nontaxable interest"),
                        ("4", "Line 4: total dividends from all sources"),
                        ("5", "Line 5: Mississippi nontaxable distributions")),
                       ("taxpayer", "Taxpayer"), ("spouse", "Spouse")),
    "checkoffs": record(*CHECKOFF_BOXES),
    "schedule_iv": record(*SCHEDULE_IV_BOXES),
    "schedule_n": record(*SCHEDULE_N_BOXES),
}
ENTRY_CAPTIONS = {
    "itemized": "Schedule A: itemized deductions",
    "schedule_b": "Schedule B: interest and dividend income",
    "checkoffs": "Part III: voluntary contribution check-offs (residents only, at least $1 each)",
    "schedule_iv": "Part IV: rents, royalties, partnerships and S corporations",
    "schedule_n": "Part V: Schedule N other income (loss), lines 1-9",
}
CHECKOFF_KEYS = tuple(box.name for box in CHECKOFF_BOXES)
SCHEDULE_N_LINES = tuple(str(line) for line in range(1, 10))


def _refuse(message, fix, line="n/a"):
    raise refuse("80-108", line, message, fix)


def _whole(value, label, *, allow_negative=False):
    text = str(value if value not in (None, "") else "0")
    return signed(text) if allow_negative else amount("Form 80-108", label, text)


def checkoffs_108(entry):
    """Form 80-108 Part III check-off amounts and total (whole dollars)."""
    require_state_package("MS")
    entry = {} if entry is None else entry
    if not isinstance(entry, dict):
        _refuse("Expected a record of check-off amounts.", "Enter one amount per fund.")
    unknown = sorted(set(entry) - set(CHECKOFF_KEYS))
    if unknown:
        _refuse(f"Unknown Form 80-108 check-off {unknown[0]!r}.",
                "Use one of the six printed fund names.")
    out = {}
    for key in CHECKOFF_KEYS:
        try:
            raw = money(str(entry.get(key) or "0"))
        except ValueError as exc:
            _refuse(f"{key.replace('_', ' ')}: {exc}", "Enter a whole-dollar amount.", "Part III")
        if raw < 0:
            _refuse(f"{key.replace('_', ' ')} cannot be negative.", "Enter zero or a positive amount.", "Part III")
        if 0 < raw < 1:
            _refuse("A voluntary contribution check-off must be at least $1.",
                    f"Enter at least 1 for {key.replace('_', ' ')}, or leave it blank.", "Part III")
        out[key] = whole(raw)
    out["total"] = sum((out[key] for key in CHECKOFF_KEYS), ZERO)
    return out


def schedule_iv_108(entry):
    """Form 80-108 Part IV (rents, royalties, partnerships): lines A1, A2, A3, B1 and C."""
    require_state_package("MS")
    entry = {} if entry is None else entry
    if not isinstance(entry, dict):
        _refuse("Expected Part IV amounts.", "Enter A1, A2 and B1.")
    unknown = sorted(set(entry) - {"rental_royalties", "depletion", "partnership_income"})
    if unknown:
        _refuse(f"Unknown Form 80-108 Part IV entry {unknown[0]!r}.",
                "Use rental_royalties, depletion and partnership_income.")
    a1 = _whole(entry.get("rental_royalties", "0"), "line A1", allow_negative=True)
    a2 = _whole(entry.get("depletion", "0"), "line A2")
    b1 = _whole(entry.get("partnership_income", "0"), "line B1", allow_negative=True)
    a3 = a1 + a2
    return {"a1": a1, "a2": a2, "a3": a3, "b1": b1, "c": a3 + b1}


def schedule_n_108(entry):
    """Form 80-108 Part V Schedule N lines 1-9 and total line 10."""
    require_state_package("MS")
    entry = {} if entry is None else entry
    if not isinstance(entry, dict):
        _refuse("Expected Schedule N line amounts.", "Enter lines 1 through 9.")
    unknown = sorted(set(entry) - set(SCHEDULE_N_LINES))
    if unknown:
        _refuse(f"Unknown Form 80-108 Schedule N line {unknown[0]!r}.", "Enter lines 1 through 9 only.")
    out = {line: _whole(entry.get(line, "0"), f"line {line}", allow_negative=True) for line in SCHEDULE_N_LINES}
    out["10"] = sum(out.values(), ZERO)
    return out


def schedule_b_108_totals(schedule_b):
    """Flat return totals for Form 80-108 Schedule B from resident_income_schedules_2025 output."""
    require_state_package("MS")
    if not isinstance(schedule_b, dict) or not schedule_b:
        _refuse("Schedule B needs the taxpayer column.", "Enter lines 1, 2, 4 and 5.")
    out = {}
    for line in ("1", "2", "3", "4", "5", "6"):
        total = ZERO
        for column in schedule_b.values():
            if not isinstance(column, dict) or line not in column:
                _refuse("Schedule B column is incomplete.", "Enter lines 1, 2, 4 and 5 for each column.")
            try:
                total += amount("Form 80-108", f"Schedule B line {line}", str(column[line]))
            except ValueError as exc:
                raise exc
        out[line] = total
    return out


def _schedule_b_columns(schedule_b):
    """Schedule B grid {line: {taxpayer, spouse}} -> per-person computed columns and flat totals."""
    if not isinstance(schedule_b, dict) or not schedule_b:
        _refuse("Schedule B needs lines 1, 2, 4 and 5.", "Enter the grid rows.")
    unknown = sorted(set(schedule_b) - {"1", "2", "4", "5"})
    if unknown:
        _refuse(f"Unknown Schedule B line {unknown[0]!r}.", "Enter lines 1, 2, 4 and 5 only.")
    people = {}
    for line, columns in schedule_b.items():
        if not isinstance(columns, dict) or set(columns) - {"taxpayer", "spouse"}:
            _refuse(f"Schedule B line {line} has an unknown column.", "Use taxpayer and spouse.")
        for person, value in columns.items():
            people.setdefault(person, {})[line] = amount("Form 80-108", f"Schedule B line {line}", str(value if value not in (None, "") else "0"))
    for person, values in people.items():
        for line in ("1", "2", "4", "5"):
            values.setdefault(line, ZERO)
        if values["2"] > values["1"] or values["5"] > values["4"]:
            _refuse("A Schedule B exclusion is larger than its income.", "Check lines 2 and 5.", "Part II")
        values["3"] = values["1"] - values["2"]
        values["6"] = values["4"] - values["5"]
    totals = {line: sum((values[line] for values in people.values()), ZERO)
              for line in ("1", "2", "3", "4", "5", "6")}
    return people, totals


def compute_80_108(*, separate=False, itemized=None, schedule_b=None, checkoffs=None,
                   schedule_iv=None, schedule_n=None, reviewed=False):
    """Assemble the Form 80-108 parts as a result for screen and official-PDF printing."""
    require_state_package("MS")
    if reviewed is not True:
        _refuse("Mississippi Form 80-108 input must be reviewed.", "Tick the reviewed box.")
    if not isinstance(separate, bool):
        _refuse("separate must be true or false.", "Use a checkbox.")
    from taxora.state_ms_form80_105 import itemized_deductions
    out = {"form": "80-108", "tax_year": YEAR,
           "verification_status": "verified", "sources": dict(SOURCES),
           "can_finalize": False, "can_file": False, "can_efile": False}
    if itemized is not None:
        if not isinstance(itemized, dict):
            _refuse("Schedule A needs the line boxes.", "Enter the Schedule A boxes.")
        out["schedule_a"] = itemized_deductions(itemized, separate)
    if schedule_b is not None:
        people, totals = _schedule_b_columns(schedule_b)
        out["schedule_b"] = totals
        out["schedule_b_columns"] = people
    if checkoffs is not None:
        out["checkoffs"] = checkoffs_108(checkoffs)
    if schedule_iv is not None:
        out["schedule_iv"] = schedule_iv_108(schedule_iv)
    if schedule_n is not None:
        out["schedule_n"] = schedule_n_108(schedule_n)
    return out
