"""CAD .aethercad go-live: stored-document conversion, Studio host swap, CAD contract change.

Waits for Jonathan's explicit go. Run from the repository root after
`cargo build --release -p aether-server --bin aether-native-host`.

`dry-run` asks the new host to convert every stored CAD file in a transaction it
rolls back; the staged CAD worker's codec opens each result. It writes nothing,
so it may run while Studio serves.

`promote`:
1. Stops the server job; PostgreSQL keeps running.
2. Takes a fresh backup with the installed host and runs verify-store.
3. Converts with the new host (refusals roll the whole apply back), then verify-store.
4. Switches only the server binary and starts it; configuration is carried over byte for byte.
5. Activates the staged CAD release with the operator contract-change attestation.
Other apps' selections must be unchanged. Before conversion, any failure restarts
the previous host. After it, the new host is started on the converted data and
rollback is restoring the reported backup.
"""
from pathlib import Path
import copy,fcntl,json,plistlib,shutil,sys,tempfile,time
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'dev/rebuild/map-remote'));sys.path.insert(0,str(ROOT/'dev/rebuild/app-owned-homes'))
import promote as p
from release import host,selections
EV=ROOT/'.verification/cad-aethercad';EV.mkdir(parents=True,exist_ok=True)
NEW=ROOT/'target/release/aether-native-host'
APP,RELEASE,PACKAGE='cad','alpha-0.1.95','e2cb6253063f4f881ac59e0dc537d482c4a39ceb5a02506d3689446ee9f7b139'

def live():
    marker=json.loads(p.MARKER.read_text());config=json.loads(Path(marker['config']).read_text())
    return marker,config,Path(config['environment']['AETHER_NATIVE_APP_UPDATES'])

def products(config,updates,directory):
    """The installed products configuration with only CAD's worker swapped for the staged one."""
    current=json.loads(Path(config['environment']['AETHER_NATIVE_PRODUCTS']).read_text())
    staged=updates/'packages'/APP/RELEASE/'worker/native-worker.json'
    manifests=[m for m in current['manifests'] if json.loads(Path(m).read_text())['app']!=APP]
    assert len(manifests)==len(current['manifests'])-1,'expected exactly one installed CAD worker'
    path=directory/'products.json';path.write_bytes(p.encode({**current,'manifests':[*manifests,str(staged)]}))
    return str(path)

def convert(binary,config,updates,apply):
    with tempfile.TemporaryDirectory(dir=EV) as directory:
        env={**config['environment'],'AETHER_NATIVE_PRODUCTS':products(config,updates,Path(directory))}
        return json.loads(host(binary,'convert-cad-documents-apply' if apply else 'convert-cad-documents',env).strip().splitlines()[-1])

def dry_run():
    _,config,updates=live()
    started=time.monotonic();report=convert(NEW,config,updates,False)
    result={'report':report,'seconds':round(time.monotonic()-started,1),'binary_sha256':p.sha(NEW.read_bytes()),'live_mutations':False}
    (EV/'dry-run.json').write_bytes(p.encode(result));print(json.dumps(result,indent=2))

def promote():
    evidence=json.loads((EV/'dry-run.json').read_text())
    assert p.sha(NEW.read_bytes())==evidence['binary_sha256'],'dry-run this binary first'
    assert not evidence['report']['refused'],'the dry run reported revisions the codec refuses'
    raw=p.MARKER.read_bytes();old,config,updates=live();prior=p.AGENT.read_bytes();config_bytes=Path(old['config']).read_bytes()
    agent=plistlib.loads(prior);assert agent['ProgramArguments']==[old['binary'],'serve','--config',old['config']]
    registry=(updates/'active.json').read_bytes();status=p.control(updates,{'action':'status'})
    current={a['app']:a['current'] for a in status['apps']}[APP]
    gen=p.BASE/('cad-aethercad-'+time.strftime('%Y%m%d-%H%M%S'));(gen/'bin').mkdir(parents=True,mode=0o700)
    shutil.copy2(NEW,gen/'bin/aether-native-host');(gen/'installation.json').write_bytes(config_bytes)
    candidate=copy.deepcopy(old);candidate.update(generation=str(gen),binary=str(gen/'bin/aether-native-host'),config=str(gen/'installation.json'),binary_sha256=p.sha((gen/'bin/aether-native-host').read_bytes()))
    assert candidate['binary_sha256']==evidence['binary_sha256']
    agent['ProgramArguments']=[candidate['binary'],'serve','--config',candidate['config']];next_plist=plistlib.dumps(agent)
    for name,data in [('previous-installation.json',raw),('previous-server.plist',prior),('server.plist',next_plist),('candidate-installation.json',p.encode(candidate))]:(gen/name).write_bytes(data)
    backup=p.BASE/'backups'/f"pre-cad-aethercad-{time.strftime('%Y%m%dT%H%M%S')}-stopped"
    env=config['environment'];converted=swapped=False
    assert p.helpers.launch('bootout',p.helpers.JOB).returncode==0
    try:
        host(old['binary'],'backup',env,AETHER_NATIVE_BACKUP_DESTINATION=str(backup))
        files=len(json.loads((backup/'manifest.json').read_text())['files']);assert files
        json.loads(host(old['binary'],'verify-store',env))
        report=convert(candidate['binary'],config,updates,True);converted=True
        assert report['applied'] and not report['refused'],report
        store=json.loads(host(candidate['binary'],'verify-store',env))
        p.atomic(p.AGENT,next_plist);swapped=True
        p.helpers.start();p.ready(config)
        assert (updates/'active.json').read_bytes()==registry,'App selections changed during restart'
        p.atomic(p.MARKER,p.encode(candidate))
        activation=p.control(updates,{'action':'activate','app':APP,'release':RELEASE,'expected_current':current,'sha256':PACKAGE,'contract_change':True})
        after=p.control(updates,{'action':'status'})
        assert [a for a in selections(after) if a['app']!=APP]==[a for a in selections(status) if a['app']!=APP],'Another app changed'
        result={'passed':True,'generation':gen.name,'conversion':report,'store_integrity':store,'backup':str(backup),'backup_files':files,'activation':activation,'apps':{a['app']:a['current'] for a in after['apps']},'configuration_unchanged':True,'database_restarted':False,'binary_sha256':candidate['binary_sha256']}
        (gen/'deployment-report.json').write_bytes(p.encode(result));(EV/'deployment-report.json').write_bytes(p.encode(result));print(json.dumps(result,indent=2))
    except BaseException as error:
        if not converted:
            if swapped:p.helpers.launch('bootout',p.helpers.JOB)
            p.atomic(p.AGENT,prior);p.helpers.start();p.ready(config);raise
        print(f'After conversion: {error}. Backup taken before conversion: {backup}',file=sys.stderr)
        if not swapped:p.atomic(p.AGENT,next_plist);p.atomic(p.MARKER,p.encode(candidate))
        p.helpers.launch('bootout',p.helpers.JOB);p.helpers.start();p.ready(config);raise

if __name__=='__main__':
    with (p.BASE/'studio-release.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        {'dry-run':dry_run,'promote':promote}[sys.argv[1]]()
