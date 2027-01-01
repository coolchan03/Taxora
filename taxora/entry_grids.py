"""Spreadsheet-style entry for the documents and items a 2025 Form 1040 repeats: W-2, 1099-R, Form 8949 sales and others.

A grid is a list of rows; a row is {field id: text}, plus lists of small rows (W-2 box 12, box 14, boxes 15-20). Labels
are the words printed on the 2025 form (pins in SOURCES). compute() adds the rows up and routes them to the entry
screens' lines; Form 8949 rows go through taxora.form8949, taxora.form8949_print and taxora.schedule_d_1040.

Nothing typed is dropped in silence. Every filled field either reaches a line, identifies the document, or produces a
note that says it is kept and not used in the calculation, and why. A grid with an entry that cannot be read puts nothing
on the return until it is corrected, so a partial total never looks like a whole one. Disposed assets go through
`taxora.fixed_asset_ledger` for Form 4562 line 17 and Form 4797 lines 6 and 13 when the reviewed facts are present.
W-2 boxes 15-20 feed `Result.state_wages`: wage-link records in the taxora.wage_links shape, state-entry withholding
fields for the selected state return key (row field `return`), per-state box 16-19 totals and a trace.  Schedule A line 5a
stays manual because the state income tax vs general sales tax choice and the SALT limit are not grid facts.  A state
return key outside taxora.wage_links.DESTINATIONS and local withholding other than NYC/Yonkers for NY IT-201 are kept in
the by-state totals, trace and `unsupported` list with a check note; they stay manual on the state screen.
Rental and K-1 passive losses use taxora.form8582_allocation.allocate_8582 when the filing status (1040 screen), modified
AGI (a row `magi` fact or 1040 line 11a), rental participation and prior-year unallowed amounts are present; the detail is
in `Result.limitations["form8582"]`.  Partnership, S-corporation and estate/trust K-1s all use that path.  When those
facts are missing, or a manual line 22 / allowed amount is entered, the existing reviewed allowed amount is required.
Form 8582 thresholds and phase-out come only from the pinned 2025 engine.
The items grid lets the preparer say for any document box whether it is federal only, state or local only, or both, and
how each state's share is split (taxora.item_allocation).
"""
from __future__ import annotations

import csv
import datetime
import io
import re
from dataclasses import dataclass, field as dfield
from decimal import Decimal, InvalidOperation

from taxora import item_allocation
from taxora.diagnostics import refuse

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
    "k1p": ("f1065sk1--2025.pdf", "66098d4d48537ce2dac1f093d6351567957896e5843d8c524823b380068f6547"),
    "k1s": ("f1120ssk--2025.pdf", "104ac7b1137cb78c9051d4e3424630dca233887f17928b311fef6fd578baacd0"),
    "k1t": ("f1041sk1--2025.pdf", "d8d7b6eacabdf145474aee8385fcfeafe68bd2f69baaef52d9a8227ebcd45fc3"),
    "dependents": ("f1040--2025.pdf", "3d31c226df0d189ced80e039d01cf0f8820c1019681a0f0ca6264de277b7e982"),
    "rentals": ("f1040se--2025.pdf", "c5e2c8fa0ec5ee9153a0167734df634afe0ea8bb8483040766e5f4b1b12780f3"),
    "assets": ("f4562--2025.pdf", "c05f9d1f5e26b1b21e18b0a13adbbcd3d568bb9f3ca53bd7bba7c795c7799b4a"),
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
    to: str = ""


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

    def plural(self, n):
        return self.item if n == 1 else self.item[:-1] + "ies" if self.item.endswith("y") else self.item + "s"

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
    extra: dict = dfield(default_factory=dict)       # {form: more sheets printed after the screen's own}
    notes: dict = dfield(default_factory=dict)       # {grid key: [Note, ...]}
    routed: dict = dfield(default_factory=dict)      # {grid key: {(form, line): text}}, this grid's own share
    limitations: dict = dfield(default_factory=dict) # Form 8582 detail when the passive limits are figured
    state_wages: dict = dfield(default_factory=dict) # W-2 boxes 15-20: records, state entries, totals and trace


def _f(id, label, kind="text", col=0, **k):
    return Field(id, label, kind, col, **k)


def _money(id, label, col=0, **k):
    return Field(id, label, "money", col, **k)


OWNER = _f("owner", "Belongs to", "choice", choices=(("Taxpayer", ""), ("Spouse", "")))
STATE_WHY = ("State and local boxes are kept for a state return. For Schedule A line 5a enter the state income "
             "tax there; the sales tax choice and the SALT limit stay manual.")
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
_BOX12_WHERE = {  # routed codes go to Schedule 2 in _w2; the rest say where the preparer takes the amount
    **dict.fromkeys("ABMN", "Routed to Schedule 2 line 13."), "K": "Routed to Schedule 2 line 17k.",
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
        _money("3", "3 Social security wages", 100, why="Kept to check the excess social security credit with box 4; no line takes it directly."),
        _money("4", "4 Social security tax withheld", 100, to="Schedule 3 line 11"),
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
        _money("local_tax", "19 Local income tax"), _f("locality", "20 Locality name"),
        _f("return", "Selected state return key for the wage link (for example GA Form 500)")), "Add state or locality", 120),)),
), (("1040", "1a"), ("1040", "25a"), ("1040s2", "13"), ("1040s2", "p2:17k"), ("1040s3", "11")))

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

K1_LINES = (("1040", "2b"), ("1040", "3a"), ("1040", "3b"), ("1040", "7a"), ("1040s1", "5"))
_LIMITS = _money("allowed", "Loss allowed after the basis, at-risk and passive limits", to="Schedule E line 28 column (g) or (i)")
_TREAT = _f("treat", "Your part in the activity", "choice", 95,
            choices=(("Passive", "you did not materially participate"), ("Nonpassive", "you materially participated")))


def _coded(id, label, why):
    return Repeat(id, label, (_f("code", "Code"), _money("amount", "Amount", signed=True)), "Add code", why=why)


K1P = Grid("k1p", "K-1 from a partnership (Form 1065)", "partnership K-1", (
    ("Partnership and partner", (
        _f("payer", "B Partnership's name, address, city, state, and ZIP code", col=190), OWNER,
        _f("ein", "A Partnership's employer identification number"), _f("ptp", "D Publicly traded partnership (PTP)", "check",
            why="Losses from a PTP are limited separately; see Form 8582."),
        _f("tin", "E Partner's SSN or TIN"), _TREAT, _LIMITS,
        _money("prior", "Prior-year unallowed passive loss", to="Form 8582 Part I"),
        _money("magi", "Modified AGI for Form 8582 (optional; defaults to Form 1040 line 11a)", to="Form 8582 line 6"))),
    ("Part III, boxes 1 to 10", (
        _money("1", "1 Ordinary business income (loss)", 110, signed=True, to="Schedule E line 28"),
        _money("2", "2 Net rental real estate income (loss)", 110, signed=True, to="Schedule E line 28"),
        _money("3", "3 Other net rental income (loss)", 100, signed=True, to="Schedule E line 28"),
        _money("4a", "4a Guaranteed payments for services", why="Included in box 4c."),
        _money("4b", "4b Guaranteed payments for capital", why="Included in box 4c."),
        _money("4c", "4c Total guaranteed payments", 110, to="Schedule E line 28 column (k)"),
        _money("5", "5 Interest income", 90, to="Form 1040 line 2b"),
        _money("6a", "6a Ordinary dividends", 90, to="Form 1040 line 3b"), _money("6b", "6b Qualified dividends", 90, to="Form 1040 line 3a"),
        _money("6c", "6c Dividend equivalents", why="Used by a foreign partner only."),
        _money("7", "7 Royalties", why="Enter it as a royalty property on the rentals grid (Schedule E line 4)."),
        _money("8", "8 Net short-term capital gain (loss)", 100, signed=True, to="Schedule D line 5"),
        _money("9a", "9a Net long-term capital gain (loss)", 100, signed=True, to="Schedule D line 12"),
        _money("9b", "9b Collectibles (28%) gain (loss)", signed=True, to="Schedule D line 18 worksheet"),
        _money("9c", "9c Unrecaptured section 1250 gain", to="Schedule D line 19 worksheet"),
        _money("10", "10 Net section 1231 gain (loss)", signed=True, why="Enter it on Form 4797 line 2."))),
    ("Boxes 11 to 23", (
        _coded("11", "11 Other income (loss)", "Each code has its own line; see the partner's instructions."),
        _money("12", "12 Section 179 deduction", why="Limited on Form 4562 first; then Schedule E line 28 column (j)."),
        _coded("13", "13 Other deductions", "Each code has its own line; see the partner's instructions."),
        _coded("14", "14 Self-employment earnings (loss)", "Enter it on Schedule SE line 1a or 2."),
        _coded("15", "15 Credits", "Each credit has its own form."),
        _f("16", "16 Schedule K-3 is attached", "check", why="Foreign items are on Schedule K-3."),
        _coded("17", "17 Alternative minimum tax (AMT) items", "Used by Form 6251."),
        _coded("18", "18 Tax-exempt income and nondeductible expenses", "Changes the basis of the interest."),
        _coded("19", "19 Distributions", "Taxed only when cash is more than basis."),
        _coded("20", "20 Other information", "Each code has its own use, such as Form 8995 for section 199A items."),
        _money("21", "21 Foreign taxes paid or accrued", why="The credit is on Form 1116 or Schedule 3 line 1."),
        _f("22", "22 More than one activity for at-risk purposes", "check", why="Figure each activity separately."),
        _f("23", "23 More than one activity for passive activity purposes", "check", why="Figure each activity separately."))),
), K1_LINES)

