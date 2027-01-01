"""2026 Form 1040 review copy from a ``form1040_from_data(..., tax_year=2026)`` result.

The data path numbers its lines the 2025 way. The printed 2026 Form 1040 differs, so this module translates:
data "13a" (QBI) prints on 13b; data "13b" (Schedule 1-A total) prints on 13a; data "24" prints on 24a and 24c
(line 24b, Form 1062, is not computed and stays blank); data "32" prints on 32a, "32b" (Schedule 3-A, UNVERIFIED,
figured from an IRS draft) on 32b, and the difference on 32c.
Schedule 2 and Schedule 3 print on their final 2026 layouts: every nonzero leaf and total the data
path accepts is filled in its 2026 box, and any other nonzero line is refused.

Printed, in the attachment sequence of the forms: Form 1040, Schedules 1, 2, 3, 8812, D and SE, Forms 6251, 8863 and
8889, and every supporting form whose calculator result the return carries (taxora.individual_attachments_2026).
Index pages say it is a review copy, not for filing, and name what is in the set, what is still needed but not in it
and why, and what is still blank. Every page is stamped. Refused: line 27a, 28, 29 or 30 (the 2026 form requires
Schedule 3-A) when Schedule 3-A was not figured, any Schedule 2/3 amount outside the 2026 lines the data
path builds, and any form whose pinned PDF or visually checked map is missing (taxora.print_2026).
"""
from io import BytesIO
from hashlib import sha256
from pathlib import Path

from pypdf import PdfReader, PdfWriter

from taxora import field_map_generated as maps, individual_attachments_2026 as attached, print_2026
from taxora.corporate_filing import _stamped_page
from taxora.individual_schedules_2_3 import (
    S2_COMPUTED_2026, S2_LEAVES_2026, S3_COMPUTED_2026, S3_LEAVES_2026,
)
from taxora.money import money
from taxora.pdf_fill import fill_form
from taxora.print_set import COPIES, PrintSetError, text_page, text_pages

# Extra values a caller may add to the data result: detail lines the data path does not carry.
DETAIL_WAGES = ("1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h")
DETAIL_WITHHOLDING = ("25a", "25b", "25c")
DETAIL = DETAIL_WAGES + DETAIL_WITHHOLDING + ("1i", "2a", "4a", "5a", "6a", "35a", "36")
SAME_LINE = ("1z", "2b", "3a", "3b", "4b", "5b", "6b", "7a", "8", "9", "10", "11a", "12e", "14", "15", "16",
             "17", "18", "19", "20", "21", "22", "23", "25d", "26", "27a", "28", "29", "30", "31", "33",
             "34", "37")
NEEDS_SCHEDULE_3A = ("27a", "28", "29", "30")


def _refuse(message):
    raise PrintSetError("2026 print is refused: " + message)


def _amount(value):
    number = money(value)
    return f"{number:.2f}"


def _nonzero(values, key):
    return money(values.get(key) or "0") != 0


def _page_values(form, values, checks=()):
    """{line: text} -> {(page, line): text} using the 2026 map; a line with no mapped box is refused."""
    pages = {}
    for key in maps.mapped_lines(form, 2026):
        page, _, line = key.partition(":")
        pages.setdefault(line, []).append(int(page[1:]))
    out = {}
    for line, text in values.items():
        if ":" in line:                     # "p1:w5": a positional box whose key repeats on another page
            page, box = line.split(":")
            out[(int(page[1:]), box)] = text
            continue
        if len(pages.get(line, ())) != 1:
            _refuse(f"form {form} line {line!r} has no single box in the 2026 field map.")
        out[(pages[line][0], line)] = text
    for page, box in checks:
        out[(page, box)] = "X"
    return out


