"""Read-only PostgreSQL verification. Contains no migration or restore operations."""
from pathlib import Path
import hashlib, os, plistlib, shlex, subprocess
ROOT = Path.cwd()
def digest(data):
 return hashlib.sha256(data).hexdigest()
def run(args,env=None,stdin=None,timeout=60):
 r=subprocess.run(list(map(str,args)),env=env,input=stdin,text=True,capture_output=True,timeout=timeout)
 if r.returncode:raise RuntimeError('Operator command failed: '+str(args[:2])+' '+r.stderr[-180:])
 return r.stdout
def pg(config):
 spec=plistlib.loads((Path.home()/'Library/LaunchAgents/com.aether.studio.native.database.plist').read_bytes());bin=Path(spec['ProgramArguments'][0]).parent
 values=dict(x.split('=',1) for x in shlex.split(config['environment']['AETHER_NATIVE_PG']));env={'LANG':'C','LC_ALL':'C','PATH':os.environ['PATH']}
 for key,name in [('host','PGHOST'),('port','PGPORT'),('user','PGUSER'),('dbname','PGDATABASE'),('password','PGPASSWORD')]:
  if key in values:env[name]=values[key]
 return bin,env
def sql(config,query):
 bin,env=pg(config);return run([bin/'psql','-X','-At','-v','ON_ERROR_STOP=1'],env,query)
def access_checksum(version):
 root=ROOT/'crates/server/src/documents';return digest((root/'schema.sql').read_bytes()+b''.join(p.read_bytes() for p in sorted(root.glob('[0-9][0-9][0-9]-*.sql')) if int(p.name[:3])<=version))
def columns(config):
 tables=sql(config,"SELECT schemaname||'.'||tablename FROM pg_tables WHERE schemaname IN ('aether_identity','aether_access','aether_store','aether_settings') AND tablename!='schema_state' ORDER BY 1;").splitlines()
 return {table:sql(config,f"SELECT column_name FROM information_schema.columns WHERE table_schema='{table.split('.')[0]}' AND table_name='{table.split('.')[1]}' ORDER BY ordinal_position;").splitlines() for table in tables}
def snapshot(config,shape):
 result={}
 for table,cols in shape.items():
  selected=','.join('"'+name+'"' for name in cols)
  result[table]=sql(config,f"SELECT count(*),md5(coalesce(string_agg(h,'' ORDER BY h),'')) FROM (SELECT md5(row_to_json(t)::text) h FROM (SELECT {selected} FROM {table}) t) q;").strip()
 return result