K1S = Grid("k1s", "K-1 from an S corporation (Form 1120-S)", "S corporation K-1", (
    ("Corporation and shareholder", (
        _f("payer", "B Corporation's name, address, city, state, and ZIP code", col=190), OWNER,
        _f("ein", "A Corporation's employer identification number"), _f("tin", "E Shareholder's identifying number"),
        _f("share", "G Current year allocation percentage"), _TREAT, _LIMITS,
        _money("prior", "Prior-year unallowed passive loss", to="Form 8582 Part I"),
        _money("magi", "Modified AGI for Form 8582 (optional; defaults to Form 1040 line 11a)", to="Form 8582 line 6"))),
    ("Part III, boxes 1 to 9", (
        _money("1", "1 Ordinary business income (loss)", 110, signed=True, to="Schedule E line 28"),
        _money("2", "2 Net rental real estate income (loss)", 110, signed=True, to="Schedule E line 28"),
        _money("3", "3 Other net rental income (loss)", 100, signed=True, to="Schedule E line 28"),
        _money("4", "4 Interest income", 90, to="Form 1040 line 2b"),
        _money("5a", "5a Ordinary dividends", 90, to="Form 1040 line 3b"), _money("5b", "5b Qualified dividends", 90, to="Form 1040 line 3a"),
        _money("6", "6 Royalties", why="Enter it as a royalty property on the rentals grid (Schedule E line 4)."),
        _money("7", "7 Net short-term capital gain (loss)", 100, signed=True, to="Schedule D line 5"),
        _money("8a", "8a Net long-term capital gain (loss)", 100, signed=True, to="Schedule D line 12"),
        _money("8b", "8b Collectibles (28%) gain (loss)", signed=True, to="Schedule D line 18 worksheet"),
        _money("8c", "8c Unrecaptured section 1250 gain", to="Schedule D line 19 worksheet"),
        _money("9", "9 Net section 1231 gain (loss)", signed=True, why="Enter it on Form 4797 line 2."))),
    ("Boxes 10 to 19", (
        _coded("10", "10 Other income (loss)", "Each code has its own line; see the shareholder's instructions."),
        _money("11", "11 Section 179 deduction", why="Limited on Form 4562 first; then Schedule E line 28 column (j)."),
        _coded("12", "12 Other deductions", "Each code has its own line; see the shareholder's instructions."),
        _coded("13", "13 Credits", "Each credit has its own form."),
        _f("14", "14 Schedule K-3 is attached", "check", why="Foreign items are on Schedule K-3."),
        _coded("15", "15 Alternative minimum tax (AMT) items", "Used by Form 6251."),
        _coded("16", "16 Items affecting shareholder basis", "Used by Form 7203."),
        _coded("17", "17 Other information", "Each code has its own use, such as Form 8995 for section 199A items."),
        _f("18", "18 More than one activity for at-risk purposes", "check", why="Figure each activity separately."),
        _f("19", "19 More than one activity for passive activity purposes", "check", why="Figure each activity separately."))),
), K1_LINES)

K1T = Grid("k1t", "K-1 from an estate or trust (Form 1041)", "estate or trust K-1", (
    ("Estate or trust and beneficiary", (
        _f("payer", "B Estate's or trust's name", col=190), OWNER, _f("ein", "A Estate's or trust's employer identification number"),
        _f("fiduciary", "C Fiduciary's name, address, city, state, and ZIP code"), _f("tin", "F Beneficiary's identifying number"), _TREAT,
        _money("allowed", "Loss allowed after the basis, at-risk and passive limits", to="Schedule E line 33 column (c) or (e)"),
        _money("prior", "Prior-year unallowed passive loss", to="Form 8582 Part I"),
        _money("magi", "Modified AGI for Form 8582 (optional; defaults to Form 1040 line 11a)", to="Form 8582 line 6"))),
    ("Part III, boxes 1 to 8", (
        _money("1", "1 Interest income", 90, to="Form 1040 line 2b"),
        _money("2a", "2a Ordinary dividends", 90, to="Form 1040 line 3b"), _money("2b", "2b Qualified dividends", 90, to="Form 1040 line 3a"),
        _money("3", "3 Net short-term capital gain", 100, signed=True, to="Schedule D line 5"),
        _money("4a", "4a Net long-term capital gain", 100, signed=True, to="Schedule D line 12"),
        _money("4b", "4b 28% rate gain", signed=True, to="Schedule D line 18 worksheet"),
        _money("4c", "4c Unrecaptured section 1250 gain", to="Schedule D line 19 worksheet"),
        _money("5", "5 Other portfolio and nonbusiness income", 110, to="Schedule E line 33 column (f)"),
        _money("6", "6 Ordinary business income", 100, signed=True, to="Schedule E line 33"),
        _money("7", "7 Net rental real estate income", 100, signed=True, to="Schedule E line 33"),
        _money("8", "8 Other rental income", 90, signed=True, to="Schedule E line 33"))),
    ("Boxes 9 to 14", (
        _coded("9", "9 Directly apportioned deductions", "Enter the allowed amount on Schedule E line 33."),
        _money("10", "10 Estate tax deduction", why="Enter it on Schedule A line 16."),
        _coded("11", "11 Final year deductions", "Each code has its own line; see the beneficiary's instructions."),
        _coded("12", "12 Alternative minimum tax adjustment", "Used by Form 6251."),
        _coded("13", "13 Credits and credit recapture", "Each credit has its own form."),
        _coded("14", "14 Other information", "Each code has its own use."))),
), K1_LINES)

DEPENDENTS = Grid("dependents", "Dependents", "dependent", (
    ("Form 1040 dependents", (
        _f("first", "(1) First name", col=130, to="Form 1040"), _f("last", "(2) Last name", col=130, to="Form 1040"),
        _f("ssn", "(3) SSN", col=100, to="Form 1040"), _f("relationship", "(4) Relationship", col=110, to="Form 1040"),
        _f("lived", "(5)(a) Lived with you more than half of 2025", "check", 120, to="Form 1040"),
        _f("us", "(5)(b) And in the U.S.", "check", 75, to="Form 1040"),
        _f("student", "(6) Full-time student", "check", 75, to="Form 1040"),
        _f("disabled", "(6) Permanently and totally disabled", "check", 95, to="Form 1040"),
        _f("ctc", "(7) Child tax credit", "check", 80, to="Form 1040"),
        _f("odc", "(7) Credit for other dependents", "check", 95, to="Form 1040"))),
    ("Kept with the client", (
        _f("born", "Date of birth", "date", why="Not printed on Form 1040. Use it to check the credits."),
        _f("months", "Months lived with you in 2025", why="Not printed on Form 1040. Used by Schedule EIC line 6."))),
))

_EXPENSES = (("5", "Advertising"), ("6", "Auto and travel"), ("7", "Cleaning and maintenance"), ("8", "Commissions"), ("9", "Insurance"),
             ("10", "Legal and other professional fees"), ("11", "Management fees"), ("12", "Mortgage interest paid to banks, etc."),
             ("13", "Other interest"), ("14", "Repairs"), ("15", "Supplies"), ("16", "Taxes"), ("17", "Utilities"),
             ("18", "Depreciation expense or depletion"), ("19", "Other"))
RENTALS = Grid("rentals", "Rentals and royalties", "property", (
    ("Property", (
        _f("address", "1a Physical address", col=200, to="Schedule E"),
        _f("type", "1b Type", "choice", 60, to="Schedule E", choices=(
            ("1", "Single Family Residence"), ("2", "Multi-Family Residence"), ("3", "Vacation/Short-Term Rental"), ("4", "Commercial"),
            ("5", "Land"), ("6", "Royalties"), ("7", "Self-Rental"), ("8", "Other"))),
        _f("days", "2 Fair Rental Days", col=70, to="Schedule E"), _f("personal", "2 Personal Use Days", col=75, to="Schedule E"),
        _f("qjv", "2 QJV", "check", to="Schedule E"), _f("other_type", "1b Type 8 (other), describe", to="Schedule E"))),
    ("Income", (_money("3", "3 Rents received", 100, to="Schedule E line 3"), _money("4", "4 Royalties received", 100, to="Schedule E line 4"))),
    ("Expenses", tuple(_money(n, f"{n} {label}", to="Schedule E line " + n) for n, label in _EXPENSES)
     + (_f("19_text", "19 Other (list)", to="Schedule E line 19"),)),
    ("Result", (
        _f("20", "20 Total expenses", "computed", 100), _f("21", "21 Income or (loss)", "computed", 100),
        _money("22", "22 Deductible rental real estate loss after limitation, if any, on Form 8582", 120, to="Schedule E line 22"),
        _f("active", "Active participation in this rental", "check", to="Form 8582"),
        _f("participation", "Active participation in this rental", "choice",
           choices=(("Active", "active participation"), ("Passive", "no active participation")), to="Form 8582"),
        _money("prior", "Prior-year unallowed passive loss", to="Form 8582 Part I"),
        _money("magi", "Modified AGI for Form 8582 (optional; defaults to Form 1040 line 11a)", to="Form 8582 line 6"))),
), (("1040s1", "5"),))