def form1040_lines(data, detail):
    """2026 printed Form 1040 lines from the data-path lines plus optional detail lines."""
    used = sorted(k for k in NEEDS_SCHEDULE_3A if _nonzero(data, k))
    if used and "32b" not in data:
        _refuse(f"line {', '.join(used)} has an amount, so the 2026 Form 1040 requires Schedule 3-A (line 32b), "
                "which was not figured (give schedule3a to form1040_from_data).")
    known = set(SAME_LINE) | {"13a", "13b", "24", "32"}
    extra = sorted(set(data) - known - {"32b", "12f"})
    if extra:
        _refuse(f"data line {', '.join(extra)} has no 2026 translation.")
    missing = sorted(known - set(data))
    if missing:
        _refuse(f"data line {', '.join(missing)} is missing from the result.")
    out = {line: _amount(data[line]) for line in SAME_LINE}
    if "12f" in data:
        if not 0 <= money(data["12f"]) <= 2000:
            _refuse("line 12f is outside the statutory range.")
        if sum(money(data[k]) for k in ("12e","12f","13a","13b")) != money(data["14"]):
            _refuse("line 14 does not reconcile to deductions.")
        out["12f"] = _amount(data["12f"])
    out["11b"] = out["11a"]
    if _nonzero(data, "13b"):
        out["13a"] = _amount(data["13b"])
    out["13b"] = _amount(data["13a"])
    out["24a"] = out["24c"] = _amount(data["24"])
    out["32a"] = out["32c"] = _amount(data["32"])
    if "32b" in data:        # Schedule 3-A, UNVERIFIED (IRS draft); see taxora.schedule_3a_2026
        out["32b"] = _amount(data["32b"])
        out["32c"] = _amount(str(money(data["32"]) - money(data["32b"])))
    unknown = sorted(set(detail) - set(DETAIL))
    if unknown:
        _refuse(f"detail line {', '.join(unknown)} is not allowed; other lines come from the computed result.")
    for line, value in detail.items():
        out[line] = _amount(value)
    for total, parts in (("1z", DETAIL_WAGES), ("25d", DETAIL_WITHHOLDING)):
        if any(p in detail for p in parts) and sum(money(detail.get(p, "0")) for p in parts) != money(data[total]):
            _refuse(f"the detail lines do not add to line {total}.")
    refund, applied = money(detail.get("35a", "0")), money(detail.get("36", "0"))
    if refund < 0 or applied < 0 or refund + applied > money(data["34"]):
        _refuse("lines 35a and 36 exceed the line 34 overpayment.")
    return out


def _schedule1(result, data):
    lines = result["schedule1"]
    if money(lines["10"]) != money(data["8"]) or money(lines["26"]) != money(data["10"]):
        _refuse("Schedule 1 does not tie to Form 1040 lines 8 and 10 (check overrides).")
    return {k: _amount(v) for k, v in lines.items() if _nonzero(lines, k) or k in ("10", "26")}


def _schedule2(result, data):
    lines = result["schedule2"]
    allowed = set(S2_LEAVES_2026) | set(S2_COMPUTED_2026)
    bad = sorted(k for k in lines if k not in allowed and _nonzero(lines, k))
    if bad:
        _refuse(f"Schedule 2 amounts on data lines {', '.join(bad)} have no checked 2026 line.")
    if "3" not in lines or "21" not in lines:
        _refuse("Schedule 2 result is missing its 2026 total lines 3 and 21.")
    if money(lines["3"]) != money(data["17"]) or money(lines["21"]) != money(data["23"]):
        _refuse("Schedule 2 does not tie to Form 1040 lines 17 and 23 (check overrides).")
    return {k: _amount(v) for k, v in lines.items() if k in allowed and _nonzero(lines, k)}


def _schedule3(result, data):
    lines = result["schedule3"]
    allowed = set(S3_LEAVES_2026) | set(S3_COMPUTED_2026)
    bad = sorted(k for k in lines if k not in allowed and _nonzero(lines, k))
    if bad:
        _refuse(f"Schedule 3 amounts on data lines {', '.join(bad)} have no checked 2026 line.")
    if "8" not in lines or "15" not in lines:
        _refuse("Schedule 3 result is missing its 2026 total lines 8 and 15.")
    if money(lines["8"]) != money(data["20"]) or money(lines["15"]) != money(data["31"]):
        _refuse("Schedule 3 does not tie to Form 1040 lines 20 and 31 (check overrides).")
    return {k: _amount(v) for k, v in lines.items() if k in allowed and _nonzero(lines, k)}


