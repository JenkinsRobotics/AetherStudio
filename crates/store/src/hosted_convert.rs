//! One-time conversion of stored CAD files to the single `.aethercad` document.
//!
//! `.acad` and `.acasm` archives keep their bytes and get the new name; `.acpart`
//! and `.acdrw` JSON files are wrapped into a document holding that one tab.
//! Every revision is rewritten in place (same ids and revision numbers, so
//! branches, named versions, operations and audit rows stay valid). A new
//! content object is written per changed revision; old objects stay for the
//! orphan sweep and are the rollback. Receipts are updated with the metadata,
//! so `verify` still passes. Every converted revision is opened by the CAD
//! codec (the `validate` callback) before anything is applied; a document the
//! codec refuses is reported and blocks the apply.
use super::*;
use crate::aethercad::{drawing_document_bytes, part_document_bytes};
use std::future::Future;

#[derive(Debug, Default, serde::Serialize)]
pub struct CadConversionReport {
    pub applied: bool,
    pub documents: i64,
    pub revisions: i64,
    pub renamed: i64,
    pub wrapped_parts: i64,
    pub wrapped_drawings: i64,
    pub skipped_revisions: i64,
    pub bytes_written: i64,
    /// Converted revisions the CAD codec refused to open; nothing is applied while any exist.
    pub refused: Vec<RefusedRevision>,
}
#[derive(Debug, serde::Serialize)]
pub struct RefusedRevision {
    pub document_id: String,
    pub revision: u32,
    pub name: String,
    pub reason: String,
}

enum Change {
    Rename,
    Part,
    Drawing,
}

/// The conversion a stored name needs, with the new name.
fn planned(name: &str) -> Option<(Change, String)> {
    let lower = name.to_ascii_lowercase();
    let (change, suffix) = [
        (Change::Rename, ".acad"),
        (Change::Rename, ".acasm"),
        (Change::Part, ".acpart"),
        (Change::Part, ".cadpart"),
        (Change::Drawing, ".acdrw"),
        (Change::Drawing, ".acdrawing"),
    ]
    .into_iter()
    .find(|(_, suffix)| lower.ends_with(suffix))?;
    Some((change, format!("{}.aethercad", &name[..name.len() - suffix.len()])))
}

fn parse_document(bytes: &[u8], formats: &[&str], what: &str) -> Result<serde_json::Value> {
    let value: serde_json::Value = serde_json::from_slice(bytes)
        .map_err(|_| corrupt(&format!("A stored {what} file is not JSON.")))?;
    let format = value["format"].as_str().unwrap_or_default();
    if !formats.contains(&format) {
        return Err(corrupt(&format!("A stored {what} file has format {format:?}.")));
    }
    Ok(value)
}

impl HostedStore {
    /// Convert every CAD file of the tenant. With `apply` false nothing is written
    /// and the report says what would change.
    pub async fn convert_cad_documents<F>(
        &self,
        scope: &AuthorizedScope,
        apply: bool,
        validate: impl Fn(Vec<u8>) -> F,
    ) -> Result<CadConversionReport>
    where
        F: Future<Output = std::result::Result<(), String>>,
    {
        let mut client = self.pool.get().await.map_err(pool_error)?;
        let tx = client
            .build_transaction()
            .isolation_level(IsolationLevel::RepeatableRead)
            .start()
            .await
            .map_err(pg_error)?;
        let docs = tx
            .query(
                "SELECT id FROM aether_store.documents WHERE tenant=$1 AND app='cad' ORDER BY id",
                &[&scope.tenant],
            )
            .await
            .map_err(pg_error)?;
        let mut report = CadConversionReport {
            applied: apply,
            ..Default::default()
        };
        for row in &docs {
            let id: String = row.get(0);
            let numbers: Vec<i64> = tx
                .query(
                    "SELECT revision FROM aether_store.revisions WHERE tenant=$1 AND document_id=$2 ORDER BY revision",
                    &[&scope.tenant, &id],
                )
                .await
                .map_err(pg_error)?
                .iter()
                .map(|r| r.get(0))
                .collect();
            let mut touched = false;
            for number in numbers {
                let d = revision(&*tx, &scope.tenant, &id, Some(number as u32))
                    .await?
                    .ok_or_else(|| corrupt("Missing revision."))?;
                let Some((change, name)) = planned(&d.name) else {
                    report.skipped_revisions += 1;
                    continue;
                };
                let current = self.content(scope, &d).await?;
                let bytes = match change {
                    Change::Rename => {
                        report.renamed += 1;
                        None
                    }
                    Change::Part => {
                        let document =
                            parse_document(&current, &["aether-part", "open-cad-part"], "Part")?;
                        report.wrapped_parts += 1;
                        Some(part_document_bytes(&document))
                    }
                    Change::Drawing => {
                        let document = parse_document(&current, &["aether-drawing"], "Drawing")?;
                        report.wrapped_drawings += 1;
                        Some(drawing_document_bytes(&document))
                    }
                };
                let mut next = DocumentRevision { name, ..d.clone() };
                if let Some(bytes) = &bytes {
                    next.content_sha256 = hash(bytes);
                    next.size_bytes = u32::try_from(bytes.len())
                        .map_err(|_| corrupt("A converted document exceeds the size limit."))?;
                    report.bytes_written += bytes.len() as i64;
                }
                report.revisions += 1;
                touched = true;
                // The CAD codec must open what will be stored, bytes unchanged or wrapped.
                if let Err(reason) = validate(bytes.clone().unwrap_or(current)).await {
                    report.refused.push(RefusedRevision { document_id: id.clone(), revision: number as u32, name: next.name.clone(), reason });
                    continue;
                }
                if apply {
                    if let Some(bytes) = bytes {
                        self.put_content(scope, &next, bytes).await?;
                    }
                    let patch = serde_json::json!({
                        "name": next.name,
                        "content_sha256": next.content_sha256,
                        "size_bytes": next.size_bytes,
                    });
                    let key: &[&(dyn tokio_postgres::types::ToSql + Sync)] =
                        &[&scope.tenant, &id, &number, &patch];
                    tx.execute("UPDATE aether_store.revisions SET metadata=metadata||$4::jsonb WHERE tenant=$1 AND document_id=$2 AND revision=$3", key).await.map_err(pg_error)?;
                    tx.execute("UPDATE aether_store.operations SET receipt=receipt||$4::jsonb WHERE tenant=$1 AND document_id=$2 AND revision=$3", key).await.map_err(pg_error)?;
                }
            }
            if touched {
                report.documents += 1;
            }
        }
        if apply && report.refused.is_empty() {
            tx.commit().await.map_err(pg_error)?;
        } else {
            // A dry run, or an apply that found revisions the codec refuses: nothing changes.
            report.applied = false;
            tx.rollback().await.map_err(pg_error)?;
        }
        Ok(report)
    }
}

#[cfg(test)]
mod tests {
    use super::planned;
    #[test]
    fn names_plan_their_conversion() {
        assert_eq!(planned("Wheel.acad").map(|p| p.1).as_deref(), Some("Wheel.aethercad"));
        assert_eq!(planned("Part.ACPART").map(|p| p.1).as_deref(), Some("Part.aethercad"));
        assert_eq!(planned("Sheet.acdrw").map(|p| p.1).as_deref(), Some("Sheet.aethercad"));
        assert!(planned("Done.aethercad").is_none());
        assert!(planned("notes.txt").is_none());
    }
}
