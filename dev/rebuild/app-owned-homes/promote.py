"""Qualified local frontend/host update. No database migration and no repository commits.

App releases are staged from private, clean source snapshots. Existing source
checkouts and indexes are never reset/staged/committed, including other agents' edits.
"""
from pathlib import Path
from types import SimpleNamespace
import copy,fcntl,hashlib,importlib.util,json,os,plistlib,shutil,ssl,subprocess,sys,time,urllib.request
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'dev/rebuild'),str(ROOT/'dev/rebuild/cad-r66')]
from app_update import stage,control,atomic
from preservation import tree
import database_checks as audit
spec=importlib.util.spec_from_file_location('install_helpers',ROOT/'dev/rebuild/app-updates/install_host.py');helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)
BASE=Path.home()/'Library/Application Support/Aether Studio Native';MARKER=BASE/'current-installation.json';AGENT=Path.home()/'Library/LaunchAgents/com.aether.studio.native.server.plist'
EV=ROOT/'.verification/app-owned-homes'
APPS={'cad':'Aether-CAD','map':'Aether-Map','animation':'Aether-Animation','io':'Aether-IO','sketch':'Aether-Sketch','vector':'Aether-Vector'}
os.umask(0o077)
def encode(value):return (json.dumps(value,indent=2)+'\n').encode()
def sha(data):return hashlib.sha256(data).hexdigest()
def git(root,*args):return subprocess.check_output(['git',*args],cwd=root).decode().strip()
def source_snapshot(root,target):
    files={p.decode() for p in subprocess.check_output(['git','ls-files','-z','--cached','--others','--exclude-standard'],cwd=root).split(b'\0') if p}
    pkgroot=root/'web' if root.name=='Aether-Animation' else root
    # Retain exactly the current vendored dependency archives, not historical versions.
    pkg=json.loads((pkgroot/'package.json').read_text());archives=set()
    for group in ['dependencies','devDependencies']:
        for ref in pkg.get(group,{}).values():
            if ref.startswith('file:'):
                path=(pkgroot/ref[5:]).resolve()
                if path.is_file():archives.add(path.relative_to(root).as_posix())
    files={p for p in files if not p.endswith('.tgz') or p in archives}|archives
    selected={p:sha((root/p).read_bytes()) for p in sorted(files) if (root/p).is_file() and not (root/p).is_symlink()}
    target.mkdir(parents=True)
    for name,digest in selected.items():
        source=root/name;dest=target/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,dest)
        assert sha(dest.read_bytes())==digest
    provenance={'repository':str(root),'head':git(root,'rev-parse','HEAD'),'worktree_diff_sha256':sha(subprocess.check_output(['git','diff','HEAD','--binary'],cwd=root)),'files':selected,'historical_dependency_archives_omitted':True}
    (target/'SOURCE_SNAPSHOT.json').write_bytes(encode(provenance))
    subprocess.run(['git','init','-q','-b','alpha-0.1'],cwd=target,check=True)
    subprocess.run(['git','add','--force','--all'],cwd=target,check=True)
    subprocess.run(['git','-c','user.name=Aether qualification','-c','user.email=qualification@localhost','commit','-q','-m','Qualified app-owned-home source snapshot'],cwd=target,check=True)
    assert all((root/p).is_file() and sha((root/p).read_bytes())==digest for p,digest in selected.items()),'Source changed while snapshotting'
    return provenance

def columns(config):
    query="""SELECT jsonb_object_agg(tab,cols) FROM (
      SELECT c.table_schema||'.'||c.table_name tab,jsonb_agg(c.column_name ORDER BY c.ordinal_position) cols
      FROM information_schema.columns c JOIN pg_tables t ON t.schemaname=c.table_schema AND t.tablename=c.table_name
      WHERE c.table_schema IN ('aether_identity','aether_access','aether_store','aether_settings') AND c.table_name!='schema_state'
      GROUP BY c.table_schema,c.table_name) q;"""
    return json.loads(audit.sql(config,query))

def snapshot(config,shape):
    # One read-only snapshot/connection, rather than one process per table.
    parts=[]
    for table,cols in shape.items():
        assert all(part.replace('_','').isalnum() for part in table.split('.')+cols)
        selected=','.join('"'+col+'"' for col in cols)
        parts.append(f"SELECT '{table}' name,(SELECT count(*)::text||'|'||md5(coalesce(string_agg(h,'' ORDER BY h),'')) FROM (SELECT md5(row_to_json(t)::text) h FROM (SELECT {selected} FROM {table}) t) q) result")
    output=audit.sql(config,"BEGIN READ ONLY; SELECT jsonb_object_agg(name,result) FROM ("+' UNION ALL '.join(parts)+") tables; ROLLBACK;")
    return json.loads(next(line for line in output.splitlines() if line.startswith('{')))

