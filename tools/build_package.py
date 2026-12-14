"""Write manifest.json for a year package directory: tools/build_package.py DIR YEAR JURISDICTION VERSION"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from taxora.years import build_manifest  # noqa: E402

root, year, jur, version = Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]
(root / "manifest.json").write_text(json.dumps(build_manifest(root, year=year, jurisdiction=jur, version=version),
                                               indent=2, sort_keys=True) + "\n", "utf-8")
print(root / "manifest.json")
