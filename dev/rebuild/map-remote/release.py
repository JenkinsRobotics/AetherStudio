"""Map remote management: host-only release with access schema 26 -> 27.

Jonathan approved this release on 2026-10-29. Run from the repository root.

`rehearse` migrates a disposable copy of the live database with the new host,
then serves it on a private port. It never writes to the live database.

`promote` does the following:
1. Stops the server job; PostgreSQL keeps running.
2. Takes a fresh backup with the installed host and runs verify-store.
3. Migrates with the new host and checks that every existing column and row is unchanged.
4. Switches only the server binary and starts it.

The configuration, frontends, app selections, products and data paths are carried over
byte for byte. Before the migration, any failure restarts the previous host. After it,
the previous host cannot open schema 27, so the new host is started on the migrated data;
rollback is restoring the backup it reports.
"""
from pathlib import Path
import copy,fcntl,json,os,plistlib,shutil,socket,subprocess,sys,tempfile,time,urllib.request
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'dev/rebuild/app-owned-homes'))
import promote as p
audit=p.audit
EV=ROOT/'.verification/map-remote-2026-10-29';EV.mkdir(parents=True,exist_ok=True)
NEW=ROOT/'target/release/aether-native-host'

def host(binary,command,env,**extra):
    clean={k:v for k,v in os.environ.items() if not k.startswith(('PG','AETHER_NATIVE_'))}
    clean.update(env,LC_ALL='C',**extra)
    r=subprocess.run([str(binary),command],env=clean,capture_output=True,text=True,timeout=900)
    if r.returncode:raise RuntimeError(f'{command} failed: {r.stderr.strip()[-400:]}')
    return r.stdout

def schema(config):return audit.sql(config,'SELECT version,checksum FROM aether_access.schema_state;').strip()

def rehearse():
    live=json.loads(Path(json.loads(p.MARKER.read_text())['config']).read_text())
    assert schema(live)==f'26|{audit.access_checksum(26)}'
    binaries,db_env=audit.pg(live)
    with tempfile.TemporaryDirectory(prefix='aether-map-remote-',dir='/tmp') as directory:
        root=Path(directory);data=root/'pg'
        dump=subprocess.run([str(binaries/'pg_dump'),'--no-owner','--no-privileges'],env=db_env,capture_output=True,check=True).stdout
        subprocess.run([str(binaries/'initdb'),'-D',str(data),'-U','aether_migration','--auth=trust','--no-locale','--encoding=UTF8'],check=True,capture_output=True)
        subprocess.run([str(binaries/'pg_ctl'),'-D',str(data),'-l',str(root/'pg.log'),'-o',f"-k {root} -h ''",'-w','start'],check=True,capture_output=True)
        clone={'environment':{**live['environment'],'AETHER_NATIVE_PG':f'host={root} user=aether_migration dbname=postgres'}}
        server=None
        try:
            _,env=audit.pg(clone);subprocess.run([str(binaries/'psql'),'-X','-q','-v','ON_ERROR_STOP=1'],env=env,input=dump,check=True,capture_output=True)
            shape=p.columns(clone);before=p.snapshot(clone,shape)
            (root/'objects').mkdir()
            pg_only={'AETHER_NATIVE_PG':clone['environment']['AETHER_NATIVE_PG'],'AETHER_NATIVE_TENANT':live['environment']['AETHER_NATIVE_TENANT'],'AETHER_NATIVE_OBJECTS':str(root/'objects')}
            host(NEW,'migrate',pg_only);host(NEW,'migrate',pg_only)
            assert schema(clone)==f'27|{audit.access_checksum(27)}',schema(clone)
            assert p.snapshot(clone,shape)==before,'existing data changed during migration'
            with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
            env={k:v for k,v in os.environ.items() if not k.startswith(('PG','AETHER_NATIVE_'))}
            env.update(pg_only,AETHER_NATIVE_LISTEN=f'127.0.0.1:{port}')
            with (root/'host.log').open('wb') as log:
                server=subprocess.Popen([str(NEW),'serve'],env=env,stdout=log,stderr=log)
                for _ in range(120):
                    assert server.poll() is None,(root/'host.log').read_text()[-600:]
                    try:
                        with urllib.request.urlopen(f'http://127.0.0.1:{port}/healthz',timeout=1):break
                    except OSError:time.sleep(.5)
                else:raise RuntimeError('rehearsal host did not start')
                req=urllib.request.Request(f'http://127.0.0.1:{port}/api/map/device/status',data=b'{"status":{}}',headers={'content-type':'application/json'},method='POST')
                try:urllib.request.urlopen(req,timeout=3);raise AssertionError('status accepted without a device bearer')
                except urllib.error.HTTPError as e:assert e.code==401,e.code
            devices=audit.sql(clone,'SELECT count(*) FROM aether_access.map_devices;').strip()
            result={'passed':True,'access_schema':'26->27','second_migrate_noop':True,'existing_tables_unchanged':len(before),'map_devices':int(devices),'served':True,'status_requires_bearer':True,'binary_sha256':p.sha(NEW.read_bytes()),'live_mutations':False}
            (EV/'rehearsal.json').write_bytes(p.encode(result));print(json.dumps(result))
        finally:
            if server is not None:server.terminate();server.wait(timeout=30)
            subprocess.run([str(binaries/'pg_ctl'),'-D',str(data),'-m','fast','-w','stop'],capture_output=True)

