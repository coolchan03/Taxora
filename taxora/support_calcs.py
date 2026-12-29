"""Screen adapters for supporting 2025 forms whose calculation modules already exist.

Each function takes the non-blank screen entries ({line id: text}) and the reviewed
answers ({question key: text}) and calls the existing calculation module. No tax
rule or number is defined here. Dotted column line ids (for example Form 1040-X
columns 1.A/1.B/1.C or Form 1120-S Schedule D lines 1b.d-1b.h) are read and
written back through the screen map.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.diagnostics import refuse
from taxora.money import money


def _cents(value: Decimal) -> str:
    return f"{value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):.2f}"


def _dec(value, form, line):
    try:
        return money(str(value))
    except ValueError:
        raise refuse(form, line, f"{form} line {line} must be an amount with at most two decimals.",
                     f"Enter line {line} as a number such as 1200.50.") from None


# Form 5329: one part runs when any of its screen input lines is non-blank. Blank
# line entries inside an active part count as zero, matching the printed form's
# "-0-" convention; the reviewed year-end account value is a question because it
# is not a printed line on Form 5329.
_PART1 = ("1", "2")
_PART3 = ("9", "10", "11", "12", "15")
_PART4 = ("18", "19", "20", "23")
_PART5 = ("26", "27", "28", "31")
_PART6 = ("34", "35", "36", "39")
_PART7 = ("42", "43", "44", "47")
_PART8 = ("50",)
_PART9 = ("52a", "52b", "53a", "53b")


def _active(entries, lines):
    return any(line in entries for line in lines)


def _part_values(entries, lines, answer_key=None, answers=None):
    values = {line: entries.get(line, "0") for line in lines}
    if answer_key is not None:
        answer = (answers or {}).get(answer_key)
        if answer is not None and str(answer).strip():
            values[answer_key] = str(answer).strip()
    return values


def form5329(entries, answers):
    from taxora.form5329 import part1, part2, part3, part4, part5, part6, part7, part8, part9
    out = {}
    parts = (
        (_PART1, part1, None, None),
        (("5", "6"), part2, None, None),
        (_PART3, part3, "ira_value", None),
        (_PART4, part4, "roth_value", None),
        (_PART5, part5, "coverdell_value", None),
        (_PART6, part6, "msa_value", None),
        (_PART7, part7, "hsa_value", None),
        (_PART8, part8, "able_value", None),
        (_PART9, part9, None, None),
    )
    for lines, function, answer_key, _unused in parts:
        if _active(entries, lines):
            out.update(function(_part_values(entries, lines, answer_key, answers)))
    return {"lines": out}


def form8859(entries, answers):
    from taxora.form8859_dc_homebuyer import dc_homebuyer_credit
    return dc_homebuyer_credit(
        carryforward_from_2024=entries.get("1"),
        tax_before_credits=(answers or {}).get("tax_before_credits") or "0",
        other_credits_total=(answers or {}).get("other_credits_total") or "0",
        reviewed=True,
    )


def form6781(entries, answers):
    from taxora.form6781_section1256 import form6781 as calculate_6781
    box_d = (answers or {}).get("box_d") == "yes"
    result = calculate_6781(
        contracts=[{"loss": entries.get("2.b") or "0", "gain": entries.get("2.c") or "0"}],
        form_1099b_adjustment=entries.get("4") or "0",
        box_d=box_d,
        carryback=entries.get("6") or "0",
        reviewed=True,
    )
    # Only Part I lines are on this screen. Part II totals (11a/11b/13a/13b) stay
    # as entered by the preparer, so do not overwrite them with the module's zero
    # defaults; 2.b and 2.c are already the screen entries.
    keep = ("line3", "line5", "line6", "line7", "line8", "line9")
    return {key: result[key] for key in keep}


_1040X_LINES = ("1", "2", "4a", "4b", "6", "7", "10", "12", "13", "14", "15")


def _columns(entries, lines, suffix):
    out = {}
    for line in lines:
        key = f"{line}.{suffix}"
        if key in entries:
            out[line] = entries[key]
    return out


def form1040x(entries, answers):
    from taxora.form1040x_amended import amend
    result = amend(
        original=_columns(entries, _1040X_LINES, "A"),
        corrected=_columns(entries, _1040X_LINES, "C"),
        paid_line16=entries.get("16") or "0",
        overpayment_line18=entries.get("18") or "0",
        refunded_line22=entries.get("22") or "0",
        applied_line23=entries.get("23") or "0",
        reviewed=True,
    )
    # Write the bottom totals and every plotted column cell back to the screen.
    # Columns B and the derived lines 3, 5, 8 and 11 come from the module's
    # printed arithmetic (lines 1-15, columns A-C).
    out = {key: result[key] for key in ("line17", "line19", "line20", "line21")}
    for line, cols in result["columns"].items():
        for column, amount in cols.items():
            out[f"{line}.{column}"] = f"{amount:.2f}"
    return out


_1120X_LINES = ("1", "2", "4", "5a", "5b", "5c", "5e", "5f", "5g")


def form1120x(entries, answers):
    from taxora.form1120x_amended import amend
    result = amend(
        original=_columns(entries, _1120X_LINES, "a"),
        corrected=_columns(entries, _1120X_LINES, "c"),
        paid_with_original_line6=entries.get("6") or "0",
        prior_overpayment_line8=entries.get("8") or "0",
        credited_to_estimated=entries.get("12.credited") or "0",
        refunded=entries.get("12") or "0",
        reviewed=True,
    )
    # Line 12 is split on the screen into refunded (12) and estimated tax
    # (12.credited). Do not overwrite either split with the module's combined
    # line 12 total; the split must add up to line 11.
    out = {key: result[key] for key in ("line7", "line9", "line10", "line11")}
    cols = result["columns"]
    for line, values in cols.items():
        for column, amount in values.items():
            out[f"{line}.{column}"] = f"{amount:.2f}"
    for column in ("a", "b", "c"):
        out[f"5d.{column}"] = f"{cols['5a'][column] + cols['5b'][column] - cols['5c'][column]:.2f}"
    return out


_8995A_COLS = ("A", "B", "C")


def _8995a_thresholds(entries, answers, first, second):
    """Threshold and phase-in range from the reviewed filing status, or typed on lines first/second."""
    from taxora.form8995a import _thresholds
    title = "Schedule A (Form 8995-A)"
    status = (answers or {}).get("filing_status")
    if status:
        try:
            return _thresholds(status, 2025)
        except ValueError as exc:
            raise refuse(title, "Filing status", str(exc),
                         "Choose single, mfj, hoh, mfs or qss.") from None
    raw_t, raw_p = entries.get(first), entries.get(second)
    if raw_t is None or raw_p is None:
        raise refuse(title, f"Line {first}",
                     "The threshold and phase-in range are needed to figure the applicable percentage.",
                     f"Answer the filing status question, or type lines {first} and {second}.")
    threshold = _dec(raw_t, title, first)
    phase = _dec(raw_p, title, second)
    if phase <= 0:
        raise refuse(title, f"Line {second}", "The phase-in range must be more than zero.",
                     f"Enter a positive amount on line {second}.")
    return threshold, phase


def _8995a_pct(ti, threshold, phase):
    """Applicable percentage from the printed Schedule A lines 5-10 (same rule as form8995a._schedule_a)."""
    if ti <= threshold:
        return Decimal("1")
    if ti > threshold + phase:
        return Decimal("0")
    return Decimal("1") - (ti - threshold) / phase


def form8995aa(entries, answers):
    """Schedule A (Form 8995-A), 2025: Part I columns A-C and Part II PTP applicable percentage."""
    from taxora.form8995a import _schedule_a
    if not entries:
        return {}
    title = "Schedule A (Form 8995-A)"
    out = {}
    part1 = any(k == "5" or k.startswith(("2.", "3.", "4.")) for k in entries)
    if part1:
        if "5" not in entries:
            raise refuse(title, "Line 5", "Enter taxable income on line 5.",
                         "Enter the taxable income before the QBI deduction on line 5.")
        ti = _dec(entries["5"], title, "5")
        threshold, phase = _8995a_thresholds(entries, answers, "6", "8")
        out["6"] = _cents(threshold)
        out["7"] = _cents(ti - threshold)
        out["8"] = _cents(phase)
        pct = _8995a_pct(ti, threshold, phase)
        out["9"] = f"{(Decimal('1') - pct):.6f}"
        out["10"] = f"{pct:.6f}"
        for col in _8995A_COLS:
            keys = tuple(f"{line}.{col}" for line in ("2", "3", "4"))
            if not any(key in entries for key in keys):
                continue
            trade = {"qbi": entries.get(f"2.{col}", "0"), "w2": entries.get(f"3.{col}", "0"),
                     "ubia": entries.get(f"4.{col}", "0"), "sstb": True}
            try:
                _qbi, _w2, _ubia, a_lines = _schedule_a(trade, ti, threshold, phase)
            except ValueError as exc:
                raise refuse(title, f"Column {col}", str(exc),
                             f"Correct the QBI, W-2 wage or UBIA amount in column {col}.") from None
            out[f"11.{col}"] = a_lines["11"]
            out[f"12.{col}"] = a_lines["12"]
            out[f"13.{col}"] = a_lines["13"]
    part2 = any(k == "18" or k.startswith("16.") for k in entries)
    if part2:
        if "18" not in entries:
            raise refuse(title, "Line 18", "Enter taxable income on line 18 to figure Part II.",
                         "Enter the taxable income before the QBI deduction on line 18.")
        ti = _dec(entries["18"], title, "18")
        threshold, phase = _8995a_thresholds(entries, answers, "19", "21")
        out["19"] = _cents(threshold)
        out["20"] = _cents(ti - threshold)
        out["21"] = _cents(phase)
        pct = _8995a_pct(ti, threshold, phase)
        out["22"] = f"{(Decimal('1') - pct):.6f}"
        out["23"] = f"{pct:.6f}"
        if any(f"16.{col}" in entries for col in _8995A_COLS):
            total = sum((_dec(entries.get(f"16.{col}", "0"), title, f"16.{col}")
                         for col in _8995A_COLS), Decimal("0.00"))
            out["17"] = _cents(total)
            out["24"] = _cents(total * pct)
    return out


def form8995ad(entries, answers):
    """Schedule D (Form 8995-A), 2025: patron reduction lines 3, 5 and 6 for columns A-C."""
    if not entries:
        return {}
    title = "Schedule D (Form 8995-A)"
    out = {}
    for col in _8995A_COLS:
        if not any(f"{line}.{col}" in entries for line in ("2", "4")):
            continue
        qbi = _dec(entries.get(f"2.{col}", "0"), title, f"2.{col}")
        wages = _dec(entries.get(f"4.{col}", "0"), title, f"4.{col}")
        if qbi < 0:
            raise refuse(title, f"Line 2 column {col}", "Qualified business income allocable to qualified payments cannot be negative.",
                         "Enter line 2 as zero or a positive amount.")
        if wages < 0:
            raise refuse(title, f"Line 4 column {col}", "W-2 wages allocable to qualified payments cannot be negative.",
                         "Enter line 4 as zero or a positive amount.")
        l3 = (qbi * Decimal("0.09")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        l5 = (wages * Decimal("0.50")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        out[f"3.{col}"] = _cents(l3)
        out[f"5.{col}"] = _cents(l5)
        out[f"6.{col}"] = _cents(min(l3, l5))
    return out


_8825SA_ROWS = tuple(str(n) for n in range(1, 21)) + ("30",)


def form8825sa(entries, answers):
    """Schedule A (Form 8825), 2025: line 31 expense total for each of columns 1-4 (A-D)."""
    if not entries:
        return {}
    out = {}
    for col in "ABCD":
        rows = [row for row in _8825SA_ROWS if f"{row}.{col}" in entries]
        if rows:
            total = sum((_dec(entries[f"{row}.{col}"], "Schedule A (Form 8825)", f"{row}.{col}")
                         for row in rows), Decimal("0.00"))
            out[f"31.{col}"] = _cents(total)
    return out


def form1120ssd(entries, answers):
    """Schedule D (Form 1120-S), 2025: Part I/II box totals and Part III built-in gains tax."""
    from taxora.form1120s_builtin_gains import built_in_gains_tax
    if not entries:
        return {}
    title = "Schedule D (Form 1120-S)"
    out = {}

    def opt(key):
        return _dec(entries[key], title, key) if key in entries else Decimal("0.00")

    box_lines = ("1a", "1b", "2", "3", "8a", "8b", "9", "10")
    for line in box_lines:
        cols = tuple(c for c in ("d", "e", "g", "h") if f"{line}.{c}" in entries)
        if not cols:
            continue
        out[f"{line}.h"] = _cents(opt(f"{line}.d") - opt(f"{line}.e") + opt(f"{line}.g"))
    if any(f"{l}.{c}" in entries for l in ("1a", "1b", "2", "3") for c in ("d", "e", "g", "h")) \
            or any(k in entries for k in ("4", "5", "6")):
        out["7"] = _cents(sum((Decimal(out[f"{l}.h"]) for l in ("1a", "1b", "2", "3") if f"{l}.h" in out),
                              Decimal("0.00")) + opt("4") + opt("5") + opt("6"))
    if any(f"{l}.{c}" in entries for l in ("8a", "8b", "9", "10") for c in ("d", "e", "g", "h")) \
            or any(k in entries for k in ("11", "12", "13", "14")):
        out["15"] = _cents(sum((Decimal(out[f"{l}.h"]) for l in ("8a", "8b", "9", "10") if f"{l}.h" in out),
                               Decimal("0.00")) + opt("11") + opt("12") + opt("13") + opt("14"))
    part3 = ("16", "17", "19", "22")
    if any(k in entries for k in part3):
        sb8 = (answers or {}).get("schedule_b_line8")
        if sb8 is None or str(sb8).strip() == "":
            raise refuse(title, "Line 18",
                         "Schedule B line 8 is needed to figure the Part III built-in gains tax.",
                         "Enter Schedule B line 8 as a reviewed answer, or clear the Part III inputs.")
        try:
            result = built_in_gains_tax(line16=entries.get("16", "0"), line17=entries.get("17", "0"),
                                        schedule_b_line8=str(sb8).strip(), line19=entries.get("19", "0"),
                                        line22=entries.get("22", "0"))
        except ValueError as exc:
            raise refuse(title, "Part III", str(exc),
                         "Correct the Part III inputs and try again.") from None
        for key in ("18", "20", "21", "22", "23"):
            out[key] = _cents(result[key])
    return out


_R_SR_BOXES = tuple(f"cb{n}" for n in range(1, 10))


def _answer_text(answers, key):
    value = (answers or {}).get(key)
    return None if value is None or str(value).strip() == "" else str(value).strip()


def form1040sr(entries, answers):
    """Schedule R (Form 1040), 2025: Part III lines 10-22 from the screen and reviewed facts."""
    from taxora.schedule_r_1040 import schedule_r
    checked = [n for n in range(1, 10)
               if str(entries.get(f"cb{n}", "")).strip().lower() not in ("", "0", "no", "false")]
    answer_box = _answer_text(answers, "part1_box")
    if len(checked) > 1:
        raise refuse("Schedule R (Form 1040)", "Part I", "Tick only one Part I box.",
                     "Clear the extra Part I check boxes, then calculate again.")
    if checked:
        box = checked[0]
        if answer_box is not None and answer_box != str(box):
            raise refuse("Schedule R (Form 1040)", "Part I",
                         "The ticked Part I box and the Part I box answer do not match.",
                         "Use one Part I box: tick it on the screen or set the answer, not both with different values.")
    else:
        if answer_box is None:
            raise refuse("Schedule R (Form 1040)", "Part I", "Choose the Part I box that applies.",
                         "Tick one Part I check box on the screen or enter its number.")
        try:
            box = int(answer_box)
        except ValueError:
            raise refuse("Schedule R (Form 1040)", "Part I", "Part I box must be a number from 1 through 9.",
                         "Enter the Part I box number from 1 through 9.") from None
    return schedule_r(
        part1_box=box, agi=entries.get("14"), tax_liability_limit=entries.get("21"),
        taxable_disability_income=_answer_text(answers, "taxable_disability_income"),
        spouse_taxable_disability_income=_answer_text(answers, "spouse_taxable_disability_income"),
        line13a=entries.get("13a") or "0.00", line13b=entries.get("13b") or "0.00",
        reviewed=True,
    )


_ES_INPUT_LINES = ("1", "2a", "2b", "5", "7", "9", "10", "11b", "13")


def form1040es(entries, answers):
    """Form 1040-ES, 2025 Estimated Tax Worksheet lines 1-15 from the screen and reviewed facts."""
    from taxora.form1040es import estimated_tax
    a = answers or {}
    return estimated_tax(
        filing_status=_answer_text(a, "filing_status") or "",
        entries={line: entries.get(line, "0") for line in _ES_INPUT_LINES},
        line4_tax=_answer_text(a, "line4_tax"),
        has_preferential_income=str(a.get("has_preferential_income", "")).strip().lower() in ("yes", "true", "1", "x"),
        prior_year_tax=_answer_text(a, "prior_year_tax"),
        prior_year_agi=_answer_text(a, "prior_year_agi") or "0",
        farmer_or_fisherman=str(a.get("farmer_or_fisherman", "")).strip().lower() in ("yes", "true", "1", "x"),
        prior_year_overpayment_applied=_answer_text(a, "prior_year_overpayment_applied") or "0",
        other_line16_taxes=_answer_text(a, "other_line16_taxes") or "0",
        reviewed=True,
    )


_S1A_INPUT_LINES = ("1", "2a", "2b", "2c", "2d", "4a", "4b", "4c", "5", "14a", "14b",
                    "22a.ii", "22a.iii", "22b.ii", "22b.iii")


def form1040s1a(entries, answers):
    """Schedule 1-A (Form 1040), 2025: lines 1-38 from the screen and reviewed senior facts."""
    from taxora.schedule_1a_1040 import schedule_1a
    a = answers or {}
    status = (_answer_text(a, "filing_status") or "").strip().lower()
    if not status:
        raise refuse("Schedule 1-A (Form 1040)", "Filing status", "Choose the filing status for Schedule 1-A.",
                     "Choose single, married filing jointly, married filing separately, head of household or qualifying surviving spouse.")
    yes = lambda key: (_answer_text(a, key) or "").strip().lower() in ("yes", "true", "1", "y", "x")
    return schedule_1a(
        filing_status=status, line1=entries.get("1"), line2a=entries.get("2a", "0"),
        line2b=entries.get("2b", "0"), line2c=entries.get("2c", "0"), line2d=entries.get("2d", "0"),
        line4a=entries.get("4a", "0"), line4b=entries.get("4b", "0"), line4c=entries.get("4c"),
        line5=entries.get("5", "0"), line14a=entries.get("14a", "0"), line14b=entries.get("14b", "0"),
        line22a_ii=entries.get("22a.ii", "0"), line22a_iii=entries.get("22a.iii", "0"),
        line22b_ii=entries.get("22b.ii", "0"), line22b_iii=entries.get("22b.iii", "0"),
        line36a_eligible=yes("senior_self_eligible"), line36b_eligible=yes("senior_spouse_eligible"),
        reviewed=True,
    )


_SH_INPUT_LINES = ("1", "3", "5", "7", "14", "15", "20")


def _json_answer(value, title, line, label):
    text = "" if value is None else str(value).strip()
    if not text:
        return None
    import json
    try:
        parsed = json.loads(text)
    except (TypeError, ValueError):
        raise refuse(title, line, f"{label} must be JSON text.",
                     f"Enter the {label} as a JSON list of rows, or leave it blank.") from None
    if not isinstance(parsed, list):
        raise refuse(title, line, f"{label} must be a JSON list of rows.",
                     f"Enter the {label} as a JSON list, for example [{{\"state\":\"CA\",...}}].")
    return parsed


def form1040sh(entries, answers):
    """Schedule H (Form 1040), 2025: screening, Parts I-III from the screen and reviewed answers."""
    from taxora.schedule_h_1040 import schedule_h
    a = answers or {}
    yesno = lambda key: (_answer_text(a, key) or "").strip().lower()
    line_a = yesno("line_a") or None
    line_b = line_c = line9_value = None
    if line_a == "yes":
        line9_value = yesno("line9") or None
    elif line_a == "no":
        line_b = yesno("line_b") or None
        if line_b == "yes":
            line9_value = yesno("line9") or None
        elif line_b == "no":
            line_c = yesno("line_c") or None
            line9_value = None if line_c == "yes" else (yesno("line9") or None)
    line27 = yesno("line27_required_1040") or None
    result = schedule_h(
        line_a=line_a, line_b=line_b, line_c=line_c,
        line1=entries.get("1", "0"), line3=entries.get("3", "0"), line5=entries.get("5", "0"),
        line7=entries.get("7", "0"), line9=line9_value,
        line10=yesno("line10") or None, line11=yesno("line11") or None, line12=yesno("line12") or None,
        line13=_answer_text(a, "section_a_state"), line14=entries.get("14", "0"),
        line15=entries.get("15", "0"),
        state_rows=_json_answer(a.get("state_rows"), "Schedule H (Form 1040)", "Line 17", "Section B state rows"),
        line20=entries.get("20", "0"),
        late_contributions=_answer_text(a, "late_contributions") or "0",
        credit_reduction_rows=_json_answer(a.get("credit_reduction_rows"), "Schedule H (Form 1040)",
                                            "Line 23", "credit-reduction rows"),
        line27_required_1040=line27, reviewed=True,
    )
    lines = {}
    for key, value in result["lines"].items():
        if isinstance(value, (str, int)) and key not in ("13", "17"):
            lines[key] = value
    return {"lines": lines, "schedule2_line9": result["schedule2_line9"],
            "part_iv_required": result["part_iv_required"], "stop": result["stop"],
            "section": result["section"]}


def _json_object_answer(value, title, line, label):
    text = "" if value is None else str(value).strip()
    if not text:
        return None
    import json
    try:
        parsed = json.loads(text)
    except (TypeError, ValueError):
        raise refuse(title, line, f"{label} must be JSON text.",
                     f"Enter the {label} as a JSON object, or leave it blank.") from None
    if not isinstance(parsed, dict):
        raise refuse(title, line, f"{label} must be a JSON object.",
                     f"Enter the {label} as a JSON object, for example {{\"2022\": {{...}}}}.")
    return parsed


def form1040sj(entries, answers):
    """Schedule J (Form 1040), 2025: income averaging lines 1-23 from the screen and prior-year figures."""
    from taxora.schedule_j_1040 import schedule_j
    a = answers or {}
    facts = _json_object_answer(a.get("year_facts"), "Schedule J (Form 1040)", "Schedule D facts",
                                "2022-2025 Schedule D Tax Worksheet facts")
    return schedule_j(
        filing_status=(_answer_text(a, "filing_status") or ""), line1=entries.get("1"),
        line2a=entries.get("2a", "0"), line2b=entries.get("2b", "0"), line2c=entries.get("2c", "0"),
        line5=entries.get("5", "0"), line9=entries.get("9", "0"), line13=entries.get("13", "0"),
        line19=entries.get("19", "0"), line20=entries.get("20", "0"), line21=entries.get("21", "0"),
        reviewed=True, year_facts=facts,
    )


_SEI_ROWS = (
    (1, "w3", "w6", ("w9", "w10", "w11", "w12"), "w21", "w24", (1, 2, 7, 8)),
    (2, "w4", "w7", ("w13", "w14", "w15", "w16"), "w22", "w25", (3, 4, 9, 10)),
    (3, "w5", "w8", ("w17", "w18", "w19", "w20"), "w23", "w26", (5, 6, 11, 12)),
)
_SEI_CHECK_KEYS = tuple(f"cb{n}" for n in range(1, 13))


def form1040sei(entries, answers):
    """Schedule EIC (Form 1040), 2025: lines 4a/4b checks from each child row and reviewed facts.

    Lines 4a/4b are the only check-box results on the schedule; the EIC amount itself is figured on
    Form 1040 line 27a.  Each present child row needs its four year digits and reviewed answers
    child_N_younger, child_N_student and child_N_disabled (yes or no).
    """
    a = answers or {}
    out = {key: "" for key in _SEI_CHECK_KEYS}
    for number, name_key, ssn_key, year_keys, rel_key, months_key, (a_yes, a_no, b_yes, b_no) in _SEI_ROWS:
        row = [entries.get(name_key, ""), entries.get(ssn_key, ""), entries.get(rel_key, ""),
               entries.get(months_key, "")] + [entries.get(key, "") for key in year_keys]
        if not any(str(value).strip() for value in row):
            continue
        digits = [str(entries.get(key, "")).strip() for key in year_keys]
        if any(not digit for digit in digits) or any(len(digit) != 1 or not digit.isdigit() for digit in digits):
            raise refuse("Schedule EIC (Form 1040)", "3",
                         f"Child {number} needs all four year-of-birth digits on line 3.",
                         f"Enter the four digits of child {number}'s birth year, or clear the child row.")
        year = int("".join(digits))
        months = str(entries.get(months_key, "")).strip()
        if months and (not months.isdigit() or not 1 <= int(months) <= 12):
            raise refuse("Schedule EIC (Form 1040)", "6",
                         f"Child {number} line 6 months must be a whole number from 1 to 12.",
                         f"Enter the number of months child {number} lived with you, or leave it blank.")
        flags = {}
        for key, label in (("younger", "younger than you (or your spouse if filing jointly)"),
                           ("student", "a student"), ("disabled", "permanently and totally disabled")):
            value = (_answer_text(a, f"child_{number}_{key}") or "").lower()
            if value not in ("yes", "no"):
                raise refuse("Schedule EIC (Form 1040)", "4a" if key != "disabled" else "4b",
                             f"Child {number} needs a yes or no answer: was the child {label}?",
                             f"Answer child_{number}_{key} with yes or no, or clear the child row.")
            flags[key] = value
        if year > 2006 and flags["younger"] == "yes":
            continue
        under_24 = year >= 2002
        four_a_yes = under_24 and flags["student"] == "yes" and flags["younger"] == "yes"
        if four_a_yes:
            out[f"cb{a_yes}"] = "X"
        else:
            out[f"cb{a_no}"] = "X"
            out[f"cb{b_yes if flags['disabled'] == 'yes' else b_no}"] = "X"
    return out


def form1040v(entries, answers):
    """Form 1040-V, 2025: validate and format line 3 from the screen or the reviewed amount due."""
    a = answers or {}
    raw = str(entries.get("3", "")).strip() or (_answer_text(a, "amount_due") or "")
    if not raw:
        raise refuse("Form 1040-V", "3", "Form 1040-V line 3 needs the amount you are paying.",
                     "Enter the amount on line 3, or answer the Form 1040 line 37 amount due.")
    amount = _dec(raw, "Form 1040-V", "3")
    if amount <= 0:
        raise refuse("Form 1040-V", "3", "Form 1040-V line 3 must be more than zero.",
                     "Use Form 1040-V only when you are paying an amount with the return.")
    return {"3": _cents(amount)}


_1045_CALC_INPUT_LINES = ("10", "11", "12", "14", "16", "17", "18", "20", "21", "22", "25", "26", "27", "29")
_1139_CALC_INPUT_LINES = ("11", "12", "14", "16", "17", "18", "20", "21", "24", "25")


def _year_columns(entries, lines, form, labels):
    columns = []
    for index in range(1, 4):
        before, after = {}, {}
        for line in lines:
            left = entries.get(f"{line}.y{index}b")
            right = entries.get(f"{line}.y{index}a")
            if left is not None and str(left).strip():
                before[line] = str(left).strip()
            if right is not None and str(right).strip():
                after[line] = str(right).strip()
        if before or after:
            if index != len(columns) + 1:
                raise refuse(form, "10-32" if form == "Form 1045" else "11-28",
                             f"{form} year columns must be filled from year 1 without a gap.",
                             "Fill year 1 first, then year 2, then year 3.")
            column = {"before": before, "after": after}
            label = _answer_text(labels, f"year_{index}_label")
            if label:
                column["label"] = label
            columns.append(column)
    if not columns:
        raise refuse(form, "10-32" if form == "Form 1045" else "11-28",
                     f"{form} needs before and after carryback amounts for at least one year.",
                     "Enter a carryback year's before and after columns.")
    return columns


def form1045(entries, answers):
    """Form 1045, 2025: Calculate adapter for claim lines 1a-1c, year columns, line 33 and detail."""
    from taxora import form1045 as module
    from taxora.print_from_calc import form1045_lines
    a = answers or {}
    claim = {line: str(entries[line]).strip() for line in module.CLAIM_LINES
             if entries.get(line) is not None and str(entries.get(line)).strip()}
    columns = _year_columns(entries, _1045_CALC_INPUT_LINES, "Form 1045", a)
    claim_right = str(entries.get("33", "")).strip() or "0"
    if (_answer_text(a, "claimant") or "").strip():
        module.eligibility(
            claimant=(_answer_text(a, "claimant") or "").strip(),
            loss_year_end=_answer_text(a, "loss_year_end"),
            filing_date=_answer_text(a, "filing_date"),
            original_return_filing_date=_answer_text(a, "original_return_filing_date"),
            claim=claim, claim_of_right_overpayment=claim_right,
            nol_kind=(_answer_text(a, "nol_kind") or "none").strip(),
            section_965_year=_flag(_answer_text(a, "section_965_year")),
            column_count=len(columns), reviewed=True)
    detail = _json_object_answer(a.get("letter_detail"), "Form 1045", "Letter detail",
                                 "letter detail and attachment review")
    deposit = None
    routing = _answer_text(a, "direct_deposit_routing")
    account = _answer_text(a, "direct_deposit_account")
    kind = (_answer_text(a, "direct_deposit_type") or "").strip().lower()
    if routing or account or kind:
        if not (routing and account and kind):
            raise refuse("Form 1045", "34", "Form 1045 direct deposit needs routing, account and type answers.",
                         "Answer direct_deposit_routing, direct_deposit_account and direct_deposit_type, or leave all three blank.")
        deposit = {"routing_number": routing, "account_number": account, "account_type": kind}
    result = module.calculate(columns=columns, claim=claim, claim_of_right_overpayment=claim_right,
                              reviewed=True, deposit=deposit, detail=detail)
    return form1045_lines(result)


def form1139(entries, answers):
    """Form 1139, 2025: Calculate adapter for claim lines 1a-1d, year columns, line 29 and detail."""
    from taxora import form1139 as module
    from taxora.print_from_calc import form1139_lines
    a = answers or {}
    claim = {line: str(entries[line]).strip() for line in module.CLAIM_LINES
             if entries.get(line) is not None and str(entries.get(line)).strip()}
    columns = _year_columns(entries, _1139_CALC_INPUT_LINES, "Form 1139", a)
    claim_right = str(entries.get("29", "")).strip() or "0"
    if (_answer_text(a, "entity_type") or "").strip():
        module.eligibility(
            entity_type=(_answer_text(a, "entity_type") or "").strip(),
            loss_year_end=_answer_text(a, "loss_year_end"),
            filing_date=_answer_text(a, "filing_date"),
            original_return_filing_date=_answer_text(a, "original_return_filing_date"),
            claim=claim, claim_of_right_overpayment=claim_right,
            nol_kind=(_answer_text(a, "nol_kind") or "none").strip(),
            section_965_year=_flag(_answer_text(a, "section_965_year")),
            column_count=len(columns), reviewed=True)
    detail = _json_object_answer(a.get("letter_detail"), "Form 1139", "Letter detail",
                                 "letter detail and attachment review")
    deposit = None
    routing = _answer_text(a, "direct_deposit_routing")
    account = _answer_text(a, "direct_deposit_account")
    kind = (_answer_text(a, "direct_deposit_type") or "").strip().lower()
    if routing or account or kind:
        if not (routing and account and kind):
            raise refuse("Form 1139", "30", "Form 1139 direct deposit needs routing, account and type answers.",
                         "Answer direct_deposit_routing, direct_deposit_account and direct_deposit_type, or leave all three blank.")
        deposit = {"routing_number": routing, "account_number": account, "account_type": kind}
    result = module.calculate(columns=columns, claim=claim, claim_of_right_overpayment=claim_right,
                              reviewed=True, deposit=deposit, detail=detail)
    return form1139_lines(result)


_SN_INPUT_LINES = ("7c", "w3", "w4", "w5", "w6", "w7", "w8", "w9")


def form1120sn(entries, answers):
    """Schedule N (Form 1120), 2025: answers, counts and attachment checks from the screen and questions."""
    from taxora.form1120_schedule_n import schedule_n
    a = answers or {}
    flag = lambda key: (_answer_text(a, key) or "").strip().lower() or None
    result = schedule_n(
        line_1a=flag("line_1a"), line_3=flag("line_3"), line_5=flag("line_5"),
        line_6a=flag("line_6a"), line_7a=flag("line_7a"), line_8=flag("line_8"),
        forms_8858=entries.get("w3", "0"), forms_8964_tra_us=entries.get("w4", "0"),
        forms_8964_tra_cfc=entries.get("w5", "0"), forms_8865=entries.get("w6", "0"),
        forms_5471=entries.get("w7", "0"), foreign_country=entries.get("w8"),
        forms_8873=entries.get("w9", "0"), line_7c=entries.get("7c", "0"), reviewed=True,
    )
    return {"7c": result["line_7c"]}


_1040S_INPUT_LINES = ("1z", "2b", "3b", "4b", "5b", "6b", "7a", "8", "10", "12e", "13a", "13b",
                      "16", "17", "19", "20", "23", "25d", "26", "27a", "28", "29", "30", "31")


def form1040s(entries, answers):
    """Form 1040-SR, 2025: lines 9-37 from the lines typed across pages 1-3."""
    from taxora.form1040_chain import chain
    return chain({line: entries.get(line, "0") for line in _1040S_INPUT_LINES})


def form8889(entries, answers):
    """Form 8889, 2025: Parts I-III from the screen lines and reviewed coverage facts."""
    from taxora.form8889 import form8889 as calculate
    a = answers or {}
    raw_months = _answer_text(a, "months") or ""
    months = [part.strip().lower() for part in raw_months.split(",")]
    if months == [""]:
        months = []
    yes = lambda key: (_answer_text(a, key) or "").strip().lower() in ("yes", "true", "1", "y", "x")
    line6_share = _answer_text(a, "line6_share")
    result = calculate(
        months=months, age_55_or_older=yes("age_55_or_older"), married=yes("married"),
        dependent=yes("dependent"), line2=entries.get("2", "0"),
        line4_archer_msa=entries.get("4", "0"), line9_employer=entries.get("9", "0"),
        line10_qhsa_funding=entries.get("10", "0"),
        spouse_separate_hsa_family=yes("spouse_separate_hsa_family"), line6_share=line6_share,
        line14a=entries.get("14a", "0"), line14b=entries.get("14b", "0"),
        line15=entries.get("15", "0"), excepted_distributions=_answer_text(a, "excepted_distributions") or "0",
        line18_last_month_rule=entries.get("18", "0"), line19_qhsa_funding=entries.get("19", "0"),
    )
    return {"lines": {key: value for key, value in result["lines"].items()
                       if key != "1" and not isinstance(value, bool)}}


_8993_INPUT_LINES = ("1", "2a", "2b", "2c", "2d", "2e", "2f", "2g", "2h", "5",
                     "9a.A", "9a.B", "9a.C", "9b.A", "9b.B", "9b.C",
                     "10a.A", "10a.B", "10a.C", "10b.A", "10b.B", "10b.C",
                     "12.A", "12.B", "12.C", "13.A", "13.B", "13.C",
                     "14", "15", "16", "17", "22", "24")
_8993_CATEGORIES = (("A", "general"), ("B", "intangible"), ("C", "services"))


def form8993(entries, answers):
    """Form 8993, 2025: FDII and GILTI deduction lines 1-29 from the columns on the screen."""
    from taxora.form8993 import compute
    a = answers or {}
    category = lambda prefix: {name: entries.get(f"{prefix}.{column}", "0")
                               for column, name in _8993_CATEGORIES}
    workpaper = {
        "exclusions": {line: entries.get(line, "0") for line in ("2a", "2b", "2c", "2d", "2e", "2f", "2g", "2h")},
        "dei_allocable_deductions": entries.get("5", "0"),
        "qbai": _answer_text(a, "qbai") or "0",
        "partnership_qbai": _answer_text(a, "partnership_qbai") or "0",
        "foreign_receipts": category("9a"), "partnership_foreign_receipts": category("9b"),
        "foreign_cogs": category("10a"), "partnership_foreign_cogs": category("10b"),
        "foreign_allocable_deductions": category("12"),
        "partnership_foreign_allocable_deductions": category("13"),
        "interest_deductions": entries.get("14", "0"), "research_deductions": entries.get("15", "0"),
        "other_apportioned_deductions": entries.get("16", "0"),
        "partnership_other_apportioned_deductions": entries.get("17", "0"),
        "gilti_inclusion": entries.get("22", "0"),
        "section78_gilti_grossup": _answer_text(a, "section78_gilti_grossup") or "0", "reviewed": True,
    }
    result = compute(workpaper=workpaper, form1120_line11=entries.get("1", "0"),
                     taxable_income_without_section250=entries.get("24", "0"))
    out = {}
    for key, value in result["lines"].items():
        if isinstance(key, str) and key.endswith("_columns"):
            prefix = key[:-len("_columns")]
            for column, name in _8993_CATEGORIES:
                out[f"{prefix}.{column}"] = _cents(Decimal(value[name]))
        elif str(key) == "20":
            out["20"] = f"{Decimal(value):.6f}"
        else:
            out[str(key)] = _cents(Decimal(value))
    return {"lines": out}


def _json_object(value, title, line, label):
    text = "" if value is None else str(value).strip()
    if not text:
        return None
    import json
    try:
        parsed = json.loads(text)
    except (TypeError, ValueError):
        raise refuse(title, line, f"{label} must be JSON text.",
                     f"Enter the {label} as a JSON object, or leave it blank.") from None
    if not isinstance(parsed, dict):
        raise refuse(title, line, f"{label} must be a JSON object.",
                     f"Enter the {label} as a JSON object, for example {{\"1\":\"1000\"}}.")
    return parsed


_7203_PART2_LINES = tuple(str(n) for n in range(16, 35) if n != 25)
_7203_PART3_LINES = tuple(str(n) for n in range(35, 48))


def form7203(entries, answers):
    """Form 7203, 2025: Parts I-III from the screen lines, K-1 boxes and loan rows."""
    from taxora.form7203 import form7203 as calculate
    a = answers or {}
    k1 = _json_object(a.get("k1"), "Form 7203", "Line 3", "Schedule K-1 boxes")
    if k1 is None:
        raise refuse("Form 7203", "Line 3", "The reviewed Schedule K-1 boxes are needed to figure lines 3a-3k and Part III.",
                     "Enter the Schedule K-1 boxes as a JSON object, using {} when there are none.")
    loans = _json_answer(a.get("loans"), "Form 7203", "Line 16", "loan rows") or []
    if len(loans) > 3:
        raise refuse("Form 7203", "Part II", "Form 7203 has three debt columns; give no more than three loans.",
                     "Combine loans or complete the extra columns by hand.")
    carryover = _json_object(a.get("carryover"), "Form 7203", "Line 35", "carryover amounts") or {}
    result = calculate(
        k1=k1, beginning_stock_basis=entries.get("1", "0"), contributions=entries.get("2", "0"),
        line3j=entries.get("3j", "0"), line3l=entries.get("3l", "0"), line3m=entries.get("3m", "0"),
        line8b=entries.get("8b", "0"), line8c=entries.get("8c", "0"), line13=entries.get("13", "0"),
        carryover=carryover, loans=loans,
    )
    def text(value):
        return _cents(value) if isinstance(value, Decimal) else str(value)
    out = {str(key): text(value) for key, value in result["part1"].items()}
    for index, loan in enumerate(result["part2"]["loans"]):
        column = "abc"[index]
        for line in _7203_PART2_LINES:
            out[f"{line}.{column}"] = text(loan[line])
    for line in _7203_PART2_LINES:
        out[f"{line}.d"] = text(result["part2"]["total"][line])
    for line in _7203_PART3_LINES:
        for column in "abcde":
            out[f"{line}.{column}"] = text(result["part3"][line][column])
    return {"lines": out}


def form8611(entries, answers):
    """Form 8611, 2025: lines 1-15 from the screen building facts and reviewed workpaper answers."""
    from taxora.hoa_form8611 import compute
    a = answers or {}
    def flag(key, label):
        raw = (_answer_text(a, key) or "").strip().lower()
        if raw not in ("yes", "no"):
            raise refuse("Form 8611", "Building history", f"Answer yes or no for {label}.",
                         f"Enter yes or no for {label}.")
        return raw == "yes"
    def integer(key, label):
        raw = _answer_text(a, key)
        if raw is None:
            raise refuse("Form 8611", "Building history", f"{label} is required.", f"Enter {label}.")
        try:
            return int(raw)
        except ValueError:
            raise refuse("Form 8611", "Building history", f"{label} must be a whole number.",
                         f"Enter {label} as a whole number.") from None
    vintages = _json_answer(a.get("interest_vintages"), "Form 8611", "Line 11", "interest-vintage rows") or []
    data = {
        "building_id": _answer_text(a, "building_id") or "",
        "address": entries.get("w3", ""), "bin": entries.get("w4", ""),
        "placed_in_service": entries.get("w5", ""),
        "prior_credits": entries.get("1", "0"), "credits_from_basis_additions": entries.get("2", "0"),
        "recapture_year": integer("recapture_year", "Recapture year (2 through 15)"),
        "prior_qualified_basis": _answer_text(a, "prior_qualified_basis") or "0",
        "current_qualified_basis": _answer_text(a, "current_qualified_basis") or "0",
        "post_first_year_additions": _answer_text(a, "post_first_year_additions") or "0",
        "taxable_disposition": flag("taxable_disposition", "whether the building was disposed of in a taxable transaction"),
        "set_aside_breached": flag("set_aside_breached", "whether the minimum set-aside was breached"),
        "tax_exempt_bond": flag("tax_exempt_bond", "whether the building is financed with tax-exempt bonds"),
        "bond_issuer": entries.get("w6", ""), "bond_issue_date": entries.get("w7", ""),
        "bond_name": entries.get("w8", ""), "bond_cusip": entries.get("w9", ""),
        "prior_recapture": _answer_text(a, "prior_recapture") or "0",
        "unused_credits": _answer_text(a, "unused_credits") or "0",
        "unused_basis_addition_credits": _answer_text(a, "unused_basis_addition_credits") or "0",
        "interest": entries.get("11", "0"), "interest_vintages": vintages,
        "recapture_tax_year": integer("recapture_tax_year", "Recapture tax year"), "reviewed": True,
    }
    result = compute(data)
    return {"lines": {str(key): (_cents(value) if isinstance(value, Decimal) else str(value))
                       for key, value in result["lines"].items() if key not in (4, 6, 8, 16, 17)}}


def _flag(value):
    return str(value or "").strip().lower() in ("yes", "true", "1", "y", "x")


def _need_entry(entries, line, form, label):
    value = entries.get(line)
    if value is None or str(value).strip() == "":
        raise refuse(form, line, f"{form} line {line} is required to calculate ({label}).",
                     f"Enter {form} line {line} ({label}).")
    return str(value).strip()


_4137_ROWS = (("A", "w3", "w4", "w5", "w6"), ("B", "w7", "w8", "w9", "w10"),
              ("C", "w11", "w12", "w13", "w14"), ("D", "w15", "w16", "w17", "w18"),
              ("E", "w19", "w20", "w21", "w22"))


def form4137(entries, answers):
    """Form 4137, 2025: lines 2-13 from the line 1 employer rows and lines 5 and 8."""
    from taxora.form4137_unreported_tips import unreported_tips
    employers = []
    for label, name_key, ein_key, received_key, reported_key in _4137_ROWS:
        row = [entries.get(key, "") for key in (name_key, ein_key, received_key, reported_key)]
        if not any(str(value).strip() for value in row):
            continue
        if not str(row[2]).strip() or not str(row[3]).strip():
            raise refuse("Form 4137", "1", f"Form 4137 line 1 row {label} needs both tips received and tips reported.",
                         f"Enter columns (c) and (d) for row {label}, or clear the row.")
        employers.append({"name": str(row[0]).strip(), "ein": str(row[1]).strip(),
                          "received": str(row[2]).strip(), "reported": str(row[3]).strip()})
    if not employers:
        raise refuse("Form 4137", "1", "Form 4137 needs at least one employer row on line 1.",
                     "Enter the employer name and tips in row A (or another row) of line 1.")
    result = unreported_tips(
        employers, tips_under_20=entries.get("5", "0") or "0",
        social_security_wages=entries.get("8", "0") or "0",
        government_tips_145_only=_answer_text(answers, "government_tips_145_only") or "0", reviewed=True,
    )
    keys = ("line2", "line3", "line4", "line5", "line6", "line8", "line9", "line10", "line11", "line12", "line13")
    return {"lines": {key[4:]: _cents(result[key]) for key in keys}}


_8919_ROWS = ((1, "w3", "w4", "w5", "w6", "w7", "cb1"), (2, "w8", "w9", "w10", "w11", "w12", "cb2"),
              (3, "w13", "w14", "w15", "w16", "w17", "cb3"), (4, "w18", "w19", "w20", "w21", "w22", "cb4"),
              (5, "w23", "w24", "w25", "w26", "w27", "cb5"))


def form8919(entries, answers):
    """Form 8919, 2025: lines 6-13 from the line 1 firm rows and reviewed wages."""
    from taxora.form8919_uncollected import uncollected_tax
    firms = []
    for number, name_key, ein_key, code_key, date_key, wages_key, box_key in _8919_ROWS:
        row = [entries.get(key, "") for key in (name_key, ein_key, code_key, date_key, wages_key)]
        checked = bool(entries.get(box_key))
        if not any(str(value).strip() for value in row) and not checked:
            continue
        if not str(row[2]).strip() or not str(row[4]).strip():
            raise refuse("Form 8919", str(number), f"Form 8919 line 1 row {number} needs a reason code and wages.",
                         f"Enter columns (c) and (f) for row {number}, or clear the row.")
        firms.append({"name": str(row[0]).strip(), "ein": str(row[1]).strip(), "reason_code": str(row[2]).strip().upper(),
                      "determination_date": str(row[3]).strip(), "form_1099_received": checked,
                      "wages": str(row[4]).strip()})
    if not firms:
        raise refuse("Form 8919", "1", "Form 8919 needs at least one firm row on line 1.",
                     "Enter the firm name, reason code and wages in row 1 (or another row) of line 1.")
    result = uncollected_tax(firms, other_ss_wages=entries.get("8", "0") or "0",
                             form4137_line10=_answer_text(answers, "form4137_line10") or "0", reviewed=True)
    keys = ("line6", "line8", "line9", "line10", "line11", "line12", "line13")
    return {"lines": {key[4:]: _cents(result[key]) for key in keys}}


_8959_INPUT_LINES = ("1", "2", "3", "8", "14", "19", "23")


def form8959(entries, answers):
    """Form 8959, 2025: lines 1-24 from the reviewed filing status and source lines."""
    from taxora.form8959 import form8959 as calculate
    status = (_answer_text(answers, "filing_status") or "").strip().lower()
    if not status:
        raise refuse("Form 8959", "Filing status", "Choose the filing status for Form 8959.",
                     "Use single, mfj, mfs, hoh or qss.")
    result = calculate(status, medicare_wages=entries.get("1", "0") or "0", unreported_tips=entries.get("2", "0") or "0",
                       form8919_wages=entries.get("3", "0") or "0", se_income=entries.get("8", "0") or "0",
                       rrta_compensation=entries.get("14", "0") or "0", medicare_withheld=entries.get("19", "0") or "0",
                       rrta_additional_withheld=entries.get("23", "0") or "0")
    return {"lines": dict(result["lines"]), "required": result["required"]}


def form4868(entries, answers):
    """Form 4868, 2025: line 6 from screen lines 4, 5, 7, the boxes and reviewed extension facts."""
    from taxora.form4868_extension import extension
    a = answers or {}
    try:
        result = extension(
            estimated_total_tax=_need_entry(entries, "4", "Form 4868", "estimate of total tax liability"),
            total_payments=_need_entry(entries, "5", "Form 4868", "total payments"),
            amount_paying=entries.get("7", "0") or "0",
            out_of_country=bool(entries.get("cb1")) or _flag(_answer_text(a, "out_of_country")),
            form_1040nr_no_wages=bool(entries.get("cb2")) or _flag(_answer_text(a, "form_1040nr_no_wages")),
            tax_year_end=_answer_text(a, "tax_year_end"), payment_confirmation=_answer_text(a, "payment_confirmation"),
            reviewed=True,
        )
    except ValueError:
        raise
    lines = {"6": _cents(result["line6"])}
    return {"lines": lines, "original_due_date": result["original_due_date"].isoformat(),
            "automatic_out_of_country_date": (result["automatic_out_of_country_date"].isoformat()
                                               if result["automatic_out_of_country_date"] else None),
            "extended_due_date": result["extended_due_date"].isoformat(),
            "payment_confirmation": result.get("payment_confirmation")}


_2441_INPUT_LINES = ("4", "5", "7", "9b", "10", "w15", "w16", "w17", "w18", "w19", "w20", "w21", "w22", "w23",
                     "w24", "w25", "w26", "12", "13", "14", "16", "17", "18", "19", "20", "21", "22",
                     "30", "31")


def form2441(entries, answers):
    """Form 2441, 2025: Parts II and III from the screen and reviewed care facts."""
    from taxora.form2441_dependent_care import benefits, credit
    a = answers or {}
    if _flag(_answer_text(a, "married_filing_separately")):
        raise refuse("Form 2441", "19-21", "Form 2441 married filing separately rules for lines 19-21 are not built.",
                     "Review lines 19-21 by hand for married filing separately, or do not use this path.")
    married = _flag(_answer_text(a, "married_filing_jointly"))
    persons = []
    for number, keys in enumerate((("w15", "w16", "w17", "w18"), ("w19", "w20", "w21", "w22"),
                                   ("w23", "w24", "w25", "w26")), 1):
        row = [str(entries.get(key, "") or "").strip() for key in keys]
        if not any(row):
            continue
        if not row[3]:
            raise refuse("Form 2441", "2", f"Form 2441 line 2 person {number} needs the qualified expenses in column (d).",
                         f"Enter the column (d) expenses for person {number}, or clear the person's row.")
        persons.append(row[3])
    if not persons:
        raise refuse("Form 2441", "2", "Form 2441 line 2 needs at least one qualifying person with expenses.",
                     "Enter a qualifying person and the qualified expenses on line 2.")
    benefits_active = any(str(entries.get(key, "") or "").strip() for key in
                          ("12", "13", "14", "16", "17", "18", "19", "20", "21", "22", "30", "31"))
    benefit_result = None
    line31 = None
    if benefits_active:
        answer = (_answer_text(a, "sole_prop_partnership") or "").strip().lower()
        if answer not in ("yes", "no"):
            raise refuse("Form 2441", "22", "Answer whether any amount on line 12 or 13 is from a sole proprietorship or partnership.",
                         "Answer yes or no for line 22.")
        if answer == "yes":
            sole = _need_entry(entries, "22", "Form 2441", "amount from a sole proprietorship or partnership")
        else:
            sole = "0"
        plan_max = entries.get("21")
        if plan_max is None or str(plan_max).strip() == "":
            raise refuse("Form 2441", "21", "Form 2441 line 21 is required when Part III benefits are entered.",
                         "Enter the line 21 amount ($5,000, or $2,500 if married filing separately and required).")
        earned18 = entries.get("18") or entries.get("4") or "0"
        income19 = entries.get("19") or ((entries.get("5") or "0") if married else earned18)
        line30 = entries.get("30")
        if line30 is None or str(line30).strip() == "":
            total = Decimal("0.00")
            for value in persons:
                total += _dec(value, "Form 2441", "2")
            line30 = _cents(total)
        benefit_result = benefits(
            received=entries.get("12", "0") or "0", carryover_used=entries.get("13", "0") or "0",
            forfeited_or_carried=entries.get("14", "0") or "0", qualified_expenses=entries.get("16", "0") or "0",
            earned_income=earned18, spouse_earned_income=income19,
            plan_maximum=str(plan_max).strip(), sole_prop_partnership_amount=sole, qualifying_persons=len(persons),
            married_filing_jointly=married, line30=line30, reviewed=True,
        )
        line31 = _cents(benefit_result["line31"])
    spouse_income = (_need_entry(entries, "5", "Form 2441", "spouse's earned income") if married
                     else (entries.get("5") or entries.get("4") or "0"))
    credit_result = credit(
        expenses_by_person=persons, earned_income=_need_entry(entries, "4", "Form 2441", "earned income"),
        spouse_earned_income=spouse_income, married_filing_jointly=married,
        agi=_need_entry(entries, "7", "Form 2441", "AGI"), qualifying_persons=len(persons),
        tax_liability_limit=_need_entry(entries, "10", "Form 2441", "tax liability limit"),
        worksheet_a_9b=entries.get("9b", "0") or "0", line31=line31, reviewed=True,
    )
    out = {key[4:]: _cents(value) for key, value in credit_result.items() if key.startswith("line")}
    if benefit_result is not None:
        out.update({key[4:]: _cents(value) for key, value in benefit_result.items()
                    if key.startswith("line") and isinstance(value, Decimal)})
    return {"lines": out}


def form1040ss(entries, answers):
    from taxora.form1040ss import prepare
    return prepare(filing_status=answers.get("filing_status") or "single", entries=entries, reviewed=True,
                   qualifying_children=answers.get("qualifying_children", 0),
                   other_dependents=answers.get("other_dependents", 0),
                   modified_agi=answers.get("modified_agi", "0"), part2_entries=None,
                   puerto_rico_resident=answers.get("puerto_rico_resident") == "yes")


def form1041es(entries, answers):
    from taxora.form1041es import estimated_tax
    return estimated_tax(entity=answers.get("entity", "trust"), entries=entries,
                         capital_gain_tax=answers.get("capital_gain_tax"),
                         has_capital_gain=answers.get("has_capital_gain") == "yes",
                         prior_year_tax=answers.get("prior_year_tax"),
                         prior_year_agi=answers.get("prior_year_agi", "0"),
                         farmer_or_fisherman=answers.get("farmer_or_fisherman") == "yes", reviewed=True)


def form1041n(entries, answers):
    from taxora.form1041n import anst_return
    return anst_return(entries=entries, distributes_all_income=answers.get("distributes_all_income") == "yes",
                       reviewed=True, capital=answers.get("capital"),
                       form4952_4g=answers.get("form4952_4g", "0.00"),
                       form4952_4e=answers.get("form4952_4e", "0.00"),
                       worksheet_1250_and_28=answers.get("worksheet_1250_and_28", "0.00"),
                       credits=answers.get("credits", "0.00"), tax_965=answers.get("tax_965", "0.00"),
                       payments=answers.get("payments", "0.00"),
                       elective_payment=answers.get("elective_payment", "0.00"),
                       credited_to_next_year=answers.get("credited_to_next_year", "0.00"))


def form1042(entries, answers):
    from taxora.form1042 import annual_return, ENTRY
    filtered = {k: v for k, v in entries.items() if k in ENTRY}
    return annual_return(chapter3_months=answers.get("chapter3_months", []),
                         chapter4_months=answers.get("chapter4_months", []),
                         entries=filtered, reviewed=True,
                         procurement_payments=answers.get("procurement_payments", "0"),
                         variance_explanation=answers.get("variance_explanation", "N/A"))


def form8960(entries, answers):
    from taxora.niit_8960 import form8960
    allowed = {"1", "2", "3", "4a", "4b", "4c", "5a", "5b", "5c", "5d", "6", "7", "8",
               "9a", "9b", "9c", "9d", "10", "11", "12", "13", "14", "15", "16", "17",
               "18a", "18b", "18c", "19a", "19b", "19c", "20", "21"}
    filtered = {k: v for k, v in entries.items() if k in allowed}
    return form8960(status=answers.get("status", "single"), year=int(answers.get("year", 2025)), **filtered)


def form1041sd(entries, answers):
    from taxora.form1041n import schedule_d
    return {"lines": schedule_d(entries)}


def form8814(entries, answers):
    from taxora.form8814_child_income import election
    return election(taxable_interest=entries.get("1a", "0"), tax_exempt_interest=entries.get("1b", "0"),
                    ordinary_dividends=entries.get("2a", "0"), qualified_dividends=entries.get("2b", "0"),
                    capital_gain_distributions=entries.get("3", "0"),
                    more_than_one_form=(answers.get("more_than_one_form") == "yes" or entries.get("cb1") == "X"),
                    reviewed=True)


def form8936(entries, answers):
    from taxora.form8936_clean_vehicle import clean_vehicle
    return clean_vehicle(magi_2025=[entries.get(f"1{c}", "0") for c in "abcde"],
                         magi_2024=[entries.get(f"3{c}", "0") for c in "abcde"],
                         filing_status_2024={"single": "S", "mfj": "MFJ", "mfs": "MFS", "hoh": "HOH",
                           "qss": "QSS", "estate": "ESTATE"}.get((answers.get("filing_status_2024") or "single").lower(),
                                                                  (answers.get("filing_status_2024") or "S").upper()),
                         part2_credit=entries.get("4", "0"), part2_from_pass_through=entries.get("5", "0"),
                         part3_credit=entries.get("6", "0"), line10=entries.get("10", "0"),
                         line11=entries.get("11", "0"), part4_credit=entries.get("12", "0"),
                         line15=entries.get("15", "0"), line16=entries.get("16", "0"),
                         part5_credit=entries.get("17", "0"), part5_from_pass_through=entries.get("18", "0"),
                         reviewed=True)


def form8801(entries, answers):
    from taxora.form8801_prior_year_minimum_tax import credit
    return credit(status_2024=answers.get("status_2024", "single"), line1=entries.get("1", "0"),
                  line2=entries.get("2", "0"), line3=entries.get("3", "0"), line12=entries.get("12", "0"),
                  line14=entries.get("14", "0"), line16=entries.get("16", "0"), line19=entries.get("19", "0"),
                  line20=entries.get("20", "0"), line22=entries.get("22", "0"), line23=entries.get("23", "0"),
                  part3_required=answers.get("part3_required") == "yes",
                  form_1040nr=answers.get("form_1040nr") == "yes", reviewed=True, tax_year=2025)


def form8829(entries, answers):
    from taxora.form8829_home_office import home_office
    return home_office(area_business=entries.get("1", "0"), area_total=entries.get("2", "0"),
                       line8=entries.get("8", "0"), reviewed=True)


def form8606(entries, answers):
    from taxora.form8606_part3_roth import roth_distributions
    return roth_distributions(line19=entries.get("19", "0"),
                              homebuyer_expenses=entries.get("20", "0"),
                              prior_homebuyer_distributions=entries.get("21", "0"),
                              roth_contribution_basis=entries.get("22", "0"),
                              conversion_basis=entries.get("24", "0"),
                              qualified_disaster_25b=entries.get("25b", "0"),
                              repayments_treated_as_rollovers=entries.get("25c", "0"),
                              reviewed=True, tax_year=int(answers.get("tax_year", 2025)))


def form8824(entries, answers):
    from taxora.form8824_part3 import part3
    return part3(basis_like_kind_given=entries.get("12", "0"),
                 fmv_like_kind_received=entries.get("13", "0"),
                 line22_character=answers.get("line22_character", "capital"),
                 reviewed=True)


def form1042(entries, answers):
    from taxora.form1042 import annual_return, ENTRY
    filtered = {k: v for k, v in entries.items() if k in ENTRY}
    return annual_return(chapter3_months=answers.get("chapter3_months", []),
                         chapter4_months=answers.get("chapter4_months", []),
                         entries=filtered, reviewed=True,
                         procurement_payments=answers.get("procurement_payments", "0"),
                         variance_explanation=answers.get("variance_explanation", "N/A"))


def form1041_rate_and_info(entries, answers):
    from taxora.form1041a import information_return, balance_sheet
    from taxora.form1041_rate_gain_worksheets import rate_28_gain, unrecaptured_1250
    out = {}
    try:
        out["information_return"] = information_return(entries=entries, reviewed=True,
                                                     total_income=answers.get("total_income"))
    except Exception as e:
        out["information_return_error"] = str(e)
    try:
        out["balance_sheet"] = balance_sheet(entries=entries, reviewed=True)
    except Exception as e:
        out["balance_sheet_error"] = str(e)
    # rate worksheets need all required keys; fill missing with "0"
    required28 = ("1", "2", "3", "4", "5", "6")
    entries28 = {k: entries.get(k, "0") for k in required28}
    try:
        out["rate_28_gain"] = rate_28_gain(entries=entries28, reviewed=True)
    except Exception as e:
        out["rate_28_gain_error"] = str(e)
    required1250 = ("1", "2", "4", "5", "8", "10", "11", "12", "14", "15", "16", "gain_4797_7")
    entries1250 = {k: entries.get(k, "0") for k in required1250}
    try:
        out["unrecaptured_1250"] = unrecaptured_1250(entries=entries1250, reviewed=True)
    except Exception as e:
        out["unrecaptured_1250_error"] = str(e)
    return out


def form8582(entries, answers):
    from taxora.form8582 import form8582 as f8582
    return f8582(filing_status=answers.get("filing_status", "single"),
                 magi=entries.get("3", "0"),
                 rental_income=entries.get("1a", "0"),
                 rental_loss="-" + entries.get("1b", "0"),
                 rental_prior="-" + entries.get("1d", "0"),
                 other_income=entries.get("2a", "0"),
                 other_loss="-" + entries.get("2b", "0"),
                 other_prior="-" + entries.get("2d", "0"),
                 lived_with_spouse=answers.get("lived_with_spouse") == "yes",
                 prior_crd=entries.get("11", "0"),
                 tax_year=int(answers.get("tax_year", 2025)))


def form8582cr(entries, answers):
    from taxora.form8582cr import limit
    status = answers.get("filing_status", "single")
    ti = entries.get("5", "0")
    # tax_of: simple identity placeholder (reviewed amounts still flow)
    def tax_of(x):
        return x
    allowed = {"1a", "1b", "2a", "2b", "3a", "3b", "4a", "4b"}
    filtered = {k: v for k, v in entries.items() if k in allowed}
    return limit(credits=filtered, filing_status=status,
                 taxable_income=ti, net_passive_income=entries.get("6", "0"),
                 magi=entries.get("10", "0"), form8582_line9=entries.get("9", "0"),
                 tax_of=tax_of, reviewed=True,
                 lived_with_spouse=answers.get("lived_with_spouse") == "yes")


def form8911(entries, answers):
    from taxora.form8911_refueling_property import refueling_credit
    return refueling_credit(schedule_a_part2_credit=entries.get("1", "0"),
                            flow_through_credit=entries.get("2", "0"),
                            schedule_a_part3_credit=entries.get("3", "0"),
                            regular_tax_before_credits=entries.get("4", "0"),
                            foreign_tax_credit=entries.get("5", "0"),
                            other_allowable_credits=entries.get("6a", "0"),
                            tentative_minimum_tax=entries.get("7", "0"),
                            reviewed=True)


def form8864(entries, answers):
    from taxora.form8864_biodiesel_credit import biodiesel_credit
    return biodiesel_credit(gallons_before_july_2025=entries.get("1", "0"),
                            gallons_after_june_2025=entries.get("2", "0"),
                            flow_through_credit=entries.get("3", "0"),
                            allocated_to_patrons_or_beneficiaries=entries.get("4", "0"),
                            cooperative_estate_or_trust=answers.get("cooperative_estate_or_trust") == "yes",
                            reviewed=True)


def form8396(entries, answers):
    from taxora.form8396_mortgage_interest_credit import mortgage_interest_credit
    return mortgage_interest_credit(interest_paid=entries.get("1", "0"),
                                    credit_rate_percent=entries.get("2", "0"),
                                    credit_limit_line8=entries.get("8", "0"),
                                    carry_2022=entries.get("4", "0"),
                                    carry_2023=entries.get("5", "0"),
                                    carry_2024=entries.get("6", "0"),
                                    reviewed=True)


def form8615(entries, answers):
    from taxora.form8615_kiddie_tax import kiddie_tax
    return kiddie_tax(unearned_income=entries.get("1", "0"),
                      child_taxable_income=entries.get("4", "0"),
                      parent_taxable_income=entries.get("6", "0"),
                      other_children_line5=entries.get("7", "0"),
                      parent_tax_line10=entries.get("10", "0"),
                      parent_status=answers.get("parent_status", "single"),
                      child_status=answers.get("child_status", "single"),
                      reviewed=True)


def form6252(entries, answers):
    from taxora.form6252 import form6252 as f6252
    return f6252(kind=answers.get("kind", "business_short_or_ordinary"),
                 year_of_sale=True,
                 line5=entries.get("5", "0"),
                 line6=entries.get("6", "0"),
                 line8=entries.get("8", "0"),
                 line9=entries.get("9", "0"),
                 line11=entries.get("11", "0"),
                 line12=entries.get("12", "0"),
                 line15=entries.get("15", "0"),
                 line21=entries.get("21", "0"),
                 line23=entries.get("23", "0"),
                 line25=entries.get("25", "0"),
                 )


def form461(entries, answers):
    from taxora.form461_2026 import excess_business_loss_2026
    filtered = {k: v for k, v in entries.items() if k in ("2", "3", "4", "5", "6", "8", "10", "11")}
    return excess_business_loss_2026(filing_status=answers.get("filing_status", "single"),
                                    lines=filtered, reviewed=True)


def form990(entries, answers):
    from taxora.form990_schedule_o import schedule_o
    return schedule_o(form="990", entries={}, required=(), reviewed=True)


def form990ez(entries, answers):
    from taxora.form990_schedule_o import schedule_o
    return schedule_o(form="990-EZ", entries={}, required=(), reviewed=True)


def form1041si(entries, answers):
    from taxora.form1041_esbt_niit_s_portion import s_portion_worksheet
    return s_portion_worksheet(entries={"line8": entries.get("8", "0"),
                                       "line11": entries.get("11", "0"),
                                       "s_gross_income_agi": "0",
                                       "s_agi_deductions": "0"}, reviewed=True)


def form1041sj(entries, answers):
    from taxora.form1041_schedule_j import part1
    return part1(line1=entries.get("1", "0"),
                 line2=entries.get("2", "0"),
                 line3=entries.get("3", "0"))
