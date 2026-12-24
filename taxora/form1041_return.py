"""Form 1041 (2025) return set: page 1, Schedules B, D, G and I, Form 8960 and K-1 shares.

One calculation path ties the parts together so that each figure is carried, not re-entered:
- page 1 lines 1-23 (taxora.form1041_chain.compute_page1), with Schedule B line 1 per the
  i1041 2025 Schedule B line 1 rules and Schedule D Part III feeding line 4;
- Schedule G line 1a from Part V, the Schedule D Tax Worksheet or the 2025 Tax Rate Schedule;
- Schedule I line 1 = page 1 line 17 (i1041si 2025, line 1), line 54 = Schedule G line 1c;
- Schedule G Part I line 5 = Form 8960 line 21; Part II line 19 = page 1 line 26;
- page 1 lines 24-30 from Schedule G (i1041 2025, lines 24-30);
- K-1 boxes from Schedule B (taxora.form1041_k1), with box 13A tied to Schedule G line 11.

Sources: f1041--2025.pdf, i1041--2025.pdf, f1041sd/i1041sd--2025.pdf,
f1041si/i1041si--2025.pdf, f1041sk1/i1041sk1--2025.pdf, f8960/i8960--2025.pdf.
Screens and printing belong to the UI work; this module returns figures only.
"""

from __future__ import annotations

from decimal import Decimal

from taxora.diagnostics import refuse
from taxora.form1041_chain import compute_page1
from taxora.form1041_k1 import beneficiary_shares, tier1_with_charity
from taxora.form1041_k1_coded_boxes import coded_boxes
from taxora.form1041_k1_direct_boxes import direct_boxes
from taxora.form1041_nol import form172_part1_estate_trust, nol_deduction_limit_80
from taxora.form1041t import allocation as allocation_1041t
from taxora.form1041_schedule_a import schedule_a, schedule_b_line2, schedule_b_line4, schedule_b_line5
from taxora.form1041_schedule_d import schedule_d
from taxora.form1041_schedule_g import page1_lines_24_30, schedule_g
from taxora.form1041_schedule_i import part_i, part_ii, part_iv_inputs_from_part_v, schedule_i
from taxora.money import money

ZERO = Decimal("0.00")
KNOWN = {"page1", "schedule_d", "schedule_i", "schedule_g", "form8960", "form8960_esbt", "k1",
         "page1_24_30", "schedule_a", "schedule_b_from_schedule_a", "form172", "form1041t", "form172_part1"}
FORM172_KEYS = {"pre_2018_nol", "post_2017_nol"}
TAX_YEAR_FORM172 = 2025  # only the pinned 2025 Form 172 and Form 1041 instructions are used


def _form172_inputs(f172):
    """Validate q["form172"]: the NOL carryforwards to the 2025 year (Form 172 line 1 basis).

    Farming-loss and insurance carrybacks are refused: the Part II code does not cover them.
    """
    f = dict(f172)
    for key in f:
        if "farm" in key or "insur" in key:
            raise refuse("Form 172", "carryback", f"Form 172 {key!r} (farming or insurance carryback) "
                         "is not built; refused.",
                         "Remove the farming or insurance carryback; those NOLs are not in this return.")
    extra = set(f) - FORM172_KEYS
    if extra:
        raise refuse("Form 172", "inputs", f"Unknown Form 172 inputs: {sorted(extra)}.",
                     "Use only pre_2018_nol and post_2017_nol (NOL carryforwards to 2025).")
    return {k: money(str(f.get(k) or "0")) for k in FORM172_KEYS}


def _page1_with_form172(page1, f172):
    """Page 1 with line 15b = the 2025 NOL deduction from the carryforwards (i172 80% limit).

    The 80% base is page 1 line 17 before line 15b, less lines 18, 19 and 21 (taxable income
    without the NOL deduction, QBI or section 250). Line 18 depends on line 17, so the deduction
    is iterated until it is stable.
    """
    nol = ZERO
    for _ in range(25):
        p = compute_page1(**dict(page1, nol_deduction=str(nol)))
        base = p["17"] + nol - p["18"] - p["19"] - p["21"]
        res = nol_deduction_limit_80(tax_year=TAX_YEAR_FORM172, taxable_income=base,
                                     pre_2018_nol=f172["pre_2018_nol"],
                                     post_2017_nol=f172["post_2017_nol"])
        if res["deduction"] == nol:
            return {**p, "15b": nol}, {"nol_deduction": nol, "limit": res["limit"],
                                       "pre_2018_carryover": res["pre_2018_carryover"],
                                       "post_2017_carryover": res["post_2017_carryover"],
                                       "taxable_income_before_nol": base}
        nol = res["deduction"]
    raise refuse("Form 1041", "15b", "The line 15b NOL deduction did not settle; refused.",
                 "Check the distribution deduction inputs with the NOL carryforwards.")


