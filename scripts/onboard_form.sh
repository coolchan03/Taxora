#!/bin/sh
# Usage: scripts/onboard_form.sh <form id> <pdf dir>
# Builds data/pdf_field_maps/<id>-2025.json for a form not yet mapped: printed line numbers by geometry (build_field_maps.py), every other
# text widget by reading-order key p<page>:w<n> with a printed-word caption (add_region_fields.py), every check box as p<page>:cb<n>
# (add_all_checkboxes.py logic via the review-pages field). The map is written geometry_only; mark it visually_checked only after a person
# has rendered it (scripts/fill_check.py) and looked at every page.
set -e
ID="$1"; D="$2"; R="$(cd "$(dirname "$0")/.." && pwd)"
PDF="$D/f$ID--2025.pdf"; OUT="$R/data/pdf_field_maps/$ID-2025.json"; CAP="$R/data/pdf_captions/$ID-2025.captions.json"
python3 -I "$R/scripts/build_field_maps.py" "$PDF" "$ID" 2025 > "$OUT"
python3 -I - "$OUT" "$PDF" <<'PY'
import json, sys, pypdf
out, pdf = sys.argv[1:3]
d = json.load(open(out))
d["source"] = f"https://www.irs.gov/pub/irs-prior/f{d['form']}--2025.pdf"
d["review"] = {"status": "geometry_only", "pages": [], "note": "not yet visually inspected"}
d["refused"] = []
json.dump(d, open(out, "w"), indent=2, sort_keys=True)
print(d["form"], "pages", len(pypdf.PdfReader(pdf).pages), "lines", len(d["mapped"]))
PY
PAGES=$(python3 -I -c "import pypdf,sys; print(len(pypdf.PdfReader(sys.argv[1]).pages))" "$PDF")
p=1
while [ "$p" -le "$PAGES" ]; do
  python3 -I "$R/scripts/add_region_fields.py" "$PDF" "$p" w 0 2000 "$OUT" "$OUT" "$CAP" >/dev/null
  p=$((p+1))
done
