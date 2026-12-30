"""Entry screens for the 2010-2023 Form 1040 core, shared by any user interface.

Only lines the engine takes are offered, with that year's own printed line numbers and captions
(data/prior_year_captions.json, read from the pinned IRS PDFs). `run` turns the typed text into the engine's arguments;
every figure and refusal comes from taxora.prior_years.engine.
"""
from __future__ import annotations

import functools
import json
import re
from pathlib import Path

from taxora.individual_schedules_2_3 import S2_LEAVES, S3_LEAVES
from taxora.schedule1_1040 import PART1, PART2

from . import engine
from .pre2018 import engine as pre2018
from .pre2018 import schedule_d as pre2018_schedule_d

CAPTIONS = Path(__file__).resolve().parents[2] / "data" / "prior_year_captions.json"
STATUS_NAMES = {"single": "Single", "mfj": "Married filing jointly", "mfs": "Married filing separately",
                "hoh": "Head of household", "qss": "Qualifying widow(er) or surviving spouse"}
SCHEDULE_C = ("1", "2", "6", *sorted(engine._C_EXPENSES), "30", "35", "36", "37", "38", "39", "41")


def _order(line):
    found = re.match(r"(\d+)(.*)", line)
    return int(found.group(1)), found.group(2)


def _is_pre2018(year):
    return type(year) is int and year in pre2018.YEARS


def entry_lines(year):
    """{form: entry lines in printed order}; amounts another built schedule carries in are not offered."""
    if year == 2024:             # the 2024 engine is form1040_from_data; only its three schedules are read from here
        return {"s1": list(PART1 + PART2), "s2": [k for k in S2_LEAVES if k != "10"], "s3": [k for k in S3_LEAVES if k != "6e"]}
    if _is_pre2018(year):
        data = pre2018.data_for(year)
        spec, at = data["form1040"], data["after_tax"]
        computed = {spec["lines"][key] for key in ("income", "adjustments", "agi", "agi_line2", "deduction",
                                                    "after_deduction", "exemptions", "taxable", "tax")}
        computed |= {at["tax_add"][-1], at["credits_total"], at["after_credits"], at["total_tax"],
                     at["payments_total"], at["overpaid"], at["owed"]}
        entries = (set(spec["income"]) | set(spec["adjustments"]) | set(at["tax_add"][:-1]) | set(at["credit_lines"])
                   | set(at["other_tax"]) | set(at["payments"]) | set(at["noncomputed"])) - computed
        sc_entries = {"1", "2", "6", "30", "35", "36", "37", "38", "39", "41", *pre2018._C_EXPENSES,
                      *data["schedule_c_extra"]}
        other_line = "27" if "27" in data["schedule_c_extra"] else "27a"
        sc_entries.discard(other_line)
        return {"1040": sorted(entries, key=_order), "sc": sorted(sc_entries, key=_order)}
    data = engine.data_for(year)
    carried = {target for _, _, target in data["carry"]}
    out = {"1040": sorted(set(data["form1040"]["entry"]) - carried, key=_order)}
    for number, spec in data["schedules"].items():
        out[f"s{number}"] = sorted(spec["entry"], key=_order)
    out["sc"] = sorted({*SCHEDULE_C, *data["schedule_c_extra"]}, key=_order)
    return out


def total_lines(year):
    """{form: lines the engine figures}, so a result can be shown with its printed captions."""
    if year == 2024:
        return {}
    if _is_pre2018(year):
        spec = pre2018.data_for(year)["form1040"]
        return {"1040": [spec["lines"][key] for key in ("income", "adjustments", "agi", "agi_line2", "deduction",
                                                         "after_deduction", "exemptions", "taxable", "tax")]}
    data = engine.data_for(year)
    spec, roles = data["form1040"], data["roles"]
    rows = spec["before_deduction"] + spec["before_tax"] + spec["after_tax"]
    out = {"1040": [name for name, *_ in rows] + [roles["deduction"], roles["tax"]] + [t for _, _, t in data["carry"]]}
    out.update({f"s{n}": [line for line, _ in s["totals"]] for n, s in data["schedules"].items()})
    return out


