"""Ohio city business income tax returns, 2025: Cincinnati, Toledo, Dayton (Form R-B) and Akron (Form BR).

Official pinned sources (data/oh-2025-sources-sha256.json; references/state-local/US-OH/2025/):
  cincinnati-business.pdf (City of Cincinnati 2025 Business Tax Return with Schedule X and Schedule Y instructions;
    1.8% rate, line 8),
  toledo-business.pdf (2025 Toledo Business Return with Schedules X, Y and NOL; 2.5% rate, line 6),
  dayton-rb.pdf and dayton-rb-i.pdf (Form R-B, tax years 2017 to current, and instructions; 2.5% rate, line 8),
  akron-business.pdf and akron-business-i.pdf (Form BR 2022 Forward and instructions; 2.50% rate, line 5).

Each return reconciles federal taxable income on its own Schedule X (or Worksheet X) by entered additions and
deductions and allocates income by the average of the property, payroll (or wages) and receipts percentages that
have an amount everywhere; rental property is valued at 8 times the annual rent. A factor with nothing everywhere
is left out of the average, as each form's instructions direct. Cincinnati Schedule Y averages property, wages
and receipts; Toledo Schedule Y averages property, wages and receipts; Dayton Schedule Y averages property,
gross receipts and wages; Akron Worksheet Y averages property, wages and gross receipts. Where a return is not
apportioned the whole income is allocated to the city. Results are in dollars and cents, as the existing
state_oh_local and state_oh_local_business modules use. The $10 rules printed on each form are applied: a
balance due of $10 or less is not collected, and a refund of $10 or less is not issued (Akron moves a small
refund to the credit for next year; Cincinnati refuses a small refund request and asks for a credit instead).

Refused: unreviewed input, negative amounts where the form does not allow them, a factor inside the city larger
than everywhere, Schedule Y amounts when apportion is off, a loss or NOL larger than the income before it, and
refunds or carryforwards above the overpayment. Entered, not computed: penalty and interest amounts (IT/SD 2210
is built separately in taxora.state_oh_2210), prior-year loss carryforward amounts, and any credit other than the
line the form computes.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, whole
from taxora.money import money
from taxora.state_oh_local import _c, _over_ten
from taxora.release_scope import require_state_package
from .diagnostics import refuse

FOUR = Decimal("0.0001")
CINCINNATI_RATE = Decimal("0.018")
TOLEDO_RATE = Decimal("0.025")
DAYTON_RATE = Decimal("0.025")
AKRON_RATE = Decimal("0.025")


def _reviewed(form, reviewed):
    if not reviewed:
        raise refuse(form, "Review", f"{form} input must be reviewed.", "Review every entered amount before calculating.")


def _amount(form, label, value, *, negative=False, whole_dollars=False):
    try:
        raw = money("0" if value in (None, "") else str(value))
    except Exception:
        raise refuse(form, label, f"{form} {label} is not a dollar amount.", "Enter a dollar amount, for example 1250.00.") from None
    amount = whole(raw) if whole_dollars else _c(raw)
    if amount < 0 and not negative:
        raise refuse(form, label, f"{form} {label} cannot be negative.", f"Enter {label} as zero or more.")
    return amount


def _average(form, factors):
    """Average of the percentages whose everywhere amount is above zero; [(inside, everywhere, label)]."""
    percents = []
    for inside, everywhere, label in factors:
        if inside > everywhere:
            raise refuse(form, "Schedule Y", f"{form} Schedule Y: {label} inside the city cannot be more than {label} everywhere.",
                         "Check the inside and everywhere columns of Schedule Y.")
        if everywhere > 0:
            percents.append((inside / everywhere * 100).quantize(FOUR, rounding=ROUND_HALF_UP))
    if not percents:
        raise refuse(form, "Schedule Y", f"{form} Schedule Y: enter property, payroll or receipts everywhere to apportion income.",
                     "Fill at least one factor everywhere in Schedule Y, or turn apportion off.")
    return (sum(percents) / len(percents)).quantize(FOUR, rounding=ROUND_HALF_UP), percents


def _all_zero(**values):
    for value in values.values():
        if value in (None, ""):
            continue
        try:
            if money(str(value)) != 0:
                return False
        except Exception:
            return False
    return True


def compute_cincinnati_business(*, line_1_adjusted_federal_taxable_income="0",
                               schedule_x_capital_losses="0", schedule_x_income_taxes="0",
                               schedule_x_guaranteed_payments="0", schedule_x_intangible_income_5_percent="0",
                               schedule_x_reit_distributions="0", schedule_x_other_additions="0",
                               schedule_x_capital_gains="0", schedule_x_intangible_income_deduction="0",
                               schedule_x_other_exempt_income="0", line_4a_nol_deduction="0",
                               line_6_other_items="0", line_9a_estimates_paid="0", line_9b_credits_applied="0",
                               line_13_refund_requested="0", line_15_estimated_income_2026="0", apportion=False,
                               schedule_y_property_everywhere="0", schedule_y_property_cincinnati="0",
                               schedule_y_rent_everywhere="0", schedule_y_rent_cincinnati="0",
                               schedule_y_wages_everywhere="0", schedule_y_wages_cincinnati="0",
                               schedule_y_receipts_everywhere="0", schedule_y_receipts_cincinnati="0",
                               reviewed=False):
    """City of Cincinnati 2025 Business Tax Return (1.8%). Schedule X lines A-L feed line 2; Schedule Y feeds line 4b."""
    require_state_package("OH")
    form = "Cincinnati business return"
    _reviewed(form, reviewed)
    l = {}
    l["1"] = _amount(form, "line 1 adjusted federal taxable income", line_1_adjusted_federal_taxable_income, negative=True)
    for key, value in (("xa", schedule_x_capital_losses), ("xb", schedule_x_income_taxes), ("xc", schedule_x_guaranteed_payments),
                       ("xd", schedule_x_intangible_income_5_percent), ("xe", schedule_x_reit_distributions),
                       ("xf", schedule_x_other_additions), ("xh", schedule_x_capital_gains),
                       ("xi", schedule_x_intangible_income_deduction), ("xj", schedule_x_other_exempt_income)):
        l[key] = _amount(form, "Schedule X line " + key[1].upper(), value)
    l["xg"] = sum((l[k] for k in ("xa", "xb", "xc", "xd", "xe", "xf")), ZERO)
    l["xk"] = sum((l[k] for k in ("xh", "xi", "xj")), ZERO)
    l["xl"] = l["xg"] - l["xk"]
    l["2"] = l["xl"]
    l["3"] = l["1"] + l["2"]
    l["4a"] = _amount(form, "line 4a NOL deduction", line_4a_nol_deduction)
    if l["4a"] > max(ZERO, l["3"]):
        raise refuse(form, "4a", f"{form} line 4a NOL deduction cannot be more than the income on line 3.", "Reduce the NOL deduction to line 3 or less.")
    l["4a.1"] = l["3"] - l["4a"]
    factors = {"schedule_y_property_everywhere": schedule_y_property_everywhere, "schedule_y_property_cincinnati": schedule_y_property_cincinnati, "schedule_y_rent_everywhere": schedule_y_rent_everywhere, "schedule_y_rent_cincinnati": schedule_y_rent_cincinnati, "schedule_y_wages_everywhere": schedule_y_wages_everywhere, "schedule_y_wages_cincinnati": schedule_y_wages_cincinnati, "schedule_y_receipts_everywhere": schedule_y_receipts_everywhere, "schedule_y_receipts_cincinnati": schedule_y_receipts_cincinnati}
    if apportion:
        prop_e = _amount(form, "Schedule Y property everywhere", schedule_y_property_everywhere)
        prop_c = _amount(form, "Schedule Y property Cincinnati", schedule_y_property_cincinnati)
        rent_e = _amount(form, "Schedule Y rent everywhere", schedule_y_rent_everywhere)
        rent_c = _amount(form, "Schedule Y rent Cincinnati", schedule_y_rent_cincinnati)
        wage_e = _amount(form, "Schedule Y wages everywhere", schedule_y_wages_everywhere)
        wage_c = _amount(form, "Schedule Y wages Cincinnati", schedule_y_wages_cincinnati)
        rec_e = _amount(form, "Schedule Y receipts everywhere", schedule_y_receipts_everywhere)
        rec_c = _amount(form, "Schedule Y receipts Cincinnati", schedule_y_receipts_cincinnati)
        average, percents = _average(form, [(prop_c + 8 * rent_c, prop_e + 8 * rent_e, "property"),
                                            (wage_c, wage_e, "wages"), (rec_c, rec_e, "receipts")])
        for name, percent in zip(("property", "wages", "receipts"), percents):
            l["y_" + name] = percent
        l["y4"] = sum(percents, ZERO)
        l["y5"] = l["4b"] = average
    else:
        if not _all_zero(**factors):
            raise refuse(form, "Schedule Y", f"{form}: Schedule Y is used only when income is apportioned. Turn on apportion or clear it.",
                         "Turn on apportion and fill Schedule Y, or clear its amounts.")
        l["4b"] = Decimal(100)
    l["5"] = _c(l["4a.1"] * l["4b"] / 100)
    l["6"] = _amount(form, "line 6 other separately stated items", line_6_other_items, negative=True)
    l["7"] = l["5"] + l["6"]
    l["8"] = _c(max(ZERO, l["7"]) * CINCINNATI_RATE)
    l["9a"] = _amount(form, "line 9a estimates paid", line_9a_estimates_paid)
    l["9b"] = _amount(form, "line 9b credits applied", line_9b_credits_applied)
    l["10"] = l["9a"] + l["9b"]
    difference = l["8"] - l["10"]
    l["11"] = difference if difference >= 10 else ZERO
    l["12"] = max(ZERO, -difference)
    l["13"] = _amount(form, "line 13 refund requested", line_13_refund_requested)
    if l["13"] > l["12"]:
        raise refuse(form, "13", f"{form} line 13 refund cannot be more than the overpayment on line 12.", "Reduce the refund or leave it for line 14.")
    if ZERO < l["13"] < 10:
        raise refuse(form, "13", f"{form}: amounts less than $10 are not refunded.", "Enter 0 on line 13 and credit the overpayment to 2026 on line 14.")
    l["14"] = l["12"] - l["13"]
    l["15"] = _amount(form, "line 15 estimated income for 2026", line_15_estimated_income_2026)
    l["16"] = _c(l["15"] * CINCINNATI_RATE)
    l["17"] = _c(l["16"] / 4)
    l["18"] = l["14"]
    l["19"] = max(ZERO, l["17"] - l["18"])
    l["20"] = l["11"] + l["19"]
    return l


def compute_toledo_business(*, line_x_income_federal="0",
                           schedule_x_add_capital_losses="0", schedule_x_add_intangible_5_percent="0",
                           schedule_x_add_income_taxes="0", schedule_x_add_guaranteed_payments="0",
                           schedule_x_add_charitable_excess="0", schedule_x_add_section_179="0",
                           schedule_x_add_owner_retirement="0", schedule_x_add_reit_dividends="0",
                           schedule_x_add_other="0", schedule_x_sub_capital_gains="0", schedule_x_sub_interest="0",
                           schedule_x_sub_dividends="0", schedule_x_sub_patents_royalties="0",
                           schedule_x_sub_other_exempt="0", line_2_loss_carried_forward="0",
                           line_7a_resident_partnership_tax="0", line_7b_other_credits="0",
                           line_9a_prior_year_credit="0", line_9b_estimate_payments="0",
                           line_11a_2210_assessment="0", line_11b_penalty="0", line_11c_interest="0",
                           line_11d_late_filing_fee="0", line_13_credit_or_refund="0", apportion=False,
                           schedule_y_property_everywhere="0", schedule_y_property_toledo="0",
                           schedule_y_rent_everywhere="0", schedule_y_rent_toledo="0",
                           schedule_y_wages_everywhere="0", schedule_y_wages_toledo="0",
                           schedule_y_receipts_everywhere="0", schedule_y_receipts_toledo="0",
                           reviewed=False):
    """City of Toledo 2025 Business Return (2.5%). Schedule X lines 1-3 feed line 1; Schedule Y feeds line 4."""
    require_state_package("OH")
    form = "Toledo business return"
    _reviewed(form, reviewed)
    l = {}
    l["x1"] = _amount(form, "Schedule X line 1 federal income", line_x_income_federal, negative=True)
    for key, value, label in (("xaa", schedule_x_add_capital_losses, "A capital losses"),
                              ("xab", schedule_x_add_intangible_5_percent, "B 5 percent of intangible income"),
                              ("xac", schedule_x_add_income_taxes, "C income taxes"),
                              ("xad", schedule_x_add_guaranteed_payments, "D guaranteed payments"),
                              ("xae", schedule_x_add_charitable_excess, "E charitable contributions"),
                              ("xaf", schedule_x_add_section_179, "F section 179 expense"),
                              ("xag", schedule_x_add_owner_retirement, "G owner retirement and insurance"),
                              ("xah", schedule_x_add_reit_dividends, "H REIT and RIC dividends"),
                              ("xai", schedule_x_add_other, "I other additions"),
                              ("xua", schedule_x_sub_capital_gains, "A capital gains"),
                              ("xub", schedule_x_sub_interest, "B interest"),
                              ("xuc", schedule_x_sub_dividends, "C dividends"),
                              ("xud", schedule_x_sub_patents_royalties, "D patents and royalties"),
                              ("xue", schedule_x_sub_other_exempt, "E other exempt income")):
        l[key] = _amount(form, "Schedule X line " + label, value)
    l["xaj"] = l["x2a"] = sum((l[k] for k in ("xaa", "xab", "xac", "xad", "xae", "xaf", "xag", "xah", "xai")), ZERO)
    l["xuf"] = l["x2b"] = sum((l[k] for k in ("xua", "xub", "xuc", "xud", "xue")), ZERO)
    l["x2c"] = l["x2a"] - l["x2b"]
    l["x3"] = l["x1"] + l["x2c"]
    l["1"] = l["x3"]
    l["2"] = _amount(form, "line 2 loss carried forward", line_2_loss_carried_forward)
    if l["2"] > max(ZERO, l["1"]):
        raise refuse(form, "2", f"{form} line 2 loss carried forward cannot be more than the income on line 1.", "Reduce the loss used to line 1 or less.")
    l["3"] = l["1"] - l["2"]
    factors = {"schedule_y_property_everywhere": schedule_y_property_everywhere, "schedule_y_property_toledo": schedule_y_property_toledo, "schedule_y_rent_everywhere": schedule_y_rent_everywhere, "schedule_y_rent_toledo": schedule_y_rent_toledo, "schedule_y_wages_everywhere": schedule_y_wages_everywhere, "schedule_y_wages_toledo": schedule_y_wages_toledo, "schedule_y_receipts_everywhere": schedule_y_receipts_everywhere, "schedule_y_receipts_toledo": schedule_y_receipts_toledo}
    if apportion:
        prop_e = _amount(form, "Schedule Y property everywhere", schedule_y_property_everywhere)
        prop_t = _amount(form, "Schedule Y property Toledo", schedule_y_property_toledo)
        rent_e = _amount(form, "Schedule Y rent everywhere", schedule_y_rent_everywhere)
        rent_t = _amount(form, "Schedule Y rent Toledo", schedule_y_rent_toledo)
        wage_e = _amount(form, "Schedule Y wages everywhere", schedule_y_wages_everywhere)
        wage_t = _amount(form, "Schedule Y wages Toledo", schedule_y_wages_toledo)
        rec_e = _amount(form, "Schedule Y receipts everywhere", schedule_y_receipts_everywhere)
        rec_t = _amount(form, "Schedule Y receipts Toledo", schedule_y_receipts_toledo)
        average, percents = _average(form, [(prop_t + 8 * rent_t, prop_e + 8 * rent_e, "property"),
                                            (wage_t, wage_e, "wages"), (rec_t, rec_e, "receipts")])
        for name, percent in zip(("property", "wages", "receipts"), percents):
            l["y_" + name] = percent
        l["y4"] = sum(percents, ZERO)
        l["y5"] = l["4"] = average
    else:
        if not _all_zero(**factors):
            raise refuse(form, "Schedule Y", f"{form}: Schedule Y is used only when income is apportioned. Turn on apportion or clear it.",
                         "Turn on apportion and fill Schedule Y, or clear its amounts.")
        l["4"] = Decimal(100)
    l["5"] = _c(l["3"] * l["4"] / 100)
    l["6"] = _c(max(ZERO, l["5"]) * TOLEDO_RATE)
    l["7a"] = _amount(form, "line 7a resident partnership tax paid to other cities", line_7a_resident_partnership_tax)
    l["7b"] = _amount(form, "line 7b other credits", line_7b_other_credits)
    l["7c"] = l["7a"] + l["7b"]
    l["8"] = l["6"] - l["7c"]
    l["9a"] = _amount(form, "line 9a prior year credits", line_9a_prior_year_credit)
    l["9b"] = _amount(form, "line 9b estimated payments", line_9b_estimate_payments)
    l["9c"] = l["9a"] + l["9b"]
    l["10"] = l["8"] - l["9c"]
    for key, value, label in (("11a", line_11a_2210_assessment, "11a 2210 assessment"), ("11b", line_11b_penalty, "11b penalty"),
                              ("11c", line_11c_interest, "11c interest"), ("11d", line_11d_late_filing_fee, "11d late filing fee")):
        l[key] = _amount(form, "line " + label, value)
    l["11e"] = l["11a"] + l["11b"] + l["11c"] + l["11d"]
    l["12"] = max(ZERO, l["10"]) + l["11e"]
    if ZERO < l["12"] <= 10:
        l["12"] = ZERO
    overpayment = -l["10"] if l["10"] < -10 else ZERO
    l["13"] = _amount(form, "line 13 credited to 2026 or refunded", line_13_credit_or_refund)
    if l["13"] > overpayment:
        raise refuse(form, "13", f"{form} line 13 cannot be more than the overpayment of ${overpayment:,.2f} on line 10.",
                     "Enter no more than the overpayment shown; amounts of $10 or less are not refunded or credited.")
    l["overpayment"] = overpayment
    return l


def compute_dayton_business(*, line_1_total_taxable_income="0",
                           schedule_x_add_capital_losses="0", schedule_x_add_nontaxable_expenses="0",
                           schedule_x_add_income_taxes="0", schedule_x_add_federal_nol="0",
                           schedule_x_add_partner_payments="0", schedule_x_add_retirement_plans="0",
                           schedule_x_add_franchise_tax="0", schedule_x_add_rental_activities="0",
                           schedule_x_add_other="0", schedule_x_sub_capital_gains="0",
                           schedule_x_sub_intangible_income="0", schedule_x_sub_section_179="0",
                           schedule_x_sub_other="0", line_9_estimated_payments="0",
                           line_10_prior_year_overpayments="0", line_12_penalty_interest="0", apportion=False,
                           schedule_y_property_everywhere="0", schedule_y_property_dayton="0",
                           schedule_y_rent_everywhere="0", schedule_y_rent_dayton="0",
                           schedule_y_receipts_everywhere="0", schedule_y_receipts_dayton="0",
                           schedule_y_wages_everywhere="0", schedule_y_wages_dayton="0", reviewed=False):
    """City of Dayton 2025 Form R-B Business Income Tax Return (2.5%). Schedule X feeds lines 2-5; Schedule Y feeds line 6."""
    require_state_package("OH")
    form = "Dayton R-B business return"
    _reviewed(form, reviewed)
    l = {}
    l["1"] = _amount(form, "line 1 total taxable income", line_1_total_taxable_income, negative=True)
    for key, value, label in (("xa", schedule_x_add_capital_losses, "A capital losses"),
                              ("xb", schedule_x_add_nontaxable_expenses, "B expenses of non-taxable income"),
                              ("xc", schedule_x_add_income_taxes, "C income taxes"),
                              ("xd", schedule_x_add_federal_nol, "D federal net operating loss"),
                              ("xe", schedule_x_add_partner_payments, "E payments to partners or officers"),
                              ("xf", schedule_x_add_retirement_plans, "F retirement plan payments"),
                              ("xg", schedule_x_add_franchise_tax, "G Ohio franchise tax"),
                              ("xh", schedule_x_add_rental_activities, "H rental activities"),
                              ("xi", schedule_x_add_other, "I other non-deductible items"),
                              ("xk", schedule_x_sub_capital_gains, "K capital gains"),
                              ("xl", schedule_x_sub_intangible_income, "L intangible income"),
                              ("xm", schedule_x_sub_section_179, "M section 179 not previously deducted"),
                              ("xn", schedule_x_sub_other, "N other non-taxable items")):
        l[key] = _amount(form, "Schedule X line " + label, value)
    l["xj"] = sum((l[k] for k in ("xa", "xb", "xc", "xd", "xe", "xf", "xg", "xh", "xi")), ZERO)
    l["xo"] = sum((l[k] for k in ("xk", "xl", "xm", "xn")), ZERO)
    l["2"] = l["xj"]
    l["3"] = l["xo"]
    l["4"] = l["2"] - l["3"]
    l["5"] = l["1"] + l["4"]
    factors = {"schedule_y_property_everywhere": schedule_y_property_everywhere, "schedule_y_property_dayton": schedule_y_property_dayton, "schedule_y_rent_everywhere": schedule_y_rent_everywhere, "schedule_y_rent_dayton": schedule_y_rent_dayton, "schedule_y_receipts_everywhere": schedule_y_receipts_everywhere, "schedule_y_receipts_dayton": schedule_y_receipts_dayton, "schedule_y_wages_everywhere": schedule_y_wages_everywhere, "schedule_y_wages_dayton": schedule_y_wages_dayton}
    if apportion:
        prop_e = _amount(form, "Schedule Y property everywhere", schedule_y_property_everywhere)
        prop_d = _amount(form, "Schedule Y property Dayton", schedule_y_property_dayton)
        rent_e = _amount(form, "Schedule Y rent everywhere", schedule_y_rent_everywhere)
        rent_d = _amount(form, "Schedule Y rent Dayton", schedule_y_rent_dayton)
        rec_e = _amount(form, "Schedule Y receipts everywhere", schedule_y_receipts_everywhere)
        rec_d = _amount(form, "Schedule Y receipts Dayton", schedule_y_receipts_dayton)
        wage_e = _amount(form, "Schedule Y wages everywhere", schedule_y_wages_everywhere)
        wage_d = _amount(form, "Schedule Y wages Dayton", schedule_y_wages_dayton)
        average, percents = _average(form, [(prop_d + 8 * rent_d, prop_e + 8 * rent_e, "property"),
                                            (rec_d, rec_e, "gross receipts"), (wage_d, wage_e, "wages")])
        for name, percent in zip(("property", "receipts", "wages"), percents):
            l["y_" + name] = percent
        l["y4"] = sum(percents, ZERO)
        l["y5"] = l["6"] = average
    else:
        if not _all_zero(**factors):
            raise refuse(form, "Schedule Y", f"{form}: Schedule Y is used only when income is apportioned. Turn on apportion or clear it.",
                         "Turn on apportion and fill Schedule Y, or clear its amounts.")
        l["6"] = Decimal(100)
    l["7"] = _c(l["5"] * l["6"] / 100)
    l["8"] = _c(max(ZERO, l["7"]) * DAYTON_RATE)
    l["9"] = _amount(form, "line 9 estimated payments", line_9_estimated_payments)
    l["10"] = _amount(form, "line 10 prior year overpayments", line_10_prior_year_overpayments)
    l["11"] = l["9"] + l["10"]
    l["12"] = _amount(form, "line 12 penalty and interest", line_12_penalty_interest)
    difference = l["8"] - l["11"]
    l["13"] = max(ZERO, difference) + l["12"]
    l["14"] = max(ZERO, -difference)
    l["refundable"] = l["14"] if l["14"] >= 10 else ZERO
    l["credit_to_next_year"] = l["14"] - l["refundable"]
    return l


def compute_akron_business(*, worksheet_x_line_1_base_income="0",
                           worksheet_x_add_capital_losses="0", worksheet_x_add_intangible_5_percent="0",
                           worksheet_x_add_guaranteed_payments="0", worksheet_x_add_income_taxes="0",
                           worksheet_x_add_owner_retirement="0", worksheet_x_add_charitable_excess="0",
                           worksheet_x_add_4797_depreciation="0", worksheet_x_add_reit_dividends="0",
                           worksheet_x_add_other="0", worksheet_x_sub_capital_gains="0",
                           worksheet_x_sub_intangible_income="0", worksheet_x_sub_other_exempt="0",
                           worksheet_x_line_5_other_city_taxable_income="0", line_3_loss_carryforward_used="0",
                           line_6_estimated_payments="0", line_7_prior_year_credits="0",
                           line_11_credit_to_next_year="0", apportion=False,
                           schedule_y_property_everywhere="0", schedule_y_property_akron="0",
                           schedule_y_rent_everywhere="0", schedule_y_rent_akron="0",
                           schedule_y_wages_everywhere="0", schedule_y_wages_akron="0",
                           schedule_y_receipts_everywhere="0", schedule_y_receipts_akron="0", reviewed=False):
    """City of Akron 2025 Form BR Business Return (2.50%). Worksheet X feeds lines 1-2; Worksheet Y feeds line 2."""
    require_state_package("OH")
    form = "Akron Form BR business return"
    _reviewed(form, reviewed)
    l = {}
    l["x1"] = _amount(form, "Worksheet X line 1 base income", worksheet_x_line_1_base_income, negative=True)
    for key, value, label in (("7a", worksheet_x_add_capital_losses, "7A capital losses"),
                              ("7b", worksheet_x_add_intangible_5_percent, "7B 5 percent of intangible income"),
                              ("7c", worksheet_x_add_guaranteed_payments, "7C guaranteed payments"),
                              ("7d", worksheet_x_add_income_taxes, "7D income taxes"),
                              ("7e", worksheet_x_add_owner_retirement, "7E owner retirement and insurance"),
                              ("7f", worksheet_x_add_charitable_excess, "7F excess charitable contributions"),
                              ("7g", worksheet_x_add_4797_depreciation, "7G section 1245 and 1250 depreciation"),
                              ("7h", worksheet_x_add_reit_dividends, "7H REIT and RIC dividends"),
                              ("7i", worksheet_x_add_other, "7I other additions"),
                              ("8a", worksheet_x_sub_capital_gains, "8A capital gains"),
                              ("8b", worksheet_x_sub_intangible_income, "8B intangible income"),
                              ("8c", worksheet_x_sub_other_exempt, "8C other exempt income")):
        l[key] = _amount(form, "Worksheet X line " + label, value)
    l["7j"] = sum((l[k] for k in ("7a", "7b", "7c", "7d", "7e", "7f", "7g", "7h", "7i")), ZERO)
    l["8d"] = l["8a"] + l["8b"] + l["8c"]
    l["x2"] = l["7j"]
    l["x3"] = l["8d"]
    l["x4"] = l["7j"] - l["8d"]
    l["x5"] = _amount(form, "Worksheet X line 5 other city taxable income", worksheet_x_line_5_other_city_taxable_income, negative=True)
    l["x6"] = l["x1"] + l["x4"] + l["x5"]
    l["1"] = max(ZERO, l["x6"])
    factors = {"schedule_y_property_everywhere": schedule_y_property_everywhere, "schedule_y_property_akron": schedule_y_property_akron, "schedule_y_rent_everywhere": schedule_y_rent_everywhere, "schedule_y_rent_akron": schedule_y_rent_akron, "schedule_y_wages_everywhere": schedule_y_wages_everywhere, "schedule_y_wages_akron": schedule_y_wages_akron, "schedule_y_receipts_everywhere": schedule_y_receipts_everywhere, "schedule_y_receipts_akron": schedule_y_receipts_akron}
    if apportion:
        prop_e = _amount(form, "Worksheet Y property everywhere", schedule_y_property_everywhere)
        prop_a = _amount(form, "Worksheet Y property Akron", schedule_y_property_akron)
        rent_e = _amount(form, "Worksheet Y rent everywhere", schedule_y_rent_everywhere)
        rent_a = _amount(form, "Worksheet Y rent Akron", schedule_y_rent_akron)
        wage_e = _amount(form, "Worksheet Y wages everywhere", schedule_y_wages_everywhere)
        wage_a = _amount(form, "Worksheet Y wages Akron", schedule_y_wages_akron)
        rec_e = _amount(form, "Worksheet Y receipts everywhere", schedule_y_receipts_everywhere)
        rec_a = _amount(form, "Worksheet Y receipts Akron", schedule_y_receipts_akron)
        average, percents = _average(form, [(prop_a + 8 * rent_a, prop_e + 8 * rent_e, "property"),
                                            (wage_a, wage_e, "wages"), (rec_a, rec_e, "gross receipts")])
        for name, percent in zip(("property", "wages", "receipts"), percents):
            l["y_" + name] = percent
        l["y4"] = sum(percents, ZERO)
        l["y5"] = average
        l["y6"] = _c(l["x6"] * l["y5"] / 100)
        l["2"] = max(ZERO, l["y6"])
    else:
        if not _all_zero(**factors):
            raise refuse(form, "Worksheet Y", f"{form}: Worksheet Y is used only when income is allocated. Turn on apportion or clear it.",
                         "Turn on apportion and fill Worksheet Y, or clear its amounts.")
        l["2"] = max(ZERO, l["x6"])
    l["3"] = _amount(form, "line 3 net loss carryforward", line_3_loss_carryforward_used)
    if l["3"] > l["2"]:
        raise refuse(form, "3", f"{form} line 3 loss carryforward cannot be more than the income on line 2.", "Reduce the loss used to line 2 or less.")
    l["4"] = l["2"] - l["3"]
    l["5"] = _c(l["4"] * AKRON_RATE)
    l["6"] = _amount(form, "line 6 estimated payments", line_6_estimated_payments)
    l["7"] = _amount(form, "line 7 prior year credits", line_7_prior_year_credits)
    l["8"] = l["6"] + l["7"]
    difference = l["5"] - l["8"]
    l["9"] = _over_ten(difference)
    l["10"] = max(ZERO, -difference)
    l["11"] = _amount(form, "line 11 credit to next year", line_11_credit_to_next_year)
    if l["11"] > l["10"]:
        raise refuse(form, "11", f"{form} line 11 credit cannot be more than the overpayment on line 10.", "Reduce the credit to line 10 or less.")
    refund = l["10"] - l["11"]
    if ZERO < refund <= 10:
        l["11"] += refund
        refund = ZERO
    l["12"] = refund
    return l
