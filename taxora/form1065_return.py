"""One path from entered data to an assembled 2025 Form 1065 return set (text preview).

Joins the pieces Taxora already builds, in order:

1. Page 1 lines 1a-23 from taxora.form1065_chain.compute, and lines 24-32a from
   taxora.form1065_chain_print.tax_and_payment.
2. The reviewed partner allocation workpaper (taxora.partnership_workpapers.allocate),
   which must use the same page 1 line 23 and list the same partners as header item I.
3. Schedule K from the allocation's Schedule K figures, moved to the printed line numbers
   (K-1 box 13 codes A and B are both cash contributions, line 13a; code H is investment
   interest expense, line 13c; box 18 codes A-C are lines 18a-18c; box 19 codes A and D
   are line 19a). Lines the allocation does not carry come from `schedule_k_other_lines`.
   In this path each of them must be zero, except lines 3a and 3b, which must add to 3c.
4. One Schedule K-1 per partner from the allocation. A K-1 box whose Schedule K lines are
   all zero is entered as 0.00 or, for a coded or checkbox box, as reviewed "none".
5. With `k1_parts`, each K-1's Parts I and II (taxora.k1_parts_1_2) and items M and N;
   item A must be the header's EIN, item K1 must equal the allocation's liability shares
   and the ending capital used for item J must be item L's.
6. With `section_199a`, each K-1's box 20 code Z statement from
   taxora.partnership_199a_statement (box 20 prints STMT and the statements follow).
7. With `k2k3_exception`, the Schedules K-2/K-3 domestic filing exception
   (taxora.k2k3_filing_exception); when met, Schedule K line 16b is checked and K-1 box 16
   is "none"; otherwise K-2/K-3 stay open.
8. Schedule B, the Analysis of Net Income (Loss), Schedules L, M-1 and M-2, and the
   package checks in taxora.form1065_package, with optional Form 8825, Schedule D (Form
   1065) and Schedules B-1 and B-2 (the package ties them to Schedule K and Schedule B).

Nothing is inferred beyond those steps. What this path cannot finish yet is returned in
`open_items` and keeps `ready_for_review` False. The result is never a filing
authorization: `can_file` stays False until a fileable copy and e-file path exist.
"""
from decimal import Decimal

from .form1065_chain import compute as compute_page1
from .form1065_chain_print import build_k1_print, build_page1_print
from .form1065_header import header as build_header
from .form1065_package import assemble
from .form1065_preparer import preparer as check_preparer
from .form1065_schedule_b import partnership_representative, schedule_b as build_schedule_b
from .form1065_schedule_b10 import question_10
from .form1065_schedule_k_print import CAPTIONS as K_CAPTIONS, analysis, schedule_k
from .form1065_schedule_print import schedule_l_print, schedule_m1_print, schedule_m2_print
from .individual_payroll import WorkpaperError, guided
from .diagnostics import DiagnosticError
from .money import money
from .partnership_workpapers import allocate
from . import partnership_199a_statement as qbi_statement
from . import k1_parts_1_2
from .k2k3_filing_exception import domestic_filing_exception
from . import k2_part2, k2_part3_factors, k2_part3_taxes, k2_part4, k2_part5, k2_part6, k2_part7, k2_part8, k2_part9, k2_part10, k3_part13
from . import k3_parts_11_12_13
from . import form8825 as form8825_module
from . import form1065_schedule_d as schedule_d_module
from . import form1065_m3_return
from . import form8996 as form8996_module
from . import form8804 as form8804_module
from . import form1065_interest
from .form1065_schedule_b1 import schedule_b1 as build_schedule_b1
from .form1065_schedule_b2 import schedule_b2 as build_schedule_b2
from . import form1065_other_deductions
from . import corporate_4562
from . import form4562_amortization
from . import form1065_k1_codes as _k1_codes
from . import amt_depreciation as amt_depreciation_module
from .form4797 import form4797
from . import partnership_self_employment

ZERO = Decimal("0.00")
ROOT = {"header", "page1", "tax_payment", "schedule_b", "allocation", "schedule_k_other_lines", "net_income_analysis"}
OPTIONAL = {"schedule_l", "schedule_m1", "schedule_m2", "item_l", "page1_attachments", "section_199a",
            "k1_parts", "k2k3_exception", "self_employment", "form8825", "schedule_d",
            "schedule_b1", "schedule_b2", "other_deductions", "depreciation", "capital_gain_detail",
            "investment_income", "amt_depreciation", "self_employment_worksheet", "preparer",
            "whole_dollars", "amt_items", "coded_lines", "property_distributions_codes", "k2", "schedule_m3", "form_8916a", "form_8996", "form_8804", "form_8990", "aar_imputed_underpayment", "form3800_part3", "form_8697", "form_8866", "other_taxes_statement", "form4797_part3",
            "form4562_amortization", "header_print", "amt_depreciation_assets"}
GAIN_DETAIL = ("9b", "9c")
INVESTMENT = {"20A": "20a", "20B": "20b"}
# Schedule K lines whose amounts are portfolio income that line 20a investment income reports.
PORTFOLIO_LINES = ("5", "6a", "7")
SE_CODES = {"A": "14a", "B": "14b", "C": "14c"}
LIABILITY_KEYS = {"nonrecourse": "nonrecourse", "qualified_nonrecourse": "qualified_nonrecourse_financing",
                  "recourse": "recourse"}
ITEM_M = "Did the partner contribute property with a built-in gain (loss)?"
ITEM_N = "Partner's Share of Net Unrecognized Section 704(c) Gain or (Loss)"

# Allocation key -> Schedule K printed line. 13A and 13B both feed 13a.
DIRECT = {"1": "1", "2": "2", "3": "3c", "4a": "4a", "4b": "4b", "4c": "4c", "5": "5", "6a": "6a",
          "6b": "6b", "6c": "6c", "7": "7", "8": "8", "9a": "9a", "10": "10", "12": "12",
          "13A": "13a", "13B": "13a", "13H": "13c", "18A": "18a", "18B": "18b", "18C": "18c",
          "19A": "19a", "19D": "19a"}
# 2025 i1065 p. 50: Schedule K line 19a combines K-1 box 19 codes A, D and F.
NOT_ON_K = set()
FROM_ALLOCATION = set(DIRECT.values())
OTHER_LINES = tuple(k for k in K_CAPTIONS if k not in FROM_ALLOCATION)

# K-1 boxes filled in this path when their Schedule K lines are all zero.
K1_ZERO_AMOUNT = {"9b": ("9b",), "9c": ("9c",)}
K1_NONE = {"11": ("11",), "15": ("15a", "15b", "15c", "15d", "15e", "15f"),
           "17": ("17a", "17b", "17c", "17d", "17e", "17f"), "21": ("21",),
           "22": (), "23": ()}
SE_LINES = ("14a", "14b", "14c")
INFO_LINES = ("20a", "20b", "20c")


def _dec(value):
    return value if isinstance(value, Decimal) else money(value)


def _need(q, key, kind):
    if key not in q or type(q[key]) is not kind:
        raise guided("Form 1065", key,
            f"The Form 1065 return input needs {key}.",
            f"Add the {key} input to the return set as a {kind.__name__}.")
    return q[key]


def _k1_parts(q, head, result, item_l, open_items):
    """K-1 Parts I and II (taxora.k1_parts_1_2) and items M and N, tied to the allocation."""
    if "k1_parts" not in q:
        open_items.append("Schedule K-1 Parts I and II (partnership and partner details, items A-N) are not given.")
        return None
    given = q["k1_parts"]
    if type(given) is not dict or not {"partnership", "partners", "items_m_n"} <= set(given) \
            or set(given) - {"partnership", "partners", "items_m_n", "item_m_statements", "box_20x_statements"}:
        raise guided("Schedule K-1 (Form 1065)", "Parts I and II",
            "k1_parts needs partnership, partners and items_m_n (item_m_statements and box_20x_statements "
            "are optional).",
            "Give k1_parts with the keys partnership, partners and items_m_n, and only those optional keys.")
    model = k1_parts_1_2.parts_1_2(partnership=given["partnership"], partners=given["partners"])
    if model["part_i"]["A"] != head["items"]["D"]:
        raise guided("Schedule K-1 (Form 1065)", "item A",
            "Schedule K-1 item A must be the EIN in Form 1065 item D.",
            "Enter the same EIN in k1_parts partnership as in header item D.")
    owners = result["owners"]
    rows = {r["partner_id"]: r for r in model["part_ii"]}
    if set(rows) != set(owners):
        raise guided("Schedule K-1 (Form 1065)", "Part II",
            "Schedule K-1 Part II must list the allocation's partners.",
            "List in k1_parts partners one row for each partner in the allocation workpaper, and no others.")
    ending_capital = {r["partner_id"]: r["item_l_ending_capital"] for r in given["partners"]}
    for pid, row in rows.items():
        shares = owners[pid]["liability_shares"]
        for column, period in (("beginning", "opening"), ("ending", "closing")):
            for src, dst in LIABILITY_KEYS.items():
                if money(row["K1"][column][dst]) != money(shares[period][src]):
                    raise guided("Schedule K-1 (Form 1065)", "item K1",
                        f"Schedule K-1 item K1 {column} {dst} for {pid} does not match the "
                        "allocation's liability share.",
                        f"Make {pid}'s k1_parts K1 {column} {dst} equal the allocation's liability share, or correct the allocation workpaper.")
        if pid in item_l and money(item_l[pid]["ending"]) != money(ending_capital[pid]):
            raise guided("Schedule K-1 (Form 1065)", "item L",
                f"item_l_ending_capital for {pid} must equal the K-1 item L ending capital.",
                f"Make item_l ending and k1_parts item_l_ending_capital the same amount for {pid}.")
    m_n = given["items_m_n"]
    if type(m_n) is not dict or set(m_n) != set(owners):
        raise guided("Schedule K-1 (Form 1065)", "items M and N",
            "items_m_n is keyed by partner.",
            "Key items_m_n by the partner ids in the allocation workpaper, one entry per partner.")
    out = {}
    m_statements = _item_m_statements(given.get("item_m_statements", {}), m_n)
    x_statements = _box_20x_statements(given.get("box_20x_statements", {}), model)
    for pid, v in m_n.items():
        if type(v) is not dict or set(v) != {"M", "N"} or type(v["M"]) is not bool or \
                type(v["N"]) is not dict or set(v["N"]) != {"beginning", "ending"}:
            raise guided("Schedule K-1 (Form 1065)", "items M and N",
                "Items M and N need M (true or false) and N beginning and ending.",
                "Give each items_m_n entry M as true or false and N with beginning and ending amounts.")
        n = {c: money(v["N"][c]) for c in ("beginning", "ending")}
        if v["M"] and pid not in m_statements:
            open_items.append(f"Item M is Yes for {pid}; give the built-in gain (loss) statement (item_m_statements).")
        if any(n.values()) and not result.get("section_704c"):
            open_items.append(f"Item N is not zero for {pid}, but the allocation lists no section 704(c) property; "
                              "confirm the amount (revaluations count, Notice 2019-66).")
        out[pid] = {"M": v["M"], "N": {c: f"{n[c]:.2f}" for c in n}}
    for r in model["part_ii"]:
        if r["K3"] and r["partner_id"] not in x_statements:
            open_items.append(f"Item K3 is checked for {r['partner_id']}; give the box 20 code X statement of "
                              "payment obligations (box_20x_statements).")
    return {"model": model, "items_m_n": out, "item_m_statements": m_statements, "box_20x_statements": x_statements}


def _item_m_statements(given, m_n):
    """Item M statements (2025 i1065, Item M): each property the partner contributed in the year with
    its date and built-in gain or loss (fair market value less adjusted tax basis at contribution);
    more than 10 properties on one date may be given as that date's count with total built-in gain
    and total built-in loss, not netted."""
    from datetime import date as _date
    if type(given) is not dict or set(given) - set(m_n):
        raise guided("Schedule K-1 (Form 1065)", "item M",
            "item_m_statements is keyed by partner.",
            "Key item_m_statements by partners listed in items_m_n.")
    out = {}
    for pid, rows_ in given.items():
        if not m_n[pid].get("M"):
            raise guided("Schedule K-1 (Form 1065)", "item M",
                f"An item M statement for {pid} goes with item M answered Yes.",
                f"Answer item M Yes for {pid}, or remove the statement.")
        if type(rows_) is not list or not rows_:
            raise guided("Schedule K-1 (Form 1065)", "item M",
                f"The item M statement for {pid} lists at least one property or date.",
                "List each contributed property, or each date's totals.")
        lines, per_date = [], {}
        for r in rows_:
            if type(r) is not dict or r.get("date_contributed") is None:
                raise guided("Schedule K-1 (Form 1065)", "item M",
                    "Each item M row needs date_contributed.", "Give each row its contribution date.")
            try:
                day = _date.fromisoformat(r["date_contributed"])
            except (TypeError, ValueError):
                day = None
            if day is None or day.year != 2025:
                raise guided("Schedule K-1 (Form 1065)", "item M",
                    "Item M covers property contributed during the 2025 tax year.",
                    "Enter the contribution date as a 2025 YYYY-MM-DD date.")
            if set(r) == {"date_contributed", "description", "fair_market_value", "adjusted_tax_basis"}:
                if type(r["description"]) is not str or not r["description"].strip():
                    raise guided("Schedule K-1 (Form 1065)", "item M",
                        "Each contributed property needs its description.", "Describe the property.")
                fmv, basis = money(str(r["fair_market_value"])), money(str(r["adjusted_tax_basis"]))
                if fmv < ZERO or basis < ZERO:
                    raise guided("Schedule K-1 (Form 1065)", "item M",
                        "Fair market value and adjusted tax basis can't be negative.", "Enter zero or more.")
                per_date[day] = per_date.get(day, 0) + 1
                lines.append({"date_contributed": r["date_contributed"], "description": r["description"].strip(),
                              "built_in_gain_loss": f"{fmv - basis:.2f}"})
            elif set(r) == {"date_contributed", "count", "total_built_in_gain", "total_built_in_loss"}:
                if type(r["count"]) is not int or isinstance(r["count"], bool) or r["count"] <= 10:
                    raise guided("Schedule K-1 (Form 1065)", "item M",
                        "Totals by date are allowed only for more than 10 properties contributed on that date.",
                        "List each property, or give a count above 10.")
                gain, loss = money(str(r["total_built_in_gain"])), money(str(r["total_built_in_loss"]))
                if gain < ZERO or loss < ZERO:
                    raise guided("Schedule K-1 (Form 1065)", "item M",
                        "Give total built-in gain and total built-in loss as positive amounts, not netted.",
                        "Enter both totals as zero or more.")
                if day in per_date:
                    raise guided("Schedule K-1 (Form 1065)", "item M",
                        "A date given as totals can't also list properties one by one.",
                        "Use either totals or a list for each date.")
                per_date[day] = None
                lines.append({"date_contributed": r["date_contributed"], "count": r["count"],
                              "total_built_in_gain": f"{gain:.2f}", "total_built_in_loss": f"{loss:.2f}"})
            else:
                raise guided("Schedule K-1 (Form 1065)", "item M",
                    "An item M row is a property (description, date, fair_market_value, adjusted_tax_basis) or a "
                    "date's totals (date, count, total_built_in_gain, total_built_in_loss).",
                    "Give each row one of those two shapes.")
        out[pid] = lines
    return out


