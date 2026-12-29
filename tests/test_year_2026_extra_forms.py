"""Tax year 2026 provisional paths for Forms 3468, 3800 and 8962, and the Form 8993 refusal.

Hand checks come from the pinned 2026 form faces in references/federal/irs/2026/:
- f3468--2026.pdf Part IV line 1c prints 35% (2025 printed 25%, or 35% after 2025);
  Parts II, III, V, VI and VII line layouts and rates match the 2025 module.
- f3800--2026.pdf Part II Sections A-D lines 7-38 match the 2025 arithmetic; the 2026
  instructions are not pinned, so results are provisional.
- f8962--2026.pdf lines 1-27 only: lines 28 and 29 are reserved for future use, so the
  excess advance PTC on line 27 is not capped by the 2025 Table 5. The 2026 applicable
  figure table and federal poverty lines are from i8962--2025 as provisional placeholders.
- f8993--2026.pdf (Rev. December 2026) is a two-page form with renumbered Sections 1-2
  (lines 1-18g), exclusions 19a-19i and Part III 20-29, so the 2025 layout cannot apply.
"""
from decimal import Decimal as D

import pytest

from taxora import form3468, form3800, form8962_ptc, form8993
from taxora.diagnostics import DiagnosticError


def months(a, b, f):
    return [{"a": a, "b": b, "f": f} for _ in range(12)]


def ptc2026(**kw):
    data = dict(filing_status="single", mfs_exception=False, family_size=1, region="48",
                modified_agi="30120", dependents_modified_agi="0", calculation="monthly",
                months=months("500", "600", "400"), reviewed=True, tax_year=2026)
    data.update(kw)
    return form8962_ptc.ptc(**data)


def test_3468_2026_matches_pinned_face_and_is_provisional():
    r = form3468.part_ii({"1a": "1000", "5a": "500", "6": "3"}, reviewed=True, tax_year=2026)
    assert r["lines"]["7"] == D("303.00")
    assert r["sources"] == {"f3468--2026.pdf": "23f4149a1809c2fdac8a56724ae7953ecf4626b32e2fb4a14420e372e24ca42e"}
    assert r["provisional_2026"] is True
    assert r["provisional_sources"] == ["f3468"]
    assert r["rules_tax_year"] == 2025
    assert r["can_file"] is False and r["can_efile"] is False
    assert "PROVISIONAL 2026" in r["unverified"]
    assert "CHANGE WHEN FINAL 2026 SOURCES POST" in r["unverified"]
    assert any("CHANGE WHEN FINAL 2026 SOURCES POST" in item for item in r["change_later"])


def test_3468_2026_manufacturing_uses_35_percent_48d_rate():
    # f3468--2026.pdf Part IV line 1c: 35% of the section 48D basis.
    r = form3468.manufacturing(advanced_energy="1000", chips="800", reviewed=True, tax_year=2026)
    assert (r["III-3"], r["IV-3"]) == (D("60.00"), D("280.00"))
    assert r["provisional_2026"] is True
    assert form3468.manufacturing(chips="800", reviewed=True, tax_year=2025)["IV-3"] == D("200.00")


def test_3468_2026_facility_totals_and_rehabilitation_are_marked():
    out = form3468.facility(basis="100000", base_rate="0.30", domestic_rate="0.10", community_rate="0.02",
                            low_income_rate="0.10", capacity_kw="100", allocated_kw="50", reviewed=True,
                            tax_year=2026)
    assert out["credit"] == D("47000.00")
    tot = form3468.totals(["47000", "800"], bond_fraction="0.5", elective_factor="0.85", reviewed=True,
                          tax_year=2026)
    assert (tot["reduction"], tot["credit"]) == (D("7170.00"), D("34535.50"))
    assert form3468.rehabilitation(expenditures="10000", certified_historic=True, reviewed=True,
                                   tax_year=2026)["3"] == D("400.00")
    for result in (out, tot):
        assert result["provisional_2026"] is True and result["can_file"] is False
    with pytest.raises((ValueError, DiagnosticError)):
        form3468.part_ii({"1a": "1"}, reviewed=True, tax_year=2027)
    with pytest.raises((ValueError, DiagnosticError)):
        form3468.part_ii({"1a": "1"}, reviewed=False, tax_year=2026)