def ready(config):
    env=config['environment'];origin=env['AETHER_NATIVE_PUBLIC_ORIGIN'];tls=ssl.create_default_context(cafile=str(Path(env['AETHER_NATIVE_TLS_ROOT'])/'aether-ca.pem'))
    deadline=time.monotonic()+3600;last=0
    while time.monotonic()<deadline:
        try:
            with urllib.request.urlopen(origin+'/healthz',context=tls,timeout=3) as response:
                if response.status==200:return
        except OSError:pass
        if time.monotonic()-last>30:print('Loading retained immutable app releases…',flush=True);last=time.monotonic()
        time.sleep(2)
    raise RuntimeError('Native host did not start')

def prepare():
    for report in ['browser.json','host-browser.json']:assert json.loads((EV/report).read_text())['passed']
    raw=MARKER.read_bytes();old=json.loads(raw);prior=AGENT.read_bytes();config=json.loads(Path(old['config']).read_text());env=config['environment']
    updates=Path(env['AETHER_NATIVE_APP_UPDATES']);registry=(updates/'active.json').read_bytes();status=control(updates,{'action':'status'})
    generation=BASE/('app-owned-homes-'+time.strftime('%Y%m%d-%H%M%S'));generation.mkdir(mode=0o700)
    releases=[];front=json.loads(Path(env['AETHER_NATIVE_FRONTENDS']).read_text())
    inputs={}
    for app,name in APPS.items():
        root=ROOT.parent/name;snapshot=generation/'sources'/name
        provenance=source_snapshot(root,snapshot)
        contract=json.loads((root/'aether-release.json').read_text());dist=root/contract['frontend'];qualified=tree(dist)
        if (snapshot/contract['frontend']).exists():shutil.rmtree(snapshot/contract['frontend'])
        shutil.copytree(dist,snapshot/contract['frontend']);assert tree(snapshot/contract['frontend'])==qualified
        # Builds are ignored, matching the owning repo's normal release contract.
        assert not git(snapshot,'status','--porcelain','--untracked-files=no')
        released=stage(updates,SimpleNamespace(repo=snapshot,frontend=snapshot/contract['frontend'],app=app,worker=None,downloads=None))
        releases.append(released);inputs[app]={'repo':str(root),'source':provenance['head'],'frontend':qualified,'snapshot':str(snapshot)}
        print('Staged',app,released['release'],flush=True)
    (generation/'bin').mkdir();shutil.copy2(ROOT/'target/release/aether-native-host',generation/'bin/aether-native-host')
    shutil.copytree(ROOT/'studio/dist',generation/'studio')
    shutil.copytree(front['branding'],generation/'branding')
    for app in ['studio','cad','map','animation','io','sketch','vector','drive','ui']:
        subprocess.run(['/usr/bin/swift',str(ROOT/'core/host/ServerClientIcon.swift'),str(ROOT/f'core/assets/branding/apps/{app}.png'),str(generation/f'branding/{app}-studio.png')],env=dict(os.environ,DEVELOPER_DIR='/Library/Developer/CommandLineTools'),check=True,capture_output=True)
    front['studio']=str(generation/'studio');front['branding']=str(generation/'branding')
    config['environment']['AETHER_NATIVE_FRONTENDS']=str(generation/'frontends.json')
    new=copy.deepcopy(old);new.update(generation=str(generation),binary=str(generation/'bin/aether-native-host'),config=str(generation/'installation.json'),binary_sha256=sha((generation/'bin/aether-native-host').read_bytes()))
    plist=plistlib.loads(prior);assert plist['ProgramArguments']==[old['binary'],'serve','--config',old['config']]
    plist['ProgramArguments']=[new['binary'],'serve','--config',new['config']]
    for name,value in [('frontends.json',front),('installation.json',config),('candidate-installation.json',new),('releases.json',releases),('qualified-inputs.json',inputs)]: (generation/name).write_bytes(encode(value))
    (generation/'server.plist').write_bytes(plistlib.dumps(plist));(generation/'previous-installation.json').write_bytes(raw);(generation/'previous-server.plist').write_bytes(prior);(generation/'previous-registry.json').write_bytes(registry)
    report={'generation':str(generation),'parent_marker':sha(raw),'parent_plist':sha(prior),'parent_config':sha(Path(old['config']).read_bytes()),'parent_registry':sha(registry),'binary':new['binary_sha256'],'studio':tree(ROOT/'studio/dist'),'apps_before':status['apps'],'inputs':inputs,'evidence':{name:sha((EV/name).read_bytes()) for name in ['browser.json','host-browser.json']}}
    (generation/'stage-report.json').write_bytes(encode(report));(EV/'stage.json').write_bytes(encode({'generation':str(generation)}))
    assert raw==MARKER.read_bytes() and registry==(updates/'active.json').read_bytes(),'Installation changed during stage'
    print(json.dumps({'staged':generation.name,'installed':False}),flush=True)

