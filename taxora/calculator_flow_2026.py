"""Route built 2026 calculators into a 2026 Form 1040.

Each helper takes a real 2026 calculator result (never a 2025 result), checks its
shape, and maps its printed destination line onto the 2026 Schedule 1/2/3 or
capital leaves.  ``form1040_from_data`` merges the returned plan with reviewed
manual leaves and refuses two sources for the same line.

Printed destinations used here (final 2026 form faces pinned in
``data/irs-2026-pdf-sha256.json`` unless noted):
- Schedule E Part I line 26 and Form 4835 line 32 -> Schedule 1 line 5;
- Schedule F line 34 -> Schedule 1 line 6;
- Form 461 line 16 excess -> Schedule 1 line 8p;
- Form 5329 (2026 Parts I-XI) -> Schedule 2 lines 5 and 18;
- Forms 4137/8919 -> Schedule 2 lines 16a/16b; Form 8959 -> lines 11 and 17b;
- Form 4972 line 30 tax -> Schedule 2 line 7 (2025 instructions placeholder);
- Form 2441 line 11 -> Schedule 3 line 2; Form 8880 -> line 4; Form 5695
  carryforward -> line 5a; Form 8801 line 25 -> line 6b; Form 8839 line 18 ->
  line 6c; Form 8396 -> line 6g; Form 8859 -> line 6h;
- Form 4952 line 8 -> Schedule A line 9 (must tie to a supplied 2026 Schedule A);
- Form 6781 lines 8/9 -> Schedule D lines 4/11;
- Form 6252 Schedule D routes -> Schedule D lines 4/11; business routes and
  Forms 4684 Section B / 8824 -> the provisional 2026 Form 4797 (2025 layout
  with 2026 route keys translated to the 2025 placeholder lines);
- Form 8606 Part I form_1040_line_4b -> Form 1040 line 4b (set when entered 4b
  is zero, otherwise it must tie);
- Schedule B ties to Form 1040 lines 2b and 3b;
- Form 8582 limits a Schedule E Part I loss when ``schedule_e`` is supplied;
- Form 8829 must tie to Schedule C line 29 less line 31 (Schedule C line 30);
- Form 8941 flows through Form 3800, which is not built for 2026: kept in the
  trace with a note and never posted to a Schedule 3 line.
"""
from __future__ import annotations
from taxora.diagnostics import DiagnosticError

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from taxora.form4797 import form4797
from taxora.form5329 import schedule2_lines_2026

CENT = Decimal("0.01")
ZERO = Decimal("0.00")

CALCULATOR_NAMES = (
    "schedule_b", "schedule_e", "schedule_f", "form461", "form4835", "form8829",
    "form5329", "form4137", "form8919", "form8959", "form2441", "form8880",
    "form5695", "form8801", "form8839", "form8941", "form8396", "form8859",
    "form4952", "form4972", "form6781", "form8582", "form8606", "form6252",
    "form4684_b", "form8824", "form8962", "form3800",
)
FORM_LABEL = {
    "schedule_b": "Schedule B", "schedule_e": "Schedule E", "schedule_f": "Schedule F",
    "form461": "Form 461", "form4835": "Form 4835", "form8829": "Form 8829",
    "form5329": "Form 5329", "form4137": "Form 4137", "form8919": "Form 8919",
    "form8959": "Form 8959", "form2441": "Form 2441", "form8880": "Form 8880",
    "form5695": "Form 5695", "form8801": "Form 8801", "form8839": "Form 8839",
    "form8941": "Form 8941", "form8396": "Form 8396", "form8859": "Form 8859",
    "form4952": "Form 4952", "form4972": "Form 4972", "form6781": "Form 6781",
    "form8582": "Form 8582", "form8606": "Form 8606", "form6252": "Form 6252",
    "form4684_b": "Form 4684 Section B", "form8824": "Form 8824",
    "form8962": "Form 8962", "form3800": "Form 3800",
}


class CalculatorFlowError(DiagnosticError):
    default_form = 'Form 1040 (2026)'
    default_fix = 'Pass a reviewed 2026 calculator result with the amount or field named in the message, then recalculate.'
    pass


