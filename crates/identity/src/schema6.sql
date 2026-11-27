-- Desktop sync devices: a signed-in user's own refreshing credential, not an agent.
-- Only sha256 hashes of the access and refresh tokens are stored.
CREATE TABLE aether_identity.sync_devices (
 tenant text NOT NULL, id text NOT NULL, user_id text NOT NULL,
 client_id text NOT NULL, name text NOT NULL,
 access_hash text, access_expires timestamptz,
 refresh_hash text, refresh_expires timestamptz,
 -- The refresh token rotated out last; good once more for 60 s if its response was lost.
 prev_refresh_hash text, prev_refresh_until timestamptz,
 created timestamptz NOT NULL DEFAULT clock_timestamp(),
 last_seen timestamptz,
 revoked boolean NOT NULL DEFAULT false,
 PRIMARY KEY(tenant,id), UNIQUE(tenant,access_hash), UNIQUE(tenant,refresh_hash), UNIQUE(tenant,prev_refresh_hash),
 FOREIGN KEY(tenant,user_id) REFERENCES aether_identity.users(tenant,id) ON DELETE CASCADE
);
CREATE INDEX sync_devices_user ON aether_identity.sync_devices(tenant,user_id) WHERE NOT revoked;
ALTER TABLE aether_identity.oauth_requests ADD COLUMN device_id TEXT;
