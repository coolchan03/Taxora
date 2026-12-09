"""Net investment income tax for individuals: Form 8960 lines 12-17 (2025).

Thresholds from the printed 2025 Form 8960 Instructions
(https://www.irs.gov/pub/irs-pdf/i8960.pdf, sha256 b10fbb23ff4a053db197285497a00914c558e3ae0cdf5c956b7c0c7867376428):
$250,000 married filing jointly, $125,000 married filing separately, $200,000 single or
head of household. Qualifying surviving spouse uses the $250,000 joint threshold. The
3.8% rate is from Form 8960 line 17. Half-up rounding to cents. Net investment income
and MAGI remain reviewed inputs; Parts I-II are not computed here. Review-only.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora.diagnostics import DiagnosticError, make
from taxora.money import money
from .source_registry import get_source


class NiitError(DiagnosticError):
    pass


VERSION="2025.US.8960.reviewed.2"
THRESHOLD = {"mfj": Decimal("250000"), "mfs": Decimal("125000"),
             "single": Decimal("200000"), "hoh": Decimal("200000"),
             "qss": Decimal("250000")}
SOURCE_RECORDS={"form":get_source("f8960",2025),"instructions":get_source("i8960",2025)}
SOURCES={key:source.url for key,source in SOURCE_RECORDS.items()}
SOURCE_HASHES={key:source.sha256 for key,source in SOURCE_RECORDS.items()}


def _refused(line: str, message: str, fix: str):
    raise NiitError(make("blocker", "Form 8960", line, message, fix))


def net_investment_income_tax(nii: str, magi: str, status: str) -> str:
    if status not in THRESHOLD:
        _refused("12", "Filing status is not supported for Form 8960 in this package.", "Select a supported filing status.")
    try:
        line12 = money(nii)
    except (TypeError, ValueError):
        _refused("12", "Net investment income must be a valid amount.", "Enter a dollar amount for net investment income.")
    if line12 < 0:
        _refused("12", "Net investment income cannot be negative.", "Enter zero or a positive amount for net investment income.")
    try:
        line13 = money(magi)
    except (TypeError, ValueError):
        _refused("13", "Modified adjusted gross income must be a valid amount.", "Enter a dollar amount for modified adjusted gross income.")
    return _line_candidates(line12,line13,status)["17"]


def _line_candidates(nii,magi,status):
    threshold=THRESHOLD[status]
    line15=max(Decimal("0"),magi-threshold)
    line16=min(nii,line15)
    line17=(line16*Decimal("0.038")).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)
    return {"12":f"{nii:.2f}","13":f"{magi:.2f}","14":f"{threshold:.2f}",
        "15":f"{line15:.2f}","16":f"{line16:.2f}","17":f"{line17:.2f}"}


def review_record(record):
    """Validate a reviewed Form 8960 record for desktop integration."""
    if not isinstance(record, dict) or set(record) != {"nii", "magi", "status"}:
        _refused("record", "Form 8960 review requires nii, magi and status.",
                 "Provide the three reviewed Form 8960 inputs.")
    net_investment_income_tax(record["nii"],record["magi"],record["status"])
    nii=money(record["nii"]);magi=money(record["magi"])
    lines=_line_candidates(nii,magi,record["status"])
    return {"schema":"taxora/form8960-individual-workpaper/2","version":VERSION,
        "line17":lines["17"],"line_candidates":lines,"sources":dict(SOURCES),
        "source_hashes":dict(SOURCE_HASHES)}
