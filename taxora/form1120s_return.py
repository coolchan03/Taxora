"""Form 1120-S (2025) return set: entered data to page 1, Schedule K, K-1s, L, M-1, M-2 and print.

One builder ties the existing pieces together and checks them against each other:
  - page 1 lines 1a-27 from `taxora/form1120s_chain.py` (f1120s--2025.pdf page 1);
  - each shareholder's pro rata share by the per-share, per-day method of IRC 1377(a)(1)
    from the reviewed allocation workpaper (`taxora/scorp_allocation.py`), which now covers
    Schedule K lines 8b, 8c, 10, 12a-12e, 13a-13g, 15a-15f, 16f, 17a and 17b as well as the
    lines it already carried; only lines 3a, 3b and 17c stay manual (17c only with AE&P, below);
  - Schedule K line 1 must equal page 1 line 22, and line 3c must equal 3a less 3b;
  - Schedule K line 18 (lines 1-10 less 11-12e and 16f) must equal Schedule M-1 line 8;
  - Schedule L lines 15 and 27 must agree at both dates;
  - Schedule M-2 columns (a)-(d) are derived from Schedule K (`taxora/form1120s_m2_derive.py`);
    with `schedule_m2.accumulated_earnings`, distributions follow the 2025 i1120s ordering through
    PTEP and AE&P, and Schedule K line 17c must equal the AE&P part (reported on Form 1099-DIV,
    not on Schedule K-1);
  - with `form_8990`, page 1 line 13 is limited by Form 8990 (`taxora/form1120s_interest.py`);
  - with `schedule_d`, Schedule D (Form 1120-S) Parts I and II (`taxora/form1120s_schedule_d.py`):
    Schedule K lines 7 and 8a must equal the portfolio part of Schedule D lines 7 and 15, and any
    non-portfolio part must be Schedule K line 10 code S; lines 6 and 14 can't exceed page 1 line 23b;
  - with `schedule_m3`, Schedule M-3 (Form 1120-S) (`taxora/form1120s_m3.py`): Part II line 26 column (d)
    must equal Schedule K line 18 and Schedule M-1 is left out; with Part I only (total assets under
    $50 million), Schedule M-1 line 1 must equal Part I line 11; with total assets of $10 million or
    more and no schedule_m3, an open item says Schedule M-3 is required;
  - when Form 4797 inputs are given, Schedule K line 9 must equal Form 4797 line 7 (2025 Form 4797
    line 7: "Partnerships and S corporations. Report the gain or (loss) following the instructions
    for ... Form 1120-S, Schedule K, line 9").
Lines whose K-1 boxes need codes (10, 12a-12e, 13a-13g) print by code when `coded_items` gives
each line's codes and amounts (they must add up to the line; see `taxora/form1120s_k1_codes.py`),
spread by the same daily weights. A nonzero line without codes is listed as an open item. The
statements some codes need (type of income or credit, ZZ*, property details) aren't built. The result is a review draft, never a filed return.
"""
from decimal import ROUND_FLOOR, Decimal

from taxora.form1120s_chain import compute as compute_page1
from taxora import form1120s_k1_codes as codes
from taxora.form1120s_m2_derive import K_LINES as M2_K_LINES, derive as derive_m2
from taxora.form1120s_print import (K1_LINES, render_chain_page1, render_k1, render_schedule_k_1120s,
                                    render_schedule_m1_1120s, render_schedule_m2_1120s)
from taxora.form1120s_schedules import m1_reconcile, schedule_k_1120s, schedule_l_1120s
from taxora.form4797 import form4797
from taxora.form1065_return import amt_depreciation_assets
from taxora import form1120s_k1_parts, form1120s_k2k3_exception, form1120s_schedule_b, form1120s_sources
from taxora import form4562_amortization, form4797_part3
from taxora.form1125e import THRESHOLD as RECEIPTS_1125E, total_receipts_1120s
from taxora.individual_payroll import WorkpaperError, digest, usd, guided
from taxora.money import money
from taxora import form8996 as form8996_module
from taxora import form1120s_interest, form1120s_m3, form1120s_schedule_d, k2_part2, k2_part3_taxes
from taxora import k2_part3_factors, k2_part5, k2_part6, k2_part7, k2_part8
from taxora import form8825 as form8825_module
from taxora.scorp_allocation import ALL_LINES as ALLOCATED, _allocate, _weights, calculate

ZERO = Decimal("0.00")
ROOT = {"header", "page1", "allocation", "schedule_k_other_lines", "schedule_m2", "shareholders"}
# Schedules L and M-1 may be left out when Schedule B question 11 is Yes (2025 i1120s, question 11:
# "If 'Yes,' the corporation isn't required to complete Schedules L and M-1"); total_assets_end
# then gives item F.
OPTIONAL = {"schedule_l", "schedule_m1", "total_assets_end", "whole_dollars", "coded_items", "sources", "schedule_b", "k2k3", "form_8990", "k2", "form8825",
            "form4562_amortization", "form4797_part3", "schedule_d", "schedule_m3", "form_8996", "form3800_part3", "form_4136", "form_2220", "form_8697", "form_8866", "form_4255", "form_8916a",
            "amt_depreciation_assets"}
OTHER_LINES = ("3a", "3b", "17c")
SIGNED_OTHER = {"3a"}
# Allocation workpaper line -> Schedule K line, and -> K-1 box. Every other Schedule K line
# (8b, 8c, 10, 12a-12e, 13a-13g, 15a-15f, 16f, 17a, 17b) comes from the reviewed allocation workpaper.
FROM_ALLOCATION = {line: ("3c" if line == "3" else line) for line in ALLOCATED}
K1_BOX = {"1": "1", "2": "2", "3": "3", "4": "4", "5a": "5a", "5b": "5b", "6": "6", "7": "7",
          "8a": "8a", "8b": "8b", "8c": "8c", "9": "9", "11": "11",
          "15a": "15A", "15b": "15B", "15c": "15C", "15d": "15D", "15e": "15E", "15f": "15F",
          "16a": "16A", "16b": "16B", "16c": "16C", "16d": "16D", "16e": "16E", "16f": "16F",
          "17a": "17A", "17b": "17B"}
CODED_OPEN = {"10": "box 10 (other income (loss)) needs its code and type statement",
              "13a": "box 13 credits need their codes", "13b": "box 13 credits need their codes",
              "13c": "box 13 credits need their codes", "13d": "box 13 credits need their codes",
              "13e": "box 13 credits need their codes", "13f": "box 13 credits need their codes",
              "13g": "box 13 credits need their codes"}
for _line in ("12a", "12b", "12c", "12d", "12e"):
    CODED_OPEN[_line] = "box 12 deductions need their codes"
# Printed 2025 Form 1120-S Schedule K captions for lines 13-17 (f1120s--2025.pdf page 3-4).
K_LATER = (
    ("13a", "Low-income housing credit (section 42(j)(5))"), ("13b", "Low-income housing credit (other)"),
    ("13c", "Qualified rehabilitation expenditures (rental real estate) (attach Form 3468, if applicable)"),
    ("13d", "Other rental real estate credits (see instructions)"), ("13e", "Other rental credits (see instructions)"),
    ("13f", "Biofuel producer credit (attach Form 6478)"), ("13g", "Other credits (see instructions)"),
    ("15a", "Post-1986 depreciation adjustment"), ("15b", "Adjusted gain or loss"),
    ("15c", "Depletion (other than oil and gas)"), ("15d", "Oil, gas, and geothermal properties--gross income"),
    ("15e", "Oil, gas, and geothermal properties--deductions"), ("15f", "Other AMT items (attach statement)"),
    ("16a", "Tax-exempt interest income"), ("16b", "Other tax-exempt income"), ("16c", "Nondeductible expenses"),
    ("16d", "Distributions (attach statement if required) (see instructions)"),
    ("16e", "Repayment of loans from shareholders"), ("17a", "Investment income"),
    ("17b", "Investment expenses"),
    ("17c", "Dividend distributions paid from accumulated earnings and profits"),
)


