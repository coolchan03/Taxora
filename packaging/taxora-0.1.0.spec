# PyInstaller spec for the Taxora Windows installer build. Version 0.1.0 is taken from taxora/__version__.py.
# Not run as part of item 16.2; build only when the release is approved.
# -*- mode: python ; coding: utf-8 -*-
import re
from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent
VERSION = re.search(r'^__version__\s*=\s*"([^"]+)"',
                    (ROOT / "taxora" / "__version__.py").read_text(encoding="utf-8"),
                    re.MULTILINE).group(1)

a = Analysis(
    [str(ROOT / "taxora" / "__main__.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[],
    hiddenimports=[],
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
    console=True,
    upx=False,
)
