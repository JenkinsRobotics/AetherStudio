//! Admin limits on agent commands (Jonathan, 2026-10-19): agents default to the
//! person's own permissions; admins may disable commands organization-wide or
//! per user. Read in the caller's transaction on every catalog and dispatch call.
use super::{Documents, Error, Result, commit, db};
use aether_protocol_core::CommandDescriptor;
use serde::Deserialize;
use serde_json::{Value, json};
use tokio_postgres::Transaction;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct LimitsChange {
    /// Empty for the organization-wide limits.
    #[serde(default)]
    pub user: String,
    pub disabled: Vec<String>,
}
/// `*`, an exact command id, or a family such as `drive.*`.
pub fn valid_pattern(pattern: &str) -> bool {
    let base = pattern.strip_suffix(".*").unwrap_or(pattern);
    pattern == "*"
        || (base.len() <= 128
            && !base.is_empty()
            && !base.starts_with('.')
            && !base.ends_with('.')
            && !base.contains("..")
            && base
                .bytes()
                .all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b == b'.'))
}
pub fn disabled(patterns: &[String], command: &str) -> bool {
    patterns.iter().any(|p| {
        p == "*"
            || p == command
            || p.strip_suffix(".*").is_some_and(|family| {
                command
                    .strip_prefix(family)
                    .is_some_and(|rest| rest.starts_with('.'))
            })
    })
}
impl Documents {
    /// Organization plus the user's own limits; never cached.
    pub(super) async fn agent_limits_for(
        &self,
        tx: &Transaction<'_>,
        user: &str,
    ) -> Result<Vec<String>> {
        let row = tx
            .query_one(
                "SELECT coalesce(array_agg(DISTINCT p ORDER BY p),'{}') FROM aether_access.agent_limits, unnest(disabled) p WHERE tenant=$1 AND user_id IN ('',$2)",
                &[&self.tenant(), &user],
            )
            .await
            .map_err(db)?;
        Ok(row.get(0))
    }
    pub(super) async fn require_agent_command(
        &self,
        tx: &Transaction<'_>,
        user: &str,
        command: &str,
    ) -> Result<()> {
        if disabled(&self.agent_limits_for(tx, user).await?, command) {
            return Err(aether_identity::Error::Forbidden.into());
        }
        Ok(())
    }
    /// Every command an agent could be offered on this installation.
    pub(super) fn agent_command_descriptors(&self) -> Vec<CommandDescriptor> {
        let mut all = super::automation::descriptors();
        all.extend(super::review_agents::descriptors());
        all.extend(super::live_editors::descriptors());
        if let Some(products) = &self.products {
            all.extend(products.commands().map(|p| p.descriptor.clone()));
        }
        all
    }
    pub(super) async fn agent_limits_projection(&self, tx: &Transaction<'_>) -> Result<Value> {
        let rows = tx
            .query(
                "SELECT user_id,disabled FROM aether_access.agent_limits WHERE tenant=$1 ORDER BY user_id",
                &[&self.tenant()],
            )
            .await
            .map_err(db)?;
        let mut organization = Vec::<String>::new();
        let mut users = serde_json::Map::new();
        for row in rows {
            let (user, list): (String, Vec<String>) = (row.get(0), row.get(1));
            if user.is_empty() {
                organization = list;
            } else {
                users.insert(user, json!(list));
            }
        }
        Ok(json!({
            "organization": organization,
            "users": users,
            "commands": self.agent_command_descriptors().iter().map(|d| json!({"id":d.id,"title":d.title,"writes":d.writes})).collect::<Vec<_>>(),
        }))
    }
    pub async fn set_agent_limits(&self, token: &str, change: &LimitsChange) -> Result<()> {
        let mut list = change.disabled.clone();
        list.sort();
        list.dedup();
        if list.len() > 256
            || list.len() != change.disabled.len()
            || !list.iter().all(|p| valid_pattern(p))
            || change.user.len() > 128
        {
            return Err(Error::Invalid);
        }
        let mut c = self.client().await?;
        let tx = c
            .build_transaction()
            .isolation_level(tokio_postgres::IsolationLevel::ReadCommitted)
            .start()
            .await
            .map_err(db)?;
        // Exclusive structure lock: in-flight agent commands finish under the old limits.
        let admin = self.begin(&tx, token, true).await?;
        if admin.role != aether_identity::Role::Admin {
            return Err(aether_identity::Error::Forbidden.into());
        }
        if !change.user.is_empty()
            && tx
                .query_opt(
                    "SELECT 1 FROM aether_identity.users WHERE tenant=$1 AND id=$2",
                    &[&self.tenant(), &change.user],
                )
                .await
                .map_err(db)?
                .is_none()
        {
            return Err(Error::Invalid);
        }
        if list.is_empty() {
            tx.execute(
                "DELETE FROM aether_access.agent_limits WHERE tenant=$1 AND user_id=$2",
                &[&self.tenant(), &change.user],
            )
            .await
            .map_err(db)?;
        } else {
            tx.execute(
                "INSERT INTO aether_access.agent_limits(tenant,user_id,disabled) VALUES($1,$2,$3) ON CONFLICT(tenant,user_id) DO UPDATE SET disabled=excluded.disabled,updated=clock_timestamp()",
                &[&self.tenant(), &change.user, &list],
            )
            .await
            .map_err(db)?;
        }
        let target = if change.user.is_empty() {
            "organization"
        } else {
            &change.user
        };
        self.audit(&tx, &admin, "agent_limits_changed", target)
            .await?;
        commit(tx).await
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn patterns_match_exact_family_and_all() {
        let p = |v: &[&str]| v.iter().map(|s| s.to_string()).collect::<Vec<_>>();
        assert!(disabled(&p(&["drive.recycle"]), "drive.recycle"));
        assert!(!disabled(&p(&["drive.recycle"]), "drive.move"));
        assert!(disabled(&p(&["drive.*"]), "drive.move"));
        assert!(!disabled(&p(&["drive.*"]), "drivex.move"));
        assert!(!disabled(&p(&["drive.*"]), "drive"));
        assert!(disabled(
            &p(&["document.revision.*"]),
            "document.revision.read"
        ));
        assert!(disabled(&p(&["*"]), "editor.invoke"));
        assert!(!disabled(&[], "drive.move"));
        for good in ["*", "drive.*", "drive.recycle", "document.revision.read"] {
            assert!(valid_pattern(good), "{good}");
        }
        for bad in [
            "",
            ".*",
            "drive.",
            "Drive.move",
            "drive..move",
            "drive.**",
            "a*",
            "drive_move",
        ] {
            assert!(!valid_pattern(bad), "{bad}");
        }
    }
}
