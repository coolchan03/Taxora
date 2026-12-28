"""Rebuild the 2025 Forms 1045 and 1139 maps with semantic claim and column keys.

Run after scripts/build_niche_maps.py has written the geometry maps from the pinned PDFs.
The printed row labels and column headings were looked at on the rendered pages (2026-12-25).
"""
import hashlib
import json
import re
from pathlib import Path

import pypdf

ROOT = Path(__file__).resolve().parent.parent if (Path.cwd() / "data").exists() else Path("/workspace/chats/b798eff3819f3645a9905cb9")
PDFS = ROOT / "references" / "federal" / "irs" / "2025"
MAPS = ROOT / "data" / "pdf_field_maps"
CAPS = ROOT / "data" / "pdf_captions"

LINES_1045 = {
    "10": "NOL deduction after carryback", "11": "Adjusted gross income", "12": "Deductions",
    "13": "Subtract line 12 from line 11", "14": "Exemptions", "15": "Taxable income. Line 13 minus line 14",
    "16": "Income tax", "17": "Excess advance payment(s) for premium tax credit",
    "18": "Alternative minimum tax", "19": "Add lines 16 through 18", "20": "General business credit",
    "21": "Net premium tax credit and child tax credit", "22": "Other credits",
    "23": "Total credits. Add lines 20 through 22", "24": "Subtract line 23 from line 19",
    "25": "Self-employment tax", "26": "Additional Medicare tax", "27": "Net investment income tax",
    "29": "Other taxes", "30": "Total tax. Add lines 24 through 29",
    "31": "Enter the amount from the after carryback column on line 30",
    "32": "Decrease in tax. Line 30 minus line 31",
}
CLAIMS_1045 = {"1a": "Net operating loss (NOL) (Form 172)", "1b": "Unused general business credit",
               "1c": "Net section 1256 contracts loss"}
LINES_1139 = {
    "11": "Taxable income from tax return", "12": "Capital loss carryback",
    "13": "Subtract line 12 from line 11", "14": "NOL deduction",
    "15": "Taxable income. Subtract line 14 from line 13", "16": "Income tax",
    "17": "Alternative minimum tax", "18": "Base erosion minimum tax", "19": "Add lines 16 through 18",
    "20": "General business credit", "21": "Other credits", "22": "Total credits. Add lines 20 and 21",
    "23": "Subtract line 22 from line 19", "24": "Personal holding company tax", "25": "Other taxes",
    "26": "Total tax liability. Add lines 23 through 25",
    "27": "Enter amount from after carryback column on line 26",
    "28": "Decrease in tax. Subtract line 27 from line 26",
}
CLAIMS_1139 = {"1a": "Net operating loss (NOL)", "1b": "Net capital loss",
               "1c": "Unused general business credit", "1d": "Other"}
ROW_RANGE = {"1045": (10, 32), "1139": (11, 28)}
CLAIM_FIELDS = {
    "1045": {"1a": "f1_13[0]", "1b": "f1_14[0]", "1c": "f1_15[0]"},
    "1139": {"1a": "f1_11[0]", "1b": "f1_12[0]", "1c": "f1_13[0]", "1d": "f1_14[0]"},
}
SINGLE = {"1045": ("33", "f2_85[0]"), "1139": ("29", "f2_115[0]")}
COL_KEYS = ("y1b", "y1a", "y2b", "y2a", "y3b", "y3a")


def widgets(pdf):
    reader = pypdf.PdfReader(str(pdf))
    out = {}
    for pi, page in enumerate(reader.pages, 1):
        annots = page.get("/Annots")
        for a in (annots.get_object() if annots is not None else []):
            w = a.get_object()
            if w.get("/Subtype") != "/Widget":
                continue
            parts, node = [], w
            while node is not None:
                node = node.get_object()
                if node.get("/T") is not None:
                    parts.append(str(node["/T"]))
                node = node.get("/Parent")
            full = ".".join(reversed(parts))
            x0, y0, x1, y1 = [float(v) for v in w["/Rect"]]
            out[full] = {"page": pi, "x": x0, "y": y1, "leaf": full.rsplit(".", 1)[-1]}
    return out


