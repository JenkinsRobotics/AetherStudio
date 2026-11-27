"""Register Aether Lab as a suite app (2026-11-13), with its first build as Lab's baseline.

Run from the repository root after `npm run build` in ~/GITHUB/Aether-Lab and
`cargo build --release -p aether-server --bin aether-native-host` with `lab` in
core/host/application-catalog.json and presentation.rs.

The application catalog is compiled into the host, and the host refuses a
frontend entry for an app that is not in it. So one stop/start switches three
things together: the host binary, `frontends.json` with `apps.lab`, and the app
registry with `baseline.lab`. products.json has no Lab worker and is not touched,
so `baseline_products` is unchanged. Database, every other frontend and every
app selection are carried over. Once serving, Lab is enabled for every tenant
with the same row the admin "configure app" action writes, plus an audit row.
Later Lab updates go through dev/rebuild/app_update.py like any other app.

A host that exits during startup, or any other failure before Lab is enabled,
restores the previous launch agent and registry and waits for the previous host.
"""
from pathlib import Path
import copy,fcntl,hashlib,importlib.util,json,os,plistlib,re,shutil,struct,sys,time
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('company',ROOT/'dev/rebuild/company-directory/promote.py');cd=importlib.util.module_from_spec(spec);spec.loader.exec_module(cd)
NEW=ROOT/'target/release/aether-native-host'
DIST=Path.home()/'GITHUB/Aether-Lab/dist'
APP='lab'

def version(root,app):
    """cd.drive_version for any app: the host injects `aether-app` = app and serves under /app/."""
    digest=hashlib.sha256()
    extensions=set('html js mjs css json wasm svg png jpg jpeg webp gif ico woff woff2 ttf otf onnx task bin txt md'.split())
    for path in sorted(root.rglob('*'),key=lambda p:p.relative_to(root).as_posix().encode()):  # host BTreeMap order
        assert not path.is_symlink()
        relative=path.relative_to(root)
        if not path.is_file() or any(part.startswith('.') or not re.fullmatch(r'[a-zA-Z0-9_ .@()-]+',part) for part in relative.parts):continue
        if path.suffix[1:] not in extensions and path.name not in ('LICENSE','NOTICE'):continue
        data=path.read_bytes()
        if path.suffix=='.html':
            source=data.decode();tags=f'<meta name="aether-app" content="{app}"><link rel="stylesheet" href="/suite/account.css"><script type="module" src="/suite/account.js"></script></head>'
            data=(source.replace('</head>',tags,1) if '</head>' in source else '<head>'+tags+source).encode()
        digest.update(f'/{app}/{relative.as_posix()}'.encode()+b'\0'+struct.pack('<Q',len(data))+data)
    return 'bundled-'+digest.hexdigest()[:16]

def current(status):return {a['app']:a['current'] for a in status['apps']}
def selected(status):return [{k:v for k,v in a.items() if k!='available'} for a in status['apps'] if a['app']!=APP]

def job_pid():
    match=re.search(rb'\bpid = (\d+)',cd.helpers.launch('print',cd.helpers.JOB).stdout)
    return int(match[1]) if match else None

def stop():
    # bootout returns while the host is still draining (launchd allows it ExitTimeOut,
    # 45 s); the shared start() retries bootstrap for only 30 s, so wait for launchd
    # to remove the job first (same fix as vector-retirement, 2026-11-13).
    cd.helpers.launch('bootout',cd.helpers.JOB)
    for _ in range(180):
        if cd.helpers.launch('print',cd.helpers.JOB).returncode!=0:return
        time.sleep(.5)
    raise RuntimeError('Server did not stop')

def ready(config,seconds=1500):
    """cd.ready, but a host that exits (launchd would restart it forever) fails at once."""
    deadline=time.monotonic()+seconds;pid=None
    while time.monotonic()<deadline:
        now=job_pid()
        if pid is None:pid=now
        elif now not in (None,pid):raise RuntimeError('Host exited during startup')
        try:return cd.ready(config,10)
        except RuntimeError:pass
    raise RuntimeError('Host did not become ready')

