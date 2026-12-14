"""Federal individual income tax (Form 1040) from official IRS sources.

Covers Form 1040 lines 12 to 16 for the years that have a package:
the standard deduction, taxable income and the regular tax from the Tax
Table or the Tax Rate Schedules. Amounts come from the year package, built
from the Revenue Procedure and the Form 1040 instructions it cites. When a
package loads, the printed base amounts are recomputed from the thresholds
and rates and every sample row from the official Tax Table is recomputed;
a package that disagrees does not load.

Not covered (the tax node stays MISSING when these apply, so nothing is
guessed): the Qualified Dividends and Capital Gain Tax Worksheet, Schedule D
Tax Worksheet, Form 8615, Schedule J, Form 2555 and any other special
computation of line 16; the QBI deduction itself (line 13 is an input).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal
from importlib import resources
from pathlib import Path
from typing import Mapping

from ..coverage import CoverageEntry, CoverageLevel
from ..diagnostics import Diagnostic, Severity
from ..graph import MISSING, ComputedNode, Graph, InputNode
from ..money import Money
from ..years import PackageError, PackageRegistry, YearPackage

__all__ = ["FILING_STATUSES", "IndividualRules", "load_rules", "installed_years", "schedule_tax", "table_tax",
           "regular_tax", "standard_deduction", "build_graph", "coverage_entries"]

FILING_STATUSES = ("single", "mfj", "mfs", "hoh", "qss")
FORMULA_VERSION = "1"


@dataclass(frozen=True)
class Schedule:
    citation: str
    brackets: tuple[tuple[Decimal, Decimal], ...]  # (threshold, rate)
    bases: tuple[Decimal, ...]


@dataclass(frozen=True)
class IndividualRules:
    tax_year: int
    schedules: Mapping[str, Schedule]
    status_schedule: Mapping[str, str]
    table: Mapping
    std: Mapping
    sources: Mapping[str, str]
    package_hash: str

    def schedule_for(self, status: str) -> Schedule:
        if status not in FILING_STATUSES:
            raise ValueError(f"unknown filing status {status!r}")
        return self.schedules[self.status_schedule[status]]


def _d(x: str) -> Decimal:
    if not isinstance(x, str):
        raise PackageError("package amounts must be strings")
    return Decimal(x)


def _bases(brackets) -> tuple[Decimal, ...]:
    out, base = [Decimal(0)], Decimal(0)
    for (lo, rate), (hi, _) in zip(brackets, brackets[1:]):
        base += (hi - lo) * rate
        out.append(base)
    return tuple(out)


def _package_dir(year: int) -> Path:
    return Path(str(resources.files("taxora") / "packages" / "US" / str(year)))


def installed_years() -> list[int]:
    root = Path(str(resources.files("taxora") / "packages" / "US"))
    return sorted(int(p.name) for p in root.iterdir() if (p / "individual.json").is_file())


def load_rules(year: int, registry: PackageRegistry | None = None) -> IndividualRules:
    reg = registry or PackageRegistry()
    pkg: YearPackage = reg.install_dir(_package_dir(year))
    data = json.loads(pkg.read("individual.json"))
    if data["tax_year"] != year:
        raise PackageError("package year does not match")
    schedules = {}
    for key, s in data["rate_schedules"].items():
        brackets = tuple((_d(t), _d(r)) for t, r in s["brackets"])
        if brackets[0][0] != 0 or any(a[0] >= b[0] for a, b in zip(brackets, brackets[1:])):
            raise PackageError(f"{key}: thresholds must start at 0 and increase")
        computed = _bases(brackets)
        printed = tuple(_d(b) for b in s["printed_bases"])
        if computed != printed:
            raise PackageError(f"{key}: printed base amounts disagree with thresholds and rates")
        schedules[key] = Schedule(s["citation"], brackets, computed)
    rules = IndividualRules(year, schedules, data["status_schedule"], data["tax_table"], data["standard_deduction"],
                            data["sources"], pkg.package_hash)
    for check in data.get("checks", []):
        got = regular_tax(rules, check["status"], Money(check["taxable_income"]))
        if got != Money(check["tax"]):
            raise PackageError(f"official check failed: {check['source']} expected {check['tax']}, got {got}")
    return rules


def schedule_tax(rules: IndividualRules, status: str, taxable_income: Money) -> Money:
    """Exact tax from the Tax Rate Schedule, in cents."""
    ti = taxable_income.amount
    if ti <= 0:
        return Money(0)
    s = rules.schedule_for(status)
    idx = max(i for i, (t, _) in enumerate(s.brackets) if ti > t or t == 0)
    lo, rate = s.brackets[idx]
    return Money(s.bases[idx] + (ti - lo) * rate).round_cents()


def table_tax(rules: IndividualRules, status: str, taxable_income: Money) -> Money:
    """Tax Table amount: the schedule tax at the middle of the row, to the dollar."""
    t = rules.table
    ti = taxable_income.amount
    if ti >= _d(t["below_use_table"]):
        raise ValueError("the Tax Table only covers taxable income below its limit")
    if ti < _d(t["zero_below"]):
        return Money(0)
    for band in t["bands"]:
        lo, hi, width = _d(band["from"]), _d(band["to"]), _d(band["width"])
        if lo <= ti < hi:
            row = lo + ((ti - lo) / width).to_integral_value(ROUND_FLOOR) * width
            return schedule_tax(rules, status, Money(row + width / 2)).round_dollars()
    raise PackageError("taxable income falls outside every Tax Table band")


def regular_tax(rules: IndividualRules, status: str, taxable_income: Money) -> Money:
    if taxable_income.amount < _d(rules.table["below_use_table"]):
        return table_tax(rules, status, taxable_income)
    return schedule_tax(rules, status, taxable_income)


def standard_deduction(rules: IndividualRules, status: str, *, taxpayer_65: bool = False, taxpayer_blind: bool = False,
                       spouse_65: bool = False, spouse_blind: bool = False, claimed_as_dependent: bool = False,
                       earned_income: Money = Money(0), spouse_itemizes: bool = False) -> Money:
    std = rules.std
    if status == "mfs" and spouse_itemizes:
        return Money(0)  # IRC §63(c)(6)(A)
    basic = Money(std["basic"][status])
    if claimed_as_dependent:
        floor = Money(std["dependent_minimum"]).max(earned_income + Money(std["dependent_earned_income_addition"]))
        basic = basic.min(floor)
    boxes = int(taxpayer_65) + int(taxpayer_blind)
    if status in {"mfj", "mfs"}:
        boxes += int(spouse_65) + int(spouse_blind)
    per_box = Money(std["additional_unmarried"] if status in {"single", "hoh"} else std["additional_married_or_qss"])
    return basic + per_box * boxes


def build_graph(rules: IndividualRules) -> Graph:
    y = rules.tax_year
    std_cite = rules.std["citation"]
    inputs = ["filing_status", "agi_line11", "itemize", "itemized_deductions", "qbi_deduction_line13",
              "taxpayer_65", "taxpayer_blind", "spouse_65", "spouse_blind", "claimed_as_dependent",
              "earned_income", "spouse_itemizes", "special_tax_computation"]

    def std(status, t65, tb, s65, sb, dep, earned, sp_item):
        return standard_deduction(rules, status, taxpayer_65=t65, taxpayer_blind=tb, spouse_65=s65, spouse_blind=sb,
                                  claimed_as_dependent=dep, earned_income=earned, spouse_itemizes=sp_item)

    def deduction(itemize, itemized, standard, status, sp_item):
        if status == "mfs" and sp_item:
            return itemized  # must itemize when the spouse does
        return itemized if itemize else standard

    def tax(special, status, ti):
        return MISSING if special else regular_tax(rules, status, ti)

    nodes = [InputNode(i) for i in inputs] + [
        ComputedNode("standard_deduction", ("filing_status", "taxpayer_65", "taxpayer_blind", "spouse_65",
                                            "spouse_blind", "claimed_as_dependent", "earned_income", "spouse_itemizes"),
                     std, std_cite, FORMULA_VERSION, f"{y} standard deduction"),
        ComputedNode("deduction_line12", ("itemize", "itemized_deductions", "standard_deduction", "filing_status",
                                          "spouse_itemizes"), deduction, "IRC §63(b), (e); Form 1040 line 12",
                     FORMULA_VERSION),
        ComputedNode("taxable_income_line15", ("agi_line11", "deduction_line12", "qbi_deduction_line13"),
                     lambda agi, ded, qbi: (agi - ded - qbi).clamp_floor_zero(), "IRC §63(a); Form 1040 line 15",
                     FORMULA_VERSION),
        ComputedNode("tax_line16", ("special_tax_computation", "filing_status", "taxable_income_line15"), tax,
                     f"IRC §1(j); {rules.sources.get('i1040tt-' + str(y), 'Form 1040 Tax Table')}", FORMULA_VERSION,
                     "Regular tax; MISSING when a special computation applies"),
    ]
    return Graph(nodes, version=f"us-1040-{y}-{rules.package_hash[:12]}")


def check_inputs(values: Mapping[str, object]) -> list[Diagnostic]:
    d = []
    if values.get("filing_status") == "mfs" and (values.get("spouse_65") or values.get("spouse_blind")):
        d.append(Diagnostic("STD_MFS_SPOUSE_BOX", Severity.WARNING,
                            "Spouse age or blindness boxes on a separate return apply only if the spouse had no "
                            "gross income, isn't filing and can't be claimed as a dependent.", "standard_deduction",
                            citation="IRC §63(f)(1)(B), (f)(2)(B); Form 1040 instructions line 12"))
    if values.get("special_tax_computation"):
        d.append(Diagnostic("TAX_SPECIAL_UNSUPPORTED", Severity.CRITICAL,
                            "Line 16 needs a special computation that Taxora does not cover yet.", "tax_line16"))
    return d


def coverage_entries() -> list[CoverageEntry]:
    out = []
    for y in installed_years():
        rules = load_rules(y)
        out.append(CoverageEntry(y, "US", "1040 L12-16", CoverageLevel.CALCULATES,
                                 tuple(rules.sources.values()) + ("tests/test_us_individual.py",
                                                                  f"package {rules.package_hash}"),
                                 "Regular tax and standard deduction only; special line 16 computations not covered"))
    return out
