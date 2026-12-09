"""2025 IRS optional sales-tax worksheet, TX/MS/LA, one full-year locality.

Published table amounts are dollars. Rates are percentages, not fractions.
All specified-item eligibility and nontaxable income classifications must
be reviewed. Source records and digests are nonposting, nonfilable.
"""
from bisect import bisect_right
from datetime import date
from fractions import Fraction
import re
from .individual_payroll import WorkpaperError,cents,usd,rate,digest,ident,reviewed,shape,rows
from .individual_schedule_a import calculate as schedule_a

VERSION="2025.US.Schedule-A.sales-tax.1"
# Retained exact 2025 IRS state and local table extracts, 19 bands x 6 columns.
PACKAGE={"schema":"taxora/sales-tax-tables/1","tax_year":2025,"source":"https://www.irs.gov/instructions/i1040sca","lower_income_dollars":[0,20000,30000,40000,50000,60000,70000,80000,90000,100000,120000,140000,160000,180000,200000,225000,250000,275000,300000],"state_percent_units":{"TX":62500,"MS":70000,"LA":50000},"tables":{"TX":[[388,452,496,529,557,596],[535,624,682,729,768,823],[607,708,775,828,871,933],[668,778,852,910,958,1026],[721,839,919,981,1033,1106],[768,893,978,1045,1100,1177],[809,942,1032,1102,1160,1242],[849,987,1082,1155,1216,1301],[885,1029,1127,1203,1266,1356],[931,1084,1187,1267,1334,1428],[992,1155,1264,1350,1421,1520],[1047,1219,1334,1425,1500,1605],[1098,1277,1398,1493,1571,1682],[1145,1331,1458,1557,1638,1754],[1193,1387,1519,1622,1707,1827],[1244,1447,1584,1691,1780,1905],[1292,1502,1645,1756,1848,1978],[1336,1555,1702,1817,1912,2046],[1595,1854,2030,2167,2281,2440]],"MS":[[611,741,833,904,965,1051],[819,991,1111,1206,1286,1400],[918,1111,1245,1351,1441,1568],[1000,1210,1356,1471,1568,1707],[1071,1295,1451,1574,1679,1827],[1134,1371,1536,1666,1775,1932],[1191,1438,1611,1748,1863,2027],[1243,1500,1680,1822,1943,2113],[1290,1558,1744,1892,2016,2194],[1353,1632,1827,1982,2112,2297],[1432,1727,1934,2097,2234,2430],[1504,1815,2030,2202,2346,2551],[1570,1893,2117,2296,2447,2661],[1630,1966,2199,2385,2540,2762],[1693,2040,2282,2474,2635,2866],[1759,2119,2370,2569,2737,2976],[1820,2193,2452,2658,2830,3078],[1877,2262,2529,2741,2919,3174],[2205,2653,2964,3212,3420,3718]],"LA":[[313,356,386,409,427,453],[434,494,535,567,592,629],[493,563,609,645,674,715],[543,620,671,711,743,788],[587,670,726,768,803,852],[625,714,774,818,856,908],[661,754,817,865,905,960],[693,791,857,907,948,1006],[722,825,893,946,989,1050],[762,871,943,997,1044,1107],[812,928,1005,1063,1113,1181],[858,980,1062,1124,1176,1248],[900,1028,1114,1180,1234,1309],[939,1074,1163,1231,1287,1367],[980,1119,1213,1284,1343,1425],[1022,1168,1265,1341,1402,1488],[1062,1214,1315,1393,1457,1546],[1100,1257,1361,1442,1509,1601],[1317,1505,1631,1728,1806,1918]],"A":[[56,65,70,75,79,84],[77,88,96,104,109,116],[87,101,110,117,123,131],[95,110,120,128,134,144],[103,119,129,138,145,154],[109,126,137,146,154,165],[115,133,145,154,162,174],[120,139,151,161,170,182],[125,145,158,169,177,189],[132,152,167,178,187,199],[140,162,177,189,198,211],[148,171,187,199,209,223],[155,179,195,208,218,234],[161,187,203,216,227,244],[169,194,212,225,237,253],[176,202,220,235,247,264],[182,210,229,244,256,274],[188,217,237,252,265,283],[216,250,272,290,305,326]],"B":[[69,82,92,100,106,115],[93,112,124,134,142,154],[105,125,139,150,159,174],[115,136,151,164,174,189],[123,146,162,176,187,202],[130,154,173,186,197,214],[136,162,181,195,207,224],[142,170,189,204,216,235],[148,177,196,212,224,244],[155,186,206,222,236,256],[165,196,218,236,250,270],[174,206,230,248,263,284],[181,215,240,258,274,297],[188,223,249,268,284,309],[195,233,258,278,296,320],[203,242,268,289,308,333],[210,250,278,300,318,344],[217,258,286,309,328,355],[248,295,327,352,374,405]],"C":[[88,107,119,129,138,150],[119,142,159,173,184,200],[133,159,179,193,206,223],[144,174,194,210,223,243],[154,186,207,224,240,260],[164,196,219,238,253,275],[172,206,231,249,265,288],[179,214,240,260,276,301],[186,223,249,270,287,312],[195,234,261,283,301,327],[206,248,276,299,318,345],[216,260,289,314,334,363],[225,271,303,327,348,378],[234,281,314,339,362,393],[243,291,326,352,375,407],[252,303,338,366,389,422],[261,313,349,379,402,437],[269,323,361,390,415,451],[306,368,409,444,471,512]]}}
PACKAGE_DIGEST="8ba0eaf517193d3842a4bf1ae76744fa670d5b36955efb44772407697b5ab891"
ROOT=("schema","tax_year","client_id","revision_id","workpaper_id","filing_status",
      "state","locality_class","family_size","agi","nontaxable_income","local_rates",
      "specified_items","controls","scope_reviewed")
