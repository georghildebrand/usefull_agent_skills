#!/usr/bin/env node
// Record a self-contained Markdy page (from build_html.mjs) as an animated GIF.
// The script moves the timeline frame by frame, so the result does not depend on machine speed.
//
// Usage: node record_gif.mjs <page.html> <out.gif> [--fps 8] [--width 1200] [--hold 2.5] [--chrome <path>]
//   --hold  seconds to keep the last frame, so a reader can take in the finished diagram.
// Needs: puppeteer-core (npm), a local Chrome or Chromium, and ffmpeg on PATH.
import { mkdtempSync, existsSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { execFileSync } from "node:child_process";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";

const args = process.argv.slice(2);
const opt = (name, def) => {
  const i = args.indexOf(`--${name}`);
  return i >= 0 ? args[i + 1] : def;
};
const positional = args.filter((a, i) => !a.startsWith("--") && !(i > 0 && args[i - 1].startsWith("--")));
if (positional.length < 2) {
  console.error("usage: record_gif.mjs <page.html> <out.gif> [--fps 8] [--width 1200] [--hold 2.5] [--chrome <path>]");
  process.exit(2);
}
const [pageFile, outFile] = positional;
const fps = Number(opt("fps", "8"));
const width = Number(opt("width", "1200"));
const hold = Number(opt("hold", "2.5"));

const candidates = [
  opt("chrome", ""),
  process.env.CHROME_PATH || "",
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  "/Applications/Chromium.app/Contents/MacOS/Chromium",
  "/usr/bin/google-chrome",
  "/usr/bin/chromium",
  "/usr/bin/chromium-browser",
].filter(Boolean);
const chrome = candidates.find((p) => existsSync(p));
if (!chrome) {
  console.error("no Chrome or Chromium found. Pass --chrome <path> or set CHROME_PATH.");
  process.exit(1);
}
const require = createRequire(join(process.cwd(), "noop.js"));
let puppeteer;
try {
  puppeteer = require("puppeteer-core");
} catch {
  console.error("missing package. Run: npm install --ignore-scripts puppeteer-core");
  process.exit(1);
}

const frames = mkdtempSync(join(tmpdir(), "markdy-frames-"));
const browser = await puppeteer.launch({ executablePath: chrome, headless: true, args: ["--force-prefers-color-scheme=light"] });
try {
  const page = await browser.newPage();
  await page.setViewport({ width, height: 800, deviceScaleFactor: 1 });
  await page.goto(pathToFileURL(resolve(pageFile)).href);
  await page.waitForFunction("window.__diagram && window.__diagram.duration() > 0", { timeout: 15000 });
  await page.evaluate("window.__diagram.pause()");
  const duration = await page.evaluate("window.__diagram.duration()");
  const stage = await page.$("#stage");
  const total = Math.ceil(duration * fps) + 1;
  for (let i = 0; i < total; i++) {
    const t = Math.min(duration, i / fps);
    await page.evaluate((s) => window.__diagram.seek(s), t);
    await new Promise((r) => setTimeout(r, 60));
    await stage.screenshot({ path: join(frames, `f${String(i).padStart(5, "0")}.png`) });
  }
  const holdFrames = Math.round(hold * fps);
  for (let j = 0; j < holdFrames; j++) {
    await stage.screenshot({ path: join(frames, `f${String(total + j).padStart(5, "0")}.png`) });
  }
  console.log(`captured ${total + holdFrames} frames for ${duration.toFixed(1)} s of animation`);
} finally {
  await browser.close();
}
// Two passes: build one colour palette for all frames, then encode with it.
const palette = join(frames, "palette.png");
execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-framerate", String(fps), "-i", join(frames, "f%05d.png"), "-vf", "palettegen=stats_mode=diff", palette]);
execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-framerate", String(fps), "-i", join(frames, "f%05d.png"), "-i", palette, "-lavfi", "paletteuse=dither=bayer:bayer_scale=5", "-loop", "0", outFile]);
console.log(`wrote ${outFile}`);
