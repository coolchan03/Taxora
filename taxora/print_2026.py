"""Tax year 2026 printing gate and read-only status rows.

A 2026 official PDF may be printed only when all three hold:
  1. the PDF is in the reference folder (references/federal/irs/2026/) and its SHA-256 matches the pin in
     data/irs-2026-pdf-sha256.json (a pinned 2026 revision, never a 2025 file);
  2. the field map data/pdf_field_maps/<form>-2026.json has the same SHA-256 pin;
  3. the map's review status is "visually_checked" (a geometry_only map is not printable).
Anything else is refused with a message that names the failed check and the blocker. Nothing is filled from a
2025 map, and nothing here guesses a 2026 field name.

The read-only rows describe what the 2026 individual UI may show: the computed Form 1040 results are read-only and
the print action shows the refusal message.
"""
import json
from hashlib import sha256
from pathlib import Path

from taxora.print_set import PrintSetError

ROOT = Path(__file__).resolve().parent.parent
PINS_2026 = ROOT / "data" / "irs-2026-pdf-sha256.json"
MAPS_DIR = ROOT / "data" / "pdf_field_maps"
REFERENCE_DIR = ROOT / "references" / "federal" / "irs" / "2026"

# Forms whose 2026 print is considered: those with a visually checked 2026 field map.
PRINT_FORMS_2026 = {form: f"f{form}--2026.pdf" for form in ("1040", "1040s1", "1040s2", "1040s3", "1040s8", "1040sd", "1040sse",
                                                      "6251", "8863", "8889")}


def _pins():
    data = json.loads(PINS_2026.read_text(encoding="utf-8"))
    return {f["file"]: f for f in data["files"]}


def pdf_state(form, folder=REFERENCE_DIR):
    """'not_pinned', 'missing', 'hash_mismatch' or 'verified' for the official 2026 PDF of a form."""
    file = PRINT_FORMS_2026[form]
    pin = _pins().get(file)
    if pin is None:
        return "not_pinned"
    path = Path(folder) / file
    if not path.is_file():
        return "missing"
    if sha256(path.read_bytes()).hexdigest() != pin["sha256"]:
        return "hash_mismatch"
    return "verified"


def map_state(form):
    """'no_map', 'hash_mismatch', 'geometry_only' or 'visually_checked' for the 2026 field map of a form."""
    path = MAPS_DIR / f"{form}-2026.json"
    if not path.is_file():
        return "no_map"
    data = json.loads(path.read_text(encoding="utf-8"))
    pin = _pins().get(PRINT_FORMS_2026[form])
    if pin is None or data.get("sha256") != pin["sha256"]:
        return "hash_mismatch"
    return (data.get("review") or {}).get("status", "no_review")


def refusal(form, folder=REFERENCE_DIR):
    """The refusal message for a 2026 print, or None when the form may be printed."""
    if form not in PRINT_FORMS_2026:
        return (f"2026 print for form {form} is not built: no 2026 field map exists. "
                "Do not use a 2025 map for 2026. See YEAR_2026_STATUS.md.")
    pdf = pdf_state(form, folder)
    mapping = map_state(form)
    problems = []
    if pdf == "not_pinned":
        problems.append(f"{PRINT_FORMS_2026[form]} is not pinned in data/irs-2026-pdf-sha256.json")
    elif pdf == "missing":
        problems.append(f"{PRINT_FORMS_2026[form]} is not in the reference folder (references/federal/irs/2026/)")
    elif pdf == "hash_mismatch":
        problems.append(f"{PRINT_FORMS_2026[form]} does not match its pinned SHA-256")
    if mapping == "no_map":
        problems.append(f"no 2026 field map for form {form}")
    elif mapping == "hash_mismatch":
        problems.append(f"the 2026 field map for form {form} does not match the pinned SHA-256")
    elif mapping != "visually_checked":
        problems.append(f"the 2026 field map for form {form} is {mapping}, not visually checked")
    if not problems:
        return None
    return (f"2026 Form {form} print is refused: " + "; ".join(problems) + ". "
            "The computed 2026 results stay read-only. See YEAR_2026_STATUS.md.")


def printable(form, folder=REFERENCE_DIR):
    return refusal(form, folder) is None


def require_printable(form, folder=REFERENCE_DIR):
    message = refusal(form, folder)
    if message is not None:
        raise PrintSetError(message)


def status_rows(folder=REFERENCE_DIR):
    """Read-only rows for the individual UI: one per 2026 print form, with its state and refusal (or None)."""
    rows = []
    for form in PRINT_FORMS_2026:
        message = refusal(form, folder)
        rows.append({
            "form": form,
            "pdf": PRINT_FORMS_2026[form],
            "pdf_state": pdf_state(form, folder),
            "map_state": map_state(form),
            "printable": message is None,
            "refusal": message,
            "results": "read-only",
        })
    return rows
