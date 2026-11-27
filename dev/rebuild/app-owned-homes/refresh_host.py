"""Install the qualified startup-cache fix; preserve every selected app and service."""
from pathlib import Path
import copy,fcntl,json,plistlib,shutil,time
import promote as p

def selections(status):
    return [{k:v for k,v in app.items() if k!='available'} for app in status['apps']]

def run():
    evidence=json.loads((p.EV/'retained-startup.json').read_text())
    binary=p.ROOT/'target/release/aether-native-host'
    assert evidence['passed'] and p.sha(binary.read_bytes())==evidence['binary_sha256']
    raw=p.MARKER.read_bytes();old=json.loads(raw);prior=p.AGENT.read_bytes();config_bytes=Path(old['config']).read_bytes();config=json.loads(config_bytes)
    updates=Path(config['environment']['AETHER_NATIVE_APP_UPDATES']);registry=(updates/'active.json').read_bytes();status=p.control(updates,{'action':'status'})
    current=json.loads(registry);qualified=evidence['qualified_registry']
    for key in ['baseline','baseline_products','baseline_downloads']:
        assert current[key]==qualified[key],'Runtime baseline changed; qualify again'
    assert all(item in current['installed'] for item in qualified['installed']),'Qualified retention entries changed'
    gen=p.BASE/('app-owned-homes-fast-start-'+time.strftime('%Y%m%d-%H%M%S'));(gen/'bin').mkdir(parents=True)
    shutil.copy2(binary,gen/'bin/aether-native-host');(gen/'installation.json').write_bytes(config_bytes)
    candidate=copy.deepcopy(old);candidate.update(generation=str(gen),binary=str(gen/'bin/aether-native-host'),config=str(gen/'installation.json'),binary_sha256=p.sha(binary.read_bytes()))
    agent=plistlib.loads(prior);assert agent['ProgramArguments']==[old['binary'],'serve','--config',old['config']]
    agent['ProgramArguments']=[candidate['binary'],'serve','--config',candidate['config']];next_plist=plistlib.dumps(agent)
    for name,data in [('previous-installation.json',raw),('previous-server.plist',prior),('server.plist',next_plist),('candidate-installation.json',p.encode(candidate)),('qualified-startup.json',p.encode(evidence))]:(gen/name).write_bytes(data)
    pg=Path(old['data'])/'postgres/postmaster.pid';pg_id=pg.read_text().splitlines()[:3];shape=p.columns(config);keep=p.helpers.keep(config)
    assert p.MARKER.read_bytes()==raw and p.AGENT.read_bytes()==prior and (updates/'active.json').read_bytes()==registry
    assert p.helpers.launch('bootout',p.helpers.JOB).returncode==0
    try:
        before=p.snapshot(config,shape)
        p.atomic(p.AGENT,next_plist)
        assert p.snapshot(config,shape)==before,'Data changed during host swap'
        started=time.monotonic();p.helpers.start();p.ready(config);elapsed=round(time.monotonic()-started,2)
        assert selections(p.control(updates,{'action':'status'}))==selections(status) and (updates/'active.json').read_bytes()==registry,'App selections changed'
        assert pg.read_text().splitlines()[:3]==pg_id and p.helpers.keep(config)==keep,'Retained services changed'
        assert p.MARKER.read_bytes()==raw and p.AGENT.read_bytes()==next_plist
        p.atomic(p.MARKER,p.encode(candidate))
        result={'passed':True,'generation':gen.name,'startup_seconds':elapsed,'app_selections_preserved':True,'apps':{a['app']:a['current'] for a in status['apps']},'database_restarted':False,'database_migrated':False,'unchanged_tables_during_swap':len(before),'retained_releases':len(current['installed']),'binary_sha256':candidate['binary_sha256']}
        (p.EV/'startup-installed.json').write_bytes(p.encode(result));print(json.dumps(result),flush=True)
    except BaseException:
        p.helpers.launch('bootout',p.helpers.JOB);p.atomic(p.AGENT,prior);p.helpers.start();p.ready(config)
        raise

def recover(gen):
    """Resume a qualified host-only swap after a pre-marker rollback.

    Read the current registry afresh and retain it exactly. Unselected packages
    may be staged by app owners while the server is starting.
    """
    raw=p.MARKER.read_bytes();prior=p.AGENT.read_bytes();old=json.loads(raw)
    assert raw==(gen/'previous-installation.json').read_bytes()
    assert prior==(gen/'previous-server.plist').read_bytes()
    candidate=json.loads((gen/'candidate-installation.json').read_text());config=json.loads(Path(old['config']).read_text())
    assert (gen/'installation.json').read_bytes()==Path(old['config']).read_bytes()
    evidence=json.loads((gen/'qualified-startup.json').read_text())
    assert evidence['passed'] and p.sha(Path(candidate['binary']).read_bytes())==evidence['binary_sha256']==candidate['binary_sha256']
    updates=Path(config['environment']['AETHER_NATIVE_APP_UPDATES']);registry=(updates/'active.json').read_bytes();captured=json.loads(registry)
    expected={**captured['baseline'],**captured['active']}
    pg=Path(old['data'])/'postgres/postmaster.pid';pg_id=pg.read_text().splitlines()[:3];shape=p.columns(config);keep=p.helpers.keep(config)
    (gen/'recovery-registry.json').write_bytes(registry)
    assert p.helpers.launch('bootout',p.helpers.JOB).returncode==0
    before=p.snapshot(config,shape);next_plist=(gen/'server.plist').read_bytes();p.atomic(p.AGENT,next_plist)
    assert p.snapshot(config,shape)==before
    started=time.monotonic();p.helpers.start();p.ready(config);elapsed=round(time.monotonic()-started,2)
    status=p.control(updates,{'action':'status'});current={a['app']:a['current'] for a in status['apps']}
    assert current==expected and (updates/'active.json').read_bytes()==registry,'Active registry changed; inspect without rolling back other work'
    assert pg.read_text().splitlines()[:3]==pg_id and p.helpers.keep(config)==keep
    assert p.MARKER.read_bytes()==raw and p.AGENT.read_bytes()==next_plist
    p.atomic(p.MARKER,p.encode(candidate))
    result={'passed':True,'generation':gen.name,'startup_seconds':elapsed,'app_selections_preserved':True,'apps':current,'database_restarted':False,'database_migrated':False,'unchanged_tables_during_swap':len(before),'retained_releases':len(captured['installed']),'binary_sha256':candidate['binary_sha256']}
    (p.EV/'startup-installed.json').write_bytes(p.encode(result));print(json.dumps(result),flush=True)

if __name__=='__main__':
    with (p.BASE/'studio-release.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        import sys
        if sys.argv[1:]==['recover']:
            recover(sorted(p.BASE.glob('app-owned-homes-fast-start-*'))[-1])
        else:run()
