//! Review tools reuse collaboration transactions; agents receive no alternate ACL.
use super::{
    Documents, Error, Result,
    automation::{APPS, Delegation, Run, random_id},
    collaboration,
};
use aether_identity::automation::AgentAccess;
use aether_protocol_core::CommandDescriptor;
use serde_json::{Value, json};
use std::sync::Arc;
use zeroize::Zeroizing;

pub(super) fn descriptors() -> Vec<CommandDescriptor> {
    let common = json!({"app":{"type":"string"},"id":{"type":"string"},"branch":{"type":"string"}});
    [("review.read",false,"Read document comments, tasks and cards"),("review.mutate",true,"Create or update document comments, tasks and cards")].into_iter().map(|(id,writes,title)| {
        let mut properties=common.clone();
        let mut required=vec!["app","id"];
        if writes {
            properties["expected_revision"]=json!({"type":"integer","minimum":0});
            properties["collection"]=json!({"type":"string","enum":["comments","tasks","reminders","cards"]});
            properties["operation"]=json!({"type":"string","enum":["add","update","delete"]});
            properties["item"]=json!({"type":"string"});
            properties["value"]=json!({"type":"object","description":"Item fields: text, tags, mentions, attachments, reference_name, revision; tasks also status, due, assignee, card. Author is always the authenticated account. Read first and supply its revision. Existing item edits must not supply source."});
            required.extend(["expected_revision","collection","operation","value"]);
        }
        serde_json::from_value(json!({"id":id,"title":title,"description":title,"inputSchema":{"type":"object","properties":properties,"required":required,"additionalProperties":false},"writes":writes,"annotations":{"readOnlyHint":!writes,"destructiveHint":writes,"idempotentHint":true,"openWorldHint":false}})).expect("review descriptor")
    }).collect()
}
impl Documents {
    pub(super) async fn review_agent_command(
        &self,
        token: Zeroizing<String>,
        input: Run,
    ) -> Result<Value> {
        let writes = match input.id.as_str() {
            "review.read" => false,
            "review.mutate" => true,
            _ => return Err(Error::Unsupported),
        };
        let mut arguments = input.arguments.as_object().cloned().ok_or(Error::Invalid)?;
        let app = arguments
            .get("app")
            .and_then(Value::as_str)
            .filter(|app| APPS.contains(app))
            .ok_or(Error::Invalid)?
            .to_owned();
        let id = arguments
            .get("id")
            .and_then(Value::as_str)
            .ok_or(Error::Invalid)?
            .to_owned();
        if arguments.contains_key("action") || arguments.contains_key("operation_id") {
            return Err(Error::Invalid);
        }
        arguments.insert(
            "action".into(),
            json!(if writes {
                "collaboration_mutate"
            } else {
                "collaboration"
            }),
        );
        if writes {
            let operation = input.operation_id.unwrap_or(random_id()?);
            arguments.insert("operation_id".into(), json!(operation));
            if !matches!(
                arguments.get("collection").and_then(Value::as_str),
                Some("comments" | "tasks" | "reminders" | "cards")
            ) {
                return Err(Error::Invalid);
            }
            if arguments.get("operation").and_then(Value::as_str) == Some("add") {
                let value = arguments
                    .get_mut("value")
                    .and_then(Value::as_object_mut)
                    .ok_or(Error::Invalid)?;
                value.insert("source".into(), json!("ai"));
            }
        } else if input.operation_id.is_some() {
            return Err(Error::Invalid);
        }
        let request: collaboration::Request =
            serde_json::from_value(Value::Object(arguments)).map_err(|_| Error::Invalid)?;
        let mut delegated = self.clone();
        delegated.delegation = Some(Delegation {
            token: Arc::new(token),
            app,
            document: Some(id),
            access: if writes {
                AgentAccess::Write
            } else {
                AgentAccess::Read
            },
            command: input.id.clone(),
        });
        let result = delegated.collaboration("", &request).await?;
        Ok(json!({"command":input.id,"result":result}))
    }
}