def _schedule8812(result, data):
    trace = result["trace"].get("schedule8812")
    if trace is None:
        _refuse("line 19 has an amount but the result has no Schedule 8812 computation.")
    lines, skipped = trace["lines"], set(trace["skipped_lines"])
    if money(lines["14"]) != money(data["19"]) or money(lines["27"]) != money(data["28"]):
        _refuse("Schedule 8812 does not tie to Form 1040 lines 19 and 28 (check overrides).")
    out = {k: (str(v) if k in ("4", "6") else _amount(v)) for k, v in lines.items() if k not in skipped}
    checks = [(1, "cb2" if money(lines["8"]) > money(lines["11"]) else "cb1")]
    if "16b" in out:
        out["16bcount"] = str(lines["4"])
    if "18a" in out:
        checks.append((2, "cb2" if money(lines["18a"]) > money("2500") else "cb1"))
    if "20" in out:
        checks.append((2, "cb4" if money(lines["16b"]) >= money("5100") else "cb3"))
    return out, checks


def _schedule_se(result, data):
    se = result["trace"]["schedule_se"]
    if "inputs" not in se:
        _refuse("rebuild the Schedule SE result: it has no line 1a and 2 entries.")
    if money(se["lines"]["12"]) != money(result["schedule2"].get("4", "0")):
        _refuse("Schedule SE line 12 does not tie to Schedule 2.")
    values = dict(se["lines"], **se["inputs"])
    for preprinted in ("7", "14"):
        values.pop(preprinted, None)
    return {k: _amount(v) for k, v in values.items()}, ()


def _schedule_d(result, data):
    sd = result["trace"]["schedule_d"]
    if money(sd["form1040_line7a"]) != money(data["7a"]):
        _refuse("Schedule D does not tie to Form 1040 line 7a (check overrides).")
    lines = sd["lines"]
    # Only column (h) is known for the Form 8949 rows; columns (d), (e) and (g) stay blank.
    out = {box: _amount(lines[line]) for line, box in (
        ("1a", "w6"), ("1b", "w10"), ("2", "w14"), ("3", "w18"), ("8a", "w22"), ("8b", "w26"), ("9", "w30"),
        ("10", "w34")) if _nonzero(lines, line)}
    out.update({k: _amount(lines[k]) for k in ("4", "5", "7", "11", "12", "13", "15", "16")})
    for k in ("6", "14"):                                   # the form prints the parentheses
        if _nonzero(lines, k):
            out[k] = f"{abs(money(lines[k])):.2f}"
    if money(lines["21"]):
        out["21"] = f"{abs(money(lines['21'])):.2f}"
    out.update({k: _amount(lines[k]) for k in ("18", "19") if k in lines})
    questions, checks = sd["questions"], []
    for number, boxes in (("17", ("cb1", "cb2")), ("20", ("cb3", "cb4"))):
        if questions.get(number) in ("yes", "no"):
            checks.append((2, boxes[0] if questions[number] == "yes" else boxes[1]))
    return out, checks


def _form6251(result, data):
    f = result["trace"]["form6251"]
    parts = sum(money(f[k]) for k in ("line1b", "line2a", "line2b", "line2e"))
    if parts != money(f["line4"]):
        _refuse("Form 6251 has other adjustments (lines 2c-3) that the result does not carry, so it can't be "
                "printed completely. Prepare Form 6251 by hand.")
    if money(f["line11"]) != money(result["schedule2"].get("2", "0")):
        _refuse("Form 6251 line 11 does not tie to Schedule 2.")
    names = ["1a", "1b", "2a", "2b", "4", "5", "6", "7", "9", "11"]
    if money(f["line6"]):
        names += ["10"]
    if money(f["line2e"]):
        names += ["2e"]
    out = {k: _amount(f["line" + k]) for k in names}
    out["2b"] = f"{abs(money(f['line2b'])):.2f}"            # the form prints the parentheses
    part3 = f.get("part3")
    if part3:
        skipped = set(part3["skipped_lines"])
        out.update({k: _amount(v) for k, v in part3["lines"].items() if k not in skipped})
    return out, ()


