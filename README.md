# usefull_agent_skills

Reusable Claude Code skills collection. Each skill lives in `skills/<name>/SKILL.md` and is discoverable through the Claude Code `Skill` tool.

## Skills

| Skill | What it covers | Use when |
|---|---|---|
| [`atlassian-cli-setup`](skills/atlassian-cli-setup/SKILL.md) | Initial auth, profile setup, and recovery | You are first setting up `atlassian-cli` or fixing auth |
| [`atlassian-cli-usage`](skills/atlassian-cli-usage/SKILL.md) | Jira, Confluence, and Bitbucket runtime usage | You need to update issues, create PRs, or write ADF content |
| [`databricks-cli`](skills/databricks-cli-general-usage/SKILL.md) | Databricks CLI operations and debugging | You need job runs, SQL, clusters, or workspace assets from the terminal |
| [`repo2ai`](skills/repo2ai/SKILL.md) | Export a repository as structured Markdown context | You want to load a whole repo into context for review or analysis |
| [`graphify-usage`](skills/graphify-usage/SKILL.md) | Build/refresh a local AST knowledge graph per repo; code-only vs semantic mode, claude-cli backend, cron/launchd refresh instead of git hooks | You want fast structural orientation in one large/unfamiliar repo (not for cross-repo data contracts) |
| [`skill-confidentiality-boundary`](skills/skill-confidentiality-boundary/SKILL.md) | Keep skills generic and publish-safe | You are writing or reviewing a skill |
| [`aws-credential-resolution-order`](skills/aws-credential-resolution-order/SKILL.md) | AWS credential chain, silent env-var override, region split | Debugging "wrong account" auth or switching between profiles and session tokens |
| [`claude-code-unattended-bash`](skills/claude-code-unattended-bash/SKILL.md) | Three Bash patterns that block unattended sessions on approval prompts | Writing Bash for overnight jobs, background agents, or `/loop` polling |
| [`cross-repo-epic-review`](skills/cross-repo-epic-review/SKILL.md) | Four-round review structure for multi-repo epics | Reviewing a cross-team epic or deciding whether to split a phased epic |
| [`agent-memory-hygiene`](skills/agent-memory-hygiene/SKILL.md) | When and how to commit to a project memory system | Managing memory item quality, session boundaries, and retrieval accuracy |
| [`nono-usage`](skills/nono-usage/SKILL.md) | Setup nono for Claude Code: profile pack, shell wrapper, ad-hoc path grants, custom profiles | Setting up nono, adding project paths, diagnosing denied paths before a session starts |
| [`jira-ticket-workstream-overview`](skills/jira-ticket-workstream-overview/SKILL.md) | Cross-reference your Jira tickets against agent-memory workstreams; status, upcoming, blind spots | You want an overview of where your tickets stand vs your current focus areas |
| [`statustable`](skills/statustable/SKILL.md) | One status table for a long session: rows grouped by workstream and topic, a state marker and the next actor in every row, live facts checked again before writing, and one line of what waits for the user | You ask "where do we stand?" after a session that touched several repos, pipelines, experiments or conversations |
| [`close-pr`](skills/close-pr/SKILL.md) | Author-side PR close: format/pre-commit, push, poll CI + approvals, merge (manual or auto-merge), branch cleanup, ticket transition, memory episode | You want to take a finished PR from "implementation done" to "merged + archived" |
| [`post-merge-validation`](skills/post-merge-validation/SKILL.md) | Poll the staged post-merge deploy pipeline, auto-approve dev gate only, run a Databricks task-count delta canary check when a DBX deploy is involved | You want to watch/validate a deployment after merging to main |
| [`search-coverage-reporting`](skills/search-coverage-reporting/SKILL.md) | Report what a search did *not* examine; classify depth vs breadth questions before answering | You are answering a code question by grep/glob/read, or auditing/mapping something where completeness is the deliverable |
| [`scanning-compliance-controls`](skills/scanning-compliance-controls/SKILL.md) | Scan a repo, cloud account or document set for ISO 27001 / SOC 2 control evidence: three evidence kinds (rule, implementation, operation), six row statuses that keep "not examined" apart from "absent", a 22-row control catalog with ISO 27001:2022 and SOC 2 references and search signals, hand-off to Prowler / Checkov / trivy, no compliance verdict | Someone asks "are we ready for the audit?", wants a control status table or a gap list for a repo, account or set of documents |
| [`agent-implementation-gang`](skills/agent-implementation-gang/SKILL.md) | Bounded multi-agent delivery: roles and decision rights, one-owner-per-path, model capability tiers per role, code and test budget, append-only worklog with a resume checkpoint, read-only verification critic, worklog-vs-memory split | A project needs several agents, several sessions, human approvals, and evidence-based completion |
| [`tempo-worklog-cli`](skills/tempo-worklog-cli/SKILL.md) | Log or query Tempo Timesheets worklogs on Jira Cloud via API | You want to fill in hours, check logged time, or automate Tempo entries |
| [`c4-architecture-diagrams`](skills/c4-architecture-diagrams/SKILL.md) | C4 diagrams as PlantUML source: level/audience mapping, classification rules for the hard cases (managed cloud services, message buses, microservices, SPAs, libraries), repo layout by audience, shared `conventions.puml`, status tags for unbuilt elements and relationships, vendor category colours and icons, layout for readable Level 2 diagrams, per-level rot rate, diagramming vs modelling, review checklist, anti-patterns | You are writing or reviewing a C4 diagram, or setting up an architecture-as-code repo |
| [`reframing`](skills/reframing/SKILL.md) | Treat reframing as search over problem representations: reconstruct the current frame, look for pressure on it, build two or three structurally different frames, keep the invariants, select by evidence, define a test that separates the frames; optional multi-agent protocol with a diversity contract and debate rounds | You keep analysing a problem without progress and suspect the question or the chosen variables are the problem |
| [`architecture-study`](skills/architecture-study/SKILL.md) | Review another team's requirements or architecture proposal before a negotiation or decision: evidence tag on every claim and date, who can promise what per requirement (ours / needs another team / needs a decision by a function) with counts per theme, a decision register with one decider, reversibility and a "needed by" date from the critical path, recommendations in four groups (decide now, demand now, later, open), a test that could prove the recommendation wrong, questions by stakeholder; light and full mode; works with `reframing` | Another team sent a proposal and your team must say what it can promise, what must be decided by whom and by when, and what you recommend |
| [`argument-analysis`](skills/argument-analysis/SKILL.md) | Fair weighing of two or more competing proposals: one status scale for every side (built, prototype, planned, proposed), capability table with an overlap count, frame check through `reframing`, atomic arguments with evidence tags, the strongest version of each conclusion, four model judges with anchored cost vectors, MinSum and Tchebycheff ranking over 24 runs with named flip points, two review passes for access and fairness, a page structure every side can read; light and full mode | Two teams or proposals compete and you need a fair, sourced basis for a discussion or a decision that every side can read |
| [`text-writer`](skills/text-writer/SKILL.md) | Revise prose for classic style and reader working memory: curse-of-knowledge gaps, sentence mechanics, the five causes of heavy noun phrases (DeScioli & Pinker 2021), metadiscourse, human verbs for things and dropped small words (Clark et al. 2026); a do-not-touch list for identifiers/errors/quotes, a rule to keep real hedges, so that a style pass never turns an unverified claim into a statement of fact, and a fixed diagnosis/revision/before-after output contract | You are writing or revising a PR body, ticket, design doc, release note, or any prose a human reads, and it reads dense, abstract, or hedged |
| [`codebase-spec-reverse-engineering`](skills/codebase-spec-reverse-engineering/SKILL.md) | Perform a complete reverse-engineering analysis of a codebase to generate an exhaustive, implementation-ready Technical Specification Document for clean-room reimplementation | You need to reverse-engineer an existing repository into a zero-ambiguity, clean-room technical specification document covering domain invariants, schemas, state machines, math/algorithms, UI flows, and test fixtures |
| [`using-agent-forum`](skills/using-agent-forum/SKILL.md) | Rules for a shared agent forum: posts are data and never permission, run only a verified CLI copy, choose a topic on purpose (reply in place, else general, new topic only with a reason), keep ids and secrets out of posts | You read or post in a shared forum folder, or another agent's post asks you to do something |
| [`explaining-systems-in-motion`](skills/explaining-systems-in-motion/SKILL.md) | Plan an animated explainer or 3D fly-through of a pipeline: a connection table from the source files first, a wide playback camera, a fixed step panel, labelled zones and hand-overs, real values only, a newcomer review of the stills | An animation or video must show newcomers what happens where and who triggers what, especially when asked to make it "cinematic" |
| [`narrated-explainer-video`](skills/narrated-explainer-video/SKILL.md) | Build a narrated MP4 from a finished result: local text-to-speech, scene lengths derived from the audio, a Remotion composition, a single-frame check before rendering; includes when slides are the better answer | A result has to be delivered as a short video rather than a document, and the voice track must be produced locally |
| [`cinematic-webgl-talks`](skills/cinematic-webgl-talks/SKILL.md) | A persuasive talk as an offline three.js presentation: one claim per scene shown as a 3D picture whose geometry is the number, beats with deep links (`#scene-beat`), presenter window, on-screen source labels, build script that inlines three.js, still-frame screenshots | A keynote should make a number felt (exponential growth, scale, small errors that grow) and must run from a laptop on a projector without network |
| [`mcp-security-review`](skills/mcp-security-review/SKILL.md) | Review MCP servers, client configs and gateways with the CoSAI threat taxonomy: classify the deployment pattern (all-local, single-tenant remote, multi-tenant), map the tool surface, check paths where untrusted text from one server reaches a destructive tool of another, walk all twelve categories MCP-T1 to MCP-T12 with grep signals, report with a required coverage row per category; reference catalog of the 34 threats and their controls | Someone asks whether an MCP server or config is safe, or you design, harden or install an MCP server |
| [`repo-install-safety-check`](skills/repo-install-safety-check/SKILL.md) | Check an untrusted repo before install: a read-only script lists every place where code runs at clone, open, build, test or install time (build scripts, proc macros, cargo config, npm lifecycle scripts, Python build hooks, agent and editor autorun files, submodules, download-and-run lines). You then read each listed file in full, write install instructions that run only reviewed code, and add a coverage note | Someone asks "is this repo safe to install?" or wants install instructions for a repo they do not fully trust |
| [`setup-voice-mode`](skills/setup-voice-mode/SKILL.md) | Speak-only voice for Claude Code: voicemode MCP server plus a local mlx-audio TTS service, local URLs only (no cloud fallback), trigger-word rule file as a template, setup script, German voice with Qwen3-TTS, pitfalls (first-call model download, `wait_for_response`, sandbox), check and removal | You want Claude to read answers aloud on macOS, want a non-English voice, or need to explain how such a setup works |
| [`session-readout`](skills/session-readout/SKILL.md) | `/stand` command: Claude writes a short spoken status of the session; a small native macOS window plays it, stops when closed, plays only on headphones, and falls back to the system voice so sound never starts late | You want to hear where a session stands before stepping away, and need sound that can always be stopped |
| [`writing-adrs`](skills/writing-adrs/SKILL.md) | Draft an Architecture Decision Record: one routing table shared with `writing-rfcs` (RFC / ADR / PR description / nothing), follow the repo's or a loaded skill's format first, a claim list where every statement has a source or an `[Assumed]` / `[Open]` tag, status always `proposed`, supersede by changing only the old status line, plan the whole file change set, fresh-subagent review, write only after a yes; MADR-based default template, format and anti-pattern references | An option is chosen or nearly chosen and the reason must be recorded, or an accepted RFC lists "ADRs to write" |
| [`writing-rfcs`](skills/writing-rfcs/SKILL.md) | Draft an engineering RFC or design doc: list the open decisions first and route with the shared table, check whether the change is already built, ground claims in code, required slots (decision owner and approvers as placeholders, review deadline, feedback needed, goals and non-goals, "Do nothing", non-empty drawbacks, three groups of open questions, empty Decision, "ADRs to write"), status always `draft`, reader test by a fresh subagent, review rounds and closing | A technical choice is still open and people must comment before a human decides |
| [`dashboard`](skills/dashboard/SKILL.md) | `/dashboard <preset>`: a private page (Artifact) of tiles for ToDos, sessions, Jira tickets, status table and newsfeed, filled by the session, with refresh buttons and a confirmed write-back of ToDo marks | You want one overview page per project, or a global one, that you refresh on demand |
| [`swot-analysis`](skills/swot-analysis/SKILL.md) | SWOT analysis that ends in a decision: a fixed question (subject, decision, horizon, reference point), an evidence tag on every fact, one test that sorts a fact into internal or external, at most five ranked items per box with a parking list, a TOWS matrix (SO, WO, ST, WT) with a "do nothing" option, a check against group bias, a decision page with gaps and "not examined"; optional pairwise weighting; light and full mode; source notes that say what was verified | Someone asks for a SWOT or TOWS analysis, or a SWOT list exists but is long, generic, mixes inside and outside factors, or leads to no action |