def _part(q, key):
    value = q[key]
    if type(value) is not dict:
        raise guided("Form 1120-S", f"{key} input",
            f"Form 1120-S return part {key} must be an object.",
            f"Give {key} as an object (a mapping of names to values).")
    return value


def _money(label, value, signed=True):
    try:
        amount = money(value)
    except ValueError as exc:
        raise guided("Form 1120-S", label,
            f"Form 1120-S {label}: {exc}",
            f"Enter {label} as a dollar amount with no more than two decimals.") from None
    if not signed and amount < ZERO:
        raise guided("Form 1120-S", label,
            f"Form 1120-S {label} is entered as a positive amount.",
            f"Enter {label} as zero or a positive amount.")
    return amount


def _cents(amount):
    return int(amount * 100)


def build(q, *, tax_year=2025):
    """Return the assembled Form 1120-S return set, its K-1s, open items and printed text.

    ``tax_year`` is 2025 by default.  The 2024 printed Form 1120-S page 1
    lines 1a-27, Schedule K (except the 2024 single line 14 checkbox vs 2025
    14a/14b), Schedule K-1, Schedule L, M-1 and M-2 match 2025 (f1120s--2024.pdf);
    Schedule B is the 2024 wording (no question 17).  The 2024 K-2/K-3 domestic filing
    exception (`k2k3`) follows the 2024 instructions (no small S corporation exception).
    """
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise guided("Form 1120-S", "tax year",
            "Form 1120-S return set supports tax years 2024 and 2025.",
            "Set tax_year to 2024 or 2025.")
    if type(q) is dict and tax_year == 2024:
        # These inputs follow 2025 forms, instructions or revisions and haven't been checked against 2024's.
        # Schedule M-3 (Form 1120-S) and Form 8916-A (Rev. December 2019 and Rev. November 2019) and
        # Form 8996 (Rev. December 2021) are the revisions for 2024 as well, so they aren't in this list.
        # Form 2220 (2024) has the 2025 lines with 2024 dates and rates (taxora.form2220, compared 2026-12-24);
        # Form 4136 (2024) is figured by taxora.form4136_2024. No 2024 input is refused here now.
        pass
    if type(q) is not dict or not ROOT <= set(q) or set(q) - ROOT - OPTIONAL:
        raise guided("Form 1120-S", "return input",
            f"The Form 1120-S return input needs exactly: {', '.join(sorted(ROOT))} "
            f"(and may give {', '.join(sorted(OPTIONAL))}).",
            "Give every required part of the return input and remove any part not listed in the message.")
    whole = q.get("whole_dollars", False)
    if type(whole) is not bool:
        raise guided("Form 1120-S", "whole_dollars",
            "whole_dollars must be true or false.",
            "Set whole_dollars to true or false.")
    head = _part(q, "header")
    if set(head) != {"name", "ein"} or any(type(head[k]) is not str or not head[k].strip() for k in head):
        raise guided("Form 1120-S", "name and EIN",
            "header needs the corporation's name and EIN.",
            "Give header with exactly name and ein, both non-blank.")
    name, ein = head["name"], head["ein"]

    page1_inputs = dict(_part(q, "page1"))
    extras = None
    if "form4562_amortization" in q:
        extras = form4562_amortization.return_wiring(q["form4562_amortization"], tax_year=tax_year)
        line44 = money(extras["line44"])
        if line44 != ZERO:
            existing = page1_inputs.get("other_deductions_inputs")
            if existing is not None and type(existing) is not dict:
                raise guided("Form 1120-S", "20",
                    "other_deductions_inputs must be an object.",
                    "Give other_deductions_inputs as a mapping, or leave it out.")
            merged = dict(existing or {})
            items = merged.get("items", [])
            if type(items) is not list:
                raise guided("Form 1120-S", "20",
                    "other_deductions_inputs items must be a list.",
                    "Give other_deductions_inputs items as a list.")
            items = list(items)
            reference = f"Form 4562 ({tax_year}) Part VI line 44"
            if any(isinstance(row, dict) and row.get("source_reference") == reference for row in items):
                raise guided("Form 1120-S", "20",
                    "other_deductions_inputs already lists the Form 4562 Part VI line 44 amortization.",
                    "Remove the Form 4562 Part VI line 44 row from other_deductions_inputs items; "
                    "form4562_amortization adds it.")
            items.append({"description": "Amortization from Form 4562 Part VI", "deduction_type": "amortization",
                          "source_reference": reference, "amount": extras["line44"],
                          "allowable_trade_or_business": True, "reported_elsewhere": False})
            merged["items"] = items
            page1_inputs["other_deductions_inputs"] = merged
    part3_4797 = None
    if "form4797_part3" in q:
        given = q["form4797_part3"]
        if type(given) is not dict or set(given) != {"workpaper", "digest"}:
            raise guided("Form 4797", "Part III",
                "form4797_part3 needs the reviewed workpaper and its digest.",
                "Give form4797_part3 with exactly workpaper and digest.")
        if type(given["workpaper"]) is not dict or given["workpaper"].get("filer") != "s_corporation":
            raise guided("Form 4797", "Part III",
                "Form 4797 Part III in the Form 1120-S return must have filer s_corporation.",
                "Set the Part III workpaper's filer to \"s_corporation\", review it and recompute its digest.")
        try:
            part3_4797 = form4797_part3.calculate(given["workpaper"], given["digest"])
        except (TypeError, ValueError) as exc:
            raise guided("Form 4797", "Part III",
                f"Form 4797 Part III: {exc}",
                "Correct the Form 4797 Part III workpaper item named in the message and pass its current digest.") from None
        if part3_4797["tax_year"] != tax_year:
            raise guided("Form 4797", "Part III",
                "Form 4797 Part III tax year must match the Form 1120-S return.",
                f"Use a Part III workpaper for tax year {tax_year}.")
        if money(part3_4797.get("form_4684_line_33", "0.00")) != ZERO:
            raise guided("Form 4797", "Part III",
                "Form 4797 Part III casualty gains go to Form 4684 line 33, which this return "
                "path does not join.",
                "Remove the casualty gain property from form4797_part3; the Form 4684 line 33 path is not "
                "joined here.")
        raw_4797 = page1_inputs.get("form4797_inputs")
        if type(raw_4797) is not dict:
            raise guided("Form 4797", "Parts I and II",
                "Form 4797 Part III needs form4797_inputs for Parts I and II.",
                "Add form4797_inputs for Parts I and II alongside form4797_part3.")
        merged_4797 = dict(raw_4797)
        for key, source in (("line6", part3_4797["form_4797_line_6"]),
                            ("line13", part3_4797["form_4797_line_13"])):
            existing_value = merged_4797.get(key)
            if existing_value is not None and money(existing_value) != ZERO \
                    and money(existing_value) != money(source):
                raise guided("Form 4797", key,
                    f"Form 4797 {key} comes from the Form 4797 Part III workpaper; "
                    "don't enter it too.",
                    f"Remove {key} from form4797_inputs, or make it equal the Part III workpaper's amount.")
            merged_4797[key] = source
        page1_inputs["form4797_inputs"] = merged_4797
    sources = {}
    if "sources" in q:
        try:
            page1_inputs, sources = form1120s_sources.apply(page1_inputs, q["sources"], tax_year=tax_year)
        except (TypeError, ValueError) as exc:
            raise guided("Form 1120-S", "supporting forms",
                f"Form 1120-S supporting forms: {exc}",
                "Correct the sources entry named in the message.") from None
    lookback = forecast = None
    joined23c = None
    if "form_8697" in q or "form_8866" in q:
        # Look-back interest goes "to the left of the total on line 23c" with "From Form 8697" or "From Form
        # 8866" (2025 i1120s, line 23c); an S corporation figures it at the entity level (Part II, SMIM).
        from taxora.form8697_smim import part2 as form8697_part2
        from taxora.form8866_passthrough import passthrough as form8866
        if "form_8697" in q:
            g = q["form_8697"]
            if type(g) is not dict or set(g) != {"years", "held_by_individuals", "filing_year_due_date"}:
                raise guided("Form 8697", "Part II", "form_8697 needs years, held_by_individuals and "
                    "filing_year_due_date.", "Give the Form 8697 Part II inputs.")
            lookback = form8697_part2(**g)
            if tax_year == 2024:
                lookback = dict(lookback, source="Form 8697 (Rev. November 2018) Part II, for tax year 2024")
        if "form_8866" in q:
            g = q["form_8866"]
            if type(g) is not dict or set(g) != {"years", "held_by_individuals", "recomputation_year_due_date"}:
                raise guided("Form 8866", "2-10", "form_8866 needs years, held_by_individuals and "
                    "recomputation_year_due_date.", "Give the Form 8866 inputs.")
            forecast = form8866(**g)
            if tax_year == 2024:
                forecast = dict(forecast, source="Form 8866 (Rev. November 2018), for tax year 2024")
        joined23c = (lookback["11"] if lookback else ZERO) + (forecast["10"] if forecast else ZERO)
    recapture = None
    if "form_4255" in q:
        # i1120s (2025), line 23c: "The corporation is liable for any required investment credit recapture
        # attributable to credits allowed for tax years for which the corporation wasn't an S corporation",
        # entered with "From Form 4255"; credits from S corporation years pass to the shareholders instead.
        from taxora.form4255 import part_ii as form4255_part2
        g = q["form_4255"]
        if type(g) is not dict or set(g) != {"properties", "credits_from_years_before_s_corporation"} \
                or g["credits_from_years_before_s_corporation"] is not True:
            raise guided("Form 4255", "Part II", "form_4255 needs properties and "
                "credits_from_years_before_s_corporation true: only recapture of credits allowed before the S "
                "election is the corporation's tax (i1120s, line 23c).", "Give the Form 4255 Part II properties for "
                "credits from C corporation years; report other recapture information to the shareholders.")
        recapture = form4255_part2(g["properties"], tax_year=tax_year)
        joined23c = (joined23c or ZERO) + recapture["20"]

    def run_page(inputs):
        try:
            if joined23c is not None:
                inputs = dict(inputs, line23c_joined=f"{joined23c:.2f}")
            return compute_page1(tax_year=tax_year, **inputs)
        except (TypeError, ValueError) as exc:
            raise guided("Form 1120-S", "page 1",
                f"Form 1120-S page 1: {exc}",
                "Correct the page1 input named in the message.") from None

    form8990 = None
    if "form_8990" in q:
        if "interest" in page1_inputs:
            raise guided("Form 1120-S", "13",
                "Line 13 interest is figured from form_8990; don't enter interest too.",
                "Remove interest from the page1 inputs, or remove form_8990 if line 13 should be entered directly.")
        try:
            full_interest = form1120s_interest.check(q["form_8990"])
        except (TypeError, ValueError) as exc:
            raise guided("Form 8990", "Part I", f"Form 8990: {exc}",
                "Correct the form_8990 input named in the message.") from None
        page1_full = run_page(dict(page1_inputs, interest=f"{full_interest:.2f}"))
        page1 = None
    else:
        page1 = run_page(page1_inputs)

    alloc = _part(q, "allocation")
    if set(alloc) != {"workpaper", "digest"}:
        raise guided("Schedule K (Form 1120-S)", "allocation",
            "allocation needs the reviewed workpaper and its digest.",
            "Give allocation with exactly workpaper and digest.")
    workpaper = alloc["workpaper"]
    result = calculate(workpaper, alloc["digest"])
    if not result["component_reconciled"]:
        bad = [d["field"] for d in result["diagnostics"] if "field" in d]
        raise guided("Schedule K (Form 1120-S)", "allocation",
            f"The shareholder allocation doesn't reconcile: {', '.join(bad)}.",
            "Correct the fields named in the message in the allocation workpaper and recompute its digest.")
    candidates = {line: _money(f"allocation line {line}", v) for line, v in result["schedule_k_candidates"].items()}
    if page1 is not None and candidates["1"] != page1["22"]:
        raise guided("Schedule K (Form 1120-S)", "1",
            "Schedule K line 1 (the allocation's line 1) does not equal page 1 line 22.",
            "Make the allocation workpaper's line 1 equal page 1 line 22, or correct the page1 inputs.")
    owners = sorted(result["owners"])
    holders = _part(q, "shareholders")
    if sorted(holders) != owners:
        raise guided("Schedule K-1 (Form 1120-S)", "Part II",
            "shareholders must list exactly the allocation's shareholders.",
            "Give shareholders one entry for each shareholder in the allocation workpaper, and no others.")
    for pid, row in holders.items():
        if type(row) is not dict or not {"name", "tin"} <= set(row) or \
                set(row) - {"name", "tin", "kind", "beneficial_owner", "loans"} or \
                any(type(row[k]) is not str or not row[k].strip() for k in ("name", "tin")):
            raise guided("Schedule K-1 (Form 1120-S)", "Part II",
                f"Shareholder {pid} needs a name and TIN.",
                f"Give shareholder {pid} a non-blank name and tin; other allowed keys are kind, beneficial_owner and loans.")

    other_raw = _part(q, "schedule_k_other_lines")
    if set(other_raw) != set(OTHER_LINES):
        raise guided("Schedule K (Form 1120-S)", "3a, 3b and 17c",
            f"schedule_k_other_lines needs exactly lines {', '.join(OTHER_LINES)}; "
            "the other Schedule K lines come from the allocation workpaper.",
            f"Give schedule_k_other_lines exactly lines {', '.join(OTHER_LINES)}.")
    other = {line: _money(f"Schedule K line {line}", other_raw[line], line in SIGNED_OTHER)
             for line in OTHER_LINES}
    has_ep = type(q.get("schedule_m2")) is dict and "accumulated_earnings" in q["schedule_m2"]
    if other["17c"] != ZERO and not has_ep:
        raise guided("Schedule K (Form 1120-S)", "17c",
            "Schedule K line 17c (dividends from accumulated earnings and profits) is outside "
            "this return path, which has no AE&P.",
            "Set schedule_k_other_lines 17c to 0; a return with accumulated earnings and profits distributions "
            "cannot be prepared here.")
    k = {FROM_ALLOCATION[line]: amount for line, amount in candidates.items()}
    k.update(other)
    if k["3a"] - k["3b"] != k["3c"]:
        raise guided("Schedule K (Form 1120-S)", "3c",
            "Schedule K line 3c does not equal line 3a less line 3b.",
            "Make line 3c from the allocation equal line 3a less line 3b.")

    if part3_4797 is not None:
        check_line_8c(k["8c"], part3_4797)
    amt_assets = amt_depreciation_assets(q, "Schedule K (Form 1120-S)", "15a", tax_year)
    if amt_assets is not None and k["15a"] != amt_assets["adjustment"]:
        raise guided("Schedule K (Form 1120-S)", "15a",
            f"Line 15a from the allocation is {k['15a']}, but the asset list figures {amt_assets['adjustment']} "
            "(regular tax minus AMT depreciation).",
            "Correct the allocation workpaper's line 15a or the asset list so they agree.")
    k18 = schedule_k_1120s({line: format(k[line], ".2f") for line in
                            ("1", "2", "3a", "3b", "4", "5a", "6", "7", "8a", "9", "10",
                             "11", "12a", "12b", "12c", "12d", "12e", "16f")})["18"]
    if "form_8990" in q:
        try:
            form8990 = form1120s_interest.limit(q["form_8990"], full_page=page1_full, k18_final=k18,
                                                line22_final=candidates["1"],
                                                line11_default=money(str(page1_inputs["depreciation"]))
                                                + money(str(page1_inputs["depletion"])), tax_year=tax_year)
        except (TypeError, ValueError) as exc:
            raise guided("Form 8990", "Part I", f"Form 8990: {exc}",
                "Correct the form_8990 input named in the message.") from None
        page1_inputs = dict(page1_inputs, interest=f"{form8990['line13']:.2f}")
        page1 = run_page(page1_inputs)
        if candidates["1"] != page1["22"]:
            raise guided("Schedule K (Form 1120-S)", "1",
                f"Schedule K line 1 (the allocation's line 1) does not equal page 1 line 22 ({page1['22']}) "
                f"after the Form 8990 limit (line 13 interest {form8990['line13']:.2f}).",
                "Make the allocation workpaper's line 1 equal page 1 line 22 with the limited interest.")
    m1_inputs = _part(q, "schedule_m1") if "schedule_m1" in q else None
    m1 = None
    if m1_inputs is not None:
        try:
            m1 = m1_reconcile(**m1_inputs)
        except (TypeError, ValueError) as exc:
            raise guided("Schedule M-1 (Form 1120-S)", "1-8",
                f"Schedule M-1: {exc}",
                "Correct the schedule_m1 input named in the message.") from None
    if m1 is not None and m1["result"] != k18:
        raise guided("Schedule M-1 (Form 1120-S)", "8",
            f"Schedule M-1 line 8 ({m1['result']}) does not equal Schedule K line 18 ({k18}).",
            "Correct the schedule_m1 inputs or the Schedule K amounts so line 8 equals Schedule K line 18.")
    if ("schedule_l" in q) == ("total_assets_end" in q):
        raise guided("Schedule L (Form 1120-S)", "item F",
            "Give schedule_l, or total_assets_end (item F) when Schedule L is left out under Schedule B question 11.",
            "Give exactly one of schedule_l and total_assets_end.")
    l_in = _part(q, "schedule_l") if "schedule_l" in q else None
    if l_in is None:
        sched_l = None
    elif set(l_in) != {"beginning", "ending"}:
        raise guided("Schedule L (Form 1120-S)", "beginning and ending balances",
            "schedule_l needs beginning and ending balances.",
            "Give schedule_l with exactly beginning and ending.")
    else:
        try:
            sched_l = schedule_l_1120s(l_in["beginning"], l_in["ending"])
        except ValueError as exc:
            raise guided("Schedule L (Form 1120-S)", "balance sheet",
                str(exc),
                "Correct the Schedule L balance named in the message.") from None
    for period in ("beginning", "ending") if sched_l is not None else ():
        if not sched_l[period]["balanced"]:
            raise guided("Schedule L (Form 1120-S)", "15 and 27",
                f"Schedule L {period} of year: line 15 does not equal line 27 "
                f"(difference {sched_l[period]['difference']}).",
                f"Correct the {period}-of-year balances so total assets equal total liabilities and equity.")

    m2_in = _part(q, "schedule_m2")
    if set(m2_in) - {"accumulated_earnings"} != {"scope", "beginning", "tax_exempt_related_expenses",
                                                  "other_adjustments"}:
        raise guided("Schedule M-2 (Form 1120-S)", "inputs",
            "schedule_m2 needs scope, beginning, tax_exempt_related_expenses and other_adjustments.",
            "Give schedule_m2 with exactly scope, beginning, tax_exempt_related_expenses and other_adjustments.")
    try:
        m2 = derive_m2(dict(m2_in, schedule_k={line: format(k[line], ".2f") for line in M2_K_LINES},
                            page1_line23c=format(page1["23a"] + page1["23b"], ".2f")), tax_year=tax_year)
    except ValueError as exc:
        raise guided("Schedule M-2 (Form 1120-S)", "inputs",
            str(exc),
            "Correct the schedule_m2 input named in the message.") from None
    if k["17c"] != m2["dividends_from_aep"]:
        raise guided("Schedule K (Form 1120-S)", "17c",
            f"Schedule K line 17c ({k['17c']}) does not equal the distributions from accumulated earnings and "
            f"profits on Schedule M-2 column (c) line 7 ({m2['dividends_from_aep']}).",
            "Make Schedule K line 17c equal the AE&P part of the distributions (2025 i1120s, Distributions).")

    open_items = []
    lookback_interest = (joined23c or ZERO) - (recapture["20"] if recapture else ZERO)
    if lookback_interest:
        # Section 1366(f) reduces pass-through items only for the built-in gains and excess net passive income
        # taxes; look-back interest isn't deductible for an S corporation (i8697, line 10), so it is a
        # nondeductible expense for Schedule M-2.
        open_items.append(f"Look-back interest of {lookback_interest:.2f} on line 23c isn't deductible: include it in "
                          "Schedule M-2 line 5 (other reductions) with the other nondeductible expenses.")
    if recapture is not None and recapture["20"]:
        open_items.append(f"Form 4255 recapture of {recapture['20']:.2f} is in line 23c: write \"From Form 4255\" "
                          "to the left of the total and attach Form 4255.")
    if page1_inputs.get("form4797_inputs") is not None:
        line7 = money(form4797(**page1_inputs["form4797_inputs"], pass_through=True)["lines"]["7"])
        if line7 != k["9"]:
            raise guided("Schedule K (Form 1120-S)", "9",
                "Schedule K line 9 does not equal Form 4797 line 7.",
                "Correct form4797_inputs or the allocation's line 9 so Schedule K line 9 equals Form 4797 line 7.")
    elif k["9"] != ZERO:
        open_items.append("Schedule K line 9 (net section 1231 gain or loss) needs the Form 4797 that reports it.")
    if "form_4562" in sources and k["11"] != sources["form_4562"]["12"]:
        raise guided("Schedule K (Form 1120-S)", "11",
            f"Schedule K line 11 ({k['11']}) does not equal the Form 4562 line 12 section 179 "
            f"deduction ({sources['form_4562']['12']}).",
            "Correct the Form 4562 source or the allocation's line 11 so the two amounts are equal.")
    rental = _form8825(q, k, tax_year) if "form8825" in q else None
    receipts = total_receipts_1120s(page1_1a=page1_inputs["gross_receipts"], page1_4=page1_inputs["gain_form_4797"],
                                    page1_5=page1_inputs["other_income"],
                                    schedule_k={line: k[line] for line in ("3a", "4", "5a", "6", "7", "8a", "9", "10")},
                                    form8825=rental["receipts"] if rental else ZERO)
    if receipts >= RECEIPTS_1125E and money(page1_inputs["compensation_officers"]) != ZERO \
            and "form_1125e" not in sources:
        open_items.append(f"Total receipts are {receipts:,.2f}, so page 1 line 7 needs Form 1125-E (sources form_1125e).")
    elif k["2"] != ZERO and rental is None and money(page1_inputs["compensation_officers"]) != ZERO \
            and "form_1125e" not in sources:
        open_items.append("Schedule K line 2 is nonzero: check whether the Form 8825 lines 2, 21 and 22a income "
                          "brings total receipts to $500,000, which calls for Form 1125-E; Form 8825 isn't joined "
                          "to this return yet.")
    coded = _coded_items(q.get("coded_items", {}), k)
    schedule_d = None
    if "schedule_d" in q:
        schedule_d = form1120s_schedule_d.calculate(q["schedule_d"], line23b=page1["23b"], tax_year=tax_year)
        for line in ("7", "8a"):
            if schedule_d["schedule_k"][line] != k[line]:
                raise guided("Schedule K (Form 1120-S)", line,
                    f"Schedule K line {line} ({k[line]}) does not equal the portfolio part of Schedule D "
                    f"line {'7' if line == '7' else '15'} ({schedule_d['schedule_k'][line]}).",
                    f"Make the allocation's line {line} equal Schedule D, or correct the non-portfolio part.")
        if schedule_d["collectibles"] is not None and schedule_d["collectibles"]["line_8b"] != k["8b"]:
            raise guided("Schedule K (Form 1120-S)", "8b",
                f"Schedule K line 8b ({k['8b']}) does not equal the collectibles (28%) gain (loss) figured from "
                f"Schedule D ({schedule_d['collectibles']['line_8b']}).",
                "Make the allocation's line 8b equal the Schedule D collectibles, or correct the collectibles list.")
        code_s = schedule_d["schedule_k"]["10_code_S"]
        if code_s != ZERO and coded.get("10", {}).get("S", ZERO) != code_s:
            raise guided("Schedule K (Form 1120-S)", "10",
                f"The non-portfolio capital gain (loss) from Schedule D ({code_s}) must be Schedule K line 10 "
                "code S (2025 i1120s, line 10 code S).",
                "Give coded_items line 10 code S equal to the non-portfolio part of Schedule D lines 7 and 15.")
    elif k["7"] != ZERO or k["8a"] != ZERO:
        open_items.append("Schedule K lines 7 and 8a (net capital gain or loss) need the Schedule D (Form 1120-S) "
                          "that reports them (input schedule_d).")
    for line, text in CODED_OPEN.items():
        if k[line] != ZERO and line not in coded:
            open_items.append(f"Schedule K line {line} is nonzero: {text}, which aren't built in this return path.")
    for item in result["unhandled_items"]:
        open_items.append(f"Allocation lists an item it doesn't handle: {item['item_id']}.")

    # K-1 boxes: the allocation's lines, plus the other spread lines by the same daily weights.
    _, weights, first, last, evidence = _weights(workpaper, tax_year)
    header_items, k1_parts, parts_open = form1120s_k1_parts.build(
        owners=owners, weights=weights, holders=holders, schedule_l=sched_l,
        total_assets=None if sched_l is not None else _money("total_assets_end", q["total_assets_end"], False),
        periods=[{"outstanding_shares": evidence[0]["outstanding_shares"], "holdings": first},
                 {"outstanding_shares": evidence[-1]["outstanding_shares"], "holdings": last}])
    open_items.extend(parts_open)
    form8996 = schedule_b1 = None
    if "schedule_b" in q:
        sched_b, b_open = form1120s_schedule_b.compute(
            q["schedule_b"], shareholder_kinds=[k1_parts[pid]["F3"] for pid in owners],
            total_receipts=receipts, total_assets=header_items["F"],
            end_shares=next(iter(k1_parts.values()))["D"]["ending"], tax_year=tax_year)
        if form8990 is not None:
            b_open = [item for item in b_open if "Form 8990" not in item]
        if "form_8996" in q:
            if not sched_b["15"]:
                raise guided("Schedule B (Form 1120-S)", "15",
                    "Form 8996 is given, so Schedule B question 15 is Yes with the Form 8996 line 15 amount.",
                    "Answer question 15 with the Form 8996 line 15 amount.")
            try:
                form8996 = form8996_module.calculate(**q["form_8996"])
            except TypeError as exc:
                raise guided("Form 8996", "Parts II-VI", f"Form 8996: {exc}",
                    "Give form_8996 with part5, part6, line8_total_assets_6m, line11_total_assets_ye and, "
                    "below 0.90, months.") from None
            if sched_b["15_amount"] != form8996["lines"]["15"]:
                raise guided("Schedule B (Form 1120-S)", "15",
                    f"Schedule B question 15 ({sched_b['15_amount']}) must equal Form 8996 line 15 "
                    f"({form8996['lines']['15']}).", "Enter the Form 8996 line 15 amount on question 15.")
            b_open = [item for item in b_open if "Form 8996" not in item]
        if sched_b["3"]:
            from taxora import form1120s_schedule_b1
            schedule_b1 = form1120s_schedule_b1.build(owners, holders, k1_parts)
            b_open = [item for item in b_open if "Schedule B-1" not in item]
        open_items.extend(b_open)
        if sched_b["11"] and k["2"] != ZERO and rental is None:
            open_items.append("Schedule B question 11 is Yes without the Form 8825 lines 2, 21 and 22a income, "
                              "which counts in total receipts; Form 8825 isn't joined to this return yet.")
    else:
        sched_b = None
        open_items.append("Schedule B (Other Information) answers aren't given (schedule_b).")
    part3_3800 = None
    if "form3800_part3" in q:
        # Line 24d: "elective payment election amount from Form 3800", Part III line 6 column (h)
        # (2025 Form 1120-S line 24d; 2025 i3800 Part III column (h)).
        from taxora.form3800_part3_carryforward import part_iii_detail
        given = q["form3800_part3"]
        if type(given) is not dict or set(given) != {"items"}:
            raise guided("Form 3800", "Part III", "form3800_part3 needs items (the Part III detail).",
                "Give form3800_part3 as an object with the Part III items list.")
        part3_3800 = part_iii_detail(given["items"])
        if money(page1_inputs["elective_payment_3800"]) != part3_3800["totals"]["6"]["h"]:
            raise guided("Form 1120-S", "24d",
                f"Page 1 line 24d ({page1_inputs['elective_payment_3800']}) must equal Form 3800 Part III line 6 "
                f"column (h) ({part3_3800['totals']['6']['h']}).", "Enter the Form 3800 amount on line 24d.")
    fuel = None
    if "form_4136" in q:
        # Line 24c: "Credit for federal tax paid on fuels (attach Form 4136)" (2025 Form 1120-S).
        from taxora.form4136 import compute as form4136
        try:
            if tax_year == 2024:
                # Line 24c on the 2024 Form 1120-S too (Form 4136 (2024) line 17); the 2024 Form 4136 has
                # its own layout, figured by taxora.form4136_2024.
                from taxora.form4136_2024 import compute as form4136_2024
                fuel = form4136_2024(q["form_4136"])
            else:
                fuel, _ = form4136(q["form_4136"])
        except ValueError as exc:
            raise guided("Form 4136", "17", f"Form 4136: {exc}", "Correct the form_4136 input named in the message.") from None
        if money(page1_inputs["fuel_credit"]) != fuel["total"]:
            raise guided("Form 1120-S", "24c",
                f"Page 1 line 24c ({page1_inputs['fuel_credit']}) must equal the Form 4136 credit ({fuel['total']:.2f}).",
                "Enter the Form 4136 line 17 total on line 24c.")
    elif money(page1_inputs["fuel_credit"]) != ZERO:
        open_items.append("Page 1 line 24c (fuel tax credit) needs the Form 4136 that figures it (input form_4136).")
    est = None
    if "form_2220" in q:
        # Line 25: "Estimated tax penalty ... Check if Form 2220 is attached" (2025 Form 1120-S). Form 2220
        # line 1 is the excess net passive income tax (23a), the built-in gains tax (23b) and the Form 4255
        # investment credit recapture on line 23c (i2220 line 4 names it among the S corporation taxes);
        # look-back interest on line 23c isn't subject to the penalty (i8697, Estimated Tax Penalty).
        from taxora.form2220 import Form2220Error, compute as form2220
        given = q["form_2220"]
        filled = {"line_1_total_tax", "camt", "section_338_tax", "large_corporation", "s_corporation"}
        if type(given) is not dict or set(given) & filled:
            raise guided("Form 2220", "1", "form_2220 takes the payments, dates, lines 2a-2c and prior year; "
                         "line 1 and the S corporation taxes come from page 1.",
                         "Remove " + ", ".join(sorted(filled)) + " from form_2220.")
        try:
            ic_recapture = recapture["20"] if recapture else ZERO
            est = form2220(dict(given, line_1_total_tax=f"{page1['23a'] + page1['23b'] + ic_recapture:.2f}", camt="0",
                                section_338_tax="0",
                                large_corporation=False,
                                s_corporation={"built_in_gains_tax": f"{page1['23b']:.2f}",
                                               "excess_net_passive_income_tax": f"{page1['23a']:.2f}",
                                               "investment_credit_recapture_tax": f"{ic_recapture:.2f}"}),
                           tax_year=tax_year)
        except Form2220Error as exc:
            raise guided("Form 2220", "Parts I-IV", f"Form 2220: {exc}", "Correct the form_2220 input named in the message.") from None
        if page1["25"] != est["penalty"]:
            raise guided("Form 1120-S", "25",
                f"Page 1 line 25 ({page1['25']}) must equal the Form 2220 penalty ({est['penalty']}).",
                "Enter the Form 2220 penalty on line 25.")
    if "form_8996" in q and sched_b is None:
        raise guided("Form 8996", "15", "Form 8996 needs the Schedule B answers (question 15).", "Give schedule_b.")
    m3 = None
    if "schedule_m3" in q:
        g = q["schedule_m3"]
        if type(g) is not dict or "part1" not in g or set(g) - {"part1", "part2", "part3"}:
            raise guided("Schedule M-3 (Form 1120-S)", "Parts I-III",
                "schedule_m3 needs part1, and part2 and part3 unless Schedule M-1 is completed instead.",
                "Give schedule_m3 with part1 (and part2 and part3).")
        m3 = form1120s_m3.reconcile(
            part1_lines=g["part1"], part2_rows=g.get("part2"), part3_rows=g.get("part3"),
            schedule_k_line18=k18, total_assets_end=header_items["F"],
            schedule_m1_line1=m1_inputs["net_income_per_books"] if m1_inputs else None)
        if m3["part2"] is not None and m1 is not None:
            raise guided("Schedule M-1 (Form 1120-S)", "1-8",
                "A corporation that completes Schedule M-3 Parts II and III doesn't complete Schedule M-1.",
                "Remove schedule_m1, or leave out Schedule M-3 Parts II and III.")
    elif header_items["F"] >= form1120s_m3.TEN_MILLION:
        open_items.append("Total assets are $10 million or more, so Schedule M-3 (Form 1120-S) is required "
                          "(input schedule_m3) and item C is checked.")
    m3_full = m3 is not None and m3["part2"] is not None
    from taxora.form8916a import join as join_8916a
    supplement = join_8916a(q, "1120-S", m3, header_items["F"], open_items)
    if (sched_l is None or (m1 is None and not m3_full)) and not (sched_b is not None and sched_b["11"]):
        raise guided("Schedule B (Form 1120-S)", "11",
            "Schedules L and M-1 can be left out only when Schedule B question 11 is Yes (receipts and total "
            "assets both under $250,000).",
            "Give schedule_l and schedule_m1, or give schedule_b with receipts and assets that answer question 11 Yes.")
    if "k2k3" in q:
        k2k3 = form1120s_k2k3_exception.compute(
            q["k2k3"], shareholders=owners,
            question_11=sched_b["11"] if sched_b else (receipts < form1120s_schedule_b.LIMIT_11
                                                       and header_items["F"] < form1120s_schedule_b.LIMIT_11),
            tax_year=tax_year)
        if k2k3["file_k2_k3"] and "k2" not in q:
            open_items.append("Schedules K-2 and K-3 must be filed (" + " ".join(k2k3["failures"])
                              + "); their parts aren't given (k2).")
    else:
        k2k3 = None
        open_items.append("Schedules K-2 and K-3: the filing exceptions aren't checked (k2k3).")
    k2_parts = _k2_parts(q["k2"], weights) if "k2" in q else None
    if k2_parts is not None and tax_year == 2024:
        # f1120sk2--2024.pdf, f1120sk3--2024.pdf and i1120s23--2024.pdf compared with 2025 on 2026-12-24.
        open_items.append("2024 Schedules K-2 and K-3 (Form 1120-S) use the same figuring as 2025: the 2024 "
                          "forms have the same lines (no Amended box), and the instructions differ only in the "
                          "filing exception and in wording or entry guidance. Review the entries against the "
                          "2024 instructions.")
    k1 = {pid: {} for pid in owners}
    for pid in owners:
        boxes = result["owners"][pid]["box_candidates"]
        for line, box in K1_BOX.items():
            k1[pid][box] = _money(f"K-1 box {box}", boxes[line])
    for line, amounts in coded.items():
        for code, amount in amounts.items():
            key = codes.box_of(line) + code
            shares = _allocate(_cents(amount), weights)
            for pid in owners:
                k1[pid][key] = _money(f"K-1 box {key}", usd(shares[pid]), line == "10")
            if sum((k1[pid][key] for pid in owners), ZERO) != amount:
                raise AssertionError(f"K-1 box {key} does not add up to its Schedule K amount.")
    for line, box in K1_BOX.items():
        k_line = FROM_ALLOCATION[line]
        if sum((k1[pid][box] for pid in owners), ZERO) != k[k_line]:
            raise AssertionError(f"K-1 box {box} does not add up to Schedule K line {k_line}.")

    if whole:
        k1 = _whole_dollar_k1s(k, page1, k1, owners, coded)
    zz_statements = _zz_statements(q.get("coded_items"), k1, owners)
    for line, amounts in (q.get("coded_items") or {}).items():
        if type(amounts) is dict and "ZZ" in amounts and type(amounts["ZZ"]) is not list:
            open_items.append(f"Box {codes.box_of(line)} code ZZ needs a statement of its type of item; give "
                              f"coded_items {line} ZZ as a list of {{type, amount}}.")
    text = _print(name, ein, page1_inputs if joined23c is None else dict(page1_inputs, line23c_joined=f"{joined23c:.2f}"), k, m1_inputs, m2, sched_l, k1, holders, open_items, coded,
                  tax_year=tax_year)
    if extras is not None:
        notes_4562 = []
        if extras["part_vi"] is not None:
            notes_4562.append(f"Form 4562 ({tax_year}) Part VI line 44, amortization: "
                              f"{money(extras['line44']):.2f} (page 1 line 20 other deductions)")
        if extras["section_c"] is not None:
            sc = extras["section_c"]
            notes_4562.append(f"Form 4562 ({tax_year}) Part V Section C exceptions: "
                              f"{', '.join(sc['exceptions']) or 'none'}")
        text += "\n" + "\n".join(notes_4562) + "\n"
    return {
        "page1": page1, "schedule_k": dict(k, **{"18": k18}), "schedule_m1": m1, "schedule_m2": m2,
        "schedule_l": sched_l, "k1s": k1, "open_items": open_items,
        "header_f_total_assets": header_items["F"], "header_items": header_items,
        "k1_parts": k1_parts, "schedule_b": sched_b, "k2k3": k2k3, "k2_k3": k2_parts, "form8825": rental,
        "allocation_digest": digest(workpaper), "text": text, "sources": sources,
        "total_receipts": receipts,
        "form4562_amortization": extras, "form4797_part3": part3_4797, "form_8990": form8990,
        "schedule_d": schedule_d, "schedule_m3": m3, "form_8996": form8996, "form3800_part3": part3_3800, "form_4136": fuel, "form_2220": est, "form_8697": lookback, "form_8866": forecast, "form_4255": recapture, "form_8916a": supplement, "amt_depreciation": amt_assets, "schedule_b1": schedule_b1, "zz_statements": zz_statements,
        # 2025 i1120s line 17c: dividends from AE&P go on Form 1099-DIV, not on Schedule K-1.
        "form_1099_div_aep_dividends": k["17c"],
        "k1_box17_163j": _box17_163j(form8990, weights, owners),
        "whole_dollars": whole, "can_file": False,
    }


