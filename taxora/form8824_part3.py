"""Form 8824 (2025), Like-Kind Exchanges, Part III lines 12-25 for a real property exchange.

Sources: f8824--2025.pdf (sha256 0d61359b...) and the 2025 Instructions for Form 8824
(https://www.irs.gov/pub/irs-prior/i8824--2025.pdf, sha256 a7a45184...), lines 15, 18, 20, 21 and the
Taylor/Finley example.

Built: lines 12-14 (other property given up, reported as a sale), 15 (cash + FMV of other property + net
liabilities assumed by the other party, less exchange expenses, not below zero), 16-20, line 21 for section 1245
real property (smaller of the recapture amount or line 20 plus the FMV of non-1245 like-kind property received),
lines 22-25 and the Form 8824 routing of lines 21 and 22.
Refused: section 1250/1252/1254/1255 recapture, the installment method, section 121 property used as a home,
related-party deferred gain, and a line 22 gain of a character other than section 1231 or capital.
Entered, not computed: the section 1245(a)(1) recapture amount, from Form 4797 Part III.
Lines 25a-25c: line 25 allocated by the entered FMVs of the classes received (fmv_received_by_class).

tax_year=2024: f8824--2024.pdf and i8824--2024.pdf (pinned) print the same lines 12-25 and line 18 and
21 rules, so the same arithmetic applies.

tax_year=2026: f8824--2026.pdf (sha256 7f9da342..., data/irs-2026-pdf-sha256.json). Lines 12-25 are the same; line 21 goes to Form 4797 line 17. The 2026 Instructions for Form 8824 are not pinned: the line 15, 18 and 21 rules used are those printed on the 2026 form face, with the expense and recapture ordering kept as the 2025 arithmetic and to be confirmed by the reviewer.
"""
from taxora.individual_payroll import WorkpaperError, cents, usd, guided

FORM = "Form 8824"


def _n(v):
    n = cents(v, True)
    if n < 0:
        raise guided("Form 8824", "Part III amounts",
            "Enter this amount as a positive value.",
            "Enter the amount as a positive value without a minus sign.")
    return n


