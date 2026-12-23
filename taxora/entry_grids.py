"""Spreadsheet-style entry for the documents and items a 2025 Form 1040 repeats: W-2, 1099-R, Form 8949 sales and others.

A grid is a list of rows; a row is {field id: text}, plus lists of small rows (W-2 box 12, box 14, boxes 15-20). Labels
are the words printed on the 2025 form (pins in SOURCES). compute() adds the rows up and routes them to the entry
screens' lines; Form 8949 rows go through taxora.form8949, taxora.form8949_print and taxora.schedule_d_1040.

Nothing typed is dropped in silence. Every filled field either reaches a line, identifies the document, or produces a
note that says it is kept and not used in the calculation, and why. A grid with an entry that cannot be read puts nothing
on the return until it is corrected, so a partial total never looks like a whole one.
"""
from __future__ import annotations

import csv
import datetime
import io
import re
from dataclasses import dataclass, field as dfield
from decimal import Decimal, InvalidOperation

YEAR = 2025
MAX_ROWS = 2000
CENT = Decimal("0.01")
SOURCES = {   # irs.gov/pub/irs-prior, read for the labels and code lists on 2026-12-23
    "w2": ("fw2--2025.pdf", "6a52ad63693de54220a3326b22c4d0fb34f4c25084366537087312975a55ae96"),
    "w2 codes": ("iw2w3--2025.pdf", "bfecbc99720cc8fbedb50f6e698ac1f6fa758dbfa5df775715446b7cc30bae2b"),
    "1099r": ("f1099r--2025.pdf", "d6b7be486a4d7419968df8a7c8cc36284b672d5fe66cff12359255eb56d31f7a"),
    "1099r codes": ("i1099r--2025.pdf", "a2ebc2c5ab6be07cfddefa8941f54138cb4b646f5240db2f1469c4f97a8db61e"),
    "1099int": ("f1099int--2024.pdf (Rev. January 2024, in use for 2025)",
                "ee7697c9b29374596fd9645b157b7312d121ae3c2f76bebf68908c3fc2b739e6"),
    "1099div": ("f1099div--2024.pdf (Rev. January 2024, in use for 2025)",
                "4ea1de804ff1db921753bd6319beeccfe4647299e03d79816e04d852a9cd1435"),
    "1099nec": ("f1099nec--2025.pdf (Rev. April 2025)", "7cf3272e27de046a92346375601f3211b711a9c800f9185034dd70badcab0abe"),
}


@dataclass(frozen=True)
class Field:
    id: str
    label: str
    kind: str = "text"        # money, text, choice, check, date, computed
    col: int = 0              # width in the grid, 0 = only in the detail below
    to: str = ""              # the return line it reaches
    why: str = ""             # why it is kept but not used; empty for a used or identifying field
    choices: tuple = ()       # (value, meaning) pairs
    signed: bool = False


@dataclass(frozen=True)
class Repeat:
    """A list inside a row, such as W-2 box 12."""
    id: str
    label: str
    fields: tuple
    add: str
    col: int = 0
    why: str = ""


@dataclass(frozen=True)
class Grid:
    key: str
    title: str
    item: str
    sections: tuple           # ((heading, (Field or Repeat, ...)), ...)
    lines: tuple = ()         # (form, line) pairs it can feed

    @property
    def parts(self):
        return tuple(p for _t, fields in self.sections for p in fields)

    @property
    def columns(self):
        return tuple(p for p in self.parts if p.col)

    def part(self, name):
        return next(p for p in self.parts if p.id == name)


@dataclass(frozen=True)
class Note:
    row: int                  # index of the row, -1 for the whole grid
    field: str
    text: str
    kind: str                 # "error" must be corrected, "check" needs a look, "unused" kept but not calculated


@dataclass
class Result:
    values: dict = dfield(default_factory=dict)      # {(form, line): text}
    instances: dict = dfield(default_factory=dict)   # {form: [{(page, line): text}, ...]}
    notes: dict = dfield(default_factory=dict)       # {grid key: [Note, ...]}
    routed: dict = dfield(default_factory=dict)      # {grid key: {(form, line): text}}, this grid's own share


def _f(id, label, kind="text", col=0, **k):
    return Field(id, label, kind, col, **k)


def _money(id, label, col=0, **k):
    return Field(id, label, "money", col, **k)