def _form8825(q, k, tax_year=2025):
    """Form 8825 (Rev. December 2025) for the S corporation: line 23 must equal Schedule K line 2,
    and its lines 2, 21 and 22a income or net gain count in total receipts (2025 i1120s line 7 and
    Schedule B question 11)."""
    given = q["form8825"]
    if type(given) is not dict or set(given) != {"workpaper", "digest"}:
        raise guided("Form 8825", "workpaper", "form8825 needs the reviewed workpaper and its digest.",
            "Give form8825 with exactly workpaper and digest.")
    if type(given["workpaper"]) is not dict or given["workpaper"].get("filer") != "s_corporation":
        raise guided("Form 8825", "filer", "Form 8825 in the Form 1120-S return must have filer s_corporation.",
            "Set the Form 8825 workpaper's filer to \"s_corporation\", review it and recompute its digest.")
    out = form8825_module.calculate(given["workpaper"], given["digest"])
    if out["tax_year"] != tax_year:
        raise guided("Form 8825", "tax year", "The Form 8825 workpaper's tax year must be the return's.",
            f"Set the Form 8825 workpaper tax_year to {tax_year}.")
    # totals: 2025 lines 20a, 21, 22a and 23; Rev. November 2018 (2024) lines 18a, 19, 20a and 21.
    t = {key: money(str(v)) for key, v in out["totals"].items()}
    if t["net"] != k["2"]:
        raise guided("Schedule K (Form 1120-S)", "2",
            f"Schedule K line 2 ({k['2']}) does not equal Form 8825 line {'23' if tax_year == 2025 else '21'} "
            f"({t['net']}).",
            "Correct the allocation's line 2 or the Form 8825 workpaper so they agree.")
    receipts = t["income"] + max(t["form_4797"], ZERO) + max(t["pass_through"], ZERO)
    return dict(out, receipts=receipts)


