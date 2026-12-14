"""Audit downloaded tax references and export only public provenance and workflow code."""
from __future__ import annotations
import argparse,ast,concurrent.futures as futures,io,json,re,subprocess,zipfile
from pathlib import Path
import acquire_references as a
CORE=["1040","1040NR","1065","1120S","1120","1120H","1041","990","990EZ","990PF","990T","706","709"]
FIELDS=["authority","jurisdiction","source_url","source_page","source_label","title","catalog_revision","reference_year","tax_year","report_year","year_basis","artifact_kind","product_stem","product_number","sha256","bytes","content_type","source_filename","last_modified","retrieved_at","variant","author_revision_label","release_status","permission_status","year_label_matches_filename","year_validation","filename_years","applicability_start","applicability_end","source_context","source_contexts","catalog_cells","discovery_basis","revision_note"]
def ranges(years):
    groups=[]
    for year in sorted(set(years)):
        if groups and year==groups[-1][-1]+1:groups[-1].append(year)
        else:groups.append([year])
    return ", ".join(str(g[0]) if len(g)==1 else str(g[0])+"-"+str(g[-1]) for g in groups) or "none recorded"
def ledger(phase,snapshot):
    source=a.ROOT/"manifests"/(phase+".jsonl")
    if not source.exists():return {}
    data=source.read_bytes();end=data.rfind(b"\n");data=data[:end+1] if end>=0 else b""
    (snapshot/source.name).write_bytes(data);rows={}
    for line in data.decode("utf-8").splitlines():
        row=json.loads(line);rows[row["source_url"]]=row
    return rows
