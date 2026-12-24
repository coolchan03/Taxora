"""2026 Schedule D (Form 1040) lines 1a-16 and line 21 from reviewed Form 8949 totals (calculation only).

Source pinned for 2026: f1040sd--2026.pdf, sha256 740d5abb79630ef1ef30e2b199e53685b666f9ec8aaf3137b221204eca6d0f9e
(data/irs-2026-pdf-sha256.json; the PDF was re-downloaded and hash-matched on 2026-12-22). Lines 7, 15 and 16 are the
form's own sums; line 17 and line 21 follow the form's flow chart; the $3,000 / $1,500 loss limit is printed on line 21.

Not pinned for 2026, so NOT built here (fail closed, see SCHEDULE_D_2026_REFUSAL):
- Form 8949 (2026): f8949--2026 and i8949--2026 are still 2025 revisions. Lines 1b, 2, 3, 8b, 9 and 10 are therefore
  reviewed totals entered by the caller, not computed from rows.
- Schedule D instructions (i1040sd--2026): the Capital Loss Carryover Worksheet (lines 6 and 14 are reviewed inputs),
  the 28% Rate Gain Worksheet and the Unrecaptured Section 1250 Gain Worksheet (lines 18 and 19), and the Schedule D
  Tax Worksheet. Lines 15 and 16 both gains are built only for the printed line 20 "Yes" path.
- Tax is figured by form1040_from_data, not here.

Amounts are exact decimal strings in, two-decimal strings out.
"""
from __future__ import annotations

from .individual_payroll import WorkpaperError, cents, usd, guided

STATUSES = ("single", "mfj", "mfs", "hoh", "qss")

SCHEDULE_D_2026_REFUSAL = (
    "2026 Schedule D beyond lines 1a-16 and line 21 is not built. Form 8949 (2026) (f8949--2026.pdf, i8949--2026.pdf) "
    "and the Schedule D instructions (i1040sd--2026.pdf) are not pinned for 2026: data/irs-2026-pdf-sha256.json lists "
    "them as 2025 revisions (checked 2026-12-22). Not built: the 2026 Capital Loss Carryover Worksheet, the 28% Rate "
    "Gain Worksheet and Unrecaptured Section 1250 Gain Worksheet (lines 18-19), and the Schedule D Tax Worksheet. Lines "
    "15 and 16 both gains are refused for that reason. Unblock: when irs.gov posts 2026 revisions, run "
    "scripts/acquire_2026_references.py, pin the verified hashes in data/irs-2026-pdf-sha256.json, then add the "
    "worksheets with hand-checked tests. Do not use 2025 Schedule D rules for 2026. See YEAR_2026_STATUS.md."
)

BOTH_GAINS_REFUSAL = (
    "Schedule D 2026 line 17 is Yes (lines 15 and 16 are both gains). The return is built only when line 20 is Yes: "
    "lines 18 and 19 zero or blank and no Form 4952, stated in part3. Otherwise the Schedule D Tax Worksheet, the "
    "28% Rate Gain Worksheet and the Unrecaptured Section 1250 Gain Worksheet are needed, and i1040sd--2026.pdf is "
    "not pinned."
)

LINE22_NOTE = (
    "Line 22 tax is figured with Form 1040 line 16, not here: with qualified dividends on line 3a, the Qualified "
    "Dividends and Capital Gain Tax Worksheet; otherwise the Tax Table or Tax Computation Worksheet."
)

LOSS_LIMIT = {"mfs": 150000, "default": 300000}  # line 21: $3,000, or $1,500 if married filing separately


def _need(ok, msg):
    if not ok:
        raise guided("Schedule D (Form 1040)", "Lines 1a to 21",
            msg,
            "Correct the 2026 Schedule D entry this message names, then recompute.")


def _carry(name, v):
    return cents(v)  # rejects negative input; carryovers are entered as positive amounts


