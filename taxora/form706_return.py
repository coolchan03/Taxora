"""Form 706 (Rev. 8-2025) return assembly: Part V, Part II lines 1-23a from the built schedules.

Sources (pinned): f706--2025.pdf (Part II, Part V), i706--2025.pdf. Parts are computed by the
already-reviewed modules:
  - gross estate Schedules A-I: ``form706_gross_estate.schedules``;
  - deduction schedules J, K, L and O: ``form706_schedules``;
  - marital deduction: ``form706_schedule_m`` (optional; None means none);
  - conservation easement: ``form706_schedule_u`` (optional; None means none);
  - GST tax: ``form706_schedule_r`` (optional; None means none);
  - credit for tax on prior transfers: ``form706_schedule_q`` (optional; None means none);
  - Part V recapitulation: ``form706_part5_part6.part5``;
  - Part II lines 1-12: ``form706_tax.estate_tax``; lines 13-23a: ``form706_part2_credits``.

Part V item mapping (f706--2025.pdf p. 4): items 1-9 from Schedules A-I; 10 entered; 11 = 1-10;
12 = Schedule U line 20; 13 = 11 - 12 (Part II line 1); 14 = Schedule J line 12; 15 = Schedule K
line 6; 16 = Schedule K line 10; 17 = 14 + 15 + 16; 18 entered (allowable amount of item 17);
19 = Schedule L line 4; 20 = Schedule L line 8; 21 = Schedule M line 14; 22 = Schedule O line 8;
23 entered; 24 = 18 + 19 + 20 + 21 + 22 + 23 (Part II line 2).

Part VI (optional ``part6``, f706 Rev. 8-2025 Part VI and i706 Rev. 9-2025 Sections C and D):
  Section D: column G = D - E for each predeceased spouse (dates of death after December 31, 2010;
  no DSUE without a portability election); line 3 = the column E amounts of the other predeceased
  spouses; line 4 = line 3 + the last deceased spouse's column D, which is Part II line 9b.
  Section C, for a decedent with a surviving spouse who doesn't opt out: line 1 = Part II line 9d,
  line 2 = the cumulative lifetime gifts on which gift tax was paid or payable (entered, from the
  Line 7 Worksheet Part B line 6), line 4 = Part II line 10, line 7 = Part II line 5, line 9 = Part
  II line 9a; line 10 is the DSUE amount portable to the surviving spouse. With a QDOT on Schedule
  M the amount is preliminary (i706 Part VI, Section B).

Not built and kept as explicit reviewed entries: Schedule P line 13 credit for foreign death
taxes (the 2025 Schedule P PDF is not in the pinned references), Part II line 15/16 credits,
line 21 prior payments, Part V item 10/18/23 estimates,
and item-level descriptions. Alternate valuation uses the alternate column of the gross estate
when the election is made.

Refused (ValueError): tax year other than 2025; unreviewed inputs; missing required gross estate,
deduction schedule, Part V or Part II entries; any refusal from a schedule or Part II module.
"""
import datetime
from decimal import ROUND_HALF_UP, Decimal

from taxora.form706_gross_estate import schedules
from taxora.form706_part2_credits import part2_credits
from taxora.form706_part5_part6 import dsue_portable, part5
from taxora.form706_prior_gifts import prior_gifts as prior_gifts_calc
from taxora.form706_schedule_m import schedule_m as schedule_m_calc
from taxora.form706_schedule_q import schedule_q as schedule_q_calc
from taxora.form706_schedule_r import schedule_r as schedule_r_calc
from taxora.form706_schedule_u import schedule_u as schedule_u_calc
from taxora.form706_schedules import schedule_j, schedule_k, schedule_l, schedule_o
from taxora.form706_tax import BASIC_EXCLUSION_2025, estate_tax
from taxora.money import CENT, money

ZERO = Decimal("0.00")
FORM = "Form 706"
SCHEMA = "taxora/form706-return/2025/1"
PART2_KEYS = ("state_death_tax_deduction", "adjusted_taxable_gifts", "gift_tax_payable",
              "adjustment_to_credit", "line13_foreign_credit", "line15", "line16", "line21")
