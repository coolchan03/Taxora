"""Build the 2026 calculator/schedule field maps from the pinned 2026 PDFs.

The maps are keyed by printed line numbers.  Where the 2026 PDF kept the same
widget names and page order as the visually checked 2025 map, the key is
checked against the 2026 widget inventory and copied; where the 2026 form
changed its widget names or line layout, the line is keyed explicitly from
the printed 2026 form face.  A map is written with review.status
"pending_visual_check"; scripts/render_2026_calc_maps.py renders each map
filled with its own keys and the status is changed to "visually_checked"
only after the rendered pages have been looked at.

Usage: python3 scripts/build_2026_calc_maps.py
"""
import hashlib
import json
from pathlib import Path

import pypdf

ROOT = Path(__file__).resolve().parent.parent
PDFS = ROOT / "references" / "federal" / "irs" / "2026"
MAPS = ROOT / "data" / "pdf_field_maps"
PINS = ROOT / "data" / "irs-2026-pdf-sha256.json"

PDF_NAMES = {
    "2441": "f2441", "461": "f461", "4835": "f4835", "4970": "f4970", "5329": "f5329",
    "8582": "f8582", "8829": "f8829", "8839": "f8839", "1040sb": "f1040sb",
    "1040sc": "f1040sc", "1040se": "f1040se", "1040sf": "f1040sf",
    "1040sei": "f1040sei", "8801": "f8801", "8941": "f8941",
}


def inventory(pdf):
    reader = pypdf.PdfReader(str(pdf))
    items = []
    for pi, page in enumerate(reader.pages):
        for annot in page.get("/Annots", []) or []:
            a = annot.get_object()
            if a.get("/Subtype") != "/Widget":
                continue
            parts, node = [], a
            while node is not None:
                node = node.get_object()
                if node.get("/T") is not None:
                    parts.append(str(node["/T"]))
                node = node.get("/Parent")
            full = ".".join(reversed(parts))
            ft = a.get("/FT") or (a.get("/Parent").get_object().get("/FT") if a.get("/Parent") else None)
            items.append({"page": pi + 1, "field": full, "type": str(ft)})
    return items


def field_pages(items):
    return {(i["field"].split("#")[0], i["page"]) for i in items}


def reusable_2025(form, items):
    """Old numeric line keys whose 2025 widget name still exists on the same 2026 page."""
    old = json.loads((MAPS / f"{form}-2025.json").read_text())
    pages = field_pages(items)
    out = {}
    for key, field in old["mapped"].items():
        line = key.split(":", 1)[1]
        if line.startswith(("w", "cb", "text")):
            continue
        page = int(key.split(":")[0][1:])
        base = field.split("#")[0]
        if (base, page) in pages:
            out[key] = field
    return out


def explicit(form, items, by_key):
    """Map {page:line: (page, leaf_field)} to full field names, checking the inventory."""
    by_field = {}
    for i in items:
        by_field.setdefault(i["field"].split("#")[0].rsplit(".", 1)[-1], []).append(i["field"])
    pages = field_pages(items)
    out = {}
    for line, (page, field) in by_key.items():
        cand = by_field.get(field, [])
        if len(cand) != 1:
            raise SystemExit(f"{form} p{page}:{line}: field {field} has {len(cand)} matches in 2026 inventory")
        full = cand[0]
        if (full, page) not in pages:
            raise SystemExit(f"{form} p{page}:{line}: field {full} is not on page {page}")
        key = line if line.startswith("p") and ":" in line else f"p{page}:{line}"
        out[key] = full
    return out


