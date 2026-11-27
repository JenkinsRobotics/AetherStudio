#!/usr/bin/env node
// Home-shell layout guard.
//
// Every Aether app home is the shared ApplicationHome (core/ui), a two-column
// grid: a sidebar rail and the content beside it. The rail's width was once
// declared twice — a grid track and a width on the sidebar — and breakpoints
// moved only the track, so below 1100px the sidebar painted over the content by
// 35–55px (measured in Chrome at seven of nine widths, 2026-09).
//
// Now the sidebar alone owns its width: every multi-column track on the home
// grid must start with `auto`. This fails if a fixed rail track comes back,
// because the overlap is invisible until someone narrows a window.
// (Ported 2026-10-19 from the monorepo's studio/src/library.css, now removed.)
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const repoRoot = join(dirname(fileURLToPath(import.meta.url)), "..");
const file = join(repoRoot, "core/ui/src/ApplicationHome.css");
const css = readFileSync(file, "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
const problems = [];

for (const m of css.matchAll(/(\.aui-application-home[\w.-]*)\s*\{[^}]*?grid-template-columns:\s*([^;]+);/g)) {
  const tracks = m[2].trim().split(/\s+(?![^(]*\))/);
  if (tracks.length > 1 && tracks[0] !== "auto") {
    problems.push(`${m[1]} sets grid-template-columns: ${m[2].trim()} — the first track must be auto so the sidebar alone declares the rail width.`);
  }
}

if (problems.length) {
  for (const p of problems) console.error(`core/ui/src/ApplicationHome.css: ${p}`);
  process.exit(1);
}
console.log("Home shell: the sidebar rail declares its own width; the grid track follows it.");
