"""Guarded, access-preserving reconciliation of the reviewed legacy company pair.

Uses psql via stdin (never connection secrets in arguments). Capture and rehearsal
are read-only against the installation. Apply requires the captured exact state.
"""
import argparse, hashlib, json, os, sys, ssl, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'dev/rebuild/cad-r66'))
import database_checks as db
PAIR = ('default', 'development-default')
OP = 'company-directory-reconciliation-20261027'
TABLES = ['organizations','members','workspaces','workspace_members','resources','grants','links','link_visits','legacy_drive_events']

def quote(s): return "'" + str(s).replace("'", "''") + "'"
def state_sql():
    parts = [f"'{t}',(SELECT coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb) FROM aether_access.{t} x)" for t in TABLES]
    parts += ["'users',(SELECT jsonb_agg(jsonb_build_object('tenant',tenant,'id',id,'username',username,'active',active,'role',role) ORDER BY id) FROM aether_identity.users)", "'store',(SELECT jsonb_build_object('documents',count(*),'fingerprint',md5(coalesce(string_agg(to_jsonb(x)::text,'' ORDER BY tenant,document_id,revision),''))) FROM aether_store.revisions x)"]
    return 'jsonb_build_object(' + ','.join(parts) + ')'
def capture(config): return json.loads(db.sql(config, 'BEGIN READ ONLY; SELECT '+state_sql()+'; ROLLBACK;').splitlines()[1])
def config():
    marker = json.loads((Path.home()/'Library/Application Support/Aether Studio Native/current-installation.json').read_text())
    return json.loads(Path(marker['config']).read_text())
