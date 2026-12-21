"""Shared test setup: make sure the gitignored .artifacts scratch folder exists.

State workpaper tests run with TAXORA_STATES=1, as a user testing state packages
would. Tests that check the v1.0 federal-only default use the ``v1_states_off``
marker and keep the environment as it is.
"""
import re
import types
from pathlib import Path

import pytest

Path(__file__).resolve().parents[1].joinpath(".artifacts").mkdir(exist_ok=True)

_STATE_MODULE = re.compile(r"(?:taxora\.state_|from taxora import state_)(?!registry|residency)")
_EXEMPT = frozenset({"taxora.state_registry", "taxora.state_residency"})


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "v1_states_off: run with TAXORA_STATES unset to test the v1.0 federal-only gate")


def _uses_state_workpapers(request):
    for value in vars(request.module).values():
        if isinstance(value, types.ModuleType):
            name = getattr(value, "__name__", "")
            if name.startswith("taxora.state_") and name not in _EXEMPT:
                return True
    path = getattr(request.module, "__file__", None)
    if path and str(path).endswith(".py"):
        text = Path(path).read_text(encoding="utf-8", errors="replace")
        return bool(_STATE_MODULE.search(text))
    return False


@pytest.fixture(autouse=True)
def state_switch_for_state_workpaper_tests(request, monkeypatch):
    if request.node.get_closest_marker("v1_states_off"):
        return
    if _uses_state_workpapers(request):
        monkeypatch.setenv("TAXORA_STATES", "1")