def test_3800_2026_limit_and_sections_bcd_routing():
    r = form3800.form3800_limit(regular_tax="30000", amt="0", tmt="10000", ftc="0",
                                other_10b="0", credits="15000", tax_year=2026)
    assert (r["line13"], r["line15"], r["line16"], r["line17"]) == (
        "1250.00", "10000.00", "20000.00", "15000.00")
    assert r["schedule3_line6a"] == "15000.00"
    assert r["form1120_schedule_j_line5c"] == "15000.00"
    assert r["provisional_2026"] is True and r["provisional_sources"] == ["f3800"]
    assert r["rules_tax_year"] == 2025 and r["can_file"] is False and r["can_efile"] is False
    assert "PROVISIONAL 2026" in r["unverified"]
    assert "CHANGE WHEN FINAL 2026 SOURCES POST" in r["unverified"]

    bcd = form3800.form3800_bcd(line11="30000", line13="1250", line14="10000", line17="15000",
                                line25="0", line30="0", line33="0", line34="0", line35="0",
                                tax_year=2026)
    assert (bcd["line18"], bcd["line19"], bcd["line20"], bcd["line21"]) == (
        "7500.00", "7500.00", "22500.00", "7500.00")
    assert bcd["line38"] == "15000.00"
    assert bcd["schedule3_line6a"] == "15000.00"
    assert bcd["form1120_schedule_j_line5c"] == "15000.00"
    assert bcd["form1041_schedule_g_line2b"] == "15000.00"
    assert bcd["provisional_2026"] is True


def test_3800_2025_results_have_no_2026_marking_or_routing_keys():
    r = form3800.form3800_limit(regular_tax="30000", amt="0", tmt="10000", ftc="0",
                                other_10b="0", credits="15000")
    bcd = form3800.form3800_bcd(line11="30000", line13="1250", line14="10000", line17="15000",
                                line25="0", line30="0", line33="0", line34="0", line35="0")
    assert r["line17"] == "15000.00" and "provisional_2026" not in r
    assert "schedule3_line6a" not in r and "schedule3_line6a" not in bcd
    assert bcd["line38"] == "15000.00" and "provisional_2026" not in bcd
    with pytest.raises((ValueError, DiagnosticError)):
        form3800.form3800_limit(regular_tax="1", amt="0", tmt="0", ftc="0", other_10b="0",
                                credits="0", tax_year=2027)
    with pytest.raises((ValueError, DiagnosticError)):
        form3800.form3800_bcd(line11="1", line13="0", line14="0", line17="0", line25="0",
                              line30="0", line33="0", line34="0", line35="0", tax_year=2027)


def test_8962_2026_net_ptc_goes_to_schedule3_line9():
    r = ptc2026()
    assert (r["line5"], r["line7"], r["line8a"], r["line8b"]) == (200, D("0.0200"), D(602), D(50))
    assert (r["line24"], r["line25"], r["line26"], r["line27"]) == (
        D("6000.00"), D("4800.00"), D("1200.00"), D("0.00"))
    assert (r["schedule3_line9"], r["schedule2_line1a"]) == (D("1200.00"), D("0.00"))
    assert "line28" not in r and "line29" not in r       # reserved for future use on the 2026 form
    assert r["tax_year"] == 2026 and r["applicable_figure_tax_year"] == 2025
    assert r["fpl_tax_year"] == 2025
    assert r["provisional_2026"] is True and r["provisional_sources"] == ["f8962"]
    assert r["rules_tax_year"] == 2025 and r["can_file"] is False and r["can_efile"] is False
    assert "PROVISIONAL 2026" in r["unverified"]
    assert "CHANGE WHEN FINAL 2026 SOURCES POST" in r["unverified"]


def test_8962_2026_excess_advance_ptc_has_no_table5_cap():
    # Same figures as the 2025 test (which capped at 975): the 2026 face has no line 28/29 cap,
    # so line 27 is the full 2,400 excess and goes to Schedule 2 line 1a.
    r = ptc2026(months=months("500", "600", "700"))
    assert (r["line24"], r["line25"], r["line27"]) == (D("6000.00"), D("8400.00"), D("2400.00"))
    assert r["line26"] == D("0.00")
    assert (r["schedule2_line1a"], r["schedule3_line9"]) == (D("2400.00"), D("0.00"))
    assert "line28" not in r and "line29" not in r
    # Below 100% of the placeholder poverty line without the conditions: full advance repayment.
    low = ptc2026(modified_agi="10000", months=months("500", "600", "300"))
    assert low["line5"] == 66 and low["line24"] == D("0.00")
    assert low["line27"] == D("3600.00") and low["schedule2_line1a"] == D("3600.00")
    # Annual calculation still needs the line 10 flag and works on the 2026 face.
    with pytest.raises((ValueError, DiagnosticError)):
        ptc2026(calculation="annual", annual={"a": "6000", "b": "7200", "f": "0"})
    annual = ptc2026(calculation="annual", annual_allowed=True, annual={"a": "6000", "b": "7200", "f": "0"})
    assert annual["line24"] == D("6000.00") and annual["schedule3_line9"] == D("6000.00")


def test_8962_2026_line_6_401_percent_is_not_eligible():
    # f8962--2026 line 6: 401% on line 5 means no PTC; the full advance payment is repaid
    # as excess advance PTC on line 27 (Schedule 2 line 1a), with no Table 5 cap.
    r = ptc2026(modified_agi="70000", months=months("500", "600", "300"))
    assert r["line5"] == 401
    assert (r["line24"], r["line25"], r["line26"], r["line27"]) == (
        D("0.00"), D("3600.00"), D("0.00"), D("3600.00"))
    assert (r["schedule2_line1a"], r["schedule3_line9"]) == (D("3600.00"), D("0.00"))
    assert "line7" not in r and "line8a" not in r and "line28" not in r and "line29" not in r
    assert "CHANGE WHEN FINAL 2026 SOURCES POST" in r["unverified"]