def _form8863(result, data):
    f = result["trace"]["form8863"]
    if money(f["lines"]["8"]) != money(data.get("29", "0")):
        _refuse("Form 8863 line 8 does not tie to Form 1040 line 29 (check overrides).")
    skipped = set(f["skipped_lines"])
    out = {}
    for line, value in f["lines"].items():
        if line in skipped:
            continue
        if line in ("6", "17"):                              # whole part and three decimals have their own boxes
            whole, decimals = value.split(".")
            n = 5 if line == "6" else 7
            out[f"p1:w{n}"], out[f"p1:w{n + 1}"] = whole, decimals
        else:
            out[line] = _amount(value)
    if len(f["students"]) == 1:                             # one page 2; more students need more copies
        out.update({k: _amount(v) for k, v in f["students"][0].items()})
    return out, ()


def _form8889(figured):
    if not isinstance(figured, dict) or "schedule1" not in figured or figured.get("tax_year") != 2026:
        _refuse("form8889_results takes results of taxora.form8889.form8889_2026.")
    lines = figured["lines"]
    checks = (((1, f"1.{lines['1']}"),) if lines["1"] else ()) + (((1, "17a"),) if lines["17a"] else ())
    return {k: _amount(v) for k, v in lines.items() if k not in ("1", "17a")}, checks


def _loss_page(trace):
    work = trace["capital_loss_carryover"]
    values = work["lines"]
    if (work.get("source_year"), work.get("target_year")) != (2025, 2026):
        _refuse("Capital loss worksheet years do not match this return.")
    sd = trace["schedule_d"]["lines"]
    for row, line in (("8","6"), ("13","14")):
        if money(values[row]) != -money(sd[line]) or money(values[row]) != money(work["carryover"]["line"+line]):
            _refuse(f"Carryover worksheet line {row} does not reconcile to Schedule D line {line}.")
    labels = ("Taxable income before the zero floor", "Prior capital loss deduction",
              "Combined amount, limited to zero or more", "Loss absorbed by taxable income",
              "Short-term loss", "Long-term gain", "Absorbed amount plus long-term gain",
              "Short-term carryover to Schedule D line 6", "Long-term loss", "Short-term gain",
              "Absorbed amount remaining after short-term loss", "Offsets to long-term loss",
              "Long-term carryover to Schedule D line 14")
    body = ["2026 CAPITAL LOSS CARRYOVER - NOT FOR FILING",
            "Internal review worksheet using draft instructions and 2025 return amounts.",
            "Check against final instructions before use.", ""]
    for index, label in enumerate(labels, 1):
        body.append(f"{index}. {label}    {money(values[str(index)]):,.2f}")
    return text_page(body)


# Line order of the final 2026 Form 8995 (Created 5/1/26), read on irs.gov on 2027-01-01; no hash-pinned copy is on hand.
QBI_LABELS = {
    2: "Total qualified business income or loss", 3: "Qualified business loss carried from last year",
    4: "Lines 2 and 3, not less than zero", 5: "20% of line 4", 6: "REIT dividends and PTP income or loss",
    7: "REIT and PTP loss carried from last year", 8: "Lines 6 and 7, not less than zero", 9: "20% of line 8",
    10: "Lines 5 and 9", 11: "Taxable income before this deduction", 12: "Net capital gain plus qualified dividends",
    13: "Line 11 less line 12, not less than zero", 14: "20% of line 13", 15: "Smaller of line 10 or line 14",
    16: "Minimum deduction for active qualified business income",
    17: "Qualified business income deduction, to Form 1040 line 13a", 18: "Business loss carried to next year",
    19: "REIT and PTP loss carried to next year"}


def _qbi_page(trace):
    values = {str(k): v for k, v in trace["qbi"]["line_candidates"].items()}
    body = ["2026 FORM 8995 LINES - NOT FOR FILING",
            "Worksheet for the simplified qualified business income deduction.",
            "Copy these lines to the official 2026 Form 8995 and list each business on line 1.", ""]
    for line, label in QBI_LABELS.items():
        value = values.get(str(line))
        body.append(f"{line}. {label}    " + (f"{money(value):,.2f}" if value is not None else "review needed"))
    return text_page(body)