K2_PARTS = ("part1", "part2", "part3_section3", "part3_factors", "part4", "part5", "part6", "part7")


def _k2_parts(raw, weights):
    """Schedule K-2 (Form 1120-S) parts with each shareholder's Schedule K-3 share by the allocation's daily
    weights. The 2025 Schedule K-2 (Form 1120-S) uses the Form 1065 layouts with other part numbers (the
    printed forms compared line by line on 2026-12-24): Part II and Part III Section 3 (foreign taxes) are
    the 1065 Part II and Part III Section 4; Part III Sections 1 and 2 are the 1065 Sections 1 and 2 with
    Section 2 line 2 reserved; Parts IV, V, VI (Section 2) and VII are the 1065 Parts V, VI, VII and VIII."""
    if type(raw) is not dict or not raw or set(raw) - set(K2_PARTS):
        raise guided("Schedule K-2 (Form 1120-S)", "Parts II-VII",
            "k2 takes " + ", ".join(K2_PARTS) + ".",
            "Give k2 only those parts.")
    out = {}
    try:
        if "part2" in raw:
            p2 = raw["part2"]
            if type(p2) is not dict or "items" not in p2 or set(p2) - {"items", "category_code"}:
                raise ValueError("k2 part2 needs items (and may give category_code).")
            out["part2"] = k2_part2.schedules_k3(p2["items"], weights, category_code=p2.get("category_code"),
                                                 form="1120s")
        if "part3_section3" in raw:
            p3 = raw["part3_section3"]
            if type(p3) is not dict or "taxes" not in p3 or set(p3) - {"taxes", "category_code"}:
                raise ValueError("k2 part3_section3 needs taxes (and may give category_code).")
            out["part3_section3"] = k2_part3_taxes.schedules_k3(p3["taxes"], weights,
                                                                category_code=p3.get("category_code"))
        if "part1" in raw:
            from taxora.k2k3 import part_i_1120s
            p = raw["part1"]
            if type(p) is not dict or set(p) - {"k2", "k3"}:
                raise ValueError("k2 part1 takes k2 (Schedule K-2 boxes) and k3 (boxes for every Schedule K-3).")
            out["part1"] = {"k2": part_i_1120s("K-2", p.get("k2", {})), "k3": part_i_1120s("K-3", p.get("k3", {}))}
            if any(b["box"] == "7" for b in out["part1"]["k2"]) and not any(b["box"] == "7" for b in out["part1"]["k3"]):
                raise ValueError("Box 7 is checked on Schedule K-2 Part I, so check it on Schedule K-3 too (\"should "
                                 "check box 7 if the S corporation checked box 7 on the Schedule K-2\").")
        if "part3_factors" in raw:
            f = raw["part3_factors"]
            if type(f) is not dict or set(f) & {"section3", "section5"}:
                raise ValueError("k2 part3_factors takes Part III Sections 1 and 2 only (Form 1120-S has no "
                                 "FDII or section 743(b) sections).")
            if "section2" in f and any(money(str(col.get("2", "0"))) != ZERO for col in f["section2"].values()
                                       if type(col) is dict):
                raise ValueError("Part III Section 2 line 2 is reserved for future use on Schedule K-2 (Form 1120-S).")
            if "part2" in out and "part2_line32_total" in f and "32" in out["part2"]["k2"]["lines"]:
                if k2_part2._amount(f["part2_line32_total"], "Part II line 32 R&E expenses total") \
                        != out["part2"]["k2"]["lines"]["32"]["total"]["g"]:
                    raise ValueError("Part III Section 1 part2_line32_total must equal the Part II line 32 total.")
            out["part3_factors"] = k2_part3_factors.schedules_k3(f, weights)
        if "part4" in raw:
            p = raw["part4"]
            if type(p) is not dict or set(p) != {"rows", "reviewed", "pfic_as_to_shareholder"}:
                raise ValueError("k2 part4 needs rows, reviewed and pfic_as_to_shareholder.")
            out["part4"] = k2_part5.schedules_k3(p["rows"], weights, reviewed=p["reviewed"],
                                                 pfic_as_to_partner=p["pfic_as_to_shareholder"])
        if "part5" in raw:
            p = raw["part5"]
            if type(p) is not dict or set(p) != {"separate_category", "us_source", "cfcs", "reviewed"}:
                raise ValueError("k2 part5 needs separate_category, us_source, cfcs and reviewed.")
            out["part5"] = k2_part6.schedules_k3(shares=weights, **p)
        if "part6" in raw:
            p = raw["part6"]
            if type(p) is not dict or "rows" not in p or set(p) - {"rows"}:
                raise ValueError("k2 part6 needs rows (PFIC Section 2 amounts).")
            out["part6"] = k2_part7.schedules_k3(p["rows"], weights)
        if "part7" in raw:
            if type(raw["part7"]) is not list or not raw["part7"]:
                raise ValueError("k2 part7 is a list of sheets, one for each CFC and separate category.")
            out["part7"] = [k2_part8.schedules_k3(sheet, weights) for sheet in raw["part7"]]
    except (TypeError, ValueError) as exc:
        raise guided("Schedule K-2 (Form 1120-S)", "Parts II-VII", f"Schedule K-2: {exc}",
            "Correct the k2 input named in the message.") from None
    return out


