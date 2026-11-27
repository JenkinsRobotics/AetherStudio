"""Exercise product homes against a disposable copy of the installed database."""
from pathlib import Path
import hashlib,json,os,secrets,shutil,socket,subprocess,sys,tempfile,time,urllib.request
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'dev/rebuild/company-directory'),str(ROOT/'dev/rebuild')]
import reconcile as state
from app_update import control
APPS={'cad':'Aether-CAD','map':'Aether-Map','animation':'Aether-Animation/web','io':'Aether-IO','sketch':'Aether-Sketch','vector':'Aether-Vector'}
EV=ROOT/'.verification/app-owned-homes';EV.mkdir(parents=True,exist_ok=True)
os.umask(0o077)

def run():
    retained=os.environ.get('AETHER_HOME_TEST_RETAINED')=='1'
    binary_sha=hashlib.sha256((ROOT/'target/release/aether-native-host').read_bytes()).hexdigest()
    live=state.config(); binaries,db_env=state.db.pg(live)
    fronts=json.loads(Path(live['environment']['AETHER_NATIVE_FRONTENDS']).read_text())
    updates=Path(live['environment']['AETHER_NATIVE_APP_UPDATES'])
    if not retained:
        for app in control(updates,{'action':'status'})['apps']:
            if not app['current'].startswith('bundled-'):fronts['apps'][app['app']]=str(updates/'packages'/app['app']/app['current']/'frontend')
        fronts['studio']=str(ROOT/'studio/dist')
        for app,repo in APPS.items():fronts['apps'][app]=str(ROOT.parent/repo/'dist')
    with tempfile.TemporaryDirectory(prefix='aether-homes-',dir='/tmp') as directory:
        root=Path(directory);dump=root/'snapshot.sql';data=root/'pg'
        with dump.open('wb') as stream:subprocess.run([str(binaries/'pg_dump'),'--no-owner','--no-privileges'],env=db_env,stdout=stream,stderr=subprocess.PIPE,check=True)
        subprocess.run([str(binaries/'initdb'),'-D',str(data),'-U','aether_home_test','--auth=trust','--no-locale','--encoding=UTF8'],check=True,capture_output=True)
        subprocess.run([str(binaries/'pg_ctl'),'-D',str(data),'-l',str(root/'pg.log'),'-o',f"-k {root} -h ''",'-w','start'],check=True,capture_output=True)
        clone={'environment':{'AETHER_NATIVE_PG':f'host={root} user=aether_home_test dbname=postgres'}};process=None
        try:
            _,env=state.db.pg(clone)
            with dump.open('rb') as stream:subprocess.run([str(binaries/'psql'),'-X','-v','ON_ERROR_STOP=1'],env=env,stdin=stream,check=True,capture_output=True)
            before=state.capture(clone);tokens={}
            for user in before['users']:
                token=secrets.token_hex(32);tokens[user['role']]=token
                state.db.sql(clone,"INSERT INTO aether_identity.sessions(tenant,token_hash,user_id,expires) VALUES("+state.quote(user['tenant'])+","+state.quote(hashlib.sha256(token.encode()).hexdigest())+","+state.quote(user['id'])+",clock_timestamp()+interval '1 hour');")
            shutil.copytree(live['environment']['AETHER_NATIVE_OBJECTS'],root/'objects')
            (root/'frontends.json').write_text(json.dumps(fronts))
            with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
            origin=f'http://127.0.0.1:{port}'
            env={k:v for k,v in os.environ.items() if not k.startswith(('AETHER_NATIVE_','PG'))}
            env.update(clone['environment'],AETHER_NATIVE_TENANT=before['organizations'][0]['tenant'],AETHER_NATIVE_OBJECTS=str(root/'objects'),AETHER_NATIVE_LISTEN=f'127.0.0.1:{port}',AETHER_NATIVE_FRONTENDS=str(root/'frontends.json'))
            if retained:
                # Separate control socket, lock and registry. Packages are copied,
                # never hard-linked, so qualification cannot mutate installed files.
                registry=(updates/'active.json').read_bytes()
                (root/'updates').mkdir(mode=0o700)
                if sys.platform=='darwin':
                    # APFS copy-on-write clones have independent file identities.
                    subprocess.run(['/bin/cp','-cR',str(updates/'packages'),str(root/'updates/packages')],check=True)
                else:shutil.copytree(updates/'packages',root/'updates/packages')
                (root/'updates/active.json').write_bytes(registry)
                for key in ['AETHER_NATIVE_PRODUCTS','AETHER_NATIVE_MAP_DOWNLOADS']:
                    if key in live['environment']:env[key]=live['environment'][key]
                env['AETHER_NATIVE_APP_UPDATES']=str(root/'updates')
            with (root/'host.log').open('wb') as log:
                assert hashlib.sha256((ROOT/'target/release/aether-native-host').read_bytes()).hexdigest()==binary_sha
                started=time.monotonic()
                process=subprocess.Popen([str(ROOT/'target/release/aether-native-host'),'serve'],env=env,stdout=log,stderr=log)
                for i in range(600 if retained else 120):
                    if process.poll() is not None:raise RuntimeError('Host stopped: '+(root/'host.log').read_text()[-700:])
                    try:urllib.request.urlopen(origin+'/healthz',timeout=1);break
                    except OSError:time.sleep(.5)
                else:raise RuntimeError('Host startup timed out')
                startup_seconds=round(time.monotonic()-started,2)
                subprocess.run(['node',str(Path(__file__).with_name('host-browser.mjs'))],env=dict(os.environ,AETHER_HOME_TEST_ORIGIN=origin,AETHER_HOME_TEST_SESSIONS=json.dumps(tokens)),check=True)
                if retained:
                    assert (root/'updates/active.json').read_bytes()==registry,'Qualification mutated its captured registry'
                    assert hashlib.sha256((ROOT/'target/release/aether-native-host').read_bytes()).hexdigest()==binary_sha
                    captured=json.loads(registry)
                    (EV/'retained-startup.json').write_text(json.dumps({'passed':True,'startup_seconds':startup_seconds,'retained_releases':len(captured['installed']),'qualified_registry':captured,'binary_sha256':binary_sha,'database':'disposable clone','live_mutations':False},indent=2)+'\n')
                process.terminate();process.wait(timeout=30);process=None
            print(json.dumps({'passed':True,'database':'disposable clone','live_mutations':False}))
        finally:
            if process is not None:process.terminate();process.wait(timeout=30)
            subprocess.run([str(binaries/'pg_ctl'),'-D',str(data),'-m','fast','-w','stop'],check=True,capture_output=True)
if __name__=='__main__':run()