_CLASSES = (("3", "3-year property"), ("5", "5-year property"), ("7", "7-year property"), ("10", "10-year property"),
            ("15", "15-year property"), ("20", "20-year property"))
ASSETS = Grid("assets", "Assets for depreciation", "asset", (
    ("Asset", (
        _f("description", "Description of property", col=190), _f("activity", "Business or activity", col=120, to="Form 4562"),
        _f("placed", "Date placed in service", "date", 100), _money("cost", "Cost or other basis", 110, to="Form 4562"),
        _f("percent", "Business use %", col=75, to="Form 4562"), _f("class", "Recovery period", "choice", 85, choices=_CLASSES, to="Form 4562"),
        _f("convention", "Convention", "choice", 90, to="Form 4562", choices=(
            ("HY", "half-year"), ("Q1", "mid-quarter, placed in service January to March"), ("Q2", "mid-quarter, April to June"),
            ("Q3", "mid-quarter, July to September"), ("Q4", "mid-quarter, October to December"))),
        _money("s179", "Section 179 elected cost", 100, why="It lowers the MACRS basis here. The deduction is limited in Form 4562 Part I; "
               "complete lines 1 to 12 there."),
        _money("special", "Special depreciation allowance", 100, to="Form 4562 line 14"),
        _f("macrs", "MACRS depreciation for 2025", "computed", 110))),
    ("Other facts", (
        _money("prior", "Depreciation allowed before 2025", to="Form 4797 line 22"),
        _f("disposed", "Date disposed of", "date"),
        _money("proceeds", "Sales price (Form 4797 line 20)", to="Form 4797 line 20"),
        _money("expense", "Expense of sale", to="Form 4797 line 21"),
        _f("section", "Recapture section", "choice", choices=(("1245", "section 1245 property"), ("1250", "section 1250 property")),
           to="Form 4797 Part III"),
        _f("reviewed", "Disposal reviewed", "check"),
        _money("book", "Book depreciation for 2025", to="Fixed-asset ledger book schedule"))),
), (("4797", "13"), ("4797", "6")))

_SPLIT = {"Whole amount": "all", "Dollars": "dollars", "Percent": "percent", "Resident days": "days"}
_STATUS = {"Full-year resident": "resident", "Part-year resident": "part_year_resident", "Nonresident": "nonresident"}
ITEMS = Grid("items", "Federal, state and local items", "item", (
    ("The document and the amount", (
        _f("document", "Document or payer", col=170, to="Names the source in the trace"), _f("box", "Box or line on it", col=90, to="Names the source in the trace"),
        _f("kind", "Kind", "choice", 90, to="The rules for the split",
           choices=tuple((k, "") for k in item_allocation.KINDS)),
        _f("applies", "Where it applies", "choice", 150, to="Federal, state or local returns",
           choices=tuple((k, "") for k in item_allocation.APPLIES)),
        _money("amount", "Amount", 110, signed=True, to="The federal line and state boxes chosen in this row"))),
    ("Federal line", (
        _f("form", "Federal form", "choice", 80, to="The federal line this item fills", choices=(
            ("1040", "Form 1040"), ("1040s1", "Schedule 1"), ("1040s2", "Schedule 2"), ("1040s3", "Schedule 3"),
            ("1040sa", "Schedule A"), ("1040sc", "Schedule C"))),
        _f("line", "Federal line", col=80, to="The federal line this item fills"))),
    ("States and localities, one row for each", (Repeat("states", "State and local shares", (
        _f("state", "State"), _f("locality", "City, county or school district"),
        _f("status", "Filer's status there", "choice", choices=tuple((k, "") for k in _STATUS)),
        _f("split", "Split by", "choice", choices=tuple((k, "") for k in _SPLIT)),
        _f("value", "Dollars, percent or days"),
        _f("form", "State form (for example NY IT-203)"), _f("line", "Box on that state screen")), "Add state or locality", 180,
        to="The state boxes chosen in each entry"),)),
))
GRIDS = {g.key: g for g in (W2, R1099, SALES, INT, DIV, NEC, K1P, K1S, K1T, DEPENDENTS, RENTALS, ASSETS, ITEMS)}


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
        raise refuse("Entry grid", "Amount", f"{raw!r} is not an amount.",
                     "Type an amount such as 1234.50 or 1,234.50; leave the cell blank if there is no amount.") from None
    if not value.is_finite() or value.as_tuple().exponent < -2 or "e" in body.lower():
        raise refuse("Entry grid", "Amount", f"{raw!r} is not an amount with at most two decimals.",
                     "Type an amount with no more than two decimals and no exponent.")
    if abs(value) >= Decimal("1e12"):
        raise refuse("Entry grid", "Amount", f"{raw!r} is too large.",
                     "Enter an amount smaller than 1,000,000,000,000.")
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
    from taxora.diagnostics import refuse
    grid = GRIDS[key]
    parts = {p.id: p for p in grid.parts}
    if not isinstance(rows, (list, tuple)) or len(rows) > MAX_ROWS:
        raise refuse(grid.title, "Rows", f"at most {MAX_ROWS} rows.",
                     "Use no more than 2000 rows; put the remaining entries on another workpaper.")
    out = []
    for row in rows:
        if grid.key == "rentals" and "active_participation" in row and "active" not in row:
            row = {**row, "active": row["active_participation"]}
            row.pop("active_participation")
        unknown = set(row) - set(parts)
        if unknown:
            raise refuse(grid.title, "Columns", f"unknown field {sorted(unknown)[0]!r}.",
                         "Use the grid's column names; reload the grid, then enter the row again.")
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
        if part.id == "states" and item.get("split"):
            place = f"{item.get('state', '')} {item.get('locality', '')}".strip()
            unit = {"Percent": "%", "Resident days": " days"}.get(item["split"], "")
            values = [place, "all" if item["split"] == "Whole amount" else f"{item.get('value', '').rstrip('% ')}{unit}"]
        elif part.id == "states":
            tax = "+".join(item[k] for k in ("tax", "local_tax") if item.get(k))
            values = [item.get("state") or item.get("locality", ""), tax]
        texts.append(" ".join(v for v in values if v))
    return "; ".join(texts)


def cell(part, row):
    if isinstance(part, Repeat):
        return summary(part, row)
    if part.kind == "computed":
        try:
            if part.id in ("20", "21"):
                spent = sum((number(row.get(n)) or 0 for n, _t in _EXPENSES), Decimal(0))
                income = sum((number(row.get(n)) or 0 for n in ("3", "4")), Decimal(0))
                return "" if is_blank(row) else f"{spent if part.id == '20' else income - spent:.2f}"
            if part.id == "macrs":
                made = _macrs(row)
                return "" if made is None else f"{made[1]:.2f}"
            values = [number(row.get(k)) for k in ("proceeds", "cost", "adjustment")]
        except ValueError:
            return ""
        if values[0] is None or values[1] is None:
            return ""
        return f"{values[0] - values[1] + (values[2] or 0):.2f}"
    return row.get(part.id, "")


def _macrs(row):
    """(basis, 2025 deduction) from taxora.macrs, or None while the row cannot be figured."""
    from taxora.macrs import schedule
    placed, cost = parse_date(row.get("placed", "")), number(row.get("cost"))
    if placed is None or cost is None or row.get("class") not in dict(_CLASSES) or row.get("disposed") or not row.get("convention"):
        return None
    try:
        percent = Decimal(row.get("percent") or "100")
    except InvalidOperation:
        return None
    if not percent.is_finite() or not 0 < percent <= 100:
        return None
    # The basis after the section 179 and special allowance amounts (Form 4562 instructions, line 19 column (c)).
    basis = (cost * percent / 100).quantize(CENT) - (number(row.get("s179")) or 0) - (number(row.get("special")) or 0)
    if basis < 0:
        return None
    convention = {"HY": "half_year"}.get(row["convention"], "mid_quarter_" + row["convention"].lower())
    year = YEAR - placed.year + 1
    amount = next((r["amount"] for r in schedule(basis, int(row["class"]), convention) if r["recovery_year"] == year), Decimal(0)) if basis else Decimal(0)
    return basis, Decimal(amount)


