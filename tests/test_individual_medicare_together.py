"""Pay and self-employment earnings share the Additional Medicare Tax limit, so together they can pass it when neither does alone.

Medicare pay of 195,000 and 92.35% of a 10,000 profit is 4,235 over 200,000, and 0.9% of that is 38.12. Released versions 1.0.17 to
1.0.22 left it out. Taxable wages are lower than Medicare pay because of a 401(k).
"""
import copy

import pytest

from taxora import individual_simple
from taxora.diagnostics import DiagnosticError

RETURN = {"filing_status": "single", "digital_assets": False, "confirm": {name: False for name in individual_simple.CONFIRM_NOT},
          "taxpayer": {"first": "Sam", "last": "Sample", "ssn": "000-00-0001", "occupation": "Engineer"},
          "address": {"street": "1 Oak St", "city": "Austin", "state": "TX", "zip": "78701"},
          "income": {"wages": "165000", "medicare_wages": "195000"}, "payments": {"w2_withholding": "40000"},
          "business": {"who": "taxpayer", "description": "Consulting", "code": "541600", "gross_receipts": "10000", "returns": "0",
                       "expenses": {}, "materially_participated": True, "made_1099_payments": False}}


def test_a_2025_file_from_a_released_version_is_refused_rather_than_printed_short():
    with pytest.raises(DiagnosticError, match="Form 8959"):
        individual_simple.compute(copy.deepcopy(RETURN))


def test_a_file_under_the_limit_still_prints():
    q = copy.deepcopy(RETURN)
    q["income"]["medicare_wages"] = "190000"
    assert individual_simple.compute(q)["23"] == "1412.96"
