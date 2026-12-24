"""Build-time: fetch the pinned blank IRS PDFs into a folder the installer bundles (data/form_library by default).

Usage: python scripts/fetch_form_library.py [dest]
Exits non-zero if any form is missing or its hash does not match the pin, so a release is never built with a wrong form.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from taxora import form_library  # noqa: E402

dest = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "data" / "form_library"
res = form_library.download_missing(dest)
left = form_library.missing(dest)
print(f"downloaded {len(res['downloaded'])}, still missing {len(left)}")
for form, why in res["failed"]:
    print(f"  {form}: {why}")
sys.exit(1 if left else 0)
