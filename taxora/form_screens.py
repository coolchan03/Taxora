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
from functools import lru_cache
from pathlib import Path

from taxora import field_sources
from taxora.diagnostics import refuse
from taxora.return_entry_screen import EntryField, EntrySection

_DIR = Path(__file__).resolve().parent.parent / "data" / "pdf_field_maps"
_CAPTIONS = Path(__file__).resolve().parent.parent / "data" / "pdf_captions"
YEAR = 2025
TITLES = {
    "1040": "Form 1040", "1040s1": "Schedule 1 (Form 1040)", "1040s2": "Schedule 2 (Form 1040)", "1040s3": "Schedule 3 (Form 1040)",
    "1040sa": "Schedule A (Form 1040)", "1040sb": "Schedule B (Form 1040)", "1040sc": "Schedule C (Form 1040)",
    "1040sd": "Schedule D (Form 1040)", "1040se": "Schedule E (Form 1040)", "1040sf": "Schedule F (Form 1040)",
    "1040sse": "Schedule SE (Form 1040)", "1065": "Form 1065", "1065sd": "Schedule D (Form 1065)", "1065sk1": "Schedule K-1 (Form 1065)", "1065sk2": "Schedule K-2 (Form 1065)", "1065sk3": "Schedule K-3 (Form 1065)",
    "1120": "Form 1120", "1120s": "Form 1120-S", "1120sd": "Schedule D (Form 1120)", "1120ssk": "Schedule K (Form 1120-S)",
    "1120sm3": "Schedule M-3 (Form 1120)",
    "1125a": "Form 1125-A", "1125e": "Form 1125-E",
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
    "6765": "Form 6765",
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
# Core supporting 2025 forms mapped 2026-12-23. "1040s" is the IRS file name of Form 1040-SR and "1040sr" that of Schedule R.
TITLES.update({
    "1040s": "Form 1040-SR", "1040s1a": "Schedule 1-A (Form 1040)", "1040sei": "Schedule EIC (Form 1040)",
    "1040sh": "Schedule H (Form 1040)", "1040sj": "Schedule J (Form 1040)", "1040sr": "Schedule R (Form 1040)",
    "1040v": "Form 1040-V", "1040x": "Form 1040-X", "5329": "Form 5329", "6781": "Form 6781", "7203": "Form 7203",
    "8611": "Form 8611", "8859": "Form 8859", "8889": "Form 8889", "8993": "Form 8993",
    "8995aa": "Schedule A (Form 8995-A)", "8995ad": "Schedule D (Form 8995-A)", "8825sa": "Schedule A (Form 8825)",
    "1120sn": "Schedule N (Form 1120)", "1120ssd": "Schedule D (Form 1120-S)", "1120x": "Form 1120-X",
    "1045": "Form 1045", "1139": "Form 1139", "8810": "Form 8810", "1065x": "Form 1065-X",
})
# Niche federal 2025 forms (docs/NICHE_FORMS_INVENTORY.md). A title alone gives no screen: the map must be visually checked.
NICHE_TITLES = {
    "1041": "Form 1041", "1041sd": "Schedule D (Form 1041)", "1041sk1": "Schedule K-1 (Form 1041)", "1041es": "Form 1041-ES",
    "1041n": "Form 1041-N", "1041qft": "Form 1041-QFT", "1041t": "Form 1041-T", "1041si": "Schedule I (Form 1041)",
    "1041sj": "Schedule J (Form 1041)", "706": "Form 706", "706sr": "Schedule R (Form 706)", "706sr1": "Schedule R-1 (Form 706)",
    "706a": "Form 706-A", "706gsd": "Form 706-GS(D)", "706gsd1": "Form 706-GS(D-1)", "706gst": "Form 706-GS(T)",
    "706na": "Form 706-NA", "706qdt": "Form 706-QDT", "709": "Form 709", "709na": "Form 709-NA", "4768": "Form 4768",
    "8892": "Form 8892", "990": "Form 990", "990sa": "Schedule A (Form 990)", "990sc": "Schedule C (Form 990)",
    "990sd": "Schedule D (Form 990)", "990se": "Schedule E (Form 990)", "990sf": "Schedule F (Form 990)",
    "990sg": "Schedule G (Form 990)", "990sh": "Schedule H (Form 990)", "990si": "Schedule I (Form 990)",
    "990sj": "Schedule J (Form 990)", "990sk": "Schedule K (Form 990)", "990sl": "Schedule L (Form 990)",
    "990sm": "Schedule M (Form 990)", "990sn": "Schedule N (Form 990)", "990so": "Schedule O (Form 990)",
    "990sr": "Schedule R (Form 990)",
    "990ezb": "Schedule B (Form 990)", "990ez": "Form 990-EZ", "990pf": "Form 990-PF",
    "990t": "Form 990-T", "990tsa": "Schedule A (Form 990-T)", "8868": "Form 8868", "8282": "Form 8282", "1040nr": "Form 1040-NR",
    "1040nra": "Schedule A (Form 1040-NR)", "1040nro": "Schedule OI (Form 1040-NR)", "1040nrp": "Schedule P (Form 1040-NR)",
    "1040nrn": "Schedule NEC (Form 1040-NR)", "8840": "Form 8840", "8854": "Form 8854", "8804": "Form 8804",
    "8804sa": "Schedule A (Form 8804)", "8082": "Form 8082", "8978": "Form 8978", "1120nd": "Form 1120-ND",
    "1120pol": "Form 1120-POL", "1120sf": "Form 1120-SF", "4970": "Form 4970", "461": "Form 461", "172": "Form 172",
    "6198": "Form 6198", "4835": "Form 4835",
    "1040ss": "Form 1040-SS", "1042": "Form 1042", "1120c": "Form 1120-C", "4972": "Form 4972", "8582cr": "Form 8582-CR",
    "8621": "Form 8621", "8843": "Form 8843",
    "1120f": "Form 1120-F", "1120l": "Form 1120-L", "1120pc": "Form 1120-PC", "1120rei": "Form 1120-REIT",
    "1120ric": "Form 1120-RIC", "1120fsc": "Form 1120-FSC", "1120icd": "Form 1120-IC-DISC",
    "4626": "Form 4626", "4720": "Form 4720", "5227": "Form 5227", "5471": "Form 5471", "8865": "Form 8865",
    "3468": "Form 3468", "4136": "Form 4136", "1118": "Form 1118", "8288": "Form 8288",
    "8805": "Form 8805", "706sp": "Schedule P (Form 706)", "706spc": "Schedule PC (Form 706)",
    "1120fm3": "Schedule M-3 (Form 1120-F)", "1120lm3": "Schedule M-3 (Form 1120-L)", "1120sk2": "Schedule K-2 (Form 1120-S)",
    "1120sk3": "Schedule K-3 (Form 1120-S)", "8865sk2": "Schedule K-2 (Form 8865)",
    "8865sk3": "Schedule K-3 (Form 8865)",
}
TITLES.update(NICHE_TITLES)
_LINE_PART = re.compile(r"(\d+)")
# Lines that carry text (names, dates, codes, percentages, share counts) rather than a money amount.
_TEXT_EXACT = {
    "1065sk1": {"A", "B", "C", "E", "F", "I1", "H2.tin", "H2.name"},
    "1120ssk": {"A", "B", "C", "E", "F1", "F2.tin", "F2.name", "F3", "G", "D.begin", "D.end", "H.begin", "H.end"},
    "8949": {"name", "ssn"},
}


# Printed boxes that hold a percentage or decimal ratio (more than two decimals), so they are text on screens and print as given.
RATIO_LINES = {"8829": {"3", "7", "41"}, "6765": {"6"}, "2441": {"8"}}


def is_ratio_line(form, line):
    return line in RATIO_LINES.get(form, ())


def is_check_line(form, line):
    """True when the printed box is a check box (value "X" to check it)."""
    last = line.rsplit(".", 1)
    if re.fullmatch(r"cb\d{1,3}", line):          # generic check box key from scripts/add_all_checkboxes.py
        return True
    if form == "8949":
        return line.startswith("box.")
    if form == "990sr":
        return line.endswith((".yes", ".no"))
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
    if _text_line(form, line):
        return True
    if form == "1065sk1" and line.startswith("J."):
        return True
    if form == "990sr":
        money = (("I.", (".d", ".e")), ("III.", (".f", ".g")), ("IV.", (".f", ".g")),
                 ("V.2.", (".c",)), ("VI.", (".f", ".g")))
        return not any(line.startswith(prefix) and line.endswith(suffixes) for prefix, suffixes in money)
    return form == "8949" and line.startswith("r") and line.rsplit(".", 1)[-1] in ("a", "b", "c", "f")


@lru_cache(maxsize=None)
def _map(form):
    path = _DIR / f"{form}-{YEAR}.json"
    if not path.is_file():
        raise refuse(TITLES.get(form, str(form)), "Field map", f"No field map for form {form}.",
                     "Choose a form that has a checked field map from the form list.")
    return json.loads(path.read_text(encoding="utf-8"))


def _text_line(form, line):
    """True when the map records this numbered line as text or a count (data "text_lines", set at the visual check)."""
    try:
        listed = _map(form).get("text_lines", ())
    except ValueError:
        return False
    return any(key.split(":", 1)[1] == line for key in listed)


@lru_cache(maxsize=None)
def _captions(form):
    path = _CAPTIONS / f"{form}-{YEAR}.captions.json"
    caps = json.loads(path.read_text(encoding="utf-8")).get("captions", {}) if path.is_file() else {}
    over = _CAPTIONS / f"{form}-{YEAR}.overrides.json"      # hand-written captions win over the machine-read ones
    if over.is_file():
        caps = {**caps, **json.loads(over.read_text(encoding="utf-8")).get("captions", {})}
    return caps


def _line_key(line):
    return tuple((0, int(p), "") if p.isdigit() else (1, 0, p) for p in _LINE_PART.split(line) if p)


@lru_cache(maxsize=None)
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
    return tuple(out)


def _norm_label(label):
    return re.sub(r"\s+", " ", str(label).strip().lower().replace("\u2013", "-"))


_TITLE_TO_KEY = {_norm_label(title): key for key, title in TITLES.items()}
# Common short names used in diagnostic messages ("Schedule C", "Form 1120S").  Only
# unambiguous names are added; a bare "Schedule K-1" stays unmapped because it can be a
# 1065 or 1120-S form.
_ALIASES = {
    "form 1120s": "1120s", "form 1120-s": "1120s", "form 1040es": "1040es", "form 1040-es": "1040es",
    "schedule 1": "1040s1", "schedule 2": "1040s2", "schedule 3": "1040s3",
    "schedule a": "1040sa", "schedule b": "1040sb", "schedule c": "1040sc", "schedule d": "1040sd",
    "schedule e": "1040se", "schedule f": "1040sf", "schedule se": "1040sse", "schedule 8812": "1040s8",
    "schedule k-1 (form 1065)": "1065sk1", "form 1065 schedule k-1": "1065sk1",
    "schedule k (form 1120-s)": "1120ssk", "schedule k-1 (form 1120-s)": "1120ssk",
    "form 1120-s schedule k-1": "1120ssk",
}


def screen_key(label):
    """Return the form-screen key for a printed form/schedule label, or None if no screen matches."""
    if not isinstance(label, str):
        return None
    norm = _norm_label(label)
    if not norm:
        return None
    if norm in TITLES:
        return norm
    if norm in _TITLE_TO_KEY:
        return _TITLE_TO_KEY[norm]
    return _ALIASES.get(norm)


# Form 1120-H (2025) printed lines. The map keys page 1 widgets by position (w<n>, cb<n>), so the lines
# that the HOA diagnostics name (26a, 26c, 26d, 26e) are routed here to the widget that prints them.
HOA_FORM = "1120h"
HOA_FORM_LABEL = "Form 1120-H"
HOA_LINES = frozenset({str(n) for n in range(1, 27)} | {f"23{c}" for c in "abcdefg"} | {f"26{c}" for c in "abcde"})
HOA_NO_FIELD = frozenset({"18", "23", "26"})   # preprinted (18) or heading-only lines: nothing to type into
HOA_LINE_WIDGETS = {"26a": "w18", "26c": "w19", "26d.checking": "cb8", "26d.savings": "cb9", "26e": "w20"}


def hoa_field_name(line):
    """Entry-screen field name for a Form 1120-H line, None for a line with no fillable box.

    Refuses (ValueError) a line that is not printed on the 2025 Form 1120-H, so a bad line never reaches a wrong field.
    """
    raw = "" if line is None else re.sub(r"^line\s+", "", str(line).strip(), flags=re.IGNORECASE).lower()
    if raw in HOA_NO_FIELD:
        return None
    if raw in HOA_LINE_WIDGETS:
        widget = HOA_LINE_WIDGETS[raw]
        return field_name(HOA_FORM, 1, widget)
    if raw not in HOA_LINES:
        raise refuse(HOA_FORM_LABEL, str(line), f"Form 1120-H has no line {line!r}.",
                     "Use a line printed on the 2025 Form 1120-H (1-26, with 23a-g and 26a-e).")
    for section in sections_for(HOA_FORM):
        for field in section.fields:
            if field.line.lower() == raw:
                return field.name
    return None   # printed line with no mapped widget yet (see docs/REFUSAL_AUDIT.md)


def resolve_target(form_label, line):
    """Map a diagnostic form label and line (or field name) to (screen key, field name or None).

    Returns None when the form has no visually checked entry screen (fail closed).  When the form
    screen exists but the line is not mapped, returns (key, None) so the caller opens that form
    screen without focusing a wrong field.
    """
    key = screen_key(form_label)
    if key is None:
        return None
    try:
        if key not in available_forms():
            return None
        sections = sections_for(key)
    except ValueError:
        return None
    raw = "" if line is None else str(line).strip()
    if not raw or raw.lower() in ("n/a", "form"):
        return key, None
    for section in sections:
        for field in section.fields:
            if field.name == raw:
                return key, field.name
    candidate = re.sub(r"^line\s+", "", raw, flags=re.IGNORECASE)
    if key == HOA_FORM and candidate.lower() in HOA_LINE_WIDGETS:
        return key, hoa_field_name(candidate)
    for section in sections:
        for field in section.fields:
            if field.line.strip() == candidate:
                return key, field.name
    for section in sections:
        for field in section.fields:
            if field.line.strip().lower() == candidate.lower():
                return key, field.name
    return key, None


def field_name(form, page, line):
    return f"{form}:p{page}:{line}"


@lru_cache(maxsize=None)
def sections_for(form):
    if form not in TITLES:
        raise refuse(str(form), "Entry screen", f"Unknown form {form!r}.",
                     "Choose one of the available forms in the form list.")
    data = _map(form)
    review = data.get("review") or {}
    if review.get("status") != "visually_checked":
        raise refuse(TITLES[form], "Entry screen", f"The field map for {TITLES[form]} is not visually checked; no entry screen.",
                     "Copy the amounts onto the official form by hand.")
    caps = _captions(form)
    sections = []
    for page in review["pages"]:
        if page in NO_SCREEN_PAGES.get(form, ()):
            continue
        lines = sorted((k.split(":", 1)[1] for k in data["mapped"] if k.startswith(f"p{page}:")), key=_line_key)
        fields = tuple(EntryField(field_name(form, page, line), _field_caption(form, page, line, caps), TITLES[form], line,
                                  kind="choice" if is_check_line(form, line) else "text" if is_text_line(form, line) else "money",
                                  choices=("X",) if is_check_line(form, line) else (),
                                  required=False, allow_negative=True) for line in lines)
        if fields:
            sections.append(EntrySection(f"{form}-p{page}", f"{TITLES[form]} page {page}", fields))
    if not sections:
        raise refuse(TITLES[form], "Entry screen", f"No mapped lines on the checked pages of {TITLES[form]}.",
                     "Copy the amounts onto the official form by hand.")
    return tuple(sections)


def _position_caption(form, page, line):
    """Readable fallback for a box whose printed caption could not be extracted."""
    field = _map(form).get("mapped", {}).get(f"p{page}:{line}", "")
    parts = []
    for segment in field.split("."):
        name = segment.split("[", 1)[0]
        if name.startswith("Tabe_"):
            name = "Table_" + name[len("Tabe_"):]
        if not re.match(r"(?:Table|Row|BodyRow|Line|Column|Sch)", name):
            continue
        label = re.sub(r"_+", " ", name)
        label = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", label)
        label = re.sub(r"(?<=[A-Za-z])(?=\d)", " ", label)
        label = re.sub(r"\s+", " ", label).strip()
        if label and label not in parts:
            parts.append(label)
    where = ", ".join(parts) if parts else (f"entry box {line}" if re.fullmatch(r"[wc]\d+", line) else f"line {line}")
    return f"Page {page}, {where}"


def _field_caption(form, page, line, caps):
    """Printed caption plus the reviewed plain name and source box, when one is mapped."""
    printed = caps.get(f"p{page}:{line}", f"Line {line}").strip()
    weak = re.compile(r"Amount|No|Field \d+|Line \S+|\W*|.{0,3}")
    prefixed = re.match(r"Field \d+:\s*(.+)$", printed)
    if prefixed:
        rest = prefixed.group(1).strip()
        printed = rest if not weak.fullmatch(rest) else ""
    if not printed or weak.fullmatch(printed):
        printed = _position_caption(form, page, line)
    letter = re.match(r"\d+([a-z])$", line)
    for lead in (line, letter and letter.group(1)):       # "1z" printed as "z Add lines..." repeats the line's own letter
        if lead and printed.startswith(lead + " ") and len(printed) > len(lead) + 4:
            printed = printed[len(lead) + 1:]
    return field_sources.display_label(form, line, printed)


@lru_cache(maxsize=None)
def _search_index():
    rows = []
    for form in available_forms():
        title = TITLES[form]
        try:
            sections = sections_for(form)
        except ValueError:
            continue
        for section in sections:
            for field in section.fields:
                entry = field_sources.source_for(form, field.line)
                texts = [field.caption, title, field.line, field.name]
                if entry is not None:
                    texts.extend((entry.plain_name, entry.source, entry.box or "",
                                  entry.source_text(), " ".join(entry.aliases)))
                rows.append((form, title, field.name, field.caption, tuple(texts),
                             entry.plain_name if entry is not None else "",
                             tuple(field_sources._squash(a) for a in entry.aliases) if entry is not None else ()))
    return tuple(rows)


def find_fields(query, limit=40):
    """Search the available entry screens by plain words, source box or printed caption.

    Returns ``(form key, form title, field name, label)`` rows, best match first.  This lets
    a caller find a line by what people call it: ``find_fields("social security")``,
    ``find_fields("wages")``, ``find_fields("w-2")``, ``find_fields("retirement")``.  A blank
    query or no match returns an empty tuple.
    """
    phrase = " ".join(field_sources.query_tokens(query))
    if not phrase or limit <= 0:
        return ()
    ranked = []
    for index, (form, title, name, label, texts, plain, aliases) in enumerate(_search_index()):
        score = field_sources.score_texts(texts, query)
        if score is None:
            continue
        if plain and field_sources._squash(plain) == phrase:
            score += 40
        elif phrase in aliases:
            score += 30
        elif plain and field_sources.token_phrase_match(plain, phrase):
            score += 15
        ranked.append((-score, index, (form, title, name, label)))
    ranked.sort(key=lambda row: (row[0], row[1]))
    return tuple(row[2] for row in ranked[:limit])


# pages that are mapped for printing but have no entry screen: their values are refused by print_values
NO_SCREEN_PAGES = {"6765": (3, 4)}
SECTION_G_REFUSAL = ("Form 6765 Section G (business components, lines 49(a) to 56, pages 3-4) is not typed line by line. "
                     "Open Form 6765 and use Section G components (Alt+G); Taxora fills pages 3-4 from those entries.")


def print_values(form, values):
    """{field_name: text} from a screen -> {(page, line): '1234.50'} for the print set; blanks are skipped."""
    out = {}
    prefix = f"{form}:p"
    title = TITLES.get(form, str(form))
    for name, raw in values.items():
        if not isinstance(name, str) or not name.startswith(prefix):
            raise refuse(title, str(name) or "Field", f"{name!r} does not belong to {title}.",
                         "Use field names from this form's entry screen.")
        text = ("" if raw is None else str(raw)).strip()
        parts = name.split(":", 2)
        line = parts[2] if len(parts) == 3 else str(name)
        if not text:
            continue
        if len(parts) != 3:
            raise refuse(title, line, f"{name!r} is not a field name on {title}.",
                         "Use field names from this form's entry screen.")
        _, page, line = parts
        if form == "6765" and page in ("p3", "p4"):
            raise refuse(TITLES["6765"], line, SECTION_G_REFUSAL,
                         "Open Form 6765, enter Section G components, then print pages 3-4 from those entries.")
        if is_check_line(form, line):
            if text != "X":
                raise refuse(title, line, f"a check box takes X or nothing (got {text!r}).",
                             "Type X to check the box, or leave the box blank.")
            out[(int(page[1:]), line)] = "X"
            continue
        if is_text_line(form, line):
            if len(text) > 120 or any(ord(c) < 32 for c in text):
                raise refuse(title, line, "text must be one line of at most 120 characters.",
                             "Use one line of 120 characters or fewer.")
            out[(int(page[1:]), line)] = text
            continue
        try:
            amount = Decimal(text)
        except InvalidOperation:
            raise refuse(title, line, f"{text!r} is not an amount.",
                         "Type a number with digits only and at most two decimals, such as 1234.50.") from None
        if amount.as_tuple().exponent < -2:
            raise refuse(title, line, f"{text!r} has more than two decimals.",
                         "Round to cents; use at most two decimals.")
        out[(int(page[1:]), line)] = f"{amount:.2f}"
    return out
