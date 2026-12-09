"""2025 Form 4797 Parts I and II, individual line 18 split (review-only).

Transcribed from the printed 2025 Form 4797, https://www.irs.gov/pub/irs-prior/f4797--2025.pdf
(sha256 e8ab787f2caab6a5f22894e4d13585afafaefcbc59428b70e590a84ea8cf9b54), extracted with pdftotext.
Exact cents; no rounding.

Scope: Part I line 2 property rows (gain = (d) + (e) - (f)), lines 3-8 inputs, lines 9-12,
Part II lines 10-17 and individual lines 18a/18b, reviewed Part III lines 20-32 for
sections 1245/1250/1252/1254/1255, and Part IV lines 33-35. Lines
6, 10, 13-16 are carried in as signed amounts from other forms; they are not computed here.
"""
from taxora.individual_payroll import WorkpaperError, cents, usd
from taxora.diagnostics import DiagnosticError, make
from taxora.money import rate
from decimal import Decimal, ROUND_HALF_UP


class Form4797Error(DiagnosticError, WorkpaperError):
    """Backward-compatible structured refusal for invalid Form 4797 inputs."""


def _refused(line, message, fix):
    raise Form4797Error(make("blocker", "Form 4797", line, message, fix))


def _nonneg(v):
    n = cents(v, True)
    if n < 0:
        _refused("input", "Enter this amount as a positive value.", "Enter a nonnegative reviewed Form 4797 amount.")
    return n


def _signed(v):
    return cents(v, True)


def _percent(row, section):
    if "applicable_percentage" not in row:
        _refused(section, f"Form 4797 section {section} requires a reviewed applicable percentage.",
                 "Provide the reviewed applicable percentage for this recapture section.")
    try:
        return rate(row["applicable_percentage"])
    except (TypeError, ValueError):
        _refused(section, f"Form 4797 section {section} percentage is invalid.",
                 "Enter the reviewed percentage as a decimal between zero and one.")


def form4797(*, part1, line3="0.00", line4="0.00", line5="0.00", line6="0.00", line8="0.00", line10="0.00", line13="0.00", line14="0.00",
             line15="0.00", line16="0.00", line18a="0.00") -> dict:
    """Return Form 4797 line values and routing amounts.

    part1: list of dicts with proceeds, cost, depreciation (line 2 columns d, f, e).
    Returns {"lines": {...}, "schedule_d_long_term_gain": str, "schedule_a_line16_loss": str}.
    """
    g_total = 0
    for r in part1:
        proceeds = _nonneg(r["proceeds"])
        cost = _nonneg(r["cost"])
        dep = _nonneg(r.get("depreciation", "0.00"))
        g_total += proceeds + dep - cost            # line 2 column (g) per row

    l3 = _signed(line3)
    l4 = _signed(line4)
    l5 = _signed(line5)
    l6 = _signed(line6)
    l7 = g_total + l3 + l4 + l5 + l6                 # line 7: combine lines 2-6
    l8 = _nonneg(line8)                             # nonrecaptured net 1231 losses, prior years
    l9 = max(0, l7 - l8)                            # line 9
    if l9 > 0:
        l12 = l8                                    # line 12 = line 8 amount when line 9 > 0
    else:
        l12 = max(0, l7)                            # line 12 = gain from line 7 when line 9 is zero
    l11 = min(0, l7)                                # loss from line 7 (shown negative)

    l10 = _signed(line10)
    l13 = _signed(line13)
    l14 = _signed(line14)
    l15 = _signed(line15)
    l16 = _signed(line16)
    l17 = l10 + l11 + l12 + l13 + l14 + l15 + l16   # line 17: lines 10-16 combined

    l18a = _nonneg(line18a)
    l18b = l17 + l18a                               # redetermine excluding the 4684 loss

    return {
        "lines": {
            "2g": usd(g_total) if part1 else usd(0),
            "3": usd(l3), "4": usd(l4), "5": usd(l5), "6": usd(l6), "7": usd(l7),
            "8": usd(l8), "9": usd(l9), "11": usd(l11), "12": usd(l12),
            "10": usd(l10), "13": usd(l13), "14": usd(l14), "15": usd(l15), "16": usd(l16),
            "17": usd(l17), "18a": usd(l18a), "18b": usd(l18b),
        },
        "schedule_d_long_term_gain": usd(l9),
        "schedule_a_line16_loss": usd(l18a),
    }