def _box_20x_statements(given, model):
    """Box 20 code X (2025 i1065): when item K3 is checked, X* with STMT and a statement of the
    aggregate ending balance of the partner's or a related person's payment obligations (Regs.
    1.752-2(b)(1), recognized under 1.752-2(b)(3)(i)(A) and (B)), each obligation identified."""
    checked = {r["partner_id"] for r in model["part_ii"] if r["K3"]}
    if type(given) is not dict or set(given) - checked:
        raise guided("Schedule K-1 (Form 1065)", "box 20 code X",
            "A box 20 code X statement goes only with item K3 checked.",
            "Key box_20x_statements by partners whose item K3 is checked.")
    out = {}
    for pid, rows_ in given.items():
        if type(rows_) is not list or not rows_:
            raise guided("Schedule K-1 (Form 1065)", "box 20 code X",
                f"The box 20 code X statement for {pid} lists at least one payment obligation.",
                "List each payment obligation with its ending balance.")
        items, total = [], ZERO
        for r in rows_:
            if type(r) is not dict or set(r) != {"obligation", "obligor", "ending_balance"} \
                    or r["obligor"] not in ("partner", "related_person") \
                    or type(r["obligation"]) is not str or not r["obligation"].strip():
                raise guided("Schedule K-1 (Form 1065)", "box 20 code X",
                    "Each payment obligation needs obligation, obligor (partner or related_person) and ending_balance.",
                    "Give each obligation exactly those entries.")
            bal = money(str(r["ending_balance"]))
            if bal < ZERO:
                raise guided("Schedule K-1 (Form 1065)", "box 20 code X",
                    "A payment obligation's ending balance can't be negative.", "Enter zero or more.")
            total += bal
            items.append({"obligation": r["obligation"].strip(), "obligor": r["obligor"], "ending_balance": f"{bal:.2f}"})
        out[pid] = {"code": "X*", "amount": "STMT", "aggregate_ending_balance": f"{total:.2f}", "obligations": items}
    return out


def _self_employment(q, partners):
    """Optional reviewed, preparer-entered box 14 codes A-C per partner (not computed here)."""
    if "self_employment" not in q:
        return None
    given = q["self_employment"]
    if type(given) is not dict or set(given) != {"entered_by", "partners"} or given["entered_by"] != "preparer" \
            or type(given["partners"]) is not dict or set(given["partners"]) != partners:
        raise guided("Schedule K-1 (Form 1065)", "14",
            "self_employment needs entered_by \"preparer\" and box 14 codes A-C for each "
            "of the allocation's partners.",
            "Give self_employment with entered_by \"preparer\" and a partners entry with codes A, B and C for "
            "each allocation partner.")
    out = {}
    for pid, row in given["partners"].items():
        if type(row) is not dict or set(row) != set(SE_CODES):
            raise guided("Schedule K-1 (Form 1065)", "14",
                f"self_employment for {pid} needs box 14 codes A, B and C.",
                f"Enter codes A, B and C (and no other keys) for {pid} in self_employment.")
        out[pid] = {code: money(row[code]) for code in SE_CODES}
        if out[pid]["B"] < ZERO or out[pid]["C"] < ZERO:
            raise guided("Schedule K-1 (Form 1065)", "14",
                "Gross farming or fishing income and gross nonfarm income cannot be negative.",
                f"Enter zero or a positive amount in self_employment codes B and C for {pid}.")
    return out


def _se_worksheet(q, result, page1_values):
    """Schedule K line 14a from the 2025 i1065 self-employment worksheet (see the module)."""
    given = q["self_employment_worksheet"]
    keys = {"line1b", "gp_from_trade_or_business", "codes_b_c"}
    if type(given) is not dict or set(given) not in (keys, keys | {"upper_tier_partnerships"}):
        raise guided("Schedule K (Form 1065)", "14a",
            "self_employment_worksheet needs line1b, gp_from_trade_or_business and codes_b_c.",
            "Give self_employment_worksheet with exactly line1b, gp_from_trade_or_business and codes_b_c "
            "(and optionally upper_tier_partnerships).")
    if "k1_parts" not in q:
        raise guided("Schedule K (Form 1065)", "14a",
            "self_employment_worksheet needs k1_parts for each partner's type and item G.",
            "Add k1_parts, or remove self_employment_worksheet and enter reviewed box 14 amounts as "
            "self_employment.")
    rows = {p["partner_id"]: p for p in q["k1_parts"]["partners"]}
    if set(rows) != set(result["owners"]):
        raise guided("Schedule K-1 (Form 1065)", "Part II",
            "Schedule K-1 Part II must list the allocation's partners.",
            "List in k1_parts partners one row for each partner in the allocation workpaper, and no others.")
    cand = result["schedule_k_candidates"]
    k_values = {"1": cand.get("1", "0"), "2": cand.get("2", "0"), "3c": cand.get("3", "0"),
                "4c": cand.get("4c", "0")}
    upper = given.get("upper_tier_partnerships", [])
    if type(upper) is not list or any(pid not in rows or type(rows[pid]["entity_type"]) is not str
                                      or rows[pid]["entity_type"].strip().lower() != "partnership" for pid in upper):
        raise guided("Schedule K (Form 1065)", "14a",
            "upper_tier_partnerships lists partners whose item I1 entity type is Partnership.",
            "List only partnership partners the preparer chooses to count for self-employment (KNOWN_ISSUES 29).")
    partners = {}
    for pid, owner in result["owners"].items():
        boxes, row = owner["box_candidates"], rows[pid]
        individual = (type(row["entity_type"]) is str and row["entity_type"].strip().lower() == "individual"
                      and row["retirement_plan"] is False and not row["disregarded_entity"])
        partners[pid] = {"individual": individual, "general": row["general_partner"] is True,
                         "box1": boxes.get("1", "0"), "box4a": boxes.get("4a", "0"), "box4b": boxes.get("4b", "0")}
        if pid in upper:
            partners[pid]["upper_tier_partnership"] = True
    return partnership_self_employment.worksheet(
        k_values=k_values, page1_line6=page1_values["6"], partners=partners, line1b=given["line1b"],
        gp_from_trade_or_business=given["gp_from_trade_or_business"], codes_b_c=given["codes_b_c"])


def _page1_support(q, values, tax_year=2025):
    """Line 21 statement and line 16a Form 4562. Returns (statement texts, open items)."""
    texts, open_items, support = [], [], {}
    if "other_deductions" in q:
        result = form1065_other_deductions.compute_line21(items=q["other_deductions"], tax_year=tax_year)
        if result["line21"] != values["21"]:
            raise guided("Form 1065", "21",
                "Form 1065 line 21 does not equal its other deductions statement.",
                "Correct the other_deductions items or the page 1 line 21 input so the statement total equals "
                "line 21.")
        texts.append(form1065_other_deductions.render_text(result, tax_year))
        support["line21_statement"] = result["statement"]
    elif values["21"] != ZERO:
        open_items.append("Page 1 line 21 (other deductions) needs its itemized statement.")
    if "depreciation" in q:
        given = q["depreciation"]
        if given == {"form4562_required": False}:
            pass  # reviewed: Form 4562 is not required this year (line 16a reads "if required")
        elif type(given) is dict and set(given) == {"form4562_required", "who_must_file"} \
                and given["form4562_required"] is False:
            _who_must_file(given["who_must_file"], tax_year)
            # i4562 (2024) "Who Must File" lists the same items with 2024 in place of 2025 (compared 2026-12-24).
            texts.append(f"Form 4562 ({tax_year}) not required: none of the Who Must File items applies (i4562).")
        elif type(given) is dict and set(given) == {"form4562_required", "form4562"} \
                and given["form4562_required"] is True:
            f4562 = dict(given["form4562"])
            listed = f4562.pop("listed_property", None)
            part_v = None
            s179_listed = None
            if listed is not None:
                from .form4562_listed_property import part_v_for_return
                part_v = part_v_for_return(listed, tax_year)   # 2024: Rev. Proc. 2024-13 limits
                if part_v["29"] != ZERO:
                    s179_listed = {"cost": part_v["section179_cost"], "line29": part_v["29"]}
            try:
                fields, total, _ = corporate_4562.prepare(f4562, listed=s179_listed, tax_year=tax_year)
            except ValueError as exc:
                raise guided("Form 4562", "Part I", f"Form 4562: {exc}",
                    "Correct the depreciation form4562 workpaper named in the message.") from None
            if part_v is not None:
                total = _dec(total) + part_v["21"]   # line 21 from Part V line 28
            # i4562 (2025), line 22: "A partnership or S corporation does not include any section 179
            # expense deduction (line 12) on this line"; it passes through on the K-1s instead.
            # Line 11 for partnerships is the smaller of line 5 or the partnership's active trade or
            # business section 702(a) items, entered as section179.active_income.
            sec179 = _dec(fields.get(20, ZERO)) if "section179" in f4562 else ZERO
            line22 = _dec(total) - sec179
            if line22 != values["16a"]:
                raise guided("Form 1065", "16a",
                    "Form 1065 line 16a does not equal Form 4562 line 22.",
                    "Correct page1 depreciation_16a or the depreciation form4562 workpaper so line 16a equals "
                    "Form 4562 line 22 (section 179 excluded).")
            if part_v is not None:
                support["listed_property"] = part_v
                texts.append(f"Form 4562 ({tax_year}) line 21, listed property from Part V line 28: {part_v['21']:.2f}")
            texts.append(f"Form 4562 ({tax_year}) line 22, total depreciation: {line22:.2f} (equals page 1 line 16a)")
            if "section179" in given["form4562"]:
                texts.append(f"Form 4562 ({tax_year}) line 12, section 179 expense deduction: {sec179:.2f} "
                             "(Schedule K line 12; not on line 22)")
                support["section179"] = sec179
        else:
            raise guided("Form 1065", "16a",
                "depreciation needs form4562_required, and form4562 when it is required.",
                "Give depreciation as {\"form4562_required\": false}, or form4562_required true with the form4562 "
                "workpaper.")
    elif values["16a"] != ZERO:
        open_items.append("Page 1 line 16a (depreciation): give the Form 4562 workpaper, or say it is not required.")
    return texts, open_items, support


def _reviewed(q, key, module):
    given = q[key]
    if type(given) is not dict or set(given) != {"workpaper", "digest"}:
        raise guided("Form 1065", key,
            f"{key} needs the reviewed workpaper and its digest.",
            f"Give {key} as exactly the workpaper and its digest.")
    return module.calculate(given["workpaper"], given["digest"])


def _attachments(q, sched_b, tax_year=2025):
    """Optional Form 8825, Schedule D (Form 1065) and Schedules B-1 and B-2; the package ties them."""
    out = {}
    if "form8825" in q:
        out["form8825"] = _reviewed(q, "form8825", form8825_module)
        if out["form8825"]["tax_year"] != tax_year:
            raise guided("Form 8825", "tax year",
                "The Form 8825 workpaper's tax year must be the return's.",
                f"Set the Form 8825 workpaper tax_year to {tax_year}.")
    if "schedule_d" in q:
        out["schedule_d"] = _reviewed(q, "schedule_d", schedule_d_module)
        if out["schedule_d"]["tax_year"] != tax_year:
            raise guided("Schedule D (Form 1065)", "tax year",
                "The Schedule D workpaper's tax year must be the return's.",
                f"Set the Schedule D workpaper tax_year to {tax_year}.")
    if "schedule_b1" in q:
        given = q["schedule_b1"]
        if type(given) is not dict or set(given) != {"entities", "individuals_or_estates"}:
            raise guided("Schedule B-1 (Form 1065)", "Parts I and II",
                "schedule_b1 needs entities and individuals_or_estates.",
                "Give schedule_b1 with exactly entities and individuals_or_estates.")
        out["schedule_b1"] = build_schedule_b1(schedule_b=sched_b, **given)
    if "schedule_b2" in q:
        given = q["schedule_b2"]
        if type(given) is not dict or set(given) != {"partners", "s_corporation_shareholders", "return_filed_on"}:
            raise guided("Schedule B-2 (Form 1065)", "election out",
                "schedule_b2 needs partners, s_corporation_shareholders and return_filed_on.",
                "Give schedule_b2 with exactly partners, s_corporation_shareholders and return_filed_on.")
        out["schedule_b2"] = build_schedule_b2(schedule_b=sched_b, **given)
    return out


