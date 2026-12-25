"""Schedule K-1 (Form 1120-S) codes for boxes 10, 12 and 13, and the Schedule K line each code comes from.

Box 10 and box 12 captions are transcribed from the "List of Codes" in the 2025 Instructions for
Schedule K-1 (Form 1120-S) (i1120ssk--2025.pdf, read with pdftotext -raw; line breaks joined).
Box 13 captions are in `taxora/form1120s_box13_codes.py`.

Which Schedule K line feeds each code is from the 2025 Instructions for Form 1120-S
(i1120s--2025.pdf), Schedule K line instructions:
  - line 10: "Enter the applicable code A through ZZ";
  - line 12a: cash contributions, codes A (60%) and B (30%);
  - line 12b: noncash contributions, codes C, D, E and F. Code G (100% qualified conservation
    contributions of a qualified farmer or rancher) goes on a statement and is not included in the
    box 12 amounts ("Don't include these contributions in the amounts reported in box 12"), so it
    is refused here;
  - line 12c: investment interest expense, code H;
  - line 12d: section 59(e)(2) expenditures, code J;
  - line 12e: other deductions, codes I, L, M, O, W, X, Y, Z, AA, AB, AC and ZZ;
  - lines 13a-13f: codes C, D, E, F, G and I; line 13g: every other box 13 code.
Reserved codes are refused.
"""
from taxora.form1120s_box13_codes import BOX13_CODE_CAPTIONS, box13_caption
from .diagnostics import refuse

BOX10 = {
    "A": "Other portfolio income (loss)",
    "B": "Involuntary conversions",
    "C": "Section 1256 contracts and straddles",
    "D": "Mining exploration costs recapture",
    "E": "Section 951A(a) income inclusions",
    "F": "Inclusions of subpart F income",
    "G": "Section 951(a)(1)(B) inclusions",
    "I": "Gain (loss) from disposition of oil, gas, geothermal, or other mineral properties",
    "J": "Recoveries of tax benefit items",
    "K": "Gambling gains and losses",
    "M": "Gain eligible for section 1045 rollover (replacement stock purchased by the corporation)",
    "N": "Gain eligible for section 1045 rollover (replacement stock not purchased by the corporation)",
    "O": "Sale or exchange of QSB stock with section 1202 exclusion",
    "S": "Non-portfolio capital gain (loss)",
    "ZZ": "Other income (loss)",
}
BOX12 = {
    "A": "Cash contributions (60%)",
    "B": "Cash contributions (30%)",
    "C": "Noncash contributions (50%)",
    "D": "Noncash contributions (30%)",
    "E": "Capital gain property to a 50% limit organization (30%)",
    "F": "Capital gain property (20%)",
    "H": "Investment interest expense",
    "I": "Deductions--royalty income",
    "J": "Section 59(e)(2) expenditures",
    "L": "Deductions--portfolio income (other)",
    "M": "Preproductive period expenses",
    "O": "Reforestation expense deduction",
    "W": "Soil and water conservation",
    "X": "Film, television, theatrical, and qualified sound recording production expenditures",
    "Y": "Expenditures for removal of barriers",
    "Z": "Itemized deductions",
    "AA": "Contributions to a capital construction fund (CCF)",
    "AB": "Penalty on early withdrawal of savings",
    "AC": "Interest expense allocated to debt-financed distributions",
    "ZZ": "Other deductions",
}
BOX13_BY_LINE = {"13a": ("C",), "13b": ("D",), "13c": ("E",), "13d": ("F",), "13e": ("G",), "13f": ("I",)}
LINE_CODES = {
    "10": tuple(BOX10),
    "12a": ("A", "B"),
    "12b": ("C", "D", "E", "F"),
    "12c": ("H",),
    "12d": ("J",),
    "12e": ("I", "L", "M", "O", "W", "X", "Y", "Z", "AA", "AB", "AC", "ZZ"),
    **BOX13_BY_LINE,
    "13g": tuple(c for c in BOX13_CODE_CAPTIONS if c not in {"C", "D", "E", "F", "G", "I"}),
}
CODED_LINES = tuple(LINE_CODES)


def box_of(line: str) -> str:
    """The K-1 box number ("10", "12" or "13") that a coded Schedule K line prints in."""
    return line[:2]


def caption(line: str, code: str) -> str:
    """Printed caption for a code entered against a Schedule K line; refuses codes that don't belong."""
    if line not in LINE_CODES:
        raise refuse('Form 1120S', 'see message', f"Schedule K line {line} has no K-1 codes.", f"Schedule K line {line} has no K-1 codes.")
    if line == "12b" and code == "G":
        raise refuse('Form 1120S', 'n/a', "Box 12 code G (100% conservation contributions) is reported on a statement and is "
                         "not part of the box 12 amounts; it isn't built in this return path.", "Box 12 code G (100% conservation contributions) is reported on a statement and is "
                         "not part of the box 12 amounts; it isn't built in this return path.")
    if code not in LINE_CODES[line]:
        raise refuse('Form 1120S', 'see message', f"Code {code!r} doesn't belong to Schedule K line {line} "
                         f"(allowed: {', '.join(LINE_CODES[line])}).", f"Code {code!r} doesn't belong to Schedule K line {line} "
                         f"(allowed: {', '.join(LINE_CODES[line])}).")
    box = box_of(line)
    if box == "10":
        return BOX10[code]
    if box == "12":
        return BOX12[code]
    return box13_caption(code)


def order(key: str):
    """Sort key for a coded K-1 box key such as '12AA': printed list order within its box."""
    box, code = key[:2], key[2:]
    lists = {"10": list(BOX10), "12": list(BOX12), "13": list(BOX13_CODE_CAPTIONS)}
    return (box, lists[box].index(code))