def fingerprint(state): return hashlib.sha256(json.dumps(state,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def operator_fingerprint():
    return hashlib.sha256(Path(__file__).read_bytes()+Path(__file__).with_name("verification.sql").read_bytes()).hexdigest()

def program(state, commit=False):
    orgs=state['organizations']; assert {(o['id'],o['name']) for o in orgs} == {(i,'Jenkins Robotics') for i in PAIR}
    tenants={o['tenant'] for o in orgs}; assert len(tenants)==1; tenant=next(iter(tenants)); t=quote(tenant)
    users={u['username']:u for u in state['users']}; assert set(users)=={'jonjenkins31','devadmin'} and all(u['active'] for u in users.values())
    jon=quote(users['jonjenkins31']['id']); dev=quote(users['devadmin']['id'])
    expected=quote(json.dumps(state,separators=(',',':')))
    block='$company_reconcile_'+fingerprint(state)[:32]+'$'
    assert block not in expected
    guards=(Path(__file__).with_name('verification.sql')).read_text()
    provenance=quote(json.dumps({k:state[k] for k in ['organizations','members','workspaces','workspace_members']},separators=(',',':')))
    journal=quote(json.dumps([{'id':e['id'],'organization':e['organization']} for e in state['legacy_drive_events']],separators=(',',':')))
    return f"""BEGIN;
SET LOCAL standard_conforming_strings=on;
SET LOCAL lock_timeout='10s'; SET LOCAL statement_timeout='60s';
SELECT pg_advisory_xact_lock(hashtextextended({t},1095062604));
LOCK TABLE aether_access.organizations,aether_access.members,aether_access.workspaces,aether_access.workspace_members,aether_access.resources,aether_access.grants,aether_access.links,aether_access.link_visits,aether_access.legacy_drive_events IN SHARE ROW EXCLUSIVE MODE;
DO {block} BEGIN IF {state_sql()} <> {expected}::jsonb THEN RAISE EXCEPTION 'Directory/content/access changed since capture'; END IF; END {block};
{guards}
CREATE TEMP TABLE before_roles AS SELECT u.id AS person,r.id AS resource,pg_temp.effective_role(u.id,r.id,false) AS normal,pg_temp.effective_role(u.id,r.id,true) AS recycled FROM aether_identity.users u CROSS JOIN aether_access.resources r WHERE u.tenant={t} AND r.tenant={t};
CREATE TEMP TABLE before_resources AS SELECT * FROM aether_access.resources;
CREATE TEMP TABLE before_store AS SELECT {state_sql()}->'store' AS value;
CREATE TEMP TABLE before_events AS SELECT * FROM aether_access.legacy_drive_events;
CREATE TEMP TABLE moved AS SELECT w.id FROM aether_access.workspaces w WHERE organization='development-default';
-- Explicit imported-workspace ownership replaces inherited company ownership.
INSERT INTO aether_access.members(tenant,organization,user_id,role) VALUES({t},'default',{dev},'member');
INSERT INTO aether_access.workspace_members(tenant,workspace,user_id,role) SELECT {t},id,{dev},'owner' FROM moved ON CONFLICT(tenant,workspace,user_id) DO UPDATE SET role='owner';
UPDATE aether_access.workspaces SET is_default=false,name='Imported shared files' WHERE tenant={t} AND id='development-shared';
UPDATE aether_access.workspaces SET name='Company files' WHERE tenant={t} AND id='shared';
-- Bridge only inside this transaction to satisfy the immediate composite FK.
-- Stable workspace/resource IDs are restored before any observer can see changes.
INSERT INTO aether_access.workspaces(tenant,id,organization,is_default,name) VALUES({t},'company-reconcile-bridge','default',false,'Transaction bridge');
UPDATE aether_access.resources SET organization='default',workspace=CASE WHEN workspace IS NULL THEN NULL ELSE 'company-reconcile-bridge' END WHERE tenant={t} AND organization='development-default';
UPDATE aether_access.workspaces SET organization='default' WHERE tenant={t} AND id IN(SELECT id FROM moved);
UPDATE aether_access.resources r SET workspace=b.workspace,structure_revision=b.structure_revision+1 FROM before_resources b WHERE r.tenant=b.tenant AND r.id=b.id AND b.organization='development-default';
DELETE FROM aether_access.workspaces WHERE tenant={t} AND id='company-reconcile-bridge';
-- Retain journal identity, author, timestamp and detail. The receipt below saves
-- original organization references so historical import provenance is explicit.
UPDATE aether_access.legacy_drive_events SET organization='default' WHERE tenant={t} AND organization='development-default';
DELETE FROM aether_access.members WHERE tenant={t} AND organization='development-default';
DELETE FROM aether_access.organizations WHERE tenant={t} AND id='development-default';
INSERT INTO aether_access.resource_events(tenant,resource,revision,actor,operation_id,before_state,after_state)
SELECT r.tenant,r.id,r.structure_revision,{jon},'{OP}',pg_temp.resource_state(to_jsonb(b)),pg_temp.resource_state(to_jsonb(r)) FROM aether_access.resources r JOIN before_resources b USING(tenant,id) WHERE b.organization='development-default';
INSERT INTO aether_access.resource_receipts(tenant,actor,operation_id,request,receipt) VALUES({t},{jon},'{OP}',jsonb_build_object('action','operator_company_reconciliation','access','preserve_existing','source','development-default','target','default','source_fingerprint','{fingerprint(state)}'),jsonb_build_object('applied',true,'before_directory',{provenance}::jsonb,'original_journal_organizations',{journal}::jsonb,'workspace_ids_preserved',true,'document_bytes_unchanged',true));
INSERT INTO aether_access.audit(tenant,actor,action,target) VALUES({t},{jon},'company_directory_reconciled','development-default->default');
DO {block} BEGIN
 IF EXISTS(SELECT 1 FROM before_roles WHERE normal IS DISTINCT FROM pg_temp.effective_role(person,resource,false) OR recycled IS DISTINCT FROM pg_temp.effective_role(person,resource,true)) THEN RAISE EXCEPTION 'Effective file permissions changed'; END IF;
 IF (SELECT value FROM before_store) IS DISTINCT FROM ({state_sql()}->'store') THEN RAISE EXCEPTION 'Document revision bytes/identities changed'; END IF;
 IF EXISTS(SELECT 1 FROM before_resources b FULL JOIN aether_access.resources r USING(tenant,id) WHERE b.id IS NULL OR r.id IS NULL OR (to_jsonb(b)-'organization'-'structure_revision') IS DISTINCT FROM (to_jsonb(r)-'organization'-'structure_revision') OR r.organization<>'default' OR r.structure_revision<>b.structure_revision+CASE WHEN b.organization='development-default' THEN 1 ELSE 0 END) THEN RAISE EXCEPTION 'File identities, metadata or hierarchy changed'; END IF;
 IF EXISTS(SELECT 1 FROM before_events b FULL JOIN aether_access.legacy_drive_events e USING(tenant,id) WHERE b.id IS NULL OR e.id IS NULL OR (to_jsonb(b)-'organization') IS DISTINCT FROM (to_jsonb(e)-'organization')) THEN RAISE EXCEPTION 'Historical journal changed'; END IF;
 IF (SELECT count(*) FROM aether_access.organizations)<>1 OR EXISTS(SELECT 1 FROM aether_access.members WHERE user_id={dev} AND role<>'member') OR EXISTS(SELECT 1 FROM aether_access.workspace_members WHERE user_id={dev} AND workspace='shared') THEN RAISE EXCEPTION 'Company ownership boundary changed'; END IF;
END {block};
SELECT json_build_object('applied',{str(commit).lower()},'permissions_checked',(SELECT count(*) FROM before_roles),'resources',(SELECT count(*) FROM before_resources),'content_unchanged',true,'organization_count',(SELECT count(*) FROM aether_access.organizations),'workspace_count',(SELECT count(*) FROM aether_access.workspaces));
{'COMMIT' if commit else 'ROLLBACK'};
"""
def execute(config,state,commit):
    output=db.sql(config,program(state,commit))
    return json.loads(next(line for line in output.splitlines() if line.startswith('{"applied"')))

if __name__=='__main__':
    os.umask(0o077)
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['capture','check','apply']);p.add_argument('--state',type=Path,required=True);a=p.parse_args();c=config()
    if a.mode=='capture':
        assert not a.state.exists();s=capture(c);a.state.parent.mkdir(parents=True,exist_ok=True);a.state.write_text(json.dumps(s,indent=2)+'\n');print(json.dumps({'captured':True,'fingerprint':fingerprint(s),'resources':len(s['resources'])}))
    else:
        state=json.loads(a.state.read_text())
        if a.mode=='apply':
            base=Path.home()/'Library/Application Support/Aether Studio Native'
            rehearsal=json.loads((base/'recovery/company-directory-20261027/rehearsal.json').read_text())
            assert rehearsal['operator_sha256']==operator_fingerprint() and rehearsal['source_fingerprint']==fingerprint(state), 'Rehearse this exact operator and state first'
            marker=json.loads((base/'current-installation.json').read_text())
            gate=json.loads((ROOT/'.verification/company-directory-2026-10-27/qualification.json').read_text())
            assert marker['binary_sha256']==gate['binary_sha256'], 'Install the qualified workspace permission guard first'
            env=c['environment'];tls=ssl.create_default_context(cafile=str(Path(env['AETHER_NATIVE_TLS_ROOT'])/'aether-ca.pem'))
            with urllib.request.urlopen(env['AETHER_NATIVE_PUBLIC_ORIGIN'].rstrip('/')+'/api/status',context=tls,timeout=5) as response:
                assert json.load(response)['ready'], 'Updated host is not ready'
        print(json.dumps(execute(c,state,a.mode=='apply')))

