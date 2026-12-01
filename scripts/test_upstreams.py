"""Build pinned upstreams unchanged; keep generated files under the selected P: root."""
from __future__ import annotations
import argparse, datetime, hashlib, json, os, platform, re, shutil, subprocess, sys, time, urllib.request, zipfile, zlib
from pathlib import Path, PurePosixPath
sys.dont_write_bytecode = True
PRIORITY = ['cameronehrlich--opentaxengine','telosnews--TelosTax','filedcom--opentax']
def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(json.dumps(value, indent=2), encoding='utf-8')
    temporary.replace(path)
def prepare_environment(art):
    env = os.environ.copy()
    names = {'TEMP':'tmp','TMP':'tmp','PIP_CACHE_DIR':'cache/pip','NPM_CONFIG_CACHE':'cache/npm','NPM_CONFIG_PREFIX':'tools/npm','BUN_INSTALL_CACHE_DIR':'cache/bun','BUN_INSTALL':'tools/bun','UV_CACHE_DIR':'cache/uv','UV_PYTHON_INSTALL_DIR':'tools/python','UV_TOOL_DIR':'tools/uv'}
    for key, rel in names.items():
        path = art/rel
        path.mkdir(parents=True, exist_ok=True)
        env[key] = str(path)
    config = art/'config'
    config.mkdir(exist_ok=True)
    for name in ['npm-user.conf','npm-global.conf']:
        path = config/name
        if not path.exists(): path.write_text('', encoding='utf-8')
    env.update(PYTHONDONTWRITEBYTECODE='1',PIP_DISABLE_PIP_VERSION_CHECK='1',NPM_CONFIG_USERCONFIG=str(config/'npm-user.conf'),NPM_CONFIG_GLOBALCONFIG=str(config/'npm-global.conf'),CI='true')
    env.update(NODE_ENV='development',PIP_NO_INPUT='1',NPM_CONFIG_AUDIT='false',NPM_CONFIG_FUND='false')
    for key in ['OPENAI_API_KEY','ANTHROPIC_API_KEY','GEMINI_API_KEY','GOOGLE_API_KEY','AZURE_OPENAI_API_KEY']:
        env.pop(key,None)
    return env
def fetch(url, path):
    print('DOWNLOAD '+url, flush=True)
    req = urllib.request.Request(url, headers={'User-Agent':'Taxora-upstream-baseline'})
    with urllib.request.urlopen(req, timeout=90) as response, path.open('wb') as output:
        shutil.copyfileobj(response, output, 1024*1024)
def extract(archive, target, resume=None):
    stage = target.with_name(target.name+'.extracting')
    if target.exists(): return
    if resume and resume.exists() and not stage.exists(): resume.rename(stage)
    stage.mkdir(parents=True, exist_ok=True)
    root = stage.resolve()
    with zipfile.ZipFile(archive) as source:
        entries = source.infolist()
        prefix = entries[0].filename.split('/')[0]+'/'
        if sum(e.file_size for e in entries)>2*1024**3: raise ValueError('Archive exceeds baseline extraction bound')
        prepared = []
        for entry in entries:
            if not entry.filename.startswith(prefix): raise ValueError('Archive has multiple or unsafe roots')
            rel = PurePosixPath(entry.filename[len(prefix):])
            if str(rel)=='.': continue
            if rel.is_absolute() or '..' in rel.parts or '\\' in str(rel) or any(':' in p for p in rel.parts): raise ValueError('Unsafe archive member')
            kind = (entry.external_attr >> 16) & 0o170000
            if kind == 0o120000: raise ValueError('Symlink requires explicit platform handling: '+str(rel))
            dest = stage.joinpath(*rel.parts)
            if not dest.resolve().is_relative_to(root): raise ValueError('Destination escaped baseline workspace')
            prepared.append((entry, dest))
        written = reused = 0
        print('EXTRACT '+target.name+' members='+str(len(prepared)), flush=True)
        for entry, dest in prepared:
            if entry.is_dir():
                dest.mkdir(parents=True, exist_ok=True)
                continue
            if dest.is_file() and dest.stat().st_size==entry.file_size and zlib.crc32(dest.read_bytes())==entry.CRC:
                reused += 1
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            with source.open(entry) as data, dest.open('wb') as out:
                shutil.copyfileobj(data, out, 1024*1024)
            written += 1
            if written % 100 == 0: print('EXTRACT '+target.name+' written='+str(written)+' reused='+str(reused), flush=True)
    stage.rename(target)