def part3(*, fmv_other_given="0.00", basis_other_given="0.00", cash_received="0.00", fmv_other_received="0.00",
          liabilities_assumed_by_other="0.00", liabilities_assumed_by_you="0.00", cash_paid="0.00",
          exchange_expenses="0.00", basis_like_kind_given, fmv_like_kind_received,
          section_1245_recapture="0.00", fmv_non_1245_like_kind_received="0.00", line22_character,
          other_recapture_property=False, installment_method=False, used_as_home=False, related_party=False,
          reviewed=False, tax_year=2025, fmv_received_by_class=None) -> dict:
    if tax_year not in (2024, 2025, 2026):
        raise guided("Form 8824", "Tax year", "Form 8824 Part III is built for 2024, 2025 and 2026.",
                     "Use tax year 2024, 2025 or 2026.")
    if reviewed is not True:
        raise guided("Part III", "Review",
            "Form 8824 must be reviewed before it is used.",
            "Review the Form 8824 input and set it reviewed.")
    if other_recapture_property or installment_method or used_as_home or related_party:
        raise guided("Part III", "Scope",
            "Section 1250/1252/1254/1255 recapture, the installment method, property used as a home "
                             "and related-party exchanges are not built; work them by hand from the instructions.",
            "Figure this exchange by hand from the Form 8824 instructions.")
    if line22_character not in ("1231", "capital"):
        raise guided("Form 8824", "Line 22",
            "Say whether the line 22 gain is section 1231 or capital.",
            "Say whether the gain is section 1231 or capital.")
    l12, l13 = _n(fmv_other_given), _n(basis_other_given)
    l14 = l12 - l13
    other_assumed, you_assumed = _n(liabilities_assumed_by_other), _n(liabilities_assumed_by_you)
    expenses = _n(exchange_expenses)
    # i8824 2025 lines 15 and 15a: net liabilities assumed by the other party are the excess of those liabilities over
    # the liabilities you assumed, the cash you paid and the FMV of other property you gave up.
    net_liab_received = max(0, other_assumed - you_assumed - _n(cash_paid) - l12)
    l15 = max(0, _n(cash_received) + _n(fmv_other_received) + net_liab_received - expenses)
    l16 = _n(fmv_like_kind_received)
    l17 = l15 + l16
    expenses_not_used = max(0, expenses - (_n(cash_received) + _n(fmv_other_received) + net_liab_received))
    net_paid = max(0, you_assumed + _n(cash_paid) + l12 - other_assumed)
    l18 = _n(basis_like_kind_given) + net_paid + expenses_not_used
    l19 = l17 - l18
    l20 = max(0, min(l15, l19))
    recapture = _n(section_1245_recapture)
    l21 = min(recapture, l20 + _n(fmv_non_1245_like_kind_received)) if recapture else 0
    l22 = max(0, l20 - l21)
    l23 = l21 + l22
    l24 = l19 - l23
    l25 = l18 + l23 - l15
    alloc = None
    if fmv_received_by_class is not None:
        # Lines 25a-25c (i8824 2025): line 25 allocated to the like-kind section 1250 (a), section 1245/1252/1254/1255
        # (b) and intangible (c) property received, in proportion to their FMVs; the last class with a value takes
        # the rounding remainder so the three add up to line 25.
        if type(fmv_received_by_class) is not dict or not set(fmv_received_by_class) <= {"25a", "25b", "25c"} \
                or not fmv_received_by_class:
            raise guided("Form 8824", "Lines 25a-25c",
                "Give the FMV of the like-kind property received by class as 25a, 25b and 25c.",
                "Enter the FMV of the section 1250, section 1245/1252/1254/1255 and intangible property received.")
        fmv = {k: _n(fmv_received_by_class.get(k, "0")) for k in ("25a", "25b", "25c")}
        if sum(fmv.values()) != l16:
            raise guided("Form 8824", "Lines 25a-25c",
                "The FMVs by class must add up to line 16 (FMV of like-kind property received).",
                "Correct the class FMVs so they add up to line 16.")
        used = [k for k in fmv if fmv[k]]
        alloc, left = {}, l25
        for k in fmv:
            if not fmv[k]:
                alloc[k] = 0
            elif k == used[-1]:
                alloc[k] = left
            else:
                share = (l25 * fmv[k] * 2 + l16) // (2 * l16)
                alloc[k] = share
                left -= share
    result = {
        "tax_year": tax_year,
        "lines": {"12": usd(l12), "13": usd(l13), "14": usd(l14), "15": usd(l15), "16": usd(l16), "17": usd(l17),
                  "18": usd(l18), "19": usd(l19), "20": usd(l20), "21": usd(l21), "22": usd(l22), "23": usd(l23),
                  "24": usd(l24), "25": usd(l25)},
        "to_form_4797_line_16": usd(l21),
        "to_form_4797_line_5" if line22_character == "1231" else "to_schedule_d": usd(l22),
        "line_14_reported_as_sale": usd(l14),
        "lines_25a_25c": None if alloc is None else {k: usd(v) for k, v in alloc.items()},
        "source": f"{tax_year} Instructions for Form 8824, lines 15-25",
    }
    if tax_year == 2026:
        result["to_form_4797_line_17"] = result.pop("to_form_4797_line_16")
        if line22_character == "1231":
            result["to_form_4797_section_1231"] = result.pop("to_form_4797_line_5")
        result["source"] = "2026 Form 8824 face; expense and recapture ordering from the 2025 instructions"
        result["unverified"] = ("UNVERIFIED: the 2026 Instructions for Form 8824 are not pinned; the line 15, 18 and 21 "
                                "ordering follows the 2025 instructions and needs a preparer's check.")
    return result