def _box17_163j(form8990, weights, owners):
    """Schedule K-1 box 17 codes AA and AB: each shareholder's pro rata share of Form 8990 Part III
    lines 41 and 42 (i8990 Part III; 2025 i1120s box 17), by the allocation's daily weights."""
    if form8990 is None:
        return None
    out = {pid: {} for pid in owners}
    for code, amount in form8990["schedule_k_17"].items():
        if amount == ZERO:
            continue
        for pid, cents in _allocate(_cents(amount), weights).items():
            out[pid][code] = usd(cents)
    return out


def _zz_type(line, t):
    if type(t) is not dict or set(t) != {"type", "amount"} or type(t["type"]) is not str or not t["type"].strip():
        raise guided("Schedule K (Form 1120-S)", line,
            f"Each code ZZ type on line {line} needs type (a description) and amount.",
            "Give each code ZZ entry as {type, amount}.")
    return t["type"].strip(), _money(f"Schedule K line {line} code ZZ ({t['type']})", t["amount"], line == "10")


def _zz_statements(raw, k1, owners):
    """Code ZZ statements (2025 i1120s lines 10, 12e and 13g): with one type the K-1 shows ZZ* and the
    amount with a statement naming the type; with several, ZZ* and STMT with each type's amount.
    Each shareholder's ZZ amount is split by the types' shares of the total, to the cent by largest
    remainder."""
    from fractions import Fraction
    out = {pid: [] for pid in owners}
    for line, amounts in (raw or {}).items():
        types = amounts.get("ZZ") if type(amounts) is dict else None
        if type(types) is not list:
            continue
        rows_ = [_zz_type(line, t) for t in types]
        total = sum((a for _, a in rows_), ZERO)
        key = codes.box_of(line) + "ZZ"
        for pid in owners:
            mine = k1[pid].get(key, ZERO)
            if total == ZERO:
                parts = [ZERO for _ in rows_]
            else:
                c = int(mine * 100)
                exact = [Fraction(c) * Fraction(int(a * 100), int(total * 100)) for _, a in rows_]
                floor = [int(x) if x >= 0 else -int(-x) for x in exact]
                left = c - sum(floor)
                order = sorted(range(len(rows_)), key=lambda i: -(abs(exact[i] - floor[i])))
                step = 1 if left > 0 else -1
                for i in order[:abs(left)]:
                    floor[i] += step
                parts = [Decimal(v) / 100 for v in floor]
            out[pid].append({"box": codes.box_of(line), "code": "ZZ*",
                             "entry": f"{mine:.2f}" if len(rows_) == 1 else "STMT",
                             "types": [{"type": t, "amount": f"{v:.2f}"} for (t, _), v in zip(rows_, parts)]})
    return {pid: v for pid, v in out.items() if v}