def rebuild(form, lines, claims):
    pdf = PDFS / f"f{form}--2025.pdf"
    data = json.loads((MAPS / f"{form}-2025.json").read_text())
    caps = json.loads((CAPS / f"{form}-2025.captions.json").read_text())
    assert hashlib.sha256(pdf.read_bytes()).hexdigest() == data["sha256"]
    ws = widgets(pdf)
    by_leaf = {}
    for full, info in ws.items():
        by_leaf.setdefault(info["leaf"], []).append(full)
    lo, hi = ROW_RANGE[form]
    removed = set()
    for full in ws:
        m = re.search(r"\.Row(\d+)\[0\]\.", full)
        if m and lo <= int(m.group(1)) <= hi:
            removed.add(full)
    for leaf in list(CLAIM_FIELDS[form].values()) + [SINGLE[form][1]]:
        matches = by_leaf.get(leaf, [])
        assert len(matches) == 1, (form, leaf, matches)
        removed.add(matches[0])
    mapped = {k: v for k, v in data["mapped"].items() if v not in removed}
    captions = {k: v for k, v in caps["captions"].items() if k in mapped}
    # Claim boxes and the single claim-of-right box.
    for key, leaf in CLAIM_FIELDS[form].items():
        full = by_leaf[leaf][0]
        page = ws[full]["page"]
        mapped[f"p{page}:{key}"] = full
        captions[f"p{page}:{key}"] = f"Line {key} {claims[key]}"
    key, leaf = SINGLE[form]
    full = by_leaf[leaf][0]
    page = ws[full]["page"]
    mapped[f"p{page}:{key}"] = full
    label = ("Overpayment of tax due to a claim of right adjustment under section 1341(b)(1)" if form == "1045"
             else "Overpayment of tax due to a claim of right adjustment under section 1341(b)(1)")
    captions[f"p{page}:{key}"] = f"Line {key} {label}"
    # Table rows: six boxes left to right for years 1-3, before/after.
    rows = {}
    for full, info in ws.items():
        m = re.search(r"\.Row(\d+)\[0\]\.", full)
        if m and lo <= int(m.group(1)) <= hi:
            rows.setdefault((info["page"], int(m.group(1))), []).append((info["x"], full))
    for (page, line), cells in sorted(rows.items()):
        cells.sort()
        assert len(cells) == 6, (form, line, len(cells))
        if form == "1045" and line == 28:          # reserved for future use
            continue
        if line == hi and form == "1139" or line == 32 and form == "1045":
            picks = [(cells[i][1], COL_KEYS[i]) for i in (0, 2, 4)]   # before only
        elif line == hi - 1 and form == "1045" or line == 27 and form == "1139":
            picks = [(cells[i][1], COL_KEYS[i]) for i in (1, 3, 5)]   # after only
        else:
            picks = [(cells[i][1], COL_KEYS[i]) for i in range(6)]
        for full, col in picks:
            mapped[f"p{page}:{line}.{col}"] = full
            side = "before" if col.endswith("b") else "after"
            year = col[1]
            captions[f"p{page}:{line}.{col}"] = f"Line {line}, year {year} {side} carryback - {lines[str(line)]}"
    data["mapped"] = dict(sorted(mapped.items()))
    data["review"] = {
        "status": "visually_checked", "pages": [1, 2],
        "note": "rendered pages looked at 2026-12-25; claim lines and computation table rows/columns checked against the printed form (row widgets read from the 2025 PDF)",
    }
    data["method"] = ("semantic claim and year-column keys from printed row/column widget positions; header and other boxes by position (scripts/build_1045_1139_maps.py)")
    (MAPS / f"{form}-2025.json").write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")
    caps["captions"] = dict(sorted(captions.items()))
    caps["method"] = data["method"]
    (CAPS / f"{form}-2025.captions.json").write_text(json.dumps(caps, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    print(form, "mapped", len(data["mapped"]))


if __name__ == "__main__":
    rebuild("1045", LINES_1045, CLAIMS_1045)
    rebuild("1139", LINES_1139, CLAIMS_1139)
