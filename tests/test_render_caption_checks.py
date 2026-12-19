"""Rendered-output checks for the 2025 captions listed in REMAINING_WORK A2.

Each listed form is rendered from its pinned blank PDF. A caption passes when every meaningful
word of its hand-written caption appears on the rendered page (editorial notes such as "shaded",
"leave blank" and "preprinted entry" are ignored). Numbered line fields that have no caption
show the screen fallback "Line N"; their counts are recorded below so a change is noticed.
The three unknown boxes get a tighter geometry check: the widget must sit on the printed row
whose words the caption names.

Status is recorded per form: VERIFIED means the pinned template was present, matched the map
SHA-256 and every caption token check passed; a missing template would be SKIPPED (not counted
as verified). Run this test again whenever captions or maps change.
"""
import hashlib
import json
import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "data" / "form_library"
REFERENCES = ROOT / "references" / "federal" / "irs" / "2025"
MAPS = ROOT / "data" / "pdf_field_maps"
CAPTIONS = ROOT / "data" / "pdf_captions"

# The re-check list from REMAINING_WORK A2 ("Caption checks").
LISTED = {
    "4562": (1, 2, 3),
    "1040sc": (1,),
    "1040se": (2,),
    "8582": (2, 3),
    "8962": (2,),
    "2210": (2, 3),
    "3800": (2, 3, 4, 5, 6, 7, 8, 9),
    "1040": (1,),
    "8824": (2,),
    "4684": (3,),
}

# Recorded status: verified counts (mapped fields with a caption on the listed pages) and
# fallback counts (fields that show "Line N" only).
RECORDED = {
    "4562": {"pages": (1, 2, 3), "verified": 271, "fallback": 6},
    "1040sc": {"pages": (1,), "verified": 45, "fallback": 14},
    "1040se": {"pages": (2,), "verified": 93, "fallback": 1},
    "8582": {"pages": (2, 3), "verified": 151, "fallback": 0},
    "8962": {"pages": (2,), "verified": 38, "fallback": 0},
    "2210": {"pages": (2, 3), "verified": 142, "fallback": 39},
    "3800": {"pages": (2, 3, 4, 5, 6, 7, 8, 9), "verified": 1889, "fallback": 5},
    "1040": {"pages": (1,), "verified": 114, "fallback": 14},
    "8824": {"pages": (2,), "verified": 13, "fallback": 27},
    "4684": {"pages": (3,), "verified": 7, "fallback": 12},
}

# Words that describe the entry box or the hand-written caption, not text printed on the form.
EDITORIAL = set(
    "line lines form schedule part section row rows see printed box boxes enter amount column "
    "columns table upper lower page field preprinted fillable not allowed shaded leave blank "
    "entry times requiring net gross smaller whole were annuity officer public safety abroad "
    "calendar date death explain first second third apartment treated describe area beside "
    "inside text decimal digits factor taxpayer".split()
)


def _normal(text):
    return (text.lower().replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
            .replace("\u2013", "-").replace("\u2014", "-"))


def _tokens(text):
    return {w for w in re.findall(r"[a-z]{4,}", _normal(text)) if w not in EDITORIAL}


def _template(form):
    for folder in (LIBRARY, REFERENCES):
        path = folder / f"f{form}--2025.pdf"
        if path.is_file():
            return path
    return None


def _captions(form):
    caps = {}
    for kind in ("captions", "overrides"):
        path = CAPTIONS / f"{form}-2025.{kind}.json"
        if path.is_file():
            caps.update(json.loads(path.read_text(encoding="utf-8")).get("captions", {}))
    return caps


def _page_of(key):
    return int(key[1:key.index(":")])


def _map(form):
    return json.loads((MAPS / f"{form}-2025.json").read_text(encoding="utf-8"))


def _widgets(pdf):
    """Return {full field name: (page, x0, top, x1, bottom)} in PyMuPDF top-left coordinates."""
    import pypdf
    reader = pypdf.PdfReader(str(pdf))
    out = {}
    for page_index, page in enumerate(reader.pages, start=1):
        height = float(page.mediabox.height)
        for annotation in page.get("/Annots", []) or []:
            annotation = annotation.get_object()
            if annotation.get("/Subtype") != "/Widget":
                continue
            parts, node = [], annotation
            while node is not None:
                if node.get("/T") is not None:
                    parts.append(str(node["/T"]))
                node = node.get("/Parent")
                node = node.get_object() if node is not None else None
            x0, y0, x1, y1 = [float(v) for v in annotation["/Rect"]]
            out[".".join(reversed(parts))] = (page_index, x0, height - y1, x1, height - y0)
    return out


class RenderCaptionChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import pymupdf  # noqa: F401
            import pypdf  # noqa: F401
        except ImportError as exc:  # pragma: no cover
            raise unittest.SkipTest(f"render dependencies missing: {exc}")
        missing = [form for form in LISTED if _template(form) is None]
        if missing:
            raise unittest.SkipTest("pinned templates missing for: " + ", ".join(missing))

    def test_every_listed_template_matches_its_pinned_map_and_renders(self):
        import pymupdf
        for form, pages in LISTED.items():
            with self.subTest(form=form):
                pdf = _template(form)
                data = _map(form)
                self.assertEqual(hashlib.sha256(pdf.read_bytes()).hexdigest(), data["sha256"])
                self.assertTrue(set(pages) <= set(data["review"]["pages"]))
                doc = pymupdf.open(str(pdf))
                widgets = _widgets(pdf)
                for page in pages:
                    rendered = doc[page - 1].get_pixmap(dpi=100)
                    self.assertGreater(rendered.width, 0)
                    self.assertGreater(len(doc[page - 1].get_text().strip()), 100)
                    for key, field in data["mapped"].items():
                        if _page_of(key) == page:
                            self.assertIn(field, widgets, f"{form} {key} has no widget on page {page}")
                            self.assertEqual(widgets[field][0], page)

    def test_caption_words_appear_on_the_rendered_page(self):
        import pymupdf
        for form, pages in LISTED.items():
            with self.subTest(form=form):
                pdf = _template(form)
                data = _map(form)
                caps = _captions(form)
                doc = pymupdf.open(str(pdf))
                page_text = {page: _normal(doc[page - 1].get_text()) for page in pages}
                verified = fallback = 0
                for key in data["mapped"]:
                    if _page_of(key) not in pages:
                        continue
                    if key not in caps:
                        fallback += 1
                        continue
                    verified += 1
                    rendered_text = page_text[_page_of(key)]
                    missing = sorted(t for t in _tokens(caps[key])
                                     if t not in rendered_text and t.rstrip("s") not in rendered_text)
                    self.assertEqual(missing, [], f"{form} {key}: {caps[key]!r} has words not on the rendered page: {missing}")
                recorded = RECORDED[form]
                self.assertEqual(recorded["pages"], tuple(pages))
                self.assertEqual((verified, fallback), (recorded["verified"], recorded["fallback"]))

    def test_unknown_boxes_match_the_printed_row_under_the_widget(self):
        import pymupdf
        cases = {
            # key: (form, page, required caption words, words on the widget row, words within 20 points)
            "p1:w50": ("1040", 1, ("7b",), ("includes", "child", "capital", "gain"), ()),
            "p2:w7": ("8824", 2, ("19",), ("realized", "gain", "subtract"), ()),
            "p3:w3": ("4684", 3, ("46", "decimal"), ("46",), ("0.95", "0.75")),
        }
        for key, (form, page, caption_words, row_words, nearby_words) in cases.items():
            with self.subTest(form=form, key=key):
                pdf = _template(form)
                field = _map(form)["mapped"][key]
                widget = _widgets(pdf)[field]
                self.assertEqual(widget[0], page)
                _, x0, top, x1, bottom = widget
                center = (top + bottom) / 2
                doc = pymupdf.open(str(pdf))
                words = doc[page - 1].get_text("words")
                row = [w for w in words if abs((w[1] + w[3]) / 2 - center) <= 8]
                row_text = _normal(" ".join(w[4] for w in sorted(row, key=lambda w: w[0])))
                for token in row_words:
                    self.assertIn(token, row_text)
                nearby = _normal(" ".join(w[4] for w in sorted(words, key=lambda w: w[0])
                                           if abs((w[1] + w[3]) / 2 - center) <= 20))
                for token in nearby_words:
                    self.assertIn(token, nearby)
                # The widget sits immediately after the printed words on that row (over the dot leaders).
                left = [w[2] for w in row if w[2] <= x0 + 2]
                self.assertTrue(left, "no printed words to the left of the widget on its row")
                self.assertLessEqual(x0 - max(left), 15)
                caption = _normal(_captions(form)[key])
                for token in caption_words:
                    self.assertIn(token, caption)
                if form == "4684":
                    # Line 46 has two boxes: the amount box (p3:46) and this decimal box directly to its right.
                    amount = _widgets(pdf)[_map(form)["mapped"]["p3:46"]]
                    self.assertGreaterEqual(x0, amount[3] - 1)
                    self.assertLess(x0 - amount[3], 10)
                    self.assertLess(abs(((top + bottom) / 2) - ((amount[2] + amount[4]) / 2)), 2)


if __name__ == "__main__":
    unittest.main()
