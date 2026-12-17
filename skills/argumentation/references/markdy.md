# Rendering with Markdy

Markdy (markdy.com, MIT licence) turns a plain-text scene, written in
MarkdyScript, into an animated diagram in the browser. It was made for system
and architecture diagrams. This skill uses its flowchart layout, its step
blocks (`beat`) and its node kinds to draw an argument. The scripts were tested
with `@markdy/cli` 1.6.3.

You normally do not write MarkdyScript by hand: `scripts/argument_to_markdy.py`
writes the scene from the record. Read this file when you need to change a
scene or when a render fails.

## Setup

```bash
cd scripts
npm install --ignore-scripts      # @markdy/cli, esbuild, puppeteer-core, pinned in package.json
```

`--ignore-scripts` stops packages from running code during the install. The GIF
step also needs a local Chrome or Chromium and `ffmpeg` on the PATH.

Call the Markdy command-line tool through `node`. A shell function keeps the
commands short and works in bash and zsh (a variable that holds the whole
command does not work in zsh):

```bash
markdy() { node node_modules/@markdy/cli/dist/index.js "$@"; }
markdy --help
```

## The subset this skill uses

```markdy
scene "Should every team run its own search index?" theme=paper type=flowchart
layout BT

end T "Thesis: One shared index stores the documents; each team owns its ranking."
step R1 "Reason: Storage is the same work for every team."
state E1 "Evidence: Three teams store the same documents today. [documented]"
external O1 "Objection: One shared index is one point of failure."
policy A1 "Answer: The index runs with replicas in two regions. [planned]"

group support "Why it holds": R1 E1
group doubt "Objections and answers": O1 A1

beat thesis "The thesis":
  show T stagger=250ms
  glow T color=#2563eb

beat reasons "The reasons that carry it":
  show R1 stagger=250ms
  R1 -> T "because"
  glow R1 color=#16a34a

beat objections "The strongest objections":
  show O1 stagger=250ms
  O1 ~> T "but"
  glow O1 color=#f59e0b

player:
  playback:
    autoplay false
    loop false
  controls:
    seek true
    speed true
  interaction:
    click_to_play true
  chrome:
    badge false
    progress boundary
```

- `scene "<title>" theme=<name> type=flowchart`, then `layout BT` on its own
  line. `BT` (bottom to top) puts the thesis at the top, because every arrow
  points toward it. `LR` puts the thesis at the right; the diagram is then tall
  and narrow, which reads better in a document column.
- A node is `<kind> <Id> "<label>"`. The id is one token of letters and digits.
  The label is in double quotes; long labels wrap by themselves.
- `group <id> "<label>": <Id> <Id>` draws a labelled frame around its members,
  all on one line.
- A `beat <id> "<caption>":` block is one step. Its lines are indented by two
  spaces. The caption is shown while the step plays.
- Inside a beat: `show <Ids>` reveals nodes, a flow line draws an arrow,
  `glow <Ids> color=<hex>` highlights, `focus <Id>` pulses one node.
- Flow operators: `->` solid arrow, which also decides the layout rank; `~>`
  dotted arrow; `<-` a return arrow that does not affect the layout; `--` a
  plain line.
- The `player:` block sets autoplay, loop, which controls are shown, and the
  progress bar. `badge false` hides the "Powered by Markdy" link.

## Roles to node kinds

Markdy has no argument node kinds, so the generator borrows kinds whose shape or
icon differs, and writes the role word into the label.

| Role | Kind | Looks like | Arrow to its target |
|---|---|---|---|
| thesis | `end` | pill | |
| reason | `step` | card | `->` "because" |
| warrant | `panel` | card | `->` "since" |
| evidence | `state` | card | `->` "shown by" |
| example | `optional` | card | `->` "for example" |
| objection | `external` | card with a graph icon | `~>` "but" or "unless" |
| answer | `policy` | card with a shield icon | `->` "answer" |
| test | `test` | card with a list icon | `~>` "test" |

## Outputs

| Command | Result | Use |
|---|---|---|
| `markdy lint x.markdy` | syntax check | always, before rendering |
| `markdy verify x.markdy` | layout and legibility checks | when the diagram is large |
| `markdy render x.markdy --out x.svg --no-open` | still SVG of the end state | print, fallback picture |
| `node build_html.mjs x.markdy x.html` | one HTML page with the renderer inside | share or embed the animation |
| `node build_html.mjs x.markdy x.html --fragment` | the same without the `<html>` skeleton | hosts that wrap the page themselves |
| `node record_gif.mjs x.html x.gif` | animated GIF | documents, chat, slides |

To view an SVG as an image in a tool that only reads PNG, convert it, for
example with `rsvg-convert -w 1400 x.svg -o x.png`.

`record_gif.mjs` does not record the screen in real time. It pauses the
animation, moves the timeline forward one frame at a time (`seek`), and takes a
picture of each frame. The result is the same on a slow and on a fast machine.
Options: `--fps` (default 8), `--width` (default 1200), `--hold` (seconds on the
last frame, default 2.5), `--chrome <path>`.

## Pitfalls found in practice

- **`npx markdy` and `node_modules/.bin/markdy` can exit without any output.**
  In version 1.6.3 the command did nothing when started through the symlink in
  `.bin`. Start the file itself: `node node_modules/@markdy/cli/dist/index.js`.
- **`markdy render --offline` gives a still picture.** The page has no script
  and nothing moves. Use `build_html.mjs` for an animation that works offline.
- **`markdy render --out x.html` without `--offline` needs the internet.** The
  page imports the renderer from a public module server at load time. It fails
  behind a firewall and on hosts that restrict script sources.
- **Flow lines outside a beat are not drawn.** Every arrow lives in a beat.
- **`->` from an answer back to the thesis can collapse the layout.** `->`
  decides rank. Keep all `->` arrows pointing toward the thesis; use `~>` for
  attacks and tests.
- **Only these cues exist:** `show`, `hide`, `frame`, `glow`, `focus`, `use`,
  and `&` to run two cues together. Names such as `pulse` or `dim` appear in
  some pages of the documentation and are rejected in others; do not use them.
- **No curly braces, no multi-line group bodies, no spaces in ids, no unquoted
  labels with spaces.**
- **A double quote inside a label ends the label.** The generator rejects it.
- **Avoid `frame ... zoom` on routine steps.** A moving camera makes it harder
  to keep the overview.
- **The share control puts the scene text into a link to the vendor's
  playground.** Leave `share` off for anything that is not public.
- **The documentation pages disagree with each other** on the list of themes,
  operators and versions. When in doubt, run `markdy lint`.

## Why bundle the renderer

`build_html.mjs` uses esbuild to pack `@markdy/renderer-dom` and its parser into
one script and writes that script, the scene text and a small start-up call into
a single HTML file of about 340 kB. The page makes no network request. It
exposes the diagram as `window.__diagram` with `play()`, `pause()`,
`seek(seconds)` and `duration()`, which is what `record_gif.mjs` drives.
