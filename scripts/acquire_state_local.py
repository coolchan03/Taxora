"""Acquire selected official state and local business tax references; never imply complete coverage."""
import argparse,concurrent.futures as futures,re,urllib.parse
from html.parser import HTMLParser
from pathlib import Path
import acquire_references as a

def kind(label):
    value=label.lower()
    return "instructions" if "instruction" in value else "worksheet" if "worksheet" in value else "schedule" if "schedule" in value else "form"
def item(url,label,page,jurisdiction,year,**extra):
    return {"source_url":url,"source_label":label,"source_page":page,"jurisdiction":jurisdiction,
            "authority":"official state or local tax agency","reference_year":year,"tax_year":None,
            "year_basis":"official source context; applicability requires review","artifact_kind":kind(label),
            "filename":a.safe(Path(urllib.parse.urlsplit(url).path).name),
            "target_dir":f"state-local/{jurisdiction}/{year if year else 'unverified'}",
            "permission_status":"official public tax reference; state/local reuse terms not reviewed",
            "release_status":"agency-published source",**extra}
def pdfs(parser,base):
    for url,label in parser.links:
        absolute=urllib.parse.urljoin(base,url)
        if urllib.parse.urlsplit(absolute).path.lower().endswith(".pdf"):yield absolute,label
def tx():
    base="https://comptroller.texas.gov/taxes/franchise/forms/"
    p,s=a.source(base,"tx-franchise-index.html");pages=[]
    for url,label in p.links:
        m=re.search(r"(20[0-9]{2})-franchise\.php",url)
        if m and 2010<=int(m.group(1))<=a.MAX_YEAR:
            pages.append((urllib.parse.urljoin(base,url),int(m.group(1))))
    out=[]
    for page,year in sorted(set(pages),key=lambda x:-x[1]):
        try:p,s=a.source(page,f"tx-franchise-{year}.html")
        except Exception as exc:
            a.append("state-discovery-errors",{"source_url":page,"error":str(exc),"status":"failed"});continue
        context=ContextLinks();context.feed(s)
        for href,label,before in context.links:
            url=urllib.parse.urljoin(page,href)
            if "/forms/05-" not in url or not urllib.parse.urlsplit(url).path.lower().endswith(".pdf"):continue
            number=re.search(r"05-\d+",url)
            out.append(item(url,label,page,"US-TX",year,report_year=year,
                product_number=number.group(0) if number else None,source_context=before[-500:],
                year_basis="Texas report year; not assumed to be income year"))
    return out
def ms():
    base="https://www.dor.ms.gov/forms-resources/form-search"
    out=[]
    for division in ("business_forms","individual_forms"):
        out.extend(ms_division(base,division))
    return out
def ms_division(base,division):
    out=[];page=0;pages=1
    while page<pages:
        url=base+"?"+urllib.parse.urlencode({"division":division,"items_per_page":100,"page":page})
        try:p,s=a.source(url,f"ms-{division}-{page}.html")
        except Exception as exc:
            a.append("state-discovery-errors",{"source_url":url,"error":str(exc),"status":"failed"});break
        for href,label in p.links:
            q=urllib.parse.parse_qs(urllib.parse.urlsplit(href).query)
            if q.get("page",[""])[0].isdigit():pages=max(pages,int(q["page"][0])+1)
        for cells,links in p.rows:
            if len(cells)<3 or not re.match(r"^(8[0-4])-",cells[2]):continue
            if not re.fullmatch(r"20[0-9]{2}",cells[1]):continue
            year=int(cells[1])
            if not 2010<=year<=a.MAX_YEAR:continue
            for href,label in links:
                absolute=urllib.parse.urljoin(url,href)
                if urllib.parse.urlsplit(absolute).path.lower().endswith(".pdf"):
                    out.append(item(absolute,label,url,"US-MS",year,tax_year=year,division=division,
                        product_number=cells[2],catalog_cells=cells,year_basis="Mississippi official catalog Year column"))
        page+=1
    return out

class ContextLinks(HTMLParser):
    def __init__(self):
        super().__init__();self.text=[];self.links=[];self.href=None;self.label=[];self.before=""
    def handle_starttag(self,tag,attrs):
        if tag=="a":
            self.href=dict(attrs).get("href");self.label=[];self.before=" ".join(self.text)[-1500:]
    def handle_data(self,data):
        clean=" ".join(data.split())
        if clean:self.text.append(clean)
        if self.href:self.label.append(clean)
        if len(self.text)>200:self.text=self.text[-100:]
    def handle_endtag(self,tag):
        if tag=="a" and self.href:
            self.links.append((self.href," ".join(self.label),self.before));self.href=None
