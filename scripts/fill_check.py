"""Fill every mapped field of a generated map with its own line label so the pages can be inspected by eye.

Usage: python3 -I scripts/fill_check.py <pdf> <map.json> <out.pdf>
"""
import json
import sys

import pypdf

pdf, mapfile, out = sys.argv[1:4]
data = json.load(open(mapfile))
reader = pypdf.PdfReader(pdf)
writer = pypdf.PdfWriter()
writer.append(reader)
for pi, page in enumerate(writer.pages):
    vals = {}
    for key, field in data["mapped"].items():
        if key.startswith(f"p{pi + 1}:"):
            vals[field.rsplit(".", 1)[-1]] = key.split(":", 1)[1]
    if vals:
        writer.update_page_form_field_values(page, vals, auto_regenerate=False)
writer.set_need_appearances_writer(True)
writer.write(out)