OWNER = _f("owner", "Belongs to", "choice", choices=(("Taxpayer", ""), ("Spouse", "")))
STATE_WHY = "State and local boxes are kept for a state return. For Schedule A line 5a enter the tax there."
BOX12 = {
    "A": "Uncollected social security or RRTA tax on tips", "B": "Uncollected Medicare tax on tips",
    "C": "Taxable cost of group-term life insurance over $50,000", "D": "Elective deferrals, section 401(k)",
    "E": "Elective deferrals, section 403(b)", "F": "Elective deferrals, section 408(k)(6)",
    "G": "Elective and employer deferrals, section 457(b)", "H": "Elective deferrals, section 501(c)(18)(D)",
    "J": "Nontaxable sick pay", "K": "20% excise tax on excess golden parachute payments",
    "L": "Substantiated employee business expense reimbursements",
    "M": "Uncollected social security or RRTA tax on group-term life insurance over $50,000",
    "N": "Uncollected Medicare tax on group-term life insurance over $50,000", "P": "Excludable moving expense reimbursements",
    "Q": "Nontaxable combat pay", "R": "Employer contributions to an Archer MSA",
    "S": "Salary reduction contributions, section 408(p) SIMPLE", "T": "Adoption benefits",
    "V": "Income from exercise of nonstatutory stock options", "W": "Employer contributions to a health savings account",
    "Y": "Deferrals under a section 409A plan", "Z": "Income under a section 409A plan",
    "AA": "Designated Roth contributions, section 401(k)", "BB": "Designated Roth contributions, section 403(b)",
    "DD": "Cost of employer-sponsored health coverage", "EE": "Designated Roth contributions, governmental section 457(b)",
    "FF": "Benefits under a qualified small employer health reimbursement arrangement",
    "GG": "Income from qualified equity grants, section 83(i)", "HH": "Aggregate deferrals under section 83(i) elections",
    "II": "Medicaid waiver payments",
}
_BOX12_WHERE = {  # where the preparer takes the amount; every code is kept and none changes a line here
    **dict.fromkeys("ABMN", "Enter the uncollected tax on Schedule 2 line 13."), "K": "Enter the excise tax on Schedule 2 line 17k.",
    "W": "Enter it on Form 8889 line 9.", "R": "Enter it on Form 8853.", "T": "Enter it on Form 8839.",
    "Q": "Enter an election on Form 1040 line 1i.", "Z": "Extra tax may be due on Schedule 2 line 17h.",
    "H": "The deduction is on Schedule 1 line 24f.", "II": "See the Form 1040 line 1d instructions.",
}
DIST_CODES = {
    "1": "Early distribution, no known exception", "2": "Early distribution, exception applies", "3": "Disability", "4": "Death",
    "5": "Prohibited transaction", "6": "Section 1035 exchange", "7": "Normal distribution",
    "8": "Excess contributions or deferrals taxable in 2025", "9": "Cost of current life insurance protection",
    "A": "May be eligible for 10-year tax option", "B": "Designated Roth account distribution",
    "C": "Reportable death benefits under section 6050Y", "D": "Annuity payments from nonqualified annuities",
    "E": "Distributions under Employee Plans Compliance Resolution System", "F": "Charitable gift annuity",
    "G": "Direct rollover and direct payment", "H": "Direct rollover of a designated Roth account to a Roth IRA",
    "J": "Early distribution from a Roth IRA, no known exception", "K": "Traditional IRA assets without a readily available value",
    "L": "Loans treated as deemed distributions", "M": "Qualified plan loan offset", "N": "Recharacterized IRA contribution made for 2025",
    "P": "Excess contributions or deferrals taxable in 2024", "Q": "Qualified distribution from a Roth IRA",
    "R": "Recharacterized IRA contribution made for 2024", "S": "Early distribution from a SIMPLE IRA in the first 2 years",
    "T": "Roth IRA distribution, exception applies", "U": "Dividends distributed from an ESOP",
    "W": "Charges or payments for qualified long-term care insurance", "Y": "Qualified charitable distribution (QCD)",
}
_DIST_OUT = {
    "N": "Recharacterization: report it with Form 8606, not on lines 4a-5b.",
    "R": "Recharacterization of a 2024 contribution: not reported on lines 4a-5b here.",
    "P": "Taxable in 2024, not 2025: the 2024 return may need an amendment.",
    "6": "Tax-free section 1035 exchange: not put on lines 5a-5b here.",
    "W": "Long-term care insurance charge: not put on lines 5a-5b here.",
}
BOXES_8949 = (
    ("A", "Short-term, on Form 1099-B, basis reported to IRS"), ("B", "Short-term, on Form 1099-B, basis not reported"),
    ("C", "Short-term, not a digital asset, no Form 1099-B or 1099-DA"), ("D", "Long-term, on Form 1099-B, basis reported to IRS"),
    ("E", "Long-term, on Form 1099-B, basis not reported"), ("F", "Long-term, not a digital asset, no Form 1099-B or 1099-DA"),
    ("G", "Short-term, on Form 1099-DA, basis reported to IRS"), ("H", "Short-term, on Form 1099-DA, basis not reported"),
    ("I", "Short-term digital asset, no Form 1099-DA or 1099-B"), ("J", "Long-term, on Form 1099-DA, basis reported to IRS"),
    ("K", "Long-term, on Form 1099-DA, basis not reported"), ("L", "Long-term digital asset, no Form 1099-DA or 1099-B"),
)


W2 = Grid("w2", "W-2 wages", "W-2", (
    ("Employer and employee", (
        _f("employer", "c Employer's name, address, and ZIP code", col=190), OWNER,
        _f("ein", "b Employer identification number (EIN)"), _f("ssn", "a Employee's social security number"),
        _f("employee", "e Employee's name"), _f("employee_address", "f Employee's address and ZIP code"),
        _f("control", "d Control number"))),
    ("Boxes 1 to 11", (
        _money("1", "1 Wages, tips, other compensation", 110, to="Form 1040 line 1a"),
        _money("2", "2 Federal income tax withheld", 110, to="Form 1040 line 25a"),
        _money("3", "3 Social security wages", 100, why="Kept for checking social security tax; no line takes it."),
        _money("4", "4 Social security tax withheld", 100,
               why="With two or more employers, excess tax goes on Schedule 3 line 11; figure it there."),
        _money("5", "5 Medicare wages and tips", 100, why="Used by Form 8959 when it applies; enter it there."),
        _money("6", "6 Medicare tax withheld", 100, why="Used by Form 8959 when it applies; enter it there."),
        _money("7", "7 Social security tips", why="Kept for checking boxes 1 and 5; no line takes it."),
        _money("8", "8 Allocated tips", why="Not in box 1. Unless records show less, it is income on Form 1040 line 1c (Form 4137)."),
        _money("10", "10 Dependent care benefits", why="Enter it on Form 2441 line 12."),
        _money("11", "11 Nonqualified plans", why="Kept for the social security record; already in box 1 when taxable."))),
    ("Box 12", (Repeat("box12", "12 See instructions for box 12", (
        _f("code", "Code", "choice", choices=tuple(BOX12.items())), _money("amount", "Amount")), "Add box 12 code", 140),)),
    ("Box 13", (
        _f("statutory", "13 Statutory employee", "check"),
        _f("retirement", "13 Retirement plan", "check", why="It can limit an IRA deduction; the IRA worksheet asks for it."),
        _f("sick", "13 Third-party sick pay", "check", why="Information only."))),
    ("Box 14", (Repeat("box14", "14 Other", (_f("description", "Description"), _money("amount", "Amount", signed=True)),
                       "Add box 14 item", why="Box 14 has no fixed line. Enter the item where its description belongs."),)),
    ("Boxes 15 to 20, one row for each state or locality", (Repeat("states", "15-20 State and local", (
        _f("state", "15 State"), _f("state_id", "Employer's state ID number"), _money("wages", "16 State wages, tips, etc."),
        _money("tax", "17 State income tax"), _money("local_wages", "18 Local wages, tips, etc."),
        _money("local_tax", "19 Local income tax"), _f("locality", "20 Locality name")), "Add state or locality", 120, STATE_WHY),)),
), (("1040", "1a"), ("1040", "25a")))

