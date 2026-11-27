-- Optional storage quota per organization, in bytes. NULL = unlimited.
ALTER TABLE aether_access.organizations
    ADD COLUMN storage_quota_bytes bigint CHECK (storage_quota_bytes IS NULL OR storage_quota_bytes >= 0);
