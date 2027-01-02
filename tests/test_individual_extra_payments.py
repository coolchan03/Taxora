"""Extra social security withheld by two employers, and money paid with an extension, on Form 1040 filing copies.

The most one person owes is 6.2% of the wage base: 176,100 is 10,918.20 for 2025, and 184,500 is 11,439 for 2026.
"""
from decimal import Decimal

import pytest

from taxora import individual_filing, individual_simple
from taxora.diagnostics import DiagnosticError
from taxora.individual_extra_payments import FACT
from test_individual_2026 import wage
from test_individual_filing import approve, joint, single


def jobs(q, *rows):
    """`rows` are (who, employer, box 4)."""
    q["excess_social_security"] = {"employers": [dict(zip(("who", "employer", "withheld"), row)) for row in rows], "facts": {FACT: True}}
    return q


TWO = ("taxpayer", "Acme", "6200"), ("taxpayer", "Bolt", "5580")       # 11,780 on 100,000 and 90,000


def earner(year):
    if year == 2026:
        return wage("190000", withheld="40000")
    q = single()
    q.update(income={"wages": "190000", "medicare_wages": "190000"}, payments={"w2_withholding": "40000"})
    return q


ENGINE = {2025: individual_filing, 2026: individual_simple}


def refund(year, q):
    return Decimal(ENGINE[year].compute(q)["34"])


@pytest.mark.parametrize("year, excess", [(2025, "861.80"), (2026, "341.00")])
def test_extra_social_security_is_refunded(year, excess):
    q = jobs(earner(year), *TWO)
    assert Decimal(ENGINE[year].compute(q)["31"]) == Decimal(excess)
    assert refund(year, q) - refund(year, earner(year)) == Decimal(excess)


@pytest.mark.parametrize("year", [2025, 2026])
def test_money_paid_with_an_extension_counts_as_paid(year):
    q = jobs(earner(year), *TWO)
    before = refund(year, q)
    q["extension_payment"] = "1500"
    assert refund(year, q) - before == 1500


@pytest.mark.parametrize("year", [2025, 2026])
@pytest.mark.parametrize("rows, word", [
    ((("taxpayer", "Acme", "11500"), ("taxpayer", "Bolt", "100")), "Acme"),
    ((("taxpayer", "Acme", "6200"),), "two employers"),
    ((("taxpayer", "Acme", "6200"), ("taxpayer", "acme ", "5580")), "twice"),
    ((("taxpayer", "Acme", "5000"), ("taxpayer", "Bolt", "4000")), "no extra"),
    ((("spouse", "Acme", "6200"), ("spouse", "Bolt", "5580")), "who"),
    ((("taxpayer", "Acme", "7000"), ("taxpayer", "Bolt", "7000")), "medicare_wages"),
])
def test_entries_it_cannot_take(year, rows, word):
    with pytest.raises(DiagnosticError, match=word):
        ENGINE[year].compute(jobs(earner(year), *rows))


@pytest.mark.parametrize("year", [2025, 2026])
def test_the_railroad_question_and_a_zero_extension_payment(year):
    q = jobs(earner(year), *TWO)
    q["excess_social_security"]["facts"][FACT] = False
    with pytest.raises(DiagnosticError, match="railroad"):
        ENGINE[year].compute(q)
    with pytest.raises(DiagnosticError, match="extension_payment"):
        ENGINE[year].compute({**earner(year), "extension_payment": "0"})


def test_each_spouse_is_figured_alone():
    q = joint()
    q["income"] = {"wages": "240000", "medicare_wages": "240000"}
    from taxora.individual_extra_payments import figure
    jobs(q, *TWO, ("spouse", "Acme", "1000"), ("spouse", "Cafe", "1000"))
    with pytest.raises(DiagnosticError, match="spouse"):                 # 2,000 is under the most
        figure(q, Decimal(240000), 2025)


@pytest.mark.parametrize("year", [2025, 2026])
def test_schedule_3_shows_both(year):
    q = jobs(earner(year), *TWO)
    q["extension_payment"] = "1500"
    engine = ENGINE[year]
    folder = engine.default_template_dir() if year == 2025 else engine.template_dir(2026)
    if folder is None:
        pytest.skip("official PDFs not downloaded")
    from io import BytesIO
    from pypdf import PdfReader
    grant = approve(q) if year == 2026 else engine.approve(q, reviewer="Alex Owner", date="2027-01-02", digest=engine.digest(q))
    text = [p.extract_text() for p in PdfReader(BytesIO(engine.build_pdf(q, folder, approval=grant))).pages]
    sheet = next(t for t in text if "SCHEDULE 3" in t)
    excess = "861.80" if year == 2025 else "341.00"
    assert all(amount in sheet.replace(",", "") for amount in ("1500.00", excess, f"{1500 + Decimal(excess):.2f}"))


def test_the_2026_entry_form_takes_both():
    from taxora import individual_entry as e
    typed = {"tax_year": "2026", "filing_status": "single", "extension_payment": "1500", "excess_social_security.facts_true": "1",
             **{f"excess_social_security.employers.{n}.{k}": v for n, row in enumerate(TWO) for k, v in zip(("who", "employer", "withheld"), row)}}
    assert set(typed) <= {name for _title, fields in e.SECTIONS for name, *_ in fields}
    q = e.build(typed)
    assert q["excess_social_security"] == jobs({}, *TWO)["excess_social_security"] and q["extension_payment"] == "1500"
