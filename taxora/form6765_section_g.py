"""Form 6765 Section G (business component information, pages 3-4) and the Section F lines it feeds (42-48).

Sources (pinned, references/federal/irs/2025): f6765--2025.pdf (Rev. December 2024, sha256 55cbe3ac...) for the printed
layout and lines 42-48; i6765--2025.pdf (sha256 2d8bbacc...) for the Section G rules. The pinned instructions are the
Rev. December 2025 text; they state that Section G is optional for all filers for tax years beginning before 2026, so
for 2025 it is a choice. Mixing the two revisions is recorded in KNOWN_ISSUES.md (V1-6765-SG).

Rules computed (from the pinned instructions):
  Column 53 = columns 50 + 51 + 52.  Column 56 = contract payments x 100% (energy research by an eligible small business,
  university or federal lab), x 75% (qualified research consortium) or x 65% (any other person).  Column 55 is the rental
  cost of off-premises computers reduced by amounts received for the right to use substantially identical property.
  80%/Top 50: components are listed in descending order of total QREs (columns 53+54+55+56) and reported until they reach
  at least 80% of line 48; no more than 50 are reported; the rest are one "Aggregate Business Components" row (columns
  49(a), (b), (d), (e), (f) blank). Lines 42, 43, 44 and 45 are the column 53, 54, 55 and 56 totals (rows 1-15 plus the
  attachment rows). Line 46 is basic research payments limited to the base period amount.

Interpretation notes (recorded in KNOWN_ISSUES.md): the 80% test is run against line 48 as the instructions word it, which
includes line 46; ties in total QREs are ordered by component name (the instructions do not state a tie order).

Refused (ValueError), fail closed: controlled groups (the allocation statement is not built); amended returns (column 49(f)
is not built); the ASC 730 directive single entry; an EIN that is not 9 digits; a blank PBA code; a type outside Product,
Process, All Others; a software type outside A-D; duplicate component names; negative amounts; a computer rental without
the net-of-right-to-use confirmation; an unknown payee class; contract payments that include basic research; more than 50
components needed to reach 80%; no QREs at all; an unreviewed input.
Not checked: PBA codes against the top-level return's list (the instructions point there); whether the 'energy' payee
class really qualifies (the caller classifies the payee).
"""
import re
from decimal import Decimal, ROUND_HALF_UP

from taxora.form6765_research_credit import qre_summary, research_credit
from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
CENT = Decimal("0.01")
THRESHOLD = Decimal("0.80")
MAX_REPORTED = 50
ON_FORM_ROWS = 15
TYPES = ("Product", "Process", "All Others")
SOFTWARE = ("A", "B", "C", "D")
PAYEE_RATES = {"energy": Decimal("1.00"), "consortium": Decimal("0.75"), "other": Decimal("0.65")}
EIN_RE = re.compile(r"(?:\d{2}-\d{7}|\d{9})\Z")
AGGREGATE_NAME = "Aggregate Business Components"


def _m(label, v):
    try:
        m = money(format(v, "f") if isinstance(v, Decimal) else v)
    except (ValueError, TypeError) as exc:
        raise refuse('Form 6765', 'n/a', f"Form 6765 Section G {label}: {exc}", f"Form 6765 Section G {label}: {exc}") from None
    if m < 0:
        raise refuse('Form 6765', 'n/a', f"Form 6765 Section G {label} cannot be negative.", f"Form 6765 Section G {label} cannot be negative.")
    return m


