//! Versioned saved-document command profile for the Studio authority.
//! Product engines and editor undo stacks are intentionally outside this profile.
use crate::resources::{ResourceLocation, ResourceMutationReceipt, ResourceState};
use crate::{CommandDescriptor, ErrorCode};
use serde::{Deserialize, Serialize};
use serde_json::Value;
use ts_rs::TS;

pub const STUDIO_COMMAND_PROFILE_VERSION: u32 = 3;

// Unlike ordinary Option deserialization, nullable response fields must be
// present. Otherwise a malformed response could pass validation but violate the
// generated TypeScript contract (required field whose value may be null).
fn required_nullable<'de, D, T>(deserializer: D) -> Result<Option<T>, D::Error>
where
    D: serde::Deserializer<'de>,
    T: Deserialize<'de>,
{
    Option::<T>::deserialize(deserializer)
}

#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(rename_all = "snake_case")]
pub enum LibraryView {
    Personal,
    Workspace,
    Recent,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(deny_unknown_fields)]
pub struct DocumentListArguments {
    pub app: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    #[ts(optional)]
    pub query: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    #[ts(optional)]
    pub view: Option<LibraryView>,
    #[serde(skip_serializing_if = "Option::is_none")]
    #[ts(optional)]
    pub parent: Option<String>,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(deny_unknown_fields)]
pub struct DocumentInspectArguments {
    pub app: String,
    pub id: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    #[ts(optional)]
    pub branch: Option<String>,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(deny_unknown_fields)]
pub struct DocumentHistoryArguments {
    pub app: String,
    pub id: String,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(deny_unknown_fields)]
pub struct DocumentRenameArguments {
    pub app: String,
    pub id: String,
    pub name: String,
    pub expected_revision: u32,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(deny_unknown_fields)]
pub struct DocumentVersionArguments {
    pub app: String,
    pub id: String,
    pub name: String,
    pub expected_revision: u32,
    #[serde(skip_serializing_if = "Option::is_none")]
    #[ts(optional)]
    pub branch: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    #[ts(optional)]
    pub message: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(deny_unknown_fields)]
pub struct DocumentCompareArguments {
    pub app: String,
    pub id: String,
    pub from: u32,
    pub to: u32,
    #[serde(skip_serializing_if = "Option::is_none")]
    #[ts(optional)]
    pub branch: Option<String>,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(deny_unknown_fields)]
pub struct DocumentRevisionReadArguments {
    pub app: String,
    pub id: String,
    pub revision: u32,
    #[serde(skip_serializing_if = "Option::is_none")]
    #[ts(optional)]
    pub branch: Option<String>,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(deny_unknown_fields)]
pub struct DocumentRestoreArguments {
    pub app: String,
    pub id: String,
    /// The earlier saved revision whose content becomes a new head revision.
    pub revision: u32,
    /// Current head of the selected branch (Main by default).
    pub expected_revision: u32,
    #[serde(skip_serializing_if = "Option::is_none")]
    #[ts(optional)]
    pub branch: Option<String>,
}

/// Drive commands act on one saved document of `app` with the person's own Drive
/// permissions. `expected_structure_revision` guards location and recycled state.
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(deny_unknown_fields)]
pub struct DriveInspectArguments {
    pub app: String,
    pub id: String,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(deny_unknown_fields)]
pub struct DriveMoveArguments {
    pub app: String,
    pub id: String,
    pub expected_structure_revision: u32,
    /// Destination, flattened so agents fill plain fields.
    pub organization: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    #[ts(optional)]
    pub workspace: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    #[ts(optional)]
    pub parent: Option<String>,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(deny_unknown_fields)]
pub struct DriveCopyArguments {
    pub app: String,
    pub id: String,
    pub expected_revision: u32,
    pub expected_structure_revision: u32,
    pub organization: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    #[ts(optional)]
    pub workspace: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    #[ts(optional)]
    pub parent: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    #[ts(optional)]
    pub name: Option<String>,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(deny_unknown_fields)]