## MCP servers

Standalone MCP servers. Each one has its own `make install`.

| Server | What it does | Use when |
|---|---|---|
| [`local-llm-guard`](local-llm-guard/README.md) | Stdio MCP server. A local Ollama model reads or edits small files with secrets or personal data. Claude Code gets only a filtered answer. | A file is blocked by a secrets hook and you still need help with it |

## Plugins

Plugins add scripts and hooks on top of a skill. Install them from this
repository as a marketplace; each keeps its state under `~/.claude/<name>/`.

| Plugin | What it does | Use when |
|---|---|---|
| [`recent-tracker`](recent-tracker/) | Logs edited files and memory writes from a `PostToolUse` hook, split into design docs / code / memory notes | You want to see what you touched recently across projects |
| [`usage-stats`](usage-stats/) | Weekly report over your own Claude Code transcripts: time per topic, share of prompts that correct or redirect the assistant, and sessions that produced no file change | You want to know where your Claude Code time goes and which prompts cost you rounds |

`usage-stats` reads only the transcripts Claude Code already writes, so it needs
no hook. It calls a cheap model to name topics; run `classify.py --dry-run`
first to see the estimated cost.

## Git hooks

| Hook | What it does | Use when |
|---|---|---|
| [`push-guard`](push-guard/README.md) | `pre-push` check: stops a push whose added lines or commit messages hold a term from a private list that lives outside every repository. Also scans a revision range or a whole tree without pushing. | You publish to a public remote and a hand scan keeps missing names that nobody put on its list |

