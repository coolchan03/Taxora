"""The desktop result for tests/case_1040.json, from the engine directly (not through the web bridge)."""
import json
import sys
from pathlib import Path

WEB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEB.parent))
from taxora.form1040_from_data import form1040_from_data  # noqa: E402

data = json.loads((WEB / "tests" / "case_1040.json").read_text())
print(json.dumps({"ok": True, "result": form1040_from_data(**data)}, sort_keys=True, default=str, separators=(",", ":")))
