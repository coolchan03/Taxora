"""Supplemental unchanged Cameron engine/example smoke; not CLI/build or tax-law certification."""
from pathlib import Path
import ast,base64,binascii,codecs,collections,copy,dataclasses,datetime,decimal,email.parser,functools,hashlib,importlib,io,json,math,operator,os,platform,re,struct,sys,time,traceback,types,typing,urllib.parse,urllib.request,zipfile,zipimport,zlib
RUN=Path(__file__).resolve().parent
ART=RUN.parent
SOURCE=ART/"baselines"/"cameronehrlich--opentaxengine-90035119e915"
ARCHIVE=ART/"archives"/"cameronehrlich--opentaxengine-90035119e91513e6eae1473f47e9eb8abb2467e8.zip"
REVISION="90035119e91513e6eae1473f47e9eb8abb2467e8"
ARCHIVE_SHA="b1bc6852cd1954c3328f5b3a43264e41b4148fad240c62445ed6b1789322d54a"
ENGINE_SHA="17470bcb3db172138628bc4ade6ae9b5bdc480cb944812faf2add27915163fb5"
CLI_SHA="6491427159bde100740c4f8e856e426bae6583011a563e2f3c638d769f5fbe59"
WHEEL_NAME="pyyaml-6.0.4-cp313-cp313-win_amd64.whl"
WHEEL_SHA="0a3a351f04dc124f9357512bdb80ac37cd1750cf1371da33e7cbb96d80ac865f"
EXAMPLES=("examples/sample_family_2025.yaml","examples/sample_individual_2025.yaml")
sys.dont_write_bytecode=True
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(data): return hashlib.sha256(data).hexdigest()
def write_new(name,data):
    p=RUN/name
    with p.open("xb") as out: out.write(data)
    return p
def fetch(url):
    parsed=urllib.parse.urlsplit(url)
    if parsed.scheme!="https" or parsed.hostname not in ("pypi.org","files.pythonhosted.org"): raise ValueError("Dependency origin is not approved")
    request=urllib.request.Request(url,headers={"User-Agent":"Taxora-pinned-engine-smoke"})
    with urllib.request.urlopen(request,timeout=90) as response:
        final=urllib.parse.urlsplit(response.geturl())
        if final.scheme!="https" or final.hostname not in ("pypi.org","files.pythonhosted.org"): raise ValueError("Unexpected dependency redirect")
        return response.read()
def integrity(originals):
    checked=[]; mismatches=[]
    for name,content in sorted(originals.items()):
        p=SOURCE.joinpath(*Path(name).parts)
        try: actual=p.read_bytes()
        except FileNotFoundError:
            mismatches.append({"path":name,"reason":"missing"}); continue
        check={"path":name,"sha256":sha(actual),"expected_sha256":sha(content),"crc32":format(zlib.crc32(actual)&0xffffffff,"08x")}
        checked.append(check)
        if actual!=content: mismatches.append({"path":name,"reason":"content differs"})
    return {"checked_files":len(checked),"mismatches":mismatches,"unchanged":not mismatches,"files":checked}
