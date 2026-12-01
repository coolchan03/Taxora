"""Acquire public tax references, preserving exact provenance and content hashes.
No workbook formulas or macros are executed. Artifacts stay on the P: drive.
"""
from __future__ import annotations
import argparse, concurrent.futures as futures, datetime as dt, hashlib, json
import math, re, threading, time, urllib.error, urllib.parse, urllib.request
from email.message import Message
from html.parser import HTMLParser
from pathlib import Path

MIN_YEAR = 2010
MAX_YEAR = dt.datetime.now(dt.timezone.utc).year
ROOT = Path(r"P:\AI Projects\Taxora\references")
LOCK = threading.Lock()
EXCEL_PAGE = "https://sites.google.com/view/incometaxspreadsheet/home/download"
IRS_PAGE = "https://www.irs.gov/prior-year-forms-and-instructions"
UA = "Taxora-reference-acquisition/1.0 (public tax forms; no taxpayer data)"
def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def digest(data): return hashlib.sha256(data).hexdigest()
def safe(s): return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", s).strip(" .")
def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
def request(url):
    url=urllib.parse.quote(url,safe=":/?#[]@!$&'()*+,;=%")
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent":UA})
            with urllib.request.urlopen(req, timeout=45) as response:
                data = response.read()
                return data, response.headers, response.url, response.status
        except (OSError, urllib.error.URLError) as exc:
            last = exc
            if isinstance(exc, urllib.error.HTTPError) and exc.code in (400,401,403,404,410): break
            time.sleep(1+attempt)
    raise last

class Parser(HTMLParser):
    def __init__(self):
        super().__init__(); self.links=[]; self.rows=[]; self.href=None
        self.text=[]; self.cells=None; self.cell=None; self.rowlinks=[]; self.body=[]; self.link_context={}
    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        if tag=="tr": self.cells=[]; self.rowlinks=[]
        if tag in ("td","th") and self.cells is not None: self.cell=[]
        if tag=="a":
            self.href=attrs.get("href"); self.text=[]
            self.link_context[self.href]=" ".join(self.body)[-2000:]
    def handle_data(self, data):
        self.body.append(data)
        if len(self.body)>300:self.body=self.body[-200:]
        if self.href: self.text.append(data)
        if self.cell is not None: self.cell.append(data)
    def handle_endtag(self, tag):
        if tag=="a" and self.href:
            link=(self.href," ".join("".join(self.text).split()))
            self.links.append(link)
            if self.cells is not None: self.rowlinks.append(link)
            self.href=None
        if tag in ("td","th") and self.cell is not None:
            self.cells.append(" ".join("".join(self.cell).split())); self.cell=None
        if tag=="tr" and self.cells is not None:
            self.rows.append((self.cells,self.rowlinks)); self.cells=None
def source(url, name):
    data, headers, final, status=request(url)
    path=ROOT/"sources"/safe(name)
    path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(data)
    meta={"url":url,"final_url":final,"retrieved_at":now(),"status":status,
          "sha256":digest(data),"bytes":len(data),"content_type":headers.get("Content-Type"),
          "local_path":str(path),"artifact_kind":"source_index"}
    write_json(path.with_suffix(path.suffix+".json"),meta)
    parser=Parser(); parser.feed(data.decode("utf-8",errors="replace"))
    return parser,data.decode("utf-8",errors="replace")
def existing_records(phase):
    path=ROOT/"manifests"/(phase+".jsonl")
    records={}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                item=json.loads(line); records[item["source_url"]]=item
            except (ValueError,KeyError): pass
    return records
def append(phase, record):
    path=ROOT/"manifests"/(phase+".jsonl"); path.parent.mkdir(parents=True,exist_ok=True)
    with LOCK:
        with path.open("a",encoding="utf-8") as stream:
            stream.write(json.dumps(record,ensure_ascii=False)+"\n")