def not_printed(result, data, printed=()):
    """Forms the result relies on that this build does not print."""
    trace, names = result["trace"], []
    if result.get("schedule3a", {}).get("figured"):
        names.append("Schedule 3-A (figured from an IRS draft, UNVERIFIED)")
    if "schedule_d" in trace:
        names.append("Form 8949" if "1040sd" in printed else "Schedule D (Form 1040) and Form 8949")
    if _nonzero(result["schedule2"], "2") and "6251" not in printed:
        names.append("Form 6251")
    if "schedule_c" in trace:
        names.append("Schedule C (Form 1040)")
    if "schedule_se" in trace and "1040sse" not in printed:
        names.append("Schedule SE (Form 1040)")
    if "form8863" in trace:
        names.append("Form 8863 Part III student information" if "8863" in printed else "Form 8863")
    if _nonzero(data, "13a"):
        names.append("Form 8995")
    if _nonzero(data, "13b"):
        names.append("Schedule 1-A (Form 1040)")
    if money(data.get("2b", "0")) > money("1500") or money(data.get("3b", "0")) > money("1500"):
        names.append("Schedule B (Form 1040)")
    if "form8889" in trace and "8889" not in printed:
        names.append("Form 8889")
    # Supporting forms for Schedule 2/3 lines the data path takes as reviewed leaf amounts.
    s2, s3 = result["schedule2"], result["schedule3"]
    for lines, forms in (
        (s2, ((("5", "18"), "Form 5329"), (("6",), "Form 8960"), (("11", "17b"), "Form 8959"),
              (("16a",), "Form 4137"), (("16b",), "Form 8919"), (("7",), "Form 4972"),
              (("1a",), "Form 8962"))),
        (s3, ((("2",), "Form 2441"), (("4",), "Form 8880"), (("5a",), "Form 5695"),
              (("6a",), "Form 3800"), (("6b",), "Form 8801"), (("6c",), "Form 8839"),
              (("6g",), "Form 8396"), (("6h",), "Form 8859"), (("9",), "Form 8962"),
              (("12",), "Form 4136"))),
    ):
        for keys, name in forms:
            if any(_nonzero(lines, k) for k in keys) and name not in names:
                names.append(name)
    if money(result["trace"].get("section_68", {}).get("18") or "0") or "schedule_a" in trace:
        names.append("Schedule A (Form 1040)")
    for key, name in (
        ("schedule_b", "Schedule B (Form 1040)"), ("schedule_e", "Schedule E (Form 1040)"),
        ("schedule_f", "Schedule F (Form 1040)"), ("form461", "Form 461"),
        ("form4835", "Form 4835"), ("form8829", "Form 8829"),
        ("form8941", "Form 8941"), ("form4952", "Form 4952"), ("form8582", "Form 8582"),
        ("form8606", "Form 8606"), ("form6781", "Form 6781"), ("form6252", "Form 6252"),
        ("form4684_b", "Form 4684 Section B"), ("form8824", "Form 8824"),
        ("form4797", "Form 4797"), ("form8962", "Form 8962"), ("form3800", "Form 3800"),
    ):
        if key in trace and name not in names:
            names.append(name)
    here = {attached.title(form) for form in printed if form != "8863"}
    return [name for name in names if name not in here]


def _why(name, folder, sheets=()):
    """Why a needed form is not in the set."""
    if name in sheets:
        return ("the 2026 form is final on irs.gov but is not in this copy's reference folder; its lines are on the "
                "worksheet at the end of this set")
    if name.startswith("Form 8863 Part III"):
        return "the student names, schools and answers are not in the result"
    form = next((key for key in print_2026.PRINT_FORMS_2026 if attached.title(key) == name), None)
    if form is None or not print_2026.printable(form, folder):
        return "no official 2026 form with a checked field map is available"
    return "the return has the amount but not this form's own calculation"