def _r(x):
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def _component(i, c):
    tag = f"business component {i}"
    ein = str(c.get("ein", "")).strip()
    if not EIN_RE.fullmatch(ein):
        raise refuse('Form 6765', 'n/a', f"Form 6765 Section G {tag}: column 49(a) needs a 9-digit EIN.", f"Form 6765 Section G {tag}: column 49(a) needs a 9-digit EIN.")
    ein = ein if "-" in ein else f"{ein[:2]}-{ein[2:]}"
    pba = str(c.get("pba", "")).strip()
    if not pba:
        raise refuse('Form 6765', 'n/a', f"Form 6765 Section G {tag}: column 49(b) needs a principal business activity code.", f"Form 6765 Section G {tag}: column 49(b) needs a principal business activity code.")
    name = str(c.get("name", "")).strip()
    if not name or len(name) > 60 or any(ord(ch) < 32 for ch in name):
        raise refuse('Form 6765', 'n/a', f"Form 6765 Section G {tag}: column 49(c) needs a name of 1 to 60 printable characters.", f"Form 6765 Section G {tag}: column 49(c) needs a name of 1 to 60 printable characters.")
    if name.casefold() == AGGREGATE_NAME.casefold():
        raise refuse('Form 6765', 'n/a', f"Form 6765 Section G {tag}: that name is reserved for the aggregate row.", f"Form 6765 Section G {tag}: that name is reserved for the aggregate row.")
    typ = c.get("type")
    if typ not in TYPES:
        raise refuse('Form 6765', 'n/a', f"Form 6765 Section G {tag}: column 49(d) must be one of {', '.join(TYPES)}.", f"Form 6765 Section G {tag}: column 49(d) must be one of {', '.join(TYPES)}.")
    software = c.get("software")
    if software is not None and software not in SOFTWARE:
        raise refuse('Form 6765', 'n/a', f"Form 6765 Section G {tag}: column 49(e) must be A, B, C or D.", f"Form 6765 Section G {tag}: column 49(e) must be A, B, C or D.")
    c50 = _m(f"{tag} column 50", c.get("wages_research", "0"))
    c51 = _m(f"{tag} column 51", c.get("wages_supervision", "0"))
    c52 = _m(f"{tag} column 52", c.get("wages_support", "0"))
    c54 = _m(f"{tag} column 54", c.get("supplies", "0"))
    c55 = _m(f"{tag} column 55", c.get("computers", "0"))
    if c55 > 0 and c.get("computers_net_confirmed") is not True:
        raise refuse('Form 6765', 'n/a', f"Form 6765 Section G {tag}: column 55 must be reduced by any amount received for the right to "
                         "use substantially identical property; confirm that before entering it.", f"Form 6765 Section G {tag}: column 55 must be reduced by any amount received for the right to "
                         "use substantially identical property; confirm that before entering it.")
    c56 = ZERO
    for k, entry in enumerate(c.get("contract", []) or [], 1):
        if entry.get("basic_research_included"):
            raise refuse('Form 6765', 'n/a', f"Form 6765 Section G {tag}: contract payment {k} is also a basic research payment; "
                             "the netting against the base period is not built.", f"Form 6765 Section G {tag}: contract payment {k} is also a basic research payment; "
                             "the netting against the base period is not built.")
        payee = entry.get("payee")
        if payee not in PAYEE_RATES:
            raise refuse('Form 6765', 'n/a', f"Form 6765 Section G {tag}: contract payment {k} needs payee energy, consortium or other.", f"Form 6765 Section G {tag}: contract payment {k} needs payee energy, consortium or other.")
        amt = _m(f"{tag} contract payment {k}", entry.get("amount", "0"))
        c56 += _r(amt * PAYEE_RATES[payee])
    c53 = c50 + c51 + c52
    return {"ein": ein, "pba": pba, "name": name, "type": typ, "software": software,
            "c50": c50, "c51": c51, "c52": c52, "c53": c53, "c54": c54, "c55": c55, "c56": c56,
            "total": c53 + c54 + c55 + c56}


def _fmt(x):
    return f"{x:.2f}"


