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
