# DONE — everything reads as Aether: the Anima identifiers are gone

Jonathan's rule (2026-09-28): *"anima should be replaced with aether… anima
shouldn't exist or be referenced… eventually everything needs to read cleanly
as Aether."* **Closed 2026-09-29.** Kept as the record of what changed and why.

## The web UI (2026-09-28)

| Was | Is |
| --- | --- |
| `core/ui/src/anima-demo/` (the ported widget kit) | `core/ui/src/kit/` |
| `@aether/ui/anima-demo-widgets` | `@aether/ui/kit` |
| `aui-ad-*` classes, `data-anima-demo` | `aui-kit-*`, `data-aether-kit` |
| `AnimaShellProvider` / `useAnimaShell` / `AnimaShell` | `KitShellProvider` / `useKitShell` / `KitShell` |
| "Anima Studio Demo", `?demo=anima-demo` | "Aether Animation Mockup", `?demo=animation-mockup` |
| "Anima Studio", `?demo=anima-studio` | "Aether Animation Studio", `?demo=animation-studio` |
| `AnimaUIDev*`, `AnimaToolRibbon`, `AnimaNativeRibbon` | `UIDev*`, `UIDevToolRibbon`, `NativeRibbonCatalog` |
| specimen source `"anima"`, `aether.anima.*` keys | `"kit"`, `aether.animation-studio.*` (migrated once on read) |

Aether Map was the only product importing the kit and followed. Since
2026-09-29 it no longer imports it at all: the demo kit is used by the concept
apps alone.

## The Python engine (2026-09-29)

`animacore` → **`aether_animation`**, 82 modules, and every reference in 126
files: `pyproject.toml` (name, version attr, packages include, testpaths),
`core/host`, the examples, the templates, `aether-animation/Launcher`, and the
docs. `firmware/anima_firmware` → `firmware/aether_firmware`. Two stale
editable installs (`anima_core`, `anima_studio`) and the current one were
removed from `.venv` before `pip install -e .`.

**Why this name.** `aether_core` was Codex's 2026-08-01 recommendation, but on
2026-09-11 Jonathan made `@aether/core` **Aether CAD's** TypeScript engine, and
`dev/briefings/tasks/Aether_Core_Buildout.md` — the polyglot core this engine
would be extracted into — is paused. Two different "Aether Core" packages would
have been worse than the old name. `AGENTS.md` already places this engine in
the animation product's tier, so it takes that product's name. If the polyglot
core is ever resumed, this engine moves into it under whatever name that has.

**Verified:** 1329 Python tests and 3 skips, identical to the baseline taken
before the rename; ruff unchanged at its 45 pre-existing errors; the bridge
starts on `python -m aether_animation.httpbridge` and answers a real `POST
/rpc` with an engine protocol error, not a stub; 304 UI, 781 CAD, 469 Map and
all five product builds green.

## Left deliberately

`.anima`, `.character.anima` and `.scene.anima` remain the engine's on-disk
**file format**. Renaming a format is a compatibility decision about saved
documents, not a naming sweep, and nothing in the rule required it.

Dated handoff entries, STATUS history and the mailboxes keep their original
wording: they are records of what happened, and rewriting them would falsify
the log. Git history keeps the archived Swift sources.