def _amt(label, value):
    if value is None:
        raise refuse("Form 1041", str(label), f"Missing Form 1041 input: {label}.",
                     f"Enter the {label} amount for Form 1041.")
    return money(str(value))


def _schedule_b_support(page1, sa, cfg):
    """Derive Schedule B lines 2, 4 and 5 from a Schedule A result (i1041 2025)."""
    if not isinstance(cfg, dict):
        raise refuse("Schedule B (Form 1041)", "schedule_b_from_schedule_a",
                     "schedule_b_from_schedule_a must be an object.",
                     "Give an object with optional line2, line4 and line5 entries.")
    bad = set(cfg) - {"line2", "line4", "line5"}
    if bad:
        raise refuse("Schedule B (Form 1041)", "schedule_b_from_schedule_a",
                     f"Unknown schedule_b_from_schedule_a inputs: {sorted(bad)}.",
                     "Use only line2, line4 and line5 in schedule_b_from_schedule_a.")
    if not cfg:
        return page1, None
    sb_in = page1.get("schedule_b")
    if not isinstance(sb_in, dict):
        raise refuse("Schedule B (Form 1041)", "schedule_b_from_schedule_a",
                     "schedule_b_from_schedule_a needs page1['schedule_b']; refused.",
                     "Add page1['schedule_b'] before deriving Schedule B support.")
    sb = dict(sb_in)
    derived = {}

    def fill(target, value, label, key):
        if target in sb and _amt(f"Schedule B {label}", sb[target]) != 0:
            raise refuse("Schedule B (Form 1041)", label,
                         f"Schedule B {label} is given both directly and from the Schedule A "
                         "worksheet; enter only one.",
                         f"Remove the direct Schedule B {label} amount or the derivation input.")
        sb[target] = str(value)
        derived[key] = {"field": target, "value": value}

    c2 = cfg.get("line2")
    if c2 is not None:
        if not isinstance(c2, dict):
            raise refuse("Schedule B (Form 1041)", "line 2",
                         "schedule_b_from_schedule_a.line2 must be an object.",
                         "Give tax_exempt_interest_received and optional allocable amounts.")
        bad = set(c2) - {"tax_exempt_interest_received", "section_212_allocable",
                         "interest_expense_allocable"}
        if bad:
            raise refuse("Schedule B (Form 1041)", "line 2",
                         f"Unknown schedule_b_from_schedule_a.line2 inputs: {sorted(bad)}.",
                         "Use tax_exempt_interest_received, section_212_allocable and interest_expense_allocable only.")
        if "tax_exempt_interest_received" not in c2:
            raise refuse("Schedule B (Form 1041)", "line 2",
                         "schedule_b_from_schedule_a.line2 needs tax_exempt_interest_received.",
                         "Enter the tax-exempt interest received for Schedule B line 2.")
        fill("tax_exempt_interest", schedule_b_line2(schedule_a_line2=sa["2"], **c2)["2"], "line 2", "line2")

    c4 = cfg.get("line4")
    if c4 is not None:
        if not isinstance(c4, dict):
            raise refuse("Schedule B (Form 1041)", "line 4",
                         "schedule_b_from_schedule_a.line4 must be an object.",
                         "Give an object with the optional section_1202_allocable amount.")
        bad = set(c4) - {"section_1202_allocable"}
        if bad:
            raise refuse("Schedule B (Form 1041)", "line 4",
                         f"Unknown schedule_b_from_schedule_a.line4 inputs: {sorted(bad)}.",
                         "Use section_1202_allocable only on line 4.")
        fill("schedule_a_line4", schedule_b_line4(schedule_a_line4=sa["4"], **c4), "line 4", "line4")

    c5 = cfg.get("line5")
    if c5 is not None:
        if not isinstance(c5, dict):
            raise refuse("Schedule B (Form 1041)", "line 5",
                         "schedule_b_from_schedule_a.line5 must be an object.",
                         "Give instrument_amount, or the fraction inputs with optional section_1202_allocable.")
        bad = set(c5) - {"instrument_amount", "charity_gain_in_accounting_income",
                         "dni_income_items", "section_1202_allocable"}
        if bad:
            raise refuse("Schedule B (Form 1041)", "line 5",
                         f"Unknown schedule_b_from_schedule_a.line5 inputs: {sorted(bad)}.",
                         "Use instrument_amount, charity_gain_in_accounting_income, dni_income_items and section_1202_allocable only.")
        fraction = {"charity_gain_in_accounting_income", "dni_income_items"} & set(c5)
        if "instrument_amount" in c5 and fraction:
            raise refuse("Schedule B (Form 1041)", "line 5",
                         "Schedule B line 5: give instrument_amount or the fraction inputs, "
                         "not both.",
                         "Give either instrument_amount or both fraction inputs.")
        if "instrument_amount" not in c5 and fraction != {"charity_gain_in_accounting_income",
                                                          "dni_income_items"}:
            raise refuse("Schedule B (Form 1041)", "line 5",
                         "Schedule B line 5 needs instrument_amount, or both "
                         "charity_gain_in_accounting_income and dni_income_items.",
                         "Give instrument_amount, or both charity_gain_in_accounting_income and dni_income_items.")
        fill("schedule_a_line5", schedule_b_line5(schedule_a_line1=sa["1"], **c5), "line 5", "line5")

    page1["schedule_b"] = sb
    return page1, derived


