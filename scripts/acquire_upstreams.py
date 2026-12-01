"""Reproduce pinned archive acquisition while preserving every previous artifact.

Run evidence is appended under .artifacts/upstream/acquisition-runs/<UTC-run-id>.
An existing archive is reused only after its expected SHA-256 is checked.
No extraction, process termination, cleanup, global install, or repository mutation occurs.
"""
from __future__ import annotations
import argparse, concurrent.futures, datetime, hashlib, json, os, re, shutil, sys, urllib.parse, urllib.request, uuid, zipfile
from pathlib import Path
sys.dont_write_bytecode=True
def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()
def fetch(url,destination):
    print("GET "+url,flush=True)
    request=urllib.request.Request(url,headers={"User-Agent":"Taxora-local-upstream-audit","Accept":"application/vnd.github+json"})
    with urllib.request.urlopen(request,timeout=90) as response,destination.open("xb") as output:
        shutil.copyfileobj(response,output,1024*1024)
def acquire(candidate,artifacts,run_dir):
    url=candidate["url"]; parsed=urllib.parse.urlsplit(url); parts=parsed.path.strip("/").split("/")
    if parsed.scheme!="https" or parsed.netloc!="github.com" or len(parts)!=2 or any(not re.fullmatch(r"[A-Za-z0-9_.-]+",p) or p in (".","..") for p in parts):
        return {"url":url,"status":"blocked-invalid-repository-url"}
    owner,repository=parts; slug=owner+"--"+repository
    result={"url":url,"slug":slug,"retrieved_utc":now(),"evidence_run":run_dir.name}
    try:
        revision=candidate.get("revision")
        if not revision:
            commit_path=run_dir/(slug+"-commit.json")
            fetch("https://api.github.com/repos/"+owner+"/"+repository+"/commits?per_page=1",commit_path)
            commit=json.loads(commit_path.read_text(encoding="utf-8"))[0]
            revision=commit["sha"]; result["commit_utc"]=commit["commit"]["committer"]["date"]
            result["revision_source"]="first acquisition of default branch; review and pin before reuse"
        else: result["revision_source"]="reviewed manifest pin"
        if not re.fullmatch(r"[0-9a-f]{40}",revision): raise ValueError("Revision must be a full lowercase commit SHA")
        result["revision"]=revision
        expected=candidate.get("archive_sha256")
        candidates=[]
        if candidate.get("archive_path"): candidates.append(Path(candidate["archive_path"]))
        candidates.append(artifacts/"archives"/(slug+"-"+revision+".zip"))
        archive=next((p for p in candidates if p.is_file() and p.resolve().is_relative_to(artifacts.resolve())),None)
        if archive is None:
            archive=artifacts/"archives"/(slug+"-"+revision+"-"+run_dir.name+".zip")
            result["new_download_path"]=str(archive)
            fetch("https://codeload.github.com/"+owner+"/"+repository+"/zip/"+revision,archive)
        with archive.open("rb") as data: digest=hashlib.file_digest(data,"sha256").hexdigest()
        if expected and expected!=digest: raise ValueError("Archive hash differs from reviewed manifest; original bytes preserved")
        licenses=[]
        with zipfile.ZipFile(archive) as source:
            prefix=source.namelist()[0].split("/")[0]+"/"
            for member in source.infolist():
                if not member.filename.startswith(prefix): raise ValueError("Multiple archive roots")
                relative=member.filename[len(prefix):]; basename=relative.rsplit("/",1)[-1].lower()
                notice=basename.startswith(("license","copying","notice")) or basename in ("unlicense","third_party_notices.md","third-party-notices.md","third_party_licenses.md","third-party-licenses.md")
                header=slug=="mmacpherson--tenforty" and basename=="taxsolve_routines.c"
                if not member.is_dir() and (notice or header):
                    if member.file_size>8*1024*1024: raise ValueError("Unexpectedly large license evidence member")
                    content=source.read(member)
                    licenses.append({"path":relative,"sha256":hashlib.sha256(content).hexdigest(),"bytes":len(content),"source_url":url+"/blob/"+revision+"/"+relative,"evidence_kind":"source-license-header" if header else "license-notice-file"})
            count=len(source.infolist())
        result.update(status="acquired-pinned-archive",archive_path=str(archive),archive_sha256=digest,archive_bytes=archive.stat().st_size,archive_members=count,license_files=licenses,source_state="immutable archive; no Git history; baseline extraction separate")
    except Exception as exc: result.update(status="unavailable-or-acquisition-failed",error=repr(exc))
    with (run_dir/(slug+"-acquisition.json")).open("x",encoding="utf-8") as output: json.dump(result,output,indent=2)
    print(json.dumps({k:result.get(k) for k in ("slug","revision","status","archive_bytes","error")}),flush=True)
    return result
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,required=True)
    parser.add_argument("--manifest",type=Path)
    parser.add_argument("--workers",type=int,choices=[1,2],default=1)
    args=parser.parse_args(); root=args.root.resolve()
    if os.name!="nt" or root.drive.upper()!="P:": parser.error("This authorized workflow only writes under the Windows P: project")
    artifacts=root/".artifacts"/"upstream"
    run_id=datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+"-"+uuid.uuid4().hex[:8]
    run_dir=artifacts/"acquisition-runs"/run_id
    for path in (artifacts/"archives",run_dir,run_dir/"tmp"): path.mkdir(parents=True,exist_ok=True)
    os.environ["TEMP"]=os.environ["TMP"]=str(run_dir/"tmp")
    manifest=json.loads((args.manifest or root/"UPSTREAM_MANIFEST.json").read_text(encoding="utf-8-sig"))
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        results=list(pool.map(lambda item:acquire(item,artifacts,run_dir),manifest["repositories"]))
    with (run_dir/"acquisition-results.json").open("x",encoding="utf-8") as output: json.dump({"generated_utc":now(),"results":results},output,indent=2)
    print("ACQUISITION_EVIDENCE "+str(run_dir),flush=True)
    return 0 if all(r["status"]=="acquired-pinned-archive" for r in results) else 1
if __name__=="__main__": raise SystemExit(main())