def test_8962_2026_placeholder_helpers_and_refusals():
    assert form8962_ptc.poverty_line(1, "48", tax_year=2026) == D(15060)
    assert form8962_ptc.applicable_figure(200, tax_year=2026) == D("0.0200")
    assert form8962_ptc.repayment_limit(200, False, tax_year=2026) is None
    assert form8962_ptc.repayment_limit(200, False) == D(1950)
    with pytest.raises((ValueError, DiagnosticError)):
        form8962_ptc.applicable_figure(200, tax_year=2027)
    with pytest.raises((ValueError, DiagnosticError)):
        form8962_ptc.poverty_line(1, "48", tax_year=2027)
    with pytest.raises((ValueError, DiagnosticError)):
        ptc2026(tax_year=2027)
    with pytest.raises((ValueError, DiagnosticError)):
        ptc2026(reviewed=False)
    with pytest.raises((ValueError, DiagnosticError)):
        ptc2026(part_iv_allocation=True)


def test_8962_2025_result_is_unchanged():
    r = ptc2026(tax_year=2025, months=months("500", "600", "700"))
    assert (r["line27"], r["line28"], r["line29"]) == (D("2400.00"), D(975), D(975))
    assert "provisional_2026" not in r and "tax_year" not in r
    assert "schedule2_line1a" not in r


def test_8993_2026_is_refused_for_the_changed_form_face():
    from tests.test_form8993 import workpaper
    with pytest.raises((ValueError, DiagnosticError),
                       match=r"changed the form face.*Sections 1-2.*19a-19i.*i8993--2026"):
        form8993.compute(workpaper=workpaper(), form1120_line11="1000000",
                         taxable_income_without_section250="500000", tax_year=2026)
    with pytest.raises((ValueError, DiagnosticError)):
        form8993.compute(workpaper=workpaper(), form1120_line11="1000000",
                         taxable_income_without_section250="500000", tax_year=2027)
    good = form8993.compute(workpaper=workpaper(), form1120_line11="1000000",
                            taxable_income_without_section250="500000", tax_year=2025)
    assert good["section250_deduction"] == D("139375.00")
    assert "provisional_2026" not in good


def test_8962_and_3800_flow_into_form_1040_2026():
    from taxora.form1040_from_data import FromDataError, form1040_from_data
    zero = {k: "0" for k in ("2b", "3a", "3b", "4b", "5b", "6b", "13b", "26", "30")}
    net = ptc2026()                          # net PTC 1,200 -> Schedule 3 line 9
    bcd = form3800.form3800_bcd(line11="30000", line13="1250", line14="10000", line17="15000",
                                line25="0", line30="0", line33="0", line34="0", line35="0",
                                tax_year=2026)  # line 38 15,000 -> Schedule 3 line 6a
    r = form1040_from_data(filing_status="single", itemized=False, tax_year=2026,
                           lines=dict(zero, **{"1z": "50000", "12e": "16100", "25d": "4000"}),
                           form8962=net, form3800=bcd)
    assert r["schedule2"]["1a"] == "0.00"
    assert r["schedule3"]["9"] == "1200.00"
    assert r["schedule3"]["6a"] == "15000.00"
    assert r["schedule3"]["8"] == "15000.00"
    assert r["form1040"]["20"] == "15000.00"
    assert r["form1040"]["31"] == "1200.00"
    assert set(r["provisional_sources"]) == {"f3800", "f8962"}
    assert r["can_file"] is False and r["can_efile"] is False

    excess = ptc2026(modified_agi="70000", months=months("500", "600", "300"))
    r2 = form1040_from_data(filing_status="single", itemized=False, tax_year=2026,
                            lines=dict(zero, **{"1z": "50000", "12e": "16100", "25d": "4000"}),
                            form8962=excess)
    assert r2["schedule2"]["1a"] == "3600.00"
    assert r2["schedule3"]["9"] == "0.00"
    assert r2["provisional_sources"] == ["f8962"]
    with pytest.raises(FromDataError, match="don't enter it too"):
        form1040_from_data(filing_status="single", itemized=False, tax_year=2026,
                           lines=dict(zero, **{"1z": "50000", "12e": "16100", "25d": "4000"}),
                           schedule3={"9": "1200"}, form8962=net)
    with pytest.raises(FromDataError, match="must be a 2026 result"):
        form1040_from_data(filing_status="single", itemized=False, tax_year=2026,
                           lines=dict(zero, **{"1z": "50000", "12e": "16100", "25d": "4000"}),
                           form8962=dict(net, tax_year=2025))
