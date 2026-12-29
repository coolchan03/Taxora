"""Build the unverified 2026-reference maps for Forms 8867, 5472, 8858 and 8938.

Usage: python3 scripts/build_2026_reference_maps.py [pdf-folder]

The PDF-folder defaults to references/federal/irs/2026-reference, with a fallback to the
legacy fetch location references/federal/irs/2025 where the same pinned 2026 copies may sit.
Only PDFs whose SHA-256 equals unsupported_forms.REFERENCE_SHA256 are accepted.  The maps are
written to data/pdf_field_maps_2026_reference/ with status geometry_only and explicit
usable_for_2025 false flags.  No map here is a verified 2025 form map.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import build_captions  # noqa: E402
import build_field_maps  # noqa: E402
import build_niche_maps as niche  # noqa: E402
from taxora.unsupported_forms import HEADER_WARNING, REFERENCE_SHA256  # noqa: E402

FORMS = ("8867", "5472", "8858", "8938")


def _pdf_for(folder, form):
    candidates = []
    if folder is not None:
        candidates.append(Path(folder) / f"f{form}.pdf")
    else:
        candidates += [ROOT / "references" / "federal" / "irs" / "2026-reference" / f"f{form}.pdf",
                       ROOT / "references" / "federal" / "irs" / "2025" / f"f{form}.pdf"]
    for path in candidates:
        if path.is_file():
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != REFERENCE_SHA256[form]:
                raise SystemExit(f"{path}: SHA-256 is not the pinned 2026 reference copy for Form {form}")
            return path
    raise SystemExit(f"Form {form}: pinned 2026 reference PDF not found")


def build(pdf, form):
    data = build_field_maps.build(str(pdf), form, 2025, wide=True)
    reader = build_captions.pypdf.PdfReader(str(pdf))
    caps = build_captions.captions(str(pdf), data["mapped"])
    items = niche.widgets(reader)
    used = set(data["mapped"].values())
    names = [i["field"] for i in items]
    seen = {}
    for item in items:
        seen.setdefault(item["field"], {"page": item["page"], "field": item["field"], "type": item["type"]})
    data["inventory"] = list(seen.values())
    for page in sorted({i["page"] for i in items}):
        words = build_field_maps.words(str(pdf), page)
        here = [i for i in items if i["page"] == page]
        for kind, prefix in (("/Btn", "cb"), ("/Tx", "w")):
            rest = [i for i in here if i["type"] == kind and i["field"] not in used]
            rest.sort(key=lambda i: (round(i["rect"][1] / 4), i["rect"][0]))
            for n, item in enumerate(rest, 1):
                key = f"p{page}:{prefix}{n}"
                field = item["field"]
                if kind == "/Btn" and names.count(field) > 1:
                    field = f"{field}#{item['state']}"
                data["mapped"][key] = field
                text = (niche.cb_caption if kind == "/Btn" else niche.w_caption)(page, item, items, words)
                caps[key] = (f"Check box {n}: {text[:90]}" if kind == "/Btn" else f"Field {n}: {text[:90]}").rstrip(": ")
    data["refused"] = []
    data["source"] = f"https://www.irs.gov/pub/irs-pdf/f{form}.pdf"
    data["method"] = ("positional and geometry widgets from the pinned 2026 reference PDF "
                      "(scripts/build_2026_reference_maps.py); unverified for 2025")
    data["reference_revision"] = 2026
    data["usable_for_2025"] = False
    data["review"] = {
        "status": "geometry_only",
        "pages": [],
        "note": f"{HEADER_WARNING}; positional widgets from the pinned 2026 PDF, not a visually checked 2025 map",
    }
    digest = data["sha256"]
    out_dir = ROOT / "data" / "pdf_field_maps_2026_reference"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{form}-2025.json").write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")
    (ROOT / "data" / "pdf_captions" / f"{form}-2025.captions.json").write_text(json.dumps(
        {"form": form, "year": 2025, "sha256": digest, "method": data["method"],
         "reference_revision": 2026, "usable_for_2025": False, "note": HEADER_WARNING,
         "captions": caps}, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    return len(data["mapped"])


if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else None
    for form in FORMS:
        print(form, build(_pdf_for(folder, form), form))