def name_taxable_amounts(captions):
    """Form 1040 prints "Taxable amount" on several lines; say which income each belongs to."""
    before = {b: a for a, b in (("4a", "4b"), ("5a", "5b"), ("6a", "6b"), ("4c", "4d"))}
    return {k: f"{captions[before[k]]}: taxable amount" if v == "Taxable amount" and before.get(k) in captions else v
            for k, v in captions.items()}


@functools.lru_cache(maxsize=1)
def captions():
    return json.loads(CAPTIONS.read_text(encoding="utf-8"))


def _field(name, label, kind="money", choices=(), help=""):
    return {"name": name, "label": label, "kind": kind, "choices": [list(c) for c in choices], "help": help}


def line_fields(year, form):
    texts = captions().get(str(year), {}).get(form, {})
    return [_field(line, f"{line}. {texts.get(line) or 'Line ' + line}") for line in entry_lines(year)[form]]


YES_NO = (("yes", "Yes"), ("no", "No"))
OPTIONAL_SE = (("", "Not used"), ("farm", "Farm"), ("nonfarm", "Nonfarm"), ("both", "Both"))


def sections(year):
    """The whole entry screen: [{key, title, fields, item}]. `item` names one entry of a repeating section."""
    data = pre2018.data_for(year) if _is_pre2018(year) else engine.data_for(year)
    facts = [_field("boxes", "Born before the age-65 date or blind: number of boxes checked", "choice", [(str(n), str(n)) for n in range(5)]),
             _field("dependent", "Someone can claim the taxpayer as a dependent", "check"),
             _field("earned_income", "Earned income (only for a dependent's standard deduction)"),
             _field("form8615_not_required", "For a dependent: Form 8615 was reviewed and is not required", "check"),
             _field("spouse_itemizes", "Spouse itemizes on a separate return, or dual-status alien", "check"),
             _field("itemized_deductions", "Schedule A total itemized deductions", help="Leave blank for the standard deduction.")]
    if not _is_pre2018(year):
        facts += [_field("net_capital_gain", "Schedule D: the smaller of lines 15 and 16, not below zero", help="Leave blank when no Schedule D is filed."),
                  _field("no_line_18_19", "Schedule D lines 18 and 19 are both zero", "check")]
    if _is_pre2018(year):
        facts.insert(1, _field("exemptions", "Form 1040 line 6d: total number of exemptions claimed", "choice",
                               [(str(n), str(n)) for n in range(0, 21)]))
    if data.get("unemployment_exclusion"):
        facts.append(_field("unemployment_exclusion", "Unemployment compensation: the exclusion was reviewed and figured", "check"))
        facts.append(_field("unemployment_spouse", "Joint return only: spouse's unemployment compensation included in Schedule 1 line 7"))
    if year in (2018, 2019, 2020, 2021):
        facts += [_field("schedule_d_line_15", "Schedule D line 15 (for the Schedule D Tax Worksheet)"),
                  _field("schedule_d_line_16", "Schedule D line 16 (for the Schedule D Tax Worksheet)"),
                  _field("schedule_d_line_18", "Schedule D line 18 (28% rate gain)"),
                  _field("schedule_d_line_19", "Schedule D line 19 (unrecaptured section 1250 gain)")]
    out = [{"key": "facts", "title": "Deductions and filing facts", "fields": facts, "item": None}]
    payer = lambda who: [_field("payer", who, "text"), _field("amount", "Amount")]
    out.append({"key": "1040", "title": f"Form 1040 ({year})", "fields": line_fields(year, "1040"), "item": None})
    out += [{"key": f"s{n}", "title": f"Schedule {n}", "fields": line_fields(year, f"s{n}"), "item": None}
            for n in sorted(data.get("schedules", {}))]
    if _is_pre2018(year):
        row_fields = [_field("proceeds", "Proceeds"), _field("basis", "Basis"),
                      _field("adjustment", "Adjustment (signed, optional)")]
        out += [
            {"key": "sd_short", "title": "Schedule D: short-term transactions", "fields": row_fields, "item": "row"},
            {"key": "sd_long", "title": "Schedule D: long-term transactions", "fields": row_fields, "item": "row"},
            {"key": "schedule_d", "title": "Schedule D: reviewed other lines", "item": None, "fields": [
                _field("short_line4", "Line 4: short-term gain from Form 6252 and other forms"),
                _field("short_line5", "Line 5: short-term gain from Form 4684, 6781 or 8824"),
                _field("short_carryover", "Line 6: short-term capital loss carryover"),
                _field("long_line11", "Line 11: long-term gain from Form 6252 and other forms"),
                _field("long_line12", "Line 12: long-term gain from Form 4684, 6781 or 8824"),
                _field("long_cap_gain_distributions", "Line 13: capital gain distributions"),
                _field("long_carryover", "Line 14: long-term capital loss carryover"),
                _field("line18", "Line 18: 28% rate gain (must be zero here)"),
                _field("line19", "Line 19: unrecaptured section 1250 gain (must be zero here)")]},
            {"key": "form8615", "title": "Form 8615: child's unearned income", "item": None, "fields": [
                _field("parent_status", "Parent's filing status", "choice",
                       [(k, STATUS_NAMES[k]) for k in ("single", "mfj", "mfs", "hoh", "qss")]),
                _field("unearned_income", "Line 1: child's unearned income"),
                _field("parent_taxable_income", "Line 6: parent's taxable income"),
                _field("parent_tax", "Line 10: parent's tax"),
                _field("other_children_line5", "Line 7: other children's line 5 amounts"),
                _field("child_itemized", "Line 2: the child itemized deductions", "check"),
                _field("itemized_investment_expenses", "Line 2: itemized investment expenses")]},
        ]
    out += [{"key": "interest", "title": "Schedule B, Part I: interest", "fields": payer("Payer"), "item": "payer"},
            {"key": "dividends", "title": "Schedule B, Part II: ordinary dividends", "fields": payer("Payer"), "item": "payer"},
            {"key": "b", "title": "Schedule B: other answers", "item": None, "fields": [
                _field("excludable_savings_bond", "3. Excludable interest on series EE and I U.S. savings bonds"),
                _field("foreign_account", "7a. Financial interest in or signature authority over a foreign account", "choice", YES_NO),
                _field("foreign_trust", "8. Distribution from, or grantor of or transferor to, a foreign trust", "choice", YES_NO)]},
            {"key": "sc", "title": "Schedule C", "item": "business", "fields": [
                *line_fields(year, "sc"), _field("other_expenses", "48. Total other expenses (Part V)"),
                _field("no_participation", "G. The owner did not materially participate", "check"),
                _field("at_risk", "32a. All investment is at risk (needed for a loss)", "check")]},
            {"key": "se", "title": "Schedule SE", "item": "person", "fields": [
                _field("line_1a", "1a. Net farm profit or (loss)"), _field("line_1b", "1b. Conservation Reserve Program payments"),
                _field("line_2", "2. Net profit or (loss) from Schedule C and other nonfarm self-employment"),
                _field("line_5a", "5a. Church employee income"), _field("line_8a", "8a. Social security wages and tips (W-2 boxes 3 and 7)"),
                _field("line_8b", "8b. Unreported tips from Form 4137"), _field("line_8c", "8c. Wages from Form 8919"),
                _field("optional_method", "Part II optional method", "choice", OPTIONAL_SE),
                _field("gross_farm_income", "Gross farm income (optional method)"), _field("gross_nonfarm_income", "Gross nonfarm income (optional method)"),
                _field("nonfarm_prior_years_400", "Net self-employment earnings of $400 or more in 2 of the 3 prior years", "check"),
                _field("nonfarm_years_used_before", "Years the nonfarm optional method was used before", "text")]}]
    return out


