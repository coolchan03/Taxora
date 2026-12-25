"""Schedule O (Form 990) 2025 supplemental explanation builder.

Sources (pinned, verified against the local references PDFs):
  f990so.pdf  (Rev. December 2024), field names f1_1 (name), f1_2 (EIN), f1_3 (narrative);
  i990so.pdf  (Rev. December 2024), "Continuous-use form and instructions ... use these
              instructions for tax year 2024 and subsequent years until a superseding revision".
The instructions list the Form 990 and Form 990-EZ questions that need a Schedule O explanation.
This module validates reviewed entries by reference (part and line), requires the entries the caller
passes as required, orders them by form part and line, refuses Social Security numbers (the schedule
is public), and builds the narrative text and the three official PDF field values.

Refused (ValueError): an unreviewed input set; an unknown form; a malformed reference; a blank
explanation; a duplicate reference; a missing required explanation; a Social Security number in the
text; a Part IX line 11g or 24e explanation that does not give a dollar amount; an amended-return
entry missing when the amended-return box is checked; a malformed or empty organization name or EIN.

Not built: PDF filling (no field map for Schedule O), continuation-page pagination, and automatic
derivation of the required reference list from every Form 990 part.
"""
import re
from .diagnostics import refuse

FORM_990 = "990"
FORM_990EZ = "990-EZ"

# Form 990 references from i990so.pdf pages 1-2 (part, line key and printed topic).
FORM_990_REFERENCES = (
    ("Part III line 2", "Yes on program service accomplishments line 2"),
    ("Part III line 3", "Yes on program service accomplishments line 3"),
    ("Part III line 4d", "other program services"),
    ("Part V line 3b", "No on Form 990-T filing"),
    ("Part V line 13a", "Yes or No on line 13a"),
    ("Part V line 14b", "No on Form 720 filing"),
    ("Part VI line 1a voting rights", "material differences in voting rights"),
    ("Part VI line 1a delegation", "delegation of governing board authority"),
    ("Part VI line 2", "Yes on line 2"),
    ("Part VI line 3", "Yes on line 3"),
    ("Part VI line 4", "Yes on line 4"),
    ("Part VI line 5", "Yes on line 5"),
    ("Part VI line 6", "Yes on line 6"),
    ("Part VI line 7a", "Yes on line 7a"),
    ("Part VI line 7b", "Yes on line 7b"),
    ("Part VI line 8a", "No on line 8a"),
    ("Part VI line 8b", "No on line 8b"),
    ("Part VI line 9", "Yes on line 9"),
    ("Part VI line 10b", "No on line 10b"),
    ("Part VI line 11b", "process for review of Form 990"),
    ("Part VI line 12c", "Yes on line 12c"),
    ("Part VI line 15a", "process for determining compensation"),
    ("Part VI line 15b", "process for determining compensation"),
    ("Part VI line 18", "why the Other box was checked or no document was made publicly available"),
    ("Part VI line 19", "public disclosure of documents"),
    ("Part VII related organization partial year", "related organization reporting period"),
    ("Part VII related organization efforts", "reasonable efforts to obtain compensation information"),
    ("Part IX line 11g", "other fees for services, type and amount of each expense"),
    ("Part IX line 24e", "all other expenses, type and amount of each expense"),
    ("Part XI line 9", "other changes in net assets or fund balances"),
    ("Part XII line 1", "change in accounting method or Other method"),
    ("Part XII line 2c", "change in oversight or selection process"),
    ("Part XII line 3b", "No on line 3b"),
)

# Form 990-EZ references from i990so.pdf page 2.
FORM_990EZ_REFERENCES = (
    ("Part I line 8", "other revenue description"),
    ("Part I line 10", "list of grants and similar amounts paid"),
    ("Part I line 16", "other expenses description"),
    ("Part I line 20", "other changes in net assets or fund balances"),
    ("Part II line 24", "other assets description"),
    ("Part II line 26", "total liabilities description"),
    ("Part III line 31", "other program services description"),
    ("Part V line 33", "Yes on line 33"),
    ("Part V line 34", "Yes on line 34"),
    ("Part V line 35b", "why unrelated business gross income was not reported on Form 990-T"),
    ("Part V line 44d", "No on line 44d"),
)

AMENDED_REFERENCE = "Heading item B amended return"
REFERENCES = {FORM_990: dict(FORM_990_REFERENCES), FORM_990EZ: dict(FORM_990EZ_REFERENCES)}
_ORDER = {f: {ref: i for i, (ref, _) in enumerate(refs)}
          for f, refs in ((FORM_990, FORM_990_REFERENCES), (FORM_990EZ, FORM_990EZ_REFERENCES))}