def totals(key, rows):
    """{column id: total text} for the money columns; '' when an entry in the column cannot be read."""
    out = {}
    for part in GRIDS[key].columns:
        if isinstance(part, Repeat) or part.kind not in ("money", "computed"):
            continue
        if key == "items":                      # income, credits and withholding don't add to one meaningful total
            out[part.id] = ""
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
    from taxora.diagnostics import refuse
    rows = []
    for number_, line in enumerate(table, 1):
        if any(c.strip() for c in line[len(order):]):
            raise refuse(grid.title, "Paste",
                         f"Pasted row {number_} has more cells than the grid has columns to the right. Nothing was pasted.",
                         "Remove the extra cells, or paste from the first empty column to the right.")
        rows.append({name: value for name, value in zip(order, line) if name and value.strip()})
    if len(rows) > MAX_ROWS:
        raise refuse(grid.title, "Paste", f"At most {MAX_ROWS} rows can be pasted. Nothing was pasted.",
                     "Paste no more than 2000 rows at a time; existing rows are unchanged.")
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
            if code in ("A", "B", "M", "N", "K"):       # routed to Schedule 2 in _w2
                continue
            out.append(Note(i, "box12", f"Code {code}: {BOX12.get(code, '')}. " + _BOX12_WHERE.get(code, "No line takes it."),
                            "unused"))
    return out


def _amt(row, name):
    return number(row.get(name)) or Decimal(0)


def _sum(rows, *names):
    return sum((_amt(r, n) for r in rows for n in names), Decimal(0))


def _box12_total(rows, codes):
    return sum((_amt(item, "amount") for row in rows for item in row.get("box12", ()) if item.get("code") in codes),
               Decimal(0))


def _excess_ss(rows, notes):
    """Schedule 3 line 11 credit when two or more employers withheld social security tax over the 2025 wage base.

    Same rule as taxora.individual_payroll: cap each employer's box 4 at $10,918.20 (6.2% of the $176,100
    wage base), then subtract one maximum when there is more than one employer and total box 3 wages are
    over the wage base. An employer that withheld more than the maximum is reported for correction, not
    claimed on Schedule 3 line 11.
    """
    from taxora.individual_payroll import SS_BASE, SS_MAX
    wage_base, max_tax = Decimal(SS_BASE) / 100, Decimal(SS_MAX) / 100
    groups, missing = {}, False
    for row in rows:
        wages, withheld = _amt(row, "3"), _amt(row, "4")
        if not wages and not withheld:
            continue
        employer = (row.get("ein") or row.get("employer") or "").strip().casefold()
        if not employer:
            missing = True
            continue
        owner = "Spouse" if str(row.get("owner") or "").casefold() == "spouse" else "Taxpayer"
        seen = groups.setdefault(owner, {}).setdefault(employer, [Decimal(0), Decimal(0)])
        seen[0] += wages
        seen[1] += withheld
    if missing:
        notes.append(Note(-1, "4", "Enter each employer's EIN or name so the excess social security credit can be checked.", "check"))
    credit = Decimal(0)
    for owner, employers in groups.items():
        wages = sum((v[0] for v in employers.values()), Decimal(0))
        capped = sum((min(max_tax, v[1]) for v in employers.values()), Decimal(0))
        over = sum((max(Decimal(0), v[1] - max_tax) for v in employers.values()), Decimal(0))
        if over:
            notes.append(Note(-1, "4", f"{owner}: one employer withheld more than {max_tax:.2f} of social security tax. "
                              "Ask the employer for a correction; Schedule 3 line 11 does not take that amount.", "check"))
        if len(employers) > 1 and wages > wage_base:
            credit += max(Decimal(0), capped - max_tax)
    return credit


def _w2(rows, notes):
    regular = []
    for i, row in enumerate(rows):
        if row.get("statutory"):
            notes.append(Note(i, "1", "Statutory employee: box 1 goes on Schedule C line 1, not line 1a. Enter it there.", "unused"))
        else:
            regular.append(row)
    return {("1040", "1a"): _sum(regular, "1"), ("1040", "25a"): _sum(rows, "2"),
            ("1040s2", "13"): _box12_total(rows, ("A", "B", "M", "N")),
            ("1040s2", "p2:17k"): _box12_total(rows, ("K",)),
            ("1040s3", "11"): _excess_ss(rows, notes)}


def _w2_state_wages(rows, notes):
    """W-2 boxes 15-20 in the existing state structures: wage-link records, state entries and totals.

    ``records`` use the reviewed record shape of taxora.wage_links.wages; a state row needs its
    selected state return key (for example GA Form 500) in the row's ``return`` field before the
    wage link can use it.  ``entries`` maps those selected state keys to the state-entry fields
    (withholding, and NYC/Yonkers local withholding for NY IT-201).  ``by_state`` keeps every
    box 16-19 total and ``trace`` keeps the box 15 state ID and locality for the workpaper.
    """
    records, entries, by_state, trace = [], {}, {}, []
    from taxora.wage_links import DESTINATIONS
    unsupported = []
    for i, row in enumerate(rows):
        state_rows = row.get("states") or []
        if not state_rows:
            continue
        rec_states = []
        for s in state_rows:
            code = str(s.get("state") or "").strip().upper()
            if not code:
                notes.append(Note(i, "states", "W-2 state/local row needs box 15 state code before it can reach a state return.", "check"))
                continue
            if not re.fullmatch(r"[A-Z]{2}", code):
                notes.append(Note(i, "states", f"W-2 box 15 state code {code!r} is not two letters.", "check"))
                continue
            wages, tax = _amt(s, "wages"), _amt(s, "tax")
            local_wages, local_tax = _amt(s, "local_wages"), _amt(s, "local_tax")
            state_id = str(s.get("state_id") or "").strip()
            locality = str(s.get("locality") or "").strip()
            dest = str(s.get("return") or "").strip()
            supported_dest = dest in DESTINATIONS
            rec = {"box15": code, "box16": f"{wages:.2f}", "box17": f"{tax:.2f}"}
            if dest and supported_dest:
                rec["return"] = dest
            if local_tax:
                if dest == "NY IT-201" and locality.lower() in ("nyc", "yonkers"):
                    rec["local"] = {("NYC" if locality.lower() == "nyc" else "Yonkers"): f"{local_tax:.2f}"}
                else:
                    unsupported.append({"row": i + 1, "box15": code, "kind": "local",
                                        "destination": dest or None, "locality": locality or None,
                                        "amount": f"{local_tax:.2f}"})
                    notes.append(Note(i, "states",
                        f"Local income tax of {local_tax:.2f} for {locality or 'the locality'} is not a supported local "
                        "withholding destination (only New York City and Yonkers withholding links to NY IT-201). "
                        "It is kept in the state totals and trace; enter box 19 on the state screen.", "check"))
            rec_states.append(rec)
            bucket = by_state.setdefault(code, {"state": code, "state_ids": [], "box16": Decimal(0), "box17": Decimal(0),
                                                "box18": Decimal(0), "box19": Decimal(0)})
            if state_id and state_id not in bucket["state_ids"]:
                bucket["state_ids"].append(state_id)
            bucket["box16"] += wages
            bucket["box17"] += tax
            bucket["box18"] += local_wages
            bucket["box19"] += local_tax
            trace.append({"row": i + 1, "box15": code, **({"state_id": state_id} if state_id else {}),
                          "box16": f"{wages:.2f}", "box17": f"{tax:.2f}", "box18": f"{local_wages:.2f}",
                          "box19": f"{local_tax:.2f}", **({"locality": locality} if locality else {}),
                          **({"state_return": dest} if dest else {})})
            if dest and not supported_dest:
                unsupported.append({"row": i + 1, "box15": code, "kind": "state",
                                    "destination": dest, "locality": locality or None,
                                    "amount": f"{tax:.2f}"})
                notes.append(Note(i, "states",
                    f"State return key {dest!r} is not a supported state withholding destination "
                    "(taxora.wage_links.DESTINATIONS). Box 17 is kept in the state totals and trace; "
                    "select a supported return key or enter box 17 on the state screen.", "check"))
            if dest and supported_dest:
                field = DESTINATIONS[dest]
                target = entries.setdefault(dest, {})
                target[field] = target.get(field, Decimal(0)) + tax
                if rec.get("local") and dest == "NY IT-201":
                    for place, text in rec["local"].items():
                        key = place.lower() + "_withholding"
                        target[key] = target.get(key, Decimal(0)) + Decimal(text)
        if rec_states:
            records.append({"id": str(row.get("ein") or row.get("employer") or f"W-2 row {i + 1}"), "year": YEAR,
                            "box1": f"{_amt(row, '1'):.2f}", "box2": f"{_amt(row, '2'):.2f}",
                            "states": rec_states, "reviewed": True})
    fmt = lambda d: {k: (f"{v:.2f}" if isinstance(v, Decimal) else v) for k, v in d.items()}
    return {"records": records, "entries": {k: fmt(v) for k, v in entries.items()},
            "by_state": {k: {**fmt(v), "state_ids": list(v["state_ids"])} for k, v in by_state.items()},
            "trace": trace, "unsupported": unsupported}