R1099 = Grid("1099r", "1099-R retirement income", "1099-R", (
    ("Payer and recipient", (
        _f("payer", "PAYER'S name, address, and telephone no.", col=190), OWNER, _f("payer_tin", "PAYER'S TIN"),
        _f("recipient_tin", "RECIPIENT'S TIN"), _f("recipient", "RECIPIENT'S name"), _f("account", "Account number"))),
    ("Boxes 1 to 9", (
        _money("1", "1 Gross distribution", 110, to="Form 1040 line 4a or 5a"),
        _money("2a", "2a Taxable amount", 110, to="Form 1040 line 4b or 5b"),
        _f("2b_nd", "2b Taxable amount not determined", "check"), _f("2b_total", "2b Total distribution", "check"),
        _money("3", "3 Capital gain (included in box 2a)", why="Used only with a Form 4972 election; enter it there."),
        _money("4", "4 Federal income tax withheld", 110, to="Form 1040 line 25b"),
        _money("5", "5 Employee contributions/Designated Roth contributions or insurance premiums",
               why="Kept to support the taxable amount in box 2a."),
        _money("6", "6 Net unrealized appreciation in employer's securities", why="Kept for the basis of the shares; not income now."),
        _f("7", "7 Distribution code(s)", col=95), _f("ira", "7 IRA/SEP/SIMPLE", "check", 125),
        _money("8", "8 Other", why="Value of an annuity contract or a plan amount; no line takes it."),
        _f("8pct", "8 Other %", why="Information only."),
        _f("9a", "9a Your percentage of total distribution", why="Information only."),
        _money("9b", "9b Total employee contributions", why="Used to figure a taxable amount that box 2a leaves out."))),
    ("Boxes 10 to 13", (
        _money("10", "10 Amount allocable to IRR within 5 years", why="Used by Form 5329; enter it there."),
        _f("11", "11 1st year of desig. Roth contrib.", why="Information only."),
        _f("12", "12 FATCA filing requirement", "check", why="Information only."), _f("13", "13 Date of payment", why="Information only."))),
    ("Boxes 14 to 19, one row for each state or locality", (Repeat("states", "14-19 State and local", (
        _money("tax", "14 State tax withheld"), _f("state", "15 State/Payer's state no."), _money("dist", "16 State distribution"),
        _money("local_tax", "17 Local tax withheld"), _f("locality", "18 Name of locality"),
        _money("local_dist", "19 Local distribution")), "Add state or locality", 120, STATE_WHY),)),
), (("1040", "4a"), ("1040", "4b"), ("1040", "5a"), ("1040", "5b"), ("1040", "25b")))

SALES = Grid("8949", "Sales of stocks and other assets", "sale", (
    ("Form 8949 columns", (
        _f("box", "Box", "choice", 50, choices=BOXES_8949),
        _f("description", "(a) Description of property", col=190), _f("acquired", "(b) Date acquired", "date", 90),
        _f("sold", "(c) Date sold or disposed of", "date", 110), _money("proceeds", "(d) Proceeds (sales price)", 110, to="Schedule D"),
        _money("cost", "(e) Cost or other basis", 110, to="Schedule D"), _f("code", "(f) Code(s) from instructions", col=95),
        _money("adjustment", "(g) Amount of adjustment", 100, signed=True, to="Schedule D"),
        _f("gain", "(h) Gain or (loss)", "computed", 110),
        _f("reviewed", "Reviewed", "check", 80))),
    ("Other facts", (
        _money("withheld", "Form 1099-B or 1099-DA box 4, federal income tax withheld", to="Form 1040 line 25b"),
        _f("collectible", "Collectible (28% rate gain)", "check"),
        _f("exclusion", "Section 1202 exclusion percent (code Q)", "choice", choices=(("50", ""), ("60", ""), ("75", ""), ("100", ""))))),
), (("1040", "7a"), ("1040", "25b")))

