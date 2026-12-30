#!/usr/bin/env python3
"""Audit official historical rule years 2010-2024.

This is a deterministic inventory of what the repository can actually support for
individual federal tax years 2010 through 2024.  A year is marked "verified" only
when all three of these hold from official IRS sources pinned in this repository:

  1. the required official forms/instructions/Rev. Proc. are pinned in a
     data/irs-*-pdf-sha256.json manifest with an irs.gov URL and SHA-256;
  2. the year's rule data exists in its own module and hash-checks;
  3. a calculation engine for the year runs.

No year is filing-ready.  Years 2010-2024 are reported as "partial" because only
part of the individual (and, for 2024, business) return is built.  Years 2010-2017
have pinned official core forms/instructions, year rule data, a Form 1040 engine with
Schedules B, C, SE and D, Form 8615 (ordinary routes), the main credits/EIC and the
Schedule D/8615 entry screens, plus review-copy printing for the core.

Usage:
    python scripts/check_historical_rule_years.py
    python scripts/check_historical_rule_years.py --check
    python scripts/check_historical_rule_years.py --json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from importlib import import_module
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

YEARS = tuple(range(2010, 2025))
STATUSES = ("verified", "partial", "missing", "blocked")
MANIFEST_2018_2023 = "data/irs-2018-2023-pdf-sha256.json"
MANIFEST_2024 = "data/irs-2024-pdf-sha256.json"
MANIFEST_2010_2017 = "data/irs-2010-2017-pdf-sha256.json"

CORE_2010_2017 = (
    "f1040--{y}.pdf", "i1040gi--{y}.pdf",
    "f1040sb--{y}.pdf", "f1040sc--{y}.pdf", "i1040sc--{y}.pdf",
    "f1040sse--{y}.pdf", "i1040sse--{y}.pdf",
)

CORE_2018_2023 = (
    "f1040--{y}.pdf", "i1040gi--{y}.pdf",
    "f1040s1--{y}.pdf", "f1040s2--{y}.pdf", "f1040s3--{y}.pdf",
    "f1040sb--{y}.pdf", "i1040sb--{y}.pdf",
    "f1040sc--{y}.pdf", "i1040sc--{y}.pdf",
    "f1040sse--{y}.pdf", "i1040sse--{y}.pdf",
)
CORE_2018_EXTRA = ("f1040s4--2018.pdf", "f1040s5--2018.pdf")
CORE_2022_2023_EXTRA = ("i1040sd--2022.pdf", "i1040sd--2023.pdf")

REQUIRED_2024 = (
    "rp-23-34.pdf", "i1040gi--2024.pdf", "f1040--2024.pdf",
    "f1040s1--2024.pdf", "f1040s2--2024.pdf", "f1040s3--2024.pdf",
    "f1040sa--2024.pdf", "f1040sb--2024.pdf", "f1040sc--2024.pdf",
    "f1040sd--2024.pdf", "f1040se--2024.pdf", "f1040sf--2024.pdf",
    "f1040sse--2024.pdf", "i1040sse--2024.pdf",
    "f6251--2024.pdf", "i6251--2024.pdf",
    "f8960--2024.pdf", "i8960--2024.pdf",
    "f8995--2024.pdf", "f8995a--2024.pdf", "i8995a--2024.pdf",
    "f8889--2024.pdf", "i8889--2024.pdf",
    "f7206--2024.pdf", "i7206--2024.pdf",
    "i1040sd--2024.pdf",
)

# 2018-2023: per-year gap notes, kept small and tied to docs/WHAT_IS_MISSING.md.
_GAP_2018_2021 = (
    "Core Form 1040 / Schedules 1-3 (1-5 in 2018), B, C, SE, standard deduction, "
    "tax table, QDCGT worksheet and tax computation only.",
    "No screens, official-form printing (manifest pins only; PDFs are not committed), "
    "Schedule D Tax Worksheet, EIC, credits (8812/8863/2441 etc.), Forms 8615/6251/8960/8995, "
    "Schedule 1 worksheets, or business/niche/state returns.",
    "Values were transcribed once from the pinned PDFs and have had no second review.",
)
_GAP_2022_2023 = (
    "Core Form 1040 / Schedules 1-3, B, C, SE, standard deduction, tax table, QDCGT "
    "worksheet and tax computation only; the core return refuses Schedule D lines 18/19 "
    "positive (no Schedule D Tax Worksheet in the prior-years return engine).",
    "No screens, official-form printing (manifest pins only; PDFs are not committed), "
    "EIC, credits (8812/8863/2441 etc.), Forms 8615/6251/8960/8995, Schedule 1 worksheets, "
    "or business/niche/state returns.",
    "Schedule D instructions are pinned for the Schedule J 2025 base-year tax worksheet "
    "thresholds; values were transcribed once from the pinned PDFs and have had no second review.",
)
_GAP_2024 = (
    "2024 individual path is built: Form 1040 from data (Schedules 1-3, A, B, C, D, "
    "E Part I, F, SE), 1040 chain/print/PDF, EIC, CTC/ACTC, education credit, Form 6251 AMT, "
    "Form 8960, Forms 8995/8995-A, Forms 8889 and 7206, capital path and 2024 Schedule D Tax "
    "Worksheet; 1120, 1120-S, 1065 and 1120-H paths also exist.",
    "Gaps: print maps for 8889, 7206, 8824 and 4684 (and the Schedule F map check); "
    "Schedule F and Schedule E screens and return flow; 2024 state and niche returns; "
    "1040-NR, 1041, 990, 706 and 709 returns for 2024; no 2024 Schedule 1-A (not issued).",
)

# Per-year source/rule/engine specification.  The manifest and files are checked
# dynamically below, so the table cannot silently drift from what is pinned.
YEAR_SPECS = {}
for _year in range(2010, 2018):
    _req = tuple(f.format(y=_year) for f in CORE_2010_2017)
    _opt = (f"i1040sb--{_year}.pdf",) if _year < 2017 else ()
    YEAR_SPECS[_year] = {
        "status": "partial",
        "manifest": MANIFEST_2010_2017,
        "required_pins": _req,
        "optional_pins": _opt,
        "gaps": (
            "Core Form 1040 / Schedules B, C, SE, Schedule D (ordinary gain/loss; 28% and "
            "section 1250 worksheets refused), Form 8615 (ordinary tax routes), standard "
            "deduction, exemptions, tax table, QDCGT worksheet, tax computation and main "
            "credits/EIC (engine-only; no credit screens), with entry screens and review-copy "
            "printing for the core.",
            "No AMT, Schedule E/F or other schedules, credit screens, Schedule D or 8615 print "
            "maps, or business, niche and state returns; forms that are not built are entered "
            "as reviewed line amounts. No year is filing-ready.",
        ),
    }

for _year in range(2018, 2024):
    _opt = ()
    if _year == 2018:
        _req = tuple(f.format(y=_year) for f in CORE_2018_2023) + CORE_2018_EXTRA
    elif _year in (2022, 2023):
        _req = tuple(f.format(y=_year) for f in CORE_2018_2023)
        _opt = (f"i1040sd--{_year}.pdf",)
    else:
        _req = tuple(f.format(y=_year) for f in CORE_2018_2023)
    YEAR_SPECS[_year] = {
        "status": "partial",
        "manifest": MANIFEST_2018_2023,
        "required_pins": _req,
        "optional_pins": _opt,
        "gaps": _GAP_2022_2023 if _year in (2022, 2023) else _GAP_2018_2021,
        "blocked_components": (),
        "prior_years": True,
    }

YEAR_SPECS[2024] = {
    "status": "partial",
    "manifest": MANIFEST_2024,
    "required_pins": REQUIRED_2024,
    "optional_pins": (),
    "gaps": _GAP_2024,
}


def _record_ok(record):
    """True for a pin with an official irs.gov URL and a 64-hex SHA-256."""
    if not isinstance(record, dict):
        return False
    url = record.get("url", "")
    digest = record.get("sha256", "")
    return (isinstance(url, str) and url.startswith("https://www.irs.gov/")
            and isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest) is not None)


def _load_manifest(path):
    full = ROOT / path
    if not full.is_file():
        return {}
    data = json.loads(full.read_text(encoding="utf-8"))
    records = data.get("files", []) if isinstance(data, dict) else []
    return {str(item.get("file")): item for item in records if isinstance(item, dict)}


def _official_pin_file(year, name):
    if year == 2024 and name == "rp-23-34.pdf":
        return "https://www.irs.gov/pub/irs-drop/rp-23-34.pdf"
    return f"https://www.irs.gov/pub/irs-prior/{name}"


def _check_pins(year, spec, cache):
    manifest = spec.get("manifest")
    required = spec.get("required_pins", ())
    optional = spec.get("optional_pins", ())
    if not manifest:
        return {
            "manifest": None,
            "pinned_count": 0,
            "required_count": 0,
            "required_ok": False,
            "required_present": [],
            "required_missing": [],
            "urls_official": False,
            "optional_present": {},
        }
    if manifest not in cache:
        cache[manifest] = _load_manifest(manifest)
    records = cache[manifest]
    present, missing = [], []
    all_official = True
    for name in required:
        record = records.get(name)
        ok = record is not None and _record_ok(record) and (
            name == "rp-23-34.pdf" or record.get("url") == _official_pin_file(year, name))
        if ok:
            present.append(name)
        else:
            missing.append(name)
        if record is not None and not _record_ok(record):
            all_official = False
    optional_present = {name: bool(records.get(name) and _record_ok(records[name])) for name in optional}
    pinned_count = 0
    for name, record in records.items():
        if record and _record_ok(record):
            if year == 2024 and (name == "rp-23-34.pdf" or name.endswith("--2024.pdf")):
                pinned_count += 1
            elif year != 2024 and name.endswith(f"--{year}.pdf"):
                pinned_count += 1
    return {
        "manifest": manifest,
        "pinned_count": pinned_count,
        "required_count": len(required),
        "required_ok": not missing,
        "required_present": present,
        "required_missing": missing,
        "urls_official": all_official,
        "optional_present": optional_present,
    }


def _table_hash(table):
    return hashlib.sha256(json.dumps(table, separators=(",", ":")).encode()).hexdigest()


def _check_prior_year_rules(year):
    """Rule data for 2018-2023 live in yYYYY.py and table_YYYY.py."""
    checks = []
    rule_file = f"taxora/prior_years/y{year}.py"
    table_file = f"taxora/prior_years/table_{year}.py"
    test_file = f"tests/test_prior_years_{year}.py"
    ok = True
    for rel in (rule_file, table_file):
        exists = (ROOT / rel).is_file()
        checks.append((rel, "file", exists))
        ok = ok and exists
    if (ROOT / rule_file).is_file():
        try:
            module = import_module(f"taxora.prior_years.y{year}")
            data = getattr(module, "DATA")
            needed = ("deduction", "computation", "zero_top", "fifteen_top", "schedules", "form1040", "se", "roles")
            has_keys = isinstance(data, dict) and all(key in data for key in needed)
            checks.append((f"{rule_file}:DATA keys", "rule data", has_keys))
            ok = ok and has_keys
        except Exception as exc:  # pragma: no cover - defensive, reported by --check
            checks.append((rule_file, f"import failed: {exc}", False))
            ok = False
    if (ROOT / table_file).is_file():
        try:
            module = import_module(f"taxora.prior_years.table_{year}")
            matches = _table_hash(module.TABLE) == module.TABLE_SHA256
            checks.append((f"{table_file}:TABLE_SHA256", "integrity", matches))
            ok = ok and matches
        except Exception as exc:  # pragma: no cover
            checks.append((table_file, f"import failed: {exc}", False))
            ok = False
    test_exists = (ROOT / test_file).is_file()
    checks.append((test_file, "hand-checked tests", test_exists))
    ok = ok and test_exists
    files = [rule_file, table_file, test_file]
    return ok, files, checks


def _check_2024_rules():
    checks = []
    ok = True
    for rel in (
        "taxora/year_rules.py", "taxora/individual_regular_tax.py",
        "taxora/individual_deductions.py", "taxora/amt_6251.py",
        "taxora/schedule_se.py", "taxora/niit_8960.py",
        "taxora/individual_schedules_2_3.py", "taxora/eic_2024.py",
        "taxora/schedule_d_1040.py", "taxora/schedule_d_tax_worksheet.py",
        "taxora/form1040_from_data.py", "taxora/form1040_print_2024.py",
        "taxora/form1040_pdf.py", "taxora/form1040_chain.py",
        "taxora/tax_table_2024.py", "taxora/eic_table_2024.py",
    ):
        exists = (ROOT / rel).is_file()
        checks.append((rel, "file", exists))
        ok = ok and exists
    try:
        rules = import_module("taxora.year_rules")
        has_year = 2024 in rules.SUPPORTED_YEARS and 2024 in rules.RULES and 2024 in rules.SOURCES
        checks.append(("taxora/year_rules.py:2024", "rule data", has_year))
        ok = ok and has_year
        detail = rules.rules_for(2024)
        keys = ("standard_deduction", "brackets", "high", "zero_rate_top", "fifteen_rate_top",
                "qbi_threshold", "se", "amt", "niit_threshold", "eic")
        has_keys = all(k in detail for k in keys)
        checks.append(("taxora/year_rules.py:rules_for(2024)", "rule data", has_keys))
        ok = ok and has_keys
    except Exception as exc:  # pragma: no cover
        checks.append(("taxora/year_rules.py", f"check failed: {exc}", False))
        ok = False
    for module_name in ("taxora.tax_table_2024", "taxora.eic_table_2024"):
        try:
            module = import_module(module_name)
            if module_name.endswith("eic_table_2024"):
                matches = _table_hash([module.TABLE, module.FOOTNOTES]) == module.TABLE_SHA256
            else:
                matches = _table_hash(module.TABLE) == module.TABLE_SHA256
            checks.append((f"{module_name.replace('.', '/')}.py:TABLE_SHA256", "integrity", matches))
            ok = ok and matches
        except Exception as exc:  # pragma: no cover
            checks.append((module_name, f"check failed: {exc}", False))
            ok = False
    return ok, ["taxora/year_rules.py", "taxora/tax_table_2024.py", "taxora/eic_table_2024.py"], checks


def _check_prior_year_engine(year):
    """Run a few deterministic calls through the 2018-2023 core engine."""
    checks = []
    ok = True
    try:
        engine = import_module("taxora.prior_years.engine")
        if year not in engine.YEAR_DATA:
            checks.append(("prior_years.engine:YEAR_DATA", "engine", False))
            return False, ["taxora/prior_years/engine.py"], checks
        checks.append(("prior_years.engine:YEAR_DATA", "engine", True))
        tax_value = engine.tax(year, "single", "50000")
        deduction = engine.standard_deduction(year, "single")
        schedule = engine.schedule(year, 1, {})
        works = tax_value > 0 and deduction > 0 and isinstance(schedule, dict)
        checks.append((f"prior_years.engine.tax({year})", "engine call", bool(works)))
        ok = ok and bool(works)
    except Exception as exc:  # pragma: no cover
        checks.append(("taxora/prior_years/engine.py", f"call failed: {exc}", False))
        ok = False
    return ok, [
        "taxora/prior_years/engine.py",
        f"taxora/prior_years/y{year}.py",
        f"taxora/prior_years/table_{year}.py",
    ], checks


def _check_2024_engine():
    checks = []
    ok = True
    try:
        rules = import_module("taxora.year_rules")
        checks.append(("year_rules.rules_for(2024)", "engine call", bool(rules.rules_for(2024))))
    except Exception as exc:  # pragma: no cover
        checks.append(("year_rules.rules_for(2024)", f"call failed: {exc}", False))
        ok = False
    try:
        regular = import_module("taxora.individual_regular_tax")
        due, _trace = regular.ordinary_tax(5_000_000, "single", 2024)
        works = isinstance(due, int) and due > 0
        checks.append(("individual_regular_tax.ordinary_tax(..., 2024)", "engine call", works))
        ok = ok and works
    except Exception as exc:  # pragma: no cover
        checks.append(("taxora/individual_regular_tax.py", f"call failed: {exc}", False))
        ok = False
    try:
        amt = import_module("taxora.amt_6251")
        checks.append(("taxora.amt_6251.py:amt_2024", "engine", callable(getattr(amt, "amt_2024", None))))
        ok = ok and callable(getattr(amt, "amt_2024", None))
    except Exception as exc:  # pragma: no cover
        checks.append(("taxora/amt_6251.py", f"import failed: {exc}", False))
        ok = False
    return ok, [
        "taxora/year_rules.py",
        "taxora/individual_regular_tax.py",
        "taxora/individual_deductions.py",
        "taxora/amt_6251.py",
        "taxora/schedule_se.py",
        "taxora/niit_8960.py",
        "taxora/eic_2024.py",
        "taxora/form1040_from_data.py",
        "taxora/schedule_d_1040.py",
        "taxora/schedule_d_tax_worksheet.py",
        "taxora/form1040_print_2024.py",
        "taxora/form1040_pdf.py",
    ], checks


def _check_pre2018_rules(year):
    """Rule data for 2010-2017 live in pre2018/yYYYY.py and pre2018/table_YYYY.py."""
    checks = []
    rule_file = f"taxora/prior_years/pre2018/y{year}.py"
    table_file = f"taxora/prior_years/pre2018/table_{year}.py"
    test_file = "tests/test_prior_years_pre2018.py"
    ok = True
    for rel in (rule_file, table_file, test_file):
        exists = (ROOT / rel).is_file()
        checks.append((rel, "file", exists))
        ok = ok and exists
    if (ROOT / rule_file).is_file():
        try:
            module = import_module(f"taxora.prior_years.pre2018.y{year}")
            data = getattr(module, "DATA")
            needed = ("deduction", "exemption", "computation", "zero_top", "fifteen_top",
                      "form1040", "after_tax", "se")
            has_keys = isinstance(data, dict) and all(key in data for key in needed)
            checks.append((f"{rule_file}:DATA keys", "rule data", has_keys))
            ok = ok and has_keys
        except Exception as exc:  # pragma: no cover - defensive, reported by --check
            checks.append((rule_file, f"import failed: {exc}", False))
            ok = False
    if (ROOT / table_file).is_file():
        try:
            module = import_module(f"taxora.prior_years.pre2018.table_{year}")
            matches = _table_hash(module.TABLE) == module.TABLE_SHA256
            checks.append((f"{table_file}:TABLE_SHA256", "integrity", matches))
            ok = ok and matches
        except Exception as exc:  # pragma: no cover
            checks.append((table_file, f"import failed: {exc}", False))
            ok = False
    return ok, [rule_file, table_file, test_file], checks


def _check_pre2018_engine(year):
    """Run the 2010-2017 core engine: tax table and Form 1040 lines."""
    checks = []
    ok = True
    engine_file = "taxora/prior_years/pre2018/engine.py"
    exists = (ROOT / engine_file).is_file()
    checks.append((engine_file, "file", exists))
    ok = ok and exists
    try:
        engine = import_module("taxora.prior_years.pre2018.engine")
        engine.data_for(year)
        due = engine.tax(year, "single", 200000)
        checks.append((f"pre2018.engine.tax({year}, 'single', 200000)", "engine call", due > 0))
        ok = ok and due > 0
        result = engine.form1040(year, "single", lines={"7": "50000"}, exemptions=1)
        agi = result["lines"].get("37")
        works = agi is not None and agi > 0 and result.get("return_complete") is False
        checks.append((f"pre2018.engine.form1040({year}, ...)", "engine call", works))
        ok = ok and works
    except Exception as exc:  # pragma: no cover
        checks.append((engine_file, f"call failed: {exc}", False))
        ok = False
    return ok, [engine_file, "taxora/prior_years/screens.py", "taxora/prior_years/printing_2010_2017.py"], checks


def audit_year(year, *, _manifest_cache=None):
    """Return the audit record for one year 2010-2024."""
    if year not in range(2010, 2025):
        raise ValueError("year must be 2010 through 2024")
    spec = YEAR_SPECS[year]
    cache = _manifest_cache if _manifest_cache is not None else {}
    pins = _check_pins(year, spec, cache)
    if year <= 2017:
        rules_ok, rule_files, rule_checks = _check_pre2018_rules(year)
        engine_ok, engine_files, engine_checks = _check_pre2018_engine(year)
        verified_scope = ("Core Form 1040 only (Schedules B, C, SE, standard deduction, exemptions, "
                          "tax table and QDCGT/tax computation), with screens and review-copy printing")
    elif spec.get("prior_years"):
        rules_ok, rule_files, rule_checks = _check_prior_year_rules(year)
        engine_ok, engine_files, engine_checks = _check_prior_year_engine(year)
        verified_scope = ("Form 1040 core only (Schedules 1-3; 1-5 in 2018), "
                          "Schedules B, C, SE, standard deduction, tax table and QDCGT/tax computation")
    elif year == 2024:
        rules_ok, rule_files, rule_checks = _check_2024_rules()
        engine_ok, engine_files, engine_checks = _check_2024_engine()
        verified_scope = ("2024 individual path and built 2024 business forms listed in "
                          "docs/WHAT_IS_MISSING.md section 4 (partial printing and no state/niche returns)")
    else:
        rules_ok, rule_files, rule_checks = False, [], []
        engine_ok, engine_files, engine_checks = False, [], []
        verified_scope = None
    result = {
        "year": year,
        "status": spec["status"],
        "official_pins_ok": bool(pins["required_ok"] and pins["urls_official"]),
        "pins": pins,
        "rule_data_ok": bool(rules_ok),
        "rule_data": {"files": rule_files, "checks": rule_checks},
        "engine_ok": bool(engine_ok),
        "engines": {"files": engine_files, "checks": engine_checks},
        "gaps": list(spec.get("gaps", ())),
        "blocked_components": list(spec.get("blocked_components", ())),
        "verified_scope": verified_scope,
        "filing_ready": False,
    }
    # Optional pin note (the 2022/2023 Schedule D instructions).
    missing_optional = [name for name, present in pins.get("optional_present", {}).items() if not present]
    for name in missing_optional:
        result["gaps"].append(f"Optional official pin {name} is not present in {spec.get('manifest')}.")
    return result


def audit_all():
    cache = {}
    return [audit_year(year, _manifest_cache=cache) for year in YEARS]


def check_inventory(records):
    """Return a list of invariant failures (empty when the inventory is honest)."""
    errors = []
    seen = set()
    for row in records:
        year = row.get("year")
        if year in seen:
            errors.append(f"{year}: duplicate year row")
        seen.add(year)
        status = row.get("status")
        if status not in STATUSES:
            errors.append(f"{year}: unknown status {status!r}")
        if year in range(2010, 2018) and status == "verified":
            errors.append(f"{year}: no official 2010-2017 sources are pinned; cannot claim verified")
        if status == "verified":
            if not row.get("official_pins_ok"):
                errors.append(f"{year}: claimed verified without official pinned sources")
            if not row.get("rule_data_ok"):
                errors.append(f"{year}: claimed verified without year rule data")
            if not row.get("engine_ok"):
                errors.append(f"{year}: claimed verified without a working calculation engine")
            if not row.get("verified_scope"):
                errors.append(f"{year}: claimed verified without a named verified scope")
        if status == "partial" and not (row.get("official_pins_ok") and row.get("rule_data_ok") and row.get("engine_ok")):
            errors.append(f"{year}: partial year lacks pinned sources, rule data or engine")
    missing_years = sorted(set(YEARS) - seen)
    if missing_years:
        errors.append(f"inventory is missing years {missing_years}")
    if any(row.get("filing_ready") for row in records):
        errors.append("no historical year may be marked filing-ready")
    return errors


def _summary(records):
    counts = {status: 0 for status in STATUSES}
    for row in records:
        counts[row["status"]] += 1
    return counts


def format_table(records):
    lines = [
        "year  status   pins           rules  engine  verified scope / gaps",
        "----  -------  -------------  -----  ------  ---------------------------------------",
    ]
    for row in records:
        pins = row["pins"]
        pin_text = f"{pins['pinned_count']} ({pins['required_count']} req)"
        lines.append(
            f"{row['year']}  {row['status']:<7}  {pin_text:<13}  "
            f"{'yes' if row['rule_data_ok'] else 'no':<5}  "
            f"{'yes' if row['engine_ok'] else 'no':<6}  "
            f"{row['verified_scope'] or row['gaps'][0]}"
        )
    counts = _summary(records)
    lines.append("")
    lines.append("Summary: " + ", ".join(f"{counts[status]} {status}" for status in STATUSES) + ".")
    lines.append("No year is filing-ready. 2010-2024 are partial; 2010-2017 cover the core Form 1040 / Schedules B, C, SE and D, Form 8615 (ordinary routes) and the main credits/EIC.")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="exit nonzero on any invariant failure")
    parser.add_argument("--json", action="store_true", help="print the inventory as JSON")
    args = parser.parse_args(argv)
    records = audit_all()
    errors = check_inventory(records)
    if args.json:
        print(json.dumps({"years": records, "errors": errors}, indent=2, sort_keys=True))
    else:
        print(format_table(records))
        if records:
            for row in records:
                if row["gaps"] and row["status"] == "partial":
                    print(f"{row['year']} gap: {row['gaps'][0]}")
    if args.check:
        if errors:
            print("\nCHECK FAILED:", file=sys.stderr)
            for error in errors:
                print(f"  - {error}", file=sys.stderr)
            return 1
        print("\nCHECK OK: official pins, rule data, engines and status labels are consistent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