STATUS_BOX = {"single": "p1:cb8", "mfj": "p1:cb9", "mfs": "p1:cb10", "hoh": "p1:cb11", "qss": "p1:cb12"}
TAXPAYER_BOX = {"first": "p1:w14", "last": "p1:w15", "ssn": "p1:w16", "spouse_first": "p1:w17", "spouse_last": "p1:w18",
                "spouse_ssn": "p1:w19", "street": "p1:w20", "apt": "p1:w21", "city": "p1:w22", "state": "p1:w23",
                "zip": "p1:w24"}
DEPENDENT_BOX = {"first": 31, "last": 35, "ssn": 39, "relationship": 43}


def taxpayer_header(taxpayer, joint):
    """Form 1040 header boxes from named entries, plus the name and number the attachments repeat."""
    known = set(TAXPAYER_BOX) | {"digital_assets", "dependents"}
    if type(taxpayer) is not dict or set(taxpayer) - known:
        _refuse(f"taxpayer takes only {', '.join(sorted(known))}.")
    people = taxpayer.get("dependents") or []
    if type(people) is not list or len(people) > 4 or any(type(d) is not dict or set(d) - set(DEPENDENT_BOX) for d in people):
        _refuse("dependents takes up to four entries of first, last, ssn and relationship; more need a statement.")
    texts = {TAXPAYER_BOX[k]: (k, v) for k, v in taxpayer.items() if k in TAXPAYER_BOX}
    for n, person in enumerate(people):
        texts.update({f"p1:w{DEPENDENT_BOX[k] + n}": (k, v) for k, v in person.items()})
    out = {}
    for box, (key, text) in texts.items():
        if type(text) is not str:
            _refuse(f"taxpayer {key} must be text.")
        if key.endswith("ssn") and text:
            text = text.replace("-", "")
            if len(text) != 9 or not text.isascii() or not text.isdigit():
                _refuse(f"taxpayer {key} must have nine digits.")
        out[box] = text
    answer = taxpayer.get("digital_assets")
    if answer is not None:
        if type(answer) is not bool:
            _refuse("digital_assets must be true or false.")
        out["p1:cb14" if answer else "p1:cb15"] = "X"
    names = [f"{taxpayer.get(w + 'first', '')} {taxpayer.get(w + 'last', '')}".strip()
             for w in (("", "spouse_") if joint else ("",))]
    if any(names):
        out["w_name"] = " and ".join(n for n in names if n)
    digits = out.get("p1:w16")
    if digits:
        out["w_ssn"] = f"{digits[:3]}-{digits[3:5]}-{digits[5:]}"
    return out


def _cross_checks(result, data):
    """Amounts a printed form sends elsewhere that the return doesn't show."""
    trace, out = result["trace"], []
    adoption = trace.get("form8839")
    if adoption and "line13" in adoption and money(str(adoption["line13"])) != money(data.get("30", "0")):
        out.append(f"Form 8839 line 13 is {adoption['line13']:.2f}, but Form 1040 line 30 is {data.get('30', '0')}.")
    if "schedule_se" not in trace:
        profit = money(trace.get("schedule_c", {}).get("line31", "0"))
        farm = (trace.get("schedule_f") or {}).get("lines", {}).get("34", "0")
        if profit + money(str(farm)) > 0:
            out.append("There is a business or farm profit, but no Schedule SE. Figure it, or confirm it is not owed.")
    return out


def _identity(form, names, given, joint):
    """Name and number boxes of one attachment. A joint return's names may not go on a one-person form."""
    use = {} if joint and form in attached.ONE_PERSON else dict(names)
    use.update({k: given[k] for k in ("w_name", "w_ssn") if k in given})
    digits = str(use.get("w_ssn", "")).replace("-", "")
    if form == "8863":                                       # three boxes, no dashes
        use.pop("w_ssn", None)
        use.update({"p1:w2": digits[:3], "p1:w3": digits[3:5], "p1:w4": digits[5:]} if digits else {})
    elif form == "5695" and digits:                          # one box per digit
        use["w_ssn"] = digits
    return use


