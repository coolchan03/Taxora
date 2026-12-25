"""Render each widget page of a map filled with its own line keys, two pages per image, for the visual check.

Usage: python3 scripts/render_map.py <pdf> <map.json> <out prefix> [dpi]
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pypdf
from PIL import Image

pdf, mapfile, prefix = sys.argv[1:4]
dpi = sys.argv[4] if len(sys.argv) > 4 else "80"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from taxora.pdf_fill import _draw_checks  # noqa: E402

data = json.load(open(mapfile))
writer = pypdf.PdfWriter()
writer.append(pypdf.PdfReader(pdf))
pages = sorted({int(k.split(":")[0][1:]) for k in data["mapped"]})
for number in pages:
    boxes = {field for key, field in data["mapped"].items() if key.startswith(f"p{number}:cb")}
    _draw_checks(writer, writer.pages[number - 1], boxes)
    values = {field: key.split(":", 1)[1] for key, field in data["mapped"].items()
              if key.startswith(f"p{number}:") and ":cb" not in key}
    if values:
        writer.update_page_form_field_values(writer.pages[number - 1], values, auto_regenerate=False, flatten=True)
with tempfile.TemporaryDirectory() as tmp:
    writer.write(f"{tmp}/f.pdf")
    images = []
    try:
        for number in pages:
            subprocess.run(["pdftoppm", "-r", dpi, "-f", str(number), "-l", str(number), "-png", "-singlefile",
                            f"{tmp}/f.pdf", f"{tmp}/p{number}"], check=True)
            images.append((number, Image.open(f"{tmp}/p{number}.png").convert("RGB")))
    except FileNotFoundError:
        import pypdfium2 as pdfium
        doc = pdfium.PdfDocument(f"{tmp}/f.pdf")
        for number in pages:
            images.append((number, doc[number - 1].render(scale=int(dpi) / 72).to_pil().convert("RGB")))
    for i in range(0, len(images), 2):
        pair = images[i:i + 2]
        sheet = Image.new("RGB", (sum(im.width for _, im in pair), max(im.height for _, im in pair)), "white")
        x = 0
        for _, im in pair:
            sheet.paste(im, (x, 0))
            x += im.width
        out = f"{prefix}-p{'-'.join(str(n) for n, _ in pair)}.png"
        sheet.save(out)
        print(out)