def la():
    page="https://revenue.la.gov/tax-forms/businesses/"
    p,s=a.source(page,"la-business.html");context=ContextLinks();context.feed(s);out=[]
    for href,label,before in context.links:
        if not re.search(r"CIFT\s*-?\s*620|CIT\s*-\s*620|IT-565|CIFT-401W|CIT-401W|R-6950|R-6906A|R-10610|R-6140",label,re.I):continue
        url=urllib.parse.urljoin(page,href)
        if not urllib.parse.urlsplit(url).path.lower().endswith(".pdf"):continue
        dates=list(re.finditer(r"([A-Z][a-z]+\s+\d{1,2},\s+(20\d{2}))\s*-\s*(present|[A-Z][a-z]+\s+\d{1,2},\s+20\d{2})",before))
        if not dates:continue
        match=dates[-1];year=int(match.group(2))
        if not 2010<=year<=a.MAX_YEAR:continue
        annual=match.group(1)==f"January 01, {year}" and match.group(3)==f"December 31, {year}"
        out.append(item(url,label,page,"US-LA",year,tax_year=year if annual else None,
            applicability_start=match.group(1),applicability_end=match.group(3),
            source_context=before[match.start()-250:] if match.start()>250 else before,
            year_basis="Louisiana official applicability date range; full title retained to distinguish franchise/report years"))
    legacy="https://dam.ldr.la.gov/taxforms/CIFT620WEB%281_11%29F.pdf"
    out.append(item(legacy,"CIFT-620: 2010 corporation income / 2011 franchise",legacy,"US-LA",2010,
        tax_year=2010,report_year=2011,product_number="CIFT-620",catalog_revision="1/11",
        year_basis="official PDF first-page tax-period labels verified from primary-source search",
        discovery_basis="official PDF indexed separately from current business form catalog"))
    legacy="https://dam.ldr.la.gov/taxforms/CIFT620ESWEB%282010%29F.pdf"
    out.append(item(legacy,"2010 corporation estimated tax declaration vouchers",legacy,"US-LA",2010,
        tax_year=2010,product_number="CIFT-620ES",year_basis="official PDF title explicitly identifies calendar year 2010"))
    return out
def nyc():
    root="https://www.nyc.gov/site/finance/business/business-unincorporated-business-tax-ubt.page"
    p,s=a.source(root,"nyc-ubt.html");pages=[(root,2025,p)];out=[]
    for href,label in p.links:
        if re.fullmatch(r"20\d{2}",label) and 2010<=int(label)<=a.MAX_YEAR:
            page=urllib.parse.urljoin(root,href)
            try:parsed,raw=a.source(page,f"nyc-ubt-{label}.html");pages.append((page,int(label),parsed))
            except Exception as exc:a.append("state-discovery-errors",{"source_url":page,"error":str(exc),"status":"failed"})
    for page,year,parsed in pages:
        for url,label in pdfs(parsed,page):
            if "/business_tax_forms/" not in url:continue
            if not re.search(r"nyc-(?:202|204|399|nold|wpe|221|ext)|ubt.*worksheet",url,re.I):continue
            match=re.search(r"/(\d{2})pdf/",url);file_year=2000+int(match.group(1)) if match else year
            if not 2010<=file_year<=a.MAX_YEAR:continue
            out.append(item(url,label,page,"US-NY-NYC",file_year,tax_year=file_year,year_basis="official annual UBT source page and PDF path; applicability review pending"))
    return out
def phila():
    page="https://www.phila.gov/departments/department-of-revenue/forms-documents/tax-forms-and-instructions/"
    a.source(page,"philadelphia-forms.html")
    seeds=[
      ("https://www.phila.gov/media/20260112134300/2025-fillable-Net-Profits-Tax-NPT-form.pdf","2025 NPT form and worksheets",2025),
      ("https://www.phila.gov/media/20260112133925/2025-fillable-BIRT-EZ-tax-form.pdf","2025 BIRT-EZ form",2025),
      ("https://www.phila.gov/media/20260112133948/2025-fillable-BIRT-Schedule-HJ-filers.pdf","2025 BIRT Schedule HJ form",2025),
      ("https://www.phila.gov/media/20260128151135/2025-BIRT-NPT-filing-instructions-general-information.pdf","2025 BIRT and NPT general instructions",2025),
      ("https://www.phila.gov/media/20250213103345/Business-Income-Receipts-Tax-2024-BIRT-return.pdf","2024 BIRT return",2024)]
    return [item(url,label,page,"US-PA-PHILADELPHIA",year,tax_year=year,
        year_basis="official annual PDF title; selected local examples only",
        discovery_basis="primary-source web search confirmed exact official PDF") for url,label,year in seeds]
JURISDICTIONS={"tx":tx,"ms":ms,"la":la,"nyc":nyc,"phila":phila}
def run(only=None):
    items=[]
    chosen=[JURISDICTIONS[k] for k in (only or JURISDICTIONS)]
    with futures.ThreadPoolExecutor(max_workers=3) as pool:
        for f in futures.as_completed({pool.submit(fn):fn.__name__ for fn in chosen}):
            try:rows=f.result();items.extend(rows);print("State/local discovery",len(rows),flush=True)
            except Exception as exc:print("Discovery error",type(exc).__name__,str(exc),flush=True)
    unique={}
    for row in items:
        url=row["source_url"]
        if url not in unique:unique[url]=row.copy();unique[url]["source_contexts"]=[]
        unique[url]["source_contexts"].append({k:row.get(k) for k in ("source_page","reference_year","report_year","tax_year","source_label","source_context")})
    for row in unique.values():
        years={x["reference_year"] for x in row["source_contexts"]}
        if len(years)>1:
            row["tax_year"]=None;row["reference_year"]=max(years)
            row["year_basis"]="same published URL linked from multiple years; do not assume historical content"
    a.acquire("state-local",list(unique.values()),6)
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--root")
    parser.add_argument("--only",nargs="+",choices=sorted(JURISDICTIONS),help="limit to these jurisdictions")
    parser.add_argument("--allow-d-drive",action="store_true",
        help="explicit opt-in: permit an output root on D: (user-directed; default remains P: only)")
    args=parser.parse_args()
    if args.root:a.ROOT=Path(args.root)
    allowed={"P:"} | ({"D:"} if args.allow_d_drive else set())
    if a.ROOT.drive.upper() not in allowed:raise SystemExit("Output must remain on P: (or D: with --allow-d-drive)")
    print("Output root:",a.ROOT,flush=True)
    run(args.only)
