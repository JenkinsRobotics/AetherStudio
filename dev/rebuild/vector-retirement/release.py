"""Retire Aether Vector as a suite app (2026-11-12: it is Sketch's Vector workspace).

Run from the repository root after
`cargo build --release -p aether-server --bin aether-native-host`.

The application catalog is compiled into the host, and the host refuses a
frontend or app-release entry for an app that is not in it. So one stop/start
switches three things together: the host binary, `frontends.json` without
`apps.vector`, and the app registry without Vector's baseline, selection and
installed releases. products.json has no Vector worker and is not touched, so
`baseline_products` is unchanged. Database, every other frontend and every other
app selection are carried over. Vector's packages stay on disk, unreferenced.

A host that exits during startup, or any other failure, restores the previous
launch agent and registry and waits for the previous host to serve again.
"""
from pathlib import Path
import copy,fcntl,importlib.util,json,os,plistlib,re,shutil,time
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('company',ROOT/'dev/rebuild/company-directory/promote.py');cd=importlib.util.module_from_spec(spec);spec.loader.exec_module(cd)
NEW=ROOT/'target/release/aether-native-host'
APP='vector'

def selected(status):return [{k:v for k,v in a.items() if k!='available'} for a in status['apps'] if a['app']!=APP]

def job_pid():
    match=re.search(rb'\bpid = (\d+)',cd.helpers.launch('print',cd.helpers.JOB).stdout)
    return int(match[1]) if match else None

def stop():
    # bootout returns while the host is still draining (launchd allows it ExitTimeOut,
    # 45 s; it took 32 s on 2026-11-13). The shared start() retries bootstrap for only
    # 30 s, so wait here until launchd has removed the job.
    cd.helpers.launch('bootout',cd.helpers.JOB)
    for _ in range(180):
        if cd.helpers.launch('print',cd.helpers.JOB).returncode!=0:return
        time.sleep(.5)
    raise RuntimeError('Server did not stop')

def ready(config,seconds=1500):
    """cd.ready, but a host that exits (launchd would restart it forever) fails at once."""
    deadline=time.monotonic()+seconds;pid=None
    while time.monotonic()<deadline:
        current=job_pid()
        if pid is None:pid=current
        elif current not in (None,pid):raise RuntimeError('Host exited during startup')  # launchd restarted it
        try:return cd.ready(config,10)
        except RuntimeError:pass
    raise RuntimeError('Host did not become ready')

def promote():
    raw=cd.MARKER.read_bytes();old=json.loads(raw);prior=cd.AGENT.read_bytes();config=json.loads(Path(old['config']).read_text());env=config['environment']
    updates=Path(env['AETHER_NATIVE_APP_UPDATES']);registry_path=updates/'active.json';registry_bytes=registry_path.read_bytes();registry=json.loads(registry_bytes)
    front=json.loads(Path(env['AETHER_NATIVE_FRONTENDS']).read_text())
    assert APP in front['apps'] and APP in registry['baseline'],'Vector is already retired on this installation'
    assert all(json.loads(Path(m).read_text())['app']!=APP for m in json.loads(Path(env['AETHER_NATIVE_PRODUCTS']).read_text())['manifests']),'Vector has a worker: products.json would need a re-baseline'
    catalog=[a['id'] for a in json.loads((ROOT/'core/host/application-catalog.json').read_text())]
    assert APP not in catalog and set(front['apps'])-{APP}<=set(catalog)
    binary=NEW.read_bytes();assert cd.sha(binary)!=old['binary_sha256'],'Build the host first'
    assert NEW.stat().st_mtime>(ROOT/'core/host/application-catalog.json').stat().st_mtime,'Host binary is older than the catalog'
    status=cd.control(updates,{'action':'status'})
    agent=plistlib.loads(prior);assert agent['ProgramArguments']==[old['binary'],'serve','--config',old['config']]
    gen=cd.BASE/('vector-retirement-'+time.strftime('%Y%m%d-%H%M%S'));(gen/'bin').mkdir(parents=True,mode=0o700)
    shutil.copy2(NEW,gen/'bin/aether-native-host');assert (gen/'bin/aether-native-host').read_bytes()==binary
    del front['apps'][APP]
    new_config=copy.deepcopy(config);new_config['environment']['AETHER_NATIVE_FRONTENDS']=str(gen/'frontends.json')
    new_registry=copy.deepcopy(registry);del new_registry['baseline'][APP];new_registry['active'].pop(APP,None)
    new_registry['installed']=[i for i in registry['installed'] if i['app']!=APP]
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
        assert APP not in {a['app'] for a in after['apps']},'Vector is still served'
        assert selected(after)==selected(status),'Another app changed'
        cd.atomic(cd.MARKER,cd.encode(candidate))
        result={'installed':True,'generation':gen.name,'retired':APP,'removed_installed_releases':len(registry['installed'])-len(new_registry['installed']),'apps':{a['app']:a['current'] for a in after['apps']},'binary_sha256':candidate['binary_sha256'],'previous_binary_sha256':old['binary_sha256'],'products_unchanged':True,'database_restarted':False,'offline_seconds':round(time.monotonic()-stopped)}
        (gen/'deployment-report.json').write_bytes(cd.encode(result));print(json.dumps(result,indent=2),flush=True)
    except BaseException as error:
        print(f'Restoring the previous host: {error!r}',flush=True)
        stop();cd.atomic(registry_path,registry_bytes);cd.atomic(cd.AGENT,prior);cd.helpers.start();cd.ready(config)
        print('Previous host restored and serving.',flush=True)
        raise

if __name__=='__main__':
    os.umask(0o077)
    with (cd.BASE/'studio-release.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        promote()