def coord_2025(form, items, old_pdf=None):
    """Copy a 2025 key to the 2026 widget at the same page, type and rectangle."""
    oldmap = json.loads((MAPS / f"{form}-2025.json").read_text())
    wd = PDFS.parent / "2025" / f"{PDF_NAMES[form]}--2025.pdf"
    if old_pdf is not None:
        wd = Path(old_pdf)
    reader = pypdf.PdfReader(str(wd))
    old_rect = {}
    for pi, page in enumerate(reader.pages):
        for annot in page.get("/Annots", []) or []:
            a = annot.get_object()
            if a.get("/Subtype") != "/Widget":
                continue
            parts, node = [], a
            while node is not None:
                node = node.get_object()
                if node.get("/T") is not None:
                    parts.append(str(node["/T"]))
                node = node.get("/Parent")
            full = ".".join(reversed(parts))
            ft = str(a.get("/FT") or (a.get("/Parent").get_object().get("/FT") if a.get("/Parent") else ""))
            old_rect[full.split("#")[0]] = (pi + 1, ft, tuple(round(float(x), 1) for x in a["/Rect"]))
    new_rect = {}
    reader = pypdf.PdfReader(str(PDFS / f"{PDF_NAMES[form]}--2026.pdf"))
    for pi, page in enumerate(reader.pages):
        for annot in page.get("/Annots", []) or []:
            a = annot.get_object()
            if a.get("/Subtype") != "/Widget":
                continue
            parts, node = [], a
            while node is not None:
                node = node.get_object()
                if node.get("/T") is not None:
                    parts.append(str(node["/T"]))
                node = node.get("/Parent")
            full = ".".join(reversed(parts))
            ft = str(a.get("/FT") or (a.get("/Parent").get_object().get("/FT") if a.get("/Parent") else ""))
            new_rect.setdefault((pi + 1, ft, tuple(round(float(x), 1) for x in a["/Rect"])), []).append(full)
    out = {}
    for key, field in oldmap["mapped"].items():
        old = old_rect.get(field.split("#")[0])
        if old is None:
            continue
        cand = new_rect.get(old, [])
        if len(cand) == 1:
            out[key] = cand[0]
    return out


