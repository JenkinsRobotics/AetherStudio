-- Drive sync change log. One row per resource holds the latest seq; seq comes
-- from a per-tenant counter whose row lock is held until commit, so seqs are
-- assigned in commit order exactly like aether_store.event_cursors and a
-- reader that has seen seq N never misses a lower seq committed later.
CREATE TABLE aether_access.drive_change_cursors(tenant text PRIMARY KEY, last bigint NOT NULL);
CREATE TABLE aether_access.drive_changes(
    tenant text NOT NULL, resource text NOT NULL, seq bigint NOT NULL,
    PRIMARY KEY(tenant,resource)
);
CREATE INDEX drive_changes_seq ON aether_access.drive_changes(tenant,seq);
-- user_id '*' means every user's access view changed.
CREATE TABLE aether_access.drive_access_resets(
    tenant text NOT NULL, user_id text NOT NULL, seq bigint NOT NULL,
    PRIMARY KEY(tenant,user_id)
);
CREATE TABLE aether_access.drive_sync_items(
    tenant text NOT NULL, device text NOT NULL, resource text NOT NULL, seen bigint NOT NULL,
    PRIMARY KEY(tenant,device,resource)
);
-- Resync scan position, kept on the server so no cursor ever carries a resource id.
-- prev_after lets a client retry the page whose response it lost.
CREATE TABLE aether_access.drive_sync_positions(
    tenant text NOT NULL, device text NOT NULL, at bigint NOT NULL, page bigint NOT NULL,
    after text NOT NULL, prev_after text NOT NULL,
    PRIMARY KEY(tenant,device)
);
CREATE FUNCTION aether_access.drive_next_seq(t text) RETURNS bigint LANGUAGE plpgsql AS $$
DECLARE n bigint;
BEGIN
    INSERT INTO aether_access.drive_change_cursors(tenant,last) VALUES(t,1)
    ON CONFLICT(tenant) DO UPDATE SET last=drive_change_cursors.last+1 RETURNING last INTO n;
    -- Delivered only after commit; same key as aether_store::hosted::revision_signal_key(t,"*drive").
    PERFORM pg_notify('aether_revision_v1',
        encode(sha256(convert_to(octet_length(t)::text||':'||t||'*drive','UTF8')),'hex'));
    RETURN n;
END $$;
CREATE FUNCTION aether_access.drive_log(t text, r text) RETURNS void LANGUAGE sql AS $$
    INSERT INTO aether_access.drive_changes(tenant,resource,seq) VALUES(t,r,aether_access.drive_next_seq(t))
    ON CONFLICT(tenant,resource) DO UPDATE SET seq=EXCLUDED.seq
$$;
CREATE FUNCTION aether_access.drive_reset(t text, u text) RETURNS void LANGUAGE sql AS $$
    INSERT INTO aether_access.drive_access_resets(tenant,user_id,seq) VALUES(t,u,aether_access.drive_next_seq(t))
    ON CONFLICT(tenant,user_id) DO UPDATE SET seq=EXCLUDED.seq
$$;
-- Main head moved (a branch save only moves aether_store.branches).
CREATE FUNCTION aether_access.drive_trg_document() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM aether_access.drive_log(NEW.tenant,NEW.id);
    RETURN NULL;
END $$;
CREATE TRIGGER drive_log_insert AFTER INSERT ON aether_store.documents
    FOR EACH ROW EXECUTE FUNCTION aether_access.drive_trg_document();
CREATE TRIGGER drive_log_head AFTER UPDATE OF head_revision ON aether_store.documents
    FOR EACH ROW WHEN (OLD.head_revision IS DISTINCT FROM NEW.head_revision)
    EXECUTE FUNCTION aether_access.drive_trg_document();
CREATE FUNCTION aether_access.drive_trg_resource() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP='DELETE' THEN
        PERFORM aether_access.drive_log(OLD.tenant,OLD.id);
    ELSE
        PERFORM aether_access.drive_log(NEW.tenant,NEW.id);
    END IF;
    RETURN NULL;