INT = Grid("1099int", "1099-INT interest", "1099-INT", (
    ("Payer", (_f("payer", "PAYER'S name", col=200), OWNER, _f("payer_tin", "PAYER'S TIN"), _f("account", "Account number"))),
    ("Boxes 1 to 9", (
        _money("1", "1 Interest income", 110, to="Form 1040 line 2b"),
        _money("2", "2 Early withdrawal penalty", 100, to="Schedule 1 line 18"),
        _money("3", "3 Interest on U.S. Savings Bonds and Treasury obligations", 110, to="Form 1040 line 2b"),
        _money("4", "4 Federal income tax withheld", 100, to="Form 1040 line 25b"),
        _money("5", "5 Investment expenses", why="Not deductible on a 2025 Form 1040."),
        _money("6", "6 Foreign tax paid", why="The credit is on Schedule 3 line 1 or Form 1116; enter it there."),
        _f("7", "7 Foreign country or U.S. territory", why="Used with box 6 on Form 1116."),
        _money("8", "8 Tax-exempt interest", 100, to="Form 1040 line 2a"),
        _money("9", "9 Specified private activity bond interest", why="An AMT item on Form 6251 line 2g; enter it there."))),
    ("Boxes 10 to 17", (
        _money("10", "10 Market discount", why="Add it to interest only if it is taxed this year; see Pub. 550."),
        _money("11", "11 Bond premium", why="It can reduce taxable interest on Schedule B; enter the reduction there."),
        _money("12", "12 Bond premium on Treasury obligations", why="It can reduce taxable interest on Schedule B; enter it there."),
        _money("13", "13 Bond premium on tax-exempt bond", why="It can reduce tax-exempt interest; adjust line 2a if it applies."),
        _f("14", "14 Tax-exempt and tax credit bond CUSIP no.", why="Information only."),
        Repeat("states", "15-17 State", (_f("state", "15 State"), _f("state_id", "16 State identification no."),
                                         _money("tax", "17 State tax withheld")), "Add state", why=STATE_WHY))),
), (("1040", "2a"), ("1040", "2b"), ("1040", "25b"), ("1040s1", "18")))

DIV = Grid("1099div", "1099-DIV dividends", "1099-DIV", (
    ("Payer", (_f("payer", "PAYER'S name", col=200), OWNER, _f("payer_tin", "PAYER'S TIN"), _f("account", "Account number"))),
    ("Boxes 1 to 8", (
        _money("1a", "1a Total ordinary dividends", 110, to="Form 1040 line 3b"),
        _money("1b", "1b Qualified dividends", 110, to="Form 1040 line 3a"),
        _money("2a", "2a Total capital gain distr.", 110, to="Schedule D line 13 or Form 1040 line 7a"),
        _money("2b", "2b Unrecap. Sec. 1250 gain", to="Schedule D line 19 worksheet"),
        _money("2c", "2c Section 1202 gain", why="An exclusion needs Form 8949 code Q; enter it there."),
        _money("2d", "2d Collectibles (28%) gain", to="Schedule D line 18 worksheet"),
        _money("2e", "2e Section 897 ordinary dividends", why="Applies to foreign owners only."),
        _money("2f", "2f Section 897 capital gain", why="Applies to foreign owners only."),
        _money("3", "3 Nondividend distributions", why="Reduces the basis of the shares; income only after basis is zero."),
        _money("4", "4 Federal income tax withheld", 100, to="Form 1040 line 25b"),
        _money("5", "5 Section 199A dividends", why="Used by Form 8995 line 6; enter it there."),
        _money("6", "6 Investment expenses", why="Not deductible on a 2025 Form 1040."),
        _money("7", "7 Foreign tax paid", why="The credit is on Schedule 3 line 1 or Form 1116; enter it there."),
        _f("8", "8 Foreign country or U.S. possession", why="Used with box 7 on Form 1116."))),
    ("Boxes 9 to 16", (
        _money("9", "9 Cash liquidation distributions", why="Treated as a sale of the shares; enter it as a sale if there is gain."),
        _money("10", "10 Noncash liquidation distributions", why="Treated as a sale of the shares; enter it as a sale if there is gain."),
        _f("11", "11 FATCA filing requirement", "check", why="Information only."),
        _money("12", "12 Exempt-interest dividends", 100, to="Form 1040 line 2a"),
        _money("13", "13 Specified private activity bond interest dividends", why="An AMT item on Form 6251 line 2g; enter it there."),
        Repeat("states", "14-16 State", (_f("state", "14 State"), _f("state_id", "15 State identification no."),
                                         _money("tax", "16 State tax withheld")), "Add state", why=STATE_WHY))),
), (("1040", "2a"), ("1040", "3a"), ("1040", "3b"), ("1040", "7a"), ("1040", "25b")))

NEC = Grid("1099nec", "1099-NEC nonemployee compensation", "1099-NEC", (
    ("Payer", (_f("payer", "PAYER'S name", col=220), OWNER, _f("payer_tin", "PAYER'S TIN"), _f("account", "Account number"))),
    ("Boxes 1 to 7", (
        _money("1", "1 Nonemployee compensation", 130, to="Schedule C line 1"),
        _f("2", "2 Payer made direct sales totaling $5,000 or more of consumer products to recipient for resale", "check",
           why="Information only."),
        _money("3", "3 Excess golden parachute payments", 120, why="Report it as other income and figure the excise tax; enter it there."),
        _money("4", "4 Federal income tax withheld", 120, to="Form 1040 line 25b"),
        Repeat("states", "5-7 State", (_money("tax", "5 State tax withheld"), _f("state", "6 State/Payer's state no."),
                                       _money("income", "7 State income")), "Add state", why=STATE_WHY))),
), (("1040sc", "1"), ("1040", "25b")))

GRIDS = {g.key: g for g in (W2, R1099, SALES, INT, DIV, NEC)}


# ---- reading entries ----
def number(text):
    """Decimal from what people type or paste: 1,234.5  $1,234.50  (12.00). None when blank, ValueError when unreadable."""
    raw = str(text or "").strip()
    if not raw or raw == "-":
        return None
    negative = raw.startswith("(") and raw.endswith(")")
    body = raw.strip("()").replace("$", "").replace(",", "").replace(" ", "")
    try:
        value = Decimal(body)
    except InvalidOperation:
        raise ValueError(f"{raw!r} is not an amount.") from None
    if not value.is_finite() or value.as_tuple().exponent < -2 or "e" in body.lower():
        raise ValueError(f"{raw!r} is not an amount with at most two decimals.")
    if abs(value) >= Decimal("1e12"):
        raise ValueError(f"{raw!r} is too large.")
    return -value if negative else value