def _need(ok, message):
    if not ok:
        raise CalculatorFlowError(message)


def _dec(value, label):
    if isinstance(value, bool) or value is None:
        raise CalculatorFlowError(f"{label} must be an amount.")
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise CalculatorFlowError(f"{label} must be an amount.") from None
    if not amount.is_finite():
        raise CalculatorFlowError(f"{label} must be a finite amount.")
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def _fmt(value):
    return f"{_dec(value, 'amount'):.2f}"


def _result(name, value):
    _need(type(value) is dict, f"{FORM_LABEL[name]} result must be a mapping.")
    if "tax_year" in value:
        _need(value["tax_year"] == 2026,
              f"{FORM_LABEL[name]} must be a 2026 result; build it with tax_year=2026.")
    return value


def _results(name, value, *, single_ok=True):
    if type(value) in (list, tuple):
        rows = list(value)
        _need(rows, f"{FORM_LABEL[name]} needs at least one result.")
        return [_result(name, row) for row in rows]
    _need(single_ok, f"{FORM_LABEL[name]} must be a list of results.")
    return [_result(name, value)]


def _require_keys(name, result, keys):
    missing = [k for k in keys if k not in result]
    _need(not missing, f"{FORM_LABEL[name]} result is missing {missing}; pass the real "
                      f"{FORM_LABEL[name]} result.")


def _merge(target, line, value, source, sources, label, scope):
    _need(line not in target,
          f"{label} line {line} is supplied by both {sources.get((scope, line), 'another source')} "
          f"and {source}.")
    target[line] = value
    sources[(scope, line)] = source


