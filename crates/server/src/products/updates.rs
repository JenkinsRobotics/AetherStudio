//! Replace one compatible operator bundle without changing other products.
use super::*;
impl Products {
    pub(crate) fn fingerprint(&self) -> Result<String> {
        let mut sha = Sha256::new();
        let mut bundles = std::collections::BTreeSet::new();
        sha.update(self.0.node.to_string_lossy().as_bytes());
        for executable in [&self.0.python, &self.0.freecad].into_iter().flatten() {
            sha.update(executable.to_string_lossy().as_bytes());
        }
        for product in self.0.commands.values() {
            sha.update(serde_json::to_vec(&product.descriptor).map_err(|_| Error::Invalid)?);
            sha.update([
                u8::from(product.binary),
                match product.runtime {
                    Runtime::Node => 0,
                    Runtime::Python => 1,
                },
            ]);
            if bundles.insert(product.app.clone()) {
                sha.update(read(&product.entry, MAX_BUNDLE)?);
            }
        }
        for path in self.0.services.keys() {
            sha.update(path.as_bytes());
            sha.update([0]);
        }
        Ok(format!("{:x}", sha.finalize()))
    }
    pub(crate) fn replacement(
        &self,
        app: &str,
        manifest_path: &Path,
        checked: bool,
    ) -> Result<Self> {
        let manifest: Manifest = serde_json::from_slice(&read(manifest_path, 1024 * 1024)?)
            .map_err(|_| Error::Invalid)?;
        if manifest.app != app {
            return Err(Error::Invalid);
        }
        let candidate = Self::load_config(Configuration {
            schema: 1,
            node: self.0.node.clone(),
            python: self.0.python.clone(),
            freecad: self.0.freecad.clone(),
            manifests: vec![manifest_path.to_owned()],
        })?;
        if checked {
            self.compatible(app, &candidate)?;
        }
        Ok(self.selecting(app, &candidate))
    }
    /// Existing clients must still be able to call their existing commands.
    /// Descriptive text may change; wire schemas/encoding/write semantics may not.
    pub(crate) fn compatible(&self, app: &str, candidate: &Self) -> Result<()> {
        for old in self
            .0
            .commands
            .values()
            .filter(|command| command.app == app)
        {
            let new = candidate
                .get(&old.descriptor.id)
                .ok_or(Error::Incompatible)?;
            let contract = |product: &Product| -> Result<Value> {
                let mut value =
                    serde_json::to_value(&product.descriptor).map_err(|_| Error::Invalid)?;
                value.as_object_mut().ok_or(Error::Invalid)?.remove("title");
                value.as_object_mut().unwrap().remove("description");
                value["binary"] = json!(product.binary);
                Ok(value)
            };
            if contract(old)? != contract(&new)? {
                return Err(Error::Incompatible);
            }
        }
        for path in self
            .0
            .services
            .keys()
            .filter(|path| path.starts_with(&format!("/api/{app}/")))
        {
            if !candidate.0.services.contains_key(path) {
                return Err(Error::Incompatible);
            }
        }
        Ok(())
    }
    /// Swap `app`'s commands and services for the candidate's; callers check compatibility.
    pub(crate) fn selecting(&self, app: &str, candidate: &Self) -> Self {
        let mut commands = self.0.commands.clone();
        commands.retain(|_, command| command.app != app);
        commands.extend(
            candidate
                .0
                .commands
                .iter()
                .filter(|(_, command)| command.app == app)
                .map(|(id, command)| (id.clone(), command.clone())),
        );
        let mut services = self.0.services.clone();
        services.retain(|path, _| !path.starts_with(&format!("/api/{app}/")));
        services.extend(
            candidate
                .0
                .services
                .iter()
                .filter(|(path, _)| path.starts_with(&format!("/api/{app}/")))
                .map(|(path, service)| (path.clone(), service.clone())),
        );
        Self(Arc::new(Inner {
            node: self.0.node.clone(),
            python: self.0.python.clone(),
            freecad: self.0.freecad.clone(),
            commands,
            services,
            slots: self.0.slots.clone(),
            pending: self.0.pending.clone(),
        }))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn worker(root: &Path, app: &str, version: u32) -> PathBuf {
        let directory = root.join(format!("{app}-{version}"));
        std::fs::create_dir_all(&directory).unwrap();
        let script = format!(
            "let s=''; for await(const c of process.stdin) s+=c; const r=JSON.parse(s); await new Promise(r=>setTimeout(r,150)); process.stdout.write(JSON.stringify({{result:{{version:{version}}}}}));"
        );
        std::fs::write(directory.join("runner.mjs"), &script).unwrap();
        let path = directory.join("native-worker.json");
        let descriptor = json!({"id":format!("{app}.inspect"),"title":"Inspect","description":"Fixture","writes":false,"annotations":{"readOnlyHint":true,"openWorldHint":false},"inputSchema":{"type":"object","properties":{"app":{"type":"string","enum":[app]},"id":{"type":"string"}},"required":["app","id"],"additionalProperties":false}});
        std::fs::write(&path, serde_json::to_vec(&json!({"schema":1,"app":app,"entry":"runner.mjs","sha256":format!("{:x}",Sha256::digest(script.as_bytes())),"commands":[descriptor],"services":[format!("/api/{app}/ping")]})).unwrap()).unwrap();
        path
    }
    #[tokio::test]
    async fn app_updates_keep_other_products_inflight_work_and_capacity_on_restore() {
        let root = tempfile::tempdir().unwrap();
        let node = std::env::var_os("AETHER_TEST_NODE")
            .map(PathBuf::from)
            .unwrap_or_else(|| PathBuf::from("/usr/local/bin/node"));
        assert!(
            node.is_file(),
            "Set AETHER_TEST_NODE for worker qualification"
        );
        let old = Products::load_config(Configuration {
            schema: 1,
            node,
            python: None,
            freecad: None,
            manifests: vec![worker(root.path(), "cad", 1), worker(root.path(), "map", 1)],
        })
        .unwrap();
        let previous = old.get("cad.inspect").unwrap();
        let live = old
            .replacement("map", &worker(root.path(), "map", 2), true)
            .unwrap();
        let live = live
            .replacement("cad", &worker(root.path(), "cad", 2), true)
            .unwrap();
        assert!(Arc::ptr_eq(&old.0.slots, &live.0.slots));
        assert!(Arc::ptr_eq(&old.0.pending, &live.0.pending));
        // Restoring CAD from a baseline containing Map v1 must retain Map v2.
        let restored = live.selecting("cad", &old);
        assert_eq!(
            restored.service("/api/map/ping", &json!({})).await.unwrap()["version"],
            2
        );
        assert_eq!(
            restored.service("/api/cad/ping", &json!({})).await.unwrap()["version"],
            1
        );
        drop(old);
        drop(restored);
        drop(root);
        let args = json!({"app":"cad","id":"fixture"});
        let empty = json!({});
        let (old_result, new_result) = tokio::join!(
            live.execute(&previous, "{}", &args),
            live.service("/api/cad/ping", &empty)
        );
        assert_eq!(old_result.unwrap()["result"]["version"], 1);
        assert_eq!(new_result.unwrap()["version"], 2);
    }
    #[test]
    fn app_updates_reject_removed_commands_and_changed_wire_schemas() {
        let root = tempfile::tempdir().unwrap();
        let source = worker(root.path(), "cad", 1);
        let original = std::fs::read(&source).unwrap();
        let old = Products::load_config(Configuration {
            schema: 1,
            node: PathBuf::from("/usr/bin/true"),
            python: None,
            freecad: None,
            manifests: vec![source.clone()],
        })
        .unwrap();
        for change in ["id", "inputSchema", "services"] {
            let mut manifest: Value = serde_json::from_slice(&original).unwrap();
            match change {
                "id" => manifest["commands"][0]["id"] = json!("cad.other"),
                "inputSchema" => {
                    manifest["commands"][0]["inputSchema"]["properties"]["extra"] =
                        json!({"type":"string"})
                }
                _ => manifest["services"] = json!([]),
            }
            std::fs::write(&source, serde_json::to_vec(&manifest).unwrap()).unwrap();
            assert!(
                matches!(
                    old.replacement("cad", &source, true),
                    Err(Error::Incompatible)
                ),
                "{change}"
            );
        }
    }
}