def amt_depreciation_assets(q, form, line, tax_year=2025):
    """Optional reviewed asset list for the post-1986 depreciation adjustment (Form 1065 line 17a,
    Form 1120-S line 15a), figured by taxora.amt_depreciation."""
    if "amt_depreciation_assets" not in q:
        return None
    given = q["amt_depreciation_assets"]
    if type(given) is not dict or set(given) != {"assets", "short_year", "disposals", "reviewed"}:
        raise guided(form, line,
            "amt_depreciation_assets needs assets, short_year, disposals and reviewed.",
            "Give amt_depreciation_assets with exactly assets, short_year, disposals and reviewed.")
    if given["reviewed"] is not True:
        raise guided(form, line,
            "The asset list for the post-1986 depreciation adjustment must be reviewed.",
            "Review the asset list and set reviewed to true.")
    try:
        # The 2024 i1065 line 17a and i1120-S line 15a text is the same as 2025's (compared 2026-12-24).
        return amt_depreciation_module.post1986_adjustment(given["assets"], short_year=given["short_year"],
                                                           disposals=given["disposals"], tax_year=tax_year)
    except ValueError as e:
        raise guided(form, line, str(e), "Correct the asset this message names, or leave the asset list out.") from None


def _entered(q, key, partners, lines, signed=False):
    """Optional reviewed, preparer-entered nonnegative K-1 amounts per partner (not computed here)."""
    if key not in q:
        return None
    given = q[key]
    if type(given) is not dict or set(given) != {"entered_by", "partners"} or given["entered_by"] != "preparer" \
            or type(given["partners"]) is not dict or set(given["partners"]) != partners:
        raise guided("Schedule K-1 (Form 1065)", ', '.join(lines),
            f"{key} needs entered_by \"preparer\" and boxes {', '.join(lines)} for each of "
            "the allocation's partners.",
            f"Give {key} with entered_by \"preparer\" and a partners entry for each allocation partner.")
    out = {}
    for pid, row in given["partners"].items():
        if type(row) is not dict or set(row) != set(lines):
            raise guided("Schedule K-1 (Form 1065)", ', '.join(lines),
                f"{key} for {pid} needs boxes {', '.join(lines)}.",
                f"Enter exactly {', '.join(lines)} for {pid} in {key}.")
        out[pid] = {line: money(row[line]) for line in lines}
        if not signed and any(v < ZERO for v in out[pid].values()):
            raise guided("Schedule K-1 (Form 1065)", ', '.join(lines),
                f"{key} amounts cannot be negative.",
                f"Enter zero or positive amounts for {pid} in {key}.")
    return out


AMT_ITEMS = {"17B": "17b", "17C": "17c", "17D": "17d", "17E": "17e", "17F": "17f"}

# Schedule K lines the allocation doesn't carry that this path shares out by each partner's
# allocation fraction, with the K-1 box codes each line takes (2025 i1065 Schedule K
# instructions: line 11 codes; line 13b codes C-G, line 13d code J, line 13e codes I, L-S, W-Z,
# AA-AE and ZZ (code K, EBIE, and code V, section 743(b) adjustments, come from their own
# workpapers); line 20b is box 20 code B; line 21 is box 21 with no code).
SPREAD_CODES = {
    "11": ("A", "B", "C", "D", "E", "F", "I", "J", "K", "M", "O", "P", "Q", "R", "S", "ZZ"),
    "13b": ("C", "D", "E", "F", "G"),
    "13d": ("J",),
    "13e": ("I", "K", "L", "M", "N", "O", "P", "R", "S", "W", "X", "Y", "Z", "AA", "AB", "AC", "AD", "AE", "ZZ"),
    "20b": ("B",),
    "21": ("",),
    # 2025 i1065 lines 15a-15f: 15a code C, 15b code D, 15c code E, 15d code F, 15e code G, and
    # line 15f the other credit codes (H and the rest of the box 15 code list).
    "15a": ("C",), "15b": ("D",), "15c": ("E",), "15d": ("F",), "15e": ("G",),
    "15f": tuple(sorted((set(_k1_codes.CODE_CAPTIONS["15"]) | set(_k1_codes.FROM_CODE_LIST["15"]))
                        - {"C", "D", "E", "F", "G"}, key=lambda c: (len(c), c))),
}
SPREAD_BOX = {"11": "11", "13b": "13", "13d": "13", "13e": "13", "20b": "20", "21": "21",
              "15a": "15", "15b": "15", "15c": "15", "15d": "15", "15e": "15", "15f": "15"}


K2_2024_NOTE = ("2024 Schedules K-2 and K-3 use the same figuring as 2025. The 2024 form and instructions "
                "(f1065sk2--2024.pdf, f1065sk3--2024.pdf, i1065s23--2024.pdf) were compared with 2025's on "
                "2026-12-24: Part IV line 3 and Part X Section 1 lines 15, 16 and 19 are reserved, Part III "
                "Section 5 column (b) takes no amounts, line 20 of Part X is other income not on lines 1-19, and "
                "there is no item D (Amended K-2) box; the other changes are wording and entry guidance.")


def _k2_2024_lines(k2):
    """Refuse amounts on lines the 2024 Schedules K-2/K-3 reserve (i1065s23--2024; f1065sk2--2024)."""
    if type(k2) is not dict:
        return
    def nonzero(v, label):
        return k2_part2._amount(v, label) != Decimal("0.00")
    p4 = k2.get("part4")
    if type(p4) is dict and type(p4.get("section1")) is dict:
        for line in ("3a", "3b"):
            if line in p4["section1"]:
                cells = p4["section1"][line]
                vals = cells.values() if type(cells) is dict else [cells]
                if any(nonzero(v, f"Part IV Section 1 line {line}") for v in vals):
                    raise guided("Schedules K-2 and K-3 (Form 1065)", "Part IV line 3",
                        "2024 Schedule K-2 Part IV line 3 is reserved for future use; lines 3a and 3b are 2025 lines.",
                        "Enter 0 on Part IV lines 3a and 3b for 2024.")
    f3 = k2.get("part3_factors")
    s5 = f3.get("section5") if type(f3) is dict else None
    if type(s5) is dict:
        for line in ("positive", "negative"):
            cols = s5.get(line)
            if type(cols) is dict and "b" in cols and nonzero(cols["b"], "Part III Section 5 column (b)"):
                raise guided("Schedules K-2 and K-3 (Form 1065)", "Part III Section 5",
                    "For 2024, Part III Section 5 column (b) takes no amounts (i1065s23 2024).",
                    "Enter 0 in column (b) of Part III Section 5 for 2024.")
    p10 = k2.get("part10")
    if type(p10) is dict and type(p10.get("items")) is list:
        for it in p10["items"]:
            if type(it) is dict and it.get("section") == "1" and it.get("line") in ("15", "16", "19"):
                raise guided("Schedules K-2 and K-3 (Form 1065)", "Part X",
                    f"2024 Schedule K-2 Part X Section 1 line {it['line']} is reserved for future use.",
                    "Report other gain or other income for 2024 on Part X Section 1 line 20.")


# For tax year 2024 the return files Form 8697 and Form 8866 (Rev. November 2018; f8697--2018.pdf,
# f8866--2018.pdf, i8697--2018.pdf, i8866--2018.pdf, compared with Rev. December 2025 on 2026-12-24): the
# same lines and arithmetic, without the 2025 direct deposit lines (the refund line is 9 or 10, not 9a or 10a).
LOOKBACK_2018 = "Forms 8697 and 8866 (Rev. November 2018) and their instructions, for tax year 2024"


def _k2k3_parts(q, partners, result=None):
    """Schedule K-2 Parts II, III (Sections 1-5), IV, V and VI, with each partner's K-3 shares.

    Without k2 shares, each partner's share is the allocation's own fraction (the ratio the
    allocation uses for the boxes it carries); under the interim closing method the shares must
    be given, because each segment follows its own books."""
    k2 = q["k2"]
    if type(k2) is dict and "shares" not in k2 and result is not None:
        if "segments" in result:
            raise guided("Schedules K-2 and K-3 (Form 1065)", "partner shares",
                "k2 shares must be given under the interim closing method.",
                "Give k2 shares for each partner; each segment's items follow its own books.")
        k2 = dict(k2, shares={pid: {"numerator": o["allocation_fraction"]["numerator"],
                                    "denominator": o["allocation_fraction"]["denominator"]}
                              for pid, o in result["owners"].items()})
    if type(k2) is not dict or "shares" not in k2 or not set(k2) - {"shares"} \
            or set(k2) - {"shares", "part1", "part2", "part3_section4", "part3_factors", "part4", "part5", "part6", "part7",
                          "part8", "part9", "part10", "part11", "part12", "part13"}:
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Parts II-XIII",
            "k2 needs shares and at least one of part2, part3_section4, part3_factors and part4-part10, "
            "or part13 (K-3 only).",
            "Give k2 with shares and at least one of those parts, and no other keys.")
    if set(k2["shares"]) != set(partners):
        raise guided("Schedules K-2 and K-3 (Form 1065)", "partner shares",
            "k2 shares must list the allocation's partners.",
            "Key k2 shares by exactly the partner ids in the allocation workpaper.")
    out = {}
    if "part2" in k2:
        p2 = k2["part2"]
        if type(p2) is not dict or "items" not in p2 or set(p2) - {"items", "category_code", "special"}:
            raise guided("Schedules K-2 and K-3 (Form 1065)", "Part II",
                "k2 part2 needs items (and may give category_code and special).",
                "Give k2 part2 with items; the only other keys allowed are category_code and special.")
        out["part2"] = k2_part2.schedules_k3(p2["items"], k2["shares"], category_code=p2.get("category_code"),
                                             special=p2.get("special"))
    if "part3_section4" in k2:
        p3 = k2["part3_section4"]
        if type(p3) is not dict or "taxes" not in p3 or set(p3) - {"taxes", "category_code"}:
            raise guided("Schedules K-2 and K-3 (Form 1065)", "Part III, Section 4",
                "k2 part3_section4 needs taxes (and may give category_code).",
                "Give k2 part3_section4 with taxes; the only other key allowed is category_code.")
        out["part3_section4"] = k2_part3_taxes.schedules_k3(p3["taxes"], k2["shares"],
                                                            category_code=p3.get("category_code"))
    if "part3_factors" in k2:
        factors = k2["part3_factors"]
        if type(factors) is not dict:
            raise guided("Schedules K-2 and K-3 (Form 1065)", "Part III",
                "k2 part3_factors must be a dict of reviewed Part III inputs.",
                "Give k2 part3_factors as a mapping of the reviewed Part III inputs, or remove it.")
        if "part2" in k2 and "part2_line32_total" in factors and "32" in out["part2"]["k2"]["lines"]:
            p2_line32 = out["part2"]["k2"]["lines"]["32"]["total"]["g"]
            if k2_part2._amount(factors["part2_line32_total"], "Part II line 32 R&E expenses total") \
                    != p2_line32:
                raise guided("Schedules K-2 and K-3 (Form 1065)", "Part III, Section 1",
                    "Part III Section 1 part2_line32_total must equal the Part II line 32 "
                    "R&E expenses total.",
                    "Set part2_line32_total in k2 part3_factors to the Part II line 32 total from k2 part2.")
        out["part3_factors"] = k2_part3_factors.schedules_k3(factors, k2["shares"])
    if "part4" in k2:
        p4 = k2["part4"]
        if type(p4) is not dict or set(p4) - {"partner_qbai_assets"} != {"section1", "section2", "section3",
                                                                    "partner_kinds", "partner_qbai_specific",
                                                                    "reviewed"}:
            raise guided("Schedules K-2 and K-3 (Form 1065)", "Part IV",
                "k2 part4 needs section1, section2, section3, partner_kinds, "
                "partner_qbai_specific and reviewed.",
                "Give k2 part4 exactly the keys section1, section2, section3, partner_kinds, "
                "partner_qbai_specific and reviewed (and partner_qbai_assets if line 8 is figured by property).")
        out["part4"] = k2_part4.schedules_k3(shares=k2["shares"], **p4)
    if "part5" in k2:
        p5 = k2["part5"]
        if type(p5) is not dict or set(p5) != {"rows", "reviewed", "pfic_as_to_partner"}:
            raise guided("Schedules K-2 and K-3 (Form 1065)", "Part V",
                "k2 part5 needs rows, reviewed and pfic_as_to_partner.",
                "Give k2 part5 with exactly rows, reviewed and pfic_as_to_partner.")
        out["part5"] = k2_part5.schedules_k3(p5["rows"], k2["shares"], reviewed=p5["reviewed"],
                                             pfic_as_to_partner=p5["pfic_as_to_partner"])
    if "part6" in k2:
        p6 = k2["part6"]
        if type(p6) is not dict or set(p6) != {"separate_category", "us_source", "cfcs", "reviewed"}:
            raise guided("Schedules K-2 and K-3 (Form 1065)", "Part VI",
                "k2 part6 needs separate_category, us_source, cfcs and reviewed.",
                "Give k2 part6 with exactly separate_category, us_source, cfcs and reviewed.")
        out["part6"] = k2_part6.schedules_k3(separate_category=p6["separate_category"],
                                             us_source=p6["us_source"], cfcs=p6["cfcs"],
                                             shares=k2["shares"], reviewed=p6["reviewed"])
    if "part13" in k2:
        p13 = k2["part13"]
        if type(p13) is not dict or set(p13) - set(partners) or any(type(v) is not list or not v for v in p13.values()):
            raise guided("Schedule K-3 (Form 1065)", "Part XIII",
                "k2 part13 maps each foreign transferor partner to a list of Part XIII schedules.",
                "Key part13 by partner, one schedule for each type of interest transferred.")
        try:
            out["part13"] = {pid: [k3_part13.build(**sched) for sched in v] for pid, v in p13.items()}
        except TypeError as exc:
            raise guided("Schedule K-3 (Form 1065)", "Part XIII", f"Part XIII: {exc}",
                "Give each Part XIII schedule transfer_date, percent or units, interest_type, "
                "corporate_transferor, subject_to_864c8 and assets.") from None
    if "part7" in k2:
        p7 = k2["part7"]
        if type(p7) is not dict or "rows" not in p7 or set(p7) - {"rows", "basis_adjustments"}:
            raise guided("Schedules K-2 and K-3 (Form 1065)", "Part VII",
                "k2 part7 needs rows (and may give basis_adjustments).",
                "Give k2 part7 with rows and, if any, basis_adjustments.")
        out["part7"] = k2_part7.schedules_k3(p7["rows"], k2["shares"], p7.get("basis_adjustments"))
    if "part8" in k2:
        if type(k2["part8"]) is not list or not k2["part8"]:
            raise guided("Schedules K-2 and K-3 (Form 1065)", "Part VIII",
                "k2 part8 is a list of Part VIII sheets, one for each CFC and separate category.",
                "Give k2 part8 as a non-empty list of sheets.")
        out["part8"] = [k2_part8.schedules_k3(sheet, k2["shares"]) for sheet in k2["part8"]]
    if "part9" in k2:
        out["part9"] = k2_part9.build(k2["part9"], k2["shares"])
    if "part10" in k2:
        p10 = k2["part10"]
        if type(p10) is not dict or set(p10) != {"items", "recipients"}:
            raise guided("Schedules K-2 and K-3 (Form 1065)", "Part X",
                "k2 part10 needs items and recipients (the foreign and pass-through partners).",
                "Give k2 part10 with exactly items and recipients.")
        out["part10"] = k2_part10.schedules_k3(p10["items"], k2["shares"], p10["recipients"])
    if "part1" in k2:
        # Part I check boxes with their attachments (2025 i1065s23, Part I; `k2k3.part_i`): k2 for Schedule K-2,
        # k3 for the boxes checked on each partner's Schedule K-3.
        from .k2k3 import part_i
        p1 = k2["part1"]
        if type(p1) is not dict or set(p1) - {"k2", "k3"} or type(p1.get("k3", {})) is not dict \
                or set(p1.get("k3", {})) - set(partners):
            raise guided("Schedules K-2 and K-3 (Form 1065)", "Part I",
                "k2 part1 takes k2 (Schedule K-2 boxes) and k3 ({partner: boxes}).",
                "Give k2 part1 with k2 and k3 keyed by partner.")
        out["part1"] = {"k2": part_i("K-2", p1.get("k2", {})),
                        "k3": {pid: part_i("K-3", boxes) for pid, boxes in p1.get("k3", {}).items()}}
    try:
        if "part11" in k2:
            out["part11"] = k3_parts_11_12_13.part11_schedules(**k2["part11"])
            if set(out["part11"]["k3"]) - set(partners):
                raise ValueError("Part XI units are held by partners outside the allocation.")
        if "part12" in k2:
            lines12 = k3_parts_11_12_13.part12(**k2["part12"])
            out["part12"] = {"lines": lines12, "6": k3_parts_11_12_13.part12_line6(lines12)}
    except (TypeError, ValueError) as exc:
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Parts XI-XII", f"Schedule K-2: {exc}",
            "Give part11 covered, units_outstanding, units_held, periods and reviewed, and part12 lines and "
            "reviewed.") from None
    return out


