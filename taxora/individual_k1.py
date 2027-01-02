"""Income from partnerships, S corporations, estates and trusts on a 2025 Form 1040 filing copy: Schedule E Parts II and III,
and Form 7203 for S corporation distributions.

`form7203` figures the stock basis. Sources: f1040se--2025.pdf, f7203--2025.pdf (Rev. December 2022) and i7203.pdf, pinned;
i1040se--2025.pdf, read as a stored web copy on 2027-01-01 (columns of line 28, when the basis computation is attached).

A partner's self-employment earnings (box 14, code A) go on Schedule SE, and half of the tax lowers the partnership's
qualified business income, as it does for a sole proprietor. Guaranteed payments are nonpassive income outside the business
deduction. Sources: f1040sse--2025.pdf, pinned; i1040sse, i8995 and i1065sk1--2025.pdf, read as stored web copies on 2027-01-01.
How much of the half belongs to guaranteed payments was not found in them, so both on one Schedule K-1 are refused.

Business income is nonpassive for an owner who takes part and passive for one who doesn't; rental income is passive. Interest
and dividends on a Schedule K-1 are entered with the return's other interest and dividends, and capital gains with the
stock sales (`individual_sales`). Refused rather than guessed: losses, farm partnerships, other deductions and credits, publicly traded partnerships,
a distribution over the stock basis, loans to the corporation, and passive income beside the filers' own rentals, because
Form 8582 would have to take both.
"""
import re
from decimal import ROUND_HALF_UP, Decimal

from .corporate_filing import mail_problems
from .form7203 import form7203
from .individual_business import SE_LINES
from .individual_schedules import _no, _whole_amount, header
from .schedule_se import schedule_se
from .text_fit import too_wide

FACTS = ("only_the_boxes_asked_about_have_amounts", "interest_and_dividends_are_entered_on_their_own_screens",
         "any_self_employment_earnings_are_not_from_farming", "no_publicly_traded_foreign_or_securities_trading_entity",
         "no_losses_carried_over_and_no_unreimbursed_expenses", "no_loans_to_the_corporation_and_one_block_of_stock_kept_all_year")
KINDS = {"partnership": "P", "s_corporation": "S", "trust": ""}
INCOME = ("business_income", "rental_income", "other_rental_income")
ROW = {"kind", "owner", "name", "ein", *INCOME, "takes_part", "qualified_business_income", "amt_adjustment"}
PARTNER = {"guaranteed_payments", "self_employment_earnings"}
BASIS_AMOUNTS = ("beginning_basis", "contributions", "interest", "dividends", "capital_gains", "nondeductible_expenses")
BASIS = {*BASIS_AMOUNTS, "stock_acquired"}
ACQUIRED = {"original": "cb1", "purchased": "cb2", "inherited": "cb3", "gift": "cb4"}
MOST = {"business": 4, "trust": 2}  # lines on Schedule E
NAME_WIDTHS = {"business": (200, 8), "trust": (401, 8)}
ZERO = Decimal("0.00")