def build(result, template_dir, *, copy="client", detail=None, header=None, form8889_results=(), entries=None,
          taxpayer=None, require_complete=False):
    """Return (pdf_bytes, manifest) for the 2026 review copy.

    ``taxpayer`` gives the Form 1040 header by name: first, last, ssn, spouse_first, spouse_last, spouse_ssn, street,
    apt, city, state, zip, digital_assets (true or false) and dependents. The filing status box comes from the result.
    ``entries`` gives names, descriptions and detail lines of the supporting forms (individual_attachments_2026).
    ``require_complete`` refuses a set that leaves out a needed form or has a needed box blank.

    ``header`` may give Form 1040 text boxes ("p1:w14") and check boxes ("p1:cb6", value "X") by map key, and the
    schedules' "w_name" and "w_ssn". ``detail`` may give the Form 1040 lines in DETAIL.
    """
    folder = Path(template_dir)
    print_2026.require_printable("1040", folder)
    if copy not in COPIES:
        _refuse(f"copy must be one of {COPIES}.")
    if not isinstance(result, dict) or result.get("tax_year") != 2026 or "form1040" not in result:
        _refuse("values must be the result of form1040_from_data(tax_year=2026), not a line mapping.")
    data = result["form1040"]
    form8889_results = form8889_results or result.get("trace", {}).get("form8889", ())
    status = result.get("filing_status")
    joint = status not in ("single", "hoh", "mfs", "qss")
    header = {**({STATUS_BOX[status]: "X"} if status in STATUS_BOX else {}), **taxpayer_header(taxpayer or {}, joint),
              **(header or {})}
    names = {k: header.pop(k) for k in ("w_name", "w_ssn") if k in header}

    primary = {}
    for key, text in header.items():
        page, _, box = key.partition(":")
        if page not in ("p1", "p2") or not box.startswith(("w", "cb")):
            _refuse(f"header key {key!r} is not a Form 1040 header or check box key.")
        primary[(int(page[1]), box)] = text
    primary.update(_page_values("1040", form1040_lines(data, dict(detail or {}))))
    parts = [("1040", primary)]
    for form, needed, make in (("1040s1", ("8", "10"), _schedule1), ("1040s2", ("17", "23"), _schedule2),
                               ("1040s3", ("20", "31"), _schedule3), ("1040s8", ("19", "28"), _schedule8812)):
        if not any(_nonzero(data, line) for line in needed):
            continue
        made = make(result, data)
        values, checks = made if isinstance(made, tuple) else (made, ())
        parts.append((form, _page_values(form, dict(values, **names), checks)))
    # Schedules and forms the result carries line by line.
    for form, key, make in (("1040sd", "schedule_d", _schedule_d), ("1040sse", "schedule_se", _schedule_se),
                            ("6251", "form6251", _form6251), ("8863", "form8863", _form8863)):
        if key not in result["trace"] or (form == "6251" and not _nonzero(result["schedule2"], "2")):
            continue
        values, checks = make(result, data)
        parts.append((form, _page_values(form, values, checks)))
    if form8889_results:
        if sum(money(f["schedule1"]["13"]) for f in form8889_results) != money(result["schedule1"].get("13", "0")):
            _refuse("the Form 8889 deductions do not tie to Schedule 1 line 13.")
        parts += [("8889", _page_values("8889", *_form8889(f))) for f in form8889_results]

    extra, open_items, unused = attached.attachments(result, entries)
    parts += [(form, values) for form, values, _ in extra]
    parts.sort(key=lambda part: attached.SEQUENCE[part[0]])
    here = [form for form, _ in parts]
    for form in unused:                                      # a form figured above may still take extra boxes
        if form not in here or form == "1040":
            _refuse(f"entries are given for {attached.title(form)}, which is not in this return.")
    open_items = _cross_checks(result, data) + open_items
    if not primary.get((1, "w14")):
        open_items.insert(0, "Form 1040: the name at the top is blank.")
    finished, copies = [], {}
    for form, values in parts:
        n = copies[form] = copies.get(form, 0) + 1
        if form != "1040":
            given = attached.copy_entries(form, attached.rows((entries or {}).get(form, {})), n - 1)
            more = {k: v for k, v in given.items() if k not in ("w_name", "w_ssn")} if form in unused else {}
            identity = _identity(form, names, given, joint)
            values = attached.join(form, values, {**more, **identity})
            if not any(key == "w_name" and text for (_, key), text in values.items()):
                open_items.append(f"{attached.title(form)}: the name at the top is blank.")
        finished.append((form, values))

    for form, values in finished:
        print_2026.require_printable(form, folder)
        for key, text in print_2026.too_wide(form, folder / print_2026.PRINT_FORMS_2026[form], values):
            _refuse(f"{attached.title(form)} {key}: {text!r} is too long for its box. Shorten it.")
    missing = not_printed(result, data, set(here))
    worksheets = []
    if "capital_loss_carryover" in result["trace"]:
        worksheets.append(("Capital loss carryover", _loss_page(result["trace"])))
    if "Form 8995" in missing and result["trace"].get("qbi", {}).get("form") == "8995":
        worksheets.append(("Form 8995 lines", _qbi_page(result["trace"])))
    omitted = [{"document": name, "why": _why(name, folder, [n.removesuffix(" lines") for n, _ in worksheets])}
               for name in missing]
    if require_complete and (omitted or open_items):
        _refuse("the set is not complete: " + "; ".join([f"{o['document']} ({o['why']})" for o in omitted] + open_items))

    sections = []
    for form, values in finished:
        template = folder / print_2026.PRINT_FORMS_2026[form]
        pages = list(PdfReader(BytesIO(fill_form(form, 2026, template, values))).pages)
        sections.append((form, copies[form], pages, sha256(template.read_bytes()).hexdigest()))

    lead = ["2026 REVIEW COPY - NOT FOR FILING",
            "The 2026 Form 1040 instructions are not posted. Check every line before use."]
    if result.get("draft_qbi_layout"):
        lead.append("Form 8995-A lines use draft 2026 numbering. Check the final form.")
    lead.extend(result.get("calculation_blockers", []))
    if result.get("provisional_2026"):
        lead.append("PROVISIONAL 2026 - 2025 rules used for: " + ", ".join(result.get("provisional_sources", []))
                    + ". CHANGE WHEN FINAL 2026 SOURCES POST.")

    def index(first):
        lines, forms, seen = [*lead, "", "In this set:"], [], {}
        for form, count, pages, digest in sections:
            seen[form] = seen.get(form, 0) + 1
            last = first + len(pages) - 1
            where = f"page {first}" if first == last else f"pages {first}-{last}"
            lines.append(f"   {attached.title(form)}{f' copy {seen[form]}' if count > 1 else ''}, {where}")
            forms.append({"form": form, "instance": seen[form], "first_page": first, "last_page": last,
                          "template_sha256": digest})
            first = last + 1
        lines += [f"   {name} worksheet, page {first + n}" for n, (name, _) in enumerate(worksheets)]
        if omitted:
            lines += ["", "Not printed here. Verify applicability and attach required forms separately."]
            lines += [f"   {o['document']}: {o['why']}" for o in omitted]
        lines += ["", "Still open:", *([f"   {item}" for item in open_items] or ["   nothing found"])]
        return text_pages(lines), forms

    front, forms = index(len(index(1)[0]) + 1)
    writer = PdfWriter()
    for page in [*front, *(page for _, _, pages, _ in sections for page in pages), *(page for _, page in worksheets)]:
        writer.add_page(page).merge_page(_stamped_page(page.mediabox.width, page.mediabox.height))
    manifest = {"copy": copy, "year": 2026, "review_copy": True, "not_printed": missing, "omitted": omitted,
                "open_items": open_items, "forms": forms, "pages": len(writer.pages)}
    if worksheets:
        first = len(writer.pages) - len(worksheets) + 1
        manifest["workpapers"] = [{"name": name, "page": first + n, "provisional": True}
                                  for n, (name, _) in enumerate(worksheets)]
    out = BytesIO()
    writer.write(out)
    return out.getvalue(), manifest