INCOME=("source_document_id","kind","amount","reviewed")
PERIOD=("source_document_id","start","end","percent","reviewed")
ITEM=("source_document_id","kind","actual_tax","qualifying_tax_after_rate_limit","current_year_refund","reviewed")
CONTROL=("source_document_id","nontaxable_total","specified_net_total","reviewed")
INCOME_KINDS={"tax_exempt_interest","veteran_benefits","nontaxable_combat_pay","workers_compensation",
    "nontaxable_ss_rrta","nontaxable_retirement_excluding_rollover","public_assistance","other_reviewed_nontaxable"}
ITEM_KINDS={"motor_vehicle","leased_motor_vehicle","aircraft","boat","home","major_renovation","substantial_addition"}
LA_C=frozenset(("ascension","bossier","caddo","calcasieu","iberia","jefferson","lafayette","lafourche",
    "livingston","orleans","ouachita","rapides","st_bernard","st_landry","st_tammany","tangipahoa","terrebonne"))

def need(ok,message):
    if not ok:raise WorkpaperError(message)

def pick(state,locality):
    need(type(locality) is str,"Reviewed locality class required.")
    if state=="TX":
        need(locality=="texas_general","Unknown Texas locality classification.");return None
    if state=="MS":
        need(locality in ("jackson","tupelo","other_mississippi"),"Unknown Mississippi locality classification.")
        return {"jackson":"C","tupelo":"A"}.get(locality)
    if state=="LA":
        if locality=="east_baton_rouge":return "B"
        if locality in LA_C:return "C"
        need(locality=="other_louisiana","Unknown Louisiana locality classification.");return "A"
    raise WorkpaperError("No admitted state table.")