def check_line_9c(line_9c, part3):
    """Schedule K line 9c includes the unrecaptured section 1250 gain from the partnership's business assets,
    figured from Form 4797 Part III (2025 i1065, line 9c); gain from other entities can only add to it."""
    business = money(part3["unrecaptured_1250_business_assets"])
    if line_9c < business:
        raise guided("Schedule K (Form 1065)", "9c",
            f"Schedule K line 9c ({line_9c:.2f}) is less than the {business:.2f} unrecaptured section 1250 gain "
            "Form 4797 Part III shows for the partnership's business assets.",
            "Enter each partner's share in capital_gain_detail line 9c so the total is at least that amount.")


def _share(total, fractions):
    """Split total (cents, signed) by the partners' allocation fractions, exact to the cent: each
    share is rounded toward zero and the leftover cents go to the largest remainders."""
    from fractions import Fraction
    sign = -1 if total < ZERO else 1
    cents = int(abs(total) * 100)
    exact = {p: Fraction(cents) * f for p, f in fractions.items()}
    floor = {p: int(v) for p, v in exact.items()}
    order = sorted(fractions, key=lambda p: (-(exact[p] - floor[p]), p))
    for p in order[:cents - sum(floor.values())]:
        floor[p] += 1
    return {p: Decimal(sign * floor[p]) / 100 for p in fractions}


def _property_distributions(q, result, partners):
    """Schedule K line 19b and K-1 box 19 code C from the allocation's property distributions.

    2025 i1065 line 19b: distributions of property not on line 19a, codes B, C and G, at "the
    adjusted basis of the property to the partnership immediately before the distribution,
    taking into account any adjustments under section 732(d), 734(b), or 743(b)". The allocation
    scope already rules out section 737 property (code B), so every row is code C once the
    preparer confirms none went to a partner for services (code G) and each row's
    partnership_basis includes those adjustments."""
    rows = {p: result["owners"][p].get("property_distributions") for p in partners}
    if all(r is None for r in rows.values()):
        if "property_distributions_codes" in q:
            raise guided("Schedule K (Form 1065)", "19b",
                "property_distributions_codes is only for an allocation with property distributions.",
                "Remove property_distributions_codes, or add the property distributions to the allocation "
                "workpaper.")
        return None
    given = q.get("property_distributions_codes")
    if given != {"code": "C", "no_services_code_g": True, "basis_includes_732d_734b_743b": True}:
        raise guided("Schedule K (Form 1065)", "19b",
            "Property distributions need property_distributions_codes: code \"C\", "
            "no_services_code_g true and basis_includes_732d_734b_743b true.",
            "Confirm no property went to a partner for services and each partnership_basis includes section "
            "732(d), 734(b) and 743(b) adjustments, then give property_distributions_codes exactly as shown in "
            "the message.")
    return {p: sum((money(row["partnership_basis"]) for row in (rows[p] or [])), ZERO) for p in partners}


def _aar_line26(q):
    """Page 1 line 26, BBA AAR imputed underpayment: "Included on line 26 are any payments for the IU,
    estimated interest and estimated penalties" (2025 i1065, line 26). The IU comes from the reviewed
    section 6225 workpaper (`taxora/imputed_underpayment.py`); interest and penalties are entered, as the
    Instructions for Form 8082 have them figured (section 6233)."""
    given = q["aar_imputed_underpayment"]
    if type(given) is not dict or set(given) != {"workpaper", "digest", "estimated_interest", "estimated_penalties"}:
        raise guided("Form 1065", "26",
            "aar_imputed_underpayment needs workpaper, digest, estimated_interest and estimated_penalties.",
            "Give the reviewed imputed underpayment workpaper with its digest, and the interest and penalties.")
    from .imputed_underpayment import calculate as imputed
    iu = imputed(given["workpaper"], given["digest"])
    interest, penalties = money(given["estimated_interest"]), money(given["estimated_penalties"])
    if interest < ZERO or penalties < ZERO:
        raise guided("Form 1065", "26", "Estimated interest and penalties can't be negative.", "Enter zero or more.")
    amount = money(iu["imputed_underpayment"])
    return {"imputed_underpayment": iu, "estimated_interest": interest, "estimated_penalties": penalties,
            "line26": amount + interest + penalties}


def _flat_codes(q, with_types=False):
    """coded_lines as {line: {code: amount}}, adding up segments and taking the amount of a
    specially allocated code; _coded_lines checks the shape."""
    given = q.get("coded_lines") or {}
    pieces = [e.get("lines", {}) for e in given["by_segment"]] if type(given.get("by_segment")) is list else [given]
    out, types = {}, {}
    for lines in pieces:
        for line, codes in (lines.items() if type(lines) is dict else ()):
            for code, value in (codes.items() if type(codes) is dict else ()):
                v = value.get("amount", "0") if type(value) is dict else value
                try:
                    amount = (sum((money(str(t.get("amount"))) for t in v), ZERO) if type(v) is list
                              else money(str(v)))
                except (ValueError, AttributeError):
                    continue            # _coded_lines refuses it in words
                row = out.setdefault(line, {})
                row[code] = format(money(row.get(code, "0")) + amount, ".2f")
                if type(v) is list:
                    types.setdefault(line, []).extend(t.get("type") for t in v)
    return (out, types) if with_types else out


def _line_types(flat):
    """The type printed beside Schedule K lines 11, 13e, 15d, 15e and 15f: the K-1 code's caption
    for one code (or the one type given for it), else "See statement" (2025 i1065: identify the
    type on the dotted line, attach a statement for more than one)."""
    from .form1065_k1_codes import caption
    coded, given_types = flat
    out = {}
    for line in ("11", "13e", "15d", "15e", "15f"):
        codes = [c for c, v in coded.get(line, {}).items() if money(str(v)) != ZERO]
        named = [t for t in given_types.get(line, []) if t]
        if len(codes) == 1 and len(named) <= 1:
            out[line] = named[0] if named else caption(SPREAD_BOX[line] + codes[0])
        elif codes:
            out[line] = "See statement"
    return out


def _coded_lines(q, result, partners):
    """Optional coded_lines: Schedule K lines 11, 13b, 13d, 13e, 20b and 21 by K-1 code, shared
    out by each partner's allocation fraction (the same ratio the allocation uses for the
    boxes it carries). Returns (Schedule K totals, per-partner K-1 amounts by box key).

    Under the interim closing method (Regulations 1.706-4) each segment's items follow its own
    closed books, so coded_lines is {"by_segment": [{"start": ..., "lines": {line: {code: amount}}}]},
    one entry per segment in order, and each segment's amounts are shared by that segment's units.
    A code's amount may instead be {amount, units, agreement_source_id, reviewed}, a special
    allocation the partnership agreement makes (see _special_coded)."""
    if "coded_lines" not in q:
        return {}, {p: {} for p in partners}
    given = q["coded_lines"]
    from fractions import Fraction
    if "segments" in result:
        segs = result["segments"]
        if type(given) is not dict or set(given) != {"by_segment"} or type(given["by_segment"]) is not list \
                or len(given["by_segment"]) != len(segs):
            raise guided("Schedule K (Form 1065)", "11, 13b, 13d, 13e, 20b, 21",
                "Under the interim closing method coded_lines is given by segment, one entry per segment in order.",
                "Give coded_lines as by_segment: a list with one {start, lines} entry for each segment.")
        pieces = []
        for entry, seg in zip(given["by_segment"], segs):
            if type(entry) is not dict or set(entry) != {"start", "lines"} or entry["start"] != seg["start"]:
                raise guided("Schedule K (Form 1065)", "11, 13b, 13d, 13e, 20b, 21",
                    "Each coded_lines segment needs start and lines, with start matching its segment, in order.",
                    "Match each by_segment entry's start to the allocation's segment start, in segment order.")
            total_units = sum(seg["holdings"].values())
            pieces.append(({pid: Fraction(u, total_units) for pid, u in seg["holdings"].items()}, entry["lines"]))
    else:
        fractions = {}
        for pid, owner in result["owners"].items():
            f = owner["allocation_fraction"]
            fractions[pid] = Fraction(f["numerator"], f["denominator"])
        if sum(fractions.values()) != 1 or set(fractions) != set(partners):
            raise guided("Schedule K (Form 1065)", "11, 13b, 13d, 13e, 20b, 21",
                "coded_lines needs the partners' allocation fractions to add up to 1.",
                "Correct the allocation workpaper so the listed partners' allocation fractions add up to exactly 1.")
        pieces = [(fractions, given)]
    totals, per_partner = {}, {p: {} for p in partners}
    for fractions, lines in pieces:
        if type(lines) is not dict or set(lines) - set(SPREAD_CODES):
            raise guided("Schedule K (Form 1065)", "11, 13b, 13d, 13e, 20b, 21",
                "coded_lines takes Schedule K lines " + ", ".join(SPREAD_CODES) + ".",
                f"Remove any coded_lines key other than {', '.join(SPREAD_CODES)}.")
        for line, codes in lines.items():
            if type(codes) is not dict or not codes or set(codes) - set(SPREAD_CODES[line]):
                raise guided("Schedule K (Form 1065)", line,
                    f"coded_lines line {line} takes codes "
                    + ", ".join(c or "(none)" for c in SPREAD_CODES[line]) + ".",
                    f"Give coded_lines {line} a non-empty mapping that uses only the codes named in the message.")
            total = ZERO
            for code, value in codes.items():
                ratio = fractions
                if type(value) is dict:
                    value, ratio = _special_coded(value, line, code, fractions, result)
                if type(value) is list:
                    value = _typed_amount(value, line, code)
                elif line in ("15d", "15e") and money(str(value)) != ZERO:
                    raise guided("Schedule K (Form 1065)", line,
                        f"Schedule K line {line} needs the type of each credit (2025 i1065: identify it on the "
                        "dotted line, with a statement for more than one).",
                        f"Give coded_lines {line} code {code} as a list of {{type, amount}}.")
                amount = money(str(value))
                if line != "11" and amount < ZERO:
                    raise guided("Schedule K (Form 1065)", line,
                        f"Schedule K line {line} code {code or '(none)'} can't be negative.",
                        f"Enter zero or a positive amount for coded_lines {line} code {code or '(none)'}.")
                total += amount
                for pid, part in _share(amount, ratio).items():
                    if part != ZERO:
                        key = SPREAD_BOX[line] + code
                        per_partner[pid][key] = per_partner[pid].get(key, ZERO) + part
            totals[line] = totals.get(line, ZERO) + total
    return totals, per_partner


