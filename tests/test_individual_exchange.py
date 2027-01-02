"""Land swapped for other land (Form 8824) on 2025 and 2026 Form 1040 filing copies.

Hand check: land that cost 40,000 is swapped for land worth 90,000 and 12,000 of cash, with 2,000 of exchange costs. Line 15 is 10,000, the whole
gain is 100,000 - 40,000 = 60,000, 10,000 of it is taxed now and 50,000 is put off. The new land's basis is 40,000.
"""
from decimal import Decimal
from io import BytesIO

import pytest

from taxora import individual_filing_form as form
from taxora.diagnostics import DiagnosticError
from taxora.individual_exchange import ENTRY, FACTS
from test_individual_2026 import wage
from test_individual_farm import ENGINE, YEARS, copied
from test_individual_filing import single
from test_individual_installment import LAND as SOLD, FACTS as SOLD_FACTS


def swapped(year, **change):
    q = wage("60000", withheld="9000") if year == 2026 else single()
    q["income"] = {"wages": "60000", "medicare_wages": "60000"}
    q[ENTRY] = {"gave_up": "Vacant land, 12 Hill Road, Waco, TX", "received": "Vacant land, 40 Lake Drive, Waco, TX", "acquired": "05/01/2010",
                "transferred": f"03/03/{year}", "identified": f"04/01/{year}", "received_on": f"06/10/{year}", "basis": "40000",
                "value_received": "90000", "cash_received": "12000", "cash_paid": "0", "debt_given_up": "0", "debt_taken_on": "0",
                "exchange_costs": "2000", "facts": dict.fromkeys(FACTS, True), **change}
    return q


@YEARS
def test_only_the_cash_is_taxed_now(year):
    lines = ENGINE[year].compute(swapped(year))
    assert Decimal(lines["7a"]) == 10000 and Decimal(lines["11a"]) == 70000


@YEARS
def test_an_even_swap_is_not_taxed_and_still_prints_form_8824(year):
    from pypdf import PdfReader
    q = swapped(year, cash_received="0")
    lines = ENGINE[year].compute(q)
    assert Decimal(lines["11a"]) == 60000 and not Decimal(lines.get("7a") or 0)
    pages = [p.extract_text() for p in PdfReader(BytesIO(copied(year, q))).pages]
    assert any("Like-Kind Exchanges" in p and "40 Lake Drive" in p for p in pages)
    assert not any("Capital Gains and Losses" in p for p in pages)
    assert any("Realized Gain" in p and "42000.00" in p and "48000.00" in p for p in pages)     # basis with the costs, and the gain put off


@YEARS
def test_a_swap_at_a_loss_deducts_nothing(year):
    assert Decimal(ENGINE[year].compute(swapped(year, basis="200000"))["11a"]) == 60000


@YEARS
def test_land_held_a_year_or_less_is_short_term(year):
    """10,000 at ordinary rates costs more than at 0%."""
    early = ENGINE[year].compute(swapped(year, acquired=f"05/01/{year - 1}"))
    assert Decimal(early["16"]) > Decimal(ENGINE[year].compute(swapped(year))["16"])


@YEARS
def test_debts_count_on_both_sides(year):
    """The other side takes over 30,000 of debt; 20,000 of new debt leaves 10,000 that counts as cash, less the 2,000 of costs."""
    assert Decimal(ENGINE[year].compute(swapped(year, cash_received="0", debt_given_up="30000", debt_taken_on="20000"))["7a"]) == 8000


@YEARS
def test_it_adds_to_installment_sales(year):
    q = swapped(year)
    sale = {**SOLD, "sold": f"06/15/{year - 1}"}
    q["installment_sales"] = {"sales": [sale], "facts": dict.fromkeys(SOLD_FACTS, True)}
    assert Decimal(ENGINE[year].compute(q)["7a"]) == 18000


@YEARS
@pytest.mark.parametrize("change, words", [
    ({"transferred": "03/03/2024"}, "transferred"), ({"acquired": "05/01/2031"}, "acquired"), ({"identified": "06/01/{year}"}, "45 days"),
    ({"received_on": "12/20/{year}"}, "180 days"), ({"received_on": "02/01/{year}"}, "received_on"), ({"identified": "nope"}, "identified"),
    ({"transferred": "12/01/{year}", "identified": "01/05/{next}", "received_on": "02/10/{next}"}, "installment"),
    ({"cash_paid": "5"}, "both"), ({"value_received": "0"}, "value_received"), ({"gave_up": " "}, "gave_up"), ({"received": "W" * 99}, "too"),
    ({"facts": {**dict.fromkeys(FACTS, True), FACTS[0]: False}}, FACTS[0]), ({"extra": "1"}, "needs")])
def test_what_is_refused(year, change, words):
    change = {k: v.format(year=year, next=year + 1) if isinstance(v, str) else v for k, v in change.items()}
    with pytest.raises(DiagnosticError, match=words):
        ENGINE[year].compute(swapped(year, **change))


@YEARS
def test_an_even_swap_can_finish_next_year(year):
    q = swapped(year, cash_received="0", transferred=f"12/01/{year}", identified=f"01/05/{year + 1}", received_on=f"02/10/{year + 1}")
    assert Decimal(ENGINE[year].compute(q)["11a"]) == 60000


@YEARS
def test_the_copy_holds_form_8824_and_schedule_d(year):
    from pypdf import PdfReader
    pages = [p.extract_text() for p in PdfReader(BytesIO(copied(year, swapped(year)))).pages]
    first = next(p for p in pages if "Like-Kind Exchanges" in p)
    for text in ("12 Hill Road", "40 Lake Drive", "05/01/2010", f"03/03/{year}", f"04/01/{year}", f"06/10/{year}"):
        assert text in first
    second = next(p for p in pages if "Realized Gain" in p)
    for text in ("10000.00", "90000.00", "100000.00", "40000.00", "60000.00", "50000.00"):
        assert text in second
    assert any("Capital Gains and Losses" in p and "10000.00" in p for p in pages)


def test_the_2025_form_keeps_it():
    q = swapped(2025)
    values = form.from_return(q)
    assert form.to_return(values) == q and form.unanswered(values) == []


def test_the_2026_entry_form_takes_it():
    from taxora import individual_entry as e
    given = swapped(2026)[ENTRY]
    typed = {"tax_year": "2026", "none_apply": "1", ENTRY + ".facts_true": "1", **{f"{ENTRY}.{k}": v for k, v in given.items() if k != "facts"}}
    assert set(typed) <= {field for _title, fields in e.SECTIONS for field, *_ in fields}
    assert e.build(typed)[ENTRY] == given
    assert ENTRY not in e.build({"tax_year": "2026", "none_apply": "1"})
