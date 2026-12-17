#!/usr/bin/env node
// Build one self-contained HTML page that plays a MarkdyScript scene.
// The Markdy renderer is bundled into the page, so the page needs no network.
//
// Usage: node build_html.mjs <scene.markdy> <out.html> [--title "Page title"] [--fragment]
//   --fragment  write only <title>, <style>, <div> and <script> (no <html> skeleton),
//               for hosts that wrap the page themselves.
import { readFileSync, writeFileSync, existsSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname, basename } from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const args = process.argv.slice(2);
const flags = new Set(args.filter((a) => a.startsWith("--") && a !== "--title"));
const titleAt = args.indexOf("--title");
const positional = args.filter((a, i) => !a.startsWith("--") && (titleAt < 0 || i !== titleAt + 1));
if (positional.length < 2) {
  console.error('usage: build_html.mjs <scene.markdy> <out.html> [--title "..."] [--fragment]');
  process.exit(2);
}
const [sceneFile, outFile] = positional;
const title = titleAt >= 0 ? args[titleAt + 1] : basename(sceneFile).replace(/\.markdy$/, "");
const code = readFileSync(sceneFile, "utf8");

// Resolve the packages from the directory where the command runs (node_modules there).
const require = createRequire(join(process.cwd(), "noop.js"));
let esbuild;
try {
  esbuild = require("esbuild");
  if (!existsSync(join(process.cwd(), "node_modules", "@markdy", "renderer-dom"))) throw new Error("no renderer");
} catch {
  console.error("missing packages. Run: npm install --ignore-scripts @markdy/cli esbuild");
  process.exit(1);
}

const work = mkdtempSync(join(tmpdir(), "markdy-bundle-"));
const entry = join(work, "entry.mjs");
writeFileSync(
  entry,
  'import { createDiagram } from "@markdy/renderer-dom";\n' +
    "window.MarkdyRender = (container, code, opts) => createDiagram(Object.assign({ container, code }, opts || {}));\n",
);
const bundleFile = join(work, "bundle.js");
esbuild.buildSync({
  entryPoints: [entry],
  bundle: true,
  format: "iife",
  minify: true,
  outfile: bundleFile,
  nodePaths: [join(process.cwd(), "node_modules")],
  logLevel: "error",
});
// "</script" inside the bundle or the scene would end the inline script early.
const safe = (s) => s.replace(/<\/script/gi, "<\\/script");
const bundle = safe(readFileSync(bundleFile, "utf8"));
const codeJson = safe(JSON.stringify(code));

const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const body = `<title>${esc(title)}</title>
<style>
:root{--bg:#f6f8fc;--ink:#0f1c2e}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#0d1117;--ink:#e6edf3;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#0d1117;--ink:#e6edf3;color-scheme:dark}
body{margin:0;background:var(--bg);color:var(--ink);font-family:system-ui,-apple-system,"Segoe UI",sans-serif}
#stage{max-width:1280px;margin:0 auto;padding:16px}
#err{color:#b3261e;font:14px/1.4 ui-monospace,monospace;white-space:pre-wrap;padding:0 16px}
</style>
<div id="stage"></div>
<div id="err"></div>
<script>${bundle}</script>
<script>
(function () {
  var code = ${codeJson};
  try {
    window.__diagram = window.MarkdyRender(document.getElementById("stage"), code, {
      onWarning: function (w) {
        document.getElementById("err").textContent += "line " + w.line + ": " + w.message + "\\n";
      },
    });
  } catch (e) {
    document.getElementById("err").textContent = String(e && e.message ? e.message : e);
  }
})();
</script>
`;
const page = flags.has("--fragment")
  ? body
  : `<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n</head>\n<body>\n${body}</body>\n</html>\n`;
writeFileSync(outFile, page);
console.log(`wrote ${outFile} (${Math.round(page.length / 1024)} kB, no network needed)`);
