import { useEffect, useState } from "react";
import { AetherIcon, fileTypeDefinition, Button, Dialog } from "@aether/ui";
import { driveRequest, type DriveFile, type DriveContext, type DriveLocation } from "@aether/session/library/drive-api";
import { failedItems, runBatch, type BatchOutcome } from "./drive-batch";

export function DriveMove({
  files,
  context,
  organization,
  copy,
  onClose,
  onDone,
}: {
  files: DriveFile[];
  context: DriveContext;
  organization: string;
  copy: boolean;
  onClose: () => void;
  onDone: () => void;
}) {
  const [dest, setDest] = useState<DriveLocation>({
      organization,
      workspace: null,
      parent: null,
    }),
    [folders, setFolders] = useState<DriveFile[]>([]),
    [path, setPath] = useState<{ id: string; name: string }[]>([]),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  // The batch, its request IDs and per-item outcomes belong to this dialog: the
  // listing may refresh underneath it, and a retry must reuse the same IDs.
  const [batch] = useState(files);
  const [operations] = useState(() => new Map(files.map((f) => [f.id, crypto.randomUUID()])));
  const [outcome, setOutcome] = useState<BatchOutcome>({});
  const started = Object.keys(outcome).length > 0;
  const failed = failedItems(batch, outcome);
  useEffect(() => {
    let active = true;
    setFolders([]);
    setPath([]);
    setError("");
    void driveRequest<{ files: DriveFile[]; path: typeof path }>("list", {
      ...dest,
      view: dest.workspace ? "workspace" : "personal",
    })
      .then((r) => {
        if (!active) return;
        setFolders(
          r.files.filter(
            (f) =>
              f.kind === "folder" &&
              f.writable &&
              !batch.some((s) => s.id === f.id),
          ),
        );
        setPath(r.path);
      })
      .catch((e) => { if (active) setError(e.message); });
    return () => { active = false; };
  }, [dest, batch]);
  return (
    <Dialog
      open
      title={copy ? "Copy to" : "Move to"}
      onClose={onClose}
      actions={
        <>
          <Button onClick={onClose}>{started ? "Close" : "Cancel"}</Button>
          <Button
            primary
            disabled={busy}
            onClick={async () => {
              setBusy(true);
              setError("");
              const result = await runBatch(
                batch,
                operations,
                outcome,
                (file, operation_id) =>
                  driveRequest(copy ? "copy" : "move", {
                    id: file.id,
                    destination: dest,
                    expected_structure_revision: file.structure_revision,
                    ...(copy ? { expected_revision: file.revision } : {}),
                    operation_id,
                  }),
                setOutcome,
              );
              setBusy(false);
              onDone();
              const remaining = failedItems(batch, result);
              if (!remaining.length) onClose();
              else
                setError(
                  `${remaining.length} of ${batch.length} ${remaining.length === 1 ? "item was" : "items were"} not ${copy ? "copied" : "moved"}. ` +
                    "Retry sends only those, with the same request IDs, so nothing is done twice.",
                );
            }}
          >
            {started && failed.length ? `Retry ${failed.length} failed` : copy ? "Copy here" : "Move here"}
          </Button>
        </>
      }
    >
      <label>
        Organization
        <select
          aria-label="Destination organization"
          disabled={started}
          value={dest.organization}
          onChange={(e) =>
            setDest({
              organization: e.target.value,
              workspace: null,
              parent: null,
            })
          }
        >
          {context.organizations.map((o) => (
            <option key={o.id} value={o.id}>
              {o.name}
            </option>
          ))}
        </select>
      </label>
      <label>
        Destination
        <select
          aria-label="Destination library"
          disabled={started}
          value={dest.workspace ?? ""}
          onChange={(e) =>
            setDest({
              organization: dest.organization,
              workspace: e.target.value || null,
              parent: null,
            })
          }
        >
          <option value="">My files</option>
          {context.workspaces
            .filter(
              (w) =>
                w.organization === dest.organization && w.role !== "viewer",
            )
            .map((w) => (
              <option value={w.id} key={w.id}>
                {w.name}
              </option>
            ))}
        </select>
      </label>
      <nav className="drive-breadcrumb">
        <Button disabled={started} onClick={() => setDest({ ...dest, parent: null })}>Root</Button>
        {path.map((p) => (
          <Button key={p.id} disabled={started} onClick={() => setDest({ ...dest, parent: p.id })}>
            {p.name}
          </Button>
        ))}
      </nav>
      {folders.map((f) => (
        <button
          className="drive-folder-choice"
          key={f.id}
          disabled={started}
          onClick={() => setDest({ ...dest, parent: f.id })}
        >
          <AetherIcon name={fileTypeDefinition("folder").icon} />
          {f.name}
        </button>
      ))}
      {!folders.length && <p>No subfolders.</p>}
      {failed.length > 0 && (
        <ul className="drive-batch-failures" aria-label="Items not completed">
          {failed.map((f) => (
            <li key={f.id}>
              <strong>{f.name}</strong>: {outcome[f.id]}
            </li>
          ))}
        </ul>
      )}
      {error && <p role="alert">{error}</p>}
    </Dialog>
  );
}