TYPED_CODES = {"11": ("ZZ",), "13e": ("ZZ",), "15d": ("F",), "15e": ("G",), "15f": ("ZZ",)}


# i4562 (2025), Who Must File: "complete and file Form 4562 if you are claiming any of the following", less the
# corporate-return item, which doesn't reach a partnership.
WHO_MUST_FILE = {
    "placed_in_service_2025": "depreciation for property placed in service during the 2025 tax year",
    "section179": "a section 179 expense deduction (which may include a carryover from a previous year)",
    "listed_property": "depreciation on any vehicle or other listed property (regardless of when it was placed "
                       "in service)",
    "vehicle_other_than_schedule_c": "a deduction for any vehicle reported on a form other than Schedule C",
    "amortization_begins_2025": "amortization of costs that begins during the 2025 tax year",
}


def _who_must_file(answers, tax_year=2025):
    """The reviewed Who Must File answers behind "Form 4562 not required": every item must be answered, and
    any one that applies makes the form required. The 2024 i4562 lists the same items for its own year."""
    items = WHO_MUST_FILE if tax_year == 2025 else {
        k.replace("2025", str(tax_year)): v.replace("2025", str(tax_year)) for k, v in WHO_MUST_FILE.items()}
    if type(answers) is not dict or set(answers) != set(items) \
            or any(type(v) is not bool for v in answers.values()):
        raise guided("Form 4562", "Who Must File", "who_must_file needs a true or false answer for each of "
                     + ", ".join(items) + ".", f"Answer each Who Must File item from the {tax_year} i4562.")
    for key, text in items.items():
        if answers[key]:
            raise guided("Form 4562", "Who Must File", f"Form 4562 is required: the partnership is claiming {text}.",
                         "Give depreciation as form4562_required true with the form4562 workpaper.")


def _typed_statements(q, coded_k1, partners):
    """K-1 statements for coded amounts given by type (2025 i1065 lines 15d and 15e, codes F and G, and
    code ZZ): one type gives code* with the amount, several give code* with STMT, and each partner's share
    is split among the types by their shares of the total, to the cent by largest remainder."""
    from fractions import Fraction
    given = q.get("coded_lines") or {}
    pieces = [e.get("lines", {}) for e in given["by_segment"]] if type(given.get("by_segment")) is list else [given]
    types = {}
    for lines in pieces:
        for line, codes in lines.items():
            for code, value in codes.items():
                v = value.get("amount") if type(value) is dict else value
                if type(v) is list:
                    row = types.setdefault((line, code), {})
                    for t in v:
                        row[t["type"].strip()] = row.get(t["type"].strip(), ZERO) + money(str(t["amount"]))
    out = {p: [] for p in partners}
    for (line, code), row in sorted(types.items()):
        total = sum(row.values(), ZERO)
        key = SPREAD_BOX[line] + code
        for p in sorted(partners):
            mine = coded_k1[p].get(key, ZERO)
            names = list(row)
            if total == ZERO:
                parts = [ZERO] * len(names)
            else:
                c = int(mine * 100)
                exact = [Fraction(c) * Fraction(int(row[n] * 100), int(total * 100)) for n in names]
                floor = [int(x) if x >= 0 else -int(-x) for x in exact]
                left = c - sum(floor)
                step = 1 if left > 0 else -1
                for i in sorted(range(len(names)), key=lambda i: -abs(exact[i] - floor[i]))[:abs(left)]:
                    floor[i] += step
                parts = [Decimal(v) / 100 for v in floor]
            out[p].append({"box": SPREAD_BOX[line], "code": code + "*",
                           "entry": f"{mine:.2f}" if len(names) == 1 else "STMT",
                           "types": [{"type": n, "amount": f"{v:.2f}"} for n, v in zip(names, parts)]})
    return {p: v for p, v in out.items() if v}


def _typed_amount(value, line, code):
    """A coded amount given as types: [{type, amount}] (lines 15d and 15e, and code ZZ), summed."""
    if code not in TYPED_CODES.get(line, ()) or not value:
        raise guided("Schedule K (Form 1065)", line,
            f"Only " + ", ".join(f"line {ln} code {'/'.join(c)}" for ln, c in TYPED_CODES.items())
            + " take a list of types.",
            f"Enter coded_lines {line} code {code} as one amount.")
    total = ZERO
    for t in value:
        if type(t) is not dict or set(t) != {"type", "amount"} or type(t["type"]) is not str or not t["type"].strip():
            raise guided("Schedule K (Form 1065)", line,
                f"Each type on line {line} code {code} needs type (a description) and amount.",
                "Give each entry as {type, amount}.")
        total += money(str(t["amount"]))
    return format(total, ".2f")


def _special_coded(value, line, code, fractions, result):
    """A coded amount the partnership agreement allocates specially: {amount, units,
    agreement_source_id, reviewed}. The units name the sharing ratio among partners who hold an
    interest (in the segment, under the interim closing method); whether the allocation has
    substantial economic effect under section 704(b) is the reviewed attestation."""
    from fractions import Fraction
    where = f"{line} code {code or '(none)'}"
    if set(value) != {"amount", "units", "agreement_source_id", "reviewed"}:
        raise guided("Schedule K (Form 1065)", line,
            f"A specially allocated coded_lines amount ({where}) needs amount, units, agreement_source_id and reviewed.",
            "Give exactly those four entries, or enter a plain amount shared by the allocation fractions.")
    if value["reviewed"] is not True:
        raise guided("Schedule K (Form 1065)", line,
            f"The special allocation of {where} must be reviewed against the partnership agreement (section 704(b)).",
            "Review the special allocation and set reviewed to true.")
    if type(value["agreement_source_id"]) is not str or not value["agreement_source_id"].strip():
        raise guided("Schedule K (Form 1065)", line,
            f"The special allocation of {where} needs the agreement it comes from.",
            "Enter agreement_source_id naming the partnership agreement provision.")
    if "interest_periods" in result:
        raise guided("Schedule K (Form 1065)", line,
            f"A special allocation of {where} in a year of varying interests under the proration method is not built.",
            "Enter the amount without units, or figure this allocation outside the package.")
    units = value["units"]
    if type(units) is not dict or not units or set(units) - set(fractions) \
            or not all(type(u) is int and not isinstance(u, bool) and u >= 0 for u in units.values()) \
            or not sum(units.values()):
        raise guided("Schedule K (Form 1065)", line,
            f"Special allocation units for {where} must be whole numbers for partners holding an interest, "
            "with a positive total.",
            "Give units only for partners holding an interest (in that segment), as whole numbers.")
    total = sum(units.values())
    return value["amount"], {pid: Fraction(u, total) for pid, u in units.items()}


def _amt_items(q, partners):
    """Optional reviewed K-1 box 17 codes B-F per partner (2025 i1065, lines 17b-17f).

    Taxora does not compute AMT gain, depletion or oil and gas items yet, so the preparer enters
    each partner's share. Nonzero codes D and E need the partner's separate oil and gas and geothermal
    amounts (oil_gas_geothermal), which add up to them and make the partner's statement; 17b, 17c and 17f
    are adjustments and can be negative. Line 17f needs a statement that shows the type of item
    ("other_items_type"), and the K-1 shows code F with an asterisk.
    """
    if "amt_items" not in q:
        return None, None, {}
    given = q["amt_items"]
    if type(given) is not dict or set(given) - {"oil_gas_geothermal"} != {"entered_by", "partners", "other_items_type"}:
        raise guided("Schedule K-1 (Form 1065)", "17",
            "amt_items needs entered_by, partners and other_items_type (and oil_gas_geothermal for codes D and E).",
            "Give amt_items with exactly entered_by, partners and other_items_type, plus oil_gas_geothermal if "
            "codes D or E aren't zero.")
    rows = _entered({"amt_items": {k: given[k] for k in ("entered_by", "partners")}}, "amt_items", partners,
                    tuple(AMT_ITEMS), signed=True)
    # 2025 i1065, lines 17d and 17e: "Figure the amounts for lines 17d and 17e separately for oil and gas
    # properties that aren't geothermal deposits and for all properties that are geothermal deposits. Give each
    # partner a statement that shows the separate amounts". Code D is gross income, code E deductions.
    split = given.get("oil_gas_geothermal")
    for pid, row in rows.items():
        if row["17D"] < ZERO or row["17E"] < ZERO:
            raise guided("Schedule K (Form 1065)", "17d and 17e", f"Partner {pid}: codes D and E are amounts of "
                "zero or more (gross income and deductions).", "Enter codes 17D and 17E as positive amounts.")
        if (row["17D"] != ZERO or row["17E"] != ZERO) and (type(split) is not dict or pid not in split):
            raise guided("Schedule K (Form 1065)", "17d and 17e",
                f"Partner {pid} has oil, gas or geothermal AMT amounts (17d, 17e), so its statement needs the "
                "separate oil and gas and geothermal amounts (oil_gas_geothermal).",
                "Give amt_items oil_gas_geothermal for the partner: oil_gas and geothermal, each with gross_income "
                "and deductions.")
    statements = {}
    if split is not None:
        if type(split) is not dict or set(split) - set(partners):
            raise guided("Schedule K-1 (Form 1065)", "17", "oil_gas_geothermal is keyed by partner.",
                         "Key oil_gas_geothermal by the allocation's partner ids.")
        for pid, parts in split.items():
            if type(parts) is not dict or set(parts) != {"oil_gas", "geothermal"} or any(
                    type(parts[k]) is not dict or set(parts[k]) != {"gross_income", "deductions"} for k in parts):
                raise guided("Schedule K-1 (Form 1065)", "17d and 17e",
                    f"Partner {pid}'s oil_gas_geothermal needs oil_gas and geothermal, each with gross_income and "
                    "deductions.", "Give both groups with both amounts (0 if none).")
            amounts = {k: {c: money(str(parts[k][c])) for c in ("gross_income", "deductions")} for k in parts}
            if any(v < ZERO for g in amounts.values() for v in g.values()):
                raise guided("Schedule K-1 (Form 1065)", "17d and 17e", f"Partner {pid}: amounts are zero or more.",
                             "Enter positive amounts.")
            if amounts["oil_gas"]["gross_income"] + amounts["geothermal"]["gross_income"] != rows[pid]["17D"] or \
                    amounts["oil_gas"]["deductions"] + amounts["geothermal"]["deductions"] != rows[pid]["17E"]:
                raise guided("Schedule K-1 (Form 1065)", "17d and 17e",
                    f"Partner {pid}: the oil and gas and geothermal amounts must add up to codes D and E.",
                    "Make the gross income amounts add up to code D and the deductions to code E.")
            statements[pid] = amounts

    kind = given["other_items_type"]
    has_f = any(row["17F"] != ZERO for row in rows.values())
    if has_f and (type(kind) is not str or not kind.strip()):
        raise guided("Schedule K (Form 1065)", "17f",
            "Line 17f needs other_items_type: the type of other AMT item for its statement.",
            "Set amt_items other_items_type to the type of the line 17f item.")
    if not has_f and kind is not None:
        raise guided("Schedule K (Form 1065)", "17f",
            "other_items_type is only for a nonzero line 17f; give null.",
            "Set amt_items other_items_type to null, or enter the line 17f amounts.")
    return rows, (kind.strip() if has_f else None), statements


def _investment_income(q, result, partners, coded_k1=None):
    """K-1 box 20 codes A and B per partner (2025 i1065 p. 51, lines 20a and 20b).

    Line 20a is "the investment income included on Schedule K, lines 5, 6a, 7, and 11"; line 20b
    is investment expenses other than interest. Code B is each partner's share of line 20b from
    coded_lines (zero without it). Code A defaults to each partner's share of lines 5, 6a and 7
    plus a positive share of line 11 code A (other portfolio income). Not all of that need be investment income ("Generally, investment income and
    investment expenses don't include any income or expenses from a passive activity"), so an
    entered investment_income may give less, from zero up to that share (IRS ATS scenario 3 reports
    6,401 of 14,225 interest).
    """
    out = {}
    for pid in partners:
        boxes = result["owners"][pid]["box_candidates"]
        coded = (coded_k1 or {}).get(pid, {})
        share = sum((money(str(boxes.get(k, "0"))) for k in PORTFOLIO_LINES), ZERO)
        share += max(ZERO, coded.get("11A", ZERO))
        if share < ZERO:
            raise guided("Schedule K (Form 1065)", "20a",
                f"Partner {pid}'s share of Schedule K lines 5, 6a and 7 is negative.",
                f"Review the lines 5, 6a, 7 and 11A amounts for partner {pid} in the allocation and coded_lines; their total is negative.")
        out[pid] = {"20A": share, "20B": coded.get("20B", ZERO)}
    given = _entered(q, "investment_income", partners, tuple(INVESTMENT))
    if given is not None:
        for pid, row in given.items():
            if row["20B"] != out[pid]["20B"] or not ZERO <= row["20A"] <= out[pid]["20A"]:
                raise guided("Schedule K (Form 1065)", "20a and 20b",
                    "investment_income code A must be from zero up to each partner's share of "
                    "Schedule K lines 5, 6a, 7 and line 11 code A, and code B must be the "
                    "partner's share of line 20b.",
                    "Reduce investment_income code A to within the partner's lines 5, 6a, 7 and 11A share and "
                    "set code B to the coded_lines line 20b share, or remove investment_income.")
        out = given
    return out


