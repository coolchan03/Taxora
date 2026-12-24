"""Form 8815 (2025), Exclusion of Interest From Series EE and I U.S. Savings Bonds Issued After 1989.

Source: f8815--2025.pdf (irs.gov/pub/irs-prior/f8815--2025.pdf, read 2026-12-24, sha256 940b6af5...,
data/irs-v1-sources-sha256.json), form lines 2-14 and the instructions on pages 3-4 (Line 6 Worksheet, Line 9 Worksheet).
  4 = 2 - 3 (zero or less: no exclusion); 7 = 1.000 when line 4 is at least line 5, else 4 / 5 rounded to three places;
  8 = 6 x 7; line 9 (modified AGI) of $114,500 or more ($179,250 MFJ) stops the form; 10 = $99,500 ($149,250 MFJ);
  11 = 9 - 10 (zero or less: line 13 is 0); 12 = 11 / $15,000 ($30,000 MFJ) rounded to three places; 13 = 8 x 12;
  14 = 8 - 13 (to Schedule B line 3).
  Line 6 Worksheet: 6 = line 5 - (50% of the face value of paper series EE bonds + the face value of electronic EE and all
  I bonds), less the interest reported in earlier years (line 8).
  Line 9 Worksheet: Schedule B line 2 + Form 1040 lines 1z, 3b, 4b, 5b, 6b, 7a + Schedule 1 lines 1-7 and 9, less
  Schedule 1 lines 11-20, 23 and 25, plus Form 2555 lines 45 and 50, Form 4563 line 15, the employer adoption benefit
  exclusion and the Puerto Rico exclusion (figured by the caller: form1040_from_data does it from the return).
Refused: married filing separately (who can take the exclusion, item 3); negative amounts; line 3 or 6 out of range.
Not built: the royalty interest "dummy" Form 4952 computation (Line 9 step 6); the caller enters Schedule E as figured.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import CENT, money

ZERO = Decimal("0.00")
THREE = Decimal("0.001")
LIMITS = {"mfj": (Decimal(149250), Decimal(179250), Decimal(30000))}
OTHER = (Decimal(99500), Decimal(114500), Decimal(15000))


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise ValueError(f"Form 8815 {label} cannot be negative.")
    return m


def line6_worksheet(*, proceeds_line5, paper_ee_face_value="0", electronic_ee_and_i_face_value="0",
                    interest_reported_before="0"):
    """Form 8815 Line 6 Worksheet (2025 instructions)."""
    w = {"1": _a("Line 6 Worksheet line 1", proceeds_line5), "2": _a("paper EE face value", paper_ee_face_value)}
    w["3"] = (w["2"] * Decimal("0.50")).quantize(CENT, rounding=ROUND_HALF_UP)
    w["4"] = _a("electronic EE and I face value", electronic_ee_and_i_face_value)
    w["5"] = w["3"] + w["4"]
    w["6"] = w["1"] - w["5"]
    w["7"] = _a("interest reported in earlier years", interest_reported_before)
    w["8"] = w["6"] - w["7"]
    if w["6"] < 0 or w["8"] < 0:
        raise ValueError("Form 8815 Line 6 Worksheet came out below zero; check the face values and earlier interest.")
    return w


def form8815(*, filing_status, qualified_expenses_line2, nontaxable_benefits_line3="0", proceeds_line5,
             interest_line6, modified_agi_line9, reviewed):
    if reviewed is not True:
        raise ValueError("Form 8815 requires an explicitly reviewed input set.")
    if filing_status == "mfs":
        raise ValueError("Form 8815: married filing separately can't take the exclusion.")
    if filing_status not in ("single", "hoh", "qss", "mfj"):
        raise ValueError("Form 8815: unsupported filing status.")
    l = {"2": _a("line 2", qualified_expenses_line2), "3": _a("line 3", nontaxable_benefits_line3)}
    l["4"] = l["2"] - l["3"]
    out = {"lines": l, "14": ZERO}
    if l["4"] <= 0:
        out["stopped"] = "line 4 is zero or less"
        return out
    l["5"], l["6"] = _a("line 5", proceeds_line5), _a("line 6", interest_line6)
    if l["6"] > l["5"]:
        raise ValueError("Form 8815 line 6 (interest) can't be more than line 5 (proceeds).")
    l["7"] = Decimal("1.000") if l["4"] >= l["5"] else (l["4"] / l["5"]).quantize(THREE, rounding=ROUND_HALF_UP)
    l["8"] = (l["6"] * l["7"]).quantize(CENT, rounding=ROUND_HALF_UP)
    start, stop, span = LIMITS.get(filing_status, OTHER)
    l["9"] = money(str(modified_agi_line9))
    if l["9"] >= stop:
        out["stopped"] = f"line 9 is {stop} or more"
        return out
    l["10"] = start
    l["11"] = l["9"] - l["10"]
    if l["11"] <= 0:
        l["11"], l["13"] = ZERO, ZERO
    else:
        l["12"] = (l["11"] / span).quantize(THREE, rounding=ROUND_HALF_UP)
        l["13"] = (l["8"] * l["12"]).quantize(CENT, rounding=ROUND_HALF_UP)
    l["14"] = l["8"] - l["13"]
    out["14"] = l["14"]
    return out
