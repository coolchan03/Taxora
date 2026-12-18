"""Entry screens and print values for every form that has a visually checked 2025 field map.

A screen has one section per visually checked page and one field per mapped line, in printed order. Captions come from
data/pdf_captions/<form>-2025.captions.json (words printed on the line's row, see scripts/build_captions.py); a line whose caption could not be
read cleanly shows only "Line N". Captions are a reading aid: the line number and the official PDF are what govern.
These screens only collect and format the text that goes into the official PDF fields; they compute nothing. The calculation modules
(Schedule C, Form 4562, ...) produce the numbers, and print_values() turns a screen's values into the {(page, line): text} that
taxora.print_set.build_print_set prints.
Refused (ValueError): a form with no visually checked map; a money value that is not an amount with at most two decimals; a text value over 120 characters or with a line break.
"""
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

from taxora.return_entry_screen import EntryField, EntrySection

_DIR = Path(__file__).resolve().parent.parent / "data" / "pdf_field_maps"
_CAPTIONS = Path(__file__).resolve().parent.parent / "data" / "pdf_captions"
YEAR = 2025
TITLES = {
    "1040": "Form 1040", "1040s1": "Schedule 1 (Form 1040)", "1040s2": "Schedule 2 (Form 1040)", "1040s3": "Schedule 3 (Form 1040)",
    "1040sa": "Schedule A (Form 1040)", "1040sb": "Schedule B (Form 1040)", "1040sc": "Schedule C (Form 1040)",
    "1040sd": "Schedule D (Form 1040)", "1040se": "Schedule E (Form 1040)", "1040sf": "Schedule F (Form 1040)",
    "1040sse": "Schedule SE (Form 1040)", "1065": "Form 1065", "1065sd": "Schedule D (Form 1065)", "1065sk1": "Schedule K-1 (Form 1065)",
    "1120": "Form 1120", "1120s": "Form 1120-S", "1120sd": "Schedule D (Form 1120)", "1120ssk": "Schedule K (Form 1120-S)",
    "3800": "Form 3800", "4562": "Form 4562", "4797": "Form 4797", "6251": "Form 6251", "8825": "Form 8825", "8949": "Form 8949",
    "8960": "Form 8960", "8990": "Form 8990", "8995": "Form 8995", "8995a": "Form 8995-A",
    "1040es": "Form 1040-ES",
    "1040s8": "Schedule 8812 (Form 1040)",
    "1116": "Form 1116",
    "1120h": "Form 1120-H",
    "2210": "Form 2210",
    "2441": "Form 2441",
    "4137": "Form 4137",
    "4684": "Form 4684",
    "4868": "Form 4868",
    "4952": "Form 4952",
    "5695": "Form 5695",
    "6252": "Form 6252",
    "7004": "Form 7004",
    "8283": "Form 8283",
    "8396": "Form 8396",
    "8582": "Form 8582",
    "8606": "Form 8606",
    "8615": "Form 8615",
    "8801": "Form 8801",
    "8814": "Form 8814",
    "8824": "Form 8824",
    "8829": "Form 8829",
    "8839": "Form 8839",
    "8863": "Form 8863",
    "8864": "Form 8864",
    "8880": "Form 8880",
    "8888": "Form 8888",
    "8908": "Form 8908",
    "8911": "Form 8911",
    "8919": "Form 8919",
    "8933": "Form 8933",
    "8936": "Form 8936",
    "8941": "Form 8941",
    "8959": "Form 8959",
    "8962": "Form 8962",
}
_LINE_PART = re.compile(r"(\d+)")
# Lines that carry text (names, dates, codes, percentages, share counts) rather than a money amount.
_TEXT_EXACT = {
    "1065sk1": {"A", "B", "C", "E", "F", "I1", "H2.tin", "H2.name"},
    "1120ssk": {"A", "B", "C", "E", "F1", "F2.tin", "F2.name", "F3", "G", "D.begin", "D.end", "H.begin", "H.end"},
    "8949": {"name", "ssn"},
}


# Printed boxes that hold a percentage or decimal ratio (more than two decimals), so they are text on screens and print as given.
RATIO_LINES = {"8829": {"3", "7", "41"}}


def is_ratio_line(form, line):
    return line in RATIO_LINES.get(form, ())