def schedule_k_from_allocation(result, other_lines, checkboxes=None, entered=None, types=None, tax_year=2025):
    """Return (Schedule K model, review notes) from an allocation result.

    entered adds reviewed amounts the allocation does not carry (Schedule K lines 14a-14c
    from the self_employment input); those lines must then be zero in other_lines.
    """
    candidates = result["schedule_k_candidates"]
    unknown = set(candidates) - set(DIRECT) - NOT_ON_K
    if unknown:
        raise guided("Schedule K (Form 1065)", str(sorted(unknown)[0]),
            f"Allocation Schedule K item {sorted(unknown)[0]} has no Schedule K line in this path.",
            "Remove that item from the allocation workpaper; this return path has no Schedule K line for it.")
    if type(other_lines) is not dict or set(other_lines) != set(OTHER_LINES):
        raise guided("Schedule K (Form 1065)", "other lines",
            "schedule_k_other_lines needs exactly these lines: " + ", ".join(OTHER_LINES) + ".",
            "Give schedule_k_other_lines every line named in the message, with 0 where there is no amount, and "
            "no others.")
    amounts = {}
    for key, line in DIRECT.items():
        if key in candidates:
            amounts[line] = amounts.get(line, ZERO) + money(candidates[key])
    for line, value in other_lines.items():
        amount = money(value)
        if line not in ("3a", "3b") and amount != ZERO:
            raise guided("Schedule K (Form 1065)", line,
                f"Schedule K line {line} is not built in the return path yet; it must be zero.",
                f"Set schedule_k_other_lines {line} to 0; a nonzero amount there cannot be prepared in this path.")
        amounts[line] = amount
    for line, amount in (entered or {}).items():
        if amounts.get(line, ZERO) != ZERO:
            raise guided("Schedule K (Form 1065)", line,
                f"Schedule K line {line} is given twice.",
                f"Set schedule_k_other_lines {line} to 0; the amount for that line already comes from another input.")
        amounts[line] = amount
    notes = []
    model = schedule_k({k: f"{v:.2f}" for k, v in amounts.items()}, types=types, checkboxes=checkboxes,
                       tax_year=tax_year)
    return model, notes


def _dollars(amount):
    return f"${amount:,.2f}" if amount >= ZERO else f"-${-amount:,.2f}"


def _line4_routing(q, page1_inputs, tax_year=2025):
    """Checks for the page 1 line 4 amounts that go elsewhere (2025 i1065, line 4).

    A PTP's ordinary income (loss) goes "separately on Schedule K, line 11, and in box 11 of
    Schedule K-1 using code ZZ"; rental real estate income (loss) goes on "Form 8825, line 22a";
    other rental activity and portfolio income (loss) go on Schedules K and K-1. Taxora can't tell
    which part of an entered Schedule K line came from a lower-tier entity, so a route it can't
    match is listed for review rather than refused."""
    given = page1_inputs.get("other_pass_through_inputs")
    if not given:
        return []
    from .form1065_other_pass_through import compute_line4
    line4 = compute_line4(**given, tax_year=tax_year)
    routed = line4["routed"]
    items = []
    ptp = sum((r["amount"] for r in routed["schedule_k_11_zz"]), ZERO)
    if ptp != ZERO:
        zz = _flat_codes(q).get("11", {}).get("ZZ")
        if zz is None:
            items.append(f"Page 1 line 4 sources include {_dollars(ptp)} of PTP ordinary income (loss), which goes on "
                         "Schedule K line 11 code ZZ; coded_lines has no line 11 code ZZ amount.")
        else:
            items.append(f"Check that Schedule K line 11 code ZZ ({_dollars(money(str(zz)))}) includes the "
                         f"{_dollars(ptp)} of PTP ordinary income (loss) from the page 1 line 4 sources.")
    given8825 = q.get("form8825") or {}
    listed = {}
    for row in given8825.get("pass_through_items", []) if type(given8825) is dict else []:
        if type(row) is dict and type(row.get("ein")) is str:
            listed[row["ein"]] = listed.get(row["ein"], ZERO) + money(str(row.get("amount", "0")))
    for r in routed["form8825_22a"]:
        if listed.get(r["ein"]) != r["amount"]:
            items.append(f"Rental real estate income (loss) of {_dollars(r['amount'])} from {r['name']} goes on Form 8825 "
                         f"line {line4['form8825_line']}; the Form 8825 pass-through items don't show that amount for its EIN.")
    for r in routed["schedule_k_3a"]:
        items.append(f"Check that Schedule K line 3a includes the {_dollars(r['amount'])} of other rental income (loss) "
                     f"from {r['name']}.")
    for r in routed["schedule_k_portfolio"]:
        items.append(f"Check that Schedule K line {r['line']} includes the {_dollars(r['amount'])} of portfolio income "
                     f"(loss) from {r['name']}.")
    return items


