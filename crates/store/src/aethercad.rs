//! Bytes of a `.aethercad` document holding one tab, as the CAD app writes them:
//! a stored zip with `manifest.json` and `state/graph.json`. Used by the one-time
//! conversion of stored Part and Drawing files and by tests that need a saved
//! CAD document without running the CAD worker.
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::io::Write;

fn stored_zip(files: &[(&str, &[u8])]) -> Vec<u8> {
    let mut archive = zip::ZipWriter::new(std::io::Cursor::new(Vec::new()));
    let stored = zip::write::SimpleFileOptions::default()
        .compression_method(zip::CompressionMethod::Stored);
    for (name, data) in files {
        archive
            .start_file(*name, stored)
            .expect("in-memory zip entry");
        archive.write_all(data).expect("in-memory zip write");
    }
    archive
        .finish()
        .expect("in-memory zip finish")
        .into_inner()
}

fn empty_graph(name: &str, workspace_id: &str) -> Value {
    json!({
        "schema_version": 3, "workspace_id": workspace_id, "name": name, "revision": "1", "id_counter": 2,
        "part_definitions": [],
        "assemblies": [{"description": null, "id": "assembly-000001", "name": "Main Assembly"}],
        "instances": [], "connector_definitions": [], "mates": [], "relations": [],
        "configurations": [{"active": true, "id": "configuration-000002", "name": "Default", "overridden_dof_ids": [], "suppressed_instance_ids": []}],
        "document_settings": {}
    })
}

fn document_bytes(graph: Value, kind: &str, root_view_ids: Vec<&str>) -> Vec<u8> {
    let graph_bytes = format!("{}\n", serde_json::to_string(&graph).expect("graph json")).into_bytes();
    let manifest = json!({
        "format": "aether-workspace", "format_version": 1,
        "workspace_id": graph["workspace_id"], "name": graph["name"],
        "core_semantics_version": "1", "graph_path": "state/graph.json",
        "graph_sha256": format!("{:x}", Sha256::digest(&graph_bytes)),
        "root_view_ids": root_view_ids, "display_unit_system": "metric",
        "app": "cad", "kind": kind
    });
    let manifest_bytes = format!("{}\n", serde_json::to_string(&manifest).expect("manifest json")).into_bytes();
    stored_zip(&[("manifest.json", &manifest_bytes), ("state/graph.json", &graph_bytes)])
}

fn text(value: &Value, key: &str, fallback: &str) -> String {
    value[key].as_str().filter(|s| !s.is_empty()).unwrap_or(fallback).to_owned()
}

/// A document holding one Part Studio with this feature document.
pub fn part_document_bytes(document: &Value) -> Vec<u8> {
    let id = text(document, "documentId", "part-000003");
    let name = text(document, "name", "Part");
    // The codec requires the feature document to carry the Part Studio's id.
    let mut document = document.clone();
    document["documentId"] = json!(id);
    let document = &document;
    let mut graph = empty_graph(&name, &id);
    graph["id_counter"] = json!(3);
    graph["revision"] = json!("2");
    graph["part_definitions"] = json!([{
        "custom_properties": [], "description": null, "id": id, "mass_kg": null, "material_id": null,
        "name": name, "part_number": null,
        "source": {"asset_ref": null, "kind": "authored", "label": name, "status": "resolved"},
        "feature_document": document
    }]);
    document_bytes(graph, "part", vec!["assembly-000001", &id])
}

/// A document holding one Drawing with this drawing document.
pub fn drawing_document_bytes(document: &Value) -> Vec<u8> {
    let id = text(document, "documentId", "drawing-000003");
    let name = text(document, "name", "Drawing");
    // The codec requires the drawing document to repeat its entry's id and name.
    let mut document = document.clone();
    document["documentId"] = json!(id);
    document["name"] = json!(name);
    let document = &document;
    let mut graph = empty_graph(&name, &id);
    graph["drawings"] = json!([{"id": id, "name": name, "document": document}]);
    document_bytes(graph, "drawing", vec![&id, "assembly-000001"])
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn documents_are_stored_zips_with_a_manifest_and_graph() {
        let bytes = part_document_bytes(&json!({"format": "aether-part", "formatVersion": 3, "documentId": "p", "name": "Bracket", "features": []}));
        let mut archive = zip::ZipArchive::new(std::io::Cursor::new(bytes)).unwrap();
        let manifest: Value = serde_json::from_reader(archive.by_name("manifest.json").unwrap()).unwrap();
        assert_eq!(manifest["kind"], "part");
        assert_eq!(manifest["app"], "cad");
        let graph: Value = serde_json::from_reader(archive.by_name("state/graph.json").unwrap()).unwrap();
        assert_eq!(graph["part_definitions"][0]["feature_document"]["name"], "Bracket");
        let drawing = drawing_document_bytes(&json!({"format": "aether-drawing", "formatVersion": 2}));
        let mut archive = zip::ZipArchive::new(std::io::Cursor::new(drawing)).unwrap();
        let manifest: Value = serde_json::from_reader(archive.by_name("manifest.json").unwrap()).unwrap();
        assert_eq!(manifest["kind"], "drawing");
        let graph: Value = serde_json::from_reader(archive.by_name("state/graph.json").unwrap()).unwrap();
        assert_eq!(graph["drawings"][0]["document"]["name"], graph["drawings"][0]["name"]);
        assert_eq!(graph["drawings"][0]["document"]["documentId"], graph["drawings"][0]["id"]);
        let unnamed = part_document_bytes(&json!({"format": "aether-part", "formatVersion": 3, "features": []}));
        let mut archive = zip::ZipArchive::new(std::io::Cursor::new(unnamed)).unwrap();
        let graph: Value = serde_json::from_reader(archive.by_name("state/graph.json").unwrap()).unwrap();
        assert_eq!(graph["part_definitions"][0]["feature_document"]["documentId"], graph["part_definitions"][0]["id"]);
    }
}
