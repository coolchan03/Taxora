"""Form 709 (2024 and 2025) return assembly: Schedule A Part 4, Schedules B, C and D, and Part 2
lines 1-19.

Sources (pinned): f709--2024.pdf / i709--2024.pdf (annual exclusion $18,000, basic exclusion
$13,610,000, basic credit $5,389,800, GST exemption $13,610,000, Table for Computing Gift Tax);
f709--2025.pdf / i709--2025.pdf (annual exclusion $19,000, basic exclusion $13,990,000, basic
credit $5,541,800, Table for Computing Gift Tax). Each year uses only its own amounts. The parts are computed by the
already-reviewed modules:
  - Schedule A Part 4: ``form709_schedule_a_deductions`` or, for split gifts, ``form709_split_gifts``
    (lines 1-3, 8-11 on the one-half shares; lines 4-7 are zero because gifts to the spouse and
    charities are not split here);
  - Schedule B lines 1-3 and Schedule C lines 1-5;
  - Schedule D when GST is present (its tax goes to Schedule A Part 4 line 10 and Part 2 line 16);
  - Part 2 lines 1-19 through ``form709_tax.gift_tax``.
The caller supplies only reviewed Part 2 inputs that are not on the schedules: prior credits
(line 8), specific exemption (line 10), foreign gift tax credit (line 13) and tax prepaid
(line 18), each defaulting to zero.

Refused (ValueError): a tax year other than 2024 or 2025; an unreviewed input set; split gifts combined
with GST or non-third-party gift kinds (not supported here); any refusal from the part modules;
a split-gift Schedule D list (Schedule D items for split gifts are not modeled here).
"""
from decimal import Decimal

from taxora.form709_schedule_a_deductions import schedule_a_part4_deductions
from taxora.form709_schedule_d import schedule_d
from taxora.form709_schedules_b_c import BASIC_EXCLUSION, schedule_b, schedule_c
from taxora.form709_split_gifts import split_schedule_a_part4
from taxora.form709_tax import gift_tax
from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
FORM = "Form 709"
SCHEMA = "taxora/form709-return/2025/1"


def _amount(label, value):
    if value is None:
        raise refuse(FORM, 'n/a', f"Missing Form 709 {label}; enter 0 if none.", f"Missing Form 709 {label}; enter 0 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < 0:
        raise refuse(FORM, 'n/a', f"Form 709 {label} can't be negative.", f"Form 709 {label} can't be negative.")
    return amount


def build_form709(*, gifts, reviewed, split_eligibility=None, prior_periods=(),
                  basic_exclusion=None, dsue_spouses=(), restored_exclusion="0", gst=None,
                  prior_credits="0", specific_exemption="0", foreign_credit="0", prepaid="0",
                  tax_year=2025):
    """Assemble one reviewed 2024 or 2025 Form 709 from its reviewed parts.

    ``split_eligibility``: when given, the return is a split-gift return and every gift must use the
    split form ``{"by": "self"|"spouse", "donee", "amount", "interest"}``; ``None`` uses the normal
    Schedule A Part 4 gift form (with ``kind``). ``gst``: ``None`` or keyword arguments for
    ``form709_schedule_d.schedule_d`` without ``reviewed``.
    """
    if type(tax_year) is not int or tax_year not in BASIC_EXCLUSION:
        raise refuse(FORM, 'Tax year', f"Form 709 return assembly is built for tax years 2024 and 2025, not {tax_year!r}.",
                     "Use tax year 2024 or 2025, whose official instructions are pinned.")
    if reviewed is not True:
        raise refuse(FORM, 'n/a', "Form 709 return assembly requires an explicitly reviewed input set.", "Form 709 return assembly requires an explicitly reviewed input set.")
    gst_result = None
    if split_eligibility is not None:
        if gst is not None:
            raise refuse(FORM, 'n/a', "Form 709 split gifts with GST are not built; refused.", "Form 709 split gifts with GST are not built; refused.")
        schedule_a = split_schedule_a_part4(gifts=gifts, eligibility=split_eligibility, reviewed=True,
                                            tax_year=tax_year)
        schedule_a = {**{str(n): ZERO for n in range(1, 12)}, **schedule_a}
        schedule_a["10"] = ZERO
        schedule_a["11"] = schedule_a["9"]
    else:
        schedule_a = schedule_a_part4_deductions(gifts=gifts, gst_tax_payable="0", reviewed=True,
                                                 tax_year=tax_year)
        if gst is not None:
            gst_result = schedule_d(**gst, reviewed=True, tax_year=tax_year)
            schedule_a = dict(schedule_a)
            schedule_a["10"] = gst_result["schedule_a_part4_line_10"]
            schedule_a["11"] = schedule_a["9"] + schedule_a["10"]

    b = schedule_b(periods=prior_periods, reviewed=True)
    c = schedule_c(line1=BASIC_EXCLUSION[tax_year] if basic_exclusion is None else basic_exclusion,
                   dsue_spouses=dsue_spouses, restored_exclusion=restored_exclusion, reviewed=True,
                   tax_year=tax_year)

    line7_credit = c["part2_line_7"]
    line13_credit = _amount("line 13 foreign gift tax credit", foreign_credit)
    line16_gst = ZERO if gst_result is None else gst_result["part2_line_16"]
    line18_prepaid = _amount("line 18 tax prepaid", prepaid)
    line10_exemption = _amount("line 10 specific exemption", specific_exemption)
    line8_prior = _amount("line 8 prior credits", prior_credits)
    tax = gift_tax(sched_a_line11_current_taxable=str(schedule_a["11"]),
                   sched_b_line3_prior_taxable=str(b["part2_line_2"]),
                   line7_applicable_credit=str(line7_credit), line8_prior_credits=str(line8_prior),
                   line10_specific_exemption=str(line10_exemption),
                   line13_foreign_credit=str(line13_credit), line16_gst_tax=str(line16_gst),
                   line18_prepaid=str(line18_prepaid), tax_year=tax_year)
    lines = {
        "1": schedule_a["11"], "2": b["part2_line_2"], "3": tax["3"], "4": tax["4"], "5": tax["5"],
        "6": tax["6"], "7": line7_credit, "8": line8_prior, "9": tax["9"], "10": line10_exemption,
        "11": tax["11"], "12": tax["12"], "13": line13_credit, "14": tax["14"], "15": tax["15"],
        "16": line16_gst, "17": tax["17"], "18": line18_prepaid, "19": tax["19"],
    }
    return {"schema": SCHEMA if tax_year == 2025 else SCHEMA.replace("/2025/", f"/{tax_year}/"),
            "form": FORM, "tax_year": tax_year, "schedule_a_part4": schedule_a,
            "schedule_b": b, "schedule_c": c, "schedule_d": gst_result, "part2": lines,
            "gift_tax_payable": lines["19"]}