def is_check_line(form, line):
    """True when the printed box is a check box (value "X" to check it)."""
    last = line.rsplit(".", 1)
    if re.fullmatch(r"cb\d{1,3}", line):          # generic check box key from scripts/add_all_checkboxes.py
        return True
    if form == "8949":
        return line.startswith("box.")
    if form == "1065sk1":
        return line in {"final", "amended", "16", "22", "23", "I2", "K2", "K3"} or last[-1] in {
            "ptp", "general", "limited", "domestic", "foreign", "de", "sale", "exchange", "yes", "no"}
    return form == "1120ssk" and line in {"final", "amended", "14", "18", "19"}


def is_text_line(form, line):
    """True when the printed box holds text (name, date, code, percentage) instead of a money amount."""
    if line.endswith(".code") or line in _TEXT_EXACT.get(form, ()) or is_ratio_line(form, line):
        return True
    if re.fullmatch(r"(m[12]_|an2_|w)\d{1,4}", line):     # Schedule M-1/M-2 and Analysis boxes: amounts or itemization text on one line
        return True
    if form == "1065sk1" and line.startswith("J."):
        return True
    return form == "8949" and line.startswith("r") and line.rsplit(".", 1)[-1] in ("a", "b", "c", "f")


def _map(form):
    path = _DIR / f"{form}-{YEAR}.json"
    if not path.is_file():
        raise ValueError(f"No field map for form {form}.")
    return json.loads(path.read_text(encoding="utf-8"))


def _captions(form):
    path = _CAPTIONS / f"{form}-{YEAR}.captions.json"
    caps = json.loads(path.read_text(encoding="utf-8")).get("captions", {}) if path.is_file() else {}
    over = _CAPTIONS / f"{form}-{YEAR}.overrides.json"      # hand-written captions win over the machine-read ones
    if over.is_file():
        caps = {**caps, **json.loads(over.read_text(encoding="utf-8")).get("captions", {})}
    return caps


def _line_key(line):
    return tuple((0, int(p), "") if p.isdigit() else (1, 0, p) for p in _LINE_PART.split(line) if p)


def available_forms():
    """Form keys that have a visually checked map with at least one mapped line."""
    out = []
    for key in TITLES:
        try:
            data = _map(key)
        except ValueError:
            continue
        if (data.get("review") or {}).get("status") == "visually_checked" and data.get("mapped"):
            out.append(key)
    return out


def field_name(form, page, line):
    return f"{form}:p{page}:{line}"


def sections_for(form):
    if form not in TITLES:
        raise ValueError(f"Unknown form {form!r}.")
    data = _map(form)
    review = data.get("review") or {}
    if review.get("status") != "visually_checked":
        raise ValueError(f"The field map for {TITLES[form]} is not visually checked; no entry screen.")
    caps = _captions(form)
    sections = []
    for page in review["pages"]:
        lines = sorted((k.split(":", 1)[1] for k in data["mapped"] if k.startswith(f"p{page}:")), key=_line_key)
        fields = tuple(EntryField(field_name(form, page, line), caps.get(f"p{page}:{line}", f"Line {line}"), TITLES[form], line,
                                  kind="choice" if is_check_line(form, line) else "text" if is_text_line(form, line) else "money",
                                  choices=("X",) if is_check_line(form, line) else (),
                                  required=False, allow_negative=True) for line in lines)
        if fields:
            sections.append(EntrySection(f"{form}-p{page}", f"{TITLES[form]} page {page}", fields))
    if not sections:
        raise ValueError(f"No mapped lines on the checked pages of {TITLES[form]}.")
    return tuple(sections)


def print_values(form, values):
    """{field_name: text} from a screen -> {(page, line): '1234.50'} for the print set; blanks are skipped."""
    out = {}
    prefix = f"{form}:p"
    for name, raw in values.items():
        if not name.startswith(prefix):
            raise ValueError(f"{name!r} does not belong to {TITLES.get(form, form)}.")
        text = ("" if raw is None else str(raw)).strip()
        if not text:
            continue
        _, page, line = name.split(":", 2)
        if is_check_line(form, line):
            if text != "X":
                raise ValueError(f"{name}: a check box takes X or nothing.")
            out[(int(page[1:]), line)] = "X"
            continue
        if is_text_line(form, line):
            if len(text) > 120 or any(ord(c) < 32 for c in text):
                raise ValueError(f"{name}: text must be one line of at most 120 characters.")
            out[(int(page[1:]), line)] = text
            continue
        try:
            amount = Decimal(text)
        except InvalidOperation:
            raise ValueError(f"{name}: {text!r} is not an amount.") from None
        if amount.as_tuple().exponent < -2:
            raise ValueError(f"{name}: {text!r} has more than two decimals.")
        out[(int(page[1:]), line)] = f"{amount:.2f}"
    return out
