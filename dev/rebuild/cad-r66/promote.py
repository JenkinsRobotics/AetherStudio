"""Guarded CAD core-loop promotion: CAD frontend, matching worker and bounded-package host update; preserve providers, other products and data. Promotion requires the separate host-release approval recorded in the handoff."""
from pathlib import Path
import hashlib,json,os,plistlib,shutil,ssl,subprocess,sys,time,urllib.request,fcntl
from preservation import preserved,http_checks
import database_checks as audit
os.umask(0o077)
ROOT=Path.cwd();EV=ROOT/'.verification/cad-functional-audit-2026-10-23';BASE=Path.home()/'Library/Application Support/Aether Studio Native'
GEN=BASE/'cad-aether-engine-20261020-r66';MARKER=BASE/'current-installation.json';AGENT=Path.home()/'Library/LaunchAgents/com.aether.studio.native.server.plist'
# CAD frontend and worker must agree on saved region references. The worker needs the 32 MiB host package limit.
# Jonathan approved this exact host/worker exception on 2026-10-24. It does not change future CAD release scope.
APPROVED_PARENT="map-visualizer-20261023-r23"
APPROVED_HOST="aether-network-20261023-r1"
APPROVED_OLD_HOST_SHA="dd7e5d5541f98f2dc93e8faa6ebea0032fff602d332cad30479b435f0c4976f5"
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(v):return (json.dumps(v,indent=2)+'\n').encode()
def write(p,b):
 with p.open('xb') as f:os.fchmod(f.fileno(),0o600);f.write(b)
def atomic(p,b):
 q=p.with_name(p.name+'.cad-next');write(q,b);os.replace(q,p)
def hashes(root):
 out={}
 for p in sorted(root.rglob('*')):
  assert not p.is_symlink()
  if p.is_file():out[str(p.relative_to(root))]=sha(p.read_bytes())
 return out
def stage():
 assert 'built in' in (EV/'final-build.log').read_text()
 gates=json.loads((EV/'release-gates.json').read_text());assert gates['passed'] is True
 cad=ROOT.parent/'Aether-CAD'
 assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=cad,text=True).strip()==gates['commit']
 assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=cad,text=True).strip()
 assert hashes(cad/'dist')==gates['frontend_files']
 assert sha((cad/'service/aether_cad_service/runtime/runner.pyz').read_bytes())==gates['worker_sha256']
 host=ROOT/'target/release/aether-native-host';assert sha(host.read_bytes())==gates['host_sha256']
 for name,digest in gates['host_sources'].items():assert sha((ROOT/name).read_bytes())==digest
 raw=MARKER.read_bytes();old=json.loads(raw);prior=AGENT.read_bytes();plist=plistlib.loads(prior);assert plist['ProgramArguments']==[old['binary'],'serve','--config',old['config']]
 assert Path(old['generation']).name==APPROVED_PARENT,'Restage from approved Map r23 installation'
 assert Path(old['binary']).parent.parent.name==APPROVED_HOST
 assert sha(Path(old['binary']).read_bytes())==APPROVED_OLD_HOST_SHA
 config=json.loads(Path(old['config']).read_text());keep=preserved(config);baseline=http_checks(config);frontpath=Path(config['environment']['AETHER_NATIVE_FRONTENDS']);front=json.loads(frontpath.read_text())
 assert MARKER.read_bytes()==raw and AGENT.read_bytes()==prior,'Installation changed while capturing preservation baseline'
 GEN.mkdir(mode=0o700);(GEN/'frontends').mkdir();(GEN/'bin').mkdir()
 shutil.copy2(host,GEN/'bin/aether-native-host');assert sha((GEN/'bin/aether-native-host').read_bytes())==gates['host_sha256']
 for app,source in [('cad',ROOT.parent/'Aether-CAD/dist')]:
  shutil.copytree(source,GEN/'frontends'/app);assert hashes(source)==hashes(GEN/'frontends'/app);front['apps'][app]=str(GEN/'frontends'/app)
 products_path=Path(config['environment']['AETHER_NATIVE_PRODUCTS']);products=json.loads(products_path.read_text())
 old_worker=next(Path(p) for p in products['manifests'] if json.loads(Path(p).read_text())['app']=='cad')
 worker_source=ROOT.parent/'Aether-CAD/service/aether_cad_service/runtime';(GEN/'cad-worker').mkdir()
 for name in ['runner.pyz','native-worker.json']:shutil.copyfile(worker_source/name,GEN/'cad-worker'/name)
 worker=json.loads((GEN/'cad-worker/native-worker.json').read_text());previous_worker=json.loads(old_worker.read_text())
 def contract(m):return {k:([{ck:cv for ck,cv in c.items() if ck!='description'} for c in v] if k=='commands' else v) for k,v in m.items() if k!='sha256'}
 assert contract(worker)==contract(previous_worker)
 assert worker['sha256']==sha((GEN/'cad-worker/runner.pyz').read_bytes())
 products['manifests']=[str(GEN/'cad-worker/native-worker.json') if p==str(old_worker) else p for p in products['manifests']]
 write(GEN/'products.json',encode(products))
 new=json.loads(json.dumps(config));new['environment']['AETHER_NATIVE_PRODUCTS']=str(GEN/'products.json');new['environment']['AETHER_NATIVE_FRONTENDS']=str(GEN/'frontends.json');plist['ProgramArguments']=[str(GEN/'bin/aether-native-host'),'serve','--config',str(GEN/'installation.json')]
 for name,data in [('previous-installation.json',raw),('previous-server.plist',prior),('installation.json',encode(new)),('frontends.json',encode(front)),('server.plist',plistlib.dumps(plist))]:write(GEN/name,data)
 protected={old['config']:sha(Path(old['config']).read_bytes()),str(frontpath):sha(frontpath.read_bytes()),old['binary']:sha(Path(old['binary']).read_bytes())}
 protected[str(products_path)]=sha(products_path.read_bytes());protected[str(old_worker)]=sha(old_worker.read_bytes())
 write(GEN/'stage-report.json',encode({'approval':'Jonathan 2026-10-24; r66 only; frontend, worker and operator package limit 8 to 32 MiB','parent_generation':APPROVED_PARENT,'preserved':keep,'http_baseline':baseline,'staged_control_files':{name:sha((GEN/name).read_bytes()) for name in ['installation.json','frontends.json','products.json','server.plist']},'host_sha256':gates['host_sha256'],'worker_files':hashes(GEN/'cad-worker'),'marker':sha(raw),'plist':sha(prior),'files':hashes(GEN/'frontends'),'protected':protected,'database_identity':(Path(old['data'])/'postgres/postmaster.pid').read_text().splitlines()[:3]}));print('Restaged r66 from Map r23; guarded one-time host/worker approval recorded')
