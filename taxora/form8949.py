"""Form 8949 box totals and Schedule D line 7/15/16 reconciliation (2025).

Review-only workpaper. Row amounts are exact decimal strings. Column (g)
adjustments require a reviewed code from the Form 8949 instructions. Boxes
map to Schedule D lines exactly as printed on the 2025 Form 8949 page 1-2
headers and the 2025 Schedule D lines 1b, 2, 3, 8b, 9, 10. Lines 1a, 4-6,
8a and 11-14 are caller inputs. No storage, posting or filing.
Source: https://www.irs.gov/pub/irs-pdf/f8949.pdf (2025),
https://www.irs.gov/pub/irs-pdf/f1040sd.pdf (2025).
"""
from .individual_payroll import WorkpaperError,cents,usd
from .diagnostics import DiagnosticError, make

SHORT={"A":"1b","G":"1b","B":"2","H":"2","C":"3","I":"3"}
LONG={"D":"8b","J":"8b","E":"9","K":"9","F":"10","L":"10"}
BOXES=set(SHORT)|set(LONG)
ROW_KEYS=("box","description","proceeds","cost","adjustment","code","reviewed")


class Form8949Error(DiagnosticError, WorkpaperError):
    """Backward-compatible structured refusal for invalid Form 8949 rows."""

def _need(ok,msg):
    if not ok:
        raise Form8949Error(make("blocker", "Form 8949", "row", msg,
                                 "Correct the reviewed transaction row and recompute Schedule D."))

def box_totals(rows):
    out={}
    _need(isinstance(rows, list), "Form 8949 rows must be a list.")
    for r in rows:
        _need(isinstance(r, dict) and set(r) == set(ROW_KEYS),
              "Form 8949 transaction rows must contain the reviewed printed fields.")
        _need(r["reviewed"] is True, "Each Form 8949 transaction row must be reviewed.")
        box=r.get("box")
        _need(box in BOXES,"Unknown Form 8949 box.")
        proceeds=cents(r["proceeds"]);cost=cents(r["cost"])
        adj=cents(r["adjustment"],True)
        code=r.get("code","")
        _need(adj==0 or (type(code) is str and code.strip()!=""),
              "Adjustment in column (g) requires a reviewed code in column (f).")
        t=out.setdefault(box,dict(proceeds=0,cost=0,adjustment=0,gain=0))
        t["proceeds"]+=proceeds;t["cost"]+=cost;t["adjustment"]+=adj
        t["gain"]+=proceeds-cost+adj
    return {b:{k:usd(v) for k,v in t.items()} for b,t in out.items()}

def schedule_d_totals(rows,line1a="0",line4="0",line5="0",line6="0",
                      line8a="0",line11="0",line12="0",line13="0",line14="0"):
    boxes=box_totals(rows)
    lines={}
    for box,t in boxes.items():
        key=SHORT.get(box) or LONG[box]
        lines[key]=lines.get(key,0)+cents(t["gain"],True)
    st_8949=sum(v for k,v in lines.items() if k in ("1b","2","3"))
    lt_8949=sum(v for k,v in lines.items() if k in ("8b","9","10"))
    st=st_8949+cents(line1a,True)+cents(line4,True)+cents(line5,True)+cents(line6,True)
    lt=lt_8949+cents(line8a,True)+cents(line11,True)+cents(line12,True)+cents(line13,True)+cents(line14,True)
    return {
        "lines":{k:usd(v) for k,v in lines.items()},
        "carry_in_lines":{k:usd(cents(v,True)) for k,v in {
            "1a":line1a,"4":line4,"5":line5,"6":line6,"8a":line8a,
            "11":line11,"12":line12,"13":line13,"14":line14}.items()},
        "schedule_d_7":usd(st),
        "schedule_d_15":usd(lt),
        "schedule_d_16":usd(st+lt),
    }


def review_record(record):
    """Validate a reviewed Form 8949/Schedule D record for desktop integration."""
    allowed = {"rows", "line1a", "line4", "line5", "line6", "line8a", "line11", "line12", "line13", "line14", "filing_status"}
    if not isinstance(record, dict) or "rows" not in record or set(record) - allowed:
        raise Form8949Error(make("blocker", "Form 8949", "record",
                                  "Form 8949 review fields are incomplete or unsupported.",
                                  "Provide reviewed rows and any explicit Schedule D carry-in lines."))
    values = {key: record[key] for key in allowed - {"filing_status"} if key in record}
    result=schedule_d_totals(**values)
    net=cents(result["schedule_d_16"],True)
    if net < 0:
        status=record.get("filing_status")
        if status not in ("single","mfj","mfs","hoh","qss"):
            raise Form8949Error(make("blocker","Schedule D","21",
                "A net capital loss needs a supported filing status to calculate the line 21 limit.",
                "Select single, married filing jointly, married filing separately, head of household, or qualifying surviving spouse."))
        limit=cents("1500" if status=="mfs" else "3000")
        line21=-min(abs(net),limit)
        result["schedule_d_21"]=usd(line21)
        result["form1040_line7a"]=usd(line21)
    else:
        result["form1040_line7a"]=result["schedule_d_16"]
    return result