def _apply_1041t(q):
    """Form 1041-T: carry line 1 into Schedule G line 11 and Schedule B line 10, and each
    beneficiary's amount into the K-1 (other amounts paid on the last day of the year, box 13A).

    Returns a new q and the allocation; the caller's dicts are not changed.
    """
    cfg = dict(q["form1041t"])
    final_year = cfg.pop("final_year", False)
    if "estimated_payments_made" in cfg:
        raise refuse("Form 1041-T", "1", "The estimated tax payments come from Schedule G line 10.",
                     "Remove estimated_payments_made from form1041t.")
    page1 = dict(q["page1"])
    if page1.get("entity_type") == "decedent_estate" and final_year is not True:
        raise refuse("Form 1041-T", "1", "A decedent's estate may elect only for its final tax year.",
                     "Set form1041t final_year for a final return, or remove form1041t.")
    g = dict(q.get("schedule_g") or {})
    part2 = dict(g.get("part2") or {})
    if money(str(part2.get("11") or "0")) != 0:
        raise refuse("Schedule G (Form 1041)", "11",
                     "Line 11 comes from q['form1041t']; don't also enter it.",
                     "Remove Schedule G Part II line 11.")
    out = allocation_1041t(estimated_payments_made=part2.get("10") or "0", **cfg)
    part2["11"] = str(out["4"])
    g["part2"] = part2
    sb = page1.get("schedule_b")
    if not isinstance(sb, dict):
        raise refuse("Form 1041-T", "1", "The allocation belongs on Schedule B line 10.",
                     "Add page1['schedule_b'].")
    sb = dict(sb)
    sb["other_distributions"] = str(_amt("Schedule B line 10", sb.get("other_distributions")) + out["4"])
    page1["schedule_b"] = sb
    new = dict(q, page1=page1, schedule_g=g)
    del new["form1041t"]
    if q.get("k1") is not None:
        rows = out["2"] + out["additional_sheet"]
        shares = {}
        for r in rows:
            if r["name"] in shares:
                raise refuse("Form 1041-T", "2(c)", "A beneficiary is listed twice.",
                             "Combine the beneficiary's allocation into one line.")
            shares[r["name"]] = r["d"]
        beneficiaries = [dict(b) for b in q["k1"]["beneficiaries"]]
        missing = sorted(set(shares) - {b.get("name") for b in beneficiaries})
        if missing:
            raise refuse("Form 1041-T", "2(c)", f"{missing[0]!r} has no Schedule K-1.",
                         "Use the same names on Form 1041-T and the K-1 beneficiaries.")
        for b in beneficiaries:
            share = shares.get(b.get("name"), ZERO)
            given = b.get("estimated_tax_credit")
            if given is not None and _amt("box 13 code A", given) != share:
                raise refuse("Schedule K-1 (Form 1041)", "box 13 code A",
                             f"Beneficiary {b.get('name')!r} box 13 code A differs from Form 1041-T.",
                             "Remove estimated_tax_credit; Form 1041-T sets it.")
            b["estimated_tax_credit"] = str(share)
            b["other_amounts"] = str(_amt("other amounts", b.get("other_amounts")) + share)
        new["k1"] = dict(q["k1"], beneficiaries=beneficiaries)
    return new, out


