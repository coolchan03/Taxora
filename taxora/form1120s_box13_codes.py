"""Schedule K-1 (Form 1120-S) box 13 credit codes, 2025.

Captions transcribed from the "Box 13. Credits" List of Codes in i1120ssk--2025.pdf
(local references copy, read with pdftotext -raw; line breaks joined with spaces).
Codes AN and BD-BG are reserved for future use and are refused.
Rough draft: captions are checked against the raw text, not against a rendered page.
"""

from .diagnostics import refuse


BOX13_CODE_CAPTIONS = {
    "A": "Zero-emission nuclear power production credit",
    "B": "Credit for production from advanced nuclear power facilities",
    "C": "Low-income housing credit (section 42(j)(5)) from post-2007 buildings",
    "D": "Low-income housing credit (other) from post-2007 buildings",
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
    "P": "Unused investment credit from the qualifying advanced coal project credit or qualifying gasification project credit allocated from cooperatives",
    "Q": "Unused investment credit from the qualifying advanced energy project credit allocated from cooperatives",
    "R": "Unused investment credit from the advanced manufacturing investment credit allocated from cooperatives",
    "S": "Unused investment credit from clean electricity credit allocated from cooperatives",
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
    "AE": "Credit for small employer pension plan startup costs",
    "AF": "Credit for small employer auto-enrollment",
    "AG": "Credit for military spouse participation",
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
    "AZ": "Qualified commercial clean vehicle credit",
    "BA": "Credit for small employer health insurance premiums",
    "BB": "Employer credit for paid family and medical leave",
    "BC": "Eligible credits from transferor(s) under section 6418",
    "ZZ": "Other credits",
}

BOX13_RESERVED = ("AN", "BD", "BE", "BF", "BG")


def box13_caption(code: str) -> str:
    """Return the printed caption for a box 13 code. Unknown and reserved codes are refused."""
    if code in BOX13_RESERVED:
        raise refuse('Form 1120S', 'n/a', f"Schedule K-1 box 13 code {code} is reserved for future use.", f"Schedule K-1 box 13 code {code} is reserved for future use.")
    if code not in BOX13_CODE_CAPTIONS:
        raise refuse('Form 1120S', 'n/a', f"Schedule K-1 box 13 code {code!r} is not on the printed 2025 list.", f"Schedule K-1 box 13 code {code!r} is not on the printed 2025 list.")
    return BOX13_CODE_CAPTIONS[code]


def box13_rows(amounts: dict) -> list:
    """Return printed-order rows (code, caption, amount) for the box 13 items a shareholder has.

    Every code is validated with box13_caption (unknown and reserved codes are refused). A blank
    amount is refused, never zeroed. Rows follow the printed List of Codes order.
    """
    from decimal import Decimal
    from taxora.money import money

    for code in amounts:
        box13_caption(code)  # raises for unknown or reserved codes
    rows = []
    for code, caption in BOX13_CODE_CAPTIONS.items():
        if code in amounts:
            value = amounts[code]
            if value is None:
                raise refuse('Form 1120S', 'n/a', f"Missing amount for Schedule K-1 box 13 code {code}.", f"Missing amount for Schedule K-1 box 13 code {code}.")
            rows.append((code, caption, money(value)))
    return rows