def promote():
 report=json.loads((GEN/'stage-report.json').read_text());qualification=json.loads((GEN/'map-qualification.json').read_text())
 assert qualification['host_sha256']==report['host_sha256'] and qualification['stage_report_sha256']==sha((GEN/'stage-report.json').read_bytes()) and qualification['browser']['passed'] is True
 raw=MARKER.read_bytes();old=json.loads(raw);prior=AGENT.read_bytes()
 assert sha((GEN/'bin/aether-native-host').read_bytes())==report['host_sha256']
 assert sha(raw)==report['marker'] and sha(prior)==report['plist'];assert hashes(GEN/'frontends')==report['files'];assert hashes(GEN/'cad-worker')==report['worker_files']
 for p,digest in report['protected'].items():assert sha(Path(p).read_bytes())==digest
 for name,digest in report['staged_control_files'].items():assert sha((GEN/name).read_bytes())==digest
 config=json.loads(Path(old['config']).read_text());new=json.loads((GEN/'installation.json').read_text());expected=json.loads(json.dumps(config));expected['environment']['AETHER_NATIVE_FRONTENDS']=str(GEN/'frontends.json');expected['environment']['AETHER_NATIVE_PRODUCTS']=str(GEN/'products.json');assert new==expected
 assert preserved(config)==report['preserved'],'Another installed app, worker, download or TLS file changed'
 products=json.loads(Path(config['environment']['AETHER_NATIVE_PRODUCTS']).read_text());products['manifests']=[str(GEN/'cad-worker/native-worker.json') if json.loads(Path(p).read_text())['app']=='cad' else p for p in products['manifests']];assert products==json.loads((GEN/'products.json').read_text())
 front=json.loads(Path(config['environment']['AETHER_NATIVE_FRONTENDS']).read_text())
 for app in ['cad']:front['apps'][app]=str(GEN/'frontends'/app)
 assert front==json.loads((GEN/'frontends.json').read_text())
 assert audit.sql(config,'SELECT version,checksum FROM aether_access.schema_state;').strip()==f'26|{audit.access_checksum(26)}'
 schemas=audit.sql(config,"SELECT 'identity',version FROM aether_identity.schema_state UNION ALL SELECT 'store',version FROM aether_store.schema_state UNION ALL SELECT 'settings',version FROM aether_settings.schema_state;").splitlines();assert set(schemas)=={'identity|5','store|3','settings|4'}
 domain=f'gui/{os.getuid()}';job=domain+'/com.aether.studio.native.server';origin=config['environment']['AETHER_NATIVE_PUBLIC_ORIGIN'].rstrip('/')
 def launch(*args):return subprocess.run(['launchctl',*args],capture_output=True,timeout=15)
 def start():
  for _ in range(160):
   if launch('bootstrap',domain,str(AGENT)).returncode==0:return
   time.sleep(.5)
  raise RuntimeError('Server registration failed')
 def ready():
  for _ in range(60):
   try:
    # The Studio network origin is https with its own CA once the portal switches it.
    tls=ssl.create_default_context(cafile=str(BASE/'tls/aether-ca.pem')) if origin.startswith('https:') else None
    with urllib.request.urlopen(origin+'/api/status',timeout=3,context=tls) as r:ok=json.load(r).get('ready')
    with urllib.request.urlopen(origin+'/healthz',timeout=3,context=tls) as r:ok=ok and r.status==200
    if ok:return
   except (OSError,ValueError):pass
   time.sleep(.5)
  raise RuntimeError('Native service not ready')
 ready();assert http_checks(config)==report['http_baseline'],'Live baseline changed since staging'
 assert MARKER.read_bytes()==raw and AGENT.read_bytes()==prior,'Installation changed since staging'
 assert launch('bootout',job).returncode==0
 changed=False
 try:
  shape=audit.columns(config);before=audit.snapshot(config,shape)
  settings_shape={table:cols for table,cols in shape.items() if table.startswith('aether_settings.')}
  settings_before={table:before[table] for table in settings_shape}
  atomic(AGENT,(GEN/'server.plist').read_bytes());changed=True
  assert audit.snapshot(new,shape)==before
  start();ready();assert (Path(old['data'])/'postgres/postmaster.pid').read_text().splitlines()[:3]==report['database_identity'];assert MARKER.read_bytes()==raw
  checked=http_checks(new)
  assert checked['frontends']['map']==report['http_baseline']['frontends']['map']
  assert checked['pi_downloads']==report['http_baseline']['pi_downloads']
  assert checked['network_ca_sha256']==report['http_baseline']['network_ca_sha256']
  assert qualification['browser']['passed'] is True
  assert preserved(new)==report['preserved']
  assert audit.snapshot(new,settings_shape)==settings_before,'Portal settings changed'
  assert audit.sql(new,'SELECT version,checksum FROM aether_access.schema_state;').strip()==f'26|{audit.access_checksum(26)}'
  after_schemas=audit.sql(new,"SELECT 'identity',version FROM aether_identity.schema_state UNION ALL SELECT 'store',version FROM aether_store.schema_state UNION ALL SELECT 'settings',version FROM aether_settings.schema_state;").splitlines()
  assert set(after_schemas)==set(schemas)
  ready();assert MARKER.read_bytes()==raw and AGENT.read_bytes()==(GEN/'server.plist').read_bytes(),'Concurrent promotion'
  atomic(MARKER,encode({**old,'generation':str(GEN),'binary':str(GEN/'bin/aether-native-host'),'binary_sha256':report['host_sha256'],'config':str(GEN/'installation.json')}))
  result={'promoted':True,'parent_generation':APPROVED_PARENT,'host_sha256':report['host_sha256'],'map_check':checked,'map_browser_check':qualification['browser'],'map_r23_preserved':True,'portal_settings_unchanged':True,'schemas':{'access':26,'identity':5,'store':3,'settings':4},'generation':GEN.name,'frontend_files':len(report['files']),'unchanged_tables':len(before),'schema_unchanged':True,'host_changed':True,'providers_unchanged':True,'other_workers_unchanged':True,'cad_worker_changed':True,'other_frontends_unchanged':True,'database_restarted':False,'ready':True}
  write(GEN/'deployment-report.json',encode(result));atomic(EV/'deployment-report.json',encode(result));print(json.dumps(result))
 except BaseException as error:
  if changed:
   launch('bootout',job);atomic(AGENT,prior)
   if MARKER.read_bytes()!=raw:atomic(MARKER,raw)
  start();ready()
  atomic(EV/'r66-rollback-report.json',encode({'restored':old['generation'],'ready':True,'database_rollback':False,'failure_type':type(error).__name__}))
  raise
if __name__=='__main__':
 # Serializes cooperating r66 installers; marker/config/hash guards also detect other release scripts.
 with (BASE/'cad-r66-release.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  {'stage':stage,'promote':promote}[sys.argv[1]]()