def _row(q, row, n):
    where = f"k1_income {n}"
    if type(row) is not dict or not ROW <= set(row) or set(row) - ROW - BASIS - PARTNER - {"distributions"}:
        raise _no(f"{where} needs: " + ", ".join(sorted(ROW)) + "; distributions for an S corporation; "
                  + " and ".join(sorted(PARTNER)) + " for a partnership; and with a distribution: "
                  + ", ".join(sorted(BASIS)) + ".")
    if row["kind"] not in KINDS:
        raise _no(f"{where} kind must be partnership, s_corporation or trust.")
    if row["owner"] not in ("taxpayer", "spouse") or row["owner"] not in q:
        raise _no(f"{where} owner must be taxpayer, or spouse on a joint return.")
    if type(row["ein"]) is not str or not re.fullmatch(r"\d{2}-\d{7}", row["ein"]):
        raise _no(f"{where} ein must be like 12-3456789.")
    part = "trust" if row["kind"] == "trust" else "business"
    width, size = NAME_WIDTHS[part]
    if type(row["name"]) is not str or not row["name"].strip():
        raise _no(f"{where} name is missing.")
    problems = mail_problems(None, {f"{where} name": row["name"]}) + too_wide([(f"{where} name", row["name"], width)], size)
    if problems:
        raise _no("; ".join(problems) + ".")
    if type(row["takes_part"]) is not bool:
        raise _no(f"{where} takes_part must be true or false.")
    if part == "trust" and row["takes_part"]:
        raise _no(f"{where}: business income of a trust that isn't passive is not figured here.", "Prepare Schedule E by hand.")
    have = {name: _whole_amount(row[name], f"{where} {name}") for name in (*INCOME, "qualified_business_income", "amt_adjustment")}
    if bool(PARTNER & set(row)) != (row["kind"] == "partnership") or row["kind"] == "partnership" and not PARTNER <= set(row):
        raise _no(f"{where} needs " + " and ".join(sorted(PARTNER)) + " exactly when it is a partnership.", "Enter 0 for none.")
    paid_for_work, earnings = (_whole_amount(row.get(name, "0"), f"{where} {name}") for name in ("guaranteed_payments", "self_employment_earnings"))
    total = sum(have[name] for name in INCOME)
    if earnings > have["business_income"] + paid_for_work:
        raise _no(f"{where} self_employment_earnings can't be more than its business income and guaranteed payments.",
                  "Otherwise prepare Schedule SE by hand.")
    if earnings and paid_for_work and have["qualified_business_income"]:
        raise _no(f"{where} has guaranteed payments and qualified business income together. How much of the self-employment tax "
                  "deduction lowers the business deduction is not figured here.", "Prepare Form 8995 by hand.")
    if not total + paid_for_work:
        raise _no(f"{where} has no income.", "Leave out a Schedule K-1 without business or rental income.")
    if have["qualified_business_income"] > total:
        raise _no(f"{where} qualified_business_income can't be more than its income.")
    if part == "trust" and have["amt_adjustment"]:
        raise _no(f"{where}: an estate's or trust's alternative minimum tax adjustment goes on Form 6251 line 2j, which is not figured here.",
                  "Prepare the return by hand.")
    active = have["business_income"] if row["takes_part"] else ZERO  # without guaranteed payments
    done = {"row": row, "part": part, "active": active + paid_for_work, "passive": total - active, "earnings": earnings, "qbi": have["qualified_business_income"],
            "amt": have["amt_adjustment"], "basis": None}
    if (row["kind"] == "s_corporation") != ("distributions" in row):
        raise _no(f"{where} needs distributions exactly when it is an S corporation.", "Enter 0 for none.")
    paid = _whole_amount(row.get("distributions", "0"), f"{where} distributions")
    if bool(paid) != (BASIS <= set(row)) or not paid and BASIS & set(row):
        raise _no(f"{where}: a distribution from an S corporation needs Form 7203, with " + ", ".join(sorted(BASIS)) + ".",
                  "Give them exactly when there is a distribution.")
    if paid:
        done["basis"] = _basis(row, where, have, paid)
    return done


def _basis(row, where, have, paid):
    if row["stock_acquired"] not in ACQUIRED:
        raise _no(f"{where} stock_acquired must be one of: " + ", ".join(ACQUIRED) + ".")
    stock = {name: _whole_amount(row[name], f"{where} {name}") for name in BASIS_AMOUNTS}
    boxes = {"1": have["business_income"], "2": have["rental_income"], "3": have["other_rental_income"], "4": stock["interest"],
             "5a": stock["dividends"], "8a": stock["capital_gains"]}
    done = form7203(k1={**{box: f"{value:.2f}" for box, value in boxes.items()},
                        "16": {"C": f"{stock['nondeductible_expenses']:.2f}", "D": f"{paid:.2f}"}},
                    beginning_stock_basis=f"{stock['beginning_basis']:.2f}", contributions=f"{stock['contributions']:.2f}")
    if done["distribution_gain"]:
        raise _no(f"{where}: the distribution is ${done['distribution_gain']:,.2f} more than the stock basis, which is a capital gain.",
                  "Prepare Form 7203, Form 8949 and Schedule D by hand.")
    if done["nondeductible_not_carried"]:
        raise _no(f"{where}: the nondeductible expenses are more than the stock basis left.", "Prepare Form 7203 by hand.")
    return done["part1"]


