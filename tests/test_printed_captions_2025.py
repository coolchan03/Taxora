"""Every numbered 2025 map field with a printed caption on its official PDF must have that caption.

A numbered field ("p1:7") with no caption in data/pdf_captions/<form>-2025.captions.json or .overrides.json
shows the generic screen fallback "Line N". This test re-reads the caption from each pinned 2025 PDF (the same
row-words method as scripts/build_captions.py) and fails if a printed caption exists for a field that has none
recorded. Forms whose PDF is absent are skipped (references/ is not committed).
"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from test_render_caption_checks import LIBRARY, MAPS, REFERENCES, _template  # noqa: E402

CAPTIONS = ROOT / "data" / "pdf_captions"
NUMBERED = re.compile(r"p\d+:\d+[a-z]?")


def _recorded(form):
    keys = set()
    for kind in ("captions", "overrides"):
        path = CAPTIONS / f"{form}-2025.{kind}.json"
        if path.is_file():
            keys |= set(json.loads(path.read_text(encoding="utf-8")).get("captions", {}))
    return keys


class PrintedCaptionsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import pypdf  # noqa: F401
            import build_captions  # noqa: F401
        except ImportError as exc:  # pragma: no cover
            raise unittest.SkipTest(f"caption dependencies missing: {exc}")
        cls.forms = sorted(p.name[:-len("-2025.json")] for p in MAPS.glob("*-2025.json"))
        if not any(_template(form) for form in cls.forms):
            raise unittest.SkipTest("pinned 2025 PDFs are absent (references/ not present)")

    def test_no_generic_line_caption_where_a_printed_caption_exists(self):
        import build_captions
        failures = []
        for form in self.forms:
            pdf = _template(form)
            if pdf is None:
                continue
            data = json.loads((MAPS / f"{form}-2025.json").read_text(encoding="utf-8"))
            recorded = _recorded(form)
            missing = {k: f for k, f in data["mapped"].items() if NUMBERED.fullmatch(k) and k not in recorded}
            if not missing:
                continue
            printed = build_captions.captions(str(pdf), missing)
            for key in sorted(printed):
                failures.append(f"{form} {key} shows 'Line {key.split(':', 1)[1]}' but the PDF prints: {printed[key]!r}")
        self.assertEqual(failures, [], "\n".join(failures[:50]) + (f"\n... {len(failures)} total" if len(failures) > 50 else ""))


if __name__ == "__main__":
    unittest.main()