report={"scope":"supplemental unchanged engine/example smoke; custom harness; no CLI, wheel build, full dependency install, pytest suite, or independent tax-law validation","candidate":"cameronehrlich--opentaxengine","revision":REVISION,"archive_sha256":ARCHIVE_SHA,"started_utc":now(),"status":"running","examples":[],"runtime":{"python":sys.version,"executable":sys.executable,"platform":platform.platform(),"isolated":sys.flags.isolated,"no_site":sys.flags.no_site,"dont_write_bytecode":sys.dont_write_bytecode}}
originals={}
exit_code=1
try:
    if os.name!="nt" or RUN.drive.upper()!="P:" or not RUN.name.startswith("cameron-smoke-"): raise ValueError("Unexpected evaluation destination")
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode): raise ValueError("Required isolation flags missing")
    os.environ["TEMP"]=os.environ["TMP"]=str(RUN)
    os.environ["PYTHONDONTWRITEBYTECODE"]="1"
    for key in ("OPENAI_API_KEY","ANTHROPIC_API_KEY","GEMINI_API_KEY","GOOGLE_API_KEY","AZURE_OPENAI_API_KEY"): os.environ.pop(key,None)
    print("SMOKE_BEGIN "+str(RUN),flush=True)
    raw=ARCHIVE.read_bytes()
    if sha(raw)!=ARCHIVE_SHA: raise ValueError("Pinned Cameron archive hash mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        prefix=z.namelist()[0].split("/")[0]+"/"
        originals={m.filename[len(prefix):]:z.read(m) for m in z.infolist() if not m.is_dir()}
    if sha(originals["opentaxengine/engine.py"])!=ENGINE_SHA or sha(originals["opentaxengine/cli.py"])!=CLI_SHA: raise ValueError("Inspected source hashes differ")
    report["source_before"]=integrity(originals)
    if not report["source_before"]["unchanged"]: raise ValueError("Extracted source differs from pinned archive")
    print("SOURCE_BEFORE_UNCHANGED "+str(report["source_before"]["checked_files"]),flush=True)

    metadata_bytes=fetch("https://pypi.org/pypi/PyYAML/6.0.4/json")
    metadata=json.loads(metadata_bytes)
    asset=next(x for x in metadata["urls"] if x["filename"]==WHEEL_NAME)
    if asset["digests"]["sha256"]!=WHEEL_SHA or asset.get("yanked"): raise ValueError("PyPI wheel record differs from reviewed pin")
    write_new("pyyaml-6.0.4-pypi.json",metadata_bytes)
    print("DOWNLOADING_PINNED_WHEEL "+WHEEL_NAME,flush=True)
    wheel_bytes=fetch(asset["url"])
    if sha(wheel_bytes)!=WHEEL_SHA: raise ValueError("Downloaded PyYAML wheel hash mismatch")
    wheel=write_new(WHEEL_NAME,wheel_bytes)
    license_evidence=[]
    with zipfile.ZipFile(io.BytesIO(wheel_bytes)) as z:
        names=z.namelist()
        initializer=z.read("yaml/__init__.py").decode("utf-8")
        if "except ImportError" not in initializer or "__with_libyaml__" not in initializer: raise ValueError("Expected native-extension fallback is not present for review")
        package_metadata_name=next(n for n in names if n.endswith(".dist-info/METADATA"))
        package_metadata=email.parser.Parser().parsestr(z.read(package_metadata_name).decode("utf-8"))
        if package_metadata["Name"].lower()!="pyyaml" or package_metadata["Version"]!="6.0.4": raise ValueError("Unexpected wheel package metadata")
        if package_metadata.get_all("Requires-Dist"): raise ValueError("Unexpected additional runtime dependencies")
        for name in names:
            if name.rsplit("/",1)[-1].lower().startswith(("license","copying","notice")):
                data=z.read(name); license_evidence.append({"path":name,"sha256":sha(data),"bytes":len(data)})
                if "permission is hereby granted, free of charge" not in data.decode("utf-8",errors="replace").lower(): raise ValueError("MIT grant not confirmed in wheel notice")
        if not license_evidence: raise ValueError("Wheel license evidence absent")
    report["dependency"]={"name":"PyYAML","version":"6.0.4","filename":WHEEL_NAME,"url":asset["url"],"pypi_metadata_url":"https://pypi.org/pypi/PyYAML/6.0.4/json","sha256":WHEEL_SHA,"bytes":len(wheel_bytes),"license_evidence":license_evidence,"installation":"none; unchanged wheel ZIP import"}
    sys.path[:0]=[str(wheel),str(SOURCE)]
    yaml=importlib.import_module("yaml")
    if not isinstance(yaml.__loader__,zipimport.zipimporter) or not str(yaml.__file__).startswith(str(wheel)): raise ValueError("yaml did not load from the pinned wheel")
    if getattr(yaml,"__with_libyaml__",None) is not False: raise ValueError("Pure-Python fallback was not confirmed")
    if yaml.__version__!="6.0.4": raise ValueError("Unexpected imported YAML version")
    report["dependency"].update(module_origin=yaml.__file__,loader=type(yaml.__loader__).__name__,pure_python=True)
    engine=importlib.import_module("opentaxengine.engine")
    if Path(engine.__file__).resolve()!=SOURCE/"opentaxengine"/"engine.py": raise ValueError("Engine loaded from unexpected source")
    report["engine_origin"]=engine.__file__
    print("PY_YAML_PIN_AND_PURE_PYTHON_CONFIRMED",flush=True)

    cli_text=originals["opentaxengine/cli.py"].decode("utf-8")
    helper=next(n for n in ast.parse(cli_text).body if isinstance(n,ast.FunctionDef) and n.name=="_get_form_dirs")
    helper_module=ast.Module(body=[helper],type_ignores=[])
    ast.fix_missing_locations(helper_module)
    helper_ns={"Path":Path}
    exec(compile(helper_module,str(SOURCE/"opentaxengine"/"cli.py"),"exec"),helper_ns)
    route=helper_ns["_get_form_dirs"]
    report["routing"]={"method":"authored _get_form_dirs AST compiled unchanged from pinned cli.py; CLI itself not imported","helper_source_sha256":sha(ast.get_source_segment(cli_text,helper).encode("utf-8")),"forms_base":str(SOURCE/"forms"),"year_filter_note":"The authored routing function accepts tax_year without filtering form files by year."}

    for name in EXAMPLES:
        item={"fixture":name,"fixture_sha256":sha(originals[name]),"synthetic_basis":"Explicit upstream sample file and generic fictional entity; original bytes preserved","status":"running"}
        started=time.monotonic()
        try:
            input_path=SOURCE/name
            data=yaml.safe_load(input_path.read_text())
            expected_name="John & Sarah Smith" if "family" in name else "Jane Doe"
            if data.get("entity",{}).get("name")!=expected_name: raise ValueError("Reviewed synthetic sample identity differs")
            item["entity_type"]=data.get("entity",{}).get("entity_type","")
            item["tax_year"]=data.get("entity",{}).get("tax_year",2025)
            form_dirs=route(item["entity_type"],item["tax_year"],SOURCE/"forms")
            item["form_directories"]=[str(p.relative_to(SOURCE)) for p in form_dirs]
            if not form_dirs: raise ValueError("No forms routed for sample")
            ret=engine.TaxReturn()
            for directory in form_dirs: ret.load_forms_dir(directory)
            for key,value in data.get("inputs",{}).items(): ret.set_input(key,value,source=f"yaml:{input_path.name}")
            context=ret.compute()
            computed=[(fid,fldid,fld) for fid,form in ret.forms.items() for fldid,fld in form.fields.items() if fld.source=="computed"]
            unresolved=[]
            for fid,fldid,fld in computed:
                key=f"{fid}.{fldid}"
                if not fld.formula or key not in context: unresolved.append({"field":key,"formula":fld.formula,"reason":"no formula" if not fld.formula else "absent from returned context"})
            item["loaded_forms"]=[{"id":fid,"name":form.name,"tax_year":form.tax_year,"field_count":len(form.fields)} for fid,form in ret.forms.items()]
            item["declared_computed_fields"]=len(computed)
            item["computed_outputs"]={f"{fid}.{fldid}":str(context[f"{fid}.{fldid}"]) for fid,fldid,fld in computed if f"{fid}.{fldid}" in context}
            item["full_context"]={str(k):str(v) for k,v in sorted(context.items())}
            item["unresolved_computed_fields"]=unresolved
            item["nonfinite_outputs"]=[str(k) for k,v in context.items() if isinstance(v,decimal.Decimal) and not v.is_finite()]
            item["missing_computation_provenance"]=[f"{fid}.{fldid}" for fid,fldid,fld in computed if f"{fid}.{fldid}" in context and not getattr(ret.provenance.get(f"{fid}.{fldid}"),"formula",None)]
            item["authored_expectations"]=[]
            for line in originals[name].decode("utf-8").splitlines():
                match=re.match(r"#\s*(line_[A-Za-z0-9_]+)\s*\([^)]*\):\s*(~?)([0-9]+)",line)
                if not match: continue
                field,approximate,value=match.groups()
                present=field in context
                observation={"field":field,"expected":value,"approximate":bool(approximate),"present":present,"actual":str(context[field]) if present else None}
                observation["matches"]=bool(present and context[field]==decimal.Decimal(value)) if not approximate else None
                item["authored_expectations"].append(observation)
            failures=[x for x in item["authored_expectations"] if not x["present"] or (not x["approximate"] and not x["matches"])]
            item["authored_expectation_failures"]=failures
            item["audit_trail"]=ret.explain_all()
            item["status"]="engine-example-smoke-passed" if computed and not unresolved and not failures and not item["nonfinite_outputs"] and not item["missing_computation_provenance"] else "engine-example-smoke-limited-or-failed"
        except Exception as exc:
            item.update(status="engine-example-smoke-failed",error=repr(exc),traceback=traceback.format_exc())
        item["duration_seconds"]=round(time.monotonic()-started,3)
        report["examples"].append(item)
        print("EXAMPLE_RESULT "+json.dumps({"fixture":name,"status":item["status"],"computed_count":item.get("declared_computed_fields"),"unresolved":len(item.get("unresolved_computed_fields",[])),"expectation_failures":len(item.get("authored_expectation_failures",[])),"error":item.get("error")}),flush=True)
    report["status"]="supplemental-engine-smoke-passed" if len(report["examples"])==2 and all(x["status"]=="engine-example-smoke-passed" for x in report["examples"]) else "supplemental-engine-smoke-limited-or-failed"
except Exception as exc:
    report.update(status="supplemental-engine-smoke-blocked",error=repr(exc),traceback=traceback.format_exc())
finally:
    if originals:
        try:
            report["source_after"]=integrity(originals)
            if not report["source_after"]["unchanged"]: report["status"]="source-integrity-mismatch"
        except Exception as exc: report["source_after_error"]=repr(exc); report["status"]="source-integrity-unverified"
    report["finished_utc"]=now()
    if report["status"]=="supplemental-engine-smoke-passed": exit_code=0
    write_new("result.json",(json.dumps(report,indent=2)+"\n").encode("utf-8"))
    print("SMOKE_FINAL "+json.dumps({"status":report["status"],"result":str(RUN/"result.json"),"source_unchanged":report.get("source_after",{}).get("unchanged"),"error":report.get("error")}),flush=True)
raise SystemExit(exit_code)
