"""Schedule K-1 (Form 1065) coded boxes 11, 13, 14, 15, 17, 18, 19 and 20, tax year 2025.

Code captions are taken from the code headings of the Partner's Instructions
for Schedule K-1 (Form 1065) (2025), https://www.irs.gov/instructions/i1065sk1
(read 2026-12-14). Only codes whose heading text was read are listed. Codes
that the instructions group under a shared heading without their own caption
(box 11 codes G, H and T-X; box 13 codes Q, T, U and AF-AJ; box 15 codes AN and BD-BG; box 19 code E;
box 20 codes BA-BD), are refused rather than guessed. Box 11 L and N, box 15 C, D and P, box 19 F and G
and box 20 F and G were added 2026-12-24 from the instructions' list of codes (FROM_CODE_LIST).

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
    "15": {
        "A": "Zero-emission nuclear power production credit",
        "B": "Credit for production from advanced nuclear power facilities",
        "E": "Qualified rehabilitation expenditures (rental real estate)",
        "F": "Other rental real estate credits",
        "G": "Other rental credits",
        "H": "Undistributed capital gains credit",
        "I": "Biofuel producer credit",
        "J": "Work opportunity credit",
        "K": "Disabled access credit",
        "L": "Empowerment zone employment credit",
        "M": "Credit for increasing research activities",
        "N": "Credit for employer social security and Medicare taxes",
        "O": "Backup withholding",
        "Q": "Unused investment credit from the qualifying advanced energy project credit allocated from cooperatives",
        "R": "Unused investment credit from the advanced manufacturing investment credit allocated from cooperatives",
        "S": "Unused investment credit from the clean electricity investment credit allocated from cooperatives",
        "T": "Unused investment credit from the energy credit allocated from cooperatives",
        "U": "Unused investment credit from the rehabilitation credit allocated from cooperatives",
        "V": "Advanced manufacturing production credit",
        "W": "Clean electricity production credit",
        "X": "Clean fuel production credit",
        "Y": "Clean hydrogen production credit",
        "Z": "Orphan drug credit",
        "AA": "Enhanced oil recovery credit",
        "AB": "Renewable electricity production credit",
        "AC": "Biodiesel, renewable diesel, or sustainable aviation fuels credit",
        "AD": "New markets credit",
        "AE": "Small employer pension plan startup costs credit and contributions credit",
        "AF": "Small employer auto-enrollment credit",
        "AG": "Small employer military spouse participation credit",
        "AH": "Credit for employer-provided childcare facilities and services",
        "AI": "Low sulfur diesel fuel production credit",
        "AJ": "Qualified railroad track maintenance credit",
        "AK": "Credit for oil and gas production from marginal wells",
        "AL": "Distilled spirits credit",
        "AM": "Energy efficient home credit",
        "AO": "Alternative fuel vehicle refueling property credit",
        "AP": "Clean renewable energy bond credit",
        "AQ": "New clean renewable energy bond credit",
        "AR": "Qualified energy conservation bond credit",
        "AS": "Qualified zone academy bond credit",
        "AT": "Qualified school construction bond credit",
        "AU": "Build America bond credit",
        "AV": "Credit for employer differential wage payments",
        "AW": "Carbon oxide sequestration credit",
        "AX": "Carbon oxide sequestration credit recapture",
        "AY": "New clean vehicle credit",
        "AZ": "Credit for qualified commercial clean vehicles",
        "BA": "Credit for small employer health insurance premiums",
        "BB": "Employer credit for paid family and medical leave",
        "BC": "Eligible credits from transferor(s) under section 6418",
        "ZZ": "Other",
    },
    "17": {
        "A": "Post-1986 depreciation adjustment",
        "B": "Adjusted gain or loss",
        "C": "Depletion (other than oil & gas)",
        # The instructions' list of codes (2025 i1065sk1, box 17) captions D and E on their own.
        "D": "Oil, gas, & geothermal—gross income",
        "E": "Oil, gas, & geothermal—deductions",
        "F": "Other AMT items",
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
    "20": {
        "A": "Investment income",
        "B": "Investment expenses",
        "C": "Fuel tax credit information",
        "D": "Qualified rehabilitation expenditures (other than rental real estate)",
        "E": "Basis of energy property",
        "H": "Recapture of investment credit",
        "I": "Recapture of other credits",
        "J": "Look-back interest—completed long-term contracts",
        "K": "Look-back interest—income forecast method",
        "L": "Dispositions of property with section 179 deductions",
        "M": "Recapture of section 179 deduction",
        "N": "Business interest expense (BIE)",
        "O": "Section 453(l)(3) information",
        "P": "Section 453A(c) information",
        "Q": "Section 1260(b) information",
        "R": "Interest allocable to production expenditures",
        "S": "Capital construction fund (CCF) nonqualified withdrawals",
        "T": "Depletion information—oil and gas",
        "U": "Section 743(b) basis adjustment",
        "V": "Unrelated business taxable income",
        "W": "Precontribution gain (loss)",
        "X": "Payment obligations including guarantees and deficit obligations (DROs)",
        "Y": "Net investment income (NII)",
        "Z": "Section 199A information",
        "AA": "Section 704(c) information",
        "AB": "Section 751 gain (loss)",
        "AC": "Section 1(h)(5) collectibles gain",
        "AD": "Section 1(h)(6) unrecaptured section 1250 gain",
        "AE": "Excess taxable income",
        "AF": "Excess business interest income",
        "AG": "Gross receipts for section 448(c)",
        "AH": "Noncash charitable contributions",
        "AI": "Interest and tax on deferred compensation to partners",
        "AJ": "Excess business loss limitation",
        "AK": "Gain from mark-to-market election",
        "AL": "Section 721(c) partnership",
        "AM": "Section 1061 information",
        "AN": "Farming and fishing business",
        "AO": "PTP information",
        "AP": "Inversion gain",
        "AQ": "Conservation reserve program payments",
        "AR": "IRA disclosure",
        "AS": "Qualifying advanced coal project property and qualifying gasification project property",
        "AT": "Qualifying advanced energy project property",
        "AU": "Advanced manufacturing investment property",
        "AV": "Clean electricity investment property",
        "AW": "Reportable transactions",
        "AX": "Corporate alternative minimum tax (CAMT)",
        "AY": "Foreign partners, Form 8990, Schedule A",
        "AZ": "Reimbursement of preformation expenditures",
        "ZZ": "Other",
    },
}

# Codes captioned only in the instructions' "List of Codes for Schedule K-1 (Form 1065)" (2025 i1065sk1, read
# 2026-12-24); codes the list marks "Reserved for future use" stay refused.
FROM_CODE_LIST = {
    "11": {"L": "Any income, gain, or loss to the partnership from a distribution under section 751(b)",
           "N": "Gain eligible for section 1045 rollover (replacement stock not purchased by the partnership)"},
    "15": {"C": "Low-income housing credit (section 42(j)(5)) from post-2007 buildings",
           "D": "Low-income housing credit (other) from post-2007 buildings",
           "P": "Unused investment credit from the qualifying advanced coal project credit or qualifying "
                "gasification project credit"},
    "19": {"F": "Distributions of cash or marketable securities for performing services",
           "G": "Distributions of property other than cash or marketable securities for performing services"},
    "20": {"F": "Recapture of low-income housing credit for section 42(j)(5) partnerships",
           "G": "Recapture of low-income housing credit for other partnerships"},
}
for _box, _added in FROM_CODE_LIST.items():
    _merged = dict(CODE_CAPTIONS[_box], **_added)
    CODE_CAPTIONS[_box] = {c: _merged[c] for c in sorted(_merged, key=lambda c: (c == "ZZ", len(c), c))}

# Codes whose amounts are never negative on the K-1.
NONNEGATIVE = {"13", "18", "19"} | {"14B", "14C"}

_KEY = re.compile(r"^(11|13|14|15|17|18|19|20)([A-Z]{1,2})$")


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