def tidy(part, text):
    """The stored form of an entry: a readable amount becomes 1234.50; anything else is kept exactly as typed."""
    text = " ".join(str(text or "").split())
    if part.kind == "money" and text:
        try:
            value = number(text)
        except ValueError:
            return text
        return "" if value is None else f"{value:.2f}"
    if part.kind == "check":
        return "X" if text.casefold() in ("x", "yes", "y", "true", "1") else "" if text.casefold() in ("", "no", "n", "false", "0") else text
    if part.kind == "choice" and text:
        return next((v for v, _m in part.choices if v.casefold() == text.casefold()), text)
    return text


def parse_date(text):
    for shape in ("%m/%d/%Y", "%m/%d/%y", "%Y-%m-%d", "%m-%d-%Y"):
        try:
            return datetime.datetime.strptime(text, shape).date()
        except ValueError:
            pass
    return None


def _check_value(part, text):
    if part.kind == "money":
        try:
            value = number(text)
        except ValueError as exc:
            return f"{exc} Type digits such as 1200.50."
        if value is not None and value < 0 and not part.signed:
            return "This box cannot be negative."
    elif part.kind == "choice" and text not in [v for v, _m in part.choices]:
        return f"{text!r} is not a listed code. Choose one from the list."
    elif part.kind == "date" and parse_date(text) is None and text.upper() not in ("VARIOUS", "INHERITED"):
        return "Use a date such as 03/15/2024, or VARIOUS or INHERITED."
    elif part.kind == "check" and text != "X":
        return "Check it or leave it clear."
    elif len(text) > 120:
        return "Use at most 120 characters."
    return ""


def is_blank(row):
    return not any((any(any(x.values()) for x in v) if isinstance(v, list) else v) for v in row.values())


def clean_rows(key, rows):
    """Rows reduced to known fields with text values. Refuses a malformed row; never changes an unreadable entry."""
    grid = GRIDS[key]
    parts = {p.id: p for p in grid.parts}
    if not isinstance(rows, (list, tuple)) or len(rows) > MAX_ROWS:
        raise ValueError(f"{grid.title}: at most {MAX_ROWS} rows.")
    out = []
    for row in rows:
        unknown = set(row) - set(parts)
        if unknown:
            raise ValueError(f"{grid.title}: unknown field {sorted(unknown)[0]!r}.")
        made = {}
        for name, value in row.items():
            part = parts[name]
            if isinstance(part, Repeat):
                inner = {f.id: f for f in part.fields}
                items = [{k: tidy(inner[k], v) for k, v in item.items() if k in inner and str(v or "").strip()} for item in value]
                items = [i for i in items if i]
                if items:
                    made[name] = items
            elif part.kind != "computed":
                text = tidy(part, value)
                if text:
                    made[name] = text
        out.append(made)
    return out


def summary(part, row):
    """Grid text for a repeated list: 'D 1500.00; W 200.00'."""
    texts = []
    for item in row.get(part.id, ()):
        values = [item.get(f.id, "") for f in part.fields]
        if part.id == "states":
            tax = "+".join(item[k] for k in ("tax", "local_tax") if item.get(k))
            values = [item.get("state") or item.get("locality", ""), tax]
        texts.append(" ".join(v for v in values if v))
    return "; ".join(texts)


def cell(part, row):
    if isinstance(part, Repeat):
        return summary(part, row)
    if part.kind == "computed":
        try:
            values = [number(row.get(k)) for k in ("proceeds", "cost", "adjustment")]
        except ValueError:
            return ""
        if values[0] is None or values[1] is None:
            return ""
        return f"{values[0] - values[1] + (values[2] or 0):.2f}"
    return row.get(part.id, "")


def totals(key, rows):
    """{column id: total text} for the money columns; '' when an entry in the column cannot be read."""
    out = {}
    for part in GRIDS[key].columns:
        if isinstance(part, Repeat) or part.kind not in ("money", "computed"):
            continue
        total, seen = Decimal(0), False
        try:
            for row in rows:
                value = number(cell(part, row))
                if value is not None:
                    total, seen = total + value, True
        except ValueError:
            out[part.id] = "fix entry"
            continue
        out[part.id] = f"{total:,.2f}" if seen else ""
    return out


def parse_paste(key, text, start=None):
    """Rows from cells copied in Excel (tab separated) or CSV. A first line of headings is matched by name.

    Without headings the cells fill the grid's typed columns from `start` onward. Extra cells are refused, not dropped.
    """
    grid = GRIDS[key]
    typed = [p for p in grid.columns if not isinstance(p, Repeat) and p.kind != "computed"]
    text = str(text or "").replace("\r\n", "\n").replace("\r", "\n").strip("\n")
    if not text.strip():
        return []
    table = [r for r in csv.reader(io.StringIO(text), delimiter="\t" if "\t" in text else ",") if any(c.strip() for c in r)] \
        if ("\t" in text or "," in text and "\n" in text) else [[line] for line in text.split("\n") if line.strip()]
    names = {}
    for part in grid.parts:
        if not isinstance(part, Repeat):
            for alias in (part.id, part.label, part.label.split(" ", 1)[-1]):
                names.setdefault(alias.strip().casefold(), part.id)
    head = [names.get(c.strip().casefold()) for c in table[0]]
    if len(head) > 1 and all(h or not c.strip() for h, c in zip(head, table[0])):
        order, table = head, table[1:]
    else:
        ids = [p.id for p in typed]
        order = ids[ids.index(start) if start in ids else 0:]
    rows = []
    for number_, line in enumerate(table, 1):
        if any(c.strip() for c in line[len(order):]):
            raise ValueError(f"Pasted row {number_} has more cells than the grid has columns to the right. Nothing was pasted.")
        rows.append({name: value for name, value in zip(order, line) if name and value.strip()})
    if len(rows) > MAX_ROWS:
        raise ValueError(f"At most {MAX_ROWS} rows can be pasted. Nothing was pasted.")
    if key == "8949":
        for row in rows:
            row.pop("reviewed", None)          # a review is never taken from a file
    computed = {p.id for p in grid.parts if not isinstance(p, Repeat) and p.kind == "computed"}
    return clean_rows(key, [{k: v for k, v in r.items() if k not in computed} for r in rows])


