import json
import shutil
from decimal import Decimal

import pytest

from taxora.graph import MISSING, Source
from taxora.money import Money
from taxora.rules import us_individual as us
from taxora.years import PackageError

SRC = Source("preparer", "synthetic-test")


@pytest.fixture(scope="module")
def r2024():
    return us.load_rules(2024)


def test_package_loads_and_official_rows_recompute(r2024):
    # load_rules already recomputed every printed base and every Tax Table row in the package.
    assert 2024 in us.installed_years()
    assert r2024.schedule_for("qss") is r2024.schedule_for("mfj")


@pytest.mark.parametrize("status,ti,tax", [
    ("single", "100000", "17053.00"),  # 5,426 + 22% of 52,850
    ("mfj", "731200", "196669.50"),
    ("mfj", "800000", "222125.50"),
    ("mfs", "400000", "111062.75"),
    ("hoh", "150000", "27349.00"),
])
def test_rate_schedule(r2024, status, ti, tax):
    assert us.schedule_tax(r2024, status, Money(ti)) == Money(tax)


def test_table_vs_schedule_switch(r2024):
    assert us.regular_tax(r2024, "single", Money("99999.99")) == Money("17048")
    assert us.regular_tax(r2024, "single", Money("100000")) == Money("17053.00")
    assert us.regular_tax(r2024, "single", Money(0)) == Money(0)
    with pytest.raises(ValueError):
        us.table_tax(r2024, "single", Money("100000"))


def test_standard_deduction(r2024):
    sd = lambda status, **kw: us.standard_deduction(r2024, status, **kw)
    assert sd("single") == Money("14600")
    assert sd("mfj", taxpayer_65=True, spouse_65=True, spouse_blind=True) == Money("33850")
    assert sd("hoh", taxpayer_blind=True) == Money("23850")
    assert sd("single", claimed_as_dependent=True, earned_income=Money("500")) == Money("1300")
    assert sd("single", claimed_as_dependent=True, earned_income=Money("4000")) == Money("4450")
    assert sd("single", claimed_as_dependent=True, earned_income=Money("20000")) == Money("14600")
    assert sd("mfs", spouse_itemizes=True) == Money(0)
    assert sd("single", spouse_65=True) == Money("14600")  # spouse boxes don't apply


def inputs(**kw):
    base = dict(filing_status="mfj", agi_line11=Money("120000"), itemize=False, itemized_deductions=Money(0),
                qbi_deduction_line13=Money(0), taxpayer_65=False, taxpayer_blind=False, spouse_65=False,
                spouse_blind=False, claimed_as_dependent=False, earned_income=Money("120000"), spouse_itemizes=False,
                special_tax_computation=False)
    base.update(kw)
    return {k: (v, SRC) for k, v in base.items()}


def test_graph_lines_12_to_16(r2024):
    g = us.build_graph(r2024)
    ev = g.evaluate(inputs())
    assert ev["deduction_line12"] == Money("29200")
    assert ev["taxable_income_line15"] == Money("90800")
    assert ev["tax_line16"] == Money("10435")  # table row 90,800-90,850, midpoint 90,825
    ev = g.evaluate(inputs(itemize=True, itemized_deductions=Money("40000"), qbi_deduction_line13=Money("1000")))
    assert ev["taxable_income_line15"] == Money("79000")
    ev = g.evaluate(inputs(special_tax_computation=True))
    assert ev["tax_line16"] is MISSING
    assert us.check_inputs({"special_tax_computation": True})[0].code == "TAX_SPECIAL_UNSUPPORTED"
    ev = g.evaluate({k: v for k, v in inputs().items() if k != "agi_line11"})
    assert ev["tax_line16"] is MISSING


def test_coverage_is_partial_and_evidenced():
    entries = us.coverage_entries()
    e = [x for x in entries if x.year == 2024][0]
    assert e.form == "1040 L12-16" and e.level.name == "CALCULATES" and e.evidence


def test_tampered_or_wrong_package_refuses_to_load(tmp_path, monkeypatch):
    src = us._package_dir(2024)
    dst = tmp_path / "US" / "2024"
    shutil.copytree(src, dst)
    monkeypatch.setattr(us, "_package_dir", lambda y: tmp_path / "US" / str(y))
    data = json.loads((dst / "individual.json").read_text())
    data["rate_schedules"]["single"]["brackets"][1][0] = "11700"
    (dst / "individual.json").write_text(json.dumps(data))
    with pytest.raises(PackageError):  # hash no longer matches the manifest
        us.load_rules(2024)
    import subprocess, sys
    subprocess.run([sys.executable, "tools/build_package.py", str(dst), "2024", "US", "1.0.0"], check=True,
                   capture_output=True)
    with pytest.raises(PackageError, match="printed base"):
        us.load_rules(2024)