def download(phase, item, old):
    url=item["source_url"]; prev=old.get(url)
    if prev and prev.get("status")=="downloaded":
        p=Path(prev["local_path"])
        if p.is_file() and digest(p.read_bytes())==prev["sha256"]:
            return "resumed"
    record=dict(item); record["retrieved_at"]=now()
    try:
        year=item.get("reference_year")
        if year is not None and not MIN_YEAR<=int(year)<=MAX_YEAR:
            raise ValueError("Reference year outside allowed range")
        data,headers,final,status=request(item.get("download_url",url))
        kind=item["artifact_kind"]
        if "text/" in headers.get("Content-Type","").lower() or "html" in headers.get("Content-Type","").lower():
            raise ValueError("Unexpected textual MIME type for binary artifact")
        if kind=="workbook":
            if data[:8]==bytes.fromhex("D0CF11E0A1B11AE1"): fmt="xls"
            elif data[:4]==b"PK\x03\x04": fmt="xlsx"
            else: raise ValueError("Response is not an XLS/OLE or ZIP workbook")
            message=Message(); message["Content-Disposition"]=headers.get("Content-Disposition","")
            filename=message.get_filename() or item["fallback_filename"]+"."+fmt
            filename=safe(Path(filename).name)
            named_years=[int(y) for y in re.findall(r"20[0-9]{2}",filename)]
            short_year=re.match(r"(\d{2})[_ -]1040",filename,re.I)
            if short_year:named_years.append(2000+int(short_year.group(1)))
            if any(y<MIN_YEAR for y in named_years):raise ValueError("Original filename identifies a pre-2010 workbook")
            if named_years:
                record["filename_years"]=named_years
                record["year_label_matches_filename"]=year in named_years
                if year not in named_years:record["tax_year"]=None;record["year_validation"]="author label and filename disagree; unresolved"
            record["container_signature"]=fmt
        else:
            if not data.startswith(b"%PDF-"): raise ValueError("Response is not a PDF")
            filename=item.get("filename") or Path(urllib.parse.urlsplit(url).path).name
            record["container_signature"]="PDF"
        relative=Path(item["target_dir"])/filename
        path=ROOT/relative; path.parent.mkdir(parents=True,exist_ok=True)
        hash_value=digest(data)
        if path.exists() and digest(path.read_bytes())!=hash_value:
            path=path.with_name(path.stem+"__"+hash_value[:12]+path.suffix)
        temporary=path.with_suffix(path.suffix+".part")
        temporary.write_bytes(data); temporary.replace(path)
        record.update(status="downloaded",http_status=status,final_url=final,
                      content_type=headers.get("Content-Type"),content_length=headers.get("Content-Length"),
                      last_modified=headers.get("Last-Modified"),etag=headers.get("ETag"),
                      bytes=len(data),sha256=hash_value,source_filename=filename,local_path=str(path))
    except Exception as exc:
        record.update(status="failed",error=type(exc).__name__+": "+str(exc))
        if isinstance(exc,urllib.error.HTTPError): record["http_status"]=exc.code
    append(phase,record)
    return record["status"]
def acquire(phase, items, workers=6):
    unique={x["source_url"]:x for x in items}
    write_json(ROOT/"manifests"/(phase+"-plan.json"),list(unique.values()))
    old=existing_records(phase); counts={}
    with futures.ThreadPoolExecutor(max_workers=workers) as pool:
        tasks=[pool.submit(download,phase,x,old) for x in unique.values()]
        for n,f in enumerate(futures.as_completed(tasks),1):
            status=f.result(); counts[status]=counts.get(status,0)+1
            if n%50==0 or n==len(tasks): print(phase,n,"/",len(tasks),counts,flush=True)
    write_json(ROOT/"manifests"/(phase+"-latest.json"),list(existing_records(phase).values()))
    return counts

def excel():
    parser,html=source(EXCEL_PAGE,"excel1040-download.html")
    items=[]; current_index=0
    for url,label in parser.links:
        if "drive.google.com" not in url: continue
        if label=="DOWNLOAD":
            current_index+=1
            matches=list(re.finditer(r"(20\s*\d\s*\d)\s+Federal Income Tax\s+(Forecast\s+)?Spreadsheet",parser.link_context.get(url,""),re.I))
            if not matches:raise ValueError("Cannot establish current workbook year from author context")
            match=matches[-1];year=int(re.sub(r"\s+","",match.group(1)))
            label="Tax Year: "+str(year)+(" Forecast" if match.group(2) else "")
        else:
            match=re.search(r"\b(20[0-9]{2})\b",label)
            if not match: continue
            year=int(match.group(1))
        if not MIN_YEAR<=year<=MAX_YEAR: continue
        variant="forecast" if "Forecast" in label else "lite" if "Lite" in label else "schedules" if "Schedules" in label else "main"
        file_id=urllib.parse.parse_qs(urllib.parse.urlsplit(url).query).get("id",[""])[0]
        items.append({"source_url":url,"source_page":EXCEL_PAGE,"source_label":label,
                      "authority":"Glenn Reeves / Excel1040 original author",
                      "reference_year":year,"tax_year":year,"year_basis":"author download-page label",
                      "variant":variant,"artifact_kind":"workbook","target_dir":f"excel1040/{year}",
                      "fallback_filename":f"Excel1040-{year}-{variant}-{file_id}",
                      "permission_status":"copyrighted; local reference only; redistribution and derivative permission unresolved",
                      "execution_policy":"never execute macros; no formula extraction or protection bypass",
                      "release_status":"forecast_work_in_progress" if variant=="forecast" else "author_released",
                      "author_revision_label":None,"revision_note":"Exact content SHA-256 and source index snapshot pin this acquisition; consult source snapshot for author revision date"})
    print("Excel1040 planned",len(items),flush=True); acquire("excel1040",items,4)

FAMILIES=["1040","1040NR","1065","1120","1041","990","706","709",
          "4562","4797","8582","6198","8995","8990","7203","7004",
          "8825","8949","6251","3800","3468","1116","1118","5471","8865"]