def figure(q, income, gains=None, year=2025):
    """{"rows", "net", "active", "passive", "qbi", "amt"}, or None without the entry."""
    if "k1_income" not in q:
        return None
    given = q["k1_income"]
    if type(given) is not dict or set(given) - {"social_security_wages"} != {"schedules", "facts"}:
        raise _no("k1_income needs facts and schedules, and social_security_wages with self-employment earnings.")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("k1_income needs these facts true: " + ", ".join(wrong or FACTS) + ".", "Otherwise prepare Schedule E by hand.")
    if type(given["schedules"]) is not list or not given["schedules"]:
        raise _no("k1_income needs at least one Schedule K-1.")
    rows = [_row(q, row, n) for n, row in enumerate(given["schedules"], 1)]
    for part, most in MOST.items():
        if sum(row["part"] == part for row in rows) > most:
            raise _no("Schedule E has room for four partnerships and S corporations, and two estates and trusts.",
                      "More need another Schedule E, by hand.")
    for name in ("interest", "dividends"):
        if sum(Decimal(str(row["row"].get(name, "0"))) for row in rows) > income[name]:
            raise _no(f"k1_income has more {name} than the return's {name}.", f"Add the Schedule K-1 {name} to the income.")
    if sum(Decimal(str(row["row"].get("capital_gains", "0"))) for row in rows) > (gains["k1"] if gains else 0):
        raise _no("k1_income has more capital_gains than the capital_gains schedule_k1 entry.", "Add the Schedule K-1 gains there too.")
    passive, active = (sum((row[name] for row in rows), ZERO) for name in ("passive", "active"))
    if passive and "rentals" in q:
        raise _no("Passive Schedule K-1 income beside the filers' own rentals belongs together on Form 8582, which is not figured here.",
                  "Prepare Schedule E and Form 8582 by hand.")
    if sum(bool(row["qbi"]) for row in rows) + ("business" in q) + ("second_business" in q) > 5:
        raise _no("Form 8995 has room for five businesses.", "More need a statement, by hand.")
    work = _work(q, given, rows, income, year)
    return {"rows": rows, "work": work, "net": active + passive, "active": active, "passive": passive,
            "qbi": [{"name": row["row"]["name"].strip(), "ein": row["row"]["ein"], "qbi": f"{row['qbi']:.2f}"} for row in rows if row["qbi"]],
            "amt": sum((row["amt"] for row in rows), ZERO)}


def _work(q, given, rows, income, year):
    """The partner's Schedule SE with the names `individual_business.figure` uses, or None without earnings."""
    earning = [row for row in rows if row["earnings"]]
    if bool(earning) != ("social_security_wages" in given):
        raise _no("k1_income social_security_wages is needed exactly when a partnership has self-employment earnings.",
                  "Enter the partner's own W-2 boxes 3 and 7, or 0.")
    if not earning:
        return None
    if "business" in q or len({row["row"]["owner"] for row in earning}) > 1:
        raise _no("Self-employment earnings from a partnership beside a business, or for both spouses, are not figured here.",
                  "Prepare each Schedule SE by hand.")
    wages = _whole_amount(given["social_security_wages"], "k1_income social_security_wages")
    if wages > income["medicare_wages"]:
        raise _no("k1_income social_security_wages can't be more than medicare_wages.")
    profit = sum((row["earnings"] for row in earning), ZERO)
    se = schedule_se(line_1a="0", line_1b="0", line_2=f"{profit:.2f}", line_5a="0", line_8a=f"{wages:.2f}", line_8b="0",
                     line_8c="0", optional_method=False, year=year)
    half = Decimal(se["lines"]["13"])
    for row in earning:
        if row["qbi"]:
            row["qbi"] -= (half * row["earnings"] / profit).quantize(ZERO, ROUND_HALF_UP)
            if row["qbi"] <= 0:
                raise _no(f"{row['row']['name']}: the self-employment tax deduction is more than the qualified business income.",
                          "Prepare Form 8995 by hand.")
    return {"owner": earning[0]["row"]["owner"], "se": se, "profit": profit, "half": half, "sep": ZERO, "adjustments": half}