def _clean(values):
    return {k: v.strip() for k, v in (values or {}).items() if isinstance(v, str) and v.strip()}


def _answer(values, key):
    return {"yes": True, "no": False}.get(values.get(key))


def run(year, status, values):
    """The engine's result for the typed text of `sections(year)`. A blank line is no entry; the engine refuses the rest."""
    active = pre2018 if _is_pre2018(year) else engine
    known = {s["key"]: {f["name"] for f in s["fields"]} for s in sections(year)}
    repeats = {s["key"] for s in sections(year) if s["item"]}
    single, many = {}, {}
    for key, given in (values or {}).items():
        if key not in known:
            raise active.PriorYearError(f"{year} has no section {key!r}.")
        rows = [_clean(r) for r in given] if key in repeats else [_clean(given)]
        for row in rows:
            if set(row) - known[key]:
                raise active.PriorYearError(f"{year} {key}: unknown entry {sorted(set(row) - known[key])[0]!r}.")
        if key in repeats:
            many[key] = [r for r in rows if r]
        else:
            single[key] = rows[0]
    facts, extra = single.get("facts", {}), {}
    if _is_pre2018(year):
        b = single.get("b", {})
        b_result = None
        if many.get("interest") or many.get("dividends") or b:
            pairs = {k: [(r.get("payer", ""), r.get("amount", "0")) for r in many.get(k, [])] for k in ("interest", "dividends")}
            b_result = active.schedule_b(year, pairs["interest"], pairs["dividends"],
                                         excludable_savings_bond=b.get("excludable_savings_bond", "0"),
                                         foreign_account=_answer(b, "foreign_account"), foreign_trust=_answer(b, "foreign_trust"))
        businesses = []
        for row in many.get("sc", []):
            other = row.pop("other_expenses", None)
            participated, at_risk = row.pop("no_participation", None) is None, row.pop("at_risk", None) is not None
            businesses.append(active.schedule_c(year, row, other_expenses=[("Part V", other)] if other else (),
                                                materially_participated=participated, all_at_risk=at_risk or None))
        people = []
        for row in many.get("se", []):
            used = row.pop("nonfarm_years_used_before", "0")
            if not used.isdigit():
                raise active.PriorYearError("Schedule SE: years the nonfarm optional method was used must be a whole number.")
            people.append(active.schedule_se(year, optional_method=row.pop("optional_method", False),
                                             nonfarm_years_used_before=int(used),
                                             nonfarm_prior_years_400=row.pop("nonfarm_prior_years_400", None) is not None, **row))
        exemptions = facts.get("exemptions", "1")
        if not exemptions.isdigit():
            raise active.PriorYearError("Form 1040 line 6d exemptions must be a whole number.")
        sd_given = single.get("schedule_d", {})
        schedule_d_result = None
        if many.get("sd_short") or many.get("sd_long") or sd_given:
            schedule_d_result = pre2018_schedule_d.schedule_d(
                tax_year=year, filing_status=status, short_term_rows=many.get("sd_short", []),
                long_term_rows=many.get("sd_long", []),
                short_term_line4=sd_given.get("short_line4", "0"),
                short_term_line5=sd_given.get("short_line5", "0"),
                short_term_carryover=sd_given.get("short_carryover", "0"),
                long_term_line11=sd_given.get("long_line11", "0"),
                long_term_line12=sd_given.get("long_line12", "0"),
                long_term_capital_gain_distributions=sd_given.get("long_cap_gain_distributions", "0"),
                long_term_carryover=sd_given.get("long_carryover", "0"),
                line18_28_rate_gain=sd_given.get("line18", "0"),
                line19_unrecaptured_1250=sd_given.get("line19", "0"))
        form_facts = single.get("form8615", {})
        form8615_facts = None
        if form_facts:
            if "parent_status" not in form_facts:
                raise active.PriorYearError("Form 8615: choose the parent's filing status.")
            form8615_facts = {
                "parent_status": form_facts["parent_status"],
                "unearned_income": form_facts.get("unearned_income", "0"),
                "parent_taxable_income": form_facts.get("parent_taxable_income", "0"),
                "parent_tax": form_facts.get("parent_tax", "0"),
                "other_children_line5": form_facts.get("other_children_line5", "0"),
                "child_itemized": "child_itemized" in form_facts,
                "itemized_investment_expenses": form_facts.get("itemized_investment_expenses", "0")}
        result = active.form1040(year, status, lines=single.get("1040"), schedule_b_result=b_result,
                                 schedule_c_results=businesses, schedule_se_results=people, exemptions=int(exemptions),
                                 boxes=int(facts.get("boxes", "0") or 0), dependent="dependent" in facts,
                                 earned_income=facts.get("earned_income", "0"),
                                 spouse_itemizes_or_dual_status="spouse_itemizes" in facts,
                                 itemized_deductions=facts.get("itemized_deductions"),
                                 form8615_not_required="form8615_not_required" in facts or None,
                                 schedule_d_result=schedule_d_result, form8615=form8615_facts)
        result["schedules"] = {}
        return result
    if "itemized_deductions" in facts:
        extra["itemized_deductions"] = facts["itemized_deductions"]
    if "net_capital_gain" in facts or "schedule_d_line_15" in facts:
        sd = {"net_capital_gain": facts["net_capital_gain"], "line_18_or_19_positive": "no_line_18_19" not in facts} \
            if "net_capital_gain" in facts else {"line_18_or_19_positive": "no_line_18_19" not in facts}
        for field, key in (("schedule_d_line_15", "line_15"), ("schedule_d_line_16", "line_16"),
                           ("schedule_d_line_18", "line_18"), ("schedule_d_line_19", "line_19")):
            if field in facts:
                sd[key] = facts[field]
        extra["schedule_d"] = sd
    b = single.get("b", {})
    if many.get("interest") or many.get("dividends") or b:
        pairs = {k: [(r.get("payer", ""), r.get("amount", "0")) for r in many.get(k, [])] for k in ("interest", "dividends")}
        extra["schedule_b_result"] = engine.schedule_b(year, pairs["interest"], pairs["dividends"],
                                                       excludable_savings_bond=b.get("excludable_savings_bond", "0"),
                                                       foreign_account=_answer(b, "foreign_account"), foreign_trust=_answer(b, "foreign_trust"))
    businesses = []
    for row in many.get("sc", []):
        other = row.pop("other_expenses", None)
        participated, at_risk = row.pop("no_participation", None) is None, row.pop("at_risk", None) is not None
        businesses.append(engine.schedule_c(year, row, other_expenses=[("Part V", other)] if other else (),
                                            materially_participated=participated, all_at_risk=at_risk or None))
    people = []
    for row in many.get("se", []):
        used = row.pop("nonfarm_years_used_before", "0")
        if not used.isdigit():
            raise engine.PriorYearError("Schedule SE: years the nonfarm optional method was used must be a whole number.")
        people.append(engine.schedule_se(year, optional_method=row.pop("optional_method", False), nonfarm_years_used_before=int(used),
                                         nonfarm_prior_years_400=row.pop("nonfarm_prior_years_400", None) is not None, **row))
    schedules = {n: single[f"s{n}"] for n in engine.data_for(year)["schedules"] if single.get(f"s{n}")}
    return engine.form1040(year, status, lines=single.get("1040"), schedules=schedules, schedule_c_results=businesses,
                           schedule_se_results=people, boxes=int(facts.get("boxes", "0")), dependent="dependent" in facts,
                           earned_income=facts.get("earned_income", "0"), spouse_itemizes_or_dual_status="spouse_itemizes" in facts,
                           form8615_not_required="form8615_not_required" in facts or None,
                           unemployment_exclusion_reviewed="unemployment_exclusion" in facts,
                           unemployment_spouse=facts.get("unemployment_spouse"), **extra)