def _coded_items(raw, k):
    """Codes for Schedule K lines 10, 12a-12e and 13a-13g: each line's codes must add up to the line."""
    if type(raw) is not dict:
        raise guided("Schedule K (Form 1120-S)", "coded lines",
            "coded_items must be an object of Schedule K line -> {code: amount}.",
            "Give coded_items as a mapping of Schedule K line to a mapping of code to amount.")
    out = {}
    for line, amounts in raw.items():
        if line not in codes.CODED_LINES:
            raise guided("Schedule K (Form 1120-S)", str(line),
                f"coded_items line {line!r} isn't a coded Schedule K line "
                f"({', '.join(codes.CODED_LINES)}).",
                f"Remove coded_items line {line!r}; use only the coded lines listed in the message.")
        if type(amounts) is not dict or not amounts:
            raise guided("Schedule K (Form 1120-S)", line,
                f"coded_items line {line} needs at least one code and amount.",
                f"Give coded_items line {line} a non-empty mapping of code to amount.")
        parsed = {}
        for code, value in amounts.items():
            try:
                codes.caption(line, code)
            except ValueError as exc:
                raise guided("Schedule K (Form 1120-S)", line,
                    str(exc),
                    f"Use a code that is valid for Schedule K line {line}.") from None
            if type(value) is list:
                if code != "ZZ":
                    raise guided("Schedule K (Form 1120-S)", line,
                        f"Only code ZZ takes a list of types (line {line} code {code}).",
                        f"Enter line {line} code {code} as one amount.")
                value = format(sum((_zz_type(line, t)[1] for t in value), ZERO), ".2f") if value else "x"
            parsed[code] = _money(f"Schedule K line {line} code {code}", value, line == "10")
        if sum(parsed.values(), ZERO) != k[line]:
            raise guided("Schedule K (Form 1120-S)", line,
                f"coded_items for Schedule K line {line} add up to {sum(parsed.values(), ZERO)}, "
                f"not the line's {k[line]}.",
                f"Correct the coded_items amounts for line {line} so they total the line's amount.")
        box = codes.box_of(line)
        for other, seen in out.items():
            if codes.box_of(other) == box and set(seen) & set(parsed):
                raise guided("Schedule K-1 (Form 1120-S)", f"box {box}",
                    f"Box {box} code {sorted(set(seen) & set(parsed))[0]} is entered on two "
                    "Schedule K lines.",
                    f"Enter each box {box} code on only one Schedule K line.")
        out[line] = parsed
    return out


