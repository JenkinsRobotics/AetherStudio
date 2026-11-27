//! Player check-ins and the owner's remote command queue. The player runs the
//! commands; Studio only validates, queues, delivers and records results.
use super::*;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct CommandResult {
    pub id: String,
    pub ok: bool,
    #[serde(default)]
    pub detail: String,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct DeviceReport {
    pub status: Value,
    #[serde(default)]
    pub results: Vec<CommandResult>,
}
const PENDING_LIMIT: i64 = 20;
const KEPT: i64 = 50;

/// The README's command table; anything else is rejected before it is queued.
fn valid(kind: &str, args: &Value) -> bool {
    let Some(map) = args.as_object() else {
        return false;
    };
    let only = |keys: &[&str]| map.keys().all(|k| keys.contains(&k.as_str()));
    let text = |key: &str| map.get(key).and_then(Value::as_str);
    let int = |key: &str, high: i64| {
        map.get(key)
            .and_then(Value::as_i64)
            .is_some_and(|n| (1..=high).contains(&n))
    };
    match kind {
        "sync" | "update" | "restart" | "reboot" | "reload" => map.is_empty(),
        "identify" => only(&["seconds"]) && int("seconds", 120),
        "logs" => only(&["lines"]) && int("lines", 200),
        "set_server" => {
            only(&["url"])
                && text("url").is_some_and(|u| {
                    u.len() <= 2048
                        && (u.starts_with("https://") || u.starts_with("http://"))
                        && !u.chars().any(|c| c.is_control() || c.is_whitespace())
                })
        }
        "set_permissions" => {
            !map.is_empty()
                && only(&["keep_display_awake", "play_audio", "allow_updates"])
                && map.values().all(Value::is_boolean)
        }
        "add_wifi" => {
            only(&["ssid", "password"])
                && text("ssid").is_some_and(|s| (1..=32).contains(&s.len()))
                && map.get("password").is_none_or(|p| {
                    p.as_str()
                        .is_some_and(|p| p.is_empty() || (8..=63).contains(&p.chars().count()))
                })
        }
        _ => false,
    }
}
fn clip(detail: &str) -> &str {
    let mut end = detail.len().min(8000);
    while !detail.is_char_boundary(end) {
        end -= 1;
    }
    &detail[..end]
}
impl Documents {
    /// Pending commands older than a day are closed, never delivered late.
    async fn map_expire_commands(&self, tx: &Transaction<'_>, id: Option<&str>) -> Result<()> {
        tx.execute("UPDATE aether_access.map_device_commands SET state='done',ok=false,detail='expired',args='{}' WHERE tenant=$1 AND ($2::text IS NULL OR device_id=$2) AND state='pending' AND created<clock_timestamp()-interval '24 hours'", &[&self.tenant(), &id]).await.map_err(db)?;
        Ok(())
    }
    pub(super) async fn map_queue_command(
        &self,
        tx: &Transaction<'_>,
        id: &str,
        kind: &str,
        args: &Value,
    ) -> Result<Value> {
        if !valid(kind, args) {
            return Err(Error::Invalid);
        }
        self.map_expire_commands(tx, Some(id)).await?;
        let pending: i64 = tx.query_one("SELECT count(*) FROM aether_access.map_device_commands WHERE tenant=$1 AND device_id=$2 AND state='pending'", &[&self.tenant(), &id]).await.map_err(db)?.get(0);
        if pending >= PENDING_LIMIT {
            return Err(aether_identity::Error::Throttled.into());
        }
        let command = credential()?[11..27].to_owned();
        tx.execute("INSERT INTO aether_access.map_device_commands(tenant,device_id,id,type,args) VALUES($1,$2,$3,$4,$5)", &[&self.tenant(), &id, &command, &kind, args]).await.map_err(db)?;
        tx.execute("DELETE FROM aether_access.map_device_commands WHERE tenant=$1 AND device_id=$2 AND state='done' AND id NOT IN (SELECT id FROM aether_access.map_device_commands WHERE tenant=$1 AND device_id=$2 ORDER BY created DESC LIMIT $3)", &[&self.tenant(), &id, &KEPT]).await.map_err(db)?;
        Ok(json!({"id":command}))
    }
    /// The owner's view of each device: latest check-in and newest ten commands.
    pub(super) async fn map_remote_view(
        &self,
        tx: &Transaction<'_>,
        id: &str,
    ) -> Result<(Value, Value)> {
        self.map_expire_commands(tx, Some(id)).await?;
        let row = tx.query_one("SELECT CASE WHEN d.status IS NULL THEN NULL ELSE d.status||jsonb_build_object('received',extract(epoch from d.status_at)::float8) END, (SELECT coalesce(jsonb_agg(jsonb_build_object('id',c.id,'type',c.type,'state',c.state,'ok',c.ok,'detail',c.detail,'created',extract(epoch from c.created)::float8) ORDER BY c.created DESC,c.id),'[]') FROM (SELECT * FROM aether_access.map_device_commands c WHERE c.tenant=d.tenant AND c.device_id=d.id ORDER BY created DESC,id LIMIT 10) c) FROM aether_access.map_devices d WHERE d.tenant=$1 AND d.id=$2", &[&self.tenant(), &id]).await.map_err(db)?;
        Ok((
            row.get::<_, Option<Value>>(0).unwrap_or(Value::Null),
            row.get(1),
        ))
    }
    pub async fn map_device_report(&self, token: &str, input: &DeviceReport) -> Result<Value> {
        if !input.status.is_object()
            || input.results.len() > 32
            || input.results.iter().any(|r| !id_valid(&r.id))
        {
            return Err(Error::Invalid);
        }
        let hash = digest(token);
        let mut c = self.client().await?;
        let tx = c
            .build_transaction()
            .isolation_level(tokio_postgres::IsolationLevel::ReadCommitted)
            .start()
            .await
            .map_err(db)?;
        tx.batch_execute("SET LOCAL statement_timeout='5s'; SET LOCAL lock_timeout='3s'")
            .await
            .map_err(db)?;
        let owner:String=tx.query_opt("SELECT owner FROM aether_access.map_devices WHERE tenant=$1 AND token_hash=$2 AND owner IS NOT NULL", &[&self.tenant(), &hash]).await.map_err(db)?.ok_or(aether_identity::Error::Unauthorized)?.get(0);
        let user = self
            .identity
            .authorize_service_account_in(&tx, &owner)
            .await?;
        self.map_registry(&tx).await?;
        self.app(&tx, &user, "map").await?;
        let id:String=tx.query_opt("UPDATE aether_access.map_devices SET status=$4,status_at=clock_timestamp(),seen=clock_timestamp() WHERE tenant=$1 AND token_hash=$2 AND owner=$3 RETURNING id", &[&self.tenant(), &hash, &owner, &input.status]).await.map_err(db)?.ok_or(aether_identity::Error::Unauthorized)?.get(0);
        for result in &input.results {
            // Arguments (a Wi-Fi password, say) are kept only until the result arrives.
            tx.execute("UPDATE aether_access.map_device_commands SET state='done',ok=$4,detail=$5,args='{}' WHERE tenant=$1 AND device_id=$2 AND id=$3 AND state='pending'", &[&self.tenant(), &id, &result.id, &result.ok, &clip(&result.detail)]).await.map_err(db)?;
        }
        self.map_expire_commands(&tx, Some(&id)).await?;
        let rows = tx.query("SELECT id,type,args FROM aether_access.map_device_commands WHERE tenant=$1 AND device_id=$2 AND state='pending' ORDER BY created,id", &[&self.tenant(), &id]).await.map_err(db)?;
        let commands: Vec<Value> = rows
            .iter()
            .map(|r| json!({"id":r.get::<_,String>(0),"type":r.get::<_,String>(1),"args":r.get::<_,Value>(2)}))
            .collect();
        commit(tx).await?;
        Ok(json!({"commands":commands}))
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn command_table() {
        for (kind, args) in [
            ("sync", json!({})),
            ("identify", json!({"seconds":120})),
            ("logs", json!({"lines":1})),
            (
                "set_server",
                json!({"url":"https://aetherstudio.local:8780"}),
            ),
            ("set_permissions", json!({"play_audio":false})),
            ("add_wifi", json!({"ssid":"Shop","password":"12345678"})),
            ("add_wifi", json!({"ssid":"Open"})),
        ] {
            assert!(valid(kind, &args), "{kind} {args}");
        }
        for (kind, args) in [
            ("format", json!({})),
            ("sync", json!({"now":true})),
            ("sync", json!([])),
            ("identify", json!({"seconds":121})),
            ("identify", json!({"seconds":"5"})),
            ("logs", json!({"lines":0})),
            ("set_server", json!({"url":"file:///etc/passwd"})),
            ("set_server", json!({"url":"https://a b"})),
            ("set_permissions", json!({})),
            ("set_permissions", json!({"root":true})),
            ("add_wifi", json!({"ssid":"","password":"12345678"})),
            ("add_wifi", json!({"ssid":"Shop","password":"short"})),
        ] {
            assert!(!valid(kind, &args), "{kind} {args}");
        }
        assert_eq!(clip(&"é".repeat(5000)).len(), 8000);
    }
}
