"""Form 6251 line 2a must receive Schedule A line 7 in dollars for an itemized 2025 return."""
from taxora.form1040_from_data import form1040_from_data


def test_an_itemized_2025_return_does_not_owe_phantom_minimum_tax():
    lines = {name: "0.00" for name in "2b 3a 3b 4b 5b 6b 13b 26 30".split()}
    lines.update({"1z": "100000", "12e": "25000", "25d": "12000"})
    got = form1040_from_data(filing_status="single", itemized=True, schedule_a_line7="11000", lines=lines)
    assert got["form1040"]["17"] == "0.00"
    assert got["form1040"]["24"] == got["form1040"]["16"] == "11420.00"
