"""Form 8865 (2025) Schedule K, Schedule L and each partner's Schedule K-1 (Form 8865) Part III amounts.

Sources (pinned, data/irs-2025-pdf-sha256.json): f8865--2025.pdf pages 3-5 and f8865sk1--2025.pdf.
- Schedule K line 1 is "Ordinary business income (loss) (Schedule B, line 22)"; line 3c "Subtract line 3b from
  line 3a"; line 4c "Total. Add line 4a and line 4b". Lines 11, 13c, 13d, 15d-15f and 20c carry a type; their
  amounts are entered here and the types stay with the statement.
- Schedule L lines 1-22 are the Form 1065 Schedule L lines word for word (the printed 2025 pages compared on
  2026-12-24), so `form1065_schedules.schedule_l_1065` figures them: line 14 total assets, line 22 total
  liabilities and capital, which must agree.
- Schedule K-1 (Form 8865) Part III boxes 1-21 follow the Schedule K lines (box 3 is line 3c; box 13 holds lines
  13a-13d; box 14 lines 14a-14c; box 15 lines 15a-15f; box 17 lines 17a-17f; box 18 lines 18a-18c; box 19 lines
  19a-19b; box 20 lines 20a-20c). Each partner's amount is its share of the Schedule K line, split to the cent so
  the K-1s add up to Schedule K (largest remainders, as `k2_part2.split`). A special allocation isn't applied:
  the shares are the partners' distributive shares, as reviewed.
"""
from fractions import Fraction

from taxora.diagnostics import refuse
from taxora.niche_inputs import ZERO, lines, require_reviewed

from .form8865 import FORM, SOURCES

ENTERED = ("2", "3a", "3b", "4a", "4b", "5", "6a", "6b", "6c", "7", "8", "9a", "9b", "9c", "10", "11", "12", "13a",
           "13b", "13c", "13d", "14a", "14b", "14c", "15a", "15b", "15c", "15d", "15e", "15f", "17a", "17b", "17c",
           "17d", "17e", "17f", "18a", "18b", "18c", "19a", "19b", "20a", "20b", "20c", "21")
SIGNED = ("2", "3a", "5", "6a", "6b", "6c", "7", "8", "9a", "9b", "10", "11", "14a", "14b", "14c", "17a", "17b",
          "17d", "17e", "20c")
K1_LINES = ("1", "2", "3c", "4a", "4b", "4c", "5", "6a", "6b", "6c", "7", "8", "9a", "9b", "9c", "10", "11", "12",
            "13a", "13b", "13c", "13d", "14a", "14b", "14c", "15a", "15b", "15c", "15d", "15e", "15f", "17a", "17b",
            "17c", "17d", "17e", "17f", "18a", "18b", "18c", "19a", "19b", "20a", "20b", "20c", "21")


def schedule_k(entries, *, schedule_b, reviewed):
    """Schedule K from the entered lines and the Schedule B result (form8865.schedule_b)."""
    require_reviewed(FORM, "K", reviewed)
    if type(schedule_b) is not dict or "22" not in schedule_b.get("lines", {}):
        raise refuse(FORM, "K-1", "Schedule K line 1 is Schedule B line 22; give the Schedule B result.",
                     "Figure Schedule B first and pass its result.")
    v = lines(FORM, entries, ENTERED, signed=SIGNED)
    out = {"1": schedule_b["lines"]["22"]}
    out.update(v)
    out["3c"] = v["3a"] - v["3b"]
    out["4c"] = v["4a"] + v["4b"]
    if v["6b"] > v["6a"] and v["6a"] >= ZERO:
        raise refuse(FORM, "K-6b", "Qualified dividends can't exceed ordinary dividends.", "Correct line 6b.")
    return {"lines": out, "sources": dict(SOURCES)}


def schedule_l(*, assets, liabilities_capital, reviewed):
    """Schedule L lines 1-22 (the Form 1065 Schedule L arithmetic; line 14 must equal line 22)."""
    require_reviewed(FORM, "L", reviewed)
    from .form1065_schedules import schedule_l_1065
    result = schedule_l_1065(assets=assets, liabilities_capital=liabilities_capital, tax_year=2025)
    if not result["balanced"]:
        raise refuse(FORM, "L-14/22", f"Schedule L line 14 ({result['lines']['14']}) doesn't equal line 22 "
                     f"({result['lines']['22']}).", "Correct the end-of-year balances so the two totals agree.")
    return {"lines": result["lines"], "sources": dict(SOURCES)}