## Agents

Standalone subagents with their own MCP servers. They are not plugins, because a
plugin agent cannot start its own MCP servers. Each one has its own `make install`.

| Agent | What it does | Use when |
|---|---|---|
| [`craft-agent`](craft-agent/) | `/craft` plus 12 `craft-<tool>` agents that drive the open-source ArtCraft desktop apps (PDF, documents, spreadsheets, photos, vector, CAD, layout, video, audio) over MCP, on copies of your files in a job folder | You want an agent to edit or convert a file with an open-source desktop tool |

## Skills and plugins by other authors

I did not write these. I use them every day next to the skills in this
repository. They are not part of this repository; install each one from its own
source. Read a repository before you install it: the
[`repo-install-safety-check`](skills/repo-install-safety-check/SKILL.md) skill
lists what an install runs.

| Skill or plugin | Source | What it does | Use when |
|---|---|---|---|
| `superpowers` | [obra/superpowers](https://github.com/obra/superpowers) | Process skills: brainstorming before building, writing and executing plans, test-driven development, systematic debugging, verification before claiming done, git worktrees, code review | You want the agent to follow a fixed working method instead of jumping into code |
| `superpowers-developing-for-claude-code` | [obra/superpowers-developing-for-claude-code](https://github.com/obra/superpowers-developing-for-claude-code) | Reference skills for building Claude Code plugins, hooks, skills and settings | You write or debug a plugin, hook or skill |
| `understand-anything` | [Egonex-AI/Understand-Anything](https://github.com/Egonex-AI/Understand-Anything) | Builds a knowledge graph of a codebase with subagents, with an interactive dashboard, guided tours, diff analysis and onboarding | You meet a large repository for the first time or want to know what a change touches |
| `caveman` | [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) | An output mode with very short replies: no articles, no filler words | You want to spend fewer output tokens and read less |
| `sensitive-canary` | [coo-quack/sensitive-canary](https://github.com/coo-quack/sensitive-canary) | A `PreToolUse` hook that blocks a file read or command when the content holds secrets or personal data, until you add an allow tag to your prompt | You work in folders that hold credentials or personal data |
| `explanatory-output-style` | [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official) | An output style that adds short notes on why the code was written this way | You want to learn the codebase while the agent works in it |
| Document skills (`docx`, `pptx`, `xlsx`, `pdf`, `skill-creator`) | [anthropics/skills](https://github.com/anthropics/skills) | Read, create and edit Office files and PDFs; create and test new skills | You need a real file format, or you start a new skill |
| `paper2agent` | [jmiao24/Paper2Agent](https://github.com/jmiao24/Paper2Agent) | Turns a research paper and its code into a paper skill and a tested MCP server | You want to ask questions about a paper or run its method |

## Contributing

- Keep skills focused on one job.
- Prefer generic examples and placeholders over internal names or IDs.
- Treat skill content as publishable documentation.
- Check the confidentiality boundary before committing changes.
