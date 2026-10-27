"""Read-only validation after the guarded operator transaction."""
import json
from pathlib import Path
import reconcile as r

def verify(config=None, before=None):
    base=Path.home()/'Library/Application Support/Aether Studio Native'
    if before is None: before=json.loads((base/'recovery/company-directory-20261027/reviewed-state.json').read_text())
    if config is None: config=r.config()
    after=r.capture(config)
    assert len(after['organizations'])==1 and after['organizations'][0]['id']=='default'
    assert len(after['workspaces'])==5
    expected={row['id']:dict(row,organization='default',structure_revision=row['structure_revision']+(row['organization']=='development-default')) for row in before['resources']}
    assert {row['id']:row for row in after['resources']}==expected
    for key in ['grants','links','link_visits','users','store']:assert after[key]==before[key],key
    assert {row['id']:row for row in after['legacy_drive_events']}=={row['id']:dict(row,organization='default') for row in before['legacy_drive_events']}
    dev=next(u['id'] for u in after['users'] if u['username']=='devadmin')
    assert [row['role'] for row in after['members'] if row['user_id']==dev]==['member']
    imported={row['id'] for row in before['workspaces'] if row['organization']=='development-default'}
    assert {(row['workspace'],row['role']) for row in after['workspace_members'] if row['user_id']==dev}=={(w,'owner') for w in imported}
    workspaces={w['id']:w for w in after['workspaces']}
    assert workspaces['shared']['name']=='Company files' and workspaces['shared']['is_default']
    assert workspaces['development-shared']['name']=='Imported shared files' and not workspaces['development-shared']['is_default']
    event_count=int(r.db.sql(config,"SELECT count(*) FROM aether_access.resource_events WHERE operation_id="+r.quote(r.OP)).strip())
    assert event_count==sum(row['organization']=='development-default' for row in before['resources'])
    source=r.db.sql(config,"SELECT request->>'source_fingerprint' FROM aether_access.resource_receipts WHERE operation_id="+r.quote(r.OP)).strip()
    assert source==r.fingerprint(before)
    return {'verified':True,'companies':1,'workspaces':[w['name'] for w in after['workspaces']],
            'documents':sum(row['kind']=='document' for row in after['resources']),
            'folders':sum(row['kind']=='folder' for row in after['resources']),
            'ids_hierarchy_and_revision_content_preserved':True,'dev_admin_access_preserved':True,
            'sharing_preserved':True,'journal_preserved':True,'location_events':event_count}
if __name__=='__main__':print(json.dumps(verify(),indent=2))