def verify_originals(archive, source):
    mismatches = []
    checked = 0
    with zipfile.ZipFile(archive) as z:
        prefix = z.namelist()[0].split('/')[0]+'/'
        for entry in z.infolist():
            if entry.is_dir(): continue
            rel = PurePosixPath(entry.filename[len(prefix):])
            path = source.joinpath(*rel.parts)
            checked += 1
            if not path.is_file() or path.stat().st_size!=entry.file_size or zlib.crc32(path.read_bytes())!=entry.CRC:
                mismatches.append(str(rel))
    return {'original_files_checked':checked,'original_file_mismatches':mismatches,'unchanged_original_content':not mismatches}
def run_command(argv, cwd, log_dir, env, label, timeout=1800):
    log = log_dir/(label+'.log')
    started = time.monotonic()
    record = {'label':label,'argv':[str(a) for a in argv],'cwd':str(cwd),'started_utc':now(),'log_path':str(log)}
    print('RUN '+label+' '+subprocess.list2cmdline(record['argv']), flush=True)
    try:
        with log.open('w', encoding='utf-8') as output:
            process = subprocess.Popen(record['argv'],cwd=cwd,env=env,stdout=output,stderr=subprocess.STDOUT)
            try: record['exit_code'] = process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                record['timeout_seconds'] = timeout
                record['process_id'] = process.pid
                record['state'] = 'running-past-soft-time-limit'
                save(log_dir/(label+'-running.json'),record)
                print('STILL_RUNNING '+label+' pid='+str(process.pid)+'; waiting for natural exit without stopping it',flush=True)
                record['exit_code'] = process.wait()
                record['state'] = 'exited-naturally'
        text = log.read_text(encoding='utf-8',errors='replace')
        record['output_tail'] = text[-6000:]
    except Exception as exc:
        record.update(exit_code=None,error=repr(exc))
    record['duration_seconds'] = round(time.monotonic()-started,3)
    record['finished_utc'] = now()
    print('RESULT '+label+' exit='+str(record.get('exit_code'))+' seconds='+str(record['duration_seconds']),flush=True)
    return record
def portable_bun(art, manifest):
    package_manager = manifest.get('packageManager','')
    match = re.fullmatch(r'bun@([0-9]+\.[0-9]+\.[0-9]+)',package_manager)
    url = 'https://api.github.com/repos/oven-sh/bun/releases/'+('tags/bun-v'+match.group(1) if match else 'latest')
    tools = art/'tools'/'bun'
    tools.mkdir(parents=True,exist_ok=True)
    metadata = tools/'release.json'
    if not metadata.exists(): fetch(url,metadata)
    release = json.loads(metadata.read_text(encoding='utf-8'))
    asset_names = ['bun-windows-x64-baseline.zip','bun-windows-x64.zip']
    asset = next((a for name in asset_names for a in release.get('assets',[]) if a['name']==name),None)
    if asset is None: raise RuntimeError('Official Bun release has no supported Windows asset')
    if not asset['browser_download_url'].startswith('https://github.com/oven-sh/bun/releases/download/'): raise ValueError('Unexpected Bun download origin')
    archive = tools/(release['tag_name']+'-'+asset['name'])
    if not archive.exists(): fetch(asset['browser_download_url'],archive)
    destination = tools/release['tag_name']
    extract(archive,destination)
    candidates = list(destination.rglob('bun.exe'))
    if len(candidates)!=1: raise RuntimeError('Portable Bun executable not uniquely found')
    with archive.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    save(tools/'runtime-evidence.json',{'release':release['tag_name'],'url':asset['browser_download_url'],'archive_sha256':digest,'path':str(candidates[0])})
    return candidates[0]
