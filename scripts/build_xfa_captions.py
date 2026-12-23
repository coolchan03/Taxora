"""Write entry-screen captions from the accessible field descriptions built into the pinned IRS PDFs.

Usage: python3 -I scripts/build_xfa_captions.py <folder of pinned PDFs> [form ...]

IRS fillable forms carry an XFA template whose <assist><speak> (or <toolTip>) text names every box for screen readers. For every mapped
key with such a description, that IRS text replaces the machine-read caption in data/pdf_captions/<form>-2025.captions.json. The PDF hash must equal the map's pinned hash.
Keys without a description keep their old caption. Hand-written overrides files still win.
"""
import collections
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pypdf

ROOT = Path(__file__).resolve().parent.parent
MAX = 180
CONTAINERS = ("subform", "field", "exclGroup", "area", "subformSet")


def plain(name):
    """A field name without the unnamed-container and area parts that the two naming systems treat differently."""
    return ".".join(p for p in name.split(".") if not p.startswith("#"))


def descriptions(reader):
    """{plain full field name: description} from the XFA template; {} when the PDF has none."""
    form = reader.trailer["/Root"].get("/AcroForm")
    xfa = form.get("/XFA") if form else None
    if not xfa:
        return {}
    parts = {str(xfa[i]): xfa[i + 1] for i in range(0, len(xfa), 2)}
    if "template" not in parts:
        return {}
    root = ET.fromstring(parts["template"].get_object().get_data())
    out = {}

    def text_of(node):
        for child in node:
            if child.tag.endswith("}assist"):
                for tag in ("}speak", "}toolTip"):
                    for leaf in child:
                        if leaf.tag.endswith(tag) and leaf.text and leaf.text.strip():
                            return leaf.text.strip()
        return None

    def walk(node, prefix, counts, group_text=None):
        for child in node:
            tag = child.tag.split("}")[-1]
            if tag not in CONTAINERS:
                continue
            name = child.get("name")
            if name is None:                      # unnamed containers are transparent in field names
                walk(child, prefix, counts, group_text)
                continue
            full = f"{prefix}{name}[{counts[name]}]"
            counts[name] += 1
            text = text_of(child)
            if tag == "field":
                own = text or group_text
                if own:
                    out[full] = own
            elif tag == "area":                   # an area groups without starting a new name scope
                walk(child, prefix, counts, group_text)
            else:
                walk(child, full + ".", collections.Counter(), text if tag == "exclGroup" else group_text)

    walk(root, "", collections.Counter())
    return out


def tidy(text):
    text = re.sub(r"\s+", " ", text).strip().rstrip(" .:")
    text = re.sub(r"^Page \d+\. ", "", text)
    # Screen-reader notes about printed parentheses are not captions.
    text = re.sub(r"\s*\b(?:Open|Close) parenthes[ie]s\b\.?", "", text, flags=re.I).strip().rstrip(" .:")
    if len(text) <= MAX:
        return text
    head, tail = text[: MAX - 62].rsplit(" ", 1)[0], text[-55:].split(" ", 1)[-1]
    return f"{head} ... {tail}"


REFERENCE = re.compile(r"\blines? (\d{1,2}[a-z]?)\b|(\$[\d,]*\d)", re.IGNORECASE)


def stale(text, page_words):
    """True when the description cites a line number or dollar amount that is not printed on the box's page.

    Some IRS descriptions still carry an earlier year's numbering (Form 8839 page 2); those are not used.
    """
    printed = re.sub(r"[^a-z0-9$]+", " ", " ".join(w[0] for w in page_words).lower())
    tokens = set(printed.split())
    for line, money in REFERENCE.findall(text):
        if line and line.lower() not in tokens:
            return True
        if money and money.replace(",", "") not in printed.replace(" ", ""):
            return True
    return False


def without_number(text, line):
    """Drop the heading and printed line number in front of a line's own description (the screen shows the line already)."""
    if not re.fullmatch(r"\d{1,2}[a-z]?", line):
        return text
    number, letter = re.match(r"(\d+)([a-z]?)", line).groups()
    found = re.search(rf"(?:^|[.:?] )(?:Line )?{number} ?{letter}[.:] ", text)
    rest = text[found.end():] if found else ""
    return rest if len(rest) >= 4 else text


def widget_boxes(reader):
    """{full field name: {page, top, bot}} for every widget."""
    out = {}
    for number, page in enumerate(reader.pages, start=1):
        height = float(page.mediabox.height)
        for annot in page.get("/Annots", []) or []:
            node, parts = annot.get_object(), []
            rect = node.get("/Rect")
            if node.get("/Subtype") != "/Widget":
                continue
            while node is not None:
                if node.get("/T") is not None:
                    parts.append(str(node["/T"]))
                node = node.get("/Parent")
                node = node.get_object() if node is not None else None
            y0, y1 = float(rect[1]), float(rect[3])
            out[".".join(reversed(parts))] = {"page": number, "top": height - max(y0, y1), "bot": height - min(y0, y1)}
    return out


def main(folder, only):
    sys.path.insert(0, str(ROOT / "scripts"))
    from build_field_maps import words

    pdfs = {hashlib.sha256(p.read_bytes()).hexdigest(): p for p in Path(folder).glob("*.pdf")}
    sys.path.insert(0, str(ROOT))
    from taxora.form_screens import TITLES
    for form in only or TITLES:
        path = ROOT / "data" / "pdf_field_maps" / f"{form}-2025.json"
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        pdf = pdfs.get(data["sha256"])
        if pdf is None:
            print(f"{form}: pinned PDF not in folder, skipped")
            continue
        reader = pypdf.PdfReader(pdf)
        by_name = {plain(k): v for k, v in descriptions(reader).items()}
        target = ROOT / "data" / "pdf_captions" / f"{form}-2025.captions.json"
        doc = json.loads(target.read_text(encoding="utf-8")) if target.is_file() else {"captions": {}}
        caps = doc.setdefault("captions", {})
        boxes, cache = widget_boxes(reader), {}
        wrote = missing = old_numbering = 0
        for key, field in data["mapped"].items():
            old = caps.get(key)
            text = by_name.get(plain(field))
            box = boxes.get(field)
            if text and box:
                if box["page"] not in cache:
                    cache[box["page"]] = words(str(pdf), box["page"])
                page_words = cache[box["page"]]
                if stale(text, page_words):
                    old_numbering += 1
                    text = None
            if text:
                caps[key] = tidy(without_number(text, key.split(":", 1)[1]))
                wrote += 1
            elif not old:
                missing += 1
        if wrote:
            target.write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{form}: {wrote} from the PDF descriptions, {missing} without any caption, {old_numbering} stale descriptions")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