# ---- the figures ----
def _errors(grid, rows):
    out = []
    for i, row in enumerate(rows):
        for part in grid.parts:
            value = row.get(part.id)
            if not value:
                continue
            if isinstance(part, Repeat):
                for item in value:
                    for f in part.fields:
                        problem = _check_value(f, item[f.id]) if item.get(f.id) else ""
                        if problem:
                            out.append(Note(i, part.id, f"{f.label}: {problem}", "error"))
                    if part.id == "box12" and bool(item.get("code")) != bool(item.get("amount")):
                        out.append(Note(i, part.id, "Box 12 needs both a code and an amount.", "error"))
            else:
                problem = _check_value(part, value)
                if problem:
                    out.append(Note(i, part.id, f"{part.label}: {problem}", "error"))
        if grid.key == "1099r":
            codes = row.get("7", "").upper().replace(" ", "")
            bad = [c for c in codes if c not in DIST_CODES]
            if bad or len(codes) > 2:
                out.append(Note(i, "7", "Box 7 takes one or two codes from the 2025 Form 1099-R instructions (1-9, A-H, J-N, "
                                        "P-U, W, Y).", "error"))
    return out


def _unused(grid, rows):
    out = []
    for i, row in enumerate(rows):
        for part in grid.parts:
            if part.why and row.get(part.id):
                out.append(Note(i, part.id, part.why, "unused"))
        for item in row.get("box12", ()) if grid.key == "w2" else ():
            code = item.get("code", "")
            out.append(Note(i, "box12", f"Code {code}: {BOX12.get(code, '')}. " + _BOX12_WHERE.get(code, "No line takes it."),
                            "unused"))
    return out


def _amt(row, name):
    return number(row.get(name)) or Decimal(0)


def _sum(rows, *names):
    return sum((_amt(r, n) for r in rows for n in names), Decimal(0))


def _w2(rows, notes):
    regular = []
    for i, row in enumerate(rows):
        if row.get("statutory"):
            notes.append(Note(i, "1", "Statutory employee: box 1 goes on Schedule C line 1, not line 1a. Enter it there.", "unused"))
        else:
            regular.append(row)
    return {("1040", "1a"): _sum(regular, "1"), ("1040", "25a"): _sum(rows, "2")}


def _r1099(rows, notes):
    groups = {"4": [], "5": []}
    for i, row in enumerate(rows):
        codes = set(row.get("7", "").upper().replace(" ", ""))
        out = next((_DIST_OUT[c] for c in sorted(codes) if c in _DIST_OUT), "")
        if out:
            notes.append(Note(i, "7", out, "unused"))
            continue
        if not row.get("1"):
            if row.get("2a"):
                notes.append(Note(i, "1", "Box 1 is blank, so this form is not on the return yet.", "check"))
            continue
        if "2a" not in row:
            notes.append(Note(i, "2a", "Box 2a is blank, so this form is not on the return yet. Enter the taxable amount, 0 if none."
                              + (" A Roth IRA needs Form 8606." if codes & set("JTQ") else ""), "check"))
            continue
        if _amt(row, "2a") > _amt(row, "1"):
            notes.append(Note(i, "2a", "The taxable amount is more than the gross distribution. Check both boxes.", "check"))
        if codes & set("1JS"):
            notes.append(Note(i, "7", "Early distribution: figure the additional tax on Form 5329 or Schedule 2 line 8.", "check"))
        if "3" in codes:
            notes.append(Note(i, "7", "Disability before the plan's minimum retirement age is wages on line 1h. Check the age.", "check"))
        if codes & set("GH"):
            notes.append(Note(i, "7", "Check the rollover box on Form 1040 line 4c or 5c.", "check"))
        if "Y" in codes:
            notes.append(Note(i, "7", "Check the QCD box on Form 1040 line 4c.", "check"))
        groups["4" if row.get("ira") or codes & set("JTQ") else "5"].append(row)
    out = {("1040", "25b"): _sum(rows, "4")}
    for line, group in groups.items():
        gross, taxable = _sum(group, "1"), _sum(group, "2a")
        # Fully taxable distributions go only on line 4b or 5b (2025 Form 1040 instructions).
        out[("1040", line + "a")] = gross if gross != taxable else Decimal(0)
        out[("1040", line + "b")] = taxable
        if gross != taxable and not taxable:
            out[("1040", line + "b")] = "0.00"
    return out


def _payers(rows, *names):
    return [(r.get("payer", ""), sum((_amt(r, n) for n in names), Decimal(0))) for r in rows if any(r.get(n) for n in names)]