def mapping_for(form, items):
    if form == "1040sei":
        old = json.loads((MAPS / "1040sei-2025.json").read_text())
        pages = field_pages(items)
        return {k: v for k, v in old["mapped"].items()
                if (v.split("#")[0], int(k.split(":")[0][1:])) in pages}
    if form == "5329":
        m = {
            "p1:1": (1, "f1_11[0]"), "p1:2": (1, "f1_13[0]"), "p1:3": (1, "f1_14[0]"),
            "p1:4": (1, "f1_15[0]"), "p1:5": (1, "f1_16[0]"), "p1:6": (1, "f1_17[0]"),
            "p1:7": (1, "f1_18[0]"), "p1:8": (1, "f1_19[0]"), "p1:9": (1, "f1_20[0]"),
            "p1:10": (1, "f1_21[0]"), "p1:11": (1, "f1_22[0]"), "p1:12": (1, "f1_23[0]"),
            "p1:13": (1, "f1_24[0]"), "p1:14": (1, "f1_25[0]"), "p1:15": (1, "f1_26[0]"),
            "p1:16": (1, "f1_27[0]"), "p1:17": (1, "f1_28[0]"), "p1:18": (1, "f1_29[0]"),
            "p1:19": (1, "f1_30[0]"), "p1:20": (1, "f1_31[0]"), "p1:21": (1, "f1_32[0]"),
            "p1:22": (1, "f1_33[0]"), "p1:23": (1, "f1_34[0]"), "p1:24": (1, "f1_35[0]"),
            "p1:25": (1, "f1_36[0]"),
            "p3:52a": (3, "f3_1[0]"), "p3:52b": (3, "f3_2[0]"), "p3:53a": (3, "f3_3[0]"),
            "p3:53b": (3, "f3_4[0]"), "p3:54a": (3, "f3_5[0]"), "p3:54b": (3, "f3_6[0]"),
            "p3:55": (3, "f3_7[0]"), "p3:56": (3, "f3_8[0]"), "p3:57": (3, "f3_9[0]"),
            "p3:58": (3, "f3_10[0]"), "p3:59": (3, "f3_11[0]"), "p3:60": (3, "f3_12[0]"),
            "p3:61": (3, "f3_13[0]"), "p3:62": (3, "f3_14[0]"), "p3:63": (3, "f3_15[0]"),
        }
        old = reusable_2025(form, items)
        m.update({k: (int(k.split(":")[0][1:]), v.rsplit(".", 1)[-1]) for k, v in old.items()
                  if k.startswith("p2:")})
        return explicit(form, items, m)
    if form == "4835":
        return explicit(form, items, {
            "p1:1": (1, "f1_4[0]"), "p1:2a": (1, "f1_5[0]"), "p1:2b": (1, "f1_6[0]"),
            "p1:3a": (1, "f1_7[0]"), "p1:3b": (1, "f1_8[0]"), "p1:4a": (1, "f1_9[0]"),
            "p1:4b": (1, "f1_10[0]"), "p1:4c": (1, "f1_11[0]"), "p1:5a": (1, "f1_12[0]"),
            "p1:5b": (1, "f1_13[0]"), "p1:5d": (1, "f1_14[0]"), "p1:6": (1, "f1_15[0]"),
            "p1:7": (1, "f1_16[0]"), "p1:8": (1, "f1_17[0]"), "p1:9": (1, "f1_18[0]"),
            "p1:10": (1, "f1_19[0]"), "p1:11": (1, "f1_20[0]"), "p1:12": (1, "f1_21[0]"),
            "p1:13": (1, "f1_22[0]"), "p1:14": (1, "f1_23[0]"), "p1:15": (1, "f1_24[0]"),
            "p1:16": (1, "f1_25[0]"), "p1:17": (1, "f1_26[0]"), "p1:18": (1, "f1_27[0]"),
            "p1:19a": (1, "f1_28[0]"), "p1:19b": (1, "f1_29[0]"), "p1:19c": (1, "f1_30[0]"),
            "p1:20": (1, "f1_31[0]"), "p1:21": (1, "f1_32[0]"), "p1:22a": (1, "f1_33[0]"),
            "p1:22b": (1, "f1_34[0]"), "p1:23": (1, "f1_35[0]"), "p1:24": (1, "f1_36[0]"),
            "p1:25": (1, "f1_37[0]"), "p1:26": (1, "f1_38[0]"), "p1:27": (1, "f1_39[0]"),
            "p1:28": (1, "f1_40[0]"), "p1:29": (1, "f1_41[0]"), "p1:30a": (1, "f1_43[0]"),
            "p1:30b": (1, "f1_45[0]"), "p1:30c": (1, "f1_47[0]"), "p1:30d": (1, "f1_49[0]"),
            "p1:30e": (1, "f1_51[0]"), "p1:30f": (1, "f1_53[0]"), "p1:30g": (1, "f1_55[0]"),
            "p1:31": (1, "f1_56[0]"), "p1:32": (1, "f1_57[0]"), "p1:34c": (1, "f1_59[0]"),
        })
    if form == "1040sc":
        return explicit(form, items, {
            "p1:1": (1, "f1_13[0]"), "p1:2": (1, "f1_14[0]"), "p1:3": (1, "f1_15[0]"),
            "p1:4": (1, "f1_16[0]"), "p1:5": (1, "f1_17[0]"), "p1:6": (1, "f1_18[0]"),
            "p1:7": (1, "f1_19[0]"), "p1:8": (1, "f1_20[0]"), "p1:9": (1, "f1_21[0]"),
            "p1:10": (1, "f1_22[0]"), "p1:11": (1, "f1_23[0]"), "p1:12": (1, "f1_24[0]"),
            "p1:13": (1, "f1_25[0]"), "p1:14": (1, "f1_26[0]"), "p1:15": (1, "f1_27[0]"),
            "p1:16a": (1, "f1_28[0]"), "p1:16b": (1, "f1_29[0]"), "p1:16c": (1, "f1_31[0]"),
            "p1:17": (1, "f1_32[0]"), "p1:18": (1, "f1_33[0]"), "p1:19": (1, "f1_34[0]"),
            "p1:20a": (1, "f1_35[0]"), "p1:20b": (1, "f1_36[0]"), "p1:21": (1, "f1_37[0]"),
            "p1:22": (1, "f1_38[0]"), "p1:23": (1, "f1_39[0]"), "p1:24a": (1, "f1_40[0]"),
            "p1:24b": (1, "f1_41[0]"), "p1:25": (1, "f1_42[0]"), "p1:26": (1, "f1_43[0]"),
            "p1:27a": (1, "f1_44[0]"), "p1:27b": (1, "f1_45[0]"), "p1:28": (1, "f1_46[0]"),
            "p1:29": (1, "f1_47[0]"), "p1:30": (1, "f1_50[0]"), "p1:31": (1, "f1_51[0]"),
            "p2:35": (2, "f2_1[0]"), "p2:36": (2, "f2_2[0]"), "p2:37": (2, "f2_3[0]"),
            "p2:38": (2, "f2_4[0]"), "p2:39": (2, "f2_5[0]"), "p2:40": (2, "f2_6[0]"),
            "p2:41": (2, "f2_7[0]"), "p2:42": (2, "f2_8[0]"), "p2:48": (2, "f2_33[0]"),
        })
    if form == "1040se":
        return explicit(form, items, {
            "p1:3": (1, "f1_28[0]"), "p1:4": (1, "f1_31[0]"), "p1:5": (1, "f1_34[0]"),
            "p1:6": (1, "f1_37[0]"), "p1:7": (1, "f1_40[0]"), "p1:8": (1, "f1_43[0]"),
            "p1:9": (1, "f1_46[0]"), "p1:10": (1, "f1_49[0]"), "p1:11": (1, "f1_52[0]"),
            "p1:12": (1, "f1_55[0]"), "p1:13": (1, "f1_58[0]"), "p1:13a": (1, "f1_61[0]"),
            "p1:13b": (1, "f1_64[0]"), "p1:14": (1, "f1_67[0]"), "p1:15": (1, "f1_70[0]"),
            "p1:16": (1, "f1_73[0]"), "p1:17": (1, "f1_76[0]"), "p1:18": (1, "f1_79[0]"),
            "p1:19": (1, "f1_83[0]"), "p1:20": (1, "f1_86[0]"), "p1:21": (1, "f1_89[0]"),
            "p1:22": (1, "f1_92[0]"), "p1:23a": (1, "f1_95[0]"), "p1:23b": (1, "f1_96[0]"),
            "p1:23c": (1, "f1_97[0]"), "p1:23d": (1, "f1_98[0]"), "p1:23e": (1, "f1_99[0]"),
            "p2:24": (2, "f2_3[0]"), "p2:25": (2, "f2_4[0]"), "p2:26": (2, "f2_5[0]"),
            "p2:30": (2, "f2_48[0]"), "p2:31": (2, "f2_49[0]"), "p2:32": (2, "f2_50[0]"),
            "p2:35": (2, "f2_71[0]"), "p2:36": (2, "f2_72[0]"), "p2:37": (2, "f2_73[0]"),
            "p3:40": (3, "f3_3[0]"), "p3:41": (3, "f3_4[0]"), "p3:42": (3, "f3_5[0]"),
            "p3:43": (3, "f3_6[0]"),
        })
    if form == "1040sf":
        return explicit(form, items, {
            "p1:1a": (1, "f1_6[0]"), "p1:1b": (1, "f1_7[0]"), "p1:1c": (1, "f1_8[0]"),
            "p1:2": (1, "f1_9[0]"), "p1:3a": (1, "f1_10[0]"), "p1:3b": (1, "f1_11[0]"),
            "p1:4a": (1, "f1_12[0]"), "p1:4b": (1, "f1_13[0]"), "p1:5a": (1, "f1_14[0]"),
            "p1:5b": (1, "f1_15[0]"), "p1:5c": (1, "f1_16[0]"), "p1:6a": (1, "f1_17[0]"),
            "p1:6b": (1, "f1_18[0]"), "p1:6d": (1, "f1_19[0]"), "p1:7": (1, "f1_20[0]"),
            "p1:8": (1, "f1_21[0]"), "p1:9": (1, "f1_22[0]"),
            "p1:10": (1, "f1_23[0]"), "p1:11": (1, "f1_24[0]"), "p1:12": (1, "f1_25[0]"),
            "p1:13": (1, "f1_26[0]"), "p1:14": (1, "f1_27[0]"), "p1:15": (1, "f1_28[0]"),
            "p1:16": (1, "f1_29[0]"), "p1:17": (1, "f1_30[0]"), "p1:18": (1, "f1_31[0]"),
            "p1:19": (1, "f1_32[0]"), "p1:20": (1, "f1_33[0]"), "p1:21a": (1, "f1_34[0]"),
            "p1:21b": (1, "f1_35[0]"), "p1:21c": (1, "f1_36[0]"), "p1:22": (1, "f1_37[0]"),
            "p1:23": (1, "f1_38[0]"), "p1:24a": (1, "f1_39[0]"), "p1:24b": (1, "f1_40[0]"),
            "p1:25": (1, "f1_41[0]"), "p1:26": (1, "f1_42[0]"), "p1:27": (1, "f1_43[0]"),
            "p1:28": (1, "f1_44[0]"), "p1:29": (1, "f1_45[0]"), "p1:30": (1, "f1_46[0]"),
            "p1:31": (1, "f1_47[0]"), "p1:32a": (1, "f1_49[0]"), "p1:32b": (1, "f1_51[0]"),
            "p1:32c": (1, "f1_53[0]"), "p1:32d": (1, "f1_55[0]"), "p1:32e": (1, "f1_57[0]"),
            "p1:32f": (1, "f1_59[0]"), "p1:33": (1, "f1_60[0]"), "p1:34": (1, "f1_61[0]"),
            "p2:37": (2, "f2_1[0]"), "p2:38a": (2, "f2_2[0]"), "p2:38b": (2, "f2_3[0]"),
            "p2:39a": (2, "f2_4[0]"), "p2:39b": (2, "f2_5[0]"), "p2:40a": (2, "f2_6[0]"),
            "p2:40b": (2, "f2_7[0]"), "p2:40c": (2, "f2_8[0]"), "p2:41": (2, "f2_9[0]"),
            "p2:42": (2, "f2_10[0]"), "p2:43": (2, "f2_11[0]"), "p2:44": (2, "f2_12[0]"),
            "p2:45": (2, "f2_13[0]"), "p2:46": (2, "f2_14[0]"), "p2:47": (2, "f2_15[0]"),
            "p2:48": (2, "f2_16[0]"), "p2:49": (2, "f2_17[0]"), "p2:50": (2, "f2_18[0]"),
        })
    if form == "8839":
        old = reusable_2025(form, items)
        old.pop("p1:18", None)
        old.update(explicit(form, items, {"p1:18a": (1, "f1_50[0]"), "p1:18b": (1, "f1_51[0]")}))
        return old
    if form == "8582":
        return coord_2025(form, items)
    # Same printed line widgets on the same page in 2026; reuse only the numeric keys.
    return reusable_2025(form, items)


def build(forms=None):
    pins = {f["file"]: f["sha256"] for f in json.loads(PINS.read_text())["files"]}
    for form, pdfname in PDF_NAMES.items():
        if forms and form not in forms:
            continue
        pdf = PDFS / f"{pdfname}--2026.pdf"
        sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
        if sha != pins[pdf.name]:
            raise SystemExit(f"{pdf.name}: SHA-256 is not the pinned 2026 file")
        items = inventory(pdf)
        mapped = mapping_for(form, items)
        data = {
            "form": form, "year": 2026, "sha256": sha,
            "source": f"https://www.irs.gov/pub/irs-pdf/{pdfname}.pdf",
            "inventory": items,
            "mapped": dict(sorted(mapped.items())),
            "refused": [],
            "method": "printed 2026 line keys; 2025 widgets reused only when the same 2026 widget exists or the 2026 form face line was explicitly keyed (scripts/build_2026_calc_maps.py)",
            "review": {"status": "pending_visual_check", "pages": []},
        }
        (MAPS / f"{form}-2026.json").write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")
        print(form, "mapped", len(mapped), "pages", sorted({int(k.split(':')[0][1:]) for k in mapped}))


if __name__ == "__main__":
    build(set(__import__("sys").argv[1:]) or None)
