"""Drive baseline frontend: a view switch never shows the previous view's rows (2026-11-12).

Run from the repository root after `npm run build` in drive/. Drive is a Studio
baseline frontend, so this replaces only `apps.drive` in frontends.json and
the matching `baseline.drive` in the app registry, with the host stopped.
Binary, database, other frontends and every app selection are carried over;
any failure restores the previous launch agent and registry.
"""
from pathlib import Path
import copy,fcntl,importlib.util,json,plistlib,shutil,sys,time
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('company',ROOT/'dev/rebuild/company-directory/promote.py');cd=importlib.util.module_from_spec(spec);spec.loader.exec_module(cd)
DIST=ROOT/'drive/dist'

def selected(status):return [{k:v for k,v in a.items() if k!='available'} for a in status['apps']]

def promote():
    raw=cd.MARKER.read_bytes();old=json.loads(raw);prior=cd.AGENT.read_bytes();config=json.loads(Path(old['config']).read_text());env=config['environment']
    updates=Path(env['AETHER_NATIVE_APP_UPDATES']);registry_path=updates/'active.json';registry_bytes=registry_path.read_bytes();registry=json.loads(registry_bytes)
    front=json.loads(Path(env['AETHER_NATIVE_FRONTENDS']).read_text())
    assert 'drive' not in registry['active'],'Drive has a selected release: do not replace it with a baseline'
    assert cd.drive_version(Path(front['apps']['drive']))==registry['baseline']['drive'],'Drive version formula no longer matches the host'
    status=cd.control(updates,{'action':'status'})
    agent=plistlib.loads(prior);assert agent['ProgramArguments']==[old['binary'],'serve','--config',old['config']]
    gen=cd.BASE/('drive-view-switch-'+time.strftime('%Y%m%d-%H%M%S'));gen.mkdir(mode=0o700)
    shutil.copytree(DIST,gen/'drive');version=cd.drive_version(gen/'drive');assert version!=registry['baseline']['drive']
    front['apps']['drive']=str(gen/'drive')
    new_config=copy.deepcopy(config);new_config['environment']['AETHER_NATIVE_FRONTENDS']=str(gen/'frontends.json')
    new_registry=copy.deepcopy(registry);new_registry['baseline']['drive']=version
    candidate=dict(old,generation=str(gen),config=str(gen/'installation.json'))
    agent['ProgramArguments']=[old['binary'],'serve','--config',candidate['config']];plist=plistlib.dumps(agent)
    for name,value in [('frontends.json',front),('installation.json',new_config),('candidate-installation.json',candidate),('candidate-registry.json',new_registry)]:(gen/name).write_bytes(cd.encode(value))
    for name,data in [('previous-installation.json',raw),('previous-server.plist',prior),('previous-registry.json',registry_bytes),('server.plist',plist)]:(gen/name).write_bytes(data)
    assert cd.helpers.launch('bootout',cd.helpers.JOB).returncode==0
    try:
        assert registry_path.read_bytes()==registry_bytes,'Concurrent activation'
        cd.atomic(registry_path,cd.encode(new_registry));cd.atomic(cd.AGENT,plist)
        cd.helpers.start();cd.ready(new_config)
        after=cd.control(updates,{'action':'status'})
        assert {a['app']:a['current'] for a in after['apps']}=={**{a['app']:a['current'] for a in status['apps']},'drive':version},'Selections changed'
        assert [a for a in selected(after) if a['app']!='drive']==[a for a in selected(status) if a['app']!='drive']
        cd.atomic(cd.MARKER,cd.encode(candidate))
        result={'installed':True,'generation':gen.name,'drive':{'previous':registry['baseline']['drive'],'current':version},'apps':{a['app']:a['current'] for a in after['apps']},'binary_unchanged':True,'database_restarted':False}
        (gen/'deployment-report.json').write_bytes(cd.encode(result));print(json.dumps(result,indent=2))
    except BaseException:
        cd.helpers.launch('bootout',cd.helpers.JOB);cd.atomic(registry_path,registry_bytes);cd.atomic(cd.AGENT,prior);cd.helpers.start();cd.ready(config)
        raise

if __name__=='__main__':
    with (cd.BASE/'studio-release.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        promote()