def _schedule_b(interest, dividends, typed, notes):
    """Schedule B when interest or ordinary dividends are over $1,500; its totals come from taxora.schedule_b."""
    from taxora.schedule_b import schedule_b
    answer = lambda yes, no: True if typed.get(("1040sb", yes)) else False if typed.get(("1040sb", no)) else None
    line2, line6 = sum(a for _p, a in interest), sum(a for _p, a in dividends)
    if line2 <= 1500 and line6 <= 1500:
        return {}
    where = "1099int" if line2 > 1500 else "1099div"
    foreign, trust = answer("cb1", "cb2"), answer("cb5", "cb6")
    if foreign is None or trust is None:
        notes.setdefault(where, []).append(Note(-1, "", "Schedule B is required (more than $1,500). Answer Part III lines 7a and 8 on "
                                                "the Schedule B screen.", "check"))
    out = {}
    if len(interest) > 14 or len(dividends) > 15:
        notes.setdefault(where, []).append(Note(-1, "", "Schedule B has 14 interest and 15 dividend lines. Attach a statement with "
                                                "the payers; the totals are on the return.", "check"))
    for payers, first, limit in ((interest, 3, 14), (dividends, 31, 15)):
        if len(payers) <= limit:
            for n, (payer, amount) in enumerate(payers):
                amount_key = "w63" if first == 31 and n == 7 else f"w{first + 2 * n + 1}"   # row 8 sits apart in the map
                out[("1040sb", f"w{first + 2 * n}")], out[("1040sb", amount_key)] = payer or "Payer not named", f"{amount:.2f}"
    line3 = number(typed.get(("1040sb", "3"))) or Decimal(0)
    if foreign is not None and trust is not None:
        try:
            schedule_b(interest=[(p or "Payer", f"{a:.2f}") for p, a in interest], excludable=f"{line3:.2f}",
                       dividends=[(p or "Payer", f"{a:.2f}") for p, a in dividends],
                       part3={"7a": foreign, "7b": answer("cb3", "cb4"), "8": trust})
        except ValueError as exc:
            notes.setdefault(where, []).append(Note(-1, "", f"Schedule B: {exc}", "check"))
            return {}
    out.update({("1040sb", "2"): line2, ("1040sb", "4"): line2 - line3, ("1040sb", "6"): line6})
    return out


_D_ROWS = {"1b": 7, "2": 11, "3": 15, "8b": 23, "9": 27, "10": 31}     # first w-box of each Schedule D row


def _status(typed):
    for box, status in (("cb8", "single"), ("cb9", "hoh"), ("cb10", "mfj"), ("cb11", "qss"), ("cb12", "mfs")):
        if typed.get(("1040", box)):
            return status
    return None


def _schedule_d(rows, div, typed, feeds, notes):
    from taxora.form8949 import LONG, SHORT, box_totals
    from taxora.form8949_print import sheets
    from taxora.schedule_d_1040 import schedule_d
    mine = notes.setdefault("8949" if rows else "1099div", [])
    distributions = _sum(div, "2a")
    leaf = {n: typed.get(("1040sd", n)) or "0" for n in ("4", "5", "6", "11", "12", "13", "14")}
    other_d = any(number(v) for v in leaf.values())
    if not rows and not other_d and not _sum(div, "2b", "2c", "2d"):
        if distributions:
            feeds[("1040", "7a")] = distributions
            mine.append(Note(-1, "2a", "Schedule D is not needed for these distributions alone. Check the box on line 7b.", "check"))
        return None
    if distributions and number(leaf["13"]):
        mine.append(Note(-1, "2a", "Schedule D line 13 is typed; the 1099-DIV box 2a total was not added to it.", "check"))
    elif distributions:
        leaf["13"] = f"{distributions:.2f}"
    engine_rows = [{"box": r.get("box", ""), "description": r.get("description", ""), "acquired": r.get("acquired", ""),
                    "sold": r.get("sold", ""), "proceeds": r.get("proceeds", "0"), "cost": r.get("cost", "0"),
                    "adjustment": r.get("adjustment", "0.00"), "code": r.get("code", ""), "reviewed": True,
                    **({"collectible": True} if r.get("collectible") else {}),
                    **({"section_1202_exclusion_pct": int(r["exclusion"])} if r.get("exclusion") else {})} for r in rows]
    status = _status(typed)
    args = dict(filing_status=status or "single", rows=engine_rows, line4=leaf["4"], line5=leaf["5"], line11=leaf["11"],
                line12=leaf["12"], line13=leaf["13"], carryover={"line6": leaf["6"].lstrip("-"), "line14": leaf["14"].lstrip("-")},
                qualified_dividends=f"{_sum(div, '1b'):.2f}")
    made = schedule_d(**args)
    if made["questions"].get("17") == "yes" and _sum(div, "2b", "2d"):
        made = schedule_d(**args, section_1250={"reported_other": f"{_sum(div, '2b'):.2f}"},
                          rate_28={"reported_collectibles": f"{_sum(div, '2d'):.2f}"})
    lines = made["lines"]
    page = {}
    for box, total in box_totals(engine_rows).items():
        line = SHORT.get(box) or LONG[box]
        for n, column in enumerate(("proceeds", "cost", "adjustment", "gain")):
            name = ("1040sd", f"w{_D_ROWS[line] + n}")
            page[name] = page.get(name, Decimal(0)) + Decimal(total[column])
    for n in ("7", "13", "15", "16", "18", "19"):
        if Decimal(lines.get(n, "0")) or n in ("7", "15", "16"):
            page[("1040sd", n)] = lines.get(n, "0.00")
    for question, yes in (("17", 1), ("20", 3), ("22", 5)):
        if question in made["questions"]:
            page[("1040sd", f"cb{yes if made['questions'][question] == 'yes' else yes + 1}")] = "X"
    if Decimal(lines.get("21", "0")):
        if status is None:
            mine.append(Note(-1, "", "Choose the filing status on Form 1040: the loss limit on Schedule D line 21 depends on it. "
                             "Line 7a is not filled yet.", "check"))
            made["1040_line_candidates"]["7a"] = None
        else:
            page[("1040sd", "21")] = lines["21"].lstrip("-")
    feeds.update(page)
    if made["1040_line_candidates"]["7a"] is not None:
        feeds[("1040", "7a")] = made["1040_line_candidates"]["7a"]
    if not rows:
        return None
    name = " ".join(filter(None, (typed.get(("1040", "w14")), typed.get(("1040", "w15"))))) or typed.get(("client", "name"), "")
    return sheets(engine_rows, name, typed.get(("1040", "w16"), ""))


