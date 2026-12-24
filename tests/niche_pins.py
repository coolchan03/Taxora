"""Check that each module's source digests match a committed pin manifest."""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"


def assert_pinned(case, module):
    pins = {}
    for path in sorted(DATA.glob("*sha256*.json")):
        files = json.loads(path.read_text(encoding="utf-8")).get("files")
        for item in files if isinstance(files, list) else []:
            if isinstance(item, dict) and item.get("file"):
                pins.setdefault(item["file"], set()).add(item.get("sha256"))
    case.assertTrue(module.SOURCES)
    for name, digest in module.SOURCES.items():
        case.assertIn(digest, pins.get(name, set()), name)