_ORDER[FORM_990][AMENDED_REFERENCE] = -1
_ORDER[FORM_990EZ][AMENDED_REFERENCE] = -1
ALIASES = {AMENDED_REFERENCE.lower(): AMENDED_REFERENCE,
           "heading item b amended return": AMENDED_REFERENCE,
           "amended return": AMENDED_REFERENCE}
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8,
         "IX": 9, "X": 10, "XI": 11, "XII": 12}
REFERENCE_RE = re.compile(r"^Part ([IVX]+) lines? ([0-9]+[a-z]?)( .*)?$", re.IGNORECASE)
SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
DOLLAR_RE = re.compile(r"\$\s?\d[\d,]*(?:\.\d{2})?|\b\d[\d,]*\.\d{2}\b")
EIN_RE = re.compile(r"^\d{2}-\d{7}$")


def _canonical(text):
    return " ".join(text.strip().replace(",", " ").split()).lower()


_CANON = {}
for _form, _refs in REFERENCES.items():
    for _ref in _refs:
        _CANON.setdefault(_canonical(_ref), []).append((_form, _ref))
_KNOWN = {f: {_canonical(r): r for r in refs} for f, refs in REFERENCES.items()}


def normalize_reference(form, reference):
    """Return the canonical printed-style reference for a form, or raise ValueError."""
    if form not in REFERENCES:
        raise refuse('Form 990', 'n/a', "Schedule O supports Form 990 and Form 990-EZ only.", "Schedule O supports Form 990 and Form 990-EZ only.")
    if not isinstance(reference, str) or not reference.strip():
        raise refuse('Form 990', 'n/a', "Schedule O needs a reference to the form part and line.", "Schedule O needs a reference to the form part and line.")
    cleaned = " ".join(reference.strip().replace(",", " ").split())
    low = cleaned.lower()
    if low in ALIASES:
        return ALIASES[low]
    # Accept a leading form name ("Form 990, Part VI, Line 2" or "Form 990-EZ Part V Line 33").
    m = re.match(r"^(?:Form\s+)?(990-EZ|990)\s*,?\s*(.*)$", cleaned, re.IGNORECASE)
    if m:
        if m.group(1).upper() != form.upper():
            raise refuse('Form 990', 'n/a', f"Schedule O reference {reference!r} names Form {m.group(1)}, not Form {form}.", f"Schedule O reference {reference!r} names Form {m.group(1)}, not Form {form}.")
        cleaned = m.group(2).strip()
    low = _canonical(cleaned)
    candidates = _CANON.get(low, [])
    match = [ref for f, ref in candidates if f == form]
    if match:
        return match[0]
    # A known reference followed only by a parenthetical or dash note keeps the known key.
    for key, ref in sorted(_KNOWN[form].items(), key=lambda item: -len(item[0])):
        if low.startswith(key) and low[len(key):].lstrip().startswith(("(", "-")):
            return ref
    if low == _canonical(AMENDED_REFERENCE):
        return AMENDED_REFERENCE
    m = REFERENCE_RE.match(cleaned)
    if not m:
        raise refuse('Form 990', '2', f"Schedule O reference {reference!r} must name a part and line, for example "
                         "'Part VI line 2'.", f"Schedule O reference {reference!r} must name a part and line, for example "
                         "'Part VI line 2'.")
    part, line = m.group(1).upper(), m.group(2)
    if part not in ROMAN or not (1 <= ROMAN[part] <= (12 if form == FORM_990 else 5)):
        raise refuse('Form 990', 'n/a', f"Schedule O reference {reference!r} names a part that Form {form} does not have.", f"Schedule O reference {reference!r} names a part that Form {form} does not have.")
    # Other narrative is allowed for a specific part and line; keep a clean canonical label.
    suffix = (m.group(3) or "").strip().lower()
    ref = f"Part {part} line {line}" + (f" {suffix}" if suffix else "")
    return ref


def _validate_text(reference, text):
    if not isinstance(text, str):
        raise refuse('Form 990', 'n/a', f"Schedule O explanation for {reference} must be text.", f"Schedule O explanation for {reference} must be text.")
    value = " ".join(text.replace("\r\n", "\n").replace("\r", "\n").split())
    if not value:
        raise refuse('Form 990', 'n/a', f"Schedule O explanation for {reference} is blank.", f"Schedule O explanation for {reference} is blank.")
    if SSN_RE.search(value):
        raise refuse('Form 990', 'n/a', "Schedule O is open to public inspection; remove the Social Security number.", "Schedule O is open to public inspection; remove the Social Security number.")
    if reference in ("Part IX line 11g", "Part IX line 24e") and not DOLLAR_RE.search(value):
        raise refuse('Form 990', 'n/a', f"Schedule O explanation for {reference} must give the type and dollar amount "
                         "of each expense included on the line.", f"Schedule O explanation for {reference} must give the type and dollar amount "
                         "of each expense included on the line.")
    return value