pub struct DriveRecycleArguments {
    pub app: String,
    pub id: String,
    pub expected_structure_revision: u32,
}
impl DriveMoveArguments {
    pub fn destination(&self) -> ResourceLocation {
        ResourceLocation {
            organization: self.organization.clone(),
            workspace: self.workspace.clone(),
            parent: self.parent.clone(),
        }
    }
}
impl DriveCopyArguments {
    pub fn destination(&self) -> ResourceLocation {
        ResourceLocation {
            organization: self.organization.clone(),
            workspace: self.workspace.clone(),
            parent: self.parent.clone(),
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(tag = "command", content = "arguments")]
pub enum StudioInvocation {
    #[serde(rename = "document.list")]
    List(DocumentListArguments),
    #[serde(rename = "document.inspect")]
    Inspect(DocumentInspectArguments),
    #[serde(rename = "document.history")]
    History(DocumentHistoryArguments),
    #[serde(rename = "document.rename")]
    Rename(DocumentRenameArguments),
    #[serde(rename = "document.version.create")]
    Version(DocumentVersionArguments),
    #[serde(rename = "document.compare")]
    Compare(DocumentCompareArguments),
    #[serde(rename = "document.revision.read")]
    RevisionRead(DocumentRevisionReadArguments),
    #[serde(rename = "document.restore")]
    Restore(DocumentRestoreArguments),
    #[serde(rename = "drive.inspect")]
    DriveInspect(DriveInspectArguments),
    #[serde(rename = "drive.move")]
    DriveMove(DriveMoveArguments),
    #[serde(rename = "drive.copy")]
    DriveCopy(DriveCopyArguments),
    #[serde(rename = "drive.recycle")]
    DriveRecycle(DriveRecycleArguments),
}
impl StudioInvocation {
    pub fn command(&self) -> &'static str {
        match self {
            Self::List(_) => "document.list",
            Self::Inspect(_) => "document.inspect",
            Self::History(_) => "document.history",
            Self::Rename(_) => "document.rename",
            Self::Version(_) => "document.version.create",
            Self::Compare(_) => "document.compare",
            Self::RevisionRead(_) => "document.revision.read",
            Self::Restore(_) => "document.restore",
            Self::DriveInspect(_) => "drive.inspect",
            Self::DriveMove(_) => "drive.move",
            Self::DriveCopy(_) => "drive.copy",
            Self::DriveRecycle(_) => "drive.recycle",
        }
    }
    /// The upstream authority still validates all published lengths/enums and ACLs.
    /// This adds typed shape checking and positive revision guards at the boundary.
    pub fn validate(&self) -> bool {
        match self {
            Self::Rename(a) => a.expected_revision > 0,
            Self::Version(a) => a.expected_revision > 0,
            Self::Compare(a) => a.from > 0 && a.to > 0,
            Self::RevisionRead(a) => a.revision > 0,
            Self::Restore(a) => a.revision > 0 && a.expected_revision > 0,
            Self::DriveMove(a) => a.expected_structure_revision > 0,
            Self::DriveCopy(a) => a.expected_revision > 0 && a.expected_structure_revision > 0,
            Self::DriveRecycle(a) => a.expected_structure_revision > 0,
            _ => true,
        }
    }
}

/// Additive authority metadata is preserved on the wire. These are the guaranteed
/// fields consumed by this profile. Legacy timestamp names use Unix seconds.
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
pub struct StudioDocumentMetadata {
    pub id: String,
    pub app: String,
    pub scope: String,
    #[serde(deserialize_with = "required_nullable")]
    pub parent: Option<String>,
    pub name: String,
    pub kind: String,
    pub revision: u32,
    /// Unix seconds, including fractional seconds (not milliseconds).
    pub created: f64,
    /// Unix seconds, including fractional seconds (not milliseconds).
    pub modified: f64,
    #[ts(type = "number")]
    pub size: u64,
    pub owner: String,
    pub writable: bool,
    pub organization: String,
    #[serde(deserialize_with = "required_nullable")]
    pub workspace: Option<String>,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
pub struct StudioListedDocument {
    #[serde(flatten)]
    pub document: StudioDocumentMetadata,
    pub versions: u32,
    #[serde(deserialize_with = "required_nullable")]
    pub latest_version: Option<String>,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
pub struct DocumentListResult {
    pub files: Vec<StudioListedDocument>,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(rename_all = "snake_case")]
pub enum ContentKind {
    Text,
    Binary,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
pub struct DocumentInspectResult {
    #[serde(flatten)]
    pub document: StudioDocumentMetadata,
    #[serde(skip_serializing_if = "Option::is_none")]
    #[ts(optional)]
    pub branch: Option<String>,
    pub content_kind: ContentKind,
    #[serde(deserialize_with = "required_nullable")]
    pub text: Option<String>,
    pub truncated: bool,
    pub saved_state_only: bool,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
pub struct StudioRevisionEntry {
    pub revision: u32,
    pub name: String,
    /// Unix seconds.
    pub saved: f64,
    pub event: String,
    pub note: String,
    pub blob_hash: String,
    pub branch: String,
    #[serde(deserialize_with = "required_nullable")]
    pub parent_revision: Option<u32>,
    #[serde(deserialize_with = "required_nullable")]
    pub merge_parent_revision: Option<u32>,
    pub author: String,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
pub struct StudioNamedVersion {
    pub name: String,
    pub revision: u32,
    /// Unix seconds.
    pub created: f64,
    pub message: String,
    pub status: String,
    pub origin: String,
    /// Unix seconds; zero means no status update yet.
    pub status_updated: f64,
    pub status_note: String,
    pub branch: String,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
pub struct StudioBranchHead {
    pub name: String,
    pub head_revision: u32,
    #[serde(deserialize_with = "required_nullable")]
    pub created_from: Option<u32>,
    /// Unix seconds; Main has no branch creation timestamp.
    #[serde(deserialize_with = "required_nullable")]
    pub created: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    #[ts(optional)]
    pub message: Option<String>,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
pub struct DocumentHistoryResult {
    pub writable: bool,
    pub scope: String,
    pub revisions: Vec<StudioRevisionEntry>,
    pub versions: Vec<StudioNamedVersion>,
    pub branches: Vec<StudioBranchHead>,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
pub struct DocumentVersionResult {
    pub ok: bool,
    pub revision: u32,
}
/// A revision unique to one side of a comparison (a subset of the history row).
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
pub struct StudioCompareRevision {
    pub revision: u32,
    /// Unix seconds.
    pub saved: f64,
    pub event: String,
    pub note: String,
    pub branch: String,
    pub author: String,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(rename_all = "snake_case")]
pub enum ContentDiffKind {
    Identical,
    Large,
    Binary,
    Text,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
pub struct StudioContentDiff {
    pub kind: ContentDiffKind,
    pub text: String,
    pub truncated: bool,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
pub struct DocumentCompareResult {
    pub from: u32,
    pub to: u32,
    /// Nearest common ancestor; null when the revisions share no history.
    #[serde(deserialize_with = "required_nullable")]
    pub base: Option<u32>,
    pub same_content: bool,
    pub from_only: Vec<StudioCompareRevision>,
    pub to_only: Vec<StudioCompareRevision>,
    pub content_diff: StudioContentDiff,
    /// Structural feature summary for native parts; null for other content.
    #[serde(deserialize_with = "required_nullable")]
    #[ts(type = "Record<string, unknown> | null")]
    pub features: Option<Value>,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
pub struct DocumentRevisionReadResult {
    pub id: String,
    pub name: String,
    pub revision: u32,
    /// Historical revisions are never writable in place; restore instead.
    pub writable: bool,
    pub content_kind: ContentKind,
    #[serde(deserialize_with = "required_nullable")]
    pub text: Option<String>,
    pub truncated: bool,
    pub saved_state_only: bool,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
pub struct DocumentRestoreResult {
    pub ok: bool,
    /// The new head revision holding the restored content.
    pub revision: u32,
    pub branch: String,
    pub replayed: bool,
}
/// The new copy as the Drive listing shows it; further listing fields are additive.
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
pub struct DriveCopyResult {
    pub id: String,
    pub app: String,
    pub name: String,
    pub structure_revision: u32,
    pub operation_id: String,
    pub replayed: bool,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(tag = "command", content = "result")]
pub enum StudioCommandResult {
    #[serde(rename = "document.list")]
    List(DocumentListResult),
    #[serde(rename = "document.inspect")]
    Inspect(DocumentInspectResult),
    #[serde(rename = "document.history")]
    History(DocumentHistoryResult),
    #[serde(rename = "document.rename")]
    Rename(StudioDocumentMetadata),
    #[serde(rename = "document.version.create")]
    Version(DocumentVersionResult),
    #[serde(rename = "document.compare")]
    Compare(DocumentCompareResult),
    #[serde(rename = "document.revision.read")]
    RevisionRead(DocumentRevisionReadResult),
    #[serde(rename = "document.restore")]
    Restore(DocumentRestoreResult),
    #[serde(rename = "drive.inspect")]
    DriveInspect(ResourceState),
    #[serde(rename = "drive.move")]
    DriveMove(ResourceMutationReceipt),
    #[serde(rename = "drive.copy")]
    DriveCopy(DriveCopyResult),
    #[serde(rename = "drive.recycle")]
    DriveRecycle(ResourceMutationReceipt),
}

#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(rename_all = "snake_case")]
pub enum SavedDocumentEffect {
    Read,
    Rename,
    NameVersion,
    Restore,
    Move,
    Copy,
    Recycle,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(rename_all = "snake_case")]
pub enum SavedHistoryEffect {
    None,
    AppendRevision,
    NameExistingRevision,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(rename_all = "snake_case")]
pub enum RevisionGuard {
    None,
    DocumentHead,
    BranchHead,
    /// Drive location/recycled-state revision (`structure_revision`).
    Structure,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
#[serde(rename_all = "snake_case")]
pub enum RetryRecovery {
    ReadAgain,
    InspectBeforeRetry,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
pub struct StudioCommandSemantics {
    pub profile_version: u32,
    pub effect: SavedDocumentEffect,
    pub history: SavedHistoryEffect,
    pub revision_guard: RevisionGuard,
    pub retry_recovery: RetryRecovery,
    /// Drive commands replay an operation ID from a durable receipt.
    pub durable_replay: bool,
    /// None of these server operations modifies an open editor's undo stack.
    pub editor_undo: bool,
    pub studio_required: bool,
    pub saved_state_only: bool,
    /// Main-branch inspect updates the user's recent-file activity.
    pub may_update_recents: bool,
    pub audit_recorded: bool,
    /// Shared error envelope; execution state still determines whether a write may have committed.
    pub error_codes: Vec<ErrorCode>,
    pub input_type: String,
    pub result_type: String,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
pub struct ProfiledCommand {
    pub descriptor: CommandDescriptor,
    /// Null means the product contract has not migrated. Never infer safe retries
    /// or offline capability merely from its older readOnlyHint annotation.
    pub semantics: Option<StudioCommandSemantics>,
}
#[derive(Debug, Clone, Serialize, Deserialize, TS)]
pub struct CommandProfileCatalog {
    pub protocol_version: u32,
    pub profile_version: u32,
    pub apps: Vec<String>,
    pub commands: Vec<ProfiledCommand>,
}

pub fn semantics(command: &str) -> Option<StudioCommandSemantics> {
    use RetryRecovery::*;
    use RevisionGuard::*;
    use SavedDocumentEffect::*;
    let (effect, history, revision_guard, retry_recovery, input, output) = match command {
        "document.list" => (
            Read,
            SavedHistoryEffect::None,
            None,
            ReadAgain,
            "DocumentListArguments",
            "DocumentListResult",
        ),
        "document.inspect" => (
            Read,
            SavedHistoryEffect::None,
            None,
            ReadAgain,
            "DocumentInspectArguments",
            "DocumentInspectResult",
        ),
        "document.history" => (
            Read,
            SavedHistoryEffect::None,
            None,
            ReadAgain,
            "DocumentHistoryArguments",
            "DocumentHistoryResult",
        ),
        "document.rename" => (
            Rename,
            SavedHistoryEffect::AppendRevision,
            DocumentHead,
            InspectBeforeRetry,
            "DocumentRenameArguments",
            "StudioDocumentMetadata",
        ),
        "document.version.create" => (
            NameVersion,
            SavedHistoryEffect::NameExistingRevision,
            BranchHead,
            InspectBeforeRetry,
            "DocumentVersionArguments",
            "DocumentVersionResult",
        ),
        "document.compare" => (
            Read,
            SavedHistoryEffect::None,
            None,
            ReadAgain,
            "DocumentCompareArguments",
            "DocumentCompareResult",
        ),
        "document.revision.read" => (
            Read,
            SavedHistoryEffect::None,
            None,
            ReadAgain,
            "DocumentRevisionReadArguments",
            "DocumentRevisionReadResult",
        ),
        "document.restore" => (
            Restore,
            SavedHistoryEffect::AppendRevision,
            BranchHead,
            InspectBeforeRetry,
            "DocumentRestoreArguments",
            "DocumentRestoreResult",
        ),
        "drive.inspect" => (
            Read,
            SavedHistoryEffect::None,
            None,
            ReadAgain,
            "DriveInspectArguments",
            "ResourceState",
        ),
        "drive.move" => (
            Move,
            SavedHistoryEffect::None,
            Structure,
            InspectBeforeRetry,
            "DriveMoveArguments",
            "ResourceMutationReceipt",
        ),
        "drive.copy" => (
            Copy,
            SavedHistoryEffect::None,
            Structure,
            InspectBeforeRetry,
            "DriveCopyArguments",
            "DriveCopyResult",
        ),
        "drive.recycle" => (
            Recycle,
            SavedHistoryEffect::None,
            Structure,
            InspectBeforeRetry,
            "DriveRecycleArguments",
            "ResourceMutationReceipt",
        ),
        _ => return Option::None,
    };
    Some(StudioCommandSemantics {
        profile_version: STUDIO_COMMAND_PROFILE_VERSION,
        effect,
        history,
        revision_guard,
        retry_recovery,
        durable_replay: matches!(command, "drive.move" | "drive.copy" | "drive.recycle"),
        editor_undo: false,
        studio_required: true,
        saved_state_only: true,
        may_update_recents: command == "document.inspect",
        audit_recorded: true,
        error_codes: vec![
            ErrorCode::InvalidRequest,
            ErrorCode::UnsupportedVersion,
            ErrorCode::Unauthenticated,
            ErrorCode::Forbidden,
            ErrorCode::NotFound,
            ErrorCode::Conflict,
            ErrorCode::Busy,
            ErrorCode::Unavailable,
            ErrorCode::OutcomeUnknown,
            ErrorCode::UpstreamFailure,
        ],
        input_type: input.into(),
        result_type: output.into(),
    })
}

pub fn decode_invocation(
    command: &str,
    arguments: &Value,
) -> Result<StudioInvocation, serde_json::Error> {
    serde_json::from_value(serde_json::json!({"command":command,"arguments":arguments}))
}

/// Validate the profile without dropping additive legacy result fields. A broken
/// result after dispatch MUST remain an unknown outcome, not a safe retry signal.
pub fn validate_result(invocation: &StudioInvocation, result: &Value) -> bool {
    let command = invocation.command();
    let Ok(result) = serde_json::from_value::<StudioCommandResult>(
        serde_json::json!({"command":command,"result":result}),
    ) else {
        return false;
    };
    match (invocation, result) {
        (StudioInvocation::List(a), StudioCommandResult::List(r)) => r
            .files
            .iter()
            .all(|f| f.document.app == a.app && f.document.revision > 0),
        (StudioInvocation::Inspect(a), StudioCommandResult::Inspect(r)) => {
            r.saved_state_only
                && r.document.id == a.id
                && r.document.app == a.app
                && r.document.revision > 0
                && match r.content_kind {
                    ContentKind::Text => r.text.is_some(),
                    ContentKind::Binary => r.text.is_none() && !r.truncated,
                }
        }
        (StudioInvocation::History(_), StudioCommandResult::History(r)) => {
            r.revisions.iter().all(|r| r.revision > 0)
                && r.versions.iter().all(|r| r.revision > 0)
                && r.branches.iter().all(|b| b.head_revision > 0)
        }
        (StudioInvocation::Rename(a), StudioCommandResult::Rename(r)) => {
            r.id == a.id && r.app == a.app && r.revision > a.expected_revision
        }
        (StudioInvocation::Version(a), StudioCommandResult::Version(r)) => {
            r.ok && r.revision == a.expected_revision
        }
        (StudioInvocation::Compare(a), StudioCommandResult::Compare(r)) => {
            r.from == a.from
                && r.to == a.to
                && r.base.is_none_or(|b| b > 0)
                && r.from_only.iter().chain(&r.to_only).all(|e| e.revision > 0)
                && (r.same_content || !matches!(r.content_diff.kind, ContentDiffKind::Identical))
        }
        (StudioInvocation::RevisionRead(a), StudioCommandResult::RevisionRead(r)) => {
            r.saved_state_only
                && !r.writable
                && r.id == a.id
                && r.revision == a.revision
                && match r.content_kind {
                    ContentKind::Text => r.text.is_some(),
                    ContentKind::Binary => r.text.is_none() && !r.truncated,
                }
        }
        (StudioInvocation::Restore(a), StudioCommandResult::Restore(r)) => {
            r.ok && r.revision > a.expected_revision
        }
        (StudioInvocation::DriveInspect(a), StudioCommandResult::DriveInspect(r)) => {
            r.id == a.id && r.app == a.app && r.structure_revision > 0
        }
        (StudioInvocation::DriveMove(a), StudioCommandResult::DriveMove(r)) => {
            r.resource.id == a.id
                && r.resource.app == a.app
                && !r.resource.trashed
                && (r.replayed || r.resource.structure_revision > a.expected_structure_revision)
        }
        (StudioInvocation::DriveRecycle(a), StudioCommandResult::DriveRecycle(r)) => {
            r.resource.id == a.id
                && r.resource.app == a.app
                && r.resource.trashed
                && (r.replayed || r.resource.structure_revision > a.expected_structure_revision)
        }
        (StudioInvocation::DriveCopy(a), StudioCommandResult::DriveCopy(r)) => {
            r.id != a.id && r.app == a.app && r.structure_revision > 0
        }
        _ => false,
    }
}

pub fn typescript_definitions(cfg: &ts_rs::Config) -> Vec<String> {
    vec![
        LibraryView::decl(cfg),
        DocumentListArguments::decl(cfg),
        DocumentInspectArguments::decl(cfg),
        DocumentHistoryArguments::decl(cfg),
        DocumentRenameArguments::decl(cfg),
        DocumentVersionArguments::decl(cfg),
        DocumentCompareArguments::decl(cfg),
        DocumentRevisionReadArguments::decl(cfg),
        DocumentRestoreArguments::decl(cfg),
        DriveInspectArguments::decl(cfg),
        DriveMoveArguments::decl(cfg),
        DriveCopyArguments::decl(cfg),
        DriveRecycleArguments::decl(cfg),
        StudioInvocation::decl(cfg),
        StudioDocumentMetadata::decl(cfg),
        StudioListedDocument::decl(cfg),
        DocumentListResult::decl(cfg),
        ContentKind::decl(cfg),
        DocumentInspectResult::decl(cfg),
        StudioRevisionEntry::decl(cfg),
        StudioNamedVersion::decl(cfg),
        StudioBranchHead::decl(cfg),
        DocumentHistoryResult::decl(cfg),
        DocumentVersionResult::decl(cfg),
        StudioCompareRevision::decl(cfg),
        ContentDiffKind::decl(cfg),
        StudioContentDiff::decl(cfg),
        DocumentCompareResult::decl(cfg),
        DocumentRevisionReadResult::decl(cfg),
        DocumentRestoreResult::decl(cfg),
        DriveCopyResult::decl(cfg),
        StudioCommandResult::decl(cfg),
        SavedDocumentEffect::decl(cfg),
        SavedHistoryEffect::decl(cfg),
        RevisionGuard::decl(cfg),
        RetryRecovery::decl(cfg),
        StudioCommandSemantics::decl(cfg),
        ProfiledCommand::decl(cfg),
        CommandProfileCatalog::decl(cfg),
    ]
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn metadata() -> Value {
        json!({"id":"doc","app":"map","scope":"personal","parent":null,
            "name":"Scene","kind":"file","revision":2,"created":1.25,"modified":2.5,
            "size":0,"owner":"Owner","writable":true,"organization":"default","workspace":null})
    }
    #[test]
    fn legacy_decimal_timestamps_survive_json_roundtrip_exactly() {
        // Python emits the shortest decimal for its binary64 timestamp. The
        // gateway must preserve that value, including hard rounding boundaries.
        for raw in [
            "1791664024.365034",
            "1791664024.3650339",
            "1791664024.3650341",
        ] {
            let expected: f64 = raw.parse().unwrap();
            let value: Value = serde_json::from_str(raw).unwrap();
            assert_eq!(
                value.as_f64().unwrap().to_bits(),
                expected.to_bits(),
                "{raw}"
            );
            let encoded = serde_json::to_string(&value).unwrap();
            let decoded: f64 = encoded.parse().unwrap();
            assert_eq!(decoded.to_bits(), expected.to_bits(), "{raw}");
        }
    }

    #[test]
    fn typed_write_requires_integer_positive_revision_and_known_fields() {
        for arguments in [
            json!({"app":"map","id":"doc","name":"Next"}),
            json!({"app":"map","id":"doc","name":"Next","expected_revision":true}),
            json!({"app":"map","id":"doc","name":"Next","expected_revision":1.5}),
            json!({"app":"map","id":"doc","name":"Next","expected_revision":0}),
            json!({"app":"map","id":"doc","name":"Next","expected_revision":1,"tenant":"forged"}),
        ] {
            assert!(
                decode_invocation("document.rename", &arguments).map_or(true, |r| !r.validate())
            );
        }
        assert!(
            decode_invocation(
                "document.rename",
                &json!({"app":"map","id":"doc","name":"Next","expected_revision":1})
            )
            .unwrap()
            .validate()
        );
    }
    #[test]
    fn named_versions_and_saved_revisions_have_different_effects() {
        let rename = semantics("document.rename").unwrap();
        let version = semantics("document.version.create").unwrap();
        assert!(matches!(rename.history, SavedHistoryEffect::AppendRevision));
        assert!(matches!(
            version.history,
            SavedHistoryEffect::NameExistingRevision
        ));
        assert!(matches!(version.revision_guard, RevisionGuard::BranchHead));
        for s in [rename, version] {
            assert!(s.studio_required && !s.editor_undo && !s.durable_replay);
            assert!(matches!(
                s.retry_recovery,
                RetryRecovery::InspectBeforeRetry
            ));
        }
        assert!(semantics("cad.extrude.preview").is_none());
        let inspect = semantics("document.inspect").unwrap();
        assert!(inspect.may_update_recents && inspect.audit_recorded);
        assert!(matches!(inspect.history, SavedHistoryEffect::None));
    }
    #[test]
    fn replies_must_match_target_and_revision_without_losing_additive_metadata() {
        let invocation = decode_invocation(
            "document.rename",
            &json!({"app":"map","id":"doc","name":"Scene","expected_revision":1}),
        )
        .unwrap();
        let mut result = metadata();
        result["new_optional_field"] = json!("preserved by gateway");
        assert!(validate_result(&invocation, &result));
        for changes in [
            json!({"id":"other"}),
            json!({"app":"cad"}),
            json!({"revision":1}),
            json!({"revision":0}),
            json!({"writable":"yes"}),
        ] {
            let mut wrong = result.clone();
            wrong
                .as_object_mut()
                .unwrap()
                .extend(changes.as_object().unwrap().clone());
            assert!(!validate_result(&invocation, &wrong));
        }
    }
    #[test]
    fn profile_two_pdm_commands_require_guards_and_consistent_results() {
        let restore = decode_invocation(
            "document.restore",
            &json!({"app":"cad","id":"doc","revision":1,"expected_revision":3}),
        )
        .unwrap();
        assert!(restore.validate());
        let unguarded = json!({"app":"cad","id":"doc","revision":1});
        assert!(decode_invocation("document.restore", &unguarded).is_err());
        let zero = json!({"app":"cad","id":"doc","revision":0,"expected_revision":3});
        assert!(
            !decode_invocation("document.restore", &zero)
                .unwrap()
                .validate()
        );
        // Additive branch metadata passes; a restore must append a newer head.
        assert!(validate_result(
            &restore,
            &json!({"ok":true,"revision":4,"branch":"Main","replayed":false,"branch_label":"Main"})
        ));
        assert!(!validate_result(
            &restore,
            &json!({"ok":true,"revision":3,"branch":"Main","replayed":false})
        ));

        let compare = decode_invocation(
            "document.compare",
            &json!({"app":"cad","id":"doc","from":1,"to":3}),
        )
        .unwrap();
        let diff = json!({"from":1,"to":3,"base":1,"same_content":false,"from_only":[],
            "to_only":[{"revision":3,"saved":2.5,"event":"save","note":"","branch":"Main","author":"alice"}],
            "content_diff":{"kind":"text","text":"-a\n+b","truncated":false},"features":null});
        assert!(validate_result(&compare, &diff));
        let mut contradictory = diff.clone();
        contradictory["content_diff"]["kind"] = json!("identical");
        assert!(!validate_result(&compare, &contradictory));
        let mut missing = diff.clone();
        missing.as_object_mut().unwrap().remove("features");
        assert!(!validate_result(&compare, &missing));

        let read = decode_invocation(
            "document.revision.read",
            &json!({"app":"cad","id":"doc","revision":2}),
        )
        .unwrap();
        let saved = json!({"id":"doc","name":"Part","revision":2,"writable":false,
            "content_kind":"binary","text":null,"truncated":false,"saved_state_only":true});
        assert!(validate_result(&read, &saved));
        let mut writable = saved.clone();
        writable["writable"] = json!(true);
        assert!(!validate_result(&read, &writable));

        let restore_semantics =
            serde_json::to_value(semantics("document.restore").unwrap()).unwrap();
        assert_eq!(restore_semantics["revision_guard"], "branch_head");
        assert_eq!(restore_semantics["history"], "append_revision");
        assert_eq!(restore_semantics["profile_version"], 3);
        let compare_semantics =
            serde_json::to_value(semantics("document.compare").unwrap()).unwrap();
        assert_eq!(compare_semantics["effect"], "read");
    }

    #[test]
    fn profile_three_drive_commands_need_structure_guards() {
        let unguarded = json!({"app":"cad","id":"doc","organization":"default"});
        assert!(decode_invocation("drive.move", &unguarded).is_err());
        let moved = decode_invocation(
            "drive.move",
            &json!({"app":"cad","id":"doc","expected_structure_revision":2,"organization":"default","parent":"folder"}),
        )
        .unwrap();
        assert!(moved.validate());
        let state = |revision: u32, trashed: bool| {
            json!({"operation_id":"op","replayed":false,"resource":{"id":"doc","kind":"document","app":"cad",
                "name":"Part","owner":"u","location":{"organization":"default","workspace":null,"parent":"folder"},
                "parent_hidden":false,"structure_revision":revision,"document_revision":4,"trashed":trashed}})
        };
        assert!(validate_result(&moved, &state(3, false)));
        assert!(!validate_result(&moved, &state(2, false)));
        assert!(!validate_result(&moved, &state(3, true)));
        let recycle = decode_invocation(
            "drive.recycle",
            &json!({"app":"cad","id":"doc","expected_structure_revision":2}),
        )
        .unwrap();
        assert!(validate_result(&recycle, &state(3, true)));
        assert!(!validate_result(&recycle, &state(3, false)));
        let copy = decode_invocation(
            "drive.copy",
            &json!({"app":"cad","id":"doc","expected_revision":4,"expected_structure_revision":2,"organization":"default"}),
        )
        .unwrap();
        assert!(validate_result(
            &copy,
            &json!({"id":"copy-1","app":"cad","name":"Copy of Part","structure_revision":1,"operation_id":"op","replayed":false,"favorite":false})
        ));
        assert!(!validate_result(
            &copy,
            &json!({"id":"doc","app":"cad","name":"Part","structure_revision":1,"operation_id":"op","replayed":false})
        ));
        let semantics = serde_json::to_value(semantics("drive.recycle").unwrap()).unwrap();
        assert_eq!(semantics["revision_guard"], "structure");
        assert_eq!(semantics["durable_replay"], true);
    }

    #[test]
    fn inspect_cannot_claim_live_state_or_contradict_binary_content() {
        let invocation =
            decode_invocation("document.inspect", &json!({"app":"map","id":"doc"})).unwrap();
        let mut result = metadata();
        result.as_object_mut().unwrap().extend(
            json!({"content_kind":"binary","text":null,"truncated":false,"saved_state_only":true})
                .as_object()
                .unwrap()
                .clone(),
        );
        assert!(validate_result(&invocation, &result));
        let mut missing = result.clone();
        missing.as_object_mut().unwrap().remove("text");
        assert!(!validate_result(&invocation, &missing));
        missing = result.clone();
        missing.as_object_mut().unwrap().remove("parent");
        assert!(!validate_result(&invocation, &missing));
        result["text"] = json!("wrong");
        assert!(!validate_result(&invocation, &result));
        result["content_kind"] = json!("text");
        assert!(validate_result(&invocation, &result));
        result["saved_state_only"] = json!(false);
        assert!(!validate_result(&invocation, &result));
    }
}