def build(q, *, tax_year=2025):
    """Return the assembled return set and its gates (tax year 2025 by default).

    The 2024 Form 1065 return set uses the verified 2024 printed forms: page 1
    lines 1a-32 (2024 line 32 is the single overpayment line), Schedule K (same
    amount lines; line 16 is one checkbox), Schedule K-1 (same boxes), Schedule B
    (same questions 1-33; 24b $30 million and 25/8/16a 2024 wording), and
    Schedules L, M-1 and M-2.  The fixed unchanged-roster allocation is supported
    for 2024; varying interests, Form 8825, Schedule D, the Form 4562 workpaper,
    self-employment worksheet, K-2/K-3 and the domestic filing exception are
    refused for 2024 because their workpapers pin 2025 sources.
    """
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise guided("Form 1065", "tax year",
            "Form 1065 return set supports tax years 2024 and 2025.",
            "Set tax_year to 2024 or 2025.")
    if type(q) is not dict or not ROOT <= set(q) or set(q) - ROOT - OPTIONAL:
        raise guided("Form 1065", "return input",
            "The Form 1065 return input has missing or unknown parts.",
            "Give every required part of the return input and remove any part the return path does not define.")
    if tax_year == 2024:
        # The inputs below follow 2025 forms, instructions or revisions (added 2026-12-24 and before) and
        # haven't been checked against the 2024 ones, so a 2024 return refuses them rather than apply 2025 rules.
        # Compared with the 2024 forms on 2026-12-24 and opened: Form 3800 Part III (same lines; 2025 adds item B),
        # line 27's statement and Form 4562 Part VI amortization (taxora.form4562_amortization supports 2024).
        blocked = sorted(set(q) & {"header_print"})
        if blocked:
            raise guided("Form 1065", "tax year",
                "Tax year 2024 does not support these 2025-pinned inputs: " + ", ".join(blocked)
                + ". Leave them out of a 2024 return.",
                f"Remove {', '.join(blocked)} from the 2024 return input.")
    page1_inputs = _need(q, "page1", dict)
    part3_4797 = None
    if "form4797_part3" in q:
        # Form 4797 Part III for the partnership: lines 31 and 32 go to Form 4797 lines 13 and 6, and the
        # unrecaptured section 1250 gain from business assets is part of Schedule K line 9c (2025 i1065, line 9c).
        from . import form4797_part3
        given = q["form4797_part3"]
        if type(given) is not dict or set(given) != {"workpaper", "digest"} or type(given["workpaper"]) is not dict \
                or given["workpaper"].get("filer") != "partnership":
            raise guided("Form 4797", "Part III",
                "form4797_part3 needs the reviewed workpaper (filer partnership) and its digest.",
                "Give form4797_part3 with exactly workpaper and digest, and set the workpaper's filer to partnership.")
        part3_4797 = form4797_part3.calculate(given["workpaper"], given["digest"])
        if part3_4797["tax_year"] != tax_year:
            raise guided("Form 4797", "Part III", "Form 4797 Part III tax year must match the return.",
                f"Use a Part III workpaper for tax year {tax_year}.")
        if money(part3_4797["form_4684_line_33"]) != ZERO:
            raise guided("Form 4797", "Part III",
                "Form 4797 Part III casualty gains go to Form 4684 line 33, which this return path doesn't join.",
                "Remove the casualty gain property from form4797_part3.")
        raw_4797 = page1_inputs.get("form4797_inputs")
        if type(raw_4797) is not dict:
            raise guided("Form 4797", "Parts I and II", "Form 4797 Part III needs form4797_inputs for Parts I and II.",
                "Add page1 form4797_inputs alongside form4797_part3.")
        merged = dict(raw_4797)
        for key, source in (("line6", part3_4797["form_4797_line_6"]), ("line13", part3_4797["form_4797_line_13"])):
            if merged.get(key) is not None and money(str(merged[key])) not in (ZERO, money(source)):
                raise guided("Form 4797", key, f"Form 4797 {key} comes from the Part III workpaper; don't enter it too.",
                    f"Remove {key} from form4797_inputs, or make it equal the Part III amount.")
            merged[key] = source
        page1_inputs = dict(page1_inputs, form4797_inputs=merged)
    extras = None
    support_q = q
    if "form4562_amortization" in q:
        extras = form4562_amortization.return_wiring(q["form4562_amortization"], tax_year=tax_year)
        line44 = money(extras["line44"])
        if line44 != ZERO:
            given_items = q.get("other_deductions")
            if given_items is not None and type(given_items) is not list:
                raise guided("Form 1065", "21",
                    "other_deductions must be a list of line 21 items.",
                    "Give other_deductions as a list of line 21 items.")
            items = list(given_items or [])
            reference = f"Form 4562 ({tax_year}) Part VI line 44"
            if any(isinstance(row, dict) and row.get("source_reference") == reference for row in items):
                raise guided("Form 1065", "21",
                    "other_deductions already lists the Form 4562 Part VI line 44 amortization.",
                    "Remove the Form 4562 Part VI line 44 row from other_deductions; form4562_amortization adds "
                    "it.")
            items.append({"description": "Amortization from Form 4562 Part VI", "source_reference": reference,
                          "amount": extras["line44"], "allowable_trade_or_business": True,
                          "reported_elsewhere": False})
            support_q = dict(q, other_deductions=items)
    page1_values = compute_page1(tax_year=tax_year, **page1_inputs)
    aar = _aar_line26(q) if "aar_imputed_underpayment" in q else None
    joined = {"26": aar["line26"]} if aar else {}
    lookback = None
    if "form_8697" in q:
        # Line 24: "Interest due under the look-back method for completed long-term contracts. For
        # partnerships that aren't closely held, attach Form 8697" (2025 i1065); Form 8697 Part II line 11.
        from .form8697_smim import part2 as form8697_part2
        given = q["form_8697"]
        if type(given) is not dict or set(given) != {"years", "held_by_individuals", "filing_year_due_date"}:
            raise guided("Form 8697", "Part II", "form_8697 needs years, held_by_individuals and filing_year_due_date.",
                "Give the Form 8697 Part II inputs.")
        lookback = form8697_part2(**given)
        if tax_year == 2024:
            lookback = dict(lookback, source=LOOKBACK_2018)
        joined["24"] = lookback["11"]
    forecast = None
    if "form_8866" in q:
        # Line 25: look-back interest for property under the income forecast method; "For partnerships that
        # aren't closely held, attach Form 8866" (2025 i1065); Form 8866 line 10.
        from .form8866_passthrough import passthrough as form8866
        given = q["form_8866"]
        if type(given) is not dict or set(given) != {"years", "held_by_individuals", "recomputation_year_due_date"}:
            raise guided("Form 8866", "2-10", "form_8866 needs years, held_by_individuals and "
                "recomputation_year_due_date.", "Give the Form 8866 inputs.")
        forecast = form8866(**given)
        if tax_year == 2024:
            forecast = dict(forecast, source=LOOKBACK_2018)
        joined["25"] = forecast["10"]
    other_taxes = None
    if "other_taxes_statement" in q:
        # Line 27: "Enter the amount on this line and attach a statement identifying the purpose of the
        # payment" (2025 i1065, line 27), for example a PWA penalty from Form 4255.
        items = q["other_taxes_statement"]
        if type(items) is not list or not items or any(
                type(i) is not dict or set(i) != {"purpose", "amount"} or type(i["purpose"]) is not str
                or not i["purpose"].strip() for i in items):
            raise guided("Form 1065", "27", "other_taxes_statement lists each payment's purpose and amount.",
                "Give a list of {purpose, amount}.")
        amounts = [money(str(i["amount"])) for i in items]
        if any(a <= ZERO for a in amounts):
            raise guided("Form 1065", "27", "Each other-taxes payment is more than zero.", "Enter positive amounts.")
        other_taxes = {"items": [{"purpose": i["purpose"], "amount": a} for i, a in zip(items, amounts)],
                       "total": sum(amounts, ZERO)}
        joined["27"] = other_taxes["total"]
    part3_3800 = None
    if "form3800_part3" in q:
        # Line 29: "Report the gross elective payment election amount from column (h) of Form 3800,
        # Part III, line 6" (2025 i1065, line 29).
        from .form3800_part3_carryforward import part_iii_detail
        given = q["form3800_part3"]
        if type(given) is not dict or set(given) != {"items"}:
            raise guided("Form 3800", "Part III", "form3800_part3 needs items (the Part III detail).",
                "Give form3800_part3 as {\"items\": [...]}.")
        part3_3800 = part_iii_detail(given["items"])
        joined["29"] = part3_3800["totals"]["6"]["h"]
    page1 = build_page1_print(page1_inputs, q.get("page1_attachments"), _need(q, "tax_payment", dict),
                              joined=joined or None,
                              tax_year=tax_year)

    page1_text, page1_open, page1_support = _page1_support(support_q, dict(page1_values, **{"16a": money(page1_inputs["depreciation_16a"])}),
                                                           tax_year=tax_year)
    if extras is not None:
        if extras["part_vi"] is not None:
            page1_text.append(f"Form 4562 ({tax_year}) Part VI line 44, amortization: "
                              f"{money(extras['line44']):.2f} (page 1 line 21 other deductions)")
        if extras["section_c"] is not None:
            sc = extras["section_c"]
            page1_text.append(f"Form 4562 ({tax_year}) Part V Section C exceptions: "
                              f"{', '.join(sc['exceptions']) or 'none'}")
        page1_support["form4562_amortization"] = extras

    alloc = _need(q, "allocation", dict)
    if set(alloc) != {"workpaper", "digest"}:
        raise guided("Schedule K-1 (Form 1065)", "allocation",
            "allocation needs the reviewed workpaper and its digest.",
            "Give allocation as exactly the reviewed workpaper and its digest.")
    workpaper = alloc["workpaper"]
    result = allocate(workpaper, alloc["digest"])
    if money(workpaper["page1_line23"]["amount"]) != page1_values["23"]:
        raise guided("Form 1065", "23",
            "The allocation's page 1 line 23 does not equal the computed page 1 line 23.",
            "Set the allocation workpaper's page1_line23 amount to the computed page 1 line 23, or correct the "
            "page1 inputs, then recompute the digest.")

    head = build_header(_need(q, "header", dict), tax_year=tax_year)
    partners = set(result["owners"])
    if set(head["partners"]) != partners:
        raise guided("Form 1065", "item I",
            "Header item I partners must be the allocation's partners.",
            "Make header partners and the allocation workpaper list the same partner ids.")
    header_print = None
    if "header_print" in q:
        # Print-only page 1 inputs (tax year dates, split address, item K, direct deposit). They are
        # validated with the same rules the PDF filler uses and carried in forms["header_print"].
        from .form1065_pdf import _header_print_fields
        if type(q["header_print"]) is not dict:
            raise guided("Form 1065", "page 1 header",
                "header_print must be a mapping of the print-only page 1 inputs.",
                "Give header_print as a mapping of field names to values, or remove it.")
        _header_print_fields(q["header_print"])
        header_print = dict(q["header_print"])

    b = _need(q, "schedule_b", dict)
    if not {"answers", "question_10"} <= set(b) or set(b) - {"answers", "question_10", "partnership_representative"} \
            or type(b["question_10"]) is not dict:
        raise guided("Schedule B (Form 1065)", "1-33",
            "schedule_b needs answers and question_10 (and may give partnership_representative).",
            "Give schedule_b with answers and question_10 (a mapping); partnership_representative is the only "
            "other key allowed.")
    sched_b = build_schedule_b(b["answers"], question_10(**b["question_10"]), tax_year=tax_year)
    sched_b["partnership_representative"] = partnership_representative(b.get("partnership_representative"), sched_b)
    form8804 = None
    if "form_8804" in q:
        # Schedule B question 14: "Does the partnership have any foreign partners? If 'Yes,' enter the
        # number of Forms 8805 ... filed for this partnership" (2025 Form 1065); one Form 8805 for each
        # foreign partner in the Form 8804 workpaper.
        given = q["form_8804"]
        if type(given) is not dict or set(given) != {"workpaper", "digest"}:
            raise guided("Form 8804", "Part III", "form_8804 needs the reviewed workpaper and its digest.",
                "Give form_8804 with exactly workpaper and digest.")
        form8804 = form8804_module.calculate(given["workpaper"], given["digest"])
        if form8804["tax_year"] != tax_year:
            raise guided("Form 8804", "tax year", "The Form 8804 workpaper's tax year must be the return's.",
                f"Set the Form 8804 workpaper tax_year to {tax_year}.")
        unknown = sorted({f["partner_id"] for f in form8804["forms_8805"]} - set(partners))
        if unknown:
            raise guided("Form 8804", "Forms 8805",
                f"Form 8805 partner {unknown[0]} isn't a partner in this return.",
                "Use the allocation's partner ids in the Form 8804 workpaper.")
        if not sched_b["answers"]["14"] or sched_b["answers"]["14_forms_8805"] != form8804["number_of_forms_8805"]:
            raise guided("Schedule B (Form 1065)", "14",
                f"Form 8804 is given with {form8804['number_of_forms_8805']} Forms 8805, so Schedule B question 14 "
                "is Yes with that number.", "Answer question 14 Yes and enter the number of Forms 8805.")
    form8996 = None
    if "form_8996" in q:
        # Schedule B question 25 gives the Form 8996 line 15 amount (2025 Form 1065, Schedule B question 25).
        if not sched_b["answers"]["25"] or sched_b["answers"]["25_amount"] is None:
            raise guided("Schedule B (Form 1065)", "25",
                "Form 8996 is given, so Schedule B question 25 is Yes with the Form 8996 line 15 amount.",
                "Answer question 25 Yes and enter 25_amount.")
        try:
            form8996 = form8996_module.calculate(**q["form_8996"])
        except TypeError as exc:
            raise guided("Form 8996", "Parts II-VI", f"Form 8996: {exc}",
                "Give form_8996 with part5, part6, line8_total_assets_6m, line11_total_assets_ye and, "
                "below 0.90, months.") from None
        if money(sched_b["answers"]["25_amount"]) != form8996["lines"]["15"]:
            raise guided("Schedule B (Form 1065)", "25",
                f"Schedule B question 25 ({sched_b['answers']['25_amount']}) must equal Form 8996 line 15 "
                f"({form8996['lines']['15']}).", "Enter the Form 8996 line 15 amount on question 25.")

    k2k3 = None
    k2k3_notes = []
    if "k2k3_exception" in q:
        if type(q["k2k3_exception"]) is dict and q["k2k3_exception"].get("tax_year") != tax_year:
            raise guided("Schedules K-2 and K-3 (Form 1065)", "domestic filing exception",
                "The domestic filing exception's tax year must be the return's.",
                f"Set k2k3_exception tax_year to {tax_year}.")
        k2k3 = domestic_filing_exception(q["k2k3_exception"])
        if {p["partner_id"] for p in q["k2k3_exception"]["partners"]} != partners:
            raise guided("Schedule K (Form 1065)", "16b",
                "The K-2/K-3 domestic filing exception must list the allocation's partners.",
                "List in k2k3_exception partners exactly the partners in the allocation workpaper.")
        if not k2k3["exception_met"] and "k2" not in q:
            k2k3_notes.append("Schedules K-2 and K-3 must be filed (the domestic filing exception is not met); "
                              "their parts aren't given (k2).")
        elif k2k3["schedule_k3_due"]:
            k2k3_notes.append("A partner asked for Schedule K-3 after the 1-month date; it is due to them "
                              "separately and is not built here.")
    else:
        k2k3_notes.append("Whether Schedules K-2 and K-3 are required (domestic filing exception) is not given.")
    met = k2k3 is not None and k2k3["exception_met"]
    try:
        if "k2" in q and tax_year == 2024:
            _k2_2024_lines(q["k2"])
            k2k3_notes.append(K2_2024_NOTE)
        k2k3_parts = _k2k3_parts(q, partners, result) if "k2" in q else None
    except (WorkpaperError, DiagnosticError):
        raise
    except (TypeError, ValueError) as exc:
        # Some K-3 part modules raise a plain error; give it the form, line and fix every refusal carries.
        raise guided("Schedules K-2 and K-3 (Form 1065)", "k2", f"Schedule K-2/K-3: {exc}",
            "Correct the k2 input the message names.") from None
    if k2k3_parts is not None:
        k2k3_notes.append("Schedules K-2 and K-3 Parts II, III, V and VI are figured where given; the "
                          "other parts (I, IV and VII-XIII) are entered or not built.")
    se_given = _self_employment(q, partners)
    se_sheet = _se_worksheet(q, result, page1_values) if "self_employment_worksheet" in q else None
    if se_sheet is not None:
        if se_given is not None:
            raise guided("Schedule K (Form 1065)", "14a",
                "Give self_employment or self_employment_worksheet, not both.",
                "Remove either self_employment or self_employment_worksheet.")
        se_given = {p: se_sheet["partners"].get(p, {c: ZERO for c in SE_CODES}) for p in partners}
    se_totals = {line: sum((se_given[p][code] for p in se_given), ZERO)
                 for code, line in SE_CODES.items()} if se_given else {}
    gain_given = _entered(q, "capital_gain_detail", partners, GAIN_DETAIL)
    if part3_4797 is not None:
        check_line_9c(sum((gain_given[p]["9c"] for p in gain_given), ZERO) if gain_given else ZERO, part3_4797)
    if gain_given:
        se_totals.update({line: sum((gain_given[p][line] for p in gain_given), ZERO) for line in GAIN_DETAIL})
    coded_totals, coded_k1 = _coded_lines(q, result, partners)
    invest_given = _investment_income(q, result, partners, coded_k1)
    amt_given = _entered(q, "amt_depreciation", partners, ("17A",), signed=True)
    if amt_given:
        se_totals["17a"] = sum((amt_given[p]["17A"] for p in amt_given), ZERO)
    amt_assets = amt_depreciation_assets(q, "Schedule K (Form 1065)", "17a", tax_year)
    amt_entered = sum((amt_given[p]["17A"] for p in amt_given), ZERO) if amt_given is not None else None
    if amt_assets is not None and amt_given is not None and amt_entered != amt_assets["adjustment"]:
        raise guided("Schedule K (Form 1065)", "17a",
            f"Line 17a entered as {amt_entered} doesn't match {amt_assets['adjustment']} figured from the "
            "asset list (regular tax minus AMT depreciation).",
            "Correct the partners' amt_depreciation amounts or the asset list so they agree.")
    amt_items, amt_type, amt_statements = _amt_items(q, partners)
    if amt_items:
        se_totals.update({line: sum((amt_items[p][code] for p in amt_items), ZERO)
                          for code, line in AMT_ITEMS.items()})
    if any(v != ZERO for row in invest_given.values() for v in row.values()):
        se_totals.update({line: sum((invest_given[p][code] for p in invest_given), ZERO)
                          for code, line in INVESTMENT.items()})
    prop_given = _property_distributions(q, result, partners)
    if prop_given is not None:
        se_totals["19b"] = sum(prop_given.values(), ZERO)
    for line, total in coded_totals.items():
        if line == "20b" and se_totals.get("20b") == total:
            continue  # carried through investment_income code B
        if line in se_totals:
            raise guided("Schedule K (Form 1065)", line,
                f"Schedule K line {line} is given twice.",
                f"Give Schedule K line {line} from one input only; remove it from coded_lines or from the other input that supplies it.")
        se_totals[line] = total
    k_model, notes = schedule_k_from_allocation(result, _need(q, "schedule_k_other_lines", dict),
                                                {"16b": True} if met and tax_year == 2025 else None, se_totals,
                                                _line_types(_flat_codes(q, with_types=True)), tax_year=tax_year)
    notes = notes + k2k3_notes
    k_values = k_model["values"]
    net_income = analysis(k_model, _need(q, "net_income_analysis", dict))
    form8990 = None
    if "form_8990" in q:
        form8990 = form1065_interest.figure(
            q["form_8990"], analysis_line1=net_income["line1"], k4c=k_values["4c"] or ZERO,
            page1_line15=page1_values["15"], k13e_code_k=money(str(_flat_codes(q).get("13e", {}).get("K", "0"))),
            partners=partners, line11_default=page1_values["16c"] + page1_values["17"], tax_year=tax_year)

    open_items = list(notes) + page1_open + _line4_routing(q, page1_inputs, tax_year)
    prep = check_preparer(q["preparer"]) if "preparer" in q else None
    whole = q.get("whole_dollars", False)
    if type(whole) is not bool:
        raise guided("Form 1065", "whole_dollars",
            "whole_dollars must be true or false.",
            "Set whole_dollars to true or false.")
    if prep is None:
        open_items.append("Say who prepared the return: the paid preparer's details and whether the IRS may "
                          "discuss the return with them, or none (preparer.paid_preparer null).")
    if sched_b["partnership_representative_required"] and sched_b["partnership_representative"] is None:
        open_items.append("Schedule B question 33 is No, so the Designation of Partnership Representative "
                          "(page 4) is needed: give schedule_b.partnership_representative.")
    if "section179" in page1_support:
        if page1_support["section179"] != k_values["12"]:
            raise guided("Schedule K (Form 1065)", "12",
                "Schedule K line 12 does not equal the Form 4562 line 12 section 179 deduction.",
                "Correct the section179 entries in the depreciation form4562 workpaper or the line 12 source so "
                "both amounts are equal.")
    elif k_values["12"] != ZERO:
        if (q.get("depreciation") or {}).get("form4562_required") is False:
            raise guided("Form 4562", "Who Must File",
                "Schedule K line 12 has a section 179 deduction, so Form 4562 is required (i4562 Who Must File).",
                "Give depreciation as form4562_required true with the form4562 workpaper that elects section 179.")
        open_items.append("Schedule K line 12 (section 179 deduction) needs the Form 4562 that elects it.")
    # Form 4797 (2025) line 7: "Partnerships and S corporations. Report the gain or (loss) following
    # the instructions for Form 1065, Schedule K, line 10".
    if page1_inputs.get("form4797_inputs") is not None:
        line7 = money(form4797(**page1_inputs["form4797_inputs"], pass_through=True)["lines"]["7"])
        if line7 != k_values["10"]:
            raise guided("Schedule K (Form 1065)", "10",
                "Schedule K line 10 does not equal Form 4797 line 7.",
                "Correct page1 form4797_inputs or the allocation's line 10 amount so Schedule K line 10 equals "
                "Form 4797 line 7.")
    elif k_values["10"] != ZERO:
        open_items.append("Schedule K line 10 (net section 1231 gain or loss) needs the Form 4797 that reports it.")
    general_individuals = sum((_dec(net_income["line2"]["general"][c])
                               for c in ("individual_active", "individual_passive")), ZERO)
    # Guaranteed payments can be self-employment earnings for any partner, so they also leave it open.
    se_open = se_given is None and (general_individuals != ZERO or k_values["4c"] != ZERO)
    if se_sheet is not None and se_sheet["lines"]["5"] != k_values["14a"]:
        raise guided("Schedule K (Form 1065)", "14a",
            "Schedule K line 14a does not equal worksheet line 5.",
            "Correct self_employment_worksheet so its line 5 equals Schedule K line 14a.")
    if se_open:
        open_items.append("Self-employment earnings (Schedule K line 14a, K-1 box 14) need the worksheet "
                          "inputs (self_employment_worksheet) or the reviewed amounts (self_employment).")
    qbi = None
    if "section_199a" in q:
        s199a = q["section_199a"]
        if type(s199a) is not dict or set(s199a) != {"workpaper", "digest"}:
            raise guided("Schedule K-1 (Form 1065)", "20",
                "section_199a needs the reviewed workpaper and its digest.",
                "Give section_199a as exactly the reviewed workpaper and its digest.")
        qbi = qbi_statement.calculate(s199a["workpaper"], s199a["digest"])
        if qbi["tax_year"] != tax_year:
            raise guided("Schedule K-1 (Form 1065)", "20",
                "The Section 199A statement workpaper's tax year must be the return's.",
                f"Set the section_199a workpaper tax_year to {tax_year}.")
        if set(qbi["statements"]) != partners:
            raise guided("Schedule K-1 (Form 1065)", "20",
                "The Section 199A statement must cover the allocation's partners.",
                "Give the section_199a workpaper a statement for exactly the allocation's partners.")
        if k_values["20c"] != ZERO:
            raise guided("Schedule K (Form 1065)", "20c",
                "Schedule K line 20c is not built in the return path yet.",
                "Remove section_199a or the source of the line 20c amount; this path cannot prepare both.")
    qbi_open = qbi is None and k_values["1"] != ZERO
    if amt_given is None and amt_assets is not None:
        open_items.append(f"Schedule K line 17a (post-1986 depreciation adjustment) is {amt_assets['adjustment']} "
                          "from the asset list; enter each partner's share (K-1 box 17 code A) as amt_depreciation.")
    elif amt_given is None and money(page1_inputs["depreciation_16a"]) != ZERO:
        open_items.append("Schedule K line 17a (post-1986 depreciation adjustment, K-1 box 17 code A) is not "
                          "computed yet; enter the reviewed amounts, zero if none, as amt_depreciation, or give "
                          "the asset list as amt_depreciation_assets.")
    if qbi_open:
        open_items.append("Section 199A information for the K-1s (box 20, code Z statement) is not wired "
                          "into the return path yet.")

    item_l = q.get("item_l", {})
    if type(item_l) is not dict or set(item_l) - partners:
        raise guided("Schedule K-1 (Form 1065)", "item L",
            "item_l is keyed by partner.",
            "Key item_l only by partner ids in the allocation workpaper.")
    k1s = {}
    for partner, owner in result["owners"].items():
        amounts = dict(owner["box_candidates"])
        for code, value in (se_given or {}).get(partner, {}).items():
            if value != ZERO:
                amounts["14" + code] = f"{value:.2f}"
        for line, value in (gain_given or {}).get(partner, {}).items():
            amounts[line] = f"{value:.2f}"
        if prop_given and prop_given[partner] != ZERO:
            amounts["19C"] = f"{prop_given[partner]:.2f}"
        for code, value in {**{k: v for k, v in coded_k1[partner].items() if k != "20B"},
                            **(invest_given or {}).get(partner, {}),
                            **(amt_given or {}).get(partner, {}),
                            **(amt_items or {}).get(partner, {})}.items():
            if value != ZERO:
                amounts[code] = f"{value:.2f}"
        for box, lines in K1_ZERO_AMOUNT.items():
            if all(k_values[k] == ZERO for k in lines):
                amounts[box] = "0.00"
        none = [box for box, lines in K1_NONE.items() if all(k_values[k] == ZERO for k in lines)]
        if met:
            none.append("16")  # no Schedule K-3 attached under the domestic filing exception
        if not se_open and not any(k.startswith("14") and k[2:].isalpha() for k in amounts):
            none.append("14")
        if qbi is None and not qbi_open and all(k_values[k] == ZERO for k in INFO_LINES):
            none.append("20")
        k1s[partner] = build_k1_print(amounts, item_l=item_l.get(partner), none_reported=none,
                                      statements=("20Z",) if qbi is not None else ())

    parts = _k1_parts(q, head, result, item_l, open_items)

    sched_l = schedule_l_print(**q["schedule_l"], tax_year=tax_year) if "schedule_l" in q else None
    sched_m1 = schedule_m1_print(**q["schedule_m1"], tax_year=tax_year) if "schedule_m1" in q else None
    sched_m2 = schedule_m2_print(**q["schedule_m2"], tax_year=tax_year) if "schedule_m2" in q else None
    sched_m3 = None
    if "schedule_m3" in q:
        sched_m3 = form1065_m3_return.build(
            q["schedule_m3"], analysis_line1=net_income["line1"], total_assets_end=head["items"]["F"],
            schedule_m1_line1=sched_m1["lines"]["1"] if sched_m1 is not None else None, tax_year=tax_year)
    from .form8916a import join as join_8916a
    supplement = join_8916a(q, "1065", sched_m3, head["items"]["F"], open_items)
    if sched_l is not None and sched_m2 is not None:
        capital = next(r for r in sched_l["rows"] if r["line"] == "21")
        if _dec(capital["b"] or ZERO) != sched_m2["lines"]["1"]:
            open_items.append("Schedule M-2 line 1 does not equal Schedule L line 21, column (b).")
        if _dec(capital["d"] or ZERO) != sched_m2["lines"]["9"]:
            open_items.append("Schedule M-2 line 9 does not equal Schedule L line 21, column (d).")

    # Ties. Item F is "total assets at the end of the tax year, as determined by the accounting
    # method regularly used in keeping the partnership's books" (2025 i1065, item F), which is
    # Schedule L line 14 column (d). Schedule M-2 line 3 equals Schedule M-1 line 9, and line 9
    # equals the total of the partners' item L ending capital (2025 i1065, Schedule M-2, as kept in
    # taxora/form1065_schedules.py). M-1 line 9 to the Analysis line 1 is checked by the package.
    if sched_l is not None:
        assets = next(r for r in sched_l["rows"] if r["line"] == "14")
        if assets["d"] is not None and _dec(head["items"]["F"]) != _dec(assets["d"]):
            open_items.append("Item F (total assets) does not equal Schedule L line 14, column (d).")
    if sched_m1 is not None and sched_m2 is not None and sched_m1["lines"]["9"] != sched_m2["lines"]["3"]:
        open_items.append("Schedule M-2 line 3 does not equal Schedule M-1 line 9.")
    if sched_m2 is not None and set(item_l) == partners:
        ending = sum((money(item_l[p]["ending"]) for p in partners), ZERO)
        if ending != sched_m2["lines"]["9"]:
            open_items.append("Schedule M-2 line 9 does not equal the total of the partners' item L ending capital.")
    for p in sorted(partners - set(item_l)):
        if parts is not None:
            open_items.append(f"Item L (capital account) for {p} is not given, so item J and the ending "
                              "capital in K-1 Parts I and II are not checked against it.")

    attachments = _attachments(q, sched_b, tax_year)
    collectibles = (attachments.get("schedule_d") or {}).get("collectibles")
    if collectibles is not None:
        figured_9b = Decimal(collectibles["line_9b"])
        entered_9b = sum((gain_given[p]["9b"] for p in gain_given), ZERO) if gain_given is not None else None
        if entered_9b is not None and entered_9b != figured_9b:
            raise guided("Schedule K (Form 1065)", "9b",
                f"Line 9b entered as {entered_9b} doesn't match {figured_9b}, the collectibles gain (loss) "
                "figured from Schedule D (Form 1065).",
                "Correct the partners' capital_gain_detail 9b amounts or the Schedule D collectibles so they agree.")
        if entered_9b is None and figured_9b != ZERO:
            open_items.append(f"Schedule K line 9b (collectibles (28%) gain) is {figured_9b} from Schedule D; "
                              "enter each partner's share (K-1 box 9b) in capital_gain_detail.")
    package = assemble(header=head, page1=page1, schedule_b=sched_b, k1s=k1s, schedule_k=k_model,
                       net_income_analysis=net_income, schedule_l=sched_l, schedule_m1=sched_m1,
                       schedule_m2=sched_m2, schedule_m3=sched_m3, tax_year=tax_year, **attachments)
    text = package["text"] + "".join("\n" + t for t in page1_text)
    if se_sheet is not None:
        text += "\n" + partnership_self_employment.render_text(se_sheet, tax_year)
    if parts is not None:
        for p in sorted(partners):
            m_n = parts["items_m_n"][p]
            text += (f"\nSchedule K-1 Parts I and II for partner {p}\n"
                     + k1_parts_1_2.render_text(parts["model"], p)
                     + f"\nM  {ITEM_M}  {'Yes' if m_n['M'] else 'No'}"
                     + f"\nN  {ITEM_N}  Beginning ${m_n['N']['beginning']} | Ending ${m_n['N']['ending']}")
    if qbi is not None:
        text += "\n" + "\n".join(qbi_statement.render_text(qbi, p) for p in sorted(partners))
    if open_items:
        text += "\nNot finished in this return path:\n" + "\n".join("- " + item for item in open_items)
    return {"schema": "taxora/form1065-return-preview/1", "text": text,
            "complete": package["complete"], "open_parts": package["open_parts"],
            "open_items": open_items, "attachments": package["attachments"],
            "ready_for_review": package["complete"] and not open_items,
            "can_file": False, "page1_line23": f"{page1_values['23']:.2f}",
            "forms": {"header": head, "header_print": header_print, "page1": page1, "schedule_b": sched_b, "schedule_k": k_model,
                      "analysis": net_income, "schedule_l": sched_l, "schedule_m1": sched_m1, "schedule_m3": sched_m3, "form_8916a": supplement, "form_8996": form8996, "form_8804": form8804, "form_8990": form8990, "aar_line26": aar, "form3800_part3": part3_3800, "form_8697": lookback, "form_8866": forecast, "other_taxes_statement": other_taxes, "form4797_part3": part3_4797,
                      "schedule_m2": sched_m2, "k1s": k1s, "k1_parts": parts,
                      "typed_code_statements": _typed_statements(q, coded_k1, partners),
                      "k2_k3": k2k3_parts,
                      "line21_statement": page1_support.get("line21_statement"), "preparer": prep, "whole_dollars": whole, "amt_other_type": amt_type, "amt_oil_gas_geothermal": amt_statements or None,
                      "qbi_statements": None if qbi is None else {
                          pid: qbi_statement.render_text(qbi, pid) for pid in sorted(partners)}},
            "form4562_amortization": extras,
            "allocation_diagnostics": result["diagnostics"],
            "review_notes": (k2k3["review"] if k2k3 else []) + [
                n for name, part in (k2k3_parts or {}).items() if name not in ("part1", "part11", "part12", "part13")
                for n in part["k2"]["review"]] + (
                ["Self-employment amounts (Schedule K lines 14a-14c, K-1 box 14) were entered by the "
                 "preparer, not figured from the line 14a worksheet."] if se_given and se_sheet is None else []) + (
                ["Schedule K line 14a comes from the 2025 Form 1065 self-employment worksheet; codes B and C "
                 "(gross farming or fishing, gross nonfarm income) were entered by the preparer."]
                if se_sheet is not None else []) + (
                ["Collectibles (28%) gain and unrecaptured section 1250 gain (Schedule K lines 9b and 9c) "
                 "were entered by the preparer; Taxora does not compute them yet."] if gain_given else []) + (
                [("Investment income (Schedule K line 20a) was entered by the preparer, up to the partners' "
                  "shares of lines 5, 6a and 7 and line 11 code A; " if "investment_income" in q else
                  "Investment income (Schedule K line 20a) is the partners' shares of lines 5, 6a and 7 and "
                  "line 11 code A; ") +
                 "line 20b is the investment expenses entered on coded_lines (zero without it). A partner's "
                 "own section 163(d)(4)(B) elections are made on the partner's Form 4952."]
                if any(row["20A"] != ZERO for row in invest_given.values()) else []) + (
                (["The post-1986 depreciation adjustment (Schedule K line 17a) was entered by the preparer; "
                  "Taxora does not compute AMT depreciation yet."] if amt_assets is None else
                 ["The post-1986 depreciation adjustment (Schedule K line 17a) matches the asset list; each "
                  "partner's share was entered by the preparer."] + amt_assets["review"]) if amt_given else []) + (
                ["AMT items on Schedule K lines 17b-17f were entered by the preparer; Taxora does not compute "
                 "them yet."] if amt_items else [])}