def section_g(*, components, basic_research_payments="0", base_period_amount="0", amended_return=False,
              asc730_directive=False, controlled_group=False, reviewed=False):
    """Compute Section G rows and Section F lines 42-48. Returns rows, lines and the print values for pages 2-4.

    print_values is {(page, line): text} in the same shape taxora.print_set.build_print_set takes. Page 3 and page 4
    keys are the rows 1-15 and the totals rows; rows past 15 are on an attachment sheet and only count in the totals.
    """
    if not reviewed:
        raise refuse('Form 6765', 'n/a', "Form 6765 Section G input must be reviewed.", "Form 6765 Section G input must be reviewed.")
    if controlled_group:
        raise refuse('Form 6765', 'n/a', "Form 6765 Section G for controlled groups needs the instructions' 80%/Top 50 group statement; not built.", "Form 6765 Section G for controlled groups needs the instructions' 80%/Top 50 group statement; not built.")
    if amended_return:
        raise refuse('Form 6765', 'n/a', "Form 6765 Section G on an amended return needs column 49(f) and the amended-return rules; not built.", "Form 6765 Section G on an amended return needs column 49(f) and the amended-return rules; not built.")
    if asc730_directive:
        raise refuse('Form 6765', '41', "Form 6765 Section G ASC 730 directive single entry (line 41 Yes) is not built.", "Form 6765 Section G ASC 730 directive single entry (line 41 Yes) is not built.")
    if not components:
        raise refuse('Form 6765', 'n/a', "Form 6765 Section G needs at least one business component.", "Form 6765 Section G needs at least one business component.")
    basic = _m("basic research payments", basic_research_payments)
    base = _m("base period amount", base_period_amount)
    line46 = min(basic, base)

    rows = [_component(i, c) for i, c in enumerate(components, 1)]
    seen = set()
    for r in rows:
        key = r["name"].casefold()
        if key in seen:
            raise refuse('Form 6765', 'n/a', f"Form 6765 Section G: column 49(c) name {r['name']!r} is used twice; names must be unique.", f"Form 6765 Section G: column 49(c) name {r['name']!r} is used twice; names must be unique.")
        seen.add(key)
    reported = [r for r in rows if r["total"] > 0]
    excluded = [r["name"] for r in rows if r["total"] == 0]
    if not reported:
        raise refuse('Form 6765', 'n/a', "Form 6765 Section G: no business component has QREs.", "Form 6765 Section G: no business component has QREs.")
    line48 = sum((r["total"] for r in reported), ZERO) + line46
    threshold = line48 * THRESHOLD

    ranked = sorted(reported, key=lambda r: (-r["total"], r["name"].casefold()))
    selected, cum = [], ZERO
    for r in ranked:
        if cum >= threshold:
            break
        if len(selected) >= MAX_REPORTED:
            raise refuse('Form 6765', '48', "Form 6765 Section G: 50 business components do not reach 80% of line 48; "
                             "the 80%/Top 50 rule cannot be met.", "Form 6765 Section G: 50 business components do not reach 80% of line 48; "
                             "the 80%/Top 50 rule cannot be met.")
        selected.append(r)
        cum += r["total"]
    if cum < threshold:
        raise refuse('Form 6765', '48', "Form 6765 Section G: the business components do not reach 80% of line 48.", "Form 6765 Section G: the business components do not reach 80% of line 48.")
    rest = [r for r in ranked if r not in selected]
    out_rows = [dict(r, aggregate=False) for r in selected]
    if rest:
        agg = {"name": AGGREGATE_NAME, "ein": None, "pba": None, "type": None, "software": None, "aggregate": True}
        for k in ("c50", "c51", "c52", "c53", "c54", "c55", "c56", "total"):
            agg[k] = sum((r[k] for r in rest), ZERO)
        out_rows.append(agg)

    def col_sum(key, subset):
        return sum((r[key] for r in subset), ZERO)

    lines_src = {"wages": col_sum("c53", out_rows), "supplies": col_sum("c54", out_rows),
                 "computer_rental": col_sum("c55", out_rows), "contract_research": col_sum("c56", out_rows)}
    summary = qre_summary(wages=_fmt(lines_src["wages"]), supplies=_fmt(lines_src["supplies"]),
                          computer_rental=_fmt(lines_src["computer_rental"]),
                          contract_research=_fmt(lines_src["contract_research"]), basic_research=_fmt(line46))
    if summary["line48"] != line48:
        raise refuse('Form 6765', '48', "Form 6765 Section G: the row totals do not agree with line 48.", "Form 6765 Section G: the row totals do not agree with line 48.")

    on_form = out_rows[:ON_FORM_ROWS]
    attachments = out_rows[ON_FORM_ROWS:]
    values = {}
    for n, r in enumerate(on_form, 1):
        if not r["aggregate"]:
            values[(3, f"49a.r{n}")] = r["ein"]
            values[(3, f"49b.r{n}")] = r["pba"]
            values[(3, f"49d.r{n}")] = r["type"]
            if r["software"]:
                values[(3, f"49e.r{n}")] = r["software"]
        values[(3, f"49c.r{n}")] = r["name"]
        for col in ("50", "51", "52", "53", "54", "55", "56"):
            values[(4, f"{col}.r{n}")] = _fmt(r[f"c{col}"])
    for col in ("50", "51", "52", "53", "54", "55", "56"):
        key = f"c{col}"
        values[(4, f"{col}.total")] = _fmt(col_sum(key, on_form))
        if attachments:
            values[(4, f"{col}.att")] = _fmt(col_sum(key, attachments))
    values[(2, "42")] = _fmt(lines_src["wages"])
    values[(2, "43")] = _fmt(lines_src["supplies"])
    values[(2, "44")] = _fmt(lines_src["computer_rental"])
    values[(2, "45")] = _fmt(lines_src["contract_research"])
    values[(2, "46")] = _fmt(line46)
    values[(2, "47")] = _fmt(summary["line47"])
    values[(2, "48")] = _fmt(summary["line48"])

    return {
        "rows": out_rows,
        "selected": [r["name"] for r in selected],
        "excluded_zero_qre": excluded,
        "coverage": _r(cum / line48 * 100) if line48 else ZERO,
        "attachment_sheet_required": bool(attachments),
        "lines": {"42": lines_src["wages"], "43": lines_src["supplies"], "44": lines_src["computer_rental"],
                  "45": lines_src["contract_research"], "46": line46,
                  "47": summary["line47"], "48": summary["line48"]},
        "print_values": values,
        "section_g_box_a": None,  # Yes/No for "required to complete Section G" is left to the preparer
    }


def credit_with_section_g(*, method, components, basic_research_payments="0", base_period_amount="0",
                          reviewed=False, **credit_kwargs):
    """Section G, then the regular or alternative simplified credit with line 48 from Section G.

    credit_kwargs are passed to taxora.form6765_research_credit.research_credit (fixed_base_percentage,
    average_gross_receipts, prior_three_year_qres, elect_280c, entity, and so on). qres is not accepted: it comes from
    Section G.
    """
    if "qres" in credit_kwargs:
        raise refuse('Form 6765', 'n/a', "Form 6765 credit with Section G takes its QREs from Section G, not from qres.", "Form 6765 credit with Section G takes its QREs from Section G, not from qres.")
    sg = section_g(components=components, basic_research_payments=basic_research_payments,
                   base_period_amount=base_period_amount, reviewed=reviewed)
    credit = research_credit(method=method, qres=sg["lines"]["48"], basic_research_payments=basic_research_payments,
                             base_period_amount=base_period_amount, reviewed=reviewed, **credit_kwargs)
    return {"section_g": sg, "credit": credit}
