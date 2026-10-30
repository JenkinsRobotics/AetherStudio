# CAD native example history and shared editing — 2026-10-29

Installed CAD **alpha-0.1.56** from source `9beabf4`, retaining worker51. The
frontend fixes native assembly source-history presentation and source-Part
navigation. Saving a built-in example from a Part retains that Part editor.
Actual example archives and existing user documents were not rewritten.

The old assembly projection fabricated Import labels for native source Parts.
The archive audit found 12 examples, 158 Parts and 649 sketches/features with
zero import features. The corrected tree/history shows the real source records.
The example packaging gate now rejects imported substitutes.

Both browser modes passed on the final clean build with the installed worker:
three representative Parts authored from empty files through real live MCP;
and a saved Orion Part edited in the visible sketch UI, inspected/edited through
MCP, undone/redone through the keyboard, rebuilt and saved/reopened. The equipment
deck volumes changed from 2115.655307 to 2004.537175 to 2048.645136 mm³ with the
actual diameter changes. Home routes, explicit creation and standalone Home pass.

Final qualification reused immutable copies of the previously passing compiled
Studio browser fixture and automation CLI while another contributor built Studio.
It still ran the complete real browser test in private disposable PostgreSQL;
no test assertion was skipped. Binary hashes are in verification.json.

All 3577 installed frontend files match the qualified build. The LAN HTTPS
configuration, native binary, other app selections, worker/download selections
and stored document heads are unchanged. The active host is healthy. Source and
release evidence are local; nothing was pushed.

Remaining scope: this proves the tested author/edit workflows, not every CAD
operation. Many polygon outlines in the existing recipes use fixed constraints;
they are native sketches, but richer driving dimensions remain separate work.
See CAD's `dev/docs/reality/Example_Authoring_2026_10_29.md` for the source contract.

Private evidence: Studio `.verification/cad-native-examples-2026-10-29/`, CAD
`build/Example-Collection/native-history-*-final/host/`, and the CAD test logs
`.verification/example-source-*.log`. verification.json summarizes final checks.
