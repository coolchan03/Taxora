import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("pin", Path(__file__).parent.parent / "tools" / "pin_upstreams.py")
pin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pin)


@pytest.mark.parametrize("text,spdx", [
    ("Permission is hereby granted, free of charge, to any person", "MIT"),
    ("Apache License\nVersion 2.0, January 2004", "Apache-2.0"),
    ("GNU AFFERO GENERAL PUBLIC LICENSE\nVersion 3", "AGPL-3.0"),
    ("GNU GENERAL PUBLIC LICENSE\n   Version 3, 29 June 2007", "GPL-3.0"),
    ("Mozilla Public License Version 2.0", "MPL-2.0"),
    ("something else", "unknown"),
])
def test_detect_license(text, spdx):
    assert pin.detect_license(text) == spdx


def test_slug():
    assert pin.slug("https://github.com/IRS-Public/fact-graph") == "IRS-Public__fact-graph"
    with pytest.raises(ValueError):
        pin.slug("https://example.com/x")


def test_manifest_lists_all_candidates():
    import json
    m = json.loads((Path(__file__).parent.parent / "UPSTREAM_MANIFEST.json").read_text())
    assert len(m["repositories"]) == 19
    assert all(r["license_review"] == "pending" for r in m["repositories"])