def complete_activation(gen,report,updates,raw,new_plist,old,extra=None):
    # Staging intentionally adds to `available`; it must not alter the baseline,
    # selected release, or installed retention set before activation.
    def selected(apps):return [{k:v for k,v in app.items() if k!='available'} for app in apps]
    assert selected(control(updates,{'action':'status'})['apps'])==selected(report['apps_before']),'Baseline or selected releases changed'
    before_active=json.loads((updates/'active.json').read_text())
    current={a['app']:a['current'] for a in report['apps_before']}
    for release in json.loads((gen/'releases.json').read_text()):
        app=release['app'];control(updates,{'action':'activate','app':app,'release':release['release'],'sha256':release['sha256'],'expected_current':current[app]})
        current[app]=release['release'];print('Activated',app,release['release'],flush=True)
    status=control(updates,{'action':'status'});assert {a['app']:a['current'] for a in status['apps']}==current
    now=json.loads((updates/'active.json').read_text())
    for app in APPS:
        prior_service=next(x for x in before_active['installed'] if x['app']==app and x['release']==before_active['active'][app])
        service=next(x for x in now['installed'] if x['app']==app and x['release']==now['active'][app])
        assert (service['worker'],service['downloads'])==(prior_service['worker'],prior_service['downloads']),'Product runtime changed'
    assert MARKER.read_bytes()==raw and AGENT.read_bytes()==new_plist
    atomic(MARKER,(gen/'candidate-installation.json').read_bytes())
    result={'installed':True,'generation':gen.name,'apps':current,'database_restarted':False,'database_migrated':False,'engines_and_downloads_preserved':True,'ui_and_drive_preserved':True,'origin':old['origin'],**(extra or {})}
    (EV/'installed.json').write_bytes(encode(result));print(json.dumps(result),flush=True)

def resume():
    """Finish the already-started candidate without restarting a healthy boot.

    Operator recovery only: the prior controller must have exited. The shared
    release lock, unchanged parent marker/registry, exact candidate launch agent,
    and running executable guard against adopting another installation.
    """
    gen=Path(json.loads((EV/'stage.json').read_text())['generation']);report=json.loads((gen/'stage-report.json').read_text())
    raw=MARKER.read_bytes();old=json.loads(raw);config=json.loads(Path(old['config']).read_text());updates=Path(config['environment']['AETHER_NATIVE_APP_UPDATES'])
    new=json.loads((gen/'installation.json').read_text());new_plist=(gen/'server.plist').read_bytes()
    assert sha(raw)==report['parent_marker'] and sha(Path(old['config']).read_bytes())==report['parent_config'],'Host changed'
    assert AGENT.read_bytes()==new_plist,'Candidate is not the registered host'
    assert sha((updates/'active.json').read_bytes())==report['parent_registry'],'A release was already activated; inspect before resuming'
    assert sha((gen/'bin/aether-native-host').read_bytes())==report['binary']
    command=str(gen/'bin/aether-native-host')+' serve'
    commands=subprocess.check_output(['ps','-axo','command='],text=True).splitlines()
    assert command in commands,'Candidate process is not running'
    expected=copy.deepcopy(config);expected['environment']['AETHER_NATIVE_FRONTENDS']=str(gen/'frontends.json');assert new==expected
    pg=Path(old['data'])/'postgres/postmaster.pid';pg_id=pg.read_text().splitlines()[:3]
    assert int(pg_id[2]) < (gen/'stage-report.json').stat().st_mtime,'Database restarted since staging'
    keep=helpers.keep(config)
    print('Resuming candidate startup; no host or database restart.',flush=True)
    ready(new)
    assert pg.read_text().splitlines()[:3]==pg_id and helpers.keep(config)==keep,'Preserved runtime changed'
    complete_activation(gen,report,updates,raw,new_plist,old,{'completed_after_extended_startup':True})