END $$;
CREATE TRIGGER drive_log_resource AFTER INSERT OR UPDATE OR DELETE ON aether_access.resources
    FOR EACH ROW EXECUTE FUNCTION aether_access.drive_trg_resource();
-- A folder that is trashed, restored or moved changes visibility of everything
-- below it without touching those rows.
CREATE FUNCTION aether_access.drive_trg_subtree() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE r text;
BEGIN
    FOR r IN
        WITH RECURSIVE d(id,depth) AS (
            SELECT c.id,1 FROM aether_access.resources c WHERE c.tenant=NEW.tenant AND c.parent=NEW.id
            UNION ALL
            SELECT c.id,d.depth+1 FROM aether_access.resources c
            JOIN d ON c.tenant=NEW.tenant AND c.parent=d.id WHERE d.depth<128
        )
        SELECT id FROM d ORDER BY depth,id
    LOOP
        PERFORM aether_access.drive_log(NEW.tenant,r);
    END LOOP;
    RETURN NULL;
END $$;
CREATE TRIGGER drive_log_subtree AFTER UPDATE ON aether_access.resources
    FOR EACH ROW WHEN (OLD.kind='folder' AND (
        OLD.parent IS DISTINCT FROM NEW.parent OR OLD.organization IS DISTINCT FROM NEW.organization
        OR OLD.workspace IS DISTINCT FROM NEW.workspace OR OLD.trashed IS DISTINCT FROM NEW.trashed))
    EXECUTE FUNCTION aether_access.drive_trg_subtree();
CREATE FUNCTION aether_access.drive_trg_user() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP<>'INSERT' THEN
        PERFORM aether_access.drive_reset(OLD.tenant,OLD.user_id);
    END IF;
    IF TG_OP='INSERT' OR (TG_OP='UPDATE' AND NEW.user_id IS DISTINCT FROM OLD.user_id) THEN
        PERFORM aether_access.drive_reset(NEW.tenant,NEW.user_id);
    END IF;
    RETURN NULL;
END $$;
-- Organization and workspace names are folder names on disk; these tables
-- affect everyone, so the statement triggers read the tenants from transition tables.
CREATE FUNCTION aether_access.drive_trg_all_new() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE t text;
BEGIN
    FOR t IN SELECT DISTINCT tenant FROM new_rows LOOP
        PERFORM aether_access.drive_reset(t,'*');
    END LOOP;
    RETURN NULL;
END $$;
CREATE FUNCTION aether_access.drive_trg_all_old() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE t text;
BEGIN
    FOR t IN SELECT DISTINCT tenant FROM old_rows LOOP
        PERFORM aether_access.drive_reset(t,'*');
    END LOOP;
    RETURN NULL;
END $$;
DO $$
DECLARE t text;
BEGIN
    FOREACH t IN ARRAY ARRAY['grants','link_visits','members','workspace_members','team_members'] LOOP
        EXECUTE format('CREATE TRIGGER drive_reset_user AFTER INSERT OR UPDATE OR DELETE ON aether_access.%I FOR EACH ROW EXECUTE FUNCTION aether_access.drive_trg_user()',t);
    END LOOP;
    FOREACH t IN ARRAY ARRAY['links','teams','team_apps','applications','workspaces','organizations'] LOOP
        EXECUTE format('CREATE TRIGGER drive_reset_insert AFTER INSERT ON aether_access.%I REFERENCING NEW TABLE AS new_rows FOR EACH STATEMENT EXECUTE FUNCTION aether_access.drive_trg_all_new()',t);
        EXECUTE format('CREATE TRIGGER drive_reset_update AFTER UPDATE ON aether_access.%I REFERENCING NEW TABLE AS new_rows FOR EACH STATEMENT EXECUTE FUNCTION aether_access.drive_trg_all_new()',t);
        EXECUTE format('CREATE TRIGGER drive_reset_delete AFTER DELETE ON aether_access.%I REFERENCING OLD TABLE AS old_rows FOR EACH STATEMENT EXECUTE FUNCTION aether_access.drive_trg_all_old()',t);
    END LOOP;
END $$;
