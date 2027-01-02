"""Stock, fund and digital asset sales on the 2025 Form 1040 filing copy: Form 8949 and Schedule D.

Each sale is checked by `business_8949` (box against dates, code with an adjustment) and the lines are
figured by `schedule_d_1040`. Sources: f8949--2025.pdf, f1040sd--2025.pdf and Form 1040 line 7.

Refused rather than guessed: opportunity funds, collectibles, section 1202 stock, real estate gain, gains from
Form 4797, and losses on a Schedule K-1. The preparer confirms the loss carried over from 2024.
"""
from decimal import Decimal

from . import business_8949, individual_exchange, individual_installment
from .business_attachments import _GAIN_ROWS
from .form8949_print import sheets
from .individual_schedules import _no, _whole_amount, header
from .schedule_d_1040 import schedule_d

FACTS = ("no_opportunity_fund", "no_collectibles_small_business_stock_or_real_estate", "no_other_schedule_d_items",
         "carryover_confirmed")
PARTS = {"sales", "capital_gain_distributions", "carryover", "facts"}
DIGITAL = frozenset("GHIJKL")  # Form 8949 boxes for digital assets


def figure(q):
    """{"input", "rows", "line7", "schedule"} for the sales, or None without any."""
    monthly = individual_exchange.with_installments(individual_installment.figure(q), individual_exchange.figure(q))
    if "capital_gains" not in q and not monthly:
        return None
    given = q.get("capital_gains", {"sales": [], "capital_gain_distributions": "0", "carryover": {"short_term": "0", "long_term": "0"},
                                    "facts": dict.fromkeys(FACTS, True)})     # installment sales or a land exchange alone
    if type(given) is not dict or set(given) - {"schedule_k1"} != PARTS:
        wrong = ", ".join(sorted((set(given) - {"schedule_k1"}) ^ PARTS)) if type(given) is dict else "entries"
        raise _no(f"capital_gains is missing or doesn't take: {wrong}.", "Use: " + ", ".join(sorted(PARTS)) + ".")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("A filing copy needs these capital_gains facts true: " + ", ".join(wrong or FACTS) + ".",
                  "Otherwise the return needs a form or worksheet this printer does not produce.")
    carryover = given["carryover"]
    if type(carryover) is not dict or set(carryover) != {"short_term", "long_term"}:
        raise _no("capital_gains carryover needs short_term and long_term, 0 for none.")
    short, long = (_whole_amount(carryover[k], f"carryover {k}") for k in ("short_term", "long_term"))
    paid = _whole_amount(given["capital_gain_distributions"], "capital_gain_distributions")
    rows = given["sales"]
    if type(rows) is not list:
        raise _no("capital_gains sales must be a list.")
    shared = given.get("schedule_k1", {})
    if "schedule_k1" in given and (type(shared) is not dict or not shared or set(shared) - {"short_term", "long_term"}):
        raise _no("capital_gains schedule_k1 takes short_term and long_term.", "Leave out schedule_k1 without any.")
    k1_short, k1_long = (_whole_amount(shared.get(k, "0"), f"schedule_k1 {k}") for k in ("short_term", "long_term"))
    if shared and not k1_short + k1_long:
        raise _no("capital_gains schedule_k1 has no gain.", "Leave it out. Losses on a Schedule K-1 are not figured here.")
    if not rows and not (short or long or paid or shared or monthly):
        raise _no("capital_gains has nothing to report.", "Remove capital_gains.")
    lines = business_8949.totals(rows) if rows else {}
    if any(row["box"] in DIGITAL for row in rows) and not q["digital_assets"]:
        raise _no("A sale of digital assets means the digital_assets answer must be true.")
    entry = {"rows": rows, "line5": f"{k1_short:.2f}", "line12": f"{k1_long:.2f}", "line13": f"{paid:.2f}", "carryover": {"line6": f"{short:.2f}", "line14": f"{long:.2f}"}}
    result = schedule_d(filing_status=q["filing_status"], qualified_dividends=q["income"].get("qualified_dividends", "0"),
                        **entry, **({"line4": f"{monthly['short']:.2f}", "line11": f"{monthly['long']:.2f}"} if monthly else {}))
    return {"input": entry, "lines": lines, "schedule": result["lines"],
            "line7": Decimal(result["1040_line_candidates"]["7a"]),
            "form_required": bool(rows or short or long or shared or monthly), "installment": monthly, "k1": k1_short + k1_long}


def print_values(q, gains):
    """{form: values} for Schedule D and Form 8949; only the line 7b box when neither is needed."""
    if not gains["form_required"]:
        return {"1040": {(1, "cb52"): "X"}}  # only capital gain distributions: Schedule D not required
    name, ssn = header(q)
    lines = {k: Decimal(v) for k, v in gains["schedule"].items()}
    out = {(1, "w1"): name, (1, "w2"): ssn, (1, "cb2"): "X"}
    for row, line in enumerate(_GAIN_ROWS):
        for column, key in enumerate("degh"):
            if line in gains["lines"]:
                out[1, f"w{3 + 4 * row + column}"] = f"{gains['lines'][line][key]:.2f}"
    for line in ("4", "5", "6", "11", "12", "13", "14"):  # the form prints parentheses on lines 6, 14 and 21
        if lines[line]:
            out[1, line] = f"{abs(lines[line]):.2f}"
    out[1, "7"], out[1, "15"], out[2, "16"] = (f"{lines[line]:.2f}" for line in ("7", "15", "16"))
    both_gains = lines["15"] > 0 and lines["16"] > 0
    if lines["16"] > 0:
        out[2, "cb1" if both_gains else "cb2"] = "X"
    if both_gains:
        out[2, "cb3"] = "X"  # lines 18 and 19 are blank: collectibles, section 1202 and real estate gain are refused
    else:
        if lines["16"] < 0:
            out[2, "21"] = f"{abs(lines['21']):.2f}"
        out[2, "cb5" if Decimal(str(q["income"].get("qualified_dividends", "0"))) else "cb6"] = "X"
    found = {"1040sd": out}
    if gains["lines"]:
        found["8949"] = sheets(gains["input"]["rows"], name, ssn)
    if gains["installment"] and gains["installment"]["forms"]:
        forms = individual_installment.print_values(q, gains["installment"])
        found["6252"] = forms if len(forms) > 1 else forms[0]
    return found