ANNUAL={"1040gi","1040","1040nr","1040a","1040ez","1040sr","1065","1120","1120s","1120h","1041","990","990ez","990pf","990t","709"}
def discover_family(family):
    out=[]; page=0; pages=1
    while page<pages:
        url=IRS_PAGE+"?"+urllib.parse.urlencode({"find":family,"items_per_page":200,"page":page})
        try: parser,html=source(url,f"irs-{family}-page{page}.html")
        except Exception as exc:
            append("catalog-errors",{"source_url":url,"status":"failed","retrieved_at":now(),"error":str(exc)})
            break
        match=re.search(r"Showing\s+[\d,]+\s*[-\u2013]\s*[\d,]+\s+of\s+([\d,]+)",re.sub("<[^>]+>"," ",html))
        if match: pages=math.ceil(int(match.group(1).replace(",",""))/200)
        for cells,links in parser.rows:
            for href,label in links:
                parsed=urllib.parse.urlsplit(urllib.parse.urljoin(IRS_PAGE,href))
                if parsed.hostname not in ("www.irs.gov","irs.gov") or "/pub/irs-prior/" not in parsed.path: continue
                filename=Path(parsed.path).name
                m=re.match(r"([fi])([a-z0-9]+)--(?:\d{2})?(\d{4})\.pdf$",filename)
                if not m: continue
                kind,stem,year=m.group(1),m.group(2),int(m.group(3))
                if not MIN_YEAR<=year<=MAX_YEAR: continue
                title=cells[1] if len(cells)>1 else label
                if any(v in title.lower() for v in ("spanish","chinese","korean","vietnamese","russian","haitian","(sp)","(pr)")): continue
                if not stem.startswith(family.lower()): continue
                revision=cells[-1] if cells else None
                tax_year=year if stem in ANNUAL and revision==str(year) else None
                out.append({"source_url":urllib.parse.urlunsplit(parsed),"source_page":url,
                            "authority":"Internal Revenue Service","jurisdiction":"US","source_label":label,
                            "title":title,"catalog_cells":cells,"catalog_revision":revision,"reference_year":year,
                            "tax_year":tax_year,"year_basis":"annual IRS catalog year" if tax_year else "revision year only; applicability not yet reviewed",
                            "product_stem":stem,"artifact_kind":"instructions" if kind=="i" else "form",
                            "filename":filename,"target_dir":f"federal/irs/{year}",
                            "permission_status":"official public IRS document; reproduction/form-substitute requirements not reviewed",
                            "release_status":"IRS prior-year catalog publication; not draft archive"})
        page+=1
    print("Catalog",family,"pages",page,"items",len(out),flush=True)
    return out
def irs():
    all_items=[]
    with futures.ThreadPoolExecutor(max_workers=3) as pool:
        for result in pool.map(discover_family,FAMILIES): all_items.extend(result)
    all_items.sort(key=lambda x: (x["product_stem"] not in ANNUAL | {"706"}, -x["reference_year"], x["product_stem"]))
    print("Federal acquisition plan",len({x["source_url"] for x in all_items}),flush=True)
    acquire("irs",all_items,8)
def summary():
    result={"generated_at":now(),"minimum_reference_year":MIN_YEAR,"maximum_reference_year":MAX_YEAR,
            "complete_tax_engine":False,"coverage_is_reference_acquisition_only":True,"collections":{}}
    for phase in ("excel1040","irs","state-local"):
        rows=list(existing_records(phase).values()); good=[x for x in rows if x.get("status")=="downloaded"]
        years=sorted({x.get("reference_year") for x in good if x.get("reference_year") is not None})
        plan_path=ROOT/"manifests"/(phase+"-plan.json")
        planned=len(json.loads(plan_path.read_text(encoding="utf-8"))) if plan_path.exists() else None
        result["collections"][phase]={"planned":planned,"attempted":len(rows),"pending":max(0,planned-len(rows)) if planned is not None else None,"downloaded":len(good),"failed":len(rows)-len(good),
            "bytes":sum(x.get("bytes",0) for x in good),"reference_years":years,
            "tax_year_unverified_count":sum(x.get("tax_year") is None for x in good),
            "by_kind":{k:sum(x["artifact_kind"]==k for x in good) for k in sorted({x["artifact_kind"] for x in good})}}
    write_json(ROOT/"manifests"/"summary.json",result); print(json.dumps(result,indent=2))
if __name__=="__main__":
    parser=argparse.ArgumentParser(); parser.add_argument("phase",choices=["excel","irs","summary"])
    parser.add_argument("--root"); args=parser.parse_args()
    if args.root: ROOT=Path(args.root)
    if ROOT.drive.upper()!="P:": raise SystemExit("All acquisition output must remain on P:")
    ROOT.mkdir(parents=True,exist_ok=True)
    {"excel":excel,"irs":irs,"summary":summary}[args.phase]()

