-- Latest player check-in and the owner's remote command queue (Map remote management).
ALTER TABLE aether_access.map_devices ADD COLUMN status jsonb, ADD COLUMN status_at timestamptz;
CREATE TABLE aether_access.map_device_commands (
 tenant text NOT NULL, device_id text NOT NULL, id text NOT NULL,
 type text NOT NULL, args jsonb NOT NULL DEFAULT '{}',
 state text NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','done')),
 ok boolean, detail text CHECK(octet_length(detail)<=8192),
 created timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant,device_id,id),
 FOREIGN KEY(tenant,device_id) REFERENCES aether_access.map_devices(tenant,id) ON DELETE CASCADE
);