def _sort_key(form, reference):
    known = _ORDER[form].get(reference)
    if known is not None:
        return (0, known, reference)
    m = REFERENCE_RE.match(reference)
    return (1, ROMAN.get(m.group(1).upper(), 99) if m else 99,
            int(re.sub(r"[^0-9].*$", "", m.group(2))) if m else 0, reference)


def schedule_o(*, form, entries, required=(), name=None, ein=None, amended_return=False, reviewed):
    """Build the reviewed Schedule O narrative.

    entries: mapping or list of (reference, text) pairs, keyed by form part and line.
    required: references that must have text (for example the triggers returned by another part).
    name/ein: organization identity for the official PDF fields (optional here, validated when given).
    """
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Schedule O requires an explicitly reviewed input set.", "Schedule O requires an explicitly reviewed input set.")
    if form not in REFERENCES:
        raise refuse('Form 990', 'n/a', "Schedule O supports Form 990 and Form 990-EZ only.", "Schedule O supports Form 990 and Form 990-EZ only.")
    if isinstance(entries, dict):
        items = list(entries.items())
    elif isinstance(entries, (list, tuple)):
        items = []
        for row in entries:
            if not isinstance(row, (list, tuple)) or len(row) != 2:
                raise refuse('Form 990', 'n/a', "Schedule O entries must be reference and text pairs.", "Schedule O entries must be reference and text pairs.")
            items.append((row[0], row[1]))
    else:
        raise refuse('Form 990', 'n/a', "Schedule O entries must be a mapping or a list of reference and text pairs.", "Schedule O entries must be a mapping or a list of reference and text pairs.")
    built = {}
    for reference, text in items:
        ref = normalize_reference(form, reference)
        if ref in built:
            raise refuse('Form 990', 'n/a', f"Schedule O has more than one entry for {ref}; combine them into one entry.", f"Schedule O has more than one entry for {ref}; combine them into one entry.")
        built[ref] = _validate_text(ref, text)
    if isinstance(required, str) or any(not isinstance(r, str) for r in required):
        raise refuse('Form 990', 'n/a', "Schedule O required references must be a list of reference strings.", "Schedule O required references must be a list of reference strings.")
    for reference in required:
        ref = normalize_reference(form, reference)
        if ref not in built:
            raise refuse('Form 990', 'n/a', f"Schedule O is missing the required explanation for {ref}.", f"Schedule O is missing the required explanation for {ref}.")
    if amended_return is True and AMENDED_REFERENCE not in built:
        raise refuse('Form 990', 'n/a', "The amended-return box is checked: Schedule O must list each amended part or schedule and line.", "The amended-return box is checked: Schedule O must list each amended part or schedule and line.")
    if name is not None:
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
            raise refuse('Form 990', 'n/a', "Schedule O organization name must be nonblank text of at most 100 characters.", "Schedule O organization name must be nonblank text of at most 100 characters.")
        name = " ".join(name.split())
    if ein is not None:
        if not isinstance(ein, str) or not EIN_RE.match(ein.strip()):
            raise refuse('Form 990', 'n/a', "Schedule O employer identification number must have the form NN-NNNNNNN.", "Schedule O employer identification number must have the form NN-NNNNNNN.")
        ein = ein.strip()
    rows = [{"reference": ref, "text": built[ref]}
            for ref in sorted(built, key=lambda r: _sort_key(form, r))]
    for i, row in enumerate(rows, start=1):
        row["number"] = i
    header = f"Form {form}"
    paragraphs = [f"{header}, {row['reference']}: {row['text']}" for row in rows]
    text = "\n\n".join(paragraphs)
    return {"form": form, "version": "2025.US.990SO.1", "entries": rows, "count": len(rows),
            "text": text, "required": tuple(normalize_reference(form, r) for r in required),
            "pdf_fields": {"f1_1": name or "", "f1_2": ein or "", "f1_3": text},
            "source": "f990so.pdf and i990so.pdf (Rev. December 2024, continuous use)"}


def pdf_fields(*, form, entries, name, ein, required=(), amended_return=False, reviewed):
    """Return the three official Schedule O field values (f1_1 name, f1_2 EIN, f1_3 narrative)."""
    result = schedule_o(form=form, entries=entries, required=required, name=name, ein=ein,
                        amended_return=amended_return, reviewed=reviewed)
    if not result["pdf_fields"]["f1_1"] or not result["pdf_fields"]["f1_2"]:
        raise refuse('Form 990', 'n/a', "Schedule O PDF fields need both the organization name and the EIN.", "Schedule O PDF fields need both the organization name and the EIN.")
    return result["pdf_fields"]
