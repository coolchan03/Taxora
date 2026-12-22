"""Write data/pdf_field_maps/1065sk2-2025.json and 1065sk3-2025.json (Part IV page only) and their captions.

Field names are read from the pinned 2025 PDFs in references/federal/irs/2025 and attached by the fixed
widget order of the Part IV page (checked on the rendered page). Run from the repository root.
Review status is kept from an existing map; a new map starts "unreviewed".
"""
import hashlib
import json
import pathlib

from pypdf import PdfReader

ROOT = pathlib.Path(__file__).resolve().parents[1]
SECTION1 = ["1", "2a", "2b", "2c", "3a", "3b", "4", "5", "6", "7", "8"]


def layout(header):
    keys = list(header) + SECTION1
    for line in ("9", "10", "11"):
        keys += [f"{line}.{c}" for c in "abcd"]
    keys += ["12.d", "13.A.a", "13.A.b", "13.A.c", "13.B.a", "13.B.b", "13.B.c", None, None, "13.C.c"]
    for line in ("14A", "14B", "14C", "14D", "14E", "14F"):
        keys += [f"{line[:2]}.{line[2]}.{c}" for c in "abc"]
    for line in ("15A", "15B", "15C"):
        stem = f"{line[:2]}.{line[2]}"
        keys += [f"{stem}.sic", f"{stem}.a", f"{stem}.b", f"{stem}.c"]
    for line in ("16A", "16B", "16C"):
        keys += [f"{line[:2]}.{line[2]}.sic", f"{line[:2]}.{line[2]}"]
    return keys


def caption(key):
    header = {"name": "Name of partnership", "ein": "EIN", "name.partner": "Name of partner", "ssn": "SSN or TIN"}
    if key in header:
        return header[key]
    if key in SECTION1:
        return f"Part IV line {key}: amount"
    parts = key.split(".")
    line = parts[0] + (parts[1] if len(parts) > 1 and parts[1] in "ABC" else "")
    if parts[-1] == "sic":
        return f"Part IV line {line}: SIC code"
    if parts[-1] not in ("a", "b", "c", "d"):
        return f"Part IV line {line}: amount"
    names = ({"a": "sales of general property", "b": "sales of intangible property", "c": "services", "d": "total"}
             if parts[0] in ("9", "10", "11", "12") else {"a": "DEI", "b": "FDDEI", "c": "total"})
    return f"Part IV line {line}: column ({parts[-1]}) {names[parts[-1]]}"


def main():
    for form, page, header in (("1065sk2", 9, ("name", "ein")),
                               ("1065sk3", 10, ("name", "ein", "name.partner", "ssn"))):
        pdf = ROOT / "references" / "federal" / "irs" / "2025" / f"f{form}--2025.pdf"
        data = pdf.read_bytes()
        widgets = []
        for annot in PdfReader(pdf).pages[page - 1]["/Annots"]:
            node, parts = annot.get_object(), []
            if node.get("/Subtype") != "/Widget":
                continue
            while node is not None:
                node = node.get_object()
                if node.get("/T") is not None:
                    parts.append(str(node["/T"]))
                node = node.get("/Parent")
            name = ".".join(reversed(parts))
            widgets.append((int(name.rsplit("_", 1)[1].split("[")[0]), name))
        names = [n for _, n in sorted(widgets)]
        keys = layout(header)
        if len(keys) != len(names):
            raise SystemExit(f"{form}: {len(names)} widgets, expected {len(keys)}")
        out = ROOT / "data" / "pdf_field_maps" / f"{form}-2025.json"
        review = json.loads(out.read_text())["review"] if out.is_file() else {"status": "unreviewed", "pages": []}
        mapped = {f"p{page}:{k}": n for k, n in zip(keys, names) if k is not None}
        out.write_text(json.dumps({
            "form": form, "year": 2025,
            "source": f"https://www.irs.gov/pub/irs-prior/f{form}--2025.pdf", "sha256": hashlib.sha256(data).hexdigest(),
            "inventory": [{"field": n, "page": page, "type": "/Tx"} for n in names],
            "mapped": mapped, "refused": {}, "review": review,
        }, indent=1) + "\n", encoding="utf-8")
        (ROOT / "data" / "pdf_captions" / f"{form}-2025.captions.json").write_text(json.dumps({
            "form": form, "captions": {f"p{page}:{k}": caption(k) for k in keys if k is not None},
        }, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