def evaluate(slug, root, art, env):
    run_id=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    previous=art/'metadata'/(slug+'-baseline.json')
    if previous.exists():
        old=json.loads(previous.read_text(encoding='utf-8'))
        save(art/'baseline-history'/slug/('before-'+run_id+'.json'),old)
    result={'candidate':slug,'run_id':run_id,'started_utc':now(),'commands':[],'scope':'unchanged upstream build/tests; not independent tax-law validation'}
    metadata = art/'metadata'/(slug+'-acquisition.json')
    try:
        deadline=time.monotonic()+600
        while not metadata.exists() and time.monotonic()<deadline:
            print('WAITING_FOR_PIN '+slug,flush=True)
            time.sleep(5)
        if not metadata.exists(): raise RuntimeError('Pinned acquisition record unavailable after bounded wait')
        pin = json.loads(metadata.read_text(encoding='utf-8'))
        if pin.get('status')!='acquired-pinned-archive': raise RuntimeError('Pinned source acquisition not successful')
        result.update(revision=pin['revision'],archive_sha256=pin['archive_sha256'])
        archive = Path(pin['archive_path']).resolve()
        if not archive.is_relative_to((art/'archives').resolve()): raise ValueError('Archive is outside authorized cache')
        with archive.open('rb') as payload: archive_digest=hashlib.file_digest(payload,'sha256').hexdigest()
        if archive_digest!=pin['archive_sha256']: raise ValueError('Pinned archive hash mismatch')
        source = art/'baselines'/(slug+'-'+pin['revision'][:12])
        source.parent.mkdir(parents=True,exist_ok=True)
        logs = art/'logs'/slug/run_id
        logs.mkdir(parents=True,exist_ok=True)
        result.update(source_path=str(source),log_directory=str(logs))
        extract(archive,source,art/'tmp'/(slug+'-extract'))
        def run(label,args,timeout=1800):
            item=run_command(args,source,logs,env,label,timeout)
            result['commands'].append(item)
            save(art/'metadata'/(slug+'-baseline.json'),result)
            return item.get('exit_code')==0
        if slug=='telosnews--TelosTax':
            pkg=json.loads((source/'package.json').read_text(encoding='utf-8'))
            shared=json.loads((source/'shared'/'package.json').read_text(encoding='utf-8'))
            result['upstream_scripts']={'root':pkg.get('scripts',{}),'shared':shared.get('scripts',{})}
            npm=shutil.which('npm.cmd') or shutil.which('npm')
            if not npm: raise RuntimeError('npm is unavailable')
            run('runtime-node',['node','--version'],60)
            run('runtime-npm',[npm,'--version'],60)
            if run('install',[npm,'ci','--ignore-scripts','--include=dev']):
                run('build-shared',[npm,'run','build:shared'])
                test_script=shared.get('scripts',{}).get('test','')
                if 'vitest' in test_script and 'run' not in test_script.split():
                    run('calculation-tests',[npm,'run','test','--workspace','shared','--','--run'])
                else: run('calculation-tests',[npm,'run','test','--workspace','shared'])
            result['installation_note']='Dependency lifecycle hooks disabled; authored source and existing build/test scripts unchanged.'
        elif slug=='cameronehrlich--opentaxengine':
            import tomllib
            manifest=tomllib.loads((source/'pyproject.toml').read_text(encoding='utf-8'))
            result['project_metadata']=manifest.get('project',{})
            venv=art/'venvs'/'cameronehrlich-opentaxengine'
            if not venv.exists():
                if not run('create-venv',[sys.executable,'-B','-m','venv',str(venv)]): raise RuntimeError('venv creation failed')
            python=venv/'Scripts'/'python.exe' if os.name=='nt' else venv/'bin'/'python'
            run('runtime-python',[str(python),'--version'],60)
            if run('install-editable',[str(python),'-B','-m','pip','install','-e',str(source)]):
                wheel=art/'dist'/slug; wheel.mkdir(parents=True,exist_ok=True)
                run('build-wheel',[str(python),'-B','-m','pip','wheel','--no-deps','--wheel-dir',str(wheel),str(source)])
                entry=venv/'Scripts'/'opentax.exe' if os.name=='nt' else venv/'bin'/'opentax'
                examples=sorted((source/'examples').glob('*.yaml'))[:6]
                result['example_files']=[str(x.relative_to(source)) for x in examples]
                for example in examples: run('example-'+example.stem,[str(entry),'compute',str(example),'--explain'],120)
                tests=[p for p in source.rglob('test_*.py') if 'tests' in p.parts]
                result['existing_test_files']=[str(p.relative_to(source)) for p in tests]
                if tests:
                    extras=manifest.get('project',{}).get('optional-dependencies',{})
                    if 'dev' in extras: installed=run('install-dev',[str(python),'-B','-m','pip','install',str(source)+'[dev]'])
                    else: installed=run('install-pytest',[str(python),'-B','-m','pip','install','pytest'])
                    if installed: run('calculation-tests',[str(python),'-B','-m','pytest','-q'])
                else: result['test_limit']='No existing pytest test files detected; examples are smoke tests, not independent accuracy tests.'
                run('dependency-versions',[str(python),'-B','-m','pip','freeze'],120)
        elif slug=='filedcom--opentax':
            pkg=json.loads((source/'package.json').read_text(encoding='utf-8'))
            result['upstream_scripts']=pkg.get('scripts',{})
            bun=portable_bun(art,pkg)
            run('runtime-bun',[str(bun),'--version'],60)
            if run('install',[str(bun),'install','--frozen-lockfile','--ignore-scripts']):
                for key in ['test:unit','test:forms']:
                    if key in pkg.get('scripts',{}): run(key.replace(':','-'),[str(bun),'run',key])
                if 'bench' in pkg.get('scripts',{}): run('bench-f1040-2025',[str(bun),'run','bench','--form','f1040','--year','2025'])
                if 'compile' in pkg.get('scripts',{}): run('build-compile',[str(bun),'run','compile'])
            result['installation_note']='Dependency lifecycle hooks disabled. Restricted MeF schema/ATS authorization not established by unit/form tests.'
        result.update(verify_originals(archive,source))
        failed=[x['label'] for x in result['commands'] if x.get('exit_code')!=0]
        result['status']='baseline-commands-passed' if not failed and result.get('unchanged_original_content') else 'baseline-failed-or-limited'
        result['failed_commands']=failed
    except Exception as exc: result.update(status='baseline-blocked',error=repr(exc))
    result['finished_utc']=now()
    save(art/'metadata'/(slug+'-baseline.json'),result)
    save(art/'baseline-history'/slug/(run_id+'.json'),result)
    print('CANDIDATE_DONE '+slug+' '+result['status'],flush=True)
    return result
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--candidate',action='append',choices=PRIORITY)
    parser.add_argument('--coordination-tag', help=argparse.SUPPRESS)
    args=parser.parse_args()
    root=args.root.resolve()
    if os.name=='nt' and root.drive.upper()!='P:': parser.error('This authorized workflow only writes under P:')
    art=root/'.artifacts'/'upstream'
    env=prepare_environment(art)
    os.environ.update({k:v for k,v in env.items() if k in ['TEMP','TMP','PYTHONDONTWRITEBYTECODE']})
    report={'started_utc':now(),'host_runtime':sys.version,'platform':platform.platform(),'root':str(root),'results':[]}
    for slug in args.candidate or PRIORITY:
        report['results'].append(evaluate(slug,root,art,env))
        save(art/'baseline-results.json',report)
    report['finished_utc']=now()
    save(art/'baseline-results.json',report)
if __name__=='__main__': main()