def build(q):
    """Compute the return set from one dict of entries.

    q["page1"]: compute_page1 keyword arguments (schedule_b support included); leave out
        schedule_d and keep other_schedule_g_taxes zero (Schedule G line 8 goes in
        q["schedule_g"]["part1"]).
    q["schedule_a"]: optional schedule_a keyword arguments; page 1 line 13 is computed from
        Schedule A line 7. Don't also enter page1["charitable"].
    q["schedule_b_from_schedule_a"]: optional dict used only with q["schedule_a"] to derive
        Schedule B support from the Schedule A result before page 1 is computed. Needs
        page1["schedule_b"]. Keys:
        - "line2": {"tax_exempt_interest_received", optional "section_212_allocable",
          "interest_expense_allocable"} -> Schedule B line 2 (schedule_b.tax_exempt_interest).
        - "line4": {optional "section_1202_allocable"} -> Schedule B line 4
          (schedule_b.schedule_a_line4) from Schedule A line 4 less the allocable exclusion.
        - "line5": {"instrument_amount"} or {"charity_gain_in_accounting_income",
          "dni_income_items"}, each with optional "section_1202_allocable" -> Schedule B line 5
          (schedule_b.schedule_a_line5). Give one of the two line 5 paths, not both.
        A target field must be absent or zero in page1["schedule_b"]; giving a direct amount
        and a worksheet-derived amount is refused. The caller's nested dict is not changed.
    q["schedule_d"]: optional schedule_d keyword arguments.
    q["schedule_i"]: optional {"part_i": {...}, "part_ii": {...}, "schedule_i": {...},
        "capital_gain_rates": dict or "from_part_v"}. Required when the return has
        Schedule I figures; Schedule G line 1c is never entered by hand.
    q["schedule_g"]: {"part1": {...}, "part2": {...}} without lines 1a and 1c.
    q["form8960"]: optional niit_trust keyword arguments.
    q["form8960_esbt"]: optional niit_esbt keyword arguments for an ESBT (give at most
        one of form8960 and form8960_esbt).
    q["k1"]: optional {"classes": {...}, "beneficiaries": [...]} (or, when income required currently is more
        than DNI and the trust has a charitable deduction, "classes_before_charity" and "trust_income" in place of
        "classes", with q["schedule_a"]: form1041_k1.tier1_with_charity) plus at most one of
        "coded_boxes" (totals, by_beneficiary, reviewed, box9_activity_statement; see
        form1041_k1_coded_boxes.coded_boxes) and "direct_boxes" (box 9, 10 and 11 inputs plus
        optional coded box inputs; see form1041_k1_direct_boxes.direct_boxes). The coded
        allocations are attached to each returned K-1 under "coded"; direct boxes add boxes
        9, 10 and 11. Box 13 code A is tied to Schedule G line 11.
    q["page1_24_30"]: optional line25a, line25b, penalty, credited_to_next_year.
    q["form1041t"]: optional Form 1041-T allocation keyword arguments (allocated_total,
        beneficiaries, reviewed) plus final_year for a decedent's estate. Sets Schedule G line 11,
        adds line 1 to Schedule B line 10 and each share to that K-1's other amounts and box 13A, so
        enter other_distributions, other_amounts and line 11 without the allocation.
    q["form172"]: optional {"pre_2018_nol", "post_2017_nol"}, the NOL carryforwards to 2025. When
        given, page 1 line 15b is computed (i172 2025 80% limit; the base is line 17 before 15b less
        lines 18, 19 and 21) and page1 must not carry nol_deduction (refused). Farming and insurance
        carrybacks are refused. The result is returned as "form172" with the carryovers.
    q["form172_part1"]: optional business and nonbusiness amounts for Form 172 Part I lines 2, 3,
        6, 7, 11, 12 and 17 (see _current_year_nol). The result's "current_year_nol" holds
        Part I lines 1-24 and "nol", this year's loss to carry to 2026; when page 1 line 23 is a
        loss and these amounts aren't given, "current_year_nol_needs_form172_part1" is True.
    """
    extra = set(q) - KNOWN
    if extra:
        raise refuse("Form 1041", "inputs", f"Unknown Form 1041 return inputs: {sorted(extra)}.",
                     "Use only page1, schedule_a, schedule_b_from_schedule_a, schedule_d, schedule_i, "
                     "schedule_g, form8960, form8960_esbt, k1, page1_24_30, form172, form172_part1 and form1041t.")
    t1041 = None
    if q.get("form1041t") is not None:
        q, t1041 = _apply_1041t(q)
    page1 = dict(q["page1"])
    if "schedule_d" in page1:
        raise refuse("Schedule D (Form 1041)", "schedule_d",
                     "Give Schedule D entries as q['schedule_d']; it's computed here.",
                     "Move the Schedule D inputs out of page1 into q['schedule_d'].")
    if _amt("other_schedule_g_taxes", page1.get("other_schedule_g_taxes", "0")) != 0:
        raise refuse("Schedule G (Form 1041)", "8",
                     "Enter Schedule G line 8 in q['schedule_g']['part1'].",
                     "Move the other Schedule G taxes to q['schedule_g']['part1'] line 8.")
    page1["other_schedule_g_taxes"] = "0.00"
    sa = None
    if q.get("schedule_a") is not None:
        if _amt("page1 charitable", page1.get("charitable", "0")) != 0:
            raise refuse("Form 1041", "13",
                         "Give page 1 line 13 as q['schedule_a']; don't also enter charitable.",
                         "Remove page1 charitable; Schedule A line 7 sets page 1 line 13.")
        sa = schedule_a(**q["schedule_a"])
        page1["charitable"] = str(sa["7"])
    sb_support = None
    if q.get("schedule_b_from_schedule_a") is not None:
        if sa is None:
            raise refuse("Schedule B (Form 1041)", "schedule_b_from_schedule_a",
                         "schedule_b_from_schedule_a needs q['schedule_a']; refused.",
                         "Add q['schedule_a'] before deriving Schedule B support from Schedule A.")
        page1, sb_support = _schedule_b_support(page1, sa, q["schedule_b_from_schedule_a"])
    sd = None
    if q.get("schedule_d") is not None:
        sd = schedule_d(**q["schedule_d"])
        page1["schedule_d"] = sd
    nol172 = None
    if q.get("form172") is not None:
        if "nol_deduction" in page1:
            raise refuse("Form 1041", "15b",
                         "Line 15b is computed from q['form172']; a hand-entered line 15b is refused.",
                         "Remove page1 nol_deduction and give the carryforwards as q['form172'].")
        p, nol172 = _page1_with_form172(page1, _form172_inputs(q["form172"]))
    else:
        p = compute_page1(**page1)

    g_in = q.get("schedule_g") or {}
    part1 = dict(g_in.get("part1") or {})
    part2 = dict(g_in.get("part2") or {})
    for line in ("1a", "1c"):
        if line in part1:
            raise refuse("Schedule G (Form 1041)", line,
                         f"Schedule G line {line} is computed; don't enter it.",
                         "Remove the entered amount; it comes from page 1 line 24 or Schedule I line 54.")
    part1["1a"] = p["24"]

    si = None
    if q.get("schedule_i") is not None:
        qi = dict(q["schedule_i"])
        bad = set(qi) - {"part_i", "part_ii", "schedule_i", "capital_gain_rates"}
        if bad:
            raise refuse("Schedule I (Form 1041)", "inputs", f"Unknown Schedule I inputs: {sorted(bad)}.",
                         "Use only part_i, part_ii, schedule_i and capital_gain_rates.")
        pi_kw = dict(qi.get("part_i") or {})
        if "line1" in pi_kw:
            raise refuse("Schedule I (Form 1041)", "1",
                         "Schedule I line 1 is page 1 line 17; don't enter it.",
                         "Remove Schedule I Part I line 1; it is carried from page 1 line 17.")
        pi = part_i(line1=p["17"], **pi_kw)
        pii_kw = dict(qi.get("part_ii") or {})
        for key in ("page1_line4", "schedule_d_19_col1", "required_current", "other_amounts"):
            if key in pii_kw:
                raise refuse("Schedule I (Form 1041)", f"Part II {key}",
                             f"Schedule I Part II {key} is carried from the return; "
                             "don't enter it.",
                             f"Remove Part II {key}; it is carried from the return and Schedule D.")
        sb_in = page1.get("schedule_b")
        pii = part_ii(part_i_result=pi, page1_line4=page1["capital_gain"],
                      schedule_d_19_col1=sd["part3"]["19"]["1"] if sd else "0.00",
                      required_current=(sb_in or {}).get("required_current", "0.00"),
                      other_amounts=(sb_in or {}).get("other_distributions", "0.00"),
                      **pii_kw)
        rates = qi.get("capital_gain_rates")
        method = p.get("schedule_g_1a_method")
        gain_rates_apply = (method not in (None, "tax rate schedule")
                            or _amt("line 2b(2)", page1["qualified_dividends_estate"]) > 0
                            or _amt("line 4", page1["capital_gain"]) > 0)
        if rates == "from_part_v":
            if p.get("schedule_d_part_v") is None:
                raise refuse("Schedule I (Form 1041)", "capital_gain_rates",
                             "capital_gain_rates 'from_part_v' needs Schedule D Part V.",
                             "Add Schedule D Part V inputs or give the Schedule I Part IV rates.")
            rates = part_iv_inputs_from_part_v(p["schedule_d_part_v"])
        elif gain_rates_apply and rates is None:
            raise refuse("Schedule I (Form 1041)", "Part IV",
                         "Schedule I Part IV inputs are required when the trust has "
                         "qualified dividends or capital gain taxed at lower rates; "
                         "refused.",
                         "Give capital_gain_rates, or 'from_part_v' with Schedule D Part V inputs.")
        si_kw = dict(qi.get("schedule_i") or {})
        for key in ("schedule_g_1a", "schedule_g_2a", "estate_tax_deduction"):
            if key in si_kw:
                raise refuse("Schedule I (Form 1041)", key,
                             f"Schedule I {key} is carried from the return; don't enter it.",
                             f"Remove Schedule I {key}; it is carried from page 1 and Schedule G.")
        si = schedule_i(part_i_result=pi, part_ii_result=pii,
                        estate_tax_deduction=page1["estate_tax_deduction"],
                        schedule_g_1a=p["24"], schedule_g_2a=part1.get("2a", "0.00"),
                        capital_gain_rates=rates, **si_kw)
        si = {"part_i": pi, "part_ii": pii, **si}
        part1["1c"] = si["54"]
    else:
        part1["1c"] = "0.00"

    g = schedule_g(part1=part1, part2=part2, form8960=q.get("form8960"),
                   form8960_esbt=q.get("form8960_esbt"))
    lines = page1_lines_24_30(schedule_g_result=g, **(q.get("page1_24_30") or {}))

    k1 = None
    if q.get("k1") is not None:
        if p["schedule_b"] is None:
            raise refuse("Schedule K-1 (Form 1041)", "Schedule B",
                         "Schedules K-1 need Schedule B; refused.",
                         "Add page1['schedule_b'] so the K-1 shares can be computed.")
        k_in = q["k1"]
        extra_k1 = set(k_in) - {"classes", "beneficiaries", "coded_boxes", "direct_boxes",
                                "classes_before_charity", "trust_income"}
        if extra_k1:
            raise refuse("Schedule K-1 (Form 1041)", "k1 inputs",
                         f"Unknown Form 1041 K-1 inputs: {sorted(extra_k1)}.",
                         "Use only classes, beneficiaries, coded_boxes, direct_boxes, "
                         "classes_before_charity and trust_income.")
        tier1_charity = "classes_before_charity" in k_in or "trust_income" in k_in
        if tier1_charity and (set(k_in) & {"classes"} or not {"classes_before_charity", "trust_income"} <= set(k_in)
                              or sa is None):
            raise refuse("Schedule K-1 (Form 1041)", "classes_before_charity",
                         "Tier 1 above DNI with a charitable deduction takes classes_before_charity and "
                         "trust_income (not classes) and needs q['schedule_a']; refused.",
                         "Give classes_before_charity, trust_income and Schedule A, and leave out classes.")
        coded_cfg = k_in.get("coded_boxes")
        direct_cfg = k_in.get("direct_boxes")
        if coded_cfg is not None and direct_cfg is not None:
            raise refuse("Schedule K-1 (Form 1041)", "coded_boxes/direct_boxes",
                         "Give either k1.coded_boxes or k1.direct_boxes, not both; refused.",
                         "Keep one K-1 box source: coded_boxes or direct_boxes.")
        beneficiaries = [dict(b) for b in k_in["beneficiaries"]]
        names = [b.get("name") for b in beneficiaries]
        if (coded_cfg is not None or direct_cfg is not None) and (
                any(not isinstance(n, str) or not n for n in names) or len(set(names)) != len(names)):
            raise refuse("Schedule K-1 (Form 1041)", "beneficiaries",
                         "Coded or direct K-1 boxes need one unique non-empty name per beneficiary.",
                         "Give every K-1 beneficiary a unique non-empty name.")
        k1_coded = k1_direct = None
        if coded_cfg is not None:
            if not isinstance(coded_cfg, dict) or set(coded_cfg) - {
                    "totals", "by_beneficiary", "reviewed", "box9_activity_statement"}:
                raise refuse("Schedule K-1 (Form 1041)", "coded_boxes",
                             "k1.coded_boxes must have totals, by_beneficiary, reviewed and "
                             "optional box9_activity_statement only.",
                             "Use totals, by_beneficiary, reviewed and box9_activity_statement only.")
            cfg = dict(coded_cfg)
            cfg.setdefault("reviewed", False)
            k1_coded = coded_boxes(**cfg)
            if set(k1_coded) != set(names):
                raise refuse("Schedule K-1 (Form 1041)", "coded_boxes",
                             "Coded K-1 boxes must list the same beneficiaries as the K-1s.",
                             "Use the same beneficiary names in k1.beneficiaries and coded_boxes.")
        if direct_cfg is not None:
            allowed = {"box9_total", "box9_by_beneficiary", "box10_total", "box10_by_beneficiary",
                       "final_year", "box11_totals", "box11_by_beneficiary", "reviewed",
                       "coded_totals", "coded_by_beneficiary", "box9_activity_statement"}
            if not isinstance(direct_cfg, dict) or set(direct_cfg) - allowed:
                raise refuse("Schedule K-1 (Form 1041)", "direct_boxes",
                             "k1.direct_boxes has an unknown input key.",
                             "Use only the documented direct box, coded and reviewed keys.")
            cfg = dict(direct_cfg)
            cfg.setdefault("reviewed", False)
            k1_direct = direct_boxes(**cfg)
            if set(k1_direct) != set(names):
                raise refuse("Schedule K-1 (Form 1041)", "direct_boxes",
                             "Direct K-1 boxes must list the same beneficiaries as the K-1s.",
                             "Use the same beneficiary names in k1.beneficiaries and direct_boxes.")
        if k1_coded is not None or k1_direct is not None:
            for b in beneficiaries:
                bname = b["name"]
                boxes = (k1_direct[bname].get("coded", {}) if k1_direct is not None
                         else k1_coded[bname])
                code13a = boxes.get("13", {}).get("A")
                if code13a is None:
                    continue
                existing = b.get("estimated_tax_credit")
                if existing is not None and _amt(f"{b['name']} box 13 code A", existing) != code13a:
                    raise refuse("Schedule K-1 (Form 1041)", "box 13 code A",
                                 f"Beneficiary {b['name']!r} box 13 code A differs from the "
                                 "estimated tax credit; refused.",
                                 "Make the beneficiary estimated tax credit equal box 13 code A.")
                b["estimated_tax_credit"] = str(code13a)
        tier1 = sum((_amt("required_current", b.get("required_current", "0"))
                     for b in beneficiaries), ZERO)
        if tier1 != _amt("Schedule B line 9", page1["schedule_b"]["required_current"]):
            raise refuse("Schedule K-1 (Form 1041)", "box 5",
                         "K-1 income required to be distributed currently must add up to "
                         "Schedule B line 9; refused.",
                         "Make the beneficiaries' required_current amounts add up to Schedule B line 9.")
        if tier1_charity:
            # Section 662(a)(1) and 26 CFR 1.662(a)-2(b), 1.662(b)-2: tier 1 is limited by DNI figured without the
            # charitable deduction (the amounts paid or set aside, Schedule A lines 1 and 4), so the K-1 taxable
            # total can be more than the distribution deduction (Schedule B line 15, limited by DNI, 1.661(a)-2(a)).
            if _amt("Schedule G line 11", g["11"]) or any(b.get("estimated_tax_credit") for b in beneficiaries):
                raise refuse("Schedule K-1 (Form 1041)", "box 13 code A",
                             "Box 13 code A with tier 1 above DNI and a charitable deduction isn't built; refused.",
                             "Leave Form 1041-T out of this return or enter the K-1s by hand.")
            total_dist = sum((_amt("distribution", b.get(k, "0")) for b in beneficiaries
                              for k in ("required_current", "other_amounts")), ZERO)
            if total_dist != p["schedule_b"]["11"]:
                raise refuse("Schedule K-1 (Form 1041)", "beneficiaries",
                             "Beneficiary distributions must add up to Schedule B line 11.",
                             "Make the distributions add up to Schedule B line 11.")
            try:
                k1 = tier1_with_charity(classes_before_charity=k_in["classes_before_charity"],
                                        charitable_deduction=str(sa["1"] + sa["4"]),
                                        trust_income=k_in["trust_income"], beneficiaries=beneficiaries,
                                        dni_line7=str(p["schedule_b"]["7"]))
            except ValueError as exc:
                raise refuse("Schedule K-1 (Form 1041)", "tier 1 with charity", str(exc),
                             "Check the classes before the charitable deduction and the trust income.") from None
            if sum((_amt("required_current", b.get("required_current", "0")) for b in beneficiaries),
                   ZERO) <= p["schedule_b"]["7"]:
                raise refuse("Schedule K-1 (Form 1041)", "classes_before_charity",
                             "Income required currently isn't more than DNI; use classes instead.",
                             "Give classes (the usual K-1 path).")
            k1["distribution_deduction_line15"] = p["schedule_b"]["15"]
        else:
            k1 = beneficiary_shares(schedule_b_result=p["schedule_b"], classes=k_in["classes"],
                                    beneficiaries=beneficiaries,
                                    schedule_g_line11=g["11"])
        box2b = sum((k["2b"] for k in k1["k1"]), ZERO)
        if box2b != _amt("line 2b(1)", page1["qualified_dividends_beneficiaries"]):
            raise refuse("Schedule K-1 (Form 1041)", "box 2b",
                         f"K-1 box 2b adds up to {box2b}, but page 1 line 2b(1) "
                         "(qualified dividends allocable to beneficiaries) differs; refused.",
                         "Make K-1 box 2b equal page 1 line 2b(1).")
        if k1_coded is not None or k1_direct is not None:
            for k in k1["k1"]:
                if k1_coded is not None:
                    k["coded"] = k1_coded[k["name"]]
                else:
                    d = k1_direct[k["name"]]
                    k["9"], k["10"], k["11"] = d["9"], d["10"], d["11"]
                    if "coded" in d:
                        k["coded"] = d["coded"]
    current_nol = _current_year_nol(q.get("form172_part1"), page1, p, sd)
    return {"page1": {**p, **lines}, "schedule_a": sa, "schedule_d": sd, "schedule_i": si,
            "schedule_g": g, "k1": k1, "schedule_b_from_schedule_a": sb_support,
            "form172": nol172, "form1041t": t1041, **current_nol}