def _whole_dollar_k1s(k, page1, k1, owners, coded):
    """Whole-dollar K-1s that still add up to Schedule K.

    2025 Instructions for Form 1120-S, "Rounding Off to Whole Dollars": the corporation must
    either round off all amounts on its return to whole dollars or use cents for all amounts.
    Page 1 and Schedule K must therefore already be whole dollars. Each shareholder's amount is
    taken down to the dollar and the dollars still missing go to the largest dropped fractions,
    ties to the shareholder listed first, so each box adds up to its Schedule K line (IRS ATS
    1120-S scenario 5 prints box 2's 1,787.50 shares as 1,788 and 1,787 this way).
    """
    coded_flat = {f"{line} code {code}": v for line, amounts in coded.items() for code, v in amounts.items()}
    for label, values in (("page 1", page1), ("Schedule K", k), ("coded_items", coded_flat)):
        for line, amount in values.items():
            if isinstance(amount, Decimal) and amount != amount.to_integral_value():
                raise guided("Form 1120-S", "whole dollars",
                    f"whole_dollars needs {label} line {line} in whole dollars "
                    f"({amount}); round the return's amounts first.",
                    f"Round {label} line {line} to whole dollars, or set whole_dollars to false.")
    out = {pid: dict(boxes) for pid, boxes in k1.items()}
    for box in out[owners[0]]:
        exact = [k1[pid][box] for pid in owners]
        floors = [v.quantize(Decimal(1), rounding=ROUND_FLOOR) for v in exact]
        missing = int(sum(exact) - sum(floors))
        order = sorted(range(len(owners)), key=lambda i: (-(exact[i] - floors[i]), i))
        for i, pid in enumerate(owners):
            out[pid][box] = floors[i]
        for i in order[:missing]:
            out[owners[i]][box] = floors[i] + 1
    return out


