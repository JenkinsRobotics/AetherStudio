-- Admin limits on agent commands. user_id '' is the organization-wide row;
-- otherwise one user's extra limits. Patterns: exact id, "family.*" or "*".
CREATE TABLE aether_access.agent_limits (
    tenant text NOT NULL, user_id text NOT NULL, disabled text[] NOT NULL,
    updated timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY(tenant,user_id), CHECK(cardinality(disabled) BETWEEN 1 AND 256)
);
