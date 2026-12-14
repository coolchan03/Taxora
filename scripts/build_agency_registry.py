"""Build authority links from the official IRS state government directory."""
import argparse,concurrent.futures as futures,re,urllib.parse
from pathlib import Path
import acquire_references as a
INDEX="https://www.irs.gov/businesses/small-businesses-self-employed/state-government-websites"
ROSTER="AL:Alabama|AK:Alaska|AZ:Arizona|AR:Arkansas|CA:California|CO:Colorado|CT:Connecticut|DE:Delaware|DC:District of Columbia|FL:Florida|GA:Georgia|HI:Hawaii|ID:Idaho|IL:Illinois|IN:Indiana|IA:Iowa|KS:Kansas|KY:Kentucky|LA:Louisiana|ME:Maine|MD:Maryland|MA:Massachusetts|MI:Michigan|MN:Minnesota|MS:Mississippi|MO:Missouri|MT:Montana|NE:Nebraska|NV:Nevada|NH:New Hampshire|NJ:New Jersey|NM:New Mexico|NY:New York|NC:North Carolina|ND:North Dakota|OH:Ohio|OK:Oklahoma|OR:Oregon|PA:Pennsylvania|RI:Rhode Island|SC:South Carolina|SD:South Dakota|TN:Tennessee|TX:Texas|UT:Utah|VT:Vermont|VA:Virginia|WA:Washington|WV:West Virginia|WI:Wisconsin|WY:Wyoming"
def collect():
    parser,html=a.source(INDEX,"irs-state-government-directory.html")
    links={label.strip():urllib.parse.urljoin(INDEX,url) for url,label in parser.links}
    def one(pair):
        code,name=pair.split(":",1)
        record={"jurisdiction":"US-"+code,"name":name,"level":"district" if code=="DC" else "state",
                "directory_source":INDEX,"checked_at":a.now(),"tax_rule_coverage":"not_implemented",
                "form_collection_status":"priority_in_progress" if code in ("TX","MS","LA") else "not_collected",
                "minimum_tax_year":2010,"taxation_agencies":[]}
        try:
            url=links[name]; record["irs_state_page"]=url
            parsed,raw=a.source(url,"irs-state-"+code+".html")
            match=re.search(r"<h[2-4][^>]*>\s*(?:<[^>]*>)*Taxation.*?</h[2-4]>(.*?)(?=<h[2-4]\b|$)",raw,re.S|re.I)
            if match:
                section=a.Parser(); section.feed(match.group(1)); found=section.links
            else:
                found=[(u,t) for u,t in parsed.links if re.search(r"Department.*(?:Revenue|Tax)|Comptroller|Tax Commission|Franchise Tax",t,re.I)]
            agencies=[{"name":t,"url":urllib.parse.urljoin(url,u),"authority_basis":"linked by IRS under state taxation"} for u,t in found if urllib.parse.urlsplit(urllib.parse.urljoin(url,u)).hostname not in ("irs.gov","www.irs.gov")]
            record["taxation_agencies"]=agencies
            record["status"]="authority_link_discovered" if agencies else "taxation_link_not_found"
            record["authority_endpoint_status"]="not independently checked; IRS link provenance retained"
        except Exception as exc: record.update(status="failed",error=str(exc))
        print(code,record["status"],len(record["taxation_agencies"]),flush=True)
        a.append("agency-discovery",{"source_url":record.get("irs_state_page",INDEX+"#"+code),**record})
        return record
    with futures.ThreadPoolExecutor(max_workers=3) as pool:
        records=list(pool.map(one,ROSTER.split("|")))
    output={"schema_version":1,"generated_at":a.now(),"source":INDEX,"expected_jurisdictions":51,
            "jurisdiction_count":len(records),"authority_discovered_count":sum(bool(x["taxation_agencies"]) for x in records),
            "scope":"50 states and DC; local agencies and territories require separate registry entries",
            "coverage_warning":"Agency source registry is not nationwide form acquisition or tax-rule support.",
            "authorities":records}
    a.write_json(a.ROOT/"registries"/"tax_authorities.json",output)
    print("Registry",output["jurisdiction_count"],output["authority_discovered_count"],flush=True)
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--root");args=parser.parse_args()
    if args.root:a.ROOT=Path(args.root)
    if a.ROOT.drive.upper()!="P:":raise SystemExit("Output must remain on P:")
    collect()