w2_state_wages = _w2_state_wages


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


def _schedule_d(rows, div, typed, feeds, notes, short=Decimal(0), long=Decimal(0), sec1250=Decimal(0), rate28=Decimal(0), where=None):
    from taxora.form8949 import LONG, SHORT, box_totals
    from taxora.form8949_print import sheets
    from taxora.schedule_d_1040 import schedule_d
    mine = notes.setdefault(where or ("8949" if rows else "1099div"), [])
    distributions = _sum(div, "2a")
    leaf = {n: typed.get(("1040sd", n)) or "0" for n in ("4", "5", "6", "11", "12", "13", "14")}
    other_d = any(number(v) for v in leaf.values())
    if not rows and not other_d and not _sum(div, "2b", "2c", "2d") and not (short or long or sec1250 or rate28):
        if distributions:
            feeds[("1040", "7a")] = distributions
            mine.append(Note(-1, "2a", "Schedule D is not needed for these distributions alone. Check the box on line 7b.", "check"))
        return None
    if distributions and number(leaf["13"]):
        mine.append(Note(-1, "2a", "Schedule D line 13 is typed; the 1099-DIV box 2a total was not added to it.", "check"))
    elif distributions:
        leaf["13"] = f"{distributions:.2f}"
    for n, amount in (("5", short), ("12", long)):
        if amount and number(leaf[n]):
            mine.append(Note(-1, "", f"Schedule D line {n} is typed; the K-1 capital gains were not added to it.", "check"))
        elif amount:
            leaf[n] = f"{amount:.2f}"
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
    if made["questions"].get("17") == "yes" and (_sum(div, "2b", "2d") or sec1250 or rate28):
        made = schedule_d(**args, section_1250={"reported_other": f"{_sum(div, '2b') + sec1250:.2f}"},
                          rate_28={"reported_collectibles": f"{_sum(div, '2d') + rate28:.2f}"})
    lines = made["lines"]
    page = {}
    for box, total in box_totals(engine_rows).items():
        line = SHORT.get(box) or LONG[box]
        for n, column in enumerate(("proceeds", "cost", "adjustment", "gain")):
            name = ("1040sd", f"w{_D_ROWS[line] + n}")
            page[name] = page.get(name, Decimal(0)) + Decimal(total[column])
    for n in ("5", "12"):
        if number(leaf[n]):
            page[("1040sd", n)] = leaf[n]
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


# K-1 boxes by kind: partnership, S corporation, estate or trust.
_K1 = {
    "k1p": {"interest": "5", "ordinary": "6a", "qualified": "6b", "short": "8", "long": "9a", "rate28": "9b", "sec1250": "9c"},
    "k1s": {"interest": "4", "ordinary": "5a", "qualified": "5b", "short": "7", "long": "8a", "rate28": "8b", "sec1250": "8c"},
    "k1t": {"interest": "1", "ordinary": "2a", "qualified": "2b", "short": "3", "long": "4a", "rate28": "4b", "sec1250": "4c"},
}


_PASSIVE_FORMS = {
    "rentals": "Schedule E line 22",
    "k1p": "Schedule E line 28(g)",
    "k1s": "Schedule E line 28(g)",
    "k1t": "Schedule E line 33",
}


def _filing_status(typed):
    """Filing status from the 1040 screen check boxes, or an explicit Form 8582 answer."""
    picked = [status for (form, line, status) in (
        ("1040", "cb8", "single"), ("1040", "cb9", "hoh"), ("1040", "cb10", "mfj"),
        ("1040", "cb11", "qss"), ("1040", "cb12", "mfs"))
        if typed.get((form, line)) or typed.get((form, "p1:" + line))]
    if len(picked) == 1:
        return picked[0]
    for key in (("8582", "filing_status"), ("form8582", "filing_status"), ("passive", "filing_status")):
        value = str(typed.get(key) or "").strip().lower()
        if value in ("single", "mfj", "mfs", "hoh", "qss"):
            return value
    return None


def _passive_magi(typed, rows):
    """Reviewed modified AGI for Form 8582: row facts, explicit answer, or Form 1040 line 11a."""
    values = set()
    for row in rows:
        if row.get("magi"):
            try:
                value = number(row["magi"])
            except ValueError:
                return None
            if value is None or value < 0:
                return None
            values.add(value)
    if len(values) > 1:
        return None
    if values:
        return values.pop()
    for key in (("8582", "magi"), ("form8582", "magi"), ("passive", "magi")):
        if typed.get(key):
            try:
                value = number(typed[key])
            except ValueError:
                return None
            return None if value is None or value < 0 else value
    for key in (("1040", "11a"), ("1040", "p1:11a"), ("1040", "11"), ("1040", "p1:11")):
        if typed.get(key):
            try:
                value = number(typed[key])
            except ValueError:
                return None
            return None if value is None or value < 0 else value
    return None


def _k1_parts(key, row):
    """(gain, loss) from the business and rental boxes of a K-1 row."""
    boxes = ("6", "7", "8") if key == "k1t" else ("1", "2", "3")
    amounts = [_amt(row, n) for n in boxes]
    return sum(a for a in amounts if a > 0), -sum(a for a in amounts if a < 0)


def _passive_limits(shown, typed, notes):
    """Form 8582 limits for passive losses when the reviewed facts are complete.

    The reviewed facts are: filing status, modified AGI (Form 8582 line 6),
    active participation for each rental (participation or active fact) and any
    prior-year unallowed loss.  A manual allowed amount or line 22 keeps the
    manual path for every passive loss on the grid.  Returns ({key: (grid, row) -> allowed},
    a detail dictionary for Result.limitations).
    """
    from taxora.form8582 import Form8582Error
    from taxora.form8582_allocation import allocate_8582
    limits, info = {}, {}
    activities, losses, manual = [], [], False

    def rental_activity(i, row, amount):
        part = str(row.get("participation") or "").strip().lower()
        active_flag = bool(row.get("active") or row.get("active_participation"))
        if active_flag and part in ("passive", "no"):
            kind = None
        elif active_flag or part in ("active", "yes"):
            kind = "rental"
        elif part in ("passive", "no"):
            kind = "other"
        else:
            kind = None
        return {"grid": "rentals", "i": i, "row": row, "name": str(row.get("address") or f"Property {i + 1}"),
                "kind": kind, "amount": amount, "prior": _amt(row, "prior") if amount < 0 else Decimal(0),
                "field": "22", "is_loss": amount < 0}

    for i, row in enumerate(shown["rentals"]):
        if is_blank(row):
            continue
        try:
            amount = number(cell(RENTALS.part("21"), row))
        except (ValueError, InvalidOperation):
            continue
        if not amount:
            continue
        activity = rental_activity(i, row, amount)
        if amount < 0:
            if row.get("22"):
                manual = True
                continue
            losses.append(activity)
        activities.append(activity)
    for key in ("k1p", "k1s", "k1t"):
        for i, row in enumerate(shown[key]):
            gain, loss = _k1_parts(key, row)
            if not (gain or loss) or row.get("treat") != "Passive":
                continue
            amount = -loss if loss else gain
            activity = {"grid": key, "i": i, "row": row, "name": str(row.get("payer") or f"K-1 {i + 1}"),
                        "kind": "other", "amount": amount, "prior": _amt(row, "prior") if loss else Decimal(0),
                        "field": "allowed", "is_loss": bool(loss)}
            if loss:
                if row.get("allowed"):
                    manual = True
                    continue
                losses.append(activity)
            activities.append(activity)
    if not losses or manual:
        return limits, info
    status = _filing_status(typed)
    magi = _passive_magi(typed, shown["rentals"] + shown["k1p"] + shown["k1s"] + shown["k1t"])
    if status is None or magi is None or any(c["kind"] is None for c in activities):
        return limits, info
    rows_for_engine = []
    for n, c in enumerate(activities):
        c["limit_name"] = f"{c['grid']} {c['i'] + 1}: {c['name']}"
        rows_for_engine.append({"name": c["limit_name"], "kind": c["kind"],
                                "current": f"{c['amount']:.2f}", "prior": f"{c['prior']:.2f}",
                                "form": _PASSIVE_FORMS[c["grid"]]})
    lived_with_spouse = False
    if status == "mfs":
        lived_with_spouse = not bool(typed.get(("1040", "cb51")) or typed.get(("1040", "p1:cb51")))
    try:
        result = allocate_8582(filing_status=status, magi=f"{magi:.2f}", activities=rows_for_engine,
                               lived_with_spouse=lived_with_spouse)
    except (Form8582Error, ValueError, ArithmeticError) as exc:
        for c in losses:
            notes[c["grid"]].append(Note(c["i"], c["field"],
                f"Form 8582 could not limit this passive loss: {exc} Enter the allowed amount by hand or correct the passive facts.",
                "check"))
        return limits, info
    part8 = {row["name"]: row for row in result.get("part8", [])}
    detail = []
    for c in losses:
        if result.get("all_allowed"):
            allowed, suspended = -c["amount"] + c["prior"], Decimal(0)
        else:
            row = part8.get(c["limit_name"])
            if row is None:
                continue
            allowed, suspended = Decimal(row["col_c"]), Decimal(row["col_b"])
        limits[(c["grid"], c["i"])] = allowed
        detail.append({"grid": c["grid"], "row": c["i"] + 1, "name": c["name"], "kind": c["kind"],
                       "current": f"{c['amount']:.2f}", "prior": f"{c['prior']:.2f}",
                       "allowed": f"{allowed:.2f}", "suspended": f"{suspended:.2f}"})
        notes[c["grid"]].append(Note(c["i"], c["field"],
            f"Form 8582 limited this passive loss: {-c['amount']:.2f} current loss, {allowed:.2f} allowed, "
            f"{suspended:.2f} suspended. Review Form 8582 before filing.", "check"))
    if detail:
        info = {"filing_status": status, "magi": f"{magi:.2f}", "line3": result.get("line3"),
                "line9": result.get("line9"), "unallowed": result.get("unallowed"),
                "all_allowed": bool(result.get("all_allowed")), "activities": detail}
    return limits, info