def _sales_ready(rows, notes):
    """Form 8949 rows are used only when every row is complete and marked reviewed."""
    ready = True
    for i, row in enumerate(rows):
        missing = [SALES.part(n).label for n in ("box", "description", "acquired", "sold", "proceeds", "cost") if not row.get(n)]
        if missing:
            notes.append(Note(i, "box", "Missing: " + ", ".join(missing) + ".", "error"))
            ready = False
        if row.get("adjustment") and number(row["adjustment"]) and not row.get("code"):
            notes.append(Note(i, "code", "An adjustment in (g) needs a code in (f).", "error"))
            ready = False
        if row.get("exclusion") and "Q" not in row.get("code", "").upper():
            notes.append(Note(i, "exclusion", "The section 1202 exclusion needs code Q in (f).", "error"))
            ready = False
        start, end = parse_date(row.get("acquired", "")), parse_date(row.get("sold", ""))
        if start and end and row.get("box"):
            if end < start and row["box"]:
                notes.append(Note(i, "sold", "Sold before it was acquired. Fine for a short sale; otherwise check the dates.", "check"))
            anniversary = start.replace(year=start.year + 1) if (start.month, start.day) != (2, 29) else datetime.date(start.year + 1, 2, 28)
            if (end > anniversary) != (row["box"] in "DEFJKL"):
                notes.append(Note(i, "box", "The dates and the box disagree about short-term or long-term. Check both.", "check"))
    waiting = sum(1 for r in rows if not r.get("reviewed"))
    if waiting:
        notes.append(Note(-1, "reviewed", f"{waiting} of {len(rows)} sales are not marked reviewed. No sale is on the return until "
                          "all are.", "check"))
        ready = False
    return ready


def compute(grids, typed=None):
    """Route every grid to the return. typed: {(form, line): text} the preparer typed on the screens."""
    typed = dict(typed or {})
    result, usable = Result(), {}
    for key, grid in GRIDS.items():
        rows = [r for r in grids.get(key, ())]
        notes = result.notes[key] = _errors(grid, rows)
        usable[key] = [] if notes else [r for r in rows if not is_blank(r)]
        if notes:
            notes.append(Note(-1, "", "Nothing from this grid is on the return until the marked entries are corrected.", "error"))
    for key, grid in GRIDS.items():
        if not any(n.kind == "error" for n in result.notes[key]):
            result.notes[key] += _unused(grid, grids.get(key, ()))
    # An index over all rows, including blank ones, so notes point at the row on screen.
    shown = {k: ([] if any(n.kind == "error" for n in result.notes[k]) else list(grids.get(k, ()))) for k in GRIDS}
    parts = {
        "w2": _w2(shown["w2"], result.notes["w2"]), "1099r": _r1099(shown["1099r"], result.notes["1099r"]),
        "1099int": {("1040", "2b"): _sum(usable["1099int"], "1", "3"), ("1040", "2a"): _sum(usable["1099int"], "8"),
                    ("1040", "25b"): _sum(usable["1099int"], "4"), ("1040s1", "18"): _sum(usable["1099int"], "2")},
        "1099div": {("1040", "3b"): _sum(usable["1099div"], "1a"), ("1040", "3a"): _sum(usable["1099div"], "1b"),
                    ("1040", "2a"): _sum(usable["1099div"], "12"), ("1040", "25b"): _sum(usable["1099div"], "4")},
        "1099nec": {("1040sc", "1"): _sum(usable["1099nec"], "1"), ("1040", "25b"): _sum(usable["1099nec"], "4")},
        "8949": {},
    }
    for i, row in enumerate(shown["1099div"]):
        if _amt(row, "1b") > _amt(row, "1a"):
            result.notes["1099div"].append(Note(i, "1b", "Qualified dividends cannot be more than box 1a. Check both boxes.", "check"))
    sales = usable["8949"] if usable["8949"] and _sales_ready(shown["8949"], result.notes["8949"]) else []
    if sales:
        parts["8949"][("1040", "25b")] = _sum(sales, "withheld")
    blocked = {line for key, grid in GRIDS.items() for line in grid.lines
               if any(n.kind == "error" for n in result.notes[key]) or key == "8949" and usable[key] and not sales}
    extra = _schedule_b(_payers(usable["1099int"], "1", "3"), _payers(usable["1099div"], "1a"), typed, result.notes) \
        if not {("1040", "2b"), ("1040", "3b")} & blocked else {}
    parts["1099int"].update({k: v for k, v in extra.items() if k[1] in ("2", "4") or k[1].startswith("w") and int(k[1][1:]) < 31})
    parts["1099div"].update({k: v for k, v in extra.items() if k not in parts["1099int"]})
    if ("1040", "7a") not in blocked and (sales or _sum(usable["1099div"], "2a")):
        try:
            made = {}
            printed = _schedule_d(sales, usable["1099div"], typed, made, result.notes)
            parts["8949" if sales else "1099div"].update(made)
            if printed:
                result.instances["8949"] = printed
        except ValueError as exc:
            result.notes["8949" if sales else "1099div"].append(Note(-1, "", f"{exc} No sale is on the return.", "error"))
            blocked |= set(SALES.lines)
    totals_ = {}
    for key, values in parts.items():
        mine = result.routed[key] = {}
        for target, value in values.items():
            if target in blocked or value is None or value == 0 or value == "":
                continue
            mine[target] = value if isinstance(value, str) else f"{value:.2f}"
            totals_.setdefault(target, []).append(value)
    for target, values in totals_.items():
        if len(values) == 1 or not all(isinstance(v, Decimal) for v in values):
            value = values[-1]
            result.values[target] = value if isinstance(value, str) else f"{value:.2f}"
        else:
            result.values[target] = f"{sum(values, Decimal(0)):.2f}"
    return result


__all__ = ["GRIDS", "Field", "Grid", "Note", "Repeat", "Result", "cell", "clean_rows", "compute", "is_blank", "number",
           "parse_paste", "tidy", "totals"]