def audit(export_to=None,commit=False):
    stamp=a.now();snapshot=a.ROOT/"manifests"/"snapshots"/re.sub(r"[^0-9T]","",stamp)[:21]
    snapshot.mkdir(parents=True,exist_ok=True);collections={};good_all=[];failures=[];conflicts=[];by_phase={}
    phases=["excel1040","irs","state-local"]+(["package-bindings"] if (a.ROOT/"manifests"/"package-bindings.jsonl").exists() else [])
    for phase in phases:
        values=list(ledger(phase,snapshot).values());good=[dict(x) for x in values if x.get("status")=="downloaded"];by_phase[phase]=good
        for row in good:
            assert row.get("reference_year") is None or row["reference_year"]>=2010
            assert row.get("tax_year") is None or row["tax_year"]>=2010
            if phase=="excel1040":
                filename=row["source_filename"];match=re.match(r"(\d{2})[_ -]1040",filename,re.I)
                named=[int(y) for y in re.findall(r"20\d{2}",filename)]
                if match:named.append(2000+int(match.group(1)))
                if named:
                    row["year_label_matches_filename"]=row["reference_year"] in named
                    if row["reference_year"] not in named:
                        conflicts.append({"source_url":row["source_url"],"declared_year":row["reference_year"],"source_filename":filename,"filename_years":named})
                        row["tax_year"]=None;row["year_validation"]="author label and original filename disagree; unresolved"
        plan=a.ROOT/"manifests"/(phase+"-plan.json")
        planned=len(json.loads(plan.read_text(encoding="utf-8"))) if plan.exists() else None
        paths={r["local_path"]:r for r in good};failed=[r for r in values if r.get("status")!="downloaded"]
        collections[phase]={"planned":planned,"successful_download_records":len(good),"unique_recorded_files":len(paths),
            "unique_content_hashes":len({r["sha256"] for r in good}),"failed":len(failed),
            "pending":max(0,planned-len(values)) if planned is not None else None,
            "recorded_unique_file_bytes":sum(r["bytes"] for r in paths.values()),
            "reference_years":sorted({r["reference_year"] for r in good if r.get("reference_year") is not None}),
            "tax_year_unknown":sum(r.get("tax_year") is None for r in good)}
        failures.extend(failed);good_all.extend(good)
    sample={r["local_path"]:r for r in by_phase["excel1040"]};stems={c.lower() for c in CORE}|{"1040gi"}
    for phase in ("irs","state-local"):
        groups={}
        for row in by_phase[phase]:
            key=row.get("product_stem") if phase=="irs" else row.get("jurisdiction")
            if phase=="irs" and key not in stems:continue
            groups.setdefault(key,[]).append(row)
        for rows in groups.values():
            rows.sort(key=lambda r:(r.get("reference_year") or 0,r["source_url"]))
            for row in (rows[0],rows[-1]):sample[row["local_path"]]=row
    package_sources=list({r["source_url"]:r for r in by_phase.get("package-bindings",[])+by_phase["irs"] if r.get("source_filename","").lower() in ("f1120h--2024.pdf","i1120h--2024.pdf")}.values())
    for row in package_sources:sample[row["local_path"]]=row
    def verify(row):
        path=Path(row["local_path"]);data=path.read_bytes();actual=a.digest(data)
        if actual!=row["sha256"] or len(data)!=row["bytes"]:raise RuntimeError("File/manifest mismatch: "+str(path))
        container=None
        if row.get("artifact_kind")=="workbook":
            if data[:8]==bytes.fromhex("D0CF11E0A1B11AE1"):container="OLE compound document"
            elif data[:4]==b"PK\x03\x04":
                with zipfile.ZipFile(io.BytesIO(data)) as workbook:
                    entries=set(workbook.namelist())
                if "[Content_Types].xml" not in entries or not ({"xl/workbook.xml","xl/workbook.bin"} & entries):
                    raise RuntimeError("ZIP lacks workbook package entries: "+str(path))
                container="Excel OOXML package; directory entries checked without reading cell content"
            else:raise RuntimeError("Unrecognized workbook container: "+str(path))
        return {"source_url":row["source_url"],"local_path":str(path),"sha256":actual,"bytes":len(data),"matches_manifest":True,"workbook_container":container}
    bindings_checks=[]
    for row in package_sources:
        bindings_checks.append(verify(row));sample.pop(row["local_path"],None)
        print(json.dumps({"PACKAGE_SOURCE_VERIFIED":{k:row.get(k) for k in ("source_url","local_path","sha256","bytes","last_modified")}}),flush=True)
    with futures.ThreadPoolExecutor(max_workers=4) as pool:checks=bindings_checks+list(pool.map(verify,sample.values()))
    print("Verified stored hashes",len(checks),flush=True);coverage=[]
    for form in CORE:
        row={"form":form,"form_revision_years":[],"instruction_revision_years":[]}
        for record in by_phase["irs"]+by_phase.get("package-bindings",[]):
            label=re.sub(r"[^A-Za-z0-9]","",record.get("source_label","")).upper()
            if label=="FORM"+form:row["form_revision_years"].append(record["reference_year"])
            elif label in ("INSTRUCTION"+form,"INSTRUCTIONS"+form):row["instruction_revision_years"].append(record["reference_year"])
        for kind in ("form","instruction"):
            found=set(row[kind+"_revision_years"]);row[kind+"_revision_years"]=sorted(found)
            row[kind+"_years_without_separate_record_2010_2025"]=sorted(set(range(2010,2026))-found)
        row["applicability_review_required"]=True;coverage.append(row)
    jurisdictions={}
    for record in by_phase["state-local"]:
        d=jurisdictions.setdefault(record["jurisdiction"],{"records":0,"reference_years":[],"tax_year_unknown":0})
        d["records"]+=1;d["reference_years"].append(record["reference_year"]);d["tax_year_unknown"]+=record.get("tax_year") is None
    for data in jurisdictions.values():data["reference_years"]=sorted(set(data["reference_years"]))
    registry=a.ROOT/"registries"/"tax_authorities.json"
    agencies=json.loads(registry.read_text(encoding="utf-8")) if registry.exists() else {"status":"pending","expected_jurisdictions":51,"authorities":[]}
    for row in agencies.get("authorities",[]):
        if row["jurisdiction"] in jurisdictions:
            row["form_collection_status"]="selected_assets_acquired; coverage_incomplete"
            row["acquired_reference_records"]=jurisdictions[row["jurisdiction"]]["records"]
    agency_discovered=sum(bool(row.get("taxation_agencies")) for row in agencies.get("authorities",[]))
    agency_failed=[row["jurisdiction"] for row in agencies.get("authorities",[]) if not row.get("taxation_agencies")]
    workbook_main_years=sorted({r["tax_year"] for r in by_phase["excel1040"] if r.get("variant")=="main" and r.get("tax_year") is not None})
    workbook_coverage={"downloaded_main_years":workbook_main_years,"main_years_missing_2010_2025":sorted(set(range(2010,2026))-set(workbook_main_years)),
        "variants":{v:sum(r.get("variant")==v for r in by_phase["excel1040"]) for v in ("main","lite","schedules","forecast")}}
    output={"schema_version":1,"snapshot_at":stamp,"minimum_year":2010,"acquisition_confers_tax_rule_support":False,
        "collections":collections,"federal_core_catalog_coverage":coverage,"selected_state_local_coverage":jurisdictions,
        "package_sources_1120h_2024":[{k:r.get(k) for k in ("source_url","local_path","sha256","bytes","last_modified","content_type")} for r in package_sources],
        "workbook_coverage":workbook_coverage,"workbook_year_conflicts":conflicts,"authority_registry_status":agencies.get("status","recorded"),"agency_jurisdictions_with_taxation_links":agency_discovered,"agency_jurisdictions_without_taxation_links":agency_failed,
        "verification":{"stored_hash_checks":len(checks),"all_workbook_hashes_checked":True,
            "pdf_hash_check_scope":"oldest/latest recorded core product stems and selected state/local jurisdictions","all_pdf_files_rehashed":False},
        "scope_limits":["Reference acquisition only; no calculation or filing support is implied.",
            "IRS revision years are not automatically tax-year applicability.",
            "Texas report years and Louisiana income/franchise years remain distinct.",
            "2026 Excel1040 is an author-designated forecast, not a released filing package.",
            "National authority links do not establish national form acquisition.",
            "Additional state/local forms, territories, law/rulings, filing specifications and authorization remain incomplete.",
            "Excel1040 originals stay outside Git; derivative and redistribution permission remains unresolved."],
        "artifacts":[{k:r[k] for k in FIELDS if k in r} for r in good_all],
        "failures":[{k:r.get(k) for k in ("source_url","reference_year","jurisdiction","http_status","error")} for r in failures]}
    names=["acquire_references.py","acquire_state_local.py","build_agency_registry.py","audit_references.py"];base=Path(__file__).parent
    for name in names:ast.parse((base/name).read_text(encoding="utf-8"),filename=name)
    output["verification"]["syntax_validation"]="all four workflow scripts parsed successfully"
    a.write_json(snapshot/"audit.json",output);a.write_json(snapshot/"hash-verification.json",checks);a.write_json(a.ROOT/"manifests"/"audit-latest.json",output)
    lines=["# Tax reference acquisition coverage","",f"Snapshot: {stamp}","",
        "These are original reference artifacts. Acquisition does not establish tax-rule correctness, form applicability, or filing approval.","",
        "## Acquisition counts","","| Collection | Planned | Download records | Unique files | Failed | Pending |","|---|---:|---:|---:|---:|---:|"]
    for name,c in collections.items():lines.append(f"| {name} | {c['planned']} | {c['successful_download_records']} | {c['unique_recorded_files']} | {c['failed']} | {c['pending']} |")
    lines+=["","Counts are a timestamped snapshot. Pending or undiscovered items remain outstanding. Successful artifacts passed binary-signature/MIME checks and their exact bytes were hashed.","",
        "## Excel1040","","Original author source: https://sites.google.com/view/incometaxspreadsheet/home/download . Years before 2010 are excluded. The page supplies main workbooks, 2011-2014 Lite variants, separate 2010 schedules, an extra link labeled 2023, and a separate 2026 forecast.",
        "Every recorded workbook file was rehashed for this snapshot. No spreadsheet application, macros, formula evaluation, protection bypass, or formula extraction was used. Originals remain outside Git; derivative and redistribution permission is unresolved.",
        f"Downloaded main-workbook years: {ranges(workbook_main_years)}. Main years without a confirmed source record: {workbook_coverage['main_years_missing_2010_2025']}. Year-label/filename conflicts requiring review: {len(conflicts)}.","",
        "## Core federal catalog coverage","","Source: https://www.irs.gov/prior-year-forms-and-instructions . Exact PDF URLs come from the official catalog, excluding the draft-form archive. This table records catalog revision years. A missing annual record may require applicability review rather than a separate annual publication.","",
        "| Product | Form revision years recorded | Instruction revision years recorded |","|---|---|---|"]
    for row in coverage:lines.append(f"| {row['form']} | {ranges(row['form_revision_years'])} | {ranges(row['instruction_revision_years'])} |")
    lines+=["","Machine-readable missing-record lists and exact URLs/hashes are in registry/reference_sources.json. Form 706 and other revision-based products require applicability review. No row constitutes implemented return support.","",
        "## State and local collection","","| Jurisdiction | Download records | Reference years | Tax year unassigned |","|---|---:|---|---:|"]
    for jurisdiction,c in sorted(jurisdictions.items()):lines.append(f"| {jurisdiction} | {c['records']} | {ranges(c['reference_years'])} | {c['tax_year_unknown']} |")
    lines+=["","The selected collection prioritizes Texas franchise archives, Mississippi 83/84 business forms, Louisiana corporation/partnership references, NYC UBT archives, and Philadelphia BIRT/NPT examples. It is not a nationwide form collection.",
        "Texas report year is not assumed to equal income year. Louisiana preserves applicability periods and source context. Its 2025 CIT-620 also identifies 2026 short-period S corporation information returns. A published URL reused across several years has unresolved tax-year applicability.",
        "The 50-state/DC registry derives links from https://www.irs.gov/businesses/small-businesses-self-employed/state-government-websites . Individual tax-agency endpoint availability is not independently certified.",
        f"Agency registry: {len(agencies.get('authorities',[]))} jurisdiction rows; {agency_discovered} with taxation links discovered. Missing links: {agency_failed}.","",
        "## Reproduce and resume","","Use Python 3.11+ on Windows. Output is restricted to P:. The default corpus is P:\\AI Projects\\Taxora\\references. Resume verifies completed artifact checksums; different content at an existing filename receives a hash suffix.","",
        chr(96)*3+"text","python -B scripts/acquire_references.py excel","python -B scripts/acquire_references.py irs",
        "python -B scripts/build_agency_registry.py","python -B scripts/acquire_state_local.py","python -B scripts/audit_references.py",chr(96)*3,"",
        "Raw binaries, source snapshots, append-only ledgers, and audit snapshots remain outside Git. Tracked files contain workflow code, public metadata, and coverage reports. Never stage the references directory.","",
        "## Verification","",f"All four workflow scripts passed Python syntax parsing. {len(checks)} stored artifacts were rehashed: every recorded workbook plus representative oldest/latest official documents. All checked bytes and SHA-256 values match their ledgers. The bootstrap separately validated the frozen author index as 23 labeled 2010+ records with one 2026 forecast.",
        "Nationwide coverage, tax-rule accuracy, complete year packages, e-file authorization, and filing readiness remain unverified. Failures and pending counts are explicit."]
    if conflicts:lines+=["","### Workbook label conflicts",""]+[f"- {r['source_filename']}: author link says {r['declared_year']}; filename indicates {r['filename_years']}. Tax year remains unassigned." for r in conflicts]
    report="\n".join(lines)+"\n";(snapshot/"reference-coverage.md").write_text(report,encoding="utf-8")
    if export_to:
        work=Path(export_to)
        if work.drive.upper()!="P:" or not (work/".git").is_file():raise RuntimeError("Export must target the assigned P: Git worktree")
        def git(*args):return subprocess.run(["git","-c","safe.directory="+str(work).replace("\\","/"),"-C",str(work),*args],check=True,text=True,capture_output=True).stdout.strip()
        if git("branch","--show-current")!="foundation/references":raise RuntimeError("Unexpected export branch")
        if git("rev-parse","HEAD").startswith("4d04200"):git("read-tree","HEAD")
        elif git("diff","--cached","--name-only"):raise RuntimeError("Existing staged changes require review")
        for name in names:
            target=work/"scripts"/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_text((base/name).read_text(encoding="utf-8"),encoding="utf-8")
        a.write_json(work/"registry"/"reference_sources.json",output);a.write_json(work/"registry"/"tax_authorities.json",agencies)
        doc=work/"docs"/"reference-coverage.md";doc.parent.mkdir(parents=True,exist_ok=True);doc.write_text(report,encoding="utf-8")
        allowed=["scripts/"+n for n in names]+["registry/reference_sources.json","registry/tax_authorities.json","docs/reference-coverage.md"]
        if commit:
            git("add","--",*allowed);staged=git("diff","--cached","--name-only").splitlines()
            if not set(staged).issubset(allowed):raise RuntimeError("Unexpected staged files: "+repr(staged))
            git("diff","--cached","--check")
            if staged:print(git("commit","-m","Add audited tax-reference acquisition workflow"),flush=True)
            print("REFERENCE_COMMIT",git("rev-parse","HEAD"),flush=True)
    print(json.dumps({"snapshot":str(snapshot),"collections":collections,"hash_checks":len(checks),"workbook_label_check":[{k:r.get(k) for k in ("reference_year","tax_year","variant","source_filename","year_label_matches_filename","sha256")} for r in by_phase["excel1040"]],"year_conflicts":conflicts,"agency_rows":len(agencies.get("authorities",[])),"agency_with_taxation_links":agency_discovered,"agency_missing_taxation_links":agency_failed,"package_sources_1120h_2024":output["package_sources_1120h_2024"]},indent=2),flush=True)
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--root");parser.add_argument("--export-to");parser.add_argument("--commit",action="store_true");args=parser.parse_args()
    if args.root:a.ROOT=Path(args.root)
    if a.ROOT.drive.upper()!="P:":raise SystemExit("Output must remain on P:")
    audit(args.export_to,args.commit)