def install():
    gen=Path(json.loads((EV/'stage.json').read_text())['generation']);report=json.loads((gen/'stage-report.json').read_text())
    raw=MARKER.read_bytes();prior=AGENT.read_bytes();old=json.loads(raw);config=json.loads(Path(old['config']).read_text());updates=Path(config['environment']['AETHER_NATIVE_APP_UPDATES'])
    assert sha(raw)==report['parent_marker'] and sha(prior)==report['parent_plist'] and sha(Path(old['config']).read_bytes())==report['parent_config'],'Host changed: restage'
    assert sha((updates/'active.json').read_bytes())==report['parent_registry'],'App releases changed: restage'
    assert sha((gen/'bin/aether-native-host').read_bytes())==report['binary']
    assert tree(ROOT/'studio/dist')==report['studio']
    for app,entry in report['inputs'].items():
        root=Path(entry['repo']);contract=json.loads((root/'aether-release.json').read_text());assert tree(root/contract['frontend'])==entry['frontend'],'Frontend changed'
    keep=helpers.keep(config);pg=Path(old['data'])/'postgres/postmaster.pid';pg_id=pg.read_text().splitlines()[:3]
    shape=columns(config);new=json.loads((gen/'installation.json').read_text());candidate=(gen/'candidate-installation.json').read_bytes();new_plist=(gen/'server.plist').read_bytes()
    expected=copy.deepcopy(config);expected['environment']['AETHER_NATIVE_FRONTENDS']=str(gen/'frontends.json');assert new==expected
    before_active=json.loads((updates/'active.json').read_text())
    assert helpers.launch('bootout',helpers.JOB).returncode==0,'Could not stop host'
    activated=[]
    try:
        assert sha((updates/'active.json').read_bytes())==report['parent_registry'],'Concurrent activation'
        before=snapshot(config,shape)
        atomic(AGENT,new_plist);assert snapshot(config,shape)==before,'Data changed while host was stopped'
        helpers.start();ready(new)
        assert pg.read_text().splitlines()[:3]==pg_id,'Database restarted'
        assert helpers.keep(config)==keep,'Retained inputs changed'
        assert [{k:v for k,v in a.items() if k!='available'} for a in control(updates,{'action':'status'})['apps']]==[{k:v for k,v in a.items() if k!='available'} for a in report['apps_before']],'Baseline or selected releases changed'
        current={a['app']:a['current'] for a in report['apps_before']}
        for release in json.loads((gen/'releases.json').read_text()):
            app=release['app'];result=control(updates,{'action':'activate','app':app,'release':release['release'],'sha256':release['sha256'],'expected_current':current[app]})
            activated.append((app,current[app],release['release']));current[app]=release['release'];print('Activated',app,release['release'],flush=True)
        status=control(updates,{'action':'status'});assert {a['app']:a['current'] for a in status['apps']}==current
        now=json.loads((updates/'active.json').read_text())
        for app in APPS:
            prior_service=next(x for x in before_active['installed'] if x['app']==app and x['release']==before_active['active'][app])
            service=next(x for x in now['installed'] if x['app']==app and x['release']==now['active'][app])
            assert (service['worker'],service['downloads'])==(prior_service['worker'],prior_service['downloads']),'Product runtime changed'
        assert MARKER.read_bytes()==raw and AGENT.read_bytes()==new_plist
        atomic(MARKER,candidate)
        result={'installed':True,'generation':gen.name,'apps':current,'database_restarted':False,'database_migrated':False,'unchanged_tables_during_swap':len(before),'engines_and_downloads_preserved':True,'ui_and_drive_preserved':True,'origin':old['origin']}
        (EV/'installed.json').write_bytes(encode(result));print(json.dumps(result),flush=True)
    except BaseException:
        # Do not roll the database back. Only restore selected frontend/host versions.
        for app,previous,selected in reversed(activated):control(updates,{'action':'rollback','app':app,'release':previous,'expected_current':selected})
        helpers.launch('bootout',helpers.JOB);atomic(AGENT,prior);helpers.start();ready(config)
        raise

if __name__=='__main__':
    with (BASE/'studio-release.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if sys.argv[1:]==['prepare']:prepare()
        elif sys.argv[1:]==['install']:install()
        elif sys.argv[1:]==['resume']:resume()
        else:raise SystemExit('Use prepare, install or resume')