def check_line_8c(line_8c, part3):
    """Line 8c includes the unrecaptured section 1250 gain from the corporation's business assets, figured
    from Form 4797 Part III (2025 i1120s, line 8c); gain from other entities can only add to it."""
    business = money(part3["unrecaptured_1250_business_assets"])
    if line_8c < business:
        raise guided("Schedule K (Form 1120-S)", "8c",
            f"Schedule K line 8c is less than the {business:.2f} unrecaptured section 1250 gain that Form "
            "4797 Part III shows for the corporation's business assets.",
            "Raise the allocation's line 8c to at least that amount; list each type on the line 8c statement.")


def _print(name, ein, page1_inputs, k, m1_inputs, m2, sched_l, k1, holders, open_items, coded, tax_year=2025):
    coded_captions = {codes.box_of(line) + code: codes.caption(line, code)
                      for line, amounts in coded.items() for code in amounts}
    parts = ["DRAFT - NOT FOR FILING. Form 1120-S review set.\n"]
    parts.append(render_chain_page1(page1_inputs, entity_name=name, ein=ein, tax_year=tax_year))
    k_items = {line: format(k[line], ".2f") for line in
               ("1", "2", "3a", "3b", "4", "5a", "5b", "6", "7", "8a", "8b", "8c", "9", "10",
                "11", "12a", "12b", "12c", "12d", "12e", "16f")}
    parts.append(render_schedule_k_1120s(k_items, tax_year=tax_year, entity_name=name, ein=ein))
    later = ["Schedule K (Form 1120-S) lines 13-17"]
    later += [f"{line:>4}  {caption:<70} {k[line]:>12}" for line, caption in K_LATER]
    parts.append("\n".join(later) + "\n")
    if sched_l is not None:
        lines = ["Schedule L (Form 1120-S) totals          Beginning of year     End of year"]
        for line, caption in (("15", "Total assets"), ("27", "Total liabilities and shareholders' equity")):
            lines.append(f"{line:>4}  {caption:<42} {sched_l['beginning'][line]:>14} {sched_l['ending'][line]:>14}")
        parts.append("\n".join(lines) + "\n")
    else:
        parts.append("Schedules L and M-1 aren't required: Schedule B question 11 is Yes.\n")
    if m1_inputs is not None and "depreciation_books_not_k" in m1_inputs:
        parts.append(render_schedule_m1_1120s(m1_inputs, tax_year=tax_year, entity_name=name, ein=ein))
    accounts = {col: {line: format(m2["lines"][col][line], ".2f") for line in ("1", "2", "3", "4", "5", "7")}
                for col in "abcd"}
    parts.append(render_schedule_m2_1120s(accounts, tax_year=tax_year, entity_name=name, ein=ein))
    stmt = []
    for key, title in (("a3", "Schedule M-2 line 3, column (a) - other additions"),
                       ("a5", "Schedule M-2 line 5, column (a) - other reductions"),
                       ("d3", "Schedule M-2 line 3, column (d) - other additions"),
                       ("d5", "Schedule M-2 line 5, column (d) - other reductions")):
        if m2["statements"][key]:
            stmt.append(title)
            stmt += [f"  {text:<64} {amount:>12}" for text, amount in m2["statements"][key]]
    if stmt:
        parts.append("\n".join(stmt) + "\n")
    caps = dict(K1_LINES)
    for pid, boxes in k1.items():
        shown = {box: format(v, ".2f") for box, v in boxes.items()}
        ordered = {}
        for box in caps:
            if box in ("10", "12", "13"):
                for key in sorted((b for b in shown if b[:2] == box and len(b) > 2), key=codes.order):
                    ordered[key] = f"{caps[box]}: {coded_captions[key]}"
            elif box in shown:
                ordered[box] = caps[box]
        parts.append(render_k1(shown, shareholder=f"{holders[pid]['name']} ({holders[pid]['tin']})",
                               tax_year=tax_year, entity_name=name, ein=ein, captions=ordered))
    if open_items:
        parts.append("Open items\n" + "\n".join(f"  - {item}" for item in open_items) + "\n")
    return "\n".join(parts)