def selections(status):return [{k:v for k,v in app.items() if k!='available'} for app in status['apps']]

def promote():
    evidence=json.loads((EV/'rehearsal.json').read_text())
    assert evidence['passed'] and p.sha(NEW.read_bytes())==evidence['binary_sha256'],'rehearse this binary first'
    raw=p.MARKER.read_bytes();old=json.loads(raw);prior=p.AGENT.read_bytes();config_bytes=Path(old['config']).read_bytes();config=json.loads(config_bytes)
    agent=plistlib.loads(prior);assert agent['ProgramArguments']==[old['binary'],'serve','--config',old['config']]
    assert schema(config)==f'26|{audit.access_checksum(26)}'
    updates=Path(config['environment']['AETHER_NATIVE_APP_UPDATES']);registry=(updates/'active.json').read_bytes();status=p.control(updates,{'action':'status'})
    gen=p.BASE/('map-remote-'+time.strftime('%Y%m%d-%H%M%S'));(gen/'bin').mkdir(parents=True,mode=0o700)
    shutil.copy2(NEW,gen/'bin/aether-native-host');(gen/'installation.json').write_bytes(config_bytes)
    candidate=copy.deepcopy(old);candidate.update(generation=str(gen),binary=str(gen/'bin/aether-native-host'),config=str(gen/'installation.json'),binary_sha256=p.sha((gen/'bin/aether-native-host').read_bytes()))
    assert candidate['binary_sha256']==evidence['binary_sha256']
    agent['ProgramArguments']=[candidate['binary'],'serve','--config',candidate['config']];next_plist=plistlib.dumps(agent)
    for name,data in [('previous-installation.json',raw),('previous-server.plist',prior),('server.plist',next_plist),('candidate-installation.json',p.encode(candidate))]:(gen/name).write_bytes(data)
    pg=Path(old['data'])/'postgres/postmaster.pid';pg_id=pg.read_text().splitlines()[:3];keep=p.helpers.keep(config)
    backup=p.BASE/'backups'/f"pre-map-remote-{time.strftime('%Y%m%dT%H%M%S')}-stopped"
    env=config['environment'];migrated=swapped=False
    assert p.MARKER.read_bytes()==raw and p.AGENT.read_bytes()==prior and (updates/'active.json').read_bytes()==registry
    assert p.helpers.launch('bootout',p.helpers.JOB).returncode==0
    try:
        shape=p.columns(config);before=p.snapshot(config,shape)
        host(old['binary'],'backup',env,AETHER_NATIVE_BACKUP_DESTINATION=str(backup))
        files=len(json.loads((backup/'manifest.json').read_text())['files']);assert files
        store=json.loads(host(old['binary'],'verify-store',env))
        host(candidate['binary'],'migrate',env);migrated=True
        assert schema(config)==f'27|{audit.access_checksum(27)}'
        assert p.snapshot(config,shape)==before,'existing data changed during migration'
        assert json.loads(host(candidate['binary'],'verify-store',env))==store,'store integrity changed'
        p.atomic(p.AGENT,next_plist);swapped=True
        started=time.monotonic();p.helpers.start();p.ready(config);elapsed=round(time.monotonic()-started,2)
        assert selections(p.control(updates,{'action':'status'}))==selections(status) and (updates/'active.json').read_bytes()==registry,'App selections changed'
        assert pg.read_text().splitlines()[:3]==pg_id and p.helpers.keep(config)==keep,'Retained services changed'
        assert p.MARKER.read_bytes()==raw
        p.atomic(p.MARKER,p.encode(candidate))
        result={'passed':True,'generation':gen.name,'access_schema':'26->27','existing_tables_unchanged':len(before),'store_integrity':store,'backup':str(backup),'backup_files':files,'startup_seconds':elapsed,'apps':{a['app']:a['current'] for a in status['apps']},'app_selections_preserved':True,'configuration_unchanged':True,'database_restarted':False,'binary_sha256':candidate['binary_sha256']}
        (gen/'deployment-report.json').write_bytes(p.encode(result));(EV/'deployment-report.json').write_bytes(p.encode(result));print(json.dumps(result,indent=2))
    except BaseException as error:
        if not migrated:
            if swapped:p.helpers.launch('bootout',p.helpers.JOB)
            p.atomic(p.AGENT,prior);p.helpers.start();p.ready(config);raise
        print(f'After migration: {error}. Backup taken before migration: {backup}',file=sys.stderr)
        p.helpers.launch('bootout',p.helpers.JOB);p.atomic(p.AGENT,next_plist);p.helpers.start();p.ready(config);raise

if __name__=='__main__':
    with (p.BASE/'studio-release.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        {'rehearse':rehearse,'promote':promote}[sys.argv[1]]()
