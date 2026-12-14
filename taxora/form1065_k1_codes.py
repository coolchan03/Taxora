"""Schedule K-1 (Form 1065) coded boxes 11, 13, 14, 18 and 19, tax year 2025.

Code captions are taken from the code headings of the Partner's Instructions
for Schedule K-1 (Form 1065) (2025), https://www.irs.gov/instructions/i1065sk1
(read 2026-12-14). Only codes whose heading text was read are listed. Codes
that the instructions group under a shared heading without their own caption
(box 11 codes G, H and T-X; box 13 codes Q, T, U and AF-AJ; box 19 codes E-G),
and every code of boxes 15, 17 and 20, are refused rather than guessed.

Keys use Taxora's normalized form: box number followed by the code letter, for
example "13A" or "19D" (the same keys the partnership allocation workpaper uses).
"""
import re

SOURCE = "Partner's Instructions for Schedule K-1 (Form 1065) (2025), https://www.irs.gov/instructions/i1065sk1"

CODE_CAPTIONS = {
    "11": {
        "A": "Other portfolio income (loss)",
        "B": "Involuntary conversions",
        "C": "Section 1256 contracts and straddles",
        "D": "Mining exploration costs recapture",
        "E": "Cancellation of debt",
        "F": "Section 743(b) positive income adjustments",
        "I": "Gain (loss) from disposition of oil, gas, geothermal, or other mineral properties (section 59(e))",
        "J": "Recoveries of tax benefit items",
        "K": "Gambling gains and losses",
        "M": "Gain eligible for section 1045 rollover (replacement stock purchased by partnership)",
        "O": "Sale or exchange of QSB stock with section 1202 exclusion",
        "P": "Gain or loss on disposition of farm recapture property and other items to which section 1252 applies",
        "Q": "Gain or loss on Fannie Mae or Freddie Mac qualified preferred stock",
        "R": "Specially allocated ordinary gain (loss)",
        "S": "Non-portfolio capital gain (loss)",
        "ZZ": "Other",
    },
    "13": {
        "A": "Cash contributions (60%)",
        "B": "Cash contributions (30%)",
        "C": "Noncash contributions (50%)",
        "D": "Noncash contributions (30%)",
        "E": "Capital gain property to a 50% organization (30%)",
        "F": "Capital gain property (20%)",
        "G": "Contributions (100%)",
        "H": "Investment interest expense",
        "I": "Deductions—royalty income",
        "J": "Section 59(e)(2) expenditures",
        "K": "Excess business interest expense (EBIE)",
        "L": "Deductions—portfolio income (other)",
        "M": "Amounts paid for medical insurance",
        "N": "Educational assistance benefits",
        "O": "Dependent care benefits",
        "P": "Preproductive period expenses",
        "R": "Pensions and IRAs",
        "S": "Reforestation expense deduction",
        "V": "Section 743(b) negative income adjustments",
        "W": "Soil and water conservation",
        "X": "Qualified film, television, theatrical, and sound recording production expenses",
        "Y": "Expenditures for removal of barriers",
        "Z": "Itemized deductions",
        "AA": "Contributions to a capital construction fund (CCF)",
        "AB": "Penalty on early withdrawal of savings",
        "AC": "Interest expense allocated to debt-financed distributions",
        "AD": "Interest expense on working interest in oil or gas",
        "AE": "Deductions—portfolio income",
        "ZZ": "Other",
    },
    "14": {
        "A": "Net earnings (loss) from self-employment",
        "B": "Gross farming or fishing income",
        "C": "Gross nonfarm income",
    },
    "18": {
        "A": "Tax-exempt interest income",
        "B": "Other tax-exempt income",
        "C": "Nondeductible expenses",
    },
    "19": {
        "A": "Cash and marketable securities other than for services",
        "B": "Distribution subject to section 737",
        "C": "Other property",
        "D": "Deemed distributions of money—decreases in partner's share of liabilities",
    },
}

# Codes whose amounts are never negative on the K-1.
NONNEGATIVE = {"13", "18", "19"} | {"14B", "14C"}

_KEY = re.compile(r"^(11|13|14|18|19)([A-Z]{1,2})$")


def split_key(key: str):
    """Return (box, code) for a normalized coded key, or raise ValueError."""
    if type(key) is not str:
        raise ValueError("Schedule K-1 coded key must be text such as '13A'.")
    m = _KEY.match(key)
    if not m:
        raise ValueError(f"Schedule K-1 entry {key!r} is not a supported coded box.")
    box, code = m.groups()
    if code not in CODE_CAPTIONS[box]:
        raise ValueError(f"Schedule K-1 box {box} code {code} is not built; refuse rather than print it.")
    return box, code


def is_coded(key) -> bool:
    return type(key) is str and _KEY.match(key) is not None


def caption(key: str) -> str:
    box, code = split_key(key)
    return f"Box {box}, code {code}: {CODE_CAPTIONS[box][code]}"


def must_be_nonnegative(key: str) -> bool:
    box, code = split_key(key)
    return box in NONNEGATIVE or key in NONNEGATIVE


def order_key(key: str):
    box, code = split_key(key)
    codes = list(CODE_CAPTIONS[box])
    return (int(box), codes.index(code))
