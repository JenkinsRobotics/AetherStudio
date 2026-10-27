"""Reconcile a private database copy; the installed database is only dumped/read."""
import json, os, subprocess, tempfile
from pathlib import Path
import reconcile as r
from http_check import Check
from verify_live import verify

def run():
    os.umask(0o077)
    live=r.config(); binaries,env=r.db.pg(live)
    recovery=Path.home()/'Library/Application Support/Aether Studio Native/recovery/company-directory-20261027'
    recovery.mkdir(parents=True,exist_ok=True)
    dump=recovery/'before.sql'
    if not dump.exists():
        with dump.open('xb') as f: subprocess.run([str(binaries/'pg_dump'),'--no-owner','--no-privileges'],stdout=f,stderr=subprocess.PIPE,env=env,check=True)
    with tempfile.TemporaryDirectory(prefix='aether-company-',dir='/tmp') as d:
        root=Path(d); data=root/'postgres'
        subprocess.run([str(binaries/'initdb'),'-D',str(data),'-U','aether_rehearsal','--auth=trust','--no-locale','--encoding=UTF8'],check=True,capture_output=True)
        subprocess.run([str(binaries/'pg_ctl'),'-D',str(data),'-l',str(root/'postgres.log'),'-o',f"-k {root} -h ''",'-w','start'],check=True,capture_output=True)
        clone={'environment':{'AETHER_NATIVE_PG':f'host={root} user=aether_rehearsal dbname=postgres'}}
        try:
            _,copy_env=r.db.pg(clone)
            with dump.open('rb') as f: subprocess.run([str(binaries/'psql'),'-X','-v','ON_ERROR_STOP=1'],stdin=f,env=copy_env,check=True,capture_output=True)
            before=r.capture(clone)
            # Names are data, including SQL quote/dollar-quote delimiters.
            folder=next(row for row in before['resources'] if row['kind']=='folder')
            r.db.sql(clone,"UPDATE aether_access.resources SET folder_name="+r.quote("O'Reilly $$ $company$ \\ folder")+" WHERE id="+r.quote(folder['id']))
            quoted=r.capture(clone)
            assert r.execute(clone,quoted,False)['applied'] is False
            assert r.capture(clone)==quoted
            r.db.sql(clone,"UPDATE aether_access.resources SET folder_name="+r.quote(folder['folder_name'])+" WHERE id="+r.quote(folder['id']))
            assert r.capture(clone)==before
            native=Check(root,clone,before,live)
            native_before=native.matrix()
            (recovery/'reviewed-state.json').write_text(json.dumps(before,indent=2)+'\n')
            assert r.execute(clone,before,False)['applied'] is False
            assert r.capture(clone)==before,'Dry run changed database'
            report=r.execute(clone,before,True)
            assert len(r.capture(clone)['organizations'])==1
            assert native.matrix()==native_before, 'Native access changed'
            native.after()
            assert verify(clone,before)['verified']
            native.browser(root)
            native.close()
            try: r.execute(clone,before,True)
            except RuntimeError: pass
            else: raise AssertionError('Stale state accepted')
            report.update(quoted_folder_names_preserved=True,operator_sha256=r.operator_fingerprint(),source_fingerprint=r.fingerprint(before),rehearsal=True,native_permission_checks=len(native_before),hidden_workspace_creation_denied=True,dry_run_unchanged=True,stale_state_rejected=True,live_database_modified=False)
            (recovery/'rehearsal.json').write_text(json.dumps(report,indent=2)+'\n')
            print(json.dumps(report,indent=2))
        finally:
            if 'native' in locals() and native.process.poll() is None: native.close()
            subprocess.run([str(binaries/'pg_ctl'),'-D',str(data),'-m','fast','-w','stop'],check=True,capture_output=True)
if __name__=='__main__': run()