def promote():
    raw=cd.MARKER.read_bytes();old=json.loads(raw);prior=cd.AGENT.read_bytes();config=json.loads(Path(old['config']).read_text());env=config['environment']
    updates=Path(env['AETHER_NATIVE_APP_UPDATES']);registry_path=updates/'active.json';registry_bytes=registry_path.read_bytes();registry=json.loads(registry_bytes)
    front=json.loads(Path(env['AETHER_NATIVE_FRONTENDS']).read_text())
    assert APP not in front['apps'] and APP not in registry['baseline'],'Lab is already registered on this installation'
    catalog=[a['id'] for a in json.loads((ROOT/'core/host/application-catalog.json').read_text())]
    assert APP in catalog and set(front['apps'])<=set(catalog),'Catalog does not match the installed frontends'
    binary=NEW.read_bytes();assert cd.sha(binary)!=old['binary_sha256'] and b'{"id":"lab"' in binary,'Build the host with lab in its catalog first'
    assert NEW.stat().st_mtime>(ROOT/'core/host/application-catalog.json').stat().st_mtime,'Host binary is older than the catalog'
    assert (DIST/'index.html').is_file(),'Build Aether Lab first'
    for app,root in front['apps'].items():assert version(Path(root),app)==registry['baseline'][app],f'Version formula does not reproduce the {app} baseline'
    status=cd.control(updates,{'action':'status'})
    agent=plistlib.loads(prior);assert agent['ProgramArguments']==[old['binary'],'serve','--config',old['config']]
    gen=cd.BASE/('lab-registration-'+time.strftime('%Y%m%d-%H%M%S'));(gen/'bin').mkdir(parents=True,mode=0o700)
    shutil.copy2(NEW,gen/'bin/aether-native-host');assert (gen/'bin/aether-native-host').read_bytes()==binary
    shutil.copytree(DIST,gen/APP);lab_version=version(gen/APP,APP)
    front['apps'][APP]=str(gen/APP)
    new_config=copy.deepcopy(config);new_config['environment']['AETHER_NATIVE_FRONTENDS']=str(gen/'frontends.json')
    new_registry=copy.deepcopy(registry);new_registry['baseline'][APP]=lab_version
    candidate=dict(old,generation=str(gen),config=str(gen/'installation.json'),binary=str(gen/'bin/aether-native-host'),binary_sha256=cd.sha(binary))
    agent['ProgramArguments']=[candidate['binary'],'serve','--config',candidate['config']];plist=plistlib.dumps(agent)
    for name,value in [('frontends.json',front),('installation.json',new_config),('candidate-installation.json',candidate),('candidate-registry.json',new_registry)]:(gen/name).write_bytes(cd.encode(value))
    for name,data in [('previous-installation.json',raw),('previous-server.plist',prior),('previous-registry.json',registry_bytes),('server.plist',plist)]:(gen/name).write_bytes(data)
    os.chmod(gen/'installation.json',0o600)
    assert job_pid(),'Server is not running'
    stopped=time.monotonic()
    try:
        stop()
        assert registry_path.read_bytes()==registry_bytes,'Concurrent activation'
        cd.atomic(registry_path,cd.encode(new_registry));cd.atomic(cd.AGENT,plist)
        cd.helpers.start();ready(new_config)
        after=cd.control(updates,{'action':'status'})
        assert current(after).get(APP)==lab_version,'Lab is not served at its baseline'
        assert selected(after)==selected(status),'Another app changed'
        cd.atomic(cd.MARKER,cd.encode(candidate))
    except BaseException as error:
        print(f'Restoring the previous host: {error!r}',flush=True)
        stop();cd.atomic(registry_path,registry_bytes);cd.atomic(cd.AGENT,prior);cd.helpers.start();cd.ready(config)
        print('Previous host restored and serving.',flush=True)
        raise
    enabled=cd.audit.sql(new_config,f"WITH t AS (SELECT DISTINCT tenant FROM aether_access.applications), a AS (INSERT INTO aether_access.applications SELECT tenant,'{APP}',true,false FROM t ON CONFLICT(tenant,id) DO NOTHING RETURNING tenant) INSERT INTO aether_access.audit(tenant,actor,action,target) SELECT tenant,'operator:lab-registration','configure_app','{APP}' FROM a RETURNING tenant;").splitlines()[:-1]  # last line is psql's INSERT tag
    result={'installed':True,'generation':gen.name,'registered':APP,'lab':lab_version,'enabled_tenants':enabled,'apps':current(after),'binary_sha256':candidate['binary_sha256'],'previous_binary_sha256':old['binary_sha256'],'products_unchanged':True,'database_restarted':False,'offline_seconds':round(time.monotonic()-stopped)}
    (gen/'deployment-report.json').write_bytes(cd.encode(result));print(json.dumps(result,indent=2),flush=True)

if __name__=='__main__':
    os.umask(0o077)
    with (cd.BASE/'studio-release.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        promote()
