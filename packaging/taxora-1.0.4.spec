# PyInstaller spec for the Taxora Windows installer build. The version is taken from taxora/__version__.py.
# Not run as part of item 16.2; build only when the release is approved.
# -*- mode: python ; coding: utf-8 -*-
import re
from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent
VERSION = re.search(r'^__version__\s*=\s*"([^"]+)"',
                    (ROOT / "taxora" / "__version__.py").read_text(encoding="utf-8"),
                    re.MULTILINE).group(1)

# Run-time data the app reads relative to the package (see taxora/field_map_generated.py, form_screens.py, print_set.py, the
# state tax tables and taxora/form_library.py). data/form_library holds the blank IRS PDFs fetched by
# scripts/fetch_form_library.py (build_windows.ps1 runs it first and stops if any form is missing or its hash differs).
DATAS = [(str(ROOT / "data" / d), f"data/{d}") for d in ("pdf_field_maps", "pdf_captions", "pdf_print", "form_library")]
DATAS += [(str(ROOT / "data" / f), "data") for f in ("wv-2025-tax-table.json", "sc-2025-tax-table.json", "ar-2025-regular-tax-table.json")]
DATAS += [(str(ROOT / "taxora" / "_corporate_nodes" / "rule_packages"), "taxora/_corporate_nodes/rule_packages")]

a = Analysis(
    [str(ROOT / "packaging" / "taxora_launcher.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=DATAS,
    hiddenimports=["tkinter", "tkinter.ttk", "tkinter.filedialog", "tkinter.messagebox", "tkinter.simpledialog"],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name=f"Taxora-{VERSION}",
    console=False,
    icon=str(ROOT / "packaging" / "taxora.ico"),
    upx=False,
)