def resolve_2026_calculators(*, results, entered, itemized, schedule_a, schedule_c):
    """Validate and map 2026 calculator results.

    ``results`` maps calculator name -> result (only names provided).  Returns a
    plan with Schedule 1/2/3 leaves, capital additions, trace entries, notes and
    provisional source keys.
    """
    plan = {
        "schedule1": {"part1": {}, "part2": {}},
        "schedule2": {}, "schedule3": {},
        "capital": {"line4_add": ZERO, "line11_add": ZERO},
        "trace": {}, "notes": [], "provisional": set(), "line4b": None,
        "sources": {},
    }
    unknown = sorted(set(results) - set(CALCULATOR_NAMES))
    _need(not unknown, f"Unknown 2026 calculator(s): {unknown}.")
    if not results:
        return plan
    sources = plan["sources"]
    trace = plan["trace"]
    s1, s2, s3 = plan["schedule1"], plan["schedule2"], plan["schedule3"]

    def add_s1(part, line, value, name):
        _merge(s1[part], line, _fmt(value), name, sources, f"Schedule 1 ({part})", "schedule1")

    def add_s2(line, value, name):
        _merge(s2, line, _fmt(value), name, sources, "Schedule 2", "schedule2")

    def add_s3(line, value, name):
        _merge(s3, line, _fmt(value), name, sources, "Schedule 3", "schedule3")

    # Schedule B and Schedule E/F -------------------------------------------------
    if results.get("schedule_b") is not None:
        r = _result("schedule_b", results["schedule_b"])
        _require_keys("schedule_b", r, ("line4", "line6"))
        _need(_dec(entered["2b"], "Form 1040 line 2b") == _dec(r["line4"], "Schedule B line 4"),
              "Schedule B line 4 does not tie to Form 1040 line 2b (taxable interest).")
        _need(_dec(entered["3b"], "Form 1040 line 3b") == _dec(r["line6"], "Schedule B line 6"),
              "Schedule B line 6 does not tie to Form 1040 line 3b (ordinary dividends).")
        trace["schedule_b"] = r

    sched_e_net = None
    if results.get("schedule_e") is not None:
        r = _result("schedule_e", results["schedule_e"])
        _require_keys("schedule_e", r, ("line26",))
        sched_e_net = _dec(r["line26"], "Schedule E line 26")
        trace["schedule_e"] = r

    if results.get("form4835") is not None:
        r = _result("form4835", results["form4835"])
        _require_keys("form4835", r, ("line32",))
        trace["form4835"] = r
        farm_net = _dec(r["line32"], "Form 4835 line 32")
        # Form 4835 line 32 enters Schedule E line 40; Schedule E line 41 (Part I
        # total plus farm rental) enters Schedule 1 line 5.
        sched_e_net = (sched_e_net or ZERO) + farm_net
        plan["notes"].append("Form 4835 line 32 is combined into the Schedule E line 41 total "
                             "on Schedule 1 line 5; Schedule E line 40 is not separately retained.")
    if sched_e_net is not None:
        add_s1("part1", "5", sched_e_net, "schedule_e" if results.get("schedule_e") is not None else "form4835")

    if results.get("schedule_f") is not None:
        r = _result("schedule_f", results["schedule_f"])
        _require_keys("schedule_f", r, ("lines",))
        _need(type(r["lines"]) is dict and "34" in r["lines"],
              "Schedule F result needs lines 34 (net farm profit or loss).")
        add_s1("part1", "6", _dec(r["lines"]["34"], "Schedule F line 34"), "schedule_f")
        trace["schedule_f"] = r

    # Form 461 --------------------------------------------------------------------
    if results.get("form461") is not None:
        r = _result("form461", results["form461"])
        _require_keys("form461", r, ("schedule1_line_8p",))
        add_s1("part1", "8p", _dec(r["schedule1_line_8p"], "Form 461 Schedule 1 line 8p"), "form461")
        trace["form461"] = r

    # Form 5329 -------------------------------------------------------------------
    if results.get("form5329") is not None:
        r = _result("form5329", results["form5329"])
        part_keys = ("4", "8", "17", "25", "33", "41", "49", "51", "55", "61", "63")
        if "5" in r and "18" in r and not any(k in r for k in part_keys):
            # Already the 2026 Schedule 2 lines (for example the direct output of schedule2_lines_2026).
            lines = {"5": r["5"], "18": r["18"]}
        else:
            computed = r
            if not any(k in r for k in part_keys):
                if isinstance(r.get("computed"), dict):
                    computed = r["computed"]
                elif isinstance(r.get("lines"), dict):
                    computed = r["lines"]
            try:
                lines = schedule2_lines_2026(computed)
            except (ValueError, ArithmeticError) as exc:
                raise CalculatorFlowError(f"Form 5329 result is not a merged part output: {exc}") from None
            _need(any(k in computed for k in part_keys),
                  "Form 5329 result needs the merged part amounts (or Schedule 2 lines 5 and 18).")
        add_s2("5", lines["5"], "form5329")
        add_s2("18", lines["18"], "form5329")
        trace["form5329"] = r

    # Schedule 2 wage and Medicare taxes -----------------------------------------
    for name, key, line in (("form4137", "schedule_2_line_16a", "16a"),
                            ("form8919", "schedule_2_line_16b", "16b")):
        if results.get(name) is not None:
            r = _result(name, results[name])
            _require_keys(name, r, (key,))
            add_s2(line, _dec(r[key], f"{FORM_LABEL[name]} Schedule 2 line {line}"), name)
            trace[name] = r
    if results.get("form8959") is not None:
        r = _result("form8959", results["form8959"])
        cand = r.get("line_candidates")
        _need(type(cand) is dict and "schedule2.11" in cand and "schedule2.17b" in cand,
              "Form 8959 must be a 2026 result with Schedule 2 candidates 11 and 17b; "
              "the 2025 result lacks 17b.")
        add_s2("11", _dec(cand["schedule2.11"], "Form 8959 Schedule 2 line 11"), "form8959")
        add_s2("17b", _dec(cand["schedule2.17b"], "Form 8959 Schedule 2 line 17b"), "form8959")
        trace["form8959"] = r
    if results.get("form4972") is not None:
        r = _result("form4972", results["form4972"])
        _require_keys("form4972", r, ("lines",))
        _need(type(r["lines"]) is dict and "30" in r["lines"],
              "Form 4972 result needs line 30 (tax on lump-sum distributions).")
        add_s2("7", _dec(r["lines"]["30"], "Form 4972 line 30"), "form4972")
        trace["form4972"] = r
        plan["provisional"].add("i1040gi")

    # Schedule 3 credits ----------------------------------------------------------
    if results.get("form2441") is not None:
        r = _result("form2441", results["form2441"])
        _need(r.get("tax_year") == 2026, "Form 2441 must be a 2026 result; build it with tax_year=2026.")
        _require_keys("form2441", r, ("line11",))
        add_s3("2", _dec(r["line11"], "Form 2441 line 11"), "form2441")
        trace["form2441"] = r
    if results.get("form8880") is not None:
        r = results["form8880"]
        _need(type(r) is dict, "Form 8880 result must be a mapping.")
        if "tax_year" in r:
            _need(r["tax_year"] == 2026, "Form 8880 must be a 2026 result.")
        _require_keys("form8880", r, ("credit", "line7"))
        add_s3("4", _dec(r["credit"], "Form 8880 credit"), "form8880")
        trace["form8880"] = r
        plan["notes"].append("Form 8880 carries no tax_year in its result; build it with tax_year=2026.")
    if results.get("form5695") is not None:
        r = results["form5695"]
        _need(type(r) is dict, "Form 5695 result must be a mapping.")
        if "tax_year" in r:
            _need(r["tax_year"] == 2026, "Form 5695 must be a 2026 result.")
        _require_keys("form5695", r, ("schedule3_line5a",))
        add_s3("5a", _dec(r["schedule3_line5a"], "Form 5695 line 3"), "form5695")
        trace["form5695"] = r
    if results.get("form8801") is not None:
        r = _result("form8801", results["form8801"])
        _need(r.get("tax_year") == 2026, "Form 8801 must be a 2026 result; build it with tax_year=2026.")
        _require_keys("form8801", r, ("line25",))
        add_s3("6b", _dec(r["line25"], "Form 8801 line 25"), "form8801")
        trace["form8801"] = r
    if results.get("form8839") is not None:
        r = _result("form8839", results["form8839"])
        _need(r.get("tax_year") == 2026, "Form 8839 must be a 2026 result; build it with tax_year=2026.")
        _require_keys("form8839", r, ("line18",))
        add_s3("6c", _dec(r["line18"], "Form 8839 line 18"), "form8839")
        trace["form8839"] = r
    if results.get("form8396") is not None:
        r = results["form8396"]
        _need(type(r) is dict, "Form 8396 result must be a mapping.")
        if "tax_year" in r:
            _need(r["tax_year"] == 2026, "Form 8396 must be a 2026 result.")
        _require_keys("form8396", r, ("schedule3_line6g",))
        add_s3("6g", _dec(r["schedule3_line6g"], "Form 8396 Schedule 3 line 6g"), "form8396")
        trace["form8396"] = r
    if results.get("form8859") is not None:
        r = results["form8859"]
        _need(type(r) is dict, "Form 8859 result must be a mapping.")
        if "tax_year" in r:
            _need(r["tax_year"] == 2026, "Form 8859 must be a 2026 result.")
        _require_keys("form8859", r, ("schedule3_line6h",))
        add_s3("6h", _dec(r["schedule3_line6h"], "Form 8859 Schedule 3 line 6h"), "form8859")
        trace["form8859"] = r

    # Form 8962: net PTC to Schedule 3 line 9; excess advance PTC to Schedule 2 line 1a ---
    if results.get("form8962") is not None:
        r = _result("form8962", results["form8962"])
        _need(r.get("tax_year") == 2026, "Form 8962 must be a 2026 result; build it with tax_year=2026.")
        _require_keys("form8962", r, ("schedule3_line9", "schedule2_line1a"))
        net = _dec(r["schedule3_line9"], "Form 8962 net premium tax credit")
        excess = _dec(r["schedule2_line1a"], "Form 8962 excess advance premium tax credit")
        _need(net == 0 or excess == 0, "Form 8962 cannot have both a net PTC and an excess advance PTC.")
        add_s2("1a", excess, "form8962")
        add_s3("9", net, "form8962")
        trace["form8962"] = r
        plan["provisional"].update(r.get("provisional_sources") or ["f8962"])
        plan["notes"].append("Form 8962 uses the 2025 applicable figure table and federal poverty lines as "
                             "provisional 2026 placeholders; lines 28-29 are reserved on the 2026 face, so "
                             "the excess advance PTC on Schedule 2 line 1a is not capped.")

    # Form 3800: general business credit to Schedule 3 line 6a ---------------------
    if results.get("form3800") is not None:
        r = _result("form3800", results["form3800"])
        _need(r.get("tax_year") == 2026, "Form 3800 must be a 2026 result; build it with tax_year=2026.")
        _require_keys("form3800", r, ("schedule3_line6a",))
        add_s3("6a", _dec(r["schedule3_line6a"], "Form 3800 Schedule 3 line 6a"), "form3800")
        trace["form3800"] = r
        plan["provisional"].update(r.get("provisional_sources") or ["f3800"])

    # Form 8941: general business credit through Form 3800
    if results.get("form8941") is not None:
        r = _result("form8941", results["form8941"])
        _need(r.get("tax_year") == 2026, "Form 8941 must be a 2026 result; build it with tax_year=2026.")
        trace["form8941"] = r
        note = ("Form 8941 flows through Form 3800 Part III; enter its credit in the Form 3800 inputs and "
                "pass the Form 3800 result as form3800. It is kept in the trace only here.")
        if results.get("form3800") is None:
            note = ("Form 8941 is kept in the trace only: pass the Form 3800 result as form3800 so the general "
                    "business credit reaches Schedule 3 line 6a.")
        plan["notes"].append(note)

    # Form 4952 -> Schedule A line 9 ----------------------------------------------
    if results.get("form4952") is not None:
        r = _result("form4952", results["form4952"])
        _need(r.get("tax_year") == 2026, "Form 4952 must be a 2026 result; build it with tax_year=2026.")
        _require_keys("form4952", r, ("8",))
        allowed = _dec(r["8"], "Form 4952 line 8")
        if allowed:
            _need(itemized and schedule_a is not None,
                  "Form 4952 line 8 investment interest flows to Schedule A line 9; pass itemized=True "
                  "and a 2026 schedule_a whose line 9 equals the Form 4952 amount.")
            sc9 = (schedule_a.get("line_candidates") or {}).get("9")
            _need(sc9 is not None and _dec(sc9, "Schedule A line 9") == allowed,
                  "Form 4952 line 8 does not tie to the supplied 2026 Schedule A line 9; rebuild "
                  "Schedule A with investment_interest equal to the Form 4952 line 8 amount.")
        trace["form4952"] = r

    # Form 8582 -> Schedule E limitation ------------------------------------------
    if results.get("form8582") is not None:
        r = _result("form8582", results["form8582"])
        _require_keys("form8582", r, ("line9", "unallowed"))
        trace["form8582"] = r
        allowed = _dec(r["line9"], "Form 8582 line 9")
        if sched_e_net is not None and sched_e_net < 0:
            _need(-sched_e_net <= allowed,
                  f"Form 8582 allows {_fmt(allowed)} of the Schedule E rental loss, but Schedule E line 26 "
                  f"has a loss of {_fmt(-sched_e_net)}; set Schedule E line 22 to the allowed amount.")
        elif results.get("schedule_e") is None:
            plan["notes"].append("Form 8582 is kept in the trace only: pass schedule_e Part I with each "
                                 "property line 22 set to the Form 8582 allowed loss to limit Schedule 1 line 5.")

    # Form 8829 -> Schedule C line 30 tie -----------------------------------------
    if results.get("form8829") is not None:
        r = _result("form8829", results["form8829"])
        _require_keys("form8829", r, ("schedule_c_line30",))
        _need(type(schedule_c) is dict,
              "Form 8829 attaches to Schedule C line 30; pass schedule_c built with form8829=True "
              "and home_office equal to the Form 8829 amount.")
        try:
            sc_line29 = _dec(schedule_c["line29"], "Schedule C line 29")
            sc_line31 = _dec(schedule_c["line31"], "Schedule C line 31")
        except (KeyError, CalculatorFlowError):
            raise CalculatorFlowError("schedule_c needs lines 29 and 31 to tie Form 8829.") from None
        f8829_amount = _dec(r["schedule_c_line30"], "Form 8829 Schedule C line 30")
        _need(sc_line29 - sc_line31 == f8829_amount,
              "Form 8829 amount does not tie to Schedule C line 30 (line 29 less line 31); "
              "rebuild Schedule C with form8829=True and home_office equal to the Form 8829 amount.")
        trace["form8829"] = r

    # Form 8606 Part I -> Form 1040 line 4b ---------------------------------------
    if results.get("form8606") is not None:
        r = _result("form8606", results["form8606"])
        trace["form8606"] = r
        if "form_1040_line_4b" in r:
            amount = _dec(r["form_1040_line_4b"], "Form 8606 taxable amount")
            current = _dec(entered["4b"], "Form 1040 line 4b")
            if current == 0:
                plan["line4b"] = amount
            else:
                _need(current == amount,
                      f"Form 8606 taxable amount {_fmt(amount)} does not tie to Form 1040 line 4b "
                      f"{_fmt(current)}; enter 0 on line 4b to let Form 8606 supply it.")
        else:
            plan["notes"].append("Form 8606 result has no Form 1040 line 4b amount; kept in the trace only.")

    # Form 6781 -> Schedule D lines 4/11 ------------------------------------------
    if results.get("form6781") is not None:
        rows = _results("form6781", results["form6781"])
        for r in rows:
            _require_keys("form6781", r, ("line8", "line9"))
            plan["capital"]["line4_add"] += _dec(r["line8"], "Form 6781 line 8")
            plan["capital"]["line11_add"] += _dec(r["line9"], "Form 6781 line 9")
        trace["form6781"] = results["form6781"]

    # Capital leaf forms ----------------------------------------------------------
    if results.get("form6252") is not None:
        rows = _results("form6252", results["form6252"], single_ok=True)
        for r in rows:
            if not (r.get("tax_year") == 2026 and type(r.get("route")) is dict):
                raise CalculatorFlowError(
                    "form6252 for 2026 are not built from raw keyword dicts; pass results of "
                    "taxora.form6252.form6252(... tax_year=2026).")
        plan["capital"]["form6252"] = rows
    if results.get("form4684_b") is not None:
        r = _result("form4684_b", results["form4684_b"])
        _require_keys("form4684_b", r, ("to_form_4797_line_15", "to_form_4797_line_3", "to_schedule_a_line_17d"))
        plan["capital"]["form4684_b"] = r
    if results.get("form8824") is not None:
        rows = _results("form8824", results["form8824"], single_ok=True)
        for r in rows:
            _need(r.get("tax_year") == 2026,
                  "Form 8824 must be a 2026 result with 2026 routing keys; build it with tax_year=2026.")
            _require_keys("form8824", r, ("to_form_4797_line_17",))
            _need("to_form_4797_section_1231" in r or "to_schedule_d" in r,
                  "Form 8824 result needs to_form_4797_section_1231 or to_schedule_d.")
        plan["capital"]["form8824"] = rows
    return plan