def form4797_part3(properties) -> dict:
    """Compute the reviewed arithmetic for Form 4797 Part III (2025).

    Each property must identify one of sections 1245, 1250, 1252, 1254, or
    1255 and provide gross proceeds, basis, and depreciation/depletion. The
    section-specific percentage is deliberately an explicit reviewed input;
    this function does not infer holding-period or statutory percentages.
    """
    if not isinstance(properties, list) or len(properties) > 4:
        _refused("Part III", "Form 4797 Part III requires one to four property rows.",
                 "Provide one to four reviewed Part III property rows.")
    out = []
    for row in properties:
        if not isinstance(row, dict):
            _refused("Part III", "Form 4797 Part III property rows must be mappings.",
                     "Provide each Part III property as a reviewed field mapping.")
        section = row.get("section")
        if section not in {"1245", "1250", "1252", "1254", "1255"}:
            _refused("Part III", "Form 4797 Part III section must be 1245, 1250, 1252, 1254 or 1255.",
                     "Select section 1245, 1250, 1252, 1254, or 1255.")
        proceeds = _nonneg(row.get("proceeds", "0"))
        basis = _nonneg(row.get("basis", "0"))
        depreciation = _nonneg(row.get("depreciation", "0"))
        adjusted = basis - depreciation
        total_gain = proceeds - adjusted
        values = {"20": usd(proceeds), "21": usd(basis), "22": usd(depreciation),
                  "23": usd(adjusted), "24": usd(total_gain),
                  "25b": "0.00", "26g": "0.00", "27c": "0.00", "28b": "0.00", "29b": "0.00"}
        if section == "1245":
            values["25a"] = usd(depreciation)
            values["25b"] = usd(min(max(total_gain, 0), depreciation))
        elif section == "1250":
            additional = _nonneg(row.get("additional_depreciation", "0"))
            percentage = _percent(row, section)
            if percentage < 0 or percentage > 1:
                _refused("1250", "Form 4797 section 1250 percentage must be between zero and one.",
                         "Enter a reviewed percentage from zero through one.")
            line26b = (min(max(total_gain, 0), additional) * percentage).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
            line26c = total_gain - additional
            old_additional = _nonneg(row.get("pre_1976_additional_depreciation", "0"))
            line26e = min(max(line26c, 0), old_additional)
            section291 = _nonneg(row.get("section_291_amount", "0"))
            values.update({"26a": usd(additional), "26b": usd(int(line26b)), "26c": usd(line26c),
                           "26d": usd(old_additional), "26e": usd(line26e), "26f": usd(section291),
                           "26g": usd(int(line26b) + line26e + section291)})
        elif section == "1252":
            base = _nonneg(row.get("soil_water_land_expenses", "0"))
            percentage = _percent(row, section)
            if percentage < 0 or percentage > 1:
                _refused("1252", "Form 4797 section 1252 percentage must be between zero and one.",
                         "Enter a reviewed percentage from zero through one.")
            line27b = (base * percentage).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
            values.update({"27a": usd(base), "27b": usd(int(line27b)), "27c": usd(min(max(total_gain, 0), int(line27b)))})
        elif section == "1254":
            base = _nonneg(row.get("intangible_drilling_depletion", "0"))
            values.update({"28a": usd(base), "28b": usd(min(max(total_gain, 0), base))})
        else:
            base = _nonneg(row.get("section_126_payments", "0"))
            percentage = _percent(row, section)
            if percentage < 0 or percentage > 1:
                _refused("1255", "Form 4797 section 1255 percentage must be between zero and one.",
                         "Enter a reviewed percentage from zero through one.")
            line29a = (base * percentage).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
            values.update({"29a": usd(int(line29a)), "29b": usd(min(max(total_gain, 0), int(line29a)))})
        out.append(values)
    total = sum((cents(row["24"], True) for row in out), 0)
    recapture = sum((cents(row[key], True) for row in out for key in ("25b", "26g", "27c", "28b", "29b")), 0)
    return {"properties": out, "lines": {"30": usd(total), "31": usd(recapture), "32": usd(total - recapture)}}


def form4797_part4(*, section179_prior="0.00", section179_recomputed="0.00",
                   section280f_prior="0.00", section280f_recomputed="0.00") -> dict:
    """Compute Form 4797 Part IV lines 33-35 for both recapture columns."""
    values = {
        "33a": _nonneg(section179_prior), "34a": _nonneg(section179_recomputed),
        "33b": _nonneg(section280f_prior), "34b": _nonneg(section280f_recomputed),
    }
    for prior, recomputed in (("33a", "34a"), ("33b", "34b")):
        if values[recomputed] > values[prior]:
            _refused(recomputed, f"Form 4797 Part IV line {recomputed} cannot exceed line {prior}.",
                     f"Review the Part IV amount so line {recomputed} does not exceed line {prior}.")
    return {"lines": {**{key: usd(value) for key, value in values.items()},
                       "35a": usd(values["33a"] - values["34a"]),
                       "35b": usd(values["33b"] - values["34b"])}}


def review_record(record):
    """Validate and normalize a reviewed Form 4797 record."""
    if not isinstance(record, dict) or "part1" not in record:
        _refused("record", "Form 4797 review requires Part I rows.",
                 "Provide the reviewed Form 4797 Part I record.")
    allowed = {"part1", "line3", "line4", "line5", "line6", "line8", "line10", "line13",
               "line14", "line15", "line16", "line18a", "part3", "part4"}
    if set(record) - allowed:
        _refused("record", "Form 4797 review contains an unsupported field.",
                 "Use only reviewed Form 4797 Part I-IV fields.")
    out = {"part1_2": form4797(**{key: record[key] for key in allowed
                                   if key in record and key not in ("part3", "part4")})}
    if "part3" in record:
        out["part3"] = form4797_part3(record["part3"])
    if "part4" in record:
        out["part4"] = form4797_part4(**record["part4"])
    return out