def schedules_k1(k, shares):
    """Each partner's Schedule K-1 (Form 8865) Part III amounts, keyed by Schedule K line.

    shares: {partner: {"numerator": n, "denominator": d}} adding up to 1.
    """
    from .k2_part2 import split
    if type(shares) is not dict or not shares:
        raise refuse(FORM, "K-1", "Give each partner's share.", "Pass shares as {partner: {numerator, denominator}}.")
    fractions = {}
    for pid, s in shares.items():
        if type(s) is not dict or set(s) != {"numerator", "denominator"} or type(s["numerator"]) is not int \
                or type(s["denominator"]) is not int or s["denominator"] <= 0 or s["numerator"] < 0:
            raise refuse(FORM, "K-1", f"Partner {pid}'s share needs whole numerator and denominator.",
                         "Give each share as {numerator, denominator}.")
        fractions[pid] = Fraction(s["numerator"], s["denominator"])
    if sum(fractions.values()) != 1:
        raise refuse(FORM, "K-1", "The partners' shares must add up to 1.", "Correct the shares.")
    out = {pid: {} for pid in fractions}
    for line in K1_LINES:
        parts = split(k["lines"][line], fractions)
        for pid in fractions:
            out[pid][line] = parts[pid]
    return out


K2_PARTS = ("part1", "part2", "part3_section4", "part3_factors", "part4", "part5", "part6", "part7", "part8")


def k2_parts(raw, shares):
    """Schedules K-2 and K-3 (Form 8865) Parts I-VIII through the Form 1065 modules.

    The 2025 Schedule K-2 (Form 8865) Parts II through VII have the Form 1065 Parts II through VII lines and
    columns (the printed forms compared line by line on 2026-12-24; Part VII Section 2 differs only in line
    wrapping); Part VIII (BEAT) is the Form 1065 Part IX (`k2_part9`). Part I check boxes are `part1`:
    {"k2": {box: {attached, reviewed}}, "k3": {partner: {box: ...}}}, through `k2k3.part_i_8865`. Keys and
    inputs of the other parts are those of the Form 1065 return's `k2` input; Part VII is Section 2 only.
    """
    from . import k2_part2, k2_part3_factors, k2_part3_taxes, k2_part4, k2_part5, k2_part6, k2_part7, k2_part9
    if type(raw) is not dict or not raw or set(raw) - set(K2_PARTS):
        raise refuse("Schedule K-2 (Form 8865)", "Parts II-VIII", "k2 takes " + ", ".join(K2_PARTS) + ".",
                     "Give only those parts.")
    out = {}
    try:
        if "part1" in raw:
            from .k2k3 import part_i_8865
            p = raw["part1"]
            if type(p) is not dict or set(p) - {"k2", "k3"} or set(p.get("k3") or {}) - set(shares):
                raise refuse("Schedule K-2 (Form 8865)", "Part I", "part1 takes k2 boxes and k3 boxes by partner.",
                             "Give k2 and, for listed partners only, k3.")
            out["part1"] = {"k2": part_i_8865("K-2", p.get("k2", {})),
                            "k3": {q: part_i_8865("K-3", b) for q, b in (p.get("k3") or {}).items()}}
        if "part2" in raw:
            p = raw["part2"]
            out["part2"] = k2_part2.schedules_k3(p["items"], shares, category_code=p.get("category_code"),
                                                 special=p.get("special"))
        if "part3_section4" in raw:
            p = raw["part3_section4"]
            out["part3_section4"] = k2_part3_taxes.schedules_k3(p["taxes"], shares, category_code=p.get("category_code"))
        if "part3_factors" in raw:
            out["part3_factors"] = k2_part3_factors.schedules_k3(raw["part3_factors"], shares)
        if "part4" in raw:
            out["part4"] = k2_part4.schedules_k3(shares=shares, **raw["part4"])
        if "part5" in raw:
            p = raw["part5"]
            out["part5"] = k2_part5.schedules_k3(p["rows"], shares, reviewed=p["reviewed"],
                                                 pfic_as_to_partner=p["pfic_as_to_partner"])
        if "part6" in raw:
            out["part6"] = k2_part6.schedules_k3(shares=shares, **raw["part6"])
        if "part7" in raw:
            out["part7"] = k2_part7.schedules_k3(raw["part7"]["rows"], shares, raw["part7"].get("basis_adjustments"))
        if "part8" in raw:
            out["part8"] = k2_part9.build(raw["part8"], shares)
    except (KeyError, TypeError) as exc:
        raise refuse("Schedule K-2 (Form 8865)", "Parts II-VIII", f"Schedule K-2 input is missing {exc}.",
                     "Give each part the same keys as the Form 1065 return's k2 input.") from None
    except ValueError as exc:
        from .individual_payroll import WorkpaperError
        from .diagnostics import DiagnosticError
        if isinstance(exc, (WorkpaperError, DiagnosticError)):
            raise
        raise refuse("Schedule K-2 (Form 8865)", "Parts II-VIII", f"Schedule K-2: {exc}",
                     "Correct the k2 input the message names.") from None
    return out
