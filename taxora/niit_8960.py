"""Review-only 2025 individual Form 8960 line calculations.

Thresholds from the printed 2025 Form 8960 Instructions
(https://www.irs.gov/pub/irs-pdf/i8960.pdf, sha256 b10fbb23ff4a053db197285497a00914c558e3ae0cdf5c956b7c0c7867376428):
$250,000 married filing jointly, $125,000 married filing separately, $200,000 single or
head of household. Qualifying surviving spouse uses the $250,000 joint threshold. The
3.8% rate is from Form 8960 line 17. Half-up rounding to cents. Net investment income
and MAGI are reviewed inputs; the Part I/II line totals use the reviewed line
amounts supplied by upstream workpapers. Source classification and eligibility
remain outside this component. Review-only.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora.diagnostics import DiagnosticError, make
from taxora.money import money
from .source_registry import get_source


class NiitError(DiagnosticError):
    pass


VERSION="2025.US.8960.reviewed.3"
THRESHOLD = {"mfj": Decimal("250000"), "mfs": Decimal("125000"),
             "single": Decimal("200000"), "hoh": Decimal("200000"),
             "qss": Decimal("250000")}
PART_I={"1","2","3","4a","4b","5a","5b","5c","6","7"}
PART_II={"9a","9b","9c","10"}
NONNEGATIVE={"1","2","3","9a","9b","9c"}
SOURCE_RECORDS={"form":get_source("f8960",2025),"instructions":get_source("i8960",2025)}
SOURCES={key:source.url for key,source in SOURCE_RECORDS.items()}
SOURCE_HASHES={key:source.sha256 for key,source in SOURCE_RECORDS.items()}


def _refused(line: str, message: str, fix: str):
    raise NiitError(make("blocker", "Form 8960", line, message, fix))


def net_investment_income_tax(nii: str, magi: str, status: str) -> str:
    if type(status) is not str or status not in THRESHOLD:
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
    if not isinstance(record,dict):
        _refused("record","Form 8960 review requires an object.","Provide the reviewed Form 8960 inputs.")
    if set(record)=={"nii","magi","status"}:
        line17=net_investment_income_tax(record["nii"],record["magi"],record["status"])
        nii=money(record["nii"]);magi=money(record["magi"])
        lines=_line_candidates(nii,magi,record["status"])
        return {"schema":"taxora/form8960-individual-workpaper/3","version":VERSION,
            "line17":line17,"line_candidates":lines,"sources":dict(SOURCES),
            "source_hashes":dict(SOURCE_HASHES)}
    expected={"schema","tax_year","status","magi","scope_reviewed","part_i","part_ii"}
    if set(record)!=expected:
        _refused("record", "Invalid Form 8960 input shape.",
                 "Provide either the legacy tax inputs or the complete reviewed individual form.")
    if record["schema"]!="taxora/reviewed-form8960-individual/1" or type(record["tax_year"]) is not int or record["tax_year"]!=2025:
        _refused("record","Unsupported Form 8960 schema or tax year.","Select the reviewed 2025 individual form schema.")
    if record["scope_reviewed"] is not True:
        _refused("scope","Form 8960 scope must be explicitly reviewed.","Confirm the return is within the supported individual calculation scope.")
    status=record["status"]
    if type(status) is not str or status not in THRESHOLD:
        _refused("14","Filing status is not supported for Form 8960.","Select a supported individual filing status.")
    for name,keys in (("part_i",PART_I),("part_ii",PART_II)):
        values=record[name]
        if type(values) is not dict or set(values)!=keys:
            _refused(name,"Form 8960 part has missing or unknown line amounts.","Provide every reviewed line amount for Parts I and II.")
    part_i={};part_ii={}
    for target,source in ((part_i,record["part_i"]),(part_ii,record["part_ii"])):
        for line,value in source.items():
            try:amount=money(value)
            except (TypeError,ValueError):
                _refused(line,"Form 8960 line amount is invalid.","Enter a reviewed dollar amount with no more than two decimal places.")
            if line=="9c" and amount!=0:
                _refused(line,"Miscellaneous investment expenses are not deductible in computing 2025 net investment income.","Enter zero on line 9c and reconcile any permitted expense to its applicable Form 8960 line.")
            if line in NONNEGATIVE and amount<0:
                _refused(line,"This Form 8960 income or expense line cannot be negative.","Enter zero or a positive reviewed amount.")
            target[line]=amount
    part_i["4c"]=part_i["4a"]+part_i["4b"]
    part_i["5d"]=part_i["5a"]+part_i["5b"]+part_i["5c"]
    part_i["8"]=sum((part_i[line] for line in ("1","2","3","4c","5d","6","7")),Decimal("0"))
    part_ii["9d"]=part_ii["9a"]+part_ii["9b"]+part_ii["9c"]
    part_ii["11"]=part_ii["9d"]+part_ii["10"]
    line12=max(Decimal("0"),part_i["8"]-part_ii["11"])
    try:magi=money(record["magi"])
    except (TypeError,ValueError):
        _refused("13","Modified adjusted gross income must be a valid amount.","Enter reviewed modified adjusted gross income.")
    lines={**{k:f"{v:.2f}" for k,v in part_i.items()},
        **{k:f"{v:.2f}" for k,v in part_ii.items()},
        **_line_candidates(line12,magi,status)}
    return {"schema":"taxora/form8960-individual-workpaper/3","version":VERSION,
        "line17":lines["17"],"line_candidates":lines,"sources":dict(SOURCES),
        "source_hashes":dict(SOURCE_HASHES),"diagnostics":[
            {"code":"FORM8960.INDIVIDUAL_PARTIAL","severity":"error",
             "message":"Reviewed 2025 individual Form 8960 amounts only; tax eligibility and filing require separate review."}],
        "can_finalize":False,"can_file":False,"can_efile":False}