PART5_KEYS = ("item10", "item18", "item23")
DEDUCTION_KEYS = ("j", "k", "l", "o")
# i706 (Rev. 9-2025) table of basic exclusion amounts by year of death, 2011-2025.
BASIC_EXCLUSION_BY_YEAR = {y: Decimal(v) for y, v in (
    (2011, "5000000"), (2012, "5120000"), (2013, "5250000"), (2014, "5340000"), (2015, "5430000"),
    (2016, "5450000"), (2017, "5490000"), (2018, "11180000"), (2019, "11400000"), (2020, "11580000"),
    (2021, "11700000"), (2022, "12060000"), (2023, "12920000"), (2024, "13610000"), (2025, "13990000"))}


def _amount(label, value):
    if value is None:
        raise ValueError(f"Missing Form 706 {label}; enter 0 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < 0:
        raise ValueError(f"Form 706 {label} can't be negative.")
    return amount


def _need(mapping, keys, label):
    if type(mapping) is not dict:
        raise ValueError(f"Form 706 {label} must be a dictionary.")
    missing = [k for k in keys if k not in mapping]
    if missing:
        raise ValueError(f"Form 706 {label} is missing: {', '.join(missing)}.")


def build_form706(*, gross_estate, deductions, part5_items, part2, reviewed,
                  exclusions=None, schedule_m=None, schedule_u=None, schedule_r=None,
                  schedule_q=None, part6=None, prior_gifts=None, date_of_death_comparison=None,
                  tax_year=2025):
    """Assemble one reviewed 2025 Form 706 from its reviewed parts.

    ``part2``: required entries state_death_tax_deduction, adjusted_taxable_gifts,
    gift_tax_payable, adjustment_to_credit, line13_foreign_credit, line15, line16 and line21.
    ``exclusions``: optional basic_exclusion, dsue and restored (default 13,990,000 and zeros).
    ``part5_items``: required item10, item18 and item23 entries.
    ``prior_gifts``: optional ``form706_prior_gifts.prior_gifts`` inputs (Worksheet TG and the Line
    4 and Line 7 Worksheets); Part II lines 4 and 7 and Part VI Section C line 2 then come from it,
    and part2 adjusted_taxable_gifts and gift_tax_payable (and part6 lifetime_gifts) are left None.
    ``date_of_death_comparison``: with alternate valuation elected, the inputs that change when the
    estate is valued at the date of death instead (any of deductions, part5_items, part2, schedule_m,
    schedule_u, schedule_q, schedule_r; the rest are reused). The election is allowed only when it
    decreases both the gross estate and the sum of the estate and GST taxes (section 2032(c); Part
    II line 20, net estate tax plus GST tax); the return is figured both ways and refused otherwise.
    ``part6``: optional {"surviving_spouse": bool, "opt_out": bool, "lifetime_gifts": amount
    (Section C line 2), "section_d": None or {"last": spouse or None, "others": [spouse, ...]}},
    a spouse being {"date_of_death", "portability": bool, "received" (column D),
    "applied_to_gifts" (column E)}, and "decedent_date_of_death" (a 2025 date) when section_d is
    given, since each predeceased spouse died before the decedent. Column D can't be more than the
    basic exclusion amount for the year that spouse died (i706 Rev. 9-2025, Table of basic
    exclusion amounts). Part II line 9b then comes from Section D (``exclusions``
    dsue is refused); without part6 line 9b is 0.
    """
    if type(tax_year) is not int or tax_year != 2025:
        raise ValueError("Form 706 return assembly is built for tax year 2025 only.")
    if reviewed is not True:
        raise ValueError("Form 706 return assembly requires an explicitly reviewed input set.")
    _need(gross_estate, ("elected", "items"), "gross estate")
    _need(deductions, DEDUCTION_KEYS, "deductions")
    _need(part5_items, PART5_KEYS, "Part V entries")
    _need(part2, PART2_KEYS, "Part II entries")
    exclusions = {} if exclusions is None else exclusions
    if type(exclusions) is not dict:
        raise ValueError("Form 706 exclusions must be a dictionary.")
    if "dsue" in exclusions:
        raise ValueError("Form 706 Part II line 9b is Part VI Section D line 4; give the predeceased spouses "
                         "in part6 section_d instead of entering it.")
    section_d = _section_d(part6)
    original_part2 = part2
    gifts = None
    if prior_gifts is not None:
        if type(prior_gifts) is not dict or not {"pre_1977", "periods"} <= set(prior_gifts) \
                or set(prior_gifts) - {"pre_1977", "periods", "specific_exemption_1976"}:
            raise ValueError("Form 706 prior_gifts takes pre_1977, periods and specific_exemption_1976 (the "
                             "worksheet inputs, without their own reviewed flag).")
        gifts = prior_gifts_calc(**prior_gifts, reviewed=True)
        if part2["adjusted_taxable_gifts"] is not None or part2["gift_tax_payable"] is not None:
            raise ValueError("Form 706 Part II lines 4 and 7 come from the prior gift worksheets; leave "
                             "adjusted_taxable_gifts and gift_tax_payable None.")
        if part6 is not None and part6["lifetime_gifts"] is not None:
            raise ValueError("Form 706 Part VI Section C line 2 comes from the Line 7 Worksheet Part B line 6; "
                             "leave lifetime_gifts None.")
        part2 = dict(part2, adjusted_taxable_gifts=str(gifts["part2_line4"]),
                     gift_tax_payable=str(gifts["part2_line7"]))

    gross = schedules(reviewed=True, **gross_estate)
    if date_of_death_comparison is not None and not gross_estate["elected"]:
        raise ValueError("Form 706 date_of_death_comparison is only for an estate electing alternate valuation.")
    comparison = None
    if gross_estate["elected"]:
        overrides = date_of_death_comparison or {}
        allowed = {"deductions", "part5_items", "part2", "schedule_m", "schedule_u", "schedule_q", "schedule_r"}
        if type(overrides) is not dict or set(overrides) - allowed:
            raise ValueError(f"Form 706 date_of_death_comparison takes {', '.join(sorted(allowed))}.")
        dod_gross = {k: v for k, v in gross_estate.items()
                     if k not in ("gift_tax_3yr_alt", "joint_spouse_alt", "joint_spouse_w_alt")}
        dod_gross["elected"] = False
        dod_gross["items"] = {s: {"dod": v["dod"]} for s, v in gross_estate["items"].items()}
        base = dict(deductions=deductions, part5_items=part5_items, part2=original_part2, schedule_m=schedule_m,
                    schedule_u=schedule_u, schedule_q=schedule_q, schedule_r=schedule_r)
        base.update(overrides)
        comparison = build_form706(gross_estate=dod_gross, reviewed=True, exclusions=exclusions,
                                   part6=part6, prior_gifts=prior_gifts, **base)
    j = schedule_j(**deductions["j"])
    k = schedule_k(**deductions["k"])
    l = schedule_l(**deductions["l"])
    o = schedule_o(**deductions["o"])
    m = schedule_m_calc(**schedule_m, reviewed=True) if schedule_m is not None else None
    u = schedule_u_calc(**schedule_u, reviewed=True) if schedule_u is not None else None
    r = schedule_r_calc(**schedule_r, reviewed=True) if schedule_r is not None else None
    q = schedule_q_calc(**schedule_q, reviewed=True) if schedule_q is not None else None

    column = "alternate" if gross_estate["elected"] else "date_of_death"
    p5_input = {str(i): str(gross["part5_items_1_to_9"][i][column]) for i in range(1, 10)}
    p5_input.update({
        "10": str(_amount("Part V item 10", part5_items["item10"])),
        "12": str(u["part5_item_12"]) if u is not None else "0",
        "14": str(j["12"]), "15": str(k["6"]), "16": str(k["10"]),
        "18": str(_amount("Part V item 18", part5_items["item18"])),
        "19": str(l["4"]), "20": str(l["8"]),
        "21": str(m["14"]) if m is not None else "0",
        "22": str(o["8"]),
        "23": str(_amount("Part V item 23", part5_items["item23"])),
    })
    p5 = part5(p5_input)

    tax = estate_tax({
        "1": str(p5["13"]), "2": str(p5["24"]),
        "3b": str(_amount("Part II line 3b", part2["state_death_tax_deduction"])),
        "4": str(_amount("Part II line 4", part2["adjusted_taxable_gifts"])),
        "7": str(_amount("Part II line 7", part2["gift_tax_payable"])),
        "9a": str(_amount("Part II line 9a", exclusions.get("basic_exclusion",
                                                            str(BASIC_EXCLUSION_2025)))),
        "9b": str(section_d["4"] if section_d else ZERO),
        "9c": str(_amount("Part II line 9c", exclusions.get("restored", "0"))),
        "10": str(_amount("Part II line 10", part2["adjustment_to_credit"])),
    })
    line13 = _amount("Part II line 13", part2["line13_foreign_credit"])
    line14 = q["line6_to_part2_line14"] if q is not None else ZERO
    line19 = r["form706_part2_line19"] if r is not None else ZERO
    credits = part2_credits(
        line12=tax["12"], line13=str(line13), line14=str(line14),
        line15=str(_amount("Part II line 15", part2["line15"])),
        line16=str(_amount("Part II line 16", part2["line16"])),
        line19=str(line19), line21=str(_amount("Part II line 21", part2["line21"])),
        reviewed=True)

    line1 = p5["13"]
    line2 = p5["24"]
    line3a = line1 - line2
    # The tax module carries extra decimal places; Form 706 amounts are whole cents.
    line12 = tax["12"].quantize(CENT, rounding=ROUND_HALF_UP)
    line3b = _amount("Part II line 3b", part2["state_death_tax_deduction"])
    l9a = _amount("Part II line 9a", exclusions.get("basic_exclusion", str(BASIC_EXCLUSION_2025)))
    l9b = section_d["4"] if section_d else ZERO
    l9c = _amount("Part II line 9c", exclusions.get("restored", "0"))
    lines = {
        "1": line1, "2": line2, "3a": line3a, "3b": line3b, "3c": tax["3c"],
        "4": _amount("Part II line 4", part2["adjusted_taxable_gifts"]),
        "5": tax["5"], "6": tax["6"],
        "7": _amount("Part II line 7", part2["gift_tax_payable"]), "8": tax["8"],
        "9a": l9a, "9b": l9b, "9c": l9c, "9d": tax["9d"], "9e": tax["9e"],
        "10": _amount("Part II line 10", part2["adjustment_to_credit"]), "11": tax["11"],
        "12": line12, "13": line13, "14": line14,
        "15": _amount("Part II line 15", part2["line15"]),
        "16": _amount("Part II line 16", part2["line16"]), "17": credits["17"],
        "18": credits["18"], "19": line19, "20": credits["20"],
        "21": _amount("Part II line 21", part2["line21"]), "22": credits["22"],
        "23a": credits["23a"],
    }
    section_c = None
    if part6 is not None and part6["surviving_spouse"] and not part6["opt_out"]:
        line2 = gifts["section_c_line2"] if gifts is not None else _amount("Part VI Section C line 2",
                                                                            part6["lifetime_gifts"])
        c = dsue_portable({"1": str(tax["9d"]), "2": str(line2),
                           "4": str(lines["10"]), "7": str(tax["5"]), "9": str(l9a)})
        section_c = {k: v.quantize(CENT, rounding=ROUND_HALF_UP) for k, v in c.items()}
        section_c["preliminary"] = bool(m is not None and m.get("qdot_total", ZERO) > 0)
    elif part6 is not None and part6["lifetime_gifts"] is not None and \
            _amount("Part VI Section C line 2", part6["lifetime_gifts"]) != ZERO:
        raise ValueError("Form 706 Part VI Section C line 2 is only for an estate electing portability.")
    part6_out = None if part6 is None else {"section_c": section_c, "section_d": section_d}
    alternate_test = None
    if comparison is not None:
        alternate_test = {"gross_estate_date_of_death": gross["date_of_death_total"],
                          "gross_estate_alternate": gross["alternate_total"],
                          "taxes_date_of_death": comparison["part2"]["20"], "taxes_alternate": lines["20"]}
        if not (gross["alternate_total"] < gross["date_of_death_total"]
                and lines["20"] < comparison["part2"]["20"]):
            raise ValueError("Form 706 alternate valuation can be elected only if it decreases both the gross estate "
                             f"({gross['date_of_death_total']} at date of death, {gross['alternate_total']} "
                             f"alternate) and the estate and GST taxes ({comparison['part2']['20']} at date of "
                             f"death, {lines['20']} alternate) (section 2032(c)).")
    return {"schema": SCHEMA, "form": FORM, "tax_year": 2025, "gross_estate": gross, "part6": part6_out,
            "prior_gifts": gifts, "alternate_valuation_test": alternate_test,
            "schedules": {"j": j, "k": k, "l": l, "o": o, "m": m, "u": u, "r": r, "q": q},
            "part5": p5, "part2": lines, "tax_due": lines["22"], "overpayment": lines["23a"]}


def _section_d(part6):
    """Part VI Section D (f706 Rev. 8-2025): column G = D - E; line 3 = column E of the other
    predeceased spouses; line 4 = line 3 + line 1 column D (Part II line 9b)."""
    if part6 is None:
        return None
    _need(part6, ("surviving_spouse", "opt_out", "lifetime_gifts", "section_d"), "part6")
    if set(part6) - {"surviving_spouse", "opt_out", "lifetime_gifts", "section_d", "decedent_date_of_death"}:
        raise ValueError("Form 706 part6 takes surviving_spouse, opt_out, lifetime_gifts, section_d and "
                         "decedent_date_of_death.")
    if type(part6["surviving_spouse"]) is not bool or type(part6["opt_out"]) is not bool:
        raise ValueError("Form 706 part6 surviving_spouse and opt_out must be true or false.")
    if part6["opt_out"] and not part6["surviving_spouse"]:
        raise ValueError("Form 706 Part VI: only the estate of a decedent with a surviving spouse opts out.")
    d = part6["section_d"]
    if d is None:
        return None
    _need(d, ("last", "others"), "Part VI Section D")
    try:
        decedent_died = datetime.date.fromisoformat(part6.get("decedent_date_of_death"))
    except (TypeError, ValueError):
        raise ValueError("Form 706 part6 decedent_date_of_death (YYYY-MM-DD) is needed with Section D.") from None
    if decedent_died.year != 2025:
        raise ValueError("Form 706 (Rev. 8-2025) assembly is for a decedent who died in 2025.")
    if type(d["others"]) is not list:
        raise ValueError("Form 706 Part VI Section D others must be a list.")

    def spouse(row, label):
        _need(row, ("date_of_death", "portability", "received", "applied_to_gifts"), label)
        try:
            died = datetime.date.fromisoformat(row["date_of_death"])
        except (TypeError, ValueError):
            raise ValueError(f"Form 706 {label} date_of_death must be YYYY-MM-DD.") from None
        if died <= datetime.date(2010, 12, 31):
            raise ValueError(f"Form 706 {label}: Section D lists spouses who died after December 31, 2010.")
        if died >= decedent_died:
            raise ValueError(f"Form 706 {label}: a predeceased spouse died before the decedent.")
        if type(row["portability"]) is not bool:
            raise ValueError(f"Form 706 {label} portability must be true or false.")
        received = _amount(f"{label} column D", row["received"])
        applied = _amount(f"{label} column E", row["applied_to_gifts"])
        if received and not row["portability"]:
            raise ValueError(f"Form 706 {label}: no DSUE amount is received without a portability election.")
        if received > BASIC_EXCLUSION_BY_YEAR[died.year]:
            raise ValueError(f"Form 706 {label}: the DSUE amount can't be more than the {died.year} basic "
                             f"exclusion amount ({BASIC_EXCLUSION_BY_YEAR[died.year]}).")
        if applied > received:
            raise ValueError(f"Form 706 {label}: column E can't be more than column D.")
        return {"date_of_death": died.isoformat(), "portability": row["portability"], "D": received,
                "E": applied, "G": received - applied}
    last = None if d["last"] is None else spouse(d["last"], "Part VI Section D line 1")
    others = [spouse(row, f"Part VI Section D line 2 row {i}") for i, row in enumerate(d["others"], 1)]
    if last is not None and any(o["date_of_death"] > last["date_of_death"] for o in others):
        raise ValueError("Form 706 Part VI Section D line 1 is the last deceased spouse; another listed spouse "
                         "died later.")
    line3 = sum((o["E"] for o in others), ZERO)
    line4 = line3 + (last["D"] if last else ZERO)
    return {"1": last, "2": others, "3": line3, "4": line4}
