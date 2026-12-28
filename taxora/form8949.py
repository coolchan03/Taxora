"""Form 8949 box totals and Schedule D line 7/15/16 reconciliation (2025 rules).

2026 is accepted with the 2025 Form 8949 and Schedule D boxes as a PROVISIONAL placeholder
(owner direction 2026-12-25). Every 2026 schedule_d_totals result is marked provisional_2026,
names the 2025 source and must change when the final 2026 form posts.

Review-only workpaper. Row amounts are exact decimal strings. Column (g)
adjustments require a reviewed code from the Form 8949 instructions. Boxes
map to Schedule D lines exactly as printed on the 2025 Form 8949 page 1-2
headers and the 2025 Schedule D lines 1b, 2, 3, 8b, 9, 10. Lines 1a, 4-6,
8a and 11-14 are caller inputs. No storage, posting or filing.
Source: https://www.irs.gov/pub/irs-pdf/f8949.pdf (2025),
https://www.irs.gov/pub/irs-pdf/f1040sd.pdf (2025).
"""
from .individual_payroll import WorkpaperError,cents,usd, guided
from . import provisional_2026

SHORT={"A":"1b","G":"1b","B":"2","H":"2","C":"3","I":"3"}
LONG={"D":"8b","J":"8b","E":"9","K":"9","F":"10","L":"10"}
BOXES=set(SHORT)|set(LONG)
ROW_KEYS=("box","description","proceeds","cost","adjustment","code","reviewed")

def _need(ok,msg):
    if not ok: raise guided("Form 8949", "Transaction rows",
                   msg,
                   "Correct the Form 8949 row or reconciliation total this message names.")

BOXES_2024=frozenset("ABCDEF")  # 2024 Form 8949 has no digital asset boxes G-L (f8949--2024.pdf)

def box_totals(rows,tax_year=2025):
    _need(tax_year in (2024,2025,2026),"Form 8949 box totals are built for 2024 and 2025; 2026 is provisional with 2025 boxes.")
    out={}
    for r in rows:
        box=r.get("box")
        _need(box in (BOXES_2024 if tax_year==2024 else BOXES),f"Unknown {tax_year} Form 8949 box.")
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
                      line8a="0",line11="0",line12="0",line13="0",line14="0",tax_year=2025):
    boxes=box_totals(rows,tax_year)
    lines={}
    for box,t in boxes.items():
        key=SHORT.get(box) or LONG[box]
        lines[key]=lines.get(key,0)+cents(t["gain"],True)
    st_8949=sum(v for k,v in lines.items() if k in ("1b","2","3"))
    lt_8949=sum(v for k,v in lines.items() if k in ("8b","9","10"))
    st=st_8949+cents(line1a,True)+cents(line4,True)+cents(line5,True)+cents(line6,True)
    lt=lt_8949+cents(line8a,True)+cents(line11,True)+cents(line12,True)+cents(line13,True)+cents(line14,True)
    out={
        "lines":{k:usd(v) for k,v in lines.items()},
        "schedule_d_7":usd(st),
        "schedule_d_15":usd(lt),
        "schedule_d_16":usd(st+lt),
    }
    if tax_year==2026:
        out=provisional_2026.mark(out,"f8949")
        out["rules_tax_year"]=2025
    return out
