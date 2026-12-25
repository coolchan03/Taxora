"""Form 6765 (Rev. December 2024), Credit for Increasing Research Activities: Sections A-D and F (lines 1-48).

Sources (pinned): f6765 (Rev. December 2024, the only revision posted; the owner approved using it for 2025), data/irs-v1-sources-sha256.json.
  Section F: line 47 = 45 + 46; line 48 = 42 + 43 + 44 + 47 (carried to line 5 for the regular credit or line 20 for the alternative simplified credit).
  Section A (regular): 4 = 2 - 3 (not below 0); 8 = 7 x 6; 9 = 5 - 8 (not below 0); 10 = 50% of 5; 11 = smaller of 9 or 10; 12 = 1 + 4 + 11;
    13 = 12 x 15.8% if the section 280C reduced credit is elected, otherwise 12 x 20%.
  Section B (alternative simplified): 17 = 15 - 16 (not below 0); 18 = 14 + 17; 19 = 20% of 18; 22 = 21 / 6; 23 = 20 - 22 (not below 0);
    24 = 14% of 23, or 6% of 20 when a prior-3-year QRE total is missing (lines 22 and 23 skipped); 25 = 19 + 24; 26 = 25 x 79% if 280C is elected, otherwise 25.
  Section C: 28 = credit (13 or 26) - 27, not below 0; 30 = 28 + 29; 32 = 30 - 31 for estates and trusts.
  Section D: 34 is the elected payroll tax amount (not above $500,000); 36 = smaller of 28 or 34 for partnerships and S corporations, otherwise the
    smallest of 28, 34 or 35.
Refused (ValueError): a fixed-base percentage above 16%; line 34 above $500,000 or an election by an entity that is not a qualified small business;
negative amounts; an unrecognized method; a payroll election without line 34; a controlled group (statement rules not pinned); an unreviewed input.
Entered, not computed: fixed-base percentage (6), average gross receipts (7), qualified research expense components (42-46), Form 8932 wages (27),
flow-through credit (29), trust allocation (31), general business credit carryforward (35).
Not built here: Section E and the Section G detail (built in taxora/form6765_section_g.py), the fixed-base percentage computation, the controlled-group statement and the
ASC 730 Appendices. The Dec 2025 instructions (i6765) were not used for rule changes; if they differ, this module needs a re-check.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
CENT = Decimal("0.01")
PAYROLL_LIMIT = Decimal("500000")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 6765', 'n/a', f"Form 6765 {label} cannot be negative.", f"Form 6765 {label} cannot be negative.")
    return m


def _r(x):
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def qre_summary(*, wages, supplies, computer_rental, contract_research, basic_research="0"):
    l42, l43, l44 = _a("line 42", wages), _a("line 43", supplies), _a("line 44", computer_rental)
    l45, l46 = _a("line 45", contract_research), _a("line 46", basic_research)
    l47 = l45 + l46
    return {"line47": l47, "line48": l42 + l43 + l44 + l47}


def research_credit(*, method, qres, energy_consortia="0", basic_research_payments="0", base_period_amount="0",
                    fixed_base_percentage="0", average_gross_receipts="0", prior_three_year_qres=None,
                    elect_280c=False, wages_also_in_8932="0", flow_through_credit="0", entity="other",
                    eligible_small_business=False, payroll_election=False, payroll_amount="0", gbc_carryforward="0",
                    allocated_to_beneficiaries="0", controlled_group=False, reviewed=False):
    if not reviewed:
        raise refuse('Form 6765', 'n/a', "Form 6765 input must be reviewed.", "Form 6765 input must be reviewed.")
    if controlled_group:
        raise refuse('Form 6765', 'n/a', "Form 6765 controlled groups need the instructions' allocation statement; not supported.", "Form 6765 controlled groups need the instructions' allocation statement; not supported.")
    if method not in ("regular", "asc"):
        raise refuse('Form 6765', 'n/a', "Form 6765 method must be regular or asc.", "Form 6765 method must be regular or asc.")
    if entity not in ("other", "partnership_or_s_corporation", "estate_or_trust"):
        raise refuse('Form 6765', 'n/a', "Form 6765 entity is not recognized.", "Form 6765 entity is not recognized.")
    l_qre = _a("QREs (line 48)", qres)
    l1_14 = _a("energy consortia", energy_consortia)
    basic = _a("basic research payments", basic_research_payments)
    base = _a("qualified organization base period amount", base_period_amount)
    l_basic_net = max(ZERO, basic - base)
    out = {"line48": l_qre}
    if method == "regular":
        pct = Decimal(str(fixed_base_percentage))
        if pct < 0 or pct > Decimal("0.16"):
            raise refuse('Form 6765', '6', "Form 6765 line 6 fixed-base percentage cannot exceed 16% (0.16).", "Form 6765 line 6 fixed-base percentage cannot exceed 16% (0.16).")
        l7 = _a("line 7", average_gross_receipts)
        l8 = _r(l7 * pct)
        l9 = max(ZERO, l_qre - l8)
        l10 = _r(l_qre * Decimal("0.50"))
        l11 = min(l9, l10)
        l12 = l1_14 + l_basic_net + l11
        credit = _r(l12 * (Decimal("0.158") if elect_280c else Decimal("0.20")))
        out.update({"line4": l_basic_net, "line8": l8, "line9": l9, "line10": l10, "line11": l11, "line12": l12, "line13": credit})
    else:
        l18 = l1_14 + l_basic_net
        l19 = _r(l18 * Decimal("0.20"))
        if prior_three_year_qres is None:
            l24 = _r(l_qre * Decimal("0.06"))
            out.update({"line22": None, "line23": None})
        else:
            l21 = _a("line 21", prior_three_year_qres)
            l22 = _r(l21 / Decimal("6.0"))
            l23 = max(ZERO, l_qre - l22)
            l24 = _r(l23 * Decimal("0.14"))
            out.update({"line21": l21, "line22": l22, "line23": l23})
        l25 = l19 + l24
        credit = _r(l25 * Decimal("0.79")) if elect_280c else l25
        out.update({"line17": l_basic_net, "line18": l18, "line19": l19, "line24": l24, "line25": l25, "line26": credit})
    l27 = _a("line 27", wages_also_in_8932)
    l28 = max(ZERO, credit - l27)
    l29 = _a("line 29", flow_through_credit)
    l30 = l28 + l29
    out.update({"line27": l27, "line28": l28, "line29": l29, "line30": l30})
    if entity == "estate_or_trust":
        l31 = _a("line 31", allocated_to_beneficiaries)
        if l31 > l30:
            raise refuse('Form 6765', '31', "Form 6765 line 31 cannot exceed line 30.", "Form 6765 line 31 cannot exceed line 30.")
        out.update({"line31": l31, "line32": l30 - l31})
        final = l30 - l31
    else:
        if _a("line 31", allocated_to_beneficiaries) != 0:
            raise refuse('Form 6765', '31', "Form 6765 line 31 applies only to estates and trusts.", "Form 6765 line 31 applies only to estates and trusts.")
        final = l30
    if payroll_election:
        if not eligible_small_business:
            raise refuse('Form 6765', 'n/a', "Form 6765 payroll tax election requires a qualified small business.", "Form 6765 payroll tax election requires a qualified small business.")
        l34 = _a("line 34", payroll_amount)
        if l34 > PAYROLL_LIMIT:
            raise refuse('Form 6765', '34', "Form 6765 line 34 cannot exceed $500,000.", "Form 6765 line 34 cannot exceed $500,000.")
        if l34 == 0:
            raise refuse('Form 6765', '34', "Form 6765 payroll election needs a line 34 amount.", "Form 6765 payroll election needs a line 34 amount.")
        l35 = _a("line 35", gbc_carryforward)
        l36 = min(l28, l34) if entity == "partnership_or_s_corporation" else min(l28, l34, l35)
        out.update({"line34": l34, "line35": l35, "line36": l36, "form8974_part1_col_e": l36})
        if entity == "partnership_or_s_corporation":
            out["schedule_k_credit"] = l30 - l36
    elif entity == "partnership_or_s_corporation":
        out["schedule_k_credit"] = l30
    if entity != "partnership_or_s_corporation":
        out["form3800_line"] = "4i" if eligible_small_business else "1c"
        out["form3800_amount"] = final
    return out
