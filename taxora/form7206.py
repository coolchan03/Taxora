"""Form 7206, Self-Employed Health Insurance Deduction, tax years 2024 and 2025, lines 1-14.

Sources (pinned in data/irs-2024-pdf-sha256.json): f7206--2024.pdf and i7206--2024.pdf; for 2025
(data/irs-2025-pdf-sha256.json, read 2026-12-24) f7206--2025.pdf (sha256 822203c9...5f182968) and
i7206--2025.pdf (sha256 9cbf92b3...ff937f1a): the same lines, with the 2025 long-term care limits
$480, $900, $1,800, $4,810 and $6,020.
One form for each business under which a plan is established; the line 14 results are added for
Schedule 1 line 17. Long-term care premiums are limited for each person to $470 (age 40 or
younger), $880 (41-50), $1,760 (51-60), $4,710 (61-70) or $5,880 (71 or older), across all forms.
The reviewer has already left out months with eligibility for a subsidized employer plan and the
retired public safety officer distributions (line 1). Line 7 multiplies Schedule 1 line 15 by the
exact ratio of line 4 to line 5 and rounds half up to the cent (the form states no rounding rule
for the line 6 percentage).

Refused: Marketplace coverage with the premium tax credit (Pub. 974) and other years. A business
using an SE optional method enters the Schedule SE line 4b amount on line 4. Int cents.
"""
from taxora.individual_payroll import cents, rate, usd, guided

LTC_LIMITS = ((40, 47_000), (50, 88_000), (60, 176_000), (70, 471_000), (None, 588_000))
LTC_LIMITS_2025 = ((40, 48_000), (50, 90_000), (60, 180_000), (70, 481_000), (None, 602_000))
FORM_KEYS = {"line1", "long_term_care", "line4", "line5", "line9", "line11", "line12", "s_corporation"}


def _need(ok, message):
    if not ok:
        raise guided("Form 7206", "Self-employed health insurance inputs", message,
                     "Correct the Form 7206 entry this message names, then recompute.")


def form7206_2025(forms, *, schedule1_line15, schedule1_line16, marketplace_premium_tax_credit):
    """Form 7206 (2025): as form7206_2024, with the 2025 long-term care limits."""
    return form7206_2024(forms, schedule1_line15=schedule1_line15, schedule1_line16=schedule1_line16,
                         marketplace_premium_tax_credit=marketplace_premium_tax_credit, _limits=LTC_LIMITS_2025)


def form7206_2024(forms, *, schedule1_line15, schedule1_line16, marketplace_premium_tax_credit, _limits=LTC_LIMITS):
    """forms: one mapping per business: line1, long_term_care [{person_id, age, paid}], then either
    line4, line5, line9 (self-employed) or s_corporation=True with line11; line12 (Form 2555) optional.
    schedule1_line15/16 are int cents. Returns (Schedule 1 line 17 cents, list of line mappings)."""
    _need(type(marketplace_premium_tax_credit) is bool, "Say whether Marketplace coverage with the premium "
          "tax credit is involved (marketplace_premium_tax_credit True or False).")
    _need(not marketplace_premium_tax_credit, "Marketplace coverage with the premium tax credit needs Pub. 974.")
    _need(type(forms) in (list, tuple) and len(forms) >= 1, "List one Form 7206 for each business.")
    used_ltc, total, total9, out = {}, 0, 0, []
    for f in forms:
        _need(type(f) is dict and set(f) <= FORM_KEYS and "line1" in f, "Each form needs line1 and only "
              f"these entries: {sorted(FORM_KEYS)}.")
        l = {"1": cents(f["line1"])}
        l["2"] = 0
        for p in f.get("long_term_care", ()):
            _need(type(p) is dict and set(p) == {"person_id", "age", "paid"} and type(p["age"]) is int
                  and 0 <= p["age"] <= 130, "Each long-term care person needs person_id, age and paid.")
            limit = next(amount for top, amount in _limits if top is None or p["age"] <= top)
            age, already = used_ltc.get(p["person_id"], (p["age"], 0))
            _need(age == p["age"], "The same person has two different ages.")
            part = min(cents(p["paid"]), limit - already)
            used_ltc[p["person_id"]] = (age, already + part)
            l["2"] += part
        l["3"] = l["1"] + l["2"]
        s_corp = f.get("s_corporation", False)
        _need(type(s_corp) is bool, "s_corporation must be True or False.")
        l["12"] = cents(f.get("line12", "0"))
        if s_corp:
            _need("line11" in f and not set(f) & {"line4", "line5", "line9"},
                  "For an S corporation give line11 (Medicare wages) and no line4, line5 or line9.")
            l["11"] = cents(f["line11"])
            base = l["11"]
        else:
            _need("line4" in f and "line5" in f and "line11" not in f,
                  "A self-employed business needs line4 and line5 (line11 is for S corporations).")
            l["4"], l["5"] = cents(f["line4"], True), cents(f["line5"], True)
            _need(l["4"] > 0, "Line 4 has no net profit or earned income; there is no deduction for this business.")
            _need(l["4"] <= l["5"], "Line 5 (all net profits) can't be less than line 4.")
            l["7"] = rate(schedule1_line15, l["4"], l["5"])
            l["8"] = l["4"] - l["7"]
            l["9"] = cents(f.get("line9", "0"))
            total9 += l["9"]
            l["10"] = l["8"] - l["9"]
            base = l["10"]
        l["13"] = max(0, base - l["12"])
        l["14"] = min(l["3"], l["13"])
        total += l["14"]
        shown = {k: usd(v) for k, v in l.items()}
        if not s_corp:
            thousandths = rate(1_000_000, l["4"], l["5"])
            shown["6"] = f"{thousandths // 1_000_000}.{thousandths % 1_000_000:06d}"
        out.append(shown)
    _need(total9 <= schedule1_line16, "The line 9 amounts are more than Schedule 1 line 16.")
    return total, out