def work_values(q, work, deductions):
    """{form: print values} of Schedule SE and its lines on Schedules 1 and 2. `deductions` is Schedule 1 line 26."""
    if work["se"]["stop"]:
        return {}
    name, ssn = header(q)
    top, lines, owner = {(1, "w1"): name, (1, "w2"): ssn}, {**work["se"]["lines"], "2": f"{work['profit']:.2f}"}, q[work["owner"]]
    digits = owner["ssn"].replace("-", "")
    return {"1040s1": {**top, (2, "15"): lines["13"], (2, "26"): deductions},
            "1040s2": {**top, (1, "4"): lines["12"], (2, "21"): lines["12"]},
            "1040sse": {(1, "w1"): f"{digits[:3]}-{digits[3:5]}-{digits[5:]}", (1, "w2"): f"{owner['first'].strip()} {owner['last'].strip()}",
                        **{(1, line): lines[line] for line in SE_LINES}}}


def schedule_e(q, done, rental):
    """Schedule E page 2 print values. `rental` is line 26, zero without rentals."""
    name, ssn = header(q)
    out = {(1, "w1"): name, (1, "w2"): ssn, (2, "w1"): name, (2, "w2"): ssn}
    money = lambda value: f"{value:.2f}"
    business = [row for row in done["rows"] if row["part"] == "business"]
    trusts = [row for row in done["rows"] if row["part"] == "trust"]
    if business:
        out[2, "cb2"] = "X"  # line 27, No
    for n, row in enumerate(business):
        given = row["row"]
        out.update({(2, f"w{3 + 3 * n}"): given["name"].strip(), (2, f"w{4 + 3 * n}"): KINDS[given["kind"]], (2, f"w{5 + 3 * n}"): given["ein"]})
        if row["basis"]:
            out[2, f"cb{4 + 3 * n}"] = "X"  # column (e): the basis computation is attached
        for box, value in ((16, row["passive"]), (19, row["active"])):
            if value:
                out[2, f"w{box + 5 * n}"] = money(value)
    if business:
        passive, active = (sum((row[name] for row in business), ZERO) for name in ("passive", "active"))
        out.update({(2, "w36"): money(passive), (2, "w39"): money(active), (2, "30"): money(passive + active), (2, "32"): money(passive + active)})
    for n, row in enumerate(trusts):
        out.update({(2, f"w{45 + 2 * n}"): row["row"]["name"].strip(), (2, f"w{46 + 2 * n}"): row["row"]["ein"],
                    (2, f"w{50 + 4 * n}"): money(row["passive"])})
    if trusts:
        total = money(sum((row["passive"] for row in trusts), ZERO))
        out.update({(2, "w58"): total, (2, "35"): total, (2, "37"): total})
    out[2, "41"] = money(done["net"] + rental)
    return out


def form_7203(q, done):
    """One Form 7203 for each S corporation that paid a distribution."""
    sheets = []
    for row in done["rows"]:
        if not row["basis"]:
            continue
        given, lines = row["row"], row["basis"]
        person, digits = q[given["owner"]], q[given["owner"]]["ssn"].replace("-", "")
        shown = ["1", "2", *(n for n in ("3a", "3b", "3c", "3d", "3e", "3g", "8a") if lines[n]), "4", "5", "6", "7"]
        shown += ["9", "10", "11", "12", "13", "14", "15"] if lines["7"] else ["15"]
        sheets.append({(1, "w1"): f"{person['first'].strip()} {person['last'].strip()}", (1, "w2"): f"{digits[:3]}-{digits[3:5]}-{digits[5:]}",
                       (1, "w3"): given["name"].strip(), (1, "w4"): given["ein"], (1, "w5"): "All shares",
                       (1, ACQUIRED[given["stock_acquired"]]): "X", **{(1, line): f"{lines[line]:.2f}" for line in shown}})
    return sheets


def form_8995_rows(done, first):
    """Form 8995 line 1 rows, beginning at row `first` (0 is line 1i)."""
    out = {}
    for n, row in enumerate(done["qbi"], first):
        out.update({(1, f"w{3 + 3 * n}"): row["name"], (1, f"w{4 + 3 * n}"): row["ein"], (1, f"w{5 + 3 * n}"): row["qbi"]})
    return out