FORM172_PART1_KEYS = {"nonbusiness_capital_losses", "nonbusiness_capital_gains",
                      "nonbusiness_deductions", "nonbusiness_income", "business_capital_losses",
                      "business_capital_gains", "section_1202_exclusion"}


def _current_year_nol(entries, page1, p, sd):
    """Form 172 Part I for this return's own loss (i1041 2025 Line 23, NOL; f172 Part I).

    Line 1 is page 1 line 23 before the minimum taxable income floor plus lines 13, 18 and 21;
    line 16 is the Schedule D (Form 1041) line 19 column (3) net loss; line 23 is this year's
    line 15b. The business and nonbusiness split (lines 2, 3, 6, 7, 11, 12) and the section 1202
    exclusion (line 17) are entered in q["form172_part1"], because only the preparer knows
    which items are connected with a trade or business. When line 23 is a loss and the split
    isn't given, the result says so instead of guessing.
    """
    loss = p["23_before_floor"] < 0
    if entries is None:
        return {"current_year_nol": None, "current_year_nol_needs_form172_part1": loss}
    extra = set(entries) - FORM172_PART1_KEYS
    if extra:
        raise refuse("Form 172", "inputs", f"Unknown Form 172 Part I inputs: {sorted(extra)}.",
                     "Give only the business and nonbusiness amounts and the section 1202 "
                     "exclusion; the other lines come from the return.")
    if sd is not None:
        net = sd["part3"]["19"]["3"]
        sd_loss = -net if net < 0 else ZERO
    else:
        if _amt("line 4", page1.get("capital_gain", "0")) < 0:
            raise refuse("Form 172", "16",
                         "Page 1 line 4 is a loss but Schedule D isn't given, so Form 172 line 16 "
                         "can't be figured; refused.",
                         "Give q['schedule_d'] so the net capital loss comes from Schedule D.")
        sd_loss = ZERO
    part1 = form172_part1_estate_trust(
        taxable_income=p["23_before_floor"],
        charitable_deduction=_amt("page 1 line 13", page1.get("charitable", "0")),
        income_distribution_deduction=p["18"], exemption=p["21"],
        schedule_d_net_loss=sd_loss, nol_from_other_years=p.get("15b", _amt("page 1 line 15b", page1.get("nol_deduction", "0"))),
        **{k: entries[k] for k in FORM172_PART1_KEYS if k in entries})
    return {"current_year_nol": part1, "current_year_nol_needs_form172_part1": False}
