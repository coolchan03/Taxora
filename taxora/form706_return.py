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

Not built and kept as explicit reviewed entries: Schedule P line 13 credit for foreign death
taxes (the 2025 Schedule P PDF is not in the pinned references), Part II line 15/16 credits,
line 21 prior payments, Part VI Section C/D portability amounts, Part V item 10/18/23 estimates,
and item-level descriptions. Alternate valuation uses the alternate column of the gross estate
when the election is made.

Refused (ValueError): tax year other than 2025; unreviewed inputs; missing required gross estate,
deduction schedule, Part V or Part II entries; any refusal from a schedule or Part II module.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora.form706_gross_estate import schedules
from taxora.form706_part2_credits import part2_credits
from taxora.form706_part5_part6 import part5
from taxora.form706_schedule_m import schedule_m as schedule_m_calc
from taxora.form706_schedule_q import schedule_q as schedule_q_calc
from taxora.form706_schedule_r import schedule_r as schedule_r_calc
from taxora.form706_schedule_u import schedule_u as schedule_u_calc
from taxora.form706_schedules import schedule_j, schedule_k, schedule_l, schedule_o
from taxora.form706_tax import BASIC_EXCLUSION_2025, estate_tax
from taxora.money import CENT, money
from .diagnostics import refuse

ZERO = Decimal("0.00")
FORM = "Form 706"
SCHEMA = "taxora/form706-return/2025/1"
PART2_KEYS = ("state_death_tax_deduction", "adjusted_taxable_gifts", "gift_tax_payable",
              "adjustment_to_credit", "line13_foreign_credit", "line15", "line16", "line21")
PART5_KEYS = ("item10", "item18", "item23")
DEDUCTION_KEYS = ("j", "k", "l", "o")


def _amount(label, value):
    if value is None:
        raise refuse(FORM, 'n/a', f"Missing Form 706 {label}; enter 0 if none.", f"Missing Form 706 {label}; enter 0 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < 0:
        raise refuse(FORM, 'n/a', f"Form 706 {label} can't be negative.", f"Form 706 {label} can't be negative.")
    return amount


def _need(mapping, keys, label):
    if type(mapping) is not dict:
        raise refuse(FORM, 'n/a', f"Form 706 {label} must be a dictionary.", f"Form 706 {label} must be a dictionary.")
    missing = [k for k in keys if k not in mapping]
    if missing:
        raise refuse(FORM, 'n/a', f"Form 706 {label} is missing: {', '.join(missing)}.", f"Form 706 {label} is missing: {', '.join(missing)}.")


def build_form706(*, gross_estate, deductions, part5_items, part2, reviewed,
                  exclusions=None, schedule_m=None, schedule_u=None, schedule_r=None,
                  schedule_q=None, tax_year=2025):
    """Assemble one reviewed 2025 Form 706 from its reviewed parts.

    ``part2``: required entries state_death_tax_deduction, adjusted_taxable_gifts,
    gift_tax_payable, adjustment_to_credit, line13_foreign_credit, line15, line16 and line21.
    ``exclusions``: optional basic_exclusion, dsue and restored (default 13,990,000 and zeros).
    ``part5_items``: required item10, item18 and item23 entries.
    """
    if type(tax_year) is not int or tax_year != 2025:
        raise refuse(FORM, 'n/a', "Form 706 return assembly is built for tax year 2025 only.", "Form 706 return assembly is built for tax year 2025 only.")
    if reviewed is not True:
        raise refuse(FORM, 'n/a', "Form 706 return assembly requires an explicitly reviewed input set.", "Form 706 return assembly requires an explicitly reviewed input set.")
    _need(gross_estate, ("elected", "items"), "gross estate")
    _need(deductions, DEDUCTION_KEYS, "deductions")
    _need(part5_items, PART5_KEYS, "Part V entries")
    _need(part2, PART2_KEYS, "Part II entries")
    exclusions = {} if exclusions is None else exclusions
    if type(exclusions) is not dict:
        raise refuse(FORM, 'n/a', "Form 706 exclusions must be a dictionary.", "Form 706 exclusions must be a dictionary.")

    gross = schedules(reviewed=True, **gross_estate)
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
        "9b": str(_amount("Part II line 9b", exclusions.get("dsue", "0"))),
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
    l9b = _amount("Part II line 9b", exclusions.get("dsue", "0"))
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
    return {"schema": SCHEMA, "form": FORM, "tax_year": 2025, "gross_estate": gross,
            "schedules": {"j": j, "k": k, "l": l, "o": o, "m": m, "u": u, "r": r, "q": q},
            "part5": p5, "part2": lines, "tax_due": lines["22"], "overpayment": lines["23a"]}