def schedule_d_2026(*, filing_status, line1a="0", line1b="0", line2="0", line3="0", line4="0", line5="0",
                    line8a="0", line8b="0", line9="0", line10="0", line11="0", line12="0", line13="0",
                    carryover=None, part3=None):
    """Schedule D 2026 lines 1a-16 and line 21.

    line1b, line2, line3, line8b, line9 and line10 are reviewed Form 8949 box totals (gain or loss, signed).
    carryover: {"line6": positive short-term carryover, "line14": positive long-term carryover} from the
    reviewed 2025 Capital Loss Carryover Worksheet; both default to zero.
    part3: needed when lines 15 and 16 are both gains. {"line18": "0", "line19": "0", "filing_form4952": False,
    "reviewed": True} is the reviewer's statement that lines 18 and 19 are zero or blank and Form 4952 is not filed,
    so line 20 is Yes (printed on f1040sd--2026) and the Qualified Dividends and Capital Gain Tax Worksheet applies.
    Any other answer needs the Schedule D Tax Worksheet, which is not built.
    """
    _need(filing_status in STATUSES, "Unsupported filing status.")
    carryover = carryover if carryover is not None else {"line6": "0", "line14": "0"}
    _need(set(carryover) == {"line6", "line14"}, "Carryover needs line6 and line14.")
    c6 = _carry("Schedule D line 6", carryover["line6"])
    c14 = _carry("Schedule D line 14", carryover["line14"])

    s = {
        "1a": cents(line1a, True), "1b": cents(line1b, True), "2": cents(line2, True), "3": cents(line3, True),
        "4": cents(line4, True), "5": cents(line5, True), "6": -c6,
        "8a": cents(line8a, True), "8b": cents(line8b, True), "9": cents(line9, True), "10": cents(line10, True),
        "11": cents(line11, True), "12": cents(line12, True), "13": cents(line13, True), "14": -c14,
    }
    l7 = sum(s[k] for k in ("1a", "1b", "2", "3", "4", "5", "6"))
    l15 = sum(s[k] for k in ("8a", "8b", "9", "10", "11", "12", "13", "14"))
    l16 = l7 + l15

    lines = {**s, "7": l7, "15": l15, "16": l16}
    out = {"tax_year": 2026, "questions": {}, "carryover_used": {"line6": usd(c6), "line14": usd(c14)}}

    if l16 > 0:
        if l15 > 0:
            # Line 17 is Yes: lines 18-20. Only the line 20 "Yes" answer (QDCGT worksheet) is built.
            if part3 is None:
                raise guided("Schedule D (Form 1040)", "Line 17",
                    BOTH_GAINS_REFUSAL,
                    "State in part3 whether lines 18 and 19 are zero and Form 4952 is not filed.")
            _need(type(part3) is dict and set(part3) == {"line18", "line19", "filing_form4952", "reviewed"}
                  and part3["reviewed"] is True and type(part3["filing_form4952"]) is bool,
                  "part3 needs line18, line19, filing_form4952 and reviewed=True.")
            if cents(part3["line18"]) or cents(part3["line19"]) or part3["filing_form4952"]:
                raise guided("Schedule D (Form 1040)", "Line 20",
                    BOTH_GAINS_REFUSAL,
                    "Figure the Schedule D Tax Worksheet outside the package.")
            lines["18"] = lines["19"] = 0
            out["questions"]["17"] = "yes"
            out["questions"]["20"] = "yes"
        else:
            out["questions"]["17"] = "no"
        out["questions"]["21"] = "skipped"
        form1040_7a = l16
        line21 = 0
        out["line22_required"] = l15 <= 0
    elif l16 < 0:
        out["questions"]["17"] = "skipped"
        limit = LOSS_LIMIT["mfs" if filing_status == "mfs" else "default"]
        line21 = -min(-l16, limit)
        form1040_7a = line21
        # The amount above the limit carries to 2027 through the Capital Loss Carryover Worksheet, which is not
        # pinned for 2026; it is flagged, not computed.
        out["carryover_worksheet_required"] = (-l16) > limit
        out["line22_required"] = True
    else:
        out["questions"]["17"] = "skipped"
        out["questions"]["21"] = "skipped"
        form1040_7a = 0
        line21 = 0
        out["line22_required"] = True

    lines["21"] = line21
    out["lines"] = {k: usd(v) for k, v in lines.items()}
    out["form1040_line7a"] = usd(form1040_7a)
    out["tax_on_line22_computed"] = False
    if out["line22_required"]:
        out["line22"] = {"question": "qualified dividends on Form 1040 line 3a", "computed": False,
                         "reason": LINE22_NOTE}
    return out
