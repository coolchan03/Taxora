import pytest

from taxora.diagnostic_adapter import from_exception
from taxora.individual_payroll import WorkpaperError, guided


def test_guided_keeps_type_and_message_and_carries_diagnostic():
    with pytest.raises(WorkpaperError) as info:
        raise guided("Form 1065", "21", "Line 21 is wrong.", "Correct other_deductions.")
    assert str(info.value) == "Line 21 is wrong."
    assert info.value.args == ("Line 21 is wrong.",)
    diagnostic = from_exception(info.value)
    assert (diagnostic.form, diagnostic.line, diagnostic.fix) == ("Form 1065", "21", "Correct other_deductions.")
    assert diagnostic is info.value.diagnostic


def test_plain_workpaper_error_has_no_diagnostic():
    assert WorkpaperError("x").diagnostic is None
