"""Kentucky 2025 Form 720U (unitary combined corporation income tax and LLET return): page 1 summary and Schedule U9.

Official pinned sources (references/state-local/US-KY/2025/, SHA-256 in data/ky-2025-sources-sha256.json;
revenue.ky.gov):
  720U-2025.pdf (41A720U (10-25), page 1 and Schedule U9 pages 18-20), 720U-instructions-2025.pdf.

Bounded scope: the unitary combined schedules U1-U8 and U10 are not computed here. Their results are entered
as the Schedule U9 component lines in the two dictionaries ``section_a`` (LLET) and ``section_b`` (income tax).
Schedule U9 arithmetic computed here (whole dollars, half-up):
  Section A: 3 = 1 + 2; 6 = max(175, 3 - 4 - 5) for each member column; 18 = max(0, (6 + 16 + 17) minus
  lines 7 through 15); 19 = max(0, lines 7 through 15 minus (6 + 16 + 17)); when line 18 is due, line 22 =
  18 + 20 + 21 and lines 23-26 are refused; when line 19 is an overpayment, line 27 = 19 less lines 20 and 21
  and lines 23 through 26. Section A line 13 takes Section B line 21 and Section A line 23 is Section B line 12
  (the two pairs must agree when both are supplied).
  Section B: 4 = 1 + 2 + 3; 6 = Section A line 6 less $175; 8 = max(0, 4 - 5 - 6 - 7); 16 = max(0, (8 + 15)
  minus lines 9 through 14); 17 = max(0, lines 9 through 14 minus (8 + 15)); when line 16 is due, line 20 =
  16 + 18 + 19 (lines 21-24 refused); when line 17 is an overpayment, line 25 = 17 less lines 18 and 19 and
  lines 21 through 24.
  Page 1: Part I lines 1-5 copy Section A lines 6, 20, 21, 22 and 27; Part II lines 1-5 copy Section B
  lines 8, 18, 19, 20 and 25.
Limits: combined-totals column only. Per-member columns, the member-level $0 LLET exemption on Schedule U2,
combined-group netting of one member's overpayment against another member's tax due, Schedule U5 income tax
rate computation, Schedule U8 LLET, Schedule U10 NOL, Schedule U2 affiliations, Schedule U3/U4/U6/U7 and the
Schedule TCS credits are not computed. Entered, not computed: all component lines and credits.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal(0)
LLET_MIN = Decimal(175)
SOURCES = (
    "https://revenue.ky.gov/Forms/PKG%20720U%20(2025).pdf",
    "https://revenue.ky.gov/Forms/INSTR-720U(I)%20(2025).pdf",
)
VERIFICATION = "Official pinned 2025 Kentucky Form 720U and instructions, page 1 and Schedule U9 (revenue.ky.gov)."
_FORM = "Form 720U"
ENTRY_CAPTIONS = {
    "section_a": "Schedule U9 Section A LLET input lines, as line=amount pairs (for example 1=9500, 8=2000)",
    "section_b": "Schedule U9 Section B income tax input lines, as line=amount pairs (for example 1=5000, 9=1000)",
}
A_INPUT = {"1", "2", "4", "5", "8", "9", "11", "12", "13", "14", "15", "16", "17", "20", "21", "23", "24", "25", "26"}
B_INPUT = {"1", "2", "3", "5", "7", "9", "10", "11", "12", "13", "14", "15", "18", "19", "21", "22", "23", "24"}
RESERVED = {"7", "10"}


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _a(label, value):
    if value in (None, ""):
        value = "0"
    try:
        m = _w(money(value) if not isinstance(value, Decimal) else value)
    except Exception as exc:
        raise refuse(_FORM, label, f"{_FORM} {label}: {exc}", f"Enter a dollar amount for {label}.")
    if m < 0:
        raise refuse(_FORM, label, f"{_FORM} {label} cannot be negative.", f"Enter zero or a positive amount for {label}.")
    return m


def _lines(table, allowed, part):
    out = {}
    for key, value in (table or {}).items():
        line = str(key).strip()
        if line not in allowed:
            if line in RESERVED:
                raise refuse(_FORM, f"U9 {part}{line}", f"{_FORM} Schedule U9 {part} line {line} is reserved for future use.",
                             f"Leave Schedule U9 {part} line {line} blank.")
            if line in {"3", "6", "18", "19", "22", "27"} and part == "A":
                raise refuse(_FORM, f"U9 {part}{line}", f"{_FORM} Schedule U9 Section A line {line} is computed by this workpaper.",
                             "Remove the computed line from section_a.")
            if line in {"4", "6", "8", "16", "17", "20", "25"} and part == "B":
                raise refuse(_FORM, f"U9 {part}{line}", f"{_FORM} Schedule U9 Section B line {line} is computed by this workpaper.",
                             "Remove the computed line from section_b.")
            raise refuse(_FORM, f"U9 {part}{line}", f"{_FORM} Schedule U9 Section {part} has no input line {line}.",
                         f"Use an input line listed on Schedule U9 Section {part}.")
        out[line] = _a(f"Schedule U9 {part}{line}", value)
    return out


def compute_ky_720u(*, section_a=None, section_b=None, reviewed=False):
    """Kentucky 2025 Form 720U page 1 and Schedule U9 combined-totals arithmetic (see the module docstring)."""
    require_state_package("KY")
    if reviewed is not True:
        raise refuse(_FORM, "n/a", f"{_FORM} input must be reviewed.", "Review the combined federal pro forma and tick Reviewed.")
    a = _lines(section_a, A_INPUT, "A")
    b = _lines(section_b, B_INPUT, "B")
    g = lambda table, line: table.get(line, ZERO)
    if "13" in a and "21" in b and a["13"] != b["21"]:
        raise refuse(_FORM, "U9 A13", f"{_FORM} Schedule U9 Section A line 13 ({a['13']}) must equal Section B line 21 ({b['21']}).",
                     "Use the same income tax overpayment credited to LLET on both lines.")
    if "23" in a and "12" in b and a["23"] != b["12"]:
        raise refuse(_FORM, "U9 A23", f"{_FORM} Schedule U9 Section A line 23 ({a['23']}) must equal Section B line 12 ({b['12']}).",
                     "Use the same LLET overpayment credited to income tax on both lines.")
    a13 = a.get("13", b.get("21", ZERO))
    b12 = b.get("12", a.get("23", ZERO))

    a3 = g(a, "1") + g(a, "2")
    a6 = max(LLET_MIN, a3 - g(a, "4") - g(a, "5"))
    a_paid = g(a, "8") + g(a, "9") + g(a, "11") + g(a, "12") + a13 + g(a, "14") + g(a, "15")
    a18 = max(ZERO, a6 + g(a, "16") + g(a, "17") - a_paid)
    a19 = max(ZERO, a_paid - (a6 + g(a, "16") + g(a, "17")))
    if a18 > 0:
        if any(g(a, k) for k in ("23", "24", "25", "26")):
            raise refuse(_FORM, "U9 A23", f"{_FORM} Schedule U9 Section A lines 23-26 apply only when line 19 is an overpayment.",
                         "Clear lines 23 through 26 when line 18 shows an amount due.")
        a22, a27 = a18 + g(a, "20") + g(a, "21"), ZERO
    else:
        credits = g(a, "20") + g(a, "21") + g(a, "23") + g(a, "24") + g(a, "25") + g(a, "26")
        if credits > a19:
            raise refuse(_FORM, "U9 A27", f"{_FORM} Schedule U9 Section A credits cannot be more than the overpayment on line 19 ({a19}).",
                         "Reduce the credits to line 19.")
        a22, a27 = ZERO, a19 - credits

    b4 = g(b, "1") + g(b, "2") + g(b, "3")
    b6 = max(ZERO, a6 - LLET_MIN)
    b8 = max(ZERO, b4 - g(b, "5") - b6 - g(b, "7"))
    b_paid = g(b, "9") + g(b, "10") + g(b, "11") + b12 + g(b, "13") + g(b, "14")
    b16 = max(ZERO, b8 + g(b, "15") - b_paid)
    b17 = max(ZERO, b_paid - (b8 + g(b, "15")))
    if b16 > 0:
        if any(g(b, k) for k in ("21", "22", "23", "24")):
            raise refuse(_FORM, "U9 B21", f"{_FORM} Schedule U9 Section B lines 21-24 apply only when line 17 is an overpayment.",
                         "Clear lines 21 through 24 when line 16 shows an amount due.")
        b20, b25 = b16 + g(b, "18") + g(b, "19"), ZERO
    else:
        credits = g(b, "18") + g(b, "19") + g(b, "21") + g(b, "22") + g(b, "23") + g(b, "24")
        if credits > b17:
            raise refuse(_FORM, "U9 B25", f"{_FORM} Schedule U9 Section B credits cannot be more than the overpayment on line 17 ({b17}).",
                         "Reduce the credits to line 17.")
        b20, b25 = ZERO, b17 - credits

    out = {}
    for n in range(1, 28):
        key = str(n)
        out[f"a{n}"] = {"3": a3, "6": a6, "13": a13, "18": a18, "19": a19, "22": a22, "27": a27}.get(key, g(a, key))
    for n in range(1, 26):
        key = str(n)
        out[f"b{n}"] = {"4": b4, "6": b6, "8": b8, "12": b12, "16": b16, "17": b17, "20": b20, "25": b25}.get(key, g(b, key))
    out.update({"i_1": a6, "i_2": g(a, "20"), "i_3": g(a, "21"), "i_4": a22, "i_5": a27,
                "t_1": b8, "t_2": g(b, "18"), "t_3": g(b, "19"), "t_4": b20, "t_5": b25,
                "sources": SOURCES, "verification": VERIFICATION})
    return out