def table_value(key,income,family):
    need(key in PACKAGE["tables"] and type(income) is int and income>=0 and
        type(family) is int and 1<=family<=100,"Invalid optional table lookup.")
    index=bisect_right(PACKAGE["lower_income_dollars"],income//100)-1
    return PACKAGE["tables"][key][index][min(family,6)-1]*100,index

def percent(s):
    need(type(s) is str and re.fullmatch(r"(?:0|[1-9][0-9]?)(?:\.[0-9]{1,4})?",s) is not None,
         "Enter reviewed local percentage as a decimal string.")
    w,_,f=s.partition(".");n=int(w)*10000+int(f.ljust(4,"0"))
    need(n<=100000,"Local rate exceeds bounded ordinary scope.")
    return n

def day(s):
    need(type(s) is str and len(s)==10,"ISO date required.")
    try:d=date.fromisoformat(s)
    except ValueError:raise WorkpaperError("Invalid date.") from None
    need(d.isoformat()==s and d.year==2025,"Local rate period outside 2025.")
    return d

def round_frac(f):
    return (2*f.numerator+f.denominator)//(2*f.denominator)

def calculate(q,pin):
    need(digest(PACKAGE)==PACKAGE_DIGEST,"Sales-tax rule package integrity mismatch.")
    shape(q,ROOT)
    need(q["schema"]=="taxora/reviewed-optional-sales-tax/1" and type(q["tax_year"]) is int and q["tax_year"]==2025,
         "Only admitted 2025 optional sales-tax worksheet supported.")
    need(type(pin) is str and digest(q)==pin,"Reviewed worksheet digest mismatch.")
    reviewed(q["scope_reviewed"])
    for k in ("client_id","revision_id","workpaper_id"):ident(q[k])
    need(type(q["filing_status"]) is str and q["filing_status"] in ("single","mfj","mfs","hoh","qss"),"Unsupported filing status.")
    state=q["state"];need(type(state) is str and state in PACKAGE["state_percent_units"],"No admitted state table.")
    local=pick(state,q["locality_class"])
    family=q["family_size"]
    need(type(family) is int and (2 if q["filing_status"]=="mfj" else 1)<=family<=100,"Invalid reviewed family size.")
    agi=cents(q["agi"]);nt=0;used=set();sources=[]
    def source(r,fields):
        shape(r,fields);reviewed(r["reviewed"]);s=ident(r["source_document_id"])
        need(s not in used and s!=q["workpaper_id"],"Duplicate or circular worksheet source.")
        used.add(s);return s
    for r in rows(q["nontaxable_income"],1000):
        doc=source(r,INCOME);kind=r["kind"]
        need(type(kind) is str and kind in INCOME_KINDS,"Unsupported nontaxable-income classification.")
        n=cents(r["amount"]);nt+=n;sources.append({"source_document_id":doc,"kind":kind,"amount":usd(n)})
    table_income=agi+nt
    base,band=table_value(state,table_income,family)
    local_base=table_value(local,table_income,family)[0] if local else 0
    periods=[]
    for r in rows(q["local_rates"],365):
        doc=source(r,PERIOD);start=day(r["start"]);end=day(r["end"])
        need(start<=end,"Reversed local-rate period.")
        periods.append((start,end,percent(r["percent"]),doc))
    periods.sort()
    need(bool(periods),"Explicit full-year local-rate evidence required, including zero rates.")
    cursor=date(2025,1,1).toordinal();weighted=0;trace=[]
    for start,end,p,doc in periods:
        need(start.toordinal()==cursor,"Local-rate periods have gap or overlap.")
        days=end.toordinal()-start.toordinal()+1;cursor=end.toordinal()+1
        weighted+=p*days
        trace.append({"source_document_id":doc,"start":start.isoformat(),"end":end.isoformat(),"days":days,
            "percent_units":p})
    need(cursor==date(2026,1,1).toordinal(),"Local-rate periods do not cover all 365 days.")
    weighted_rate=Fraction(weighted,365*10000)
    # Retain six decimal places for the weighted percentage and the ratio,
    # meeting the IRS worksheet requirement of at least three places.
    p6=round_frac(weighted_rate*1000000)
    state_percent=PACKAGE["state_percent_units"][state]
    ratio6=round_frac(Fraction(p6,1000000)*Fraction(10000,state_percent)*1000000)
    if not p6:local_allowed=0
    elif local:local_allowed=rate(local_base,p6,1000000)
    else:local_allowed=rate(base,ratio6,1000000)
    extra=0;item_trace=[]
    for r in rows(q["specified_items"],1000):
        doc=source(r,ITEM);kind=r["kind"]
        need(type(kind) is str and kind in ITEM_KINDS,"Not a specified IRS purchase category.")
        actual=cents(r["actual_tax"]);allowed=cents(r["qualifying_tax_after_rate_limit"]);refund=cents(r["current_year_refund"])
        need(refund<=allowed<=actual,"Invalid reviewed specified-item tax cap or refund.")
        net=allowed-refund;extra+=net;item_trace.append({"source_document_id":doc,"kind":kind,"net":usd(net)})
    c=q["controls"];source(c,CONTROL)
    need(cents(c["nontaxable_total"])==nt and cents(c["specified_net_total"])==extra,"Independent worksheet controls do not reconcile.")
    total=base+local_allowed+extra
    return {"schema":"taxora/optional-sales-tax-workpaper/1","version":VERSION,"tax_year":2025,
        "client_id":q["client_id"],"revision_id":q["revision_id"],"workpaper_id":q["workpaper_id"],
        "filing_status":q["filing_status"],"agi":usd(agi),"input_digest":pin,"table_digest":PACKAGE_DIGEST,
        "source":PACKAGE["source"],"state":state,"local_table":local,"table_income":usd(table_income),
        "family_column":min(family,6),"income_band_index":band,
        "lines":{"1":usd(base),"2":usd(local_base),"3":f"{p6//1000000}.{p6%1000000:06d}",
            "4":f"{state_percent//10000}.{state_percent%10000:04d}" if not local else None,
            "5":f"{ratio6//1000000}.{ratio6%1000000:06d}" if not local else None,
            "6":usd(local_allowed),"7":usd(extra),"8":usd(total)},
        "rate_periods":trace,"income_sources":sources,"specified_item_sources":item_trace,
        "schedule_a_line5a_candidate":usd(total),"sales_tax_election_candidate":True,
        "can_finalize":False,"can_file":False,"can_efile":False}

def review_record(record):
    """Validate and calculate a reviewed optional sales-tax record."""
    if not isinstance(record, dict) or set(record) != {"questionnaire", "source_digest"}:
        raise WorkpaperError("Optional sales-tax review requires questionnaire and source_digest fields.")
    q, pin = record["questionnaire"], record["source_digest"]
    if not isinstance(q, dict) or not isinstance(pin, str):
        raise WorkpaperError("Optional sales-tax review record has invalid field types.")
    return calculate(q, pin)

def calculate_with_schedule_a(q,current,prior,trusted):
    shape(trusted,("sales","current","prior"))
    s=calculate(q,trusted["sales"])
    a=schedule_a(current,prior,{k:trusted[k] for k in ("current","prior")})
    need(all(q[k]==current[k] for k in ("tax_year","client_id","revision_id","filing_status"))
         and cents(q["agi"])==cents(current["agi"]),"Sales worksheet and Schedule A identity/AGI mismatch.")
    need(current["tax_election"]=="sales_table","Reviewed Schedule A election is not the optional table.")
    records=[r for r in current["expenses"] if r["category"]=="sales_table"]
    need(len(records)==1 and records[0]["source_document_id"]==q["workpaper_id"] and
         cents(records[0]["eligible_paid"])==cents(s["schedule_a_line5a_candidate"]),
         "Schedule A sales table amount does not match the bound worksheet.")
    return {"schema":"taxora/sales-tax-and-schedule-a-workpaper/1","tax_year":2025,
        "input_digests":dict(trusted),"sales_tax":s,"schedule_a":a,
        "can_finalize":False,"can_file":False,"can_efile":False}