def _k1_activity(shown, notes, limits=None):
    """Schedule E Part II and III columns for each K-1 with business or rental amounts; None for a K-1 still missing a fact."""
    limits = limits or {}
    out = {"k1p": [], "k1s": [], "k1t": []}
    for key in out:
        for i, row in enumerate(shown[key]):
            gain, loss = _k1_parts(key, row)
            fixed = _amt(row, "5" if key == "k1t" else "4c") if key != "k1s" else Decimal(0)
            if not (gain or loss or fixed):
                continue
            passive = row.get("treat") == "Passive"
            if (gain or loss) and not row.get("treat"):
                notes[key].append(Note(i, "treat", "Choose passive or nonpassive. This K-1's business income is not on the return yet.",
                                       "check"))
                continue
            auto = (key, i) in limits
            allowed = limits.get((key, i))
            if not auto:
                allowed = number(row.get("allowed"))
            if loss and allowed is None:
                notes[key].append(Note(i, "allowed", f"The K-1 shows a loss of {loss:.2f}. Enter the loss allowed after the limits (0 if "
                                       "none), or complete the reviewed Form 8582 facts (filing status, modified AGI and prior-year "
                                       "unallowed loss). This K-1's business income is not on the return yet.", "check"))
                continue
            limit = loss + (_amt(row, "prior") if auto else Decimal(0))
            if (allowed or 0) > limit:
                notes[key].append(Note(i, "allowed", "The loss allowed cannot be more than the loss on the K-1"
                                       + (" plus the prior-year unallowed loss." if auto else "."), "check"))
                continue
            allowed = allowed or Decimal(0)
            out[key].append({"name": row.get("payer") or "Name not entered", "type": "P" if key == "k1p" else "S", "ein": row.get("ein", ""),
                             "g": allowed if passive else Decimal(0), "h": gain if passive else Decimal(0),
                             "i": Decimal(0) if passive else allowed, "k": fixed + (Decimal(0) if passive else gain)})
    return out