def build_2026_capital_leaves(cap):
    """Build 2026 Schedule D leaves and the provisional 2026 Form 4797.

    ``cap`` is the capital mapping with 2026 calculator results:
    form6252 (list), form4684_b, form8824 (list), optional form4797_part1,
    form4797_inputs, line4_other, line11_other.  Form 4797 itself is the 2025
    form used as a provisional placeholder, so the 2026 Form 4684 line 15 is
    entered on the 2025 line 14 and the 2026 Form 8824 line 17 ordinary gain is
    entered on the 2025 line 16.
    """
    sales = list(cap.get("form6252") or ())
    exchanges = list(cap.get("form8824") or ())
    casualty_b = cap.get("form4684_b")
    part1 = list(cap.get("form4797_part1") or ())
    extra = dict(cap.get("form4797_inputs") or {})
    for key in ("part1", "line4", "pass_through"):
        _need(key not in extra, f"form4797_inputs sets {key} through capital_leaves; remove it.")
    extra.pop("line4", None)

    sd4 = _dec(cap.get("line4_other", "0"), "capital.line4_other")
    sd11 = _dec(cap.get("line11_other", "0"), "capital.line11_other")
    line3 = _dec(extra.pop("line3", "0"), "Form 4797 line 3")
    line5 = _dec(extra.pop("line5", "0"), "Form 4797 line 5")
    line14 = _dec(extra.pop("line14", "0"), "Form 4797 line 14")
    line16 = _dec(extra.pop("line16", "0"), "Form 4797 line 16")
    line10 = _dec(extra.pop("line10", "0"), "Form 4797 line 10")
    line15 = _dec(extra.pop("line15", "0"), "Form 4797 line 15")
    line4 = ZERO
    schedule_a_line17d = ZERO
    schedule_d_line4 = ZERO
    schedule_d_line11 = ZERO
    notes = []

    for r in sales:
        routes = r["route"]
        _need(type(routes) is dict, "Form 6252 result needs a route mapping.")
        schedule_d_line4 += _dec(routes.get("schedule_d_line4", "0"), "Form 6252 schedule_d_line4")
        schedule_d_line11 += _dec(routes.get("schedule_d_line11", "0"), "Form 6252 schedule_d_line11")
        line4 += _dec(routes.get("form4797_installment_long_term", "0"), "Form 6252 Form 4797 line 4")
        line10 += _dec(routes.get("form4797_installment_ordinary", "0"), "Form 6252 Form 4797 line 10")
        line15 += _dec(routes.get("form4797_installment_recapture", "0"), "Form 6252 Form 4797 line 15")

    if casualty_b is not None:
        # 2026 Form 4684 line 15 maps to the 2025 placeholder Form 4797 line 14.
        line14 += _dec(casualty_b["to_form_4797_line_15"], "Form 4684 line 15")
        line3 += _dec(casualty_b["to_form_4797_line_3"], "Form 4684 line 3")
        schedule_a_line17d += _dec(casualty_b["to_schedule_a_line_17d"], "Form 4684 line 17d")

    for r in exchanges:
        # 2026 Form 8824 line 17 maps to the 2025 placeholder Form 4797 line 16.
        line16 += _dec(r["to_form_4797_line_17"], "Form 8824 Form 4797 line 17")
        if "to_form_4797_section_1231" in r:
            line5 += _dec(r["to_form_4797_section_1231"], "Form 8824 section 1231 gain")
        if "to_schedule_d" in r:
            gain = _dec(r["to_schedule_d"], "Form 8824 Schedule D gain")
            which = r.get("schedule_d_line", "11")
            _need(which in ("4", "11"),
                  "Form 8824 result schedule_d_line must be '4' (short-term) or '11' (long-term).")
            if which == "4":
                schedule_d_line4 += gain
            else:
                schedule_d_line11 += gain
            if "schedule_d_line" not in r and gain:
                notes.append("Form 8824 line 22 capital gain is routed to Schedule D line 11 (long-term) "
                             "by default; set schedule_d_line='4' on the result for a short-term holding.")
        if _dec(r.get("line_14_reported_as_sale", "0"), "Form 8824 line 14"):
            notes.append("Form 8824 line 14 gain or loss on other property given up is reported as a sale; "
                         "route it on Schedule D or Form 4797 separately.")

    f4797 = None
    if part1 or any(v for v in (line3, line4, line5, line10, line14, line15, line16)) or extra:
        kwargs = dict(extra)
        f4797 = form4797(tax_year=2026, part1=part1, line3=_fmt(line3), line4=_fmt(line4),
                         line5=_fmt(line5), line10=_fmt(line10), line14=_fmt(line14),
                         line15=_fmt(line15), line16=_fmt(line16), **kwargs)
        sd11 += _dec(f4797["schedule_d_long_term_gain"], "Form 4797 Schedule D gain")
        line4_4797 = f4797["lines"]["18b"]
        schedule1_line4 = _dec(line4_4797, "Form 4797 line 18b")
    else:
        schedule1_line4 = ZERO

    return {
        "schedule_d": {"line4": _fmt(sd4 + schedule_d_line4), "line11": _fmt(sd11 + schedule_d_line11)},
        "schedule1_line4": _fmt(schedule1_line4),
        "form4797": f4797,
        "form6252": sales,
        "form8824": exchanges,
        "form4684_b": casualty_b,
        "schedule_a_line17d": schedule_a_line17d,
        "notes": notes,
        "provisional": list(f4797.get("provisional_sources", [])) if f4797 else [],
    }
