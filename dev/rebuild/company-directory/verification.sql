-- Transaction-local mirror of documents/{repository,policy}.rs, checked against
-- native HTTP in the disposable rehearsal. It never creates a persisted policy.
CREATE FUNCTION pg_temp.effective_role(person text, resource text, include_trash boolean) RETURNS integer LANGUAGE plpgsql AS $$
DECLARE target aether_access.resources%ROWTYPE; node aether_access.resources%ROWTYPE; org_role text; wr integer; answer integer; candidate integer; next_id text; seen text[] := '{}'; ws_default boolean;
BEGIN
 SELECT * INTO STRICT target FROM aether_access.resources WHERE id=resource;
 SELECT role INTO org_role FROM aether_access.members WHERE tenant=target.tenant AND organization=target.organization AND user_id=person;
 IF org_role IS NULL THEN RETURN NULL; END IF;
 IF target.workspace IS NOT NULL THEN
  SELECT is_default INTO STRICT ws_default FROM aether_access.workspaces WHERE tenant=target.tenant AND id=target.workspace AND organization=target.organization;
  IF org_role='owner' THEN wr:=3;
  ELSE SELECT CASE role WHEN 'owner' THEN 3 WHEN 'editor' THEN 2 ELSE 1 END INTO wr FROM aether_access.workspace_members WHERE tenant=target.tenant AND workspace=target.workspace AND user_id=person;
   IF wr IS NULL AND ws_default AND target.workspace<>'shared' THEN wr:=1; END IF;
  END IF;
 END IF;
 answer:=wr;
 IF target.workspace='shared' AND answer=3 AND target.owner<>person THEN answer:=1; END IF;
 IF target.owner=person AND (target.workspace IS NULL OR wr IS NOT NULL) THEN
  IF target.workspace IS NULL OR target.workspace='shared' THEN answer:=3; END IF;
 END IF;
 next_id:=resource;
 WHILE next_id IS NOT NULL LOOP
  IF next_id=ANY(seen) OR cardinality(seen)>=128 THEN RETURN NULL; END IF;
  SELECT * INTO node FROM aether_access.resources WHERE tenant=target.tenant AND id=next_id;
  IF NOT FOUND OR node.organization<>target.organization OR node.workspace IS DISTINCT FROM target.workspace OR (cardinality(seen)>0 AND node.kind<>'folder') OR (node.trashed AND NOT include_trash) THEN RETURN NULL; END IF;
  seen:=array_append(seen,next_id);
  IF node.owner=person AND target.workspace IS NULL THEN answer:=3; END IF;
  SELECT CASE g.role WHEN 'owner' THEN 3 WHEN 'editor' THEN 2 ELSE 1 END INTO candidate FROM aether_access.grants g WHERE g.tenant=target.tenant AND g.resource=node.id AND g.user_id=person;
  answer:=greatest(answer,candidate);
  SELECT max(CASE l.role WHEN 'editor' THEN 2 ELSE 1 END) INTO candidate FROM aether_access.links l JOIN aether_access.link_visits v ON v.tenant=l.tenant AND v.link=l.id WHERE l.tenant=target.tenant AND l.resource=node.id AND v.user_id=person AND NOT l.revoked AND l.expires>clock_timestamp();
  answer:=greatest(answer,candidate); next_id:=node.parent;
 END LOOP;
 RETURN answer;
END $$;
CREATE FUNCTION pg_temp.resource_state(r jsonb) RETURNS jsonb LANGUAGE sql AS $$
 SELECT jsonb_build_object('id',r->'id','kind',r->'kind','app',r->'app','name',CASE WHEN r->>'kind'='folder' THEN r->>'folder_name' ELSE (SELECT v.metadata->>'name' FROM aether_store.documents d JOIN aether_store.revisions v ON v.tenant=d.tenant AND v.document_id=d.id AND v.revision=d.head_revision WHERE d.tenant=r->>'tenant' AND d.id=r->>'id') END,'owner',r->'owner','location',jsonb_build_object('organization',r->'organization','workspace',r->'workspace','parent',r->'parent'),'parent_hidden',false,'structure_revision',r->'structure_revision','document_revision',(SELECT head_revision FROM aether_store.documents WHERE tenant=r->>'tenant' AND id=r->>'id'),'trashed',r->'trashed');
$$;