def _schedule_e(rentals, activity, typed, notes, extra, limits=None):
    """Schedule E lines 1 to 41 from the rentals and K-1 grids; totals from taxora.schedule_e."""
    from taxora.schedule_e import schedule_e_part1, schedule_e_total
    limits = limits or {}
    page, held = {}, False
    share = {"rentals": {}, "k1p": {}, "k1s": {}, "k1t": {}}
    for i, row in enumerate(rentals):
        if is_blank(row):
            continue
        loss = -number(cell(RENTALS.part("21"), row))
        auto22 = limits.get(("rentals", i))
        prior = _amt(row, "prior")
        if auto22 is None:
            if loss > 0 and not row.get("22"):
                notes["rentals"].append(Note(i, "22", f"This property lost {loss:.2f}. Enter the loss allowed on line 22 after the at-risk and "
                                             "passive limits (0 if none), or complete the reviewed Form 8582 facts (filing status, modified "
                                             "AGI and active participation). No property is on the return until then.", "check"))
                held = True
            if loss <= 0 and _amt(row, "22"):
                notes["rentals"].append(Note(i, "22", "Line 22 is only for a loss. Clear it.", "check"))
                held = True
            elif row.get("22") and _amt(row, "22") > loss > 0:
                notes["rentals"].append(Note(i, "22", "Line 22 cannot be more than the loss on line 21.", "check"))
                held = True
        elif auto22 > loss + prior:
            notes["rentals"].append(Note(i, "22", "The Form 8582 allowed loss cannot be more than the current and prior-year losses.", "check"))
            held = True
        for n in ("days", "personal"):
            if row.get(n) and not (row[n].isdigit() and int(row[n]) <= 365):
                notes["rentals"].append(Note(i, n, "Enter whole days, 0 to 365.", "check"))
                held = True
        if row.get("personal", "").isdigit() and int(row["personal"]) > 14:
            notes["rentals"].append(Note(i, "personal", "More than 14 personal days can limit the expenses. See the Schedule E instructions.",
                                         "check"))
    kept = [] if held else [(i, r) for i, r in enumerate(rentals) if not is_blank(r)]
    kept_rows = [r for _, r in kept]
    part1 = {"line26": "0.00"}
    if kept_rows:
        properties = []
        for n, (i, r) in enumerate(kept):
            auto22 = limits.get(("rentals", i))
            line21 = number(cell(RENTALS.part("21"), r))
            line22 = auto22 if auto22 is not None else _amt(r, "22")
            prop = {"name": r.get("address") or f"Property {n + 1}", "rents": r.get("3", "0"), "royalties": r.get("4", "0"),
                    "expenses": {k: r[k] for k, _t in _EXPENSES if r.get(k)},
                    "prior_unallowed": r.get("prior", "0") or "0"}
            if auto22 is not None or line22 or (line21 is not None and line21 < 0):
                prop["line22"] = f"{line22:.2f}"
            properties.append(prop)
        part1 = schedule_e_part1(properties)
        mine = share["rentals"]
        for n in range(0, len(kept_rows), 3):
            sheet = {}
            for column, (orig, row) in enumerate(kept[n:n + 3]):
                for name, line in (("address", f"w{3 + column}"), ("type", f"w{6 + 3 * column}"), ("days", f"w{7 + 3 * column}"),
                                   ("personal", f"w{8 + 3 * column}"), ("qjv", f"cb{5 + column}"), ("other_type", "w15"), ("19_text", "w48")):
                    if row.get(name):
                        sheet[line] = row[name]
                for k in range(3, 23):
                    auto22 = limits.get(("rentals", orig)) if k == 22 else None
                    text = f"{auto22:.2f}" if auto22 is not None else cell(RENTALS.part(str(k)), row)
                    if text and (number(text) or (k == 22 and auto22 is not None)):
                        first = {19: 49, 20: 51, 21: 53, 22: 55}.get(k, 16 + 2 * (k - 3))
                        sheet[str(k) if column == 0 else f"w{first + column - 1}"] = text
            if n == 0:
                mine.update({("1040se", k): v for k, v in sheet.items()})
            else:
                extra.setdefault("1040se", []).append({(1, k): v for k, v in sheet.items()})
        mine.update({("1040se", "23a"): Decimal(part1["line23a"]), ("1040se", "23b"): Decimal(part1["line23b"]),
                     ("1040se", "23c"): _sum(kept_rows, "12"), ("1040se", "23d"): _sum(kept_rows, "18"),
                     ("1040se", "23e"): sum((number(cell(RENTALS.part("20"), r)) for r in kept_rows), Decimal(0)),
                     ("1040se", "24"): Decimal(part1["line24"]), ("1040se", "25"): Decimal(part1["line25"]),
                     ("1040se", "26"): Decimal(part1["line26"])})
        if len(kept_rows) > 3:
            notes["rentals"].append(Note(-1, "", f"{len(kept_rows)} properties print on {-(-len(kept_rows) // 3)} Schedules E. The totals are "
                                         "on the first.", "check"))
    entities = activity["k1p"] + activity["k1s"]
    for n, e in enumerate(entities):
        line, sheet_no = n % 4, n // 4
        cells = {f"w{3 + 3 * line}": e["name"], f"w{4 + 3 * line}": e["type"], f"w{5 + 3 * line}": e["ein"]}
        cells.update({f"w{15 + 5 * line + k}": f"{e[c]:.2f}" for k, c in enumerate("ghi") if e[c]})
        if e["k"]:
            cells[f"w{19 + 5 * line}"] = f"{e['k']:.2f}"
        if sheet_no == 0:
            page.update(cells)
        else:
            sheets_ = extra.setdefault("1040se", [])
            while len(sheets_) < sheet_no:
                sheets_.append({})
            sheets_[sheet_no - 1].update({(2, k): v for k, v in cells.items() if v})
    trusts = activity["k1t"]
    for n, e in enumerate(trusts):
        col = 49 + 4 * (n % 2)
        cells = {f"w{45 + 2 * (n % 2)}": e["name"], f"w{46 + 2 * (n % 2)}": e["ein"]}
        cells.update({f"w{col}": f"{-e['g']:.2f}"} if e["g"] else {})
        cells.update({f"w{col + 1}": f"{e['h']:.2f}"} if e["h"] else {})
        cells.update({f"w{col + 2}": f"{-e['i']:.2f}"} if e["i"] else {})
        cells.update({f"w{col + 3}": f"{e['k']:.2f}"} if e["k"] else {})
        if n < 2:
            page.update(cells)
        else:
            sheets_ = extra.setdefault("1040se", [])
            while len(sheets_) < n // 2:
                sheets_.append({})
            sheets_[n // 2 - 1].update({(2, k): v for k, v in cells.items() if v})
    if not (kept_rows or entities or trusts):
        return share, held
    total = schedule_e_total(
        part1=part1, farm_4835_line32=typed.get(("1040se", "40")) or "0.00",
        partnerships=[{"name": e["name"], "passive_loss_allowed": f"{-e['g']:.2f}", "passive_income": f"{e['h']:.2f}",
                       "nonpassive_loss": f"{-e['i']:.2f}", "nonpassive_income": f"{e['k']:.2f}"} for e in entities],
        estates_trusts=[{"name": e["name"], "passive_loss_allowed": f"{-e['g']:.2f}",
                        "passive_income": f"{e['h']:.2f}", "nonpassive_loss": f"{-e['i']:.2f}",
                        "other_income": f"{e['k']:.2f}"} for e in trusts])
    add = lambda rows, c: sum((e[c] for e in rows), Decimal(0))
    if entities:
        page.update({"w36": add(entities, "h"), "w39": add(entities, "k"), "w40": add(entities, "g"), "w42": add(entities, "i"),
                     "30": Decimal(total["line30"]), "31": -Decimal(total["line31"]), "32": Decimal(total["line32"])})
    if trusts:
        page.update({"w58": add(trusts, "h"), "w60": add(trusts, "k"), "35": Decimal(total["line35"]),
                     "36": Decimal(total["line36"]), "37": Decimal(total["line37"])})
    owner = next((k for k in ("k1p", "k1s", "k1t") if activity[k]), "rentals")
    line41 = Decimal(total["line41"]) + (number(typed.get(("1040se", "39"))) or 0)
    # Boxes on page 2 repeat page 1's numbers, so they carry their page.
    share[owner].update({("1040se", f"p2:{k}" if k[0] in "wc" else k): v for k, v in page.items()})
    if entities or trusts or number(typed.get(("1040se", "39"))) or number(typed.get(("1040se", "40"))):
        share[owner][("1040se", "41")] = line41
    share[owner][("1040s1", "5")] = line41
    return share, held

def _dependents(rows, notes):
    out = {}
    for n, row in enumerate(rows[:4]):
        for name, first, step in (("first", 31, 1), ("last", 35, 1), ("ssn", 39, 1), ("relationship", 43, 1)):
            if row.get(name):
                out[("1040", f"w{first + n * step}")] = row[name]
        for name, first, step in (("lived", 16, 1), ("us", 21, 1), ("student", 25, 2), ("disabled", 26, 2), ("ctc", 33, 2), ("odc", 34, 2)):
            if row.get(name):
                out[("1040", f"cb{first + n * step}")] = "X"
    if len(rows) > 4:
        out[("1040", "cb20")] = "X"
        notes.append(Note(-1, "", f"Form 1040 has room for four dependents. Attach a statement for the other {len(rows) - 4}.", "check"))
    return out


_CLASS_ROW = {"3": 10, "5": 16, "7": 22, "10": 28, "15": 34, "20": 40}


def _asset_ledger_row(row, i):
    """The fixed-asset ledger input for one asset grid row."""
    def day(name):
        found = parse_date(row.get(name, ""))
        return found.isoformat() if found else ""
    item = {
        "asset_id": f"asset-{i + 1}", "description": row.get("description") or f"Asset {i + 1}",
        "activity": row.get("activity", ""), "placed_in_service": day("placed"), "cost": row.get("cost", ""),
        "recovery_years": int(row.get("class", "0")), "convention": row.get("convention", ""), "method": "GDS",
        "section_179": row.get("s179") or "0", "special_allowance": row.get("special") or "0",
        "prior_depreciation": row.get("prior") or "0",
    }
    try:
        item["business_use_percent"] = int(row.get("percent") or "100")
    except ValueError:
        item["business_use_percent"] = row.get("percent")
    if row.get("disposed"):
        item.update({"disposed": day("disposed"), "proceeds": row.get("proceeds") or "0",
                     "expense_of_sale": row.get("expense") or "0", "recapture_section": row.get("section", ""),
                     "reviewed": row.get("reviewed") == "X"})
    if row.get("book"):
        item["book_depreciation"] = row["book"]
    return item


def _assets(rows, typed, notes, extra):
    """Form 4562 lines 14, 17 and 19a to 19f, one form for each activity. Line 22 stays with the preparer.

    A disposed asset is figured by taxora.fixed_asset_ledger once its sales price, section, prior
    depreciation and review are present: its current-year MACRS goes on line 17, and a long-term gain
    with reviewed section 1245 or 1250 facts goes to Form 4797 lines 13 and 6. Other disposals get a check note.
    """
    from taxora import fixed_asset_ledger
    ready, fourth, whole = [], Decimal(0), Decimal(0)
    prior_by_activity, line6, line13 = {}, Decimal(0), Decimal(0)
    for i, row in enumerate(rows):
        if is_blank(row):
            continue
        placed = parse_date(row.get("placed", ""))
        if row.get("disposed"):
            facts = ("proceeds", "section", "prior", "reviewed")
            if not any(row.get(k) for k in facts):
                notes.append(Note(i, "disposed", "The year of disposal is not figured here. This asset is kept and not on Form 4562.", "unused"))
                continue
            missing = [label for field, label in (("proceeds", "sales price"), ("section", "recapture section"),
                                                  ("prior", "depreciation before 2025"), ("reviewed", "disposal reviewed"))
                       if not row.get(field)]
            if missing:
                notes.append(Note(i, "disposed", "To figure this disposal, enter the " + ", ".join(missing) +
                                  ". This asset is not on the return yet.", "check"))
                continue
            try:
                made = fixed_asset_ledger.calculate_asset(_asset_ledger_row(row, i), tax_year=YEAR)
            except ValueError as exc:
                notes.append(Note(i, "disposed", str(exc), "check"))
                continue
            d = made["disposition"]
            if placed and placed.year < YEAR and Decimal(made["current_macrs"]):
                activity = row.get("activity", "")
                prior_by_activity[activity] = prior_by_activity.get(activity, Decimal(0)) + Decimal(made["current_macrs"])
            if d["routed"]:
                line13 += Decimal(d["form_4797_line_13"])
                line6 += Decimal(d["form_4797_line_6"])
                notes.append(Note(i, "disposed", f"Disposal figured on Form 4797: line 13 ordinary gain {d['form_4797_line_13']}, "
                                  f"line 6 gain {d['form_4797_line_6']}. Check the Form 4797 screen.", "check"))
            else:
                notes.append(Note(i, "disposed", f"Disposal {d['date_sold']}: gain or loss {d['gain_or_loss']} ({d['reason']}). "
                                  "Report it on Form 4797 Part I or II; this grid does not put it on the return.", "check"))
            continue
        made = _macrs(row)
        if made is None:
            notes.append(Note(i, "macrs", "Not figured yet. It needs a date, a cost, a business use from 1 to 100, a recovery period and a "
                              "convention, and the deductions taken first cannot be more than the business cost.", "check"))
            continue
        if placed.year > YEAR:
            notes.append(Note(i, "placed", "Placed in service after 2025, so there is no 2025 depreciation.", "check"))
            continue
        if placed.year < 1987:
            notes.append(Note(i, "placed", "MACRS tables start with 1987. Enter this asset on Form 4562 line 16.", "check"))
            continue
        if placed.year == YEAR:
            base = made[0] + _amt(row, "special")
            whole += base
            fourth += base if placed.month >= 10 else 0
        elif _amt(row, "special") or _amt(row, "s179"):
            notes.append(Note(i, "special", "For an earlier year these amounts only lower the basis; nothing goes on lines 6 or 14.", "check"))
        if row["convention"] != "HY" and (placed.month + 2) // 3 != int(row["convention"][1]):
            notes.append(Note(i, "convention", "The date is in a different quarter from the convention.", "check"))
        ready.append((row, placed, made))
    new = [r for r in ready if r[1].year == YEAR]
    if whole:
        over, half = fourth > whole * Decimal("0.4"), any(r[0]["convention"] == "HY" for r in new)
        if over and half:
            notes.append(Note(-1, "", "More than 40% of the 2025 property was placed in service in the last three months. The mid-quarter "
                              "convention applies (Form 4562 instructions, line 19 column (e)).", "check"))
        elif not over and any(r[0]["convention"] != "HY" for r in new):
            notes.append(Note(-1, "", "The last three months hold 40% or less of the 2025 property, so the half-year convention applies.", "check"))
    if ready or any(prior_by_activity.values()):
        notes.append(Note(-1, "", "Complete Form 4562 line 22 on its screen and carry it to the schedule for the activity.", "check"))
    forms = {}
    for row, placed, (basis, amount) in ready:
        f = forms.setdefault(row.get("activity", ""), {})
        add = lambda k, v: f.__setitem__(k, f.get(k, Decimal(0)) + v)
        if placed.year < YEAR:
            add("17", amount)
            continue
        add("14", _amt(row, "special"))
        if not basis:
            continue
        w = _CLASS_ROW[row["class"]]
        add(f"w{w + 1}", basis)
        add(f"w{w + 5}", amount)
        f[f"w{w + 2}"], f[f"w{w + 3}"] = f"{row['class']} yrs", "HY" if row["convention"] == "HY" else "MQ"
        f[f"w{w + 4}"] = "150 DB" if row["class"] in ("15", "20") else "200 DB"
    for activity, amount in prior_by_activity.items():
        if amount:
            f = forms.setdefault(activity, {})
            f["17"] = f.get("17", Decimal(0)) + amount
    out = {}
    for n, (activity, f) in enumerate(forms.items()):
        f = {k: v for k, v in f.items() if v}
        if activity:
            f["w2"] = activity
        if n == 0:
            out = {("4562", k): v for k, v in f.items()}
        else:
            extra.setdefault("4562", []).append({(1, k): v if isinstance(v, str) else f"{v:.2f}" for k, v in f.items()})
    if line13:
        out[("4797", "13")] = line13
    if line6:
        out[("4797", "6")] = line6
    return out


def _items(rows, notes):
    """(parts, state entries, lines held back) for the items grid, through taxora.item_allocation."""
    from taxora import form_screens
    items, where, residency = [], [], {}
    for i, row in enumerate(rows):
        if is_blank(row):
            continue
        states = []
        for s in row.get("states") or []:
            code, status = str(s.get("state") or "").strip().upper(), _STATUS.get(s.get("status"))
            if status and residency.setdefault(code, status) != status:
                notes.append(Note(i, "states", f"{code} has two different filer statuses in this grid. Use one.", "error"))
            states.append({"state": code, "locality": s.get("locality"), "method": _SPLIT.get(s.get("split")),
                           "value": s.get("value"), "form": s.get("form"), "line": s.get("line")})
        where.append(i)
        items.append({**{k: row.get(k) for k in ("document", "box", "kind", "applies", "amount")},
                      "federal": {k: row[k] for k in ("form", "line") if row.get(k)}, "states": states})
        if row.get("form") and row.get("line") and row["line"] not in {
                f.line for section in form_screens.sections_for(row["form"]) for f in section.fields}:
            notes.append(Note(i, "line", f"{row['form']} has no entry line {row['line']!r} on its screen.", "error"))
    held = {(r["form"], r["line"]) for r in rows if r.get("form") and r.get("line")}
    residency = {c: s for c, s in residency.items() if c in item_allocation.STATE_CODES}
    made = item_allocation.allocate(items, YEAR, residency)
    notes += [Note(where[f["item"]], "", f["message"], f["level"]) for f in made["findings"]]
    if any(n.kind == "error" for n in notes):
        if made["posted"] or not any(n.row == -1 for n in notes):
            notes.append(Note(-1, "", "Nothing from this grid is on the return until the marked entries are corrected.", "error"))
        return {}, {}, held, {}
    made["trace"] = [dict(t, row=where[t["item"]]) for t in made["trace"]]      # the row on screen
    return ({(form, line): Decimal(v) for form, lines in made["federal"].items() for line, v in lines.items()},
            made["states"], set(), made)


def _merge_state_entries(result, extra, notes):
    """Add the items grid's state amounts to the W-2 grid's. The same box fed by both is added up and noted."""
    entries = result.state_wages.setdefault("entries", {}) if extra else {}
    for form, lines in extra.items():
        target = entries.setdefault(form, {})
        for name, text in lines.items():
            if name in target:
                notes.append(Note(-1, "states", f"{form} {name} also has {target[name]} from the W-2 grid. Both are added; "
                                  "confirm they are different documents.", "check"))
                text = f"{Decimal(target[name]) + Decimal(text):.2f}"
            target[name] = text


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
        "8949": {}, "dependents": _dependents(usable["dependents"], result.notes["dependents"]),
        "assets": _assets(shown["assets"], typed, result.notes["assets"], result.extra), "k1p": {}, "k1s": {}, "k1t": {},
    }
    k1 = {name: Decimal(0) for name in _K1["k1p"]}
    for key, boxes in _K1.items():
        for name, box in boxes.items():
            k1[name] += _sum(usable[key], box)
        parts[key] = {("1040", "2b"): _sum(usable[key], boxes["interest"]), ("1040", "3b"): _sum(usable[key], boxes["ordinary"]),
                      ("1040", "3a"): _sum(usable[key], boxes["qualified"])}
    parts["items"], item_states, item_held, made = _items(shown["items"], result.notes["items"])
    limits, limit_info = _passive_limits(shown, typed, result.notes)
    if limit_info:
        result.limitations["form8582"] = limit_info
    result.state_wages = _w2_state_wages(shown["w2"], result.notes["w2"])
    _merge_state_entries(result, item_states, result.notes["items"])
    if made:
        result.limitations["item_allocation"] = made
    activity = _k1_activity(shown, result.notes, limits)
    shares, held = _schedule_e(shown["rentals"], activity, typed, result.notes, result.extra, limits)
    parts["rentals"] = {}
    for key, share in shares.items():
        parts[key].update(share)
    for i, row in enumerate(shown["1099div"]):
        if _amt(row, "1b") > _amt(row, "1a"):
            result.notes["1099div"].append(Note(i, "1b", "Qualified dividends cannot be more than box 1a. Check both boxes.", "check"))
    sales = usable["8949"] if usable["8949"] and _sales_ready(shown["8949"], result.notes["8949"]) else []
    if sales:
        parts["8949"][("1040", "25b")] = _sum(sales, "withheld")
    blocked = {line for key, grid in GRIDS.items() for line in grid.lines
               if any(n.kind == "error" for n in result.notes[key]) or key == "8949" and usable[key] and not sales
               or key == "rentals" and held} | item_held
    extra = _schedule_b(
        _payers(usable["1099int"], "1", "3") + [p for k, b in _K1.items() for p in _payers(usable[k], b["interest"])],
        _payers(usable["1099div"], "1a") + [p for k, b in _K1.items() for p in _payers(usable[k], b["ordinary"])], typed, result.notes) \
        if not {("1040", "2b"), ("1040", "3b")} & blocked else {}
    parts["1099int"].update({k: v for k, v in extra.items() if k[1] in ("2", "4") or k[1].startswith("w") and int(k[1][1:]) < 31})
    parts["1099div"].update({k: v for k, v in extra.items() if k not in parts["1099int"]})
    if ("1040", "7a") not in blocked and (sales or _sum(usable["1099div"], "2a") or k1["short"] or k1["long"]):
        gains = "8949" if sales else "1099div" if _sum(usable["1099div"], "2a") else \
            next(k for k, b in _K1.items() if _sum(usable[k], b["short"]) or _sum(usable[k], b["long"]))
        try:
            made = {}
            printed = _schedule_d(sales, usable["1099div"], typed, made, result.notes, k1["short"], k1["long"], k1["sec1250"],
                                  k1["rate28"], gains)
            parts[gains].update(made)
            if printed:
                result.instances["8949"] = printed
        except ValueError as exc:
            result.notes[gains].append(Note(-1, "", f"{exc} No capital gain is on the return.", "error"))
            blocked |= set(SALES.lines)
    totals_ = {}
    for key, values in parts.items():
        mine = result.routed[key] = {}
        for target, value in values.items():
            if target in blocked or value is None or value == 0 or value == "":
                continue
            mine[target] = value if isinstance(value, str) else f"{value:.2f}"
            if key == "items" and target in totals_:
                result.notes["items"].append(Note(-1, "line", f"{target[0]} line {target[1]} is also filled by another grid. "
                                                  "Both are added; confirm they are different documents.", "check"))
            totals_.setdefault(target, []).append(value)
    for target, values in totals_.items():
        if len(values) == 1 or not all(isinstance(v, Decimal) for v in values):
            value = values[-1]
            result.values[target] = value if isinstance(value, str) else f"{value:.2f}"
        else:
            result.values[target] = f"{sum(values, Decimal(0)):.2f}"
    return result


__all__ = ["GRIDS", "Field", "Grid", "Note", "Repeat", "Result", "cell", "clean_rows", "compute", "is_blank", "number",
           "parse_paste", "tidy", "totals", "w2_state_wages"]
