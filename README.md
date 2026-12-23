# brain-kit

A persistent memory + consolidation layer for Claude Code (and other agent CLIs).

Your agent forgets everything between sessions, and compaction eats the middle of the ones that
run long. brain-kit gives it a memory made of plain markdown notes you can read, edit and grep:
decisions, rejected options and lessons, stored in a vault on your own disk. On every prompt a
BM25 pass runs over that vault and injects the handful of notes closest to what you just asked,
so the session starts from what you already worked out instead of re-deriving it. Notes carry a
`weight:` tag and a date, so canon outranks routine and an old undated-importance note fades
instead of crowding out this week's decision. A note whose name says it summarises (a hub, a
handover, a closing note, a compact snapshot) never weighs more than `hub`, whatever its tag says,
so a summary page cannot outrank the notes it summarises.

Two more pieces close the loop. Before a compaction, a hook writes a deterministic snapshot of
the last messages to a drafts folder that is deliberately excluded from retrieval - if the
model-written summary loses something, the raw text is still there. And a consolidation pass
collects a window of decision records, finds the older notes each one might have superseded, and
produces a **proposal**: distil this into knowledge, mark that one superseded, these two
contradict each other. A human approves; nothing is applied on its own. All of it runs locally.
No API key, no cloud, nothing leaves the machine - BM25 retrieval is pure Python with no model at
all, and the semantic layer runs BGE-M3 on your CPU.

## Requirements

