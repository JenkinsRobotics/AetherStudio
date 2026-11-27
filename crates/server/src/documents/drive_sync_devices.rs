//! Desktop sync devices as Drive actions. Identity owns the rules.
use super::{Documents, Result};
use serde_json::{Value, json};

impl Documents {
    pub async fn sync_devices(&self, token: &str, all: bool) -> Result<Value> {
        Ok(json!({"devices":self.identity.sync_devices(token, all).await?}))
    }
    pub async fn sync_device_revoke(&self, token: &str, id: &str) -> Result<Value> {
        self.identity.revoke_sync_device(token, id).await?;
        Ok(json!({"ok":true}))
    }
}