- **On a Mac, install Python 3.10 or newer first.** macOS ships Python 3.9, and `setup.sh` stops at once with a
  message when it finds nothing newer: get it from [python.org](https://www.python.org/downloads/macos/) or, with
  Homebrew, `brew install python@3.12`. Tested on a real Mac (macOS 27.2, Apple silicon, 11 November 2026): with
  Homebrew Python the default `./setup.sh` finished in 78 s, embedding model included (5.5 GB on disk), and in a
  real Claude Code session every hook ran without an error. The 1.7.0 tree was run there again without the model
  download: install in 2 s, `scripts/install-check.sh` five of five, all 20 hook entries exit code 0 on payloads
  written by hand. The 1.8.0 tree was run there the same way on 12 November 2026 (`--no-embed`): install in 1 s,
  five of five, all 20 hook entries exit code 0 with empty stderr. The 1.9.0 tree was run there on 30 November 2026
  (macOS 27.2.1, `--no-embed`): install in 1 s, five of five, and the six prompt hooks exit code 0 with empty stderr
  over three prompts of one session.
- **On Windows, follow [`docs/WINDOWS.md`](docs/WINDOWS.md).** The kit installs natively in Git Bash (Git for
  Windows), the shell Claude Code runs its hooks in; WSL is not needed. It needs Git for Windows, Python 3.10 or
  newer, jq and, for the full install, the Microsoft Visual C++ runtime, each one `winget install` away. That page
  is written so that a model can do the whole install by reading it: every step has a check, the healthy output
  and the fix. Tested on a clean Windows 11 machine with 4 GB of memory (11 November 2026): `./setup.sh
  --yes-defaults` finished with no manual step in 24 minutes (10 of them downloads, 14 the first load of the
  embedding model), and with tool payloads that spell the path the Windows way the write hooks reported and
  indexed every test note. The commands of that page were then run as written, from CMD, on a fresh clone:
  `--no-embed` install and `scripts/install-check.sh`, five of five checks, 70 seconds in all. In a real Claude
  Code session on that machine (2.1.318) every hook answered with exit code 0 and an empty stderr: prompt, Read,
  Write, manual compaction and the prompt after it. The write got the orphan report and the index line, the
  compaction left its snapshot and the pointer to it. Three parts are not available on Windows: self-compact (it
  needs tmux), the session-bound instance identity that lets two named sessions share one folder, and a service
  recipe for the dense recall daemon. Recall, the index, the write hooks, the compaction snapshot and expectation
  memory work as on a Mac.
- Python >= 3.10 with its `venv` module (on Debian and Ubuntu that is the separate `python3-venv`
  package: `sudo apt install python3-venv`), `jq`, and bash - the hooks and scripts are bash scripts;
  macOS's own `/bin/bash` 3.2 is enough. **macOS ships Python 3.9, which is too old:** install 3.10 or newer
  from [python.org](https://www.python.org/downloads/macos/) (the `.pkg` installer puts `python3.12` on PATH) or,
  if you use Homebrew, `brew install python@3.12`; `jq` comes from `brew install jq` or the
  [jq download page](https://jqlang.github.io/jq/download/). Measured on a stock Mac (no Homebrew): the installer
  stops at the Python check within 0.2 s and writes nothing; with a 3.12 interpreter first on PATH the same tree
  installs cleanly in 1.3 s. macOS, Linux and Windows (Git Bash) tested.
- **BGE-M3 (`BAAI/bge-m3`) is required for the full kit.** `setup.sh` installs
  `sentence-transformers` + `torch` into `<BRAIN_ROOT>/.venv` and the first embed run downloads
  the model (once, from Hugging Face; offline afterwards). It powers the embed hook, the
  duplicate check on write, `brain_search.py`, and the hybrid recall daemon
  (`docs/DENSE_RECALL.md`) - the configuration we measured best (BM25 hit@1 0.80 -> hybrid 0.87).
  **Disk: about 13 GB**, measured on a clean Ubuntu 24.04 install: the venv 5.8 GB (3.2 GB of it the
  CUDA libraries the default Linux torch wheel brings), the Hugging Face cache 4.3 GB, pip's download
  cache 2.9 GB. Memory peaked at 3.35 GB during that install; budget ~3 GB RAM if you run the daemon
  resident. On a Linux machine without an NVIDIA GPU, put the CPU build of torch into the venv before
  running `setup.sh` (it reuses an existing venv) and the 3.2 GB of `nvidia-*` packages and the 0.9 GB
  `triton` package are never downloaded:
  `python3 -m venv ~/brain/.venv && ~/brain/.venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cpu`
- `./setup.sh --no-embed` is the fallback for machines that cannot carry the model: BM25 recall,
  focus injection, compact snapshots and consolidation still work; embedding, dedup-on-write and
  dense recall stay off. It is a degraded mode, not the recommended one.
- Optional: Obsidian. The vault is plain markdown with `[[wikilinks]]`; graph view and backlinks
  make orphan notes and missing links visible at a glance.

## Quick start

```bash
git clone https://github.com/layersistem/brain-kit && cd brain-kit
./setup.sh                       # or: ./setup.sh --no-embed   (BM25 only, no model download)
BRAIN_ROOT=~/brain python3 ~/brain/scripts/brain_bm25.py "example decision" 3
```

On Windows run these in Git Bash and use `python` where a line says `python3`; the full walk-through is
[`docs/WINDOWS.md`](docs/WINDOWS.md). On any system, `bash ~/brain/scripts/install-check.sh` then tells you in five
lines whether the hooks do their work: it writes a test note, hands the hooks a real payload and removes the note.

Restart your agent session afterwards so the hooks load. `--minimal` wires 16 of the 23 hook entries:
everything except the vault hygiene check (`postwrite-check.sh`), the observation stream
(`observe-mutations.sh`), the two word gate hooks (`word-gate-prompt.sh`, `word-gate-tool.sh`; 1.9.5) and the three
Stop gates, and it skips the consolidation skill. The choice is
written to `brain-kit.env` as `BRAIN_PROFILE`, so a later `./setup.sh` keeps it; `--full` switches back. The
`five-gates` skill installs in both profiles, caveman in either unless you say no. Then run the dense-recall daemon as a service
(recommended, `docs/DENSE_RECALL.md`) - recall is hybrid the moment it is up, BM25-only until then.

## Model-first install

You do not have to run any of this yourself. Open Claude Code in the cloned folder and paste
[`INTRO_PROMPT.md`](INTRO_PROMPT.md) into it. It has two tracks - a fresh project and an
existing one with notes you already keep - and the model runs the installer, verifies the hooks
landed in `settings.json`, checks that recall answers a query, and reports back in five lines.

## What the installer asks, and what it installs on its own

`setup.sh` asks up to seven questions before installing: three paths (brain root, agent config dir, and the
project dir whose `.claude/settings.json` and `CLAUDE.md` take the opt-ins), the three opt-ins below, and the
desk ledger repos (an empty answer skips the ledger); a `y` to self-compact also asks for the tmux session name.
An empty answer takes the default shown in brackets (the window: auto, nothing written; self-compact: no;
caveman: yes since 1.8.0), and so does a non-interactive run (stdin not a terminal) without the matching flag.
The three opt-ins:

```
Context window for the warnings and auto-compact: 'auto' uses the model's own window, a number of tokens
narrows it (written to the project's .claude/settings.json) [auto]:
Install self-compact (requires tmux; the agent compacts itself at the hard threshold)? [y/N]
Install the caveman skill? The agent then answers in compressed prose (about 65-75% fewer output tokens)
in every session of every project - it is a user-level skill. [Y/n]
```

The first, when you give a number, writes it into `<project>/.claude/settings.json` (`env`) as
`CLAUDE_CODE_AUTO_COMPACT_WINDOW`, where both Claude Code and the context hook read it. `auto` writes
nothing: the context hook then uses the model's own window (200k, or 1M for a model id ending in
`[1m]`) and clips any configured window to it (1.2.0; 1.1.x suggested 500000, more than a 200k model's
whole window, so its warnings could never fire there). The
second makes the agent compact its own session at the hard threshold: it writes the tmux session name to
`<project>/.claude/self-compact-session`, appends a short block to the project's `CLAUDE.md`, and turns
the context hook's hard line into a "self-compact now" order (`docs/self-compact.md`). The project is
`--project=DIR`, else `CLAUDE_PROJECT_DIR`, else the directory you run from. For CI and scripts:
`--context-window=<N|auto>`, `--self-compact=<session|no>`, `--caveman=<yes|no>`, `--yes-defaults` (every
question takes its default, no prompt). `scripts/update.sh` never changes any of these choices. Since 1.9.3 the
installer also writes two Claude Code settings into the same `settings.json`, without a question and only when the
key is absent: `"idleCompaction": false` (`--idle-compaction=keep` skips it) and `CLAUDE_CODE_THINKING_DISPLAY_UPDATES=0`
in `env` (`--thinking-updates=keep` skips it); the section "Recommended Claude Code settings" has the measurements
behind both. `--prune-report=no` leaves the biweekly pruning report unscheduled. On Windows a
yes to the self-compact question, or `--self-compact=<session>`, installs nothing: Git Bash has no tmux, and the
installer says so in one line.

Running `setup.sh` again (an upgrade, or a changed answer) takes its defaults from the existing
`<agent-config-dir>/brain-kit.env` and merges into it: the lines it owns are updated in place, every line
you added stays, and the previous file is kept as `brain-kit.env.bak.<epoch>` (1.2.0; before, the file was
rewritten and a custom `BRAIN_DIR` went back to the default). A BM25-only install stays BM25-only on a
re-run without `--no-embed`; `BRAIN_EMBED=1 ./setup.sh` switches it to the full install. Since 1.9.5 the re-run keeps
every other choice as well: the project, the caveman answer, `--idle-compaction`, `--thinking-updates`, `--prune-report`,
`--no-timers`, `--permission-mode` and `--word-gate` are written to `brain-kit.env` and are the next run's defaults (until
1.9.4 a re-run without the flag put each of them back to its default). A flag, an exported variable or an answer still
wins.

Two options came with 1.9.5 and have no question: `--permission-mode=auto|bypass|keep` writes `permissions.defaultMode`
into the project's `settings.json` (`keep`, the default, writes nothing; the section "Recommended Claude Code settings"
has the measurement), and `--word-gate=yes|no` wires or leaves out the two word gate hooks (yes in the full profile, no
in `--minimal`; the section "The word gate"). The checkout itself is never the project: when `setup.sh` runs inside the
cloned folder without `--project=DIR`, as the Quick start does, it installs everything user-level and says that the
context window, the client settings and self-compact were not written anywhere; run it again from your project, or with
`--project=DIR`, for those (until 1.9.4 they landed in the clone's own `.claude/settings.json`).

The third is a writing style, not a memory feature. `skills/caveman` makes the agent drop filler and
articles in chat while keeping every technical detail exact, and write deliverables (docs, mails, PR
bodies) as plain full sentences. It installs into `<agent-config-dir>/skills`, so it applies to every project
on the machine, and from 1.8.0 the question defaults to yes: compressed replies are the largest saving on a
token budget, and the skill touches no memory feature. `n`, or `--caveman=no`, keeps it out (1.2.0 to 1.7.1
defaulted to no; until 1.1.1 the installer copied it in without asking). A copy you do not want goes with
`rm -r <agent-config-dir>/skills/caveman` - the installer never removes a skill.

**Where things land.** The hooks, the `brain-kit.env` file, the skills and the operating-rules block in
`<agent-config-dir>/CLAUDE.md` are user-level: they apply to every project you open with that agent, not
only to the one you ran the installer from. Only the two project opt-ins above write into the project.
To keep recall, the focus line and the write hooks quiet in some directories, list them in
`BRAIN_ISOLATE_DIRS`.

Two things install on their own when the machine can carry them. The **index sweeper** timer
(`scripts/systemd/brain-index-sweep.*`, every 2 minutes) embeds what the write hook only chunked; on macOS
the installer loads a launchd agent that does the same (`~/Library/LaunchAgents/local.brain-kit.index-sweep.plist`),
on Windows it creates a Task Scheduler entry named `brain-kit index sweep` that runs without a window;
without any of them it prints the cron line instead, and `--no-timers` skips the step. The **desk
ledger** (`scripts/desk_ledger.py`, hourly) exports your repos' issues and PRs into the vault so closed work
is found by name; it is installed only when `gh` is on PATH and you list repos (the prompt, or
`--desk-repos="owner/a owner/b"`), otherwise it is skipped without a word.

## Architecture

```
  your prompt
      |
      +--> [UserPromptSubmit] _focus_inject.sh ----> current focus file, verbatim
      +--> [UserPromptSubmit] _auto_retrieve.sh ---> brain_recall.py --> brain_recall_print.py --> top-k notes injected
                                                     |-- brain_bm25 (zero model, stdlib only; reads
                                                     |   .index/brain.db when BRAIN_INDEX=sqlite -
                                                     |   FTS5 narrows candidates, same BM25 formula
                                                     |   scores them - else re-scans the vault)
                                                     '-- brain_searchd daemon (warm BGE-M3, ~80 ms,
                                                         RRF-fused; recommended, run as a service;
                                                         absent -> plain BM25; docs/DENSE_RECALL.md)
      +--> [UserPromptSubmit] time-inject.sh -------> a clock: now (with weekday), session age,
                                                     minutes since your last prompt
      +--> [UserPromptSubmit] due-inject.sh --------> @due lines whose day has come (overdue, today,
                                                     tomorrow) + once a day the coming week; with
                                                     also open @expect lines (BRAIN_EXPECT=0: off)
      +--> [UserPromptSubmit] context-inject.sh ----> how full the context is, delta since last prompt,
                                                     warning at 50% of the window, hard order at 65%
                                                     (self-compact when installed; Claude Code only)
      +--> [UserPromptSubmit] word-gate-prompt.sh --> the session's mode from your words: a read-only
                                                     phrase locks, an explicit order opens (1.9.5)
  you call any tool
      +--> [PreToolUse] word-gate-tool.sh ---------> denies a write or a mutating shell command while the
                                                   mode is locked; reads and consultation pass (1.9.5)
  you write a decision record (<vault>/decision/*.md)
      +--> [PreToolUse] decision-recall.sh -------> brain_decision_recall.py: A TOPIC (closest notes) and
                                                   B OBJECTION (the research notes among them), handed to
                                                   the model with the write's result; never blocks it
  you write a note
      +--> [PostToolUse] brain-embed-after-write.sh --> brain_index.py update --> .index/brain.db
      |                                                 (chunks + BM25 tokens, ~1 s, hash-incremental)
      |                                                 '-- vectors: scripts/brain_index_sweep.sh, in the
      |                                                     background (hook-started + a 2-minute timer)
      +--> [PostToolUse] postwrite-check.sh ----------> ghost-link + orphan-note + empty-note check (the file just written)
                                                        (a reminder when the text holds prediction wording and no @expect; BRAIN_EXPECT=0: off)
  you call any tool (1.9.5; until 1.9.4 only a write, an edit or a state-changing shell command)
      +--> [PostToolUse] observe-mutations.sh --------> _drafts/observations_<instance>_<day>.md
                                                       (append-only trail, one line per call, reads
                                                        included, secrets masked, kept out of retrieval;
                                                        a subagent's calls go to observations-agent_...;
                                                        consolidation reads the main file and flags
                                                        work no decision record explains as [NO-DR])

  end of turn
      +--> [Stop] identical-answer-stop.sh ----------> blocks a byte-for-byte repeat of the previous answer
      +--> [Stop] unsearched-absence-stop.sh --------> blocks "no record of <name>" when <name> was never
                                                       searched in this turn (at most 2 blocks per turn)
      +--> [Stop] delivery-gate-stop.sh -------------> blocks an answer that hands the human an option or a
                                                       question instead of a finished delivery ("let me know
                                                       if", "want me to"; once per turn; 1.9.2, narrowed in
                                                       1.9.3: a bare "not tested" no longer blocks)

  before compaction
      +--> [PreCompact] precompact-snapshot.sh ------> _drafts/compact_snapshot_<instance>.md
  after compaction
      +--> [SessionStart:compact] pointer ------------> "read the handoff note, then this snapshot"

  at session start
      +--> [SessionStart] update-notice.sh ----------> one line if a newer release is tagged
                                                       (once a day, version number only, installs
                                                        nothing - applying it is scripts/update.sh)

  by hand / nightly / on a timer
      brain-search          recall by hand: the same roots and the same block the prompt hook produces
      brain_search.py       BGE-M3 retrieve (+ optional reranker; measured worse
                            than plain cosine here) - one-off deep search, still local
      brain_consolidate.py  window of decisions -> proposal report -> human approves
      self-compact.sh       the agent's last command at the hard threshold: waits for the turn to end,
                            sends /compact, waits for the boundary, types the continuation line (opt-in)
      desk_ledger.py        hourly: the repos' issues + PRs -> knowledge/desk-ledger-*.md, so closed
                            work is found by name (opt-in, needs gh)
```

Vault layout (`$BRAIN_ROOT/vault/`):

```
decision/   DR-<date>-<slug>.md   the payload: decision, rejected path, reopen trigger
knowledge/  *.md                  distilled, durable know-how
memory/     *.md                  timeless canon: working style, preferences, authority
moc/        MOC-*.md              maps of content, the zoom-out view; a "## Status" section there (one dated
                                  line per delivery) is what the status block prints when the page is named
focus/      _FOCUS_<instance>.txt current focus, injected verbatim every prompt
research/   *.md                  optional (digs/ works too): studies, post-mortems, counter-evidence -
                                  what decision-time recall lists under B OBJECTION
_drafts/                          snapshots and consolidation output - excluded from retrieval
```

The vault is plain markdown with `[[wikilinks]]`, so it opens as-is in Obsidian (graph view, backlinks,
search) - useful for reading and pruning by hand, but optional: nothing in brain-kit depends on it, and
`grep` or any editor works the same. `_drafts/` is pre-excluded from the Obsidian graph via the seeded
`.obsidian/app.json` - it holds working files, not notes, so it should not show up as orphans. If you
already keep an Obsidian vault, point `BRAIN_DIR` at it (see [`INTRO_PROMPT.md`](INTRO_PROMPT.md), track B).

## The index

BM25 recall's file-scan is fine for a few hundred notes and gets slow past a couple thousand,
since it re-reads and re-tokenizes every file on every query. `brain_index.py` builds and
maintains `<vault>/.index/brain.db` instead - one SQLite file holding a `files` table (sha-hashed,
so an unchanged note costs one hash comparison, not a re-scan), a `chunks` table (BM25 tokens, a
600-char excerpt, the BGE-M3 vector as a BLOB) and an FTS5 shadow table for fast candidate lookup,
so the same rows serve both the sparse and the dense engine. Setting `BRAIN_INDEX=sqlite` (the
default `setup.sh` writes) routes `brain_bm25.search()` through it; the write hook keeps it
current with an incremental `update` after every note change, and a missing or broken index falls
back to the plain file-scan on its own. Measured on a ~1,200-note vault: a query that took 1.1 s
scanning files takes 0.007 s through the index (about 150x), and the recall hook's end-to-end
time drops from 1.47 s to 0.22 s. Until 1.2.0 a kit install never took this path: the hooks read
`brain-kit.env` without exporting it, so `BRAIN_INDEX` did not reach Python and every prompt re-scanned
the vault (measured on a 2,000-note vault: 5.8-6.8 s per prompt, 0.24 s with the variable exported).
`brain_index.py build [--embed]` does a full rebuild; `stats`
prints row counts and file size.

## Measuring what it costs

Everything the kit injects is paid in context tokens, and the bill has two shapes: a fixed cost
per session (skill descriptions, the CLAUDE.md chain) and a cost per prompt (the focus file,
injected verbatim every time). `scripts/context_budget.sh [instance]` prints both, line by line
for the focus file, with warnings past the thresholds that hurt: a skill description over 60
words, a focus SUMMARY over 700 characters, a focus file over ~500 tokens per prompt. Run it after
any change to skills, CLAUDE.md or the focus file. The reason it exists: on 2026-09-09 a skill
cleanup cut the per-session cost by 90%, and the very next measurement showed the focus file
alone was costing ~1,200 tokens on every prompt - the larger lever, invisible until measured.

What the sessions actually spent is a second question, and `scripts/usage_report.py` answers it from
the transcripts the agent already writes: calls, context per call and token totals per project, for
today or any window you pass. Three traps it avoids: one API response lands in the transcript as one
line *per content block*, all of them repeating the same `message.id` and the same `usage` (so it
counts distinct requests, not lines); context per call is input + cache_read + cache_creation, not
input alone; and Code Mode's REPL-side tool calls, written as assistant records with a `<synthetic>`
model and zero usage, are not calls (they made one session report 8,202 calls for 1,531 real ones).
The first two inflated our own first numbers by 1.85x to 2.6x. Use it to rank projects against each
other; it is not a billing statement.

The third page is the pruning report (1.9.3): `scripts/prune_report.py` writes one page of counts every second
Monday (even ISO weeks, 06:10, a systemd user timer where there is one, a cron line otherwise; `--force` any day) into
`<vault>/_drafts/prune-report-<date>.md`, and deletes nothing. It counts the gates' decisions and blocks in the window
from their logs, the verdict ledger's rows per verdict, the hooks wired in `settings.json` and any entry whose file is
gone, each `CLAUDE.md`'s size and sections and words in capitals, the auto-memory files and how many have not changed
in 90 days, skills, timers, and the flags waiting in `_drafts`. The last section turns those into questions with the
number next to each: a gate that blocked nothing in two weeks, a flag older than a week, a `CLAUDE.md` past 20 KB.
The author's house ran the same page for two weeks before it entered the kit: two runs, three decisions taken from
a number on it, among them a gate removed after 19 false blocks against 0 real ones. A rule set nobody prunes rots.

## Recommended Claude Code settings

Five settings of the client itself, measured on the author's install. The first two the installer writes for you
(1.9.3, only when the key is absent; `--idle-compaction=keep` and `--thinking-updates=keep` skip them); the permission
mode it writes when you ask for it (1.9.5, `--permission-mode=auto`); the other two are yours to switch on.

| Setting | Where | Why, measured |
|---|---|---|
| `"idleCompaction": false` | `<project>/.claude/settings.json` | Claude Code 2.1.337 compacted a session that was only waiting for the human ("Compacted while idle, before the prompt cache expired"), at 440k and at 248k of a 1M window on 7 Dec 2026, and the answer to the human's last question went off the screen with it; thirteen "auto" compactions since 22 Nov on that install had the same cause. One key, effective at once |
| `CLAUDE_CODE_THINKING_DISPLAY_UPDATES=0` | `env` in the same file | with the client's thinking display in its "updates" mode, an answer written between two tool calls is folded into the collapsible thinking view and never shown: eleven such answers in five days (3-7 Dec 2026), three of them answers the human was waiting for. The variable takes effect in the running session; the answer-once rule in `docs/DISCIPLINE.md` 5 is the other half of the fix |
| Concise output style | `/config`, Output style; or `"outputStyle": "Concise"` in the same file | the built-in style (2.1.237): result first, no narration, no recap. Seven days before and seven after on the author's install, screen answers only: 1,001 answers with a mean of 520 characters, 48 of them over 1,500, against 527 with a mean of 384 and 7 over 1,500; the length gate blocked 30 times before and 2 after. On four more of the author's instances that answered at least 50 times in both weeks (switched on 12 or 13 Dec 2026, the week before against the week after): 2,322 answers with a mean of 348 characters, 62 over 1,500 and 79 length-gate blocks, against 1,879 answers with a mean of 310, 28 over 1,500 and 43 blocks; one of the four (mean 252 before, 263 after) did not get shorter. Not switched on by the kit: it changes every answer you read, so it is your call |
| `permissions.defaultMode: "auto"` | `<project>/.claude/settings.json`, written by `--permission-mode=auto` (1.9.5); or `claude --permission-mode auto` for one session | the client's own classifier stops a destructive step and asks about nothing else, so an unattended session neither waits on a prompt nor runs with every check off. The author's instances run in it since 15 Dec 2026; on the author's own install, 15-19 Dec: one refusal by the classifier (a subagent whose command carried a force push, a correct stop), one side effect (an interrupted desk message, fixed), no permission prompt. `bypass` writes `bypassPermissions`; the default `keep` writes nothing |
| Code Mode (`CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1`) | `env` in the same file | the agent calls tools from a REPL instead of one at a time. Measured over 23 hours on two unattended instances against the same window of their previous session: context per request unchanged (250-290k), tool calls per request 5 to 6 times higher, total tokens +18% on one and -46% on the other, turns that run for hours and a context compacted mid-turn at the harness ceiling; errors and gate blocks unchanged; the quality of the work was not measured. Not set by the kit. `scripts/usage_report.py` knows the REPL's synthetic records (1.9.3, #41); a counter that keys on `message.id` reports five times the real call count |

## Prostheses: what each part stands in for

The model's weights are frozen and its context is a working memory that compaction empties.
Everything in this kit is a prosthesis for a faculty the vendor does not ship. The mapping is not
a metaphor we decorated afterwards; it is how the pieces were chosen, over about three months of
daily use, adding one part each time a specific kind of forgetting hurt.

| Human faculty | Brain region (rough) | brain-kit part | What it replaces |
|---|---|---|---|
| Working memory | prefrontal cortex | the context window (vendor) | nothing - but compaction is a lossy blackout, so `precompact-snapshot.sh` keeps the raw last messages |
| Episodic memory | hippocampus | `decision/` records | "what did we decide on Tuesday, and what did we reject" |
| Semantic memory | neocortex | `knowledge/` + `memory/` | durable know-how and timeless canon, distilled out of episodes |
| Procedural memory | basal ganglia | skills + hooks | reflexes that run without recall: retrieve, embed, snapshot, check |
| Attention / cue-driven recall | association cortex | `_auto_retrieve.sh` -> `brain_recall.py` (BM25, optionally fused with a warm BGE-M3 daemon) | the note you would have thought of, injected before you ask |
| Sense of time | suprachiasmatic nucleus + hippocampal time cells | `time-inject.sh` | the model has no clock: without it "yesterday", "an hour ago" and "how long was I away over that compaction" are guesses. Injected, not instructed - a "work out the time" instruction produces a guess |
| Prospective memory (time-based) | rostral prefrontal cortex | `@due YYYY-MM-DD[ HH:MM] text` lines in your focus or your own decision records, surfaced by `due-inject.sh` | "what did I promise to do on Monday at 11:30" - overdue, today and tomorrow, printed again when the list changes (on every prompt with `BRAIN_QUIET=0`); the coming week once a day, on the first prompt, the way a person scans the week over the first coffee and then lets the far horizon go blurry |
| Expectation and surprise | orbitofrontal cortex + the midbrain dopamine prediction-error signal | `@expect YYYY-MM-DD <what I expect> · measure: <how it will show> · written: YYYY-MM-DD` lines next to the work, surfaced by `due-inject.sh` on their day and closed on the same line as held, missed or void; `postwrite-check.sh` reminds a write that reads like a prediction and carries none, `scripts/brain_expect.py` counts them | "did I see that coming": the rest of the vault records what happened, and this records what was expected before it was known. A surprise leaves a trace, and how often "works" or "passed" turned out true can be counted instead of remembered |
| Ongoing-task memory | frontal lobe | `focus/` file, injected verbatim | "what was I in the middle of" |
| Where things stand on a named thing | hippocampal pattern completion: a cue brings back the whole episode | the status block: a page's `## Status` section, printed above recall when the prompt names the page (`moc/MOC-<Name>.md`, `<name>-instance-hub.md`) | "where were we on X" answered from the page's current state, not from five excerpts; the page's author keeps one dated line per delivery there |
| Interoception | insula (the body's own state: fatigue, fullness) | `context-inject.sh` - context tokens, % of window, delta per prompt, warning at 50% and a hard order at 65% | "how full am I, how fast am I filling, is the blackout near" - so the handoff note is written before compaction, not reconstructed after. With `scripts/self-compact.sh` installed the hard order is "compact yourself": the agent writes the note and starts the script, which sends `/compact` from outside and types the continuation line (`docs/self-compact.md`). Claude Code only: it reads the transcript's `usage` block; the number matches the app's Context window panel to the token |
| Re-orientation after a blackout | waking up: reticular activating system | `sessionstart-compact-pointer.sh` + the handoff note it points at | "where am I, what was I doing" after a compaction, without a search |
| Knowing which of you is speaking | proprioception | `session-instance-bind.sh` + `_instance.sh` (identity bound to the session's process, not its folder) | two instances in one folder keep their own names; see `docs/MULTI_INSTANCE.md` §6 |
| Salience / emotional tagging | amygdala | `weight:` (canon > lesson > approval > routine) in the ranking, capped at `hub` for a note whose name says it summarises (hub, handover, closing, compact), and the reflex that sets it: `salience-inject.sh` spots a correction in your prompt ("wrong", "undo", "why did you"; `BRAIN_SALIENCE_RX` for your language) and tells the model to tag this turn's record `weight: lesson`; `salience-postwrite.sh` warns if a decision record is then written without a weight. The reflex also records the outcome (on by default since 1.8.0; `BRAIN_VERDICT=0` turns it off): the hook lists the notes that were in context when the correction came, and one row in `knowledge/verdict-ledger.md` says whether a note was in view and not followed, missing, not surfaced by recall, or the word was no correction at all (`scripts/brain_verdict.py`) | canon outranks routine at equal relevance; and what hurt gets encoded as a lesson without anyone remembering to do it. The ledger answers what the weight tag cannot: which notes fail at the moment they are needed. Notes that were in view and not followed go to a short rule shelf in the focus file, notes recall missed get a small capped boost |
| Forgetting | synaptic decay | age decay + the `superseded` penalty, read from the note's `status:` line (`superseded`, `replaced`, `distilled`, `rejected`, `dead`, `stale`, `archived`, `obsolete`) or a `superseded-by:` line; `closed` is finished work, not a dead decision, and is not penalised. Age counts from `last_verified:` when the note has one, else from `date:`. The penalty is applied by both engines: BM25 on its score and, since 1.9.1, the dense daemon on its cosine (age decay stays on the BM25 side only) | an old, undated-importance note fades instead of crowding out this week's; a note you re-checked last week counts as last week's; a note marked superseded ranks lower whichever engine found it |
| Knowing how a note was established | source monitoring | two optional front matter fields on knowledge notes, `last_verified: YYYY-MM-DD` (the day someone last checked it holds) and `basis: measured / read from code / unchecked`; decision records keep a four-value `status:` (`open`, `done`, `stale`, `superseded`), and the ranking reads exactly those | "was this measured or assumed, and when was it last true" is answered by the note, not by the reader's memory |
| Sleep consolidation | hippocampus -> cortex replay | `brain_consolidate.py` proposal | distil episodes into knowledge, mark superseded, surface contradictions - a human approves |
| Belief tracking | orbitofrontal / anterior cingulate | the optional belief ledger, `docs/BELIEFS.md` | one falsifiable claim per belief, with its own status, separate from the episodic record of how you got there - so "is this still true" does not require re-reading history |
| Implicit episodic trace | hippocampal indexing of what you did, not what you decided | `observe-mutations.sh` stream | every tool call leaves a one-line trace (reads included since 1.9.5, a subagent's calls in their own file); consolidation matches traces to decisions and flags the unexplained ones |
| Impulse control: hearing an idea is not acting on it | prefrontal inhibition | `word-gate-prompt.sh` + `word-gate-tool.sh` (1.9.5) | a person told "read only" or asked "why did this break?" does not start editing; a model does, because a mentioned action and an ordered action look the same to it. The gate reads the words: a read-only phrase locks writes until an explicit order, a question or a problem report is an evaluation turn, and a machine notification opens nothing |
| Second thoughts at the moment of commitment | dorsolateral prefrontal cortex + anterior cingulate (conflict monitoring) | `decision-recall.sh` -> `scripts/brain_decision_recall.py` | a person about to commit to a decision remembers the time it went wrong. A model writes its decision record in a tool turn, where prompt recall never runs, and the words of the decision rarely match the words of the lesson against it. The hook recalls on the decision's own words and lists the research notes among the hits on their own, so the counter-evidence is on screen the moment the record exists, while one Edit still fixes it |
| Metacognition | anterior cingulate | confidence tags on every recalled note (STRONG = both engines agreed or dense cosine over the floor, FAIR = one engine) + an explicit "no note matched this sentence - no match is not the same as no record; search by the concrete name" line when a real question finds nothing; discipline docs, `docs/DISCIPLINE.md` | knowing how much to trust what memory just handed you, knowing that you don't know (say so, label the guess a hypothesis) - and when the tool is wrong, when to stop, when to ask |
| Source monitoring ("did I actually look, or do I just not remember?") | prefrontal reality-monitoring | `unsearched-absence-stop.sh` + `scripts/brain-search` | a person who says "there is no record of X" has usually checked; a model says it from the absence of X in its context, which after a compaction or a long turn means nothing. The gate blocks an absence claim about a named thing when nothing in the turn searched for that name, and names the two searches to run. `desk_ledger.py` feeds it: work you closed on GitHub last month is in the vault under its exact title, so the search finds it |
| Perseveration guard | basal ganglia loop that normally lets a stuck motor pattern break | `identical-answer-stop.sh` | a person snaps out of repeating themselves when the response clearly isn't landing; a model can keep emitting the same templated answer turn after turn, even under a one-character correction buried inside it. This hook blocks a byte-for-byte repeat of the previous turn's answer and forces a re-read, making that failure mode mechanically impossible instead of relying on the model to notice it |

Not covered, on purpose: continual learning of the weights themselves. This kit does not train
anything; it gives a frozen model a memory it can read.

## What gets injected, and when

| Moment | Hook | What lands in context |
|---|---|---|
| every prompt | `_focus_inject.sh` | your focus file for this instance, verbatim, with the optional tasks and git lines - all of it within 8,500 characters (`BRAIN_FOCUS_MAX`). A longer focus is cut at a line boundary, and the first line of the output then says so and gives the path to Read; a SUMMARY or NOW line longer than 1,500 characters gets a warning line of its own Since 1.9.0 a focus file that has not changed since it was shown is not printed again in that stretch of the session, and the git lines are printed when they change; after a compaction both come back once (`BRAIN_QUIET=0` prints them on every prompt). Since 1.9.3 a file that changes after it was shown prints only its new or changed lines, under a header saying the whole file was shown earlier; a change this session made itself with Edit or Write prints nothing, so does a change that only removes lines, and a change larger than 70% of the file prints the whole file again (`BRAIN_FOCUS_DIFF=0`: the whole file at every change, as in 1.9.0; one line per decision in `brain-kit-state/focus-diff.log`) |
| every prompt | `_auto_retrieve.sh` (renderer: `scripts/brain_recall_print.py` - the hook itself holds no Python, so a quoting slip can never block every session's prompts again) | top-k matching notes with a confidence tag each (STRONG/FAIR) and a count in the header; with `BRAIN_WIKI_DIR` set, docs hits in a SOURCE block with a `code:` bridge line and notes under RECORD (the source for decisions and history; not opened = no "nothing written" verdict); STRONG notes carry the "what" line + excerpt, FAIR notes only title + address (low confidence gets less room); on a real question (>= 6 words) with no match, one line saying that no match is not the same as no record, with the `brain-search` command to run by name - not silence; a note saying the dense engine did not answer this turn, if none of the results came from it. Nothing at all on a prompt of three words or fewer (`BRAIN_RECALL_MIN_WORDS`). With `BRAIN_RECALL_REPEAT_FILTER=1` (off by default since 1.2.0) a note already shown since the last compaction is dropped when it is FAIR and unrelated to the prompt's words, or is a handover note nobody has opened. A handover note that is FAIR and unrelated to the prompt is dropped on its first showing too (part of the verdict ledger; `BRAIN_VERDICT=0` keeps it) Since 1.9.0 (`BRAIN_QUIET`, on by default) the record list is the strong matches only, at most three, each as its title line and path without the excerpt, under a short header that counts what was not shown; the names left out go to `brain-kit-state/recall-quiet.log`. In a turn where the dense engine did not answer nothing is cut by strength, the list is only shortened to three. `scripts/brain-search` is never filtered |
| every prompt | the status block (in `scripts/brain_recall_print.py`, above the recall block; 1.8.0) | when the prompt names a page of the vault - an instance hub `<name>-instance-hub.md` at the vault root, or `moc/MOC-<Name>.md` - that page's path and its `## Status` section (`## Durum` is read too), at most two pages and 1,200 characters each, with the date of the newest dated line in the section; a page without the section is named with a one-line hint to add one. A name matches as a whole word, an apostrophe suffix or a Turkish case ending allowed. Same gate as recall: a prompt of three words or fewer and private mode print nothing. `BRAIN_STATUS_BLOCK=0` or the file `<agent-config-dir>/brain-status.disabled` turns it off |
| every prompt | `beliefs_recall.py` (called from `_auto_retrieve.sh`) | active beliefs tied to whatever notes recall just surfaced, plus a pointer to anything on the same topic that has since evolved; silent until you opt into the belief layer (`docs/BELIEFS.md`) Not printed while `BRAIN_QUIET` is on (1.9.0) |
| every prompt | `time-inject.sh` | a clock: local date+weekday+time, session age, minutes since the last prompt (with `BRAIN_QUIET=0` also the fixed note about relative dates that 1.8.0 printed on every prompt) |
| every prompt | `due-inject.sh` | what is due: `@due YYYY-MM-DD[ HH:MM] text` lines from your focus + your own decision records - overdue (days late), today (NOW once the hour passes), tomorrow; on the first prompt of the day also the coming week (2-7 days); silent otherwise. Open `@expect` lines come back on the same schedule, marked `EXPECTATION - write the outcome:`, and the header says how to close one; closed lines are not shown, and neither is a marker of either kind inside fenced code or inline backticks (a format example; until 1.7.1 only `@expect` was read that way) Since 1.9.0 the block is printed once per day and stretch of a session and again when it changes, under a header that only names it, and an `@expect` line is marked `EXPECTATION:` (`BRAIN_QUIET=0`: every prompt, with the wording above). Since 1.9.2 a block that changes after its first showing prints only its new or changed lines, under a header saying the whole block was shown earlier; a change that only removes lines prints nothing, and after a compaction the whole block comes back once (`BRAIN_DUE_DIFF=0`: the whole block at every change, as in 1.9.0) |
| every prompt | `salience-inject.sh` | only when your prompt carries a correction signal: one line - "tag this turn's record `weight: lesson`"; a hard "run a pattern analysis" line when several corrections land inside 90 minutes (a burst, not the day's total - `BRAIN_SALIENCE_BURST` / `_WINDOW`); negated phrases ("nothing wrong") do not count. A VERDICT block follows (on by default since 1.8.0; `BRAIN_VERDICT=0` turns it off): the time of the corrected prompt, the notes recall showed and the notes the model opened in the last three turns that had any (names only, read from the local transcript, at most 3,000 characters), and the ledger row to add, with its four verdicts. The hook never writes the ledger With `BRAIN_SIGNALS=quiet` (1.9.0) the matched word still goes to the session and day files and nothing is printed |
| with the result of a decision record write | `decision-recall.sh` (body: `scripts/brain_decision_recall.py`) | only for a Write or Edit to `<vault>/decision/*.md`: A TOPIC, up to four notes closest to the file name and the first 300 characters being written (the record itself left out), and B OBJECTION, up to four notes from `research/` or `digs/` in the same ranking. When no research note ranks, a second query adds lesson words; when that finds nothing either, one line says that no match is not the same as no record. Returned as `additionalContext` with no permission decision, so the write goes through your usual permission flow. Section "Decision-time recall" below Since 1.9.0 (`BRAIN_QUIET`) the list is shown once per record in a stretch of a session; when the dense engine answered it holds the strong matches only, in informational wording, and nothing is printed when none is strong |
| before a Write, Edit, MultiEdit or NotebookEdit | `vault-write-guard.sh` | nothing, unless private mode's `brain-write.off` exists: then a write inside the vault is denied, with the flag's path as the reason (section "Recall hygiene and private mode"). Until 1.9.1 the hook was wired on Write and Edit only (issue #16) |
| after a note write | `salience-postwrite.sh` | only when a decision record is written weight-less after a correction in this session |
| every prompt | `context-inject.sh` | context ~Nk (P% of window), delta since last prompt; WARNING past 50% ("compact at the next clean boundary, prepare the handoff note"), HARD past 65% ("self-compact now" when `scripts/self-compact.sh` is installed, else "write the handoff note, let it compact"). On the first turn after a compaction: one line saying there is no measurement yet, and no order - the only number available then is the pre-compaction one. `BRAIN_CTX_WINDOW` / `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, `BRAIN_CTX_WARN`, `BRAIN_CTX_HARD`, `<project>/.claude/ctx-thresholds`. **Claude Code only** - needs the hook's `transcript_path`; silent elsewhere |
| after a note write | `brain-embed-after-write.sh` | one line confirming the index update (or that it failed) plus "vectors: background sweeper" when a chunk was left for `scripts/brain_index_sweep.sh` to embed. The hook itself no longer loads the model (it cost 14 s per edit on the tool path); dense recall sees the note about 15 s later, BM25 at once. It waits at most 3 s for the index lock; past that it starts the sweeper and says the write was deferred |
| after a note is read | `recall-usage-count.sh` | nothing - it counts. Opening a vault or memory note adds one to `<vault>/.index/recall_counts.json`, which BM25 reads as a small capped boost, so what gets *read* rises and what merely gets shown does not. Since 1.9.1 a note opened with `cat`, `sed`, `head`, `tail`, `less`, `more`, `bat` or `nl` in a Bash call counts too (the hook is wired on `Read\|Bash`) |
| after a note write | `postwrite-check.sh` | only when the note you just wrote links to a missing note, has no links at all (an orphan; `BRAIN_ORPHAN_EXEMPT` dirs are fine), or is empty - reported, never deleted. Code blocks and backticks are not scanned; `[[note#heading]]` and `[[folder/note]]` resolve to the note; hidden folders are skipped; the vault-wide ghost count is shown as background only. When the text just written to a decision record, a knowledge note, a hub note (`moc/`) or a focus file holds prediction wording (`BRAIN_EXPECT_RX`) and no `@expect` marker, one reminder sentence follows, at most once per instance in 15 minutes: as `additionalContext` on a clean write, appended to the reason when the same write is blocked for (a)-(c); it never turns a clean write into a block |
| before compaction | `precompact-snapshot.sh` | nothing - it writes a file |
| at session start (startup, resume, compact, clear) and first on every prompt | `session-instance-bind.sh` | one line, only when the identity changes: which instance this session is bound to (on a prompt it is a silent self-check unless the binding was lost) |
| after compaction | `sessionstart-compact-pointer.sh` | addresses: the handoff note and the snapshot, plus the memory and CLAUDE.md files changed in the last 60 minutes (after a compaction Claude Code can load an older copy of them). With self-compact installed it does not ask to confirm before continuing |
| at session start (startup, resume) | `update-notice.sh` | only when the remote has a newer `vX.Y.Z` tag than your `VERSION`: one line naming that version and how to apply it. At most once a day, 2 s budget, nothing but the version number crosses over, installs nothing (`BRAIN_UPDATE_CHECK=0` disables) |
| end of turn | `identical-answer-stop.sh` | only when this answer is byte-for-byte identical to the previous turn's: blocks and forces a re-read of the incoming message (`full` profile only, `BRAIN_PERSEVERATION_GUARD=0` disables) |
| end of turn | `unsearched-absence-stop.sh` | only when the answer claims something named is missing, unknown or waited for ("no record of `foo-bar-rule`", "I would need the device for `x-y-z`") and no Bash/Grep/Glob call in the turn searched for that name (`brain-search`, `grep`, `rg`, `gh ... --search`) and no Read opened a file whose path carries it: blocks once, names the searches to run; a second unsearched claim in the same turn blocks again, the third passes with a "brake" line in `brain-kit-state/absence-gate.log`. Names are kebab-case with two or more hyphens. English phrases built in; `<project>/.claude/absence-patterns` or `BRAIN_ABSENCE_RX_FILE` replaces them (a Turkish set ships in `patterns/`). `full` profile only, `BRAIN_ABSENCE_GATE=0` disables |
| end of turn | `delivery-gate-stop.sh` (1.9.2) | only when the answer hands an option or a question back to the human instead of a finished delivery ("let me know if", "want me to", "shall I also ...?"). Until 1.9.3 it also matched a check the answer said it did not do ("not tested", "unverified"): on the author's install that class blocked 15 times in a week, every one a report about something outside the task, against 5 real blocks from the option class, so it left both pattern files. Blocks once, with the phrase in the reason: do the thing now if it is inside the task, record it if it is outside, never offer it, and add at most two lines - the answer on screen is not rewritten or repeated. Fenced code and double-quoted text are not scanned; "do you approve?" is not an open end on purpose. English phrases built in (`patterns/delivery-open-ends.en.txt`); `<project>/.claude/delivery-patterns` or `BRAIN_DELIVERY_RX_FILE` replaces them (a Turkish set ships in `patterns/`). One line per decision in `brain-kit-state/delivery-gate.log`. `full` profile only, `BRAIN_DELIVERY_GATE=0` disables |

Recall stays quiet when it has nothing good: below a relevance floor it returns no block at all,
because five irrelevant notes cost more than none.

## Decision-time recall

Prompt recall answers the words you type. A decision record is usually written later, in the middle of a tool turn,
and no recall runs there. The words of a decision ("cap the retry budget on the export job") also rarely match the
words of the lesson that argues against it ("vendors removed client throttling from the sync path"), so that note can
sit in the vault, indexed and healthy, while the decision is written without it. This happened on the author's install
in October 2026: an approach that industry vendors had already abandoned got five more days of work, while the research
note that recorded the abandonment was never shown. The prompt of the deciding turn got no strong match, and the tool
turns that wrote the decision ran no recall at all.

`hooks/decision-recall.sh` runs before every Write and Edit. A file outside `<vault>/decision/` costs one string check
(about 5 ms measured). For a decision record it builds a query from the file name and the first 300 characters being
written, and returns two views. Claude Code hands a PreToolUse hook's context to the model together with the tool's
result, so the model reads them right after the record is written; when a note argues against the decision, an Edit
puts that into the record. Showing the list before the first write would mean refusing that write once, which this hook
never does. The output on the small vault this release was tested on:

```
DECISION-TIME RECALL - DR-2026-10-09-export-retry-budget-cap.md (this list arrives with the write's result). What the
vault already holds on this decision (a title seen is not a note read: open the ones that bear on it, and if one argues
against the decision, Edit the record to say so):
  A TOPIC (closest notes):
    [1.00b] DR-2026-10-01-export-retry-budget > Export retry budget  (<vault>/decision/DR-2026-10-01-export-retry-budget.md)
    [0.73b] export-job-notes > Export job  (<vault>/knowledge/export-job-notes.md)
    [0.59b] export-batch-size > Export batch size  (<vault>/knowledge/export-batch-size.md)
    [0.43b] export-schedule > Export schedule  (<vault>/knowledge/export-schedule.md)
  B OBJECTION (research/, digs/ - lessons and counter-evidence first):
    [0.65b] sync-throttling-removed > Sync throttling dig  (<vault>/research/sync-throttling-removed.md)
  (off: touch <agent-config-dir>/brain-decision-recall.disabled)
```

Four topic notes, one research note; the paths print as real file paths, ready to Read.

The objection view needs research notes under `research/` or `digs/` (or the folders named in
`BRAIN_DECISION_OBJECTION_DIRS`). It ranks by the same word and meaning overlap as the rest of recall, so a research
note whose wording shares nothing with the decisions it bears on is still missed. What fixed that on the author's
install was one front matter line in the research note that names those decisions in the words a decision would use:

```
recall_hint: open when deciding a request quota, rate limit or throttling for an ingest or export client
```

On that test vault, a research note that shared no word with the decision "set a request quota for the ingest
client" was in neither view; with that line it was listed under B OBJECTION.

### Backfill: existing vaults

The hint matters most on notes written before this release: they use the words of their own topic, not the words of the
decisions they bear on. To retrofit a research or dig note:

1. Add a `recall_hint:` line to its front matter and put the value in double quotes. An unquoted value that contains
   `: ` is invalid YAML and breaks the front matter for Obsidian and other readers.
2. Start the hint with the note's own topic text. Recall reads `recall_hint` instead of `topic` (and `description`), so
   a hint that leaves the topic out makes the note harder to find by its subject. On the test vault a note found by its
   topic alone dropped out of that query once a hint without the topic was added, and came back with the topic first.
3. After the topic, name the decisions that should open this note, in the words those decisions would use, then one
   sentence with its verdict.

```
topic: client throttling removed from sync
recall_hint: "client throttling removed from sync - decision language (2026-10-09): open when deciding a retry budget, rate limit or throttling for an export, ingest or sync job - vendors removed client-side throttling because it hid failures"
```

Then check it the way a decision would find it: `brain-search "<a decision this note should object to>"`. A note edited
inside an agent session is re-indexed by the write hook; after a bulk edit outside one, run
`"$BRAIN_ROOT/.venv/bin/python" "$BRAIN_ROOT/scripts/brain_index.py" update` (on Windows the interpreter is
`"$BRAIN_ROOT/.venv/Scripts/python.exe"`). The installer writes no shell profile, so in a fresh shell set the root
first: `export BRAIN_ROOT="${BRAIN_ROOT:-$HOME/brain}"` (the hooks read it from `brain-kit.env`, your shell does not).
On the author's vault 91 research and dig records were backfilled this way on 2026-10-09.
For the decision query of the October incident, the record behind it went from outside the top 40 results to 8th
overall and to the first line of the objection view.

The hook never blocks a write and never makes a permission decision. It returns `additionalContext`, because Claude
Code does not pass a PreToolUse hook's plain stdout to the model, and it exits 0 on every path, silent on any error.
Without the dense daemon it is plain BM25: about 130 ms per decision write on that test vault. Each firing adds one
line to `<agent-config-dir>/brain-kit-state/decision-recall.log` (time, file, notes in A, notes in B, whether the second
query ran), so you can check whether the objection view ever finds anything on your vault.

## The word gate

Two hooks (1.9.5, full profile; `--word-gate=no` leaves them out, `BRAIN_WORD_GATE=0` turns them off). The prompt hook
reads each message of yours and keeps a mode per session under `<agent-config-dir>/brain-kit-state/word-gate/`. The
tool hook denies a tool call that changes something while the mode is locked and lets reads through.

What locks: a read-only phrase in your own words ("read only", "chat only", "do not change anything"; Turkish "sadece
sohbet", "salt oku", "sadece cevap", a bare "dokunma"). What opens: an explicit order in a sentence that is not a
question ("go ahead", "do it", "apply it", "fix it"; Turkish "yap", "başla", "devam", "uygula", "düzelt", "yaz" and
about fifty more verbs in their imperative, first-person-plural, passive-request and third-person forms). What is a
warning turn, counted in `brain-kit-state/word-gate.log` and not blocked: a question, a stop word ("wait", "stop",
"dur", "bekle"), and by default a problem report with no request in it ("the build is broken", "hata veriyor");
`BRAIN_WORD_GATE_PROBLEM=block` makes the problem report a locked turn whose persistent mode does not change. What
changes nothing: a task notification, a system reminder, a message from another session, a pasted or quoted text
(the phrases are searched in your own words only), a verb that names a thing ("the save button is broken") and a
verb inside reported speech ("I did not say read only").

What counts as a change: every tool outside the read list (Read, Grep, Glob, WebSearch, WebFetch, Skill, the Code
Mode REPL and Poll) and every Bash command outside the read-only allow list: `cat`, `grep`, `ls`, `head`, `tail`,
`find` with its usual tests, `git log/show/diff/status/blame/grep` and a few more, with no redirection, no expansion,
no unknown flag, and a git configuration that runs no program on a read. A subagent without isolation and a message
to another session pass: the lock protects files, not conversation. In a Code Mode window each shell command and
write helper inside the REPL reaches the hook on its own and is judged on its own.

Measured in the author's house, Turkish prompts, 28 November to 12 December 2026, on the instance the author talks to:
46 blocks in 14 stretches; 20 blocks were right (a "do not touch", a "let us wait", a question turn, an "explain");
26 were wrong, and in every one of them the message held an order whose verb the list did not know ("tablola",
"başlatsın", "geri al", "açılır"). Those verbs and forms were added on 12 December; the list in this release is that
one. The Turkish grammar is what was measured. The English phrases (`scripts/word_gate/openers.py`, the last lines)
are a plain word list added for this release and not measured; a question form around them does not open.

## Recall hygiene and private mode

Recall puts note text in front of the model on every prompt, so what a note quotes reaches the context too. Four
environment switches and two flag files control that path. The filter and the freshness line are on by default since
1.8.0; the floor and the flag files are off, and with every switch off every touched hook and script prints the same
bytes as 1.4.1.

- **`BRAIN_RECALL_NEUTRALIZE`** (on by default since 1.8.0; `0` turns it off) filters what the recall renderer and decision-time recall print
  (`scripts/brain_neutralize.py`). Zero-width characters (U+200B, U+200C, U+200D, U+2060, U+FEFF) are removed, and a
  harness tag such as `<system-reminder>` or `<task-notification>`, opening or closing, is printed as
  `[tag: system-reminder]`. A note that quotes a transcript then cannot put a live-looking tag into the context. Only
  the printed copy changes; the vault is never edited. On the author's vault, 1 note held a harness tag and 2 held
  zero-width characters (counted on 15 October 2026, about 2,300 notes).
- **`BRAIN_RECALL_FRESHNESS`** (on by default since 1.8.0; `0` turns it off) adds the front matter dates to the line of a vault knowledge note:
  `verified 12 days ago, basis: read from code`. Past `BRAIN_STALE_DAYS` (default 30), unless the basis is
  `measured`, the line reads `STALE: verified 75 days ago, basis: read from code - re-check it before a verdict
  leans on it`. Notes without `last_verified:` print as before. The tier and the header counts do not change.
- **`BRAIN_RECALL_FLOOR=1`** prints a docs hit below the floor as its title line only, the way a FAIR note is already
  printed. Below the floor means added by the docs pull (`BRAIN_RECALL_WIKI_PULL`) or scored by the dense engine
  under `BRAIN_DENSE_MIN`; a BM25-only hit has no cosine to judge by and keeps its body.
- **Private mode** is two flag files, read on every prompt and every tool call, so they need no restart:
  - `brain-recall.off` in `<project>/.claude/` or in the agent config dir: prompt recall and decision-time recall
    read no note into the session. Prompt recall prints one line instead, on every prompt, so a flag left behind
    is always visible: `AUTO-RECALL OFF (private mode): <path> exists, so no note was read into this turn.`
    `brain-search` still answers, because a manual search is a deliberate call the model can be seen making.
    The flag narrows recall only: other wired injectors (the focus line, due reminders, the compact handover
    pointer, the pre-compact snapshot) keep printing and writing as before.
  - `brain-write.off` in the same places: `hooks/vault-write-guard.sh` denies a Write, Edit, MultiEdit or NotebookEdit
    whose target is inside the vault (symlinks resolved) and gives the flag's path as the reason (the last two since
    1.9.2, issue #16). Shell commands that write are not seen.
    Without the file the hook does two file tests and exits.

  The same switch makes an A/B measurement of recall possible: the same task with and without `brain-recall.off`.

Records also say where they came from. The decision record template has an optional `origin_session:` field, the
first 8 characters of the session id; with `BRAIN_SHOW_SESSION=1` the clock line ends in `session 0a1b2c3d`, so the
model can fill it in. A record's status changes in place, on its one status line, and a record is never deleted
(`docs/DISCIPLINE.md` §10).

## Compact Instructions

A compaction keeps what its summary keeps. The handoff note and the hooks bring the rest back from disk, but the
summary itself can be steered from `CLAUDE.md`: Claude Code's best-practices page suggests compaction instructions
there, and the project's `CLAUDE.md` is read again from disk after `/compact`. The heading name carries no meaning of
its own; the instructions do. For a single compaction, `/compact <instructions>` takes the same text as an argument.
A section like this one, in your own words, tells the summary what must survive:

```markdown
## Compact Instructions
Keep in the summary, verbatim where it matters:
1. open instructions from the user, quoted, with the time they were given;
2. open tasks and the step each one is on;
3. file paths, with line numbers where they were used;
4. numbers that were measured, with the method that produced them;
5. the decision records and docs the work rests on (paths);
6. promises made and their deadlines.
Leave out what the hooks inject (focus file, recall blocks, the clock line): they are printed again from disk
after the compaction.
```

The last instruction saves room: hook output is re-injected after a compaction anyway, so a summary that copies it
spends its budget twice. Check the first compaction after adding the section by hand; a summary cannot be undone.

## Configuration

Everything is environment variables; `setup.sh` writes the few that matter into
`<agent-config-dir>/brain-kit.env`, which every hook sources. `scripts/brain_expect.py`, `scripts/brain_verdict.py`
and `scripts/desk_ledger.py` read the same file when you run them yourself (in `CLAUDE_CONFIG_DIR`, else `~/.claude`),
by the shell's rules and without running anything, so a counter started by hand counts the vault the hooks use. A
variable exported before a hook or script starts wins over every line of that file, whatever its form: the
`NAME="${NAME:-value}"` lines `setup.sh` writes and a plain `NAME=value` or `export NAME=value` line you add. Since
1.9.2 the hooks load the file through `hooks/_env.sh`, which puts the exported `BRAIN_*` values back after sourcing
it (issue #24; until 1.9.1 a plain line overrode the exported value in the hooks while the scripts kept it). A file
the shell cannot read to the end gets one line on the hook's stderr naming it. A value the shell would compute (`$(...)`, backticks, `$'...'`, a `${...}` operator other
than `-`, `=` and `+`) is computed by the hooks; the scripts do not apply that assignment and say so in one line on
stderr. The header of `scripts/brain_env.py` lists the remaining differences.

| Variable | Default | What it does |
|---|---|---|
| `BRAIN_ROOT` | `~/brain` | install root: vault, scripts, hooks, venv |
| `BRAIN_DIR` | `$BRAIN_ROOT/vault` | the vault itself - point it at notes you already have |
| `BRAIN_INSTANCE` | `main` | this session's name (else `.brain-instance`) |
| `BRAIN_PROFILE` | `full` | written by `setup.sh` (`minimal` after `--minimal`) and read only by it: a re-run wires the same profile |
| `BRAIN_TITLE_MAP` | empty | `web|frontend=web;api=api` - map a client-recorded session title (`agent-name` / `custom-title` in the transcript) to an instance; consulted after the bound session and the ticket, before the folder walk-up (`docs/MULTI_INSTANCE.md` §6) |
| `BRAIN_MEMORY` / `BRAIN_MEMORY2` | `$BRAIN_ROOT/memory`, none | extra roots indexed as timeless memory |
| `BRAIN_WIKI_DIR` | none | optional shared docs root (a product wiki, a repo's docs), read-only, indexed alongside - BM25 and dense; recall prints the real file path so the model can Read it. With a docs root set, recall output follows a trust order: docs hits in a SOURCE block (with a `code:` line of file paths the doc mentions), notes in a RECORD block - the source for decisions and history, to be opened before any "nothing is written" verdict; how the system behaves is still checked against the code |
| `BRAIN_RECALL_WIKI_PULL` | `1` | when the fused top-k has no docs hit, append the best docs hit anyway (flagged as low score) so the map is on screen before the model judges from a note; `0` disables |
| `BRAIN_RECALL_WIKI_PULL_RANK` | `10` | how far down either engine's ranking the docs-pull may reach; beyond it nothing is pulled and recall says "no match" instead of showing an unrelated doc |
| `BRAIN_WIKI_SCOPE_RX` | empty | regex on the session's project slug; set it and only matching sessions see the docs root (others keep vault + memory) - applied by the file scan, the SQLite path and the dense daemon alike |
| `BRAIN_WIKI_DIRS` / `BRAIN_WIKI_SCOPE_RXS` | empty | further docs roots and their scope regexes, two `;`-separated parallel lists (`;` because a scope is a regex, where `\|` is alternation): root N is visible only to sessions whose slug matches regex N, an empty regex = every session. Roots are tagged `wiki`, `wiki2`, `wiki3`, ... in the index and in recall output, so one machine can carry several products' docs and each session sees only its own (`scripts/brain_wiki.py`). The layout and article shape recall reads well: [`docs/WIKI.md`](docs/WIKI.md) |
| `BRAIN_WIKI_EMBED` | `1` | `0` keeps the docs root out of the encoder (BM25 only) - for a very large tree |
| `BRAIN_ORPHAN_EXEMPT` / `BRAIN_WRITING_RULE` | `_drafts _archive refs focus`, empty | dirs where linkless files are fine by design; an optional rule name quoted in the orphan message |
| `BRAIN_SALIENCE_RX` / `_BURST` / `_WINDOW` / `_NEG_RX` | built-in, `3`, `5400`, built-in | the correction markers (extended regex, lower-case; English built in); hard warning after N corrections inside the window (seconds); negation phrases that cancel a match |
| `BRAIN_VERDICT` / `BRAIN_VERDICT_LEDGER` | `1` / `<vault>/knowledge/verdict-ledger.md` | the verdict ledger, on by default since 1.8.0 (`0` turns it off; `setup.sh` seeds the ledger file with its table header and never overwrites one that exists). On a correction `salience-inject.sh` prints the VERDICT block; the ledger is a markdown table (`time`, `signal`, `prompt` in at most twelve words, `in context`, `verdict`, `note`) that the model or you fill in, one row per correction, verdict `in-view`, `no-record`, `not-surfaced` or `not-a-correction`; a row you disagree with gets a new verdict, it is not deleted. `scripts/brain_verdict.py report` derives two counters per note and keeps them apart: rule load (`in-view`) and misses (`not-surfaced`). Rule load ranks the shelf candidates: at most seven notes, a name and one sentence each, written by hand into a `RULES:` line of the focus file (one enters, one leaves; no hook writes the focus file). Misses feed BM25 on both paths: a query sharing one content word with a `not-surfaced` row's prompt multiplies that note's score by 1.075, two or more words by 1.15; no other note loses score, and because the relevance gate reads the top note, a query that found nothing can now return the boosted note. The recall renderer also drops a FAIR handover note unrelated to the prompt on its first showing. No model call anywhere. `0`: every touched script and hook gives the same output as 1.2.3 |
| `BRAIN_EXPECT` | `1` | expectation memory (issues #18 and #19), on by default; `0` turns it off. A line `@expect YYYY-MM-DD[ HH:MM] <what you expect> · measure: <how it will show> · written: YYYY-MM-DD` in the focus file or one of your own decision records comes back in the DUE block on its day; close it on the same line as `@expect✓ held: ...`, `@expect✗ missed: ...` or `@expect✓ void: ...`. When the text just written to a decision record, a knowledge note, a hub note (`moc/`) or a focus file holds prediction wording (`BRAIN_EXPECT_RX`) and no `@expect` marker, one reminder sentence follows the write: never a block, at most once per instance in 15 minutes, and a write that carries `@expect` restarts that period (state in `<agent-config-dir>/brain-kit-state/expect-reminder/`); `full` profile only because it lives in `postwrite-check.sh`. The check is defined once in `hooks/_expect_remind.sh`, so a script of your own can call it after its own write (`docs/DISCIPLINE.md` §11). `scripts/brain_expect.py` counts open, held, missed and void lines and the hit rate held / (held + missed), void in neither; `--open` and `--closed` list them, missed first. A marker inside fenced code or an inline code span is a format example and is neither shown nor counted; backticks pair from the left, so a real line written between two code spans is shown and counted. The DUE block reads an `@due` marker by the same rule (1.8.0). With `0` (any value but `1`): `due-inject.sh` and `postwrite-check.sh` print the same bytes as 1.5.0, also on a vault that already holds `@expect` lines |
| `BRAIN_EXPECT_RX` | `expect\|estimate\|predict\|likely\|probably\|should hold\|to watch` | the words that make a write read like a prediction for the `BRAIN_EXPECT` reminder: an extended regex, case ignored, matched as whole words (`grep -w`), so "expected", "unexpected" and "unlikely" do not count; write `expect(ed)?` to take one of them in. Text inside fenced code, inline backticks and double quotes is not scanned. Set it to the language your records are written in; a broad pattern (any future tense) reminds on most writes and stops being read |
| `BRAIN_RECALL_K` | `5` | how many notes recall injects |
| `BRAIN_RECALL_MIN_WORDS` / `BRAIN_RECALL_FORCE` | `4` / `0` | prompts shorter than N words get no recall block at all ("go on", "yes do it": measured 88 such blocks, none of their notes ever opened); `BRAIN_RECALL_FORCE=1` exempts a deliberate manual lookup |
| `BRAIN_RECALL_REPEAT_FILTER` | `0` | `1` turns on the repeat filter: within a session, drop a note already shown since the last compaction when it is only FAIR and shares no word with the prompt, or when it is a handover-style note (hub, handoff, closing, compact) that has never been opened. First showing is never filtered, shared docs are never filtered, a fully filtered turn prints nothing rather than claiming no match, and a call without a session id (`brain-search`) is never filtered. Off by default since 1.2.0: the 1.1.x filter did not know about compaction and dropped notes the model no longer had in context |
| `BRAIN_DECISION_RECALL` / `BRAIN_DECISION_OBJECTION_DIRS` / `BRAIN_DECISION_WIDEN` | `1` / `research digs` / built-in English lesson words | decision-time recall: `0` turns it off (so does the file `<agent-config-dir>/brain-decision-recall.disabled`, which needs no restart); the folders whose notes make up the objection view, space separated, empty for no objection view; the words the second query adds when the first finds no research note |
| `BRAIN_RECALL_NEUTRALIZE` | `1` (off by default until 1.7.1; `0` restores the raw bytes) | removes zero-width characters and rewrites harness tags (`<system-reminder>` as `[tag: system-reminder]`) in what prompt recall and decision-time recall print; the vault is not edited (section "Recall hygiene and private mode") |
| `BRAIN_RECALL_FRESHNESS` / `BRAIN_STALE_DAYS` | `1` / `30` | adds `verified N days ago, basis: X` to the line of a vault knowledge note that has `last_verified:`, and STALE past the day limit unless the basis is `measured`; display only, the tier and the header counts do not change; `0` turns it off (off by default until 1.7.1) |
| `BRAIN_RECALL_FLOOR` | `0` | `1` prints a docs hit added by the docs pull, or scored under `BRAIN_DENSE_MIN` by the dense engine, as its title line only |
| `BRAIN_STATUS_BLOCK` / `BRAIN_STATUS_PAGES` / `BRAIN_STATUS_CHARS` | `1` / `2` / `1200` | the status block (section "What gets injected"): off switch, pages per prompt, characters per page; the file `<agent-config-dir>/brain-status.disabled` turns it off without a restart |
| `BRAIN_SHOW_SESSION` | `0` | `1` adds `session <first 8 characters of the session id>` to the clock line, the value of a record's `origin_session:` |
| `brain-recall.off` / `brain-write.off` (files) | absent | private mode, in `<project>/.claude/` or the agent config dir, no restart: prompt and decision-time recall read no note (one visible line per prompt instead; other injectors unaffected), or no Write, Edit, MultiEdit or NotebookEdit inside the vault |
| `BRAIN_RRF_RECENCY` | `0` | freshness bonus on the fused score (<= 1 day x1.10, 2-3 days x1.03, memory exempt). Off because it measured worse: hit@1 0.633 -> 0.533, MRR 0.739 -> 0.689 on a 30-query gold set. Kept live so you can test it against your own set |
| `BRAIN_STOPWORDS` | empty | extra stopwords (also `<root>/.brain-stopwords`) |
| `BRAIN_INDEX` | `sqlite` | BM25 reads `.index/brain.db` instead of scanning files; unset or a broken index falls back on its own |
| `BRAIN_EMBED` | `1` | `0` (set by `--no-embed`) keeps every encoder off: the write hook still updates the BM25 side, the sweeper exits at once |
| `BRAIN_EMBED_BUDGET` | `110` | seconds one sweeper round may spend encoding (the timer fires every 120 s); the rest waits for the next round, and every batch of 16 is committed as it is done. Not a number = 110 and a warning in the sweeper log. A manual `brain_index.py build --embed` or `update --embed` has no budget |
| `BRAIN_FOCUS_MAX` / `BRAIN_FOCUS_LINE_MAX` | `8500` / `1500` | the focus hook's whole output in characters (Claude Code shows the model only a 2-kilobyte preview of a hook output past about 10,000 characters), and the longest SUMMARY or NOW line before a warning (also where one line is clipped when the focus is cut) |
| `BRAIN_QUIET` | `1` | quiet hooks (1.9.0, issue #32): a block that has not changed is not printed again (due block, focus file, git lines; each comes back once after a compaction), prompt recall and decision-time recall show strong matches only, and the clock line loses its fixed suffix. `0` gives 1.8.0's output for all of them. The marks are `quiet_<session>_*` files in `<agent-config-dir>/brain-kit-state/`, swept after two days |
| `BRAIN_DUE_DIFF` | `1` | lines only (1.9.2, issue #37): once the due block has been shown in a stretch of a session, a change prints only the lines not shown before, under a header saying the whole block was shown earlier; a change that only removes lines prints nothing. The lines shown so far are in `quiet_<session>_DUETXT_<instance>` next to the quiet mark, cleared with it after a compaction. `0`: a change prints the whole block, as in 1.9.0 |
| `BRAIN_FOCUS_DIFF` | `1` | lines only for the focus file (1.9.3): once the file has been shown in a stretch of a session, a change prints only the lines not shown before, under a header saying the whole file was shown earlier; a change this very session made with Edit, Write or MultiEdit (read from the transcript after the previous prompt) prints nothing, and so does a change that only removes lines; a change larger than 70% of the file prints the whole file again. The shown copy is `quiet_<session>_FOCUSTXT_<instance>` and the transcript size at the previous prompt `quiet_<session>_FOCUSOFF_<instance>`, both next to the quiet mark and cleared with it after a compaction; one line per decision (`own`, `lines`, `removed`, `full`) in `brain-kit-state/focus-diff.log`. First week on the author's install: the prompt hooks' text per turn fell from 4,877 to 2,858 characters. `0`: a change prints the whole file, as in 1.9.0 |
| `BRAIN_SIGNALS` | unset | `quiet` (1.9.0): the two word-triggered reminders are recorded and not printed - the correction signal (`salience-inject.sh`, with its VERDICT block and the follow-up from `salience-postwrite.sh`) and the expectation reminder (`_expect_remind.sh`). The reminder writes one line per firing to `brain-kit-state/expect-reminder.log` either way: time, instance, place, matched words, `printed` or `counted` |
| `BRAIN_EMBED_SYNC` / `BRAIN_SWEEP_THREADS` | `0` / `4` | `BRAIN_EMBED_SYNC=1` makes the write hook embed inline again (the pre-1.1.1 behaviour: 14 s per edit on the tool path, for a machine with no timer). The thread count caps torch/BLAS in the sweeper: every core spinning measured slower than 16 threads on a 24-core box, and the sweeper shares the machine with the sessions |
| `BRAIN_RECALL_REMOTE` | `0` | `1` sends the usage counter's increment to the dense daemon (`GET /count` on `BRAIN_SEARCHD_URL`) instead of writing `recall_counts.json` - for a second machine that reads the vault over a network share, so the file has one writer |
| `BRAIN_EMBED_MODEL` / `BRAIN_RERANK_MODEL` | BGE-M3 / bge-reranker-v2-m3 | local model overrides |
| `BRAIN_SEARCHD_URL` / `_TIMEOUT` / `_PORT` | `127.0.0.1:8799`, `0.8`, `8799` | dense-recall daemon (recommended, `docs/DENSE_RECALL.md`); absent = BM25 only. Every call is logged to `<agent-config-dir>/brain-kit-state/dense_calls.log` (ok/miss, ms) so a silent fallback stays measurable |
| `BRAIN_DENSE_MIN` / `BRAIN_DENSE_JOIN` | `0.62` / `0.55` | dense cosine gates: answer-alone / enter-fusion |
| `BRAIN_DENSE_JOIN_ROOTS` | empty | per-root fusion gate, `wiki=0.48,wiki2=0.50`; a docs root whose gold sits lower than the vault's keeps its dense hits in the fusion |
| `BRAIN_EMB_MAX_TOKENS` / `BRAIN_Q_MAX_CHARS` / `BRAIN_DENSE_Q_MAX` | `192` / `1500` / `1500` | query length caps on the daemon (tokens, characters) and on the client side (characters). CPU encode time is linear in query length, so an uncapped paste of 2000 words took 30 s, lost its own dense half and blocked every other session behind the single-threaded daemon; capped, every length answers in under 0.8 s with no change to gold-set scores. The daemon reads `BRAIN_EMB_MAX_TOKENS` at startup |
| `BRAIN_PROJECT_NAME` / `_VOCAB` / `BRAIN_CWD_MARKERS` | empty | project scope filter (off by default) |
| `BRAIN_FOCUS_DIRS` / `BRAIN_ISOLATE_DIRS` | empty | directory globs where hooks speak, or stay silent |
| `BRAIN_CONSOLIDATE_CMD` | `claude -p --tools "" --strict-mcp-config` (prompt on stdin) | CLI used by the optional `--llm` consolidation path; a CLI named here gets the prompt as its last argument |
| `BRAIN_PERSEVERATION_GUARD` | `1` | `0` disables `identical-answer-stop.sh` (`full` profile only) |
| `HOOK_DRY_RUN` | empty | set to anything and the four gates that can block (`identical-answer-stop.sh`, `unsearched-absence-stop.sh`, `delivery-gate-stop.sh`, `postwrite-check.sh`) run their full logic but report instead of blocking: `DRY-RUN [hook] would have blocked: <reason>` on stderr, one line in `<agent-config-dir>/brain-kit-state/hook-dryrun.log` (mode 600), exit 0. Test a gate's negative case with `HOOK_DRY_RUN=1 bash hooks/<gate>.sh < payload.json`; a gate that has never shown red is an untested claim |
| `BRAIN_CTX_WINDOW` / `BRAIN_CTX_WARN` / `BRAIN_CTX_HARD` | `CLAUDE_CODE_AUTO_COMPACT_WINDOW` if set (the project's own compaction ceiling, from the environment or `<project>/.claude/settings.json`) clipped to the model's window, else the model's window: 200k, or 1M when a model id ending in `[1m]` is in `ANTHROPIC_MODEL` or the settings' `model` key, or a context above 200k has been seen (a `--model ...[1m]` flag on the command line is not visible to the hook: set `BRAIN_CTX_WINDOW=1000000` then) / 50% of the window / 65% of the window | context-inject thresholds. Per project, `<project>/.claude/ctx-thresholds` sets them without a restart - `WARN=120000` and `HARD=160k`, one per line, plain tokens or a `k` suffix; a five-file repo and a monorepo do not deserve the same threshold. An exported variable still wins. Until 1.1.1 the single warning sat at 80% and `HARD` had no default; on a narrowed window that warning came one tool result before auto-compaction |
| `BRAIN_SELF_COMPACT` | `0` (`setup.sh` writes `1` when you opt in) | self-compact is on only when this is `1` and `scripts/self-compact.sh` is executable, which is what `setup.sh` writes on a yes; `0`, or no line at all, keeps the context hook's older hard-threshold wording even when the script is executable (until 1.7.1 the two hooks that read the line took a missing one as `1`, against this page). The opt-in also writes the tmux session name to `<project>/.claude/self-compact-session` (`SELF_COMPACT_TMUX_SESSION` overrides it) and appends `docs/SELF_COMPACT_BLOCK.md` to the project's `CLAUDE.md` |
| `BRAIN_ABSENCE_GATE` / `BRAIN_ABSENCE_MAX_BLOCKS` / `BRAIN_ABSENCE_RX_FILE` | `1` / `2` / `<project>/.claude/absence-patterns` | the unsearched-absence gate: off switch, blocks per turn before the brake, and the claim-phrase file (one extended regex per line, replaces the built-in English list; `patterns/absence-claims.en.txt` is that list, `patterns/absence-claims.tr.txt` a Turkish one) |
| `BRAIN_DELIVERY_GATE` / `BRAIN_DELIVERY_RX_FILE` | `1` / `<project>/.claude/delivery-patterns` | the delivery gate (1.9.2): off switch, and the open-end phrase file (one extended regex per line, replaces the built-in English list; `patterns/delivery-open-ends.en.txt` is that list, `patterns/delivery-open-ends.tr.txt` a Turkish one). Decisions in `brain-kit-state/delivery-gate.log` |
| `BRAIN_DESK_REPOS` / `BRAIN_DESK_AUTHORS` | empty / empty | the desk ledger's repos (`owner/name`, space or comma separated; else `<BRAIN_ROOT>/desk-ledger.repos`, one per line, written by `setup.sh --desk-repos=`) and an optional author filter (logins; a bot's `app/` prefix and `[bot]` suffix are ignored). Nothing listed = the ledger does nothing |
| `BRAIN_UPDATE_CHECK` / `BRAIN_UPDATE_REMOTE` / `BRAIN_UPDATE_TIMEOUT` | `1` / the origin of the checkout `setup.sh` ran from, in its https form / `2` | the session-start update notice: `0` turns it off for good, the remote is where tag names are read from, the timeout bounds the single `git ls-remote` call |

**Docs roots.** `BRAIN_WIKI_DIR` and `BRAIN_WIKI_DIRS` take any folder of markdown. When the wiki is yours to shape,
[`docs/WIKI.md`](docs/WIKI.md) describes a layout recall reads well: a `wiki/` root with one folder per namespace
(`code`, `corporate`, `customer`, more as you need them), a `schema.md` and an index article, articles whose front
matter carries `namespace:` and `topic:`, and code paths written so that the `code:` line under a docs hit lists them.
It also shows how to give each namespace its own root and scope. The kit does not check any of it.

## Staying up to date

An installed kit knows its own version (`VERSION`, written by `setup.sh`) and releases are git tags.
At session start `hooks/update-notice.sh` compares the two and, at most once a day, says one line if
the remote has a newer `vX.Y.Z`:

```
brain-kit 1.1.0 is available (installed: 1.0.0). Nothing was downloaded and nothing changed.
```

What is checked: `git ls-remote --tags <remote>`, with a 2 s budget. What is sent: nothing - no
identity, no vault, no usage, and the call needs no account or key. What enters your context: a
version number and that sentence. Tag names are matched whole-line against `^v[0-9]+.[0-9]+.[0-9]+$`,
so a tag carrying free text cannot put words into your session. No network, a slow remote or no tags
at all means no output at all, and the check is skipped for the rest of the day either way.

Applying it is a separate, deliberate step - a hook that installed remote code by itself would be a
supply-chain hole:

```bash
export BRAIN_ROOT="${BRAIN_ROOT:-$HOME/brain}"   # the installer writes no shell profile
bash "$BRAIN_ROOT/scripts/update.sh"     # --dry-run to look first, --to v1.0.0 to pin a release
```

It moves to the tag (not to the tip of the branch), prints that release's CHANGELOG section and the
exact file list first, asks before writing, and copies anything you edited by hand into
`$BRAIN_ROOT/backups/<stamp>/` before replacing it. Your vault and your `settings.json` are never touched.
Of the skills, it refreshes only the ones `setup.sh` installed and you still have (caveman, five-gates,
brain-consolidate), backing up one you edited; skills of your own are left alone. A release that adds a new
hook needs `./setup.sh` re-run to wire it.
[`UPGRADE.md`](UPGRADE.md) is the same procedure written for the model that will carry it out. Turn
the whole thing off with `BRAIN_UPDATE_CHECK=0` in `<agent-config-dir>/brain-kit.env`.

## What this is not

- **Not an enforcement layer.** Nothing here gates a commit or refuses an action. Three hooks push
  back, all narrowly: the vault hygiene check (broken links, empty notes), the perseveration
  guard (`identical-answer-stop.sh`), which blocks only a byte-for-byte repeat of the previous
  turn's answer, and the unsearched-absence gate (`unsearched-absence-stop.sh`), which blocks a
  "no record of X" claim only when X was never searched in that turn, and at most twice per turn.
- **Not model gating.** brain-kit never inspects or restricts which model you are running.
- **Not a rulebook.** The habits that make this work - decision records, the "when to look"
  line, sparing weight tags, propose-then-approve consolidation - live in
  [`docs/DISCIPLINE.md`](docs/DISCIPLINE.md) as advice. Take what fits.
- **Not a hosted service.** No account, no telemetry. Every network call the kit makes: `setup.sh`
  installs the Python packages from PyPI and the first embed run downloads BGE-M3 from Hugging Face
  (once; `--no-embed` skips both); the optional update check - `git ls-remote --tags` against the repo
  you cloned, at most once a day, sending nothing, off with `BRAIN_UPDATE_CHECK=0` - and
  `scripts/update.sh`, which fetches tags only when you run it; the desk ledger's `gh` calls to GitHub,
  only when you listed repos; and the optional `--llm` consolidation path, which runs `claude -p` and so
  sends its prompt - built from your decision records and notes - to the model provider your Claude Code
  uses. The recall daemon listens on 127.0.0.1 only; nothing else leaves the machine.

## Turkish-aware stemming

Retrieval is bilingual by design. `brain_stem.py` strips Turkish agglutinative suffixes before
scoring (`ciroyu` -> `ciro`), so a query written with case and possessive endings still matches
the note that uses the bare root - which plain BM25 would miss entirely. Tokens are de-accented
first, and both English and Turkish stopwords are filtered. The stemmer only fires on tokens
longer than four characters and always leaves a root of at least three, so ordinary English
words pass through untouched. If you work in a third language, add its stopwords via
`BRAIN_STOPWORDS` - the rest already works, since BM25 does not care what language a token is.

## License

MIT. See [LICENSE](LICENSE).

---

Built by Burak Tuvay and Fable (Claude Fable 5) — a partnership, not a tool.
