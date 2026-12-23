# Changelog

What changed in each release, newest first. Versions are [semantic](https://semver.org/) and every
release is a git tag (`v1.0.0`) - the tag is what the update check reads, and `VERSION` next to your
install is what it compares against. Every tag also has a GitHub Release that carries the same section as
this file.

## [1.9.5] - 2026-12-23

Two mechanisms from the author's house, one installer option, a re-run that keeps every choice, and seven documentation
fixes from an outside reading of 1.9.4 (issue #48). The word gate blocks a changing tool call until the user gives an
explicit order; the observation stream records every tool call, reads included, and keeps a subagent's calls apart; the
installer can write the client's permission mode; the checkout is no longer taken for the project. Two hooks to wire and
one matcher to move: `UPGRADE.md`, "Coming from 1.9.4". The 13 December plan for this release also named a session index
and a dependency task graph; both were removed from the author's house on 19 December after their measurement window
(the graph replaced three false "ready" items with three missed ones, the index added nothing the daily record did not
say) and neither ships.

### Added
- The word gate, `hooks/word-gate-prompt.sh` (UserPromptSubmit) and `hooks/word-gate-tool.sh` (PreToolUse, every tool),
  with the classifier in `scripts/word_gate/`. The prompt hook keeps a mode per session: a read-only phrase in the user's
  own words locks it ("read only", "sadece sohbet", "salt oku", a bare "dokunma"), an explicit order in a sentence that is
  not a question opens it ("go ahead", "yap", "başla", "devam", "uygula", "düzelt" and about fifty more Turkish verbs in
  their imperative, first-person-plural, passive-request and third-person forms), a question, a stop word or a problem
  report is a warning turn that is counted and not blocked, and machine input (a task notification, a system reminder, a
  cross-session message) changes nothing. The tool hook denies a write, an edit or a Bash command outside a read-only
  allow list while the mode is locked; reads, a subagent without isolation and a message to another session pass. State
  in `<agent-config-dir>/brain-kit-state/word-gate/`, one log row per decision in `brain-kit-state/word-gate.log`.
  `--word-gate=no` leaves the hooks out, `BRAIN_WORD_GATE=0` turns them off, `BRAIN_WORD_GATE_PROBLEM=block` makes a
  problem report a locked turn. Measured in the author's house with Turkish prompts, 28 November to 12 December 2026:
  46 blocks, 20 right, 26 wrong because the order's verb was not in the list; those verbs were added on 12 December and
  the list here is that one. The English phrases are a plain word list, not measured. Ported with the 15 December change
  for Code Mode: the REPL and Poll tools are on the read list and each command inside the REPL is judged on its own.
- `setup.sh --permission-mode=auto|bypass|keep`: writes `permissions.defaultMode` into `<project>/.claude/settings.json`
  (`auto` or `bypassPermissions`; `keep`, the default, writes nothing; a value you set is never overwritten).
  `scripts/claude_settings.py` gained a `path A.B.C JSON` mode for it, which creates the objects on the way and replaces
  none. Measured on the author's install in auto mode, 15-19 December 2026: one refusal by the client's classifier (a
  subagent whose command carried a force push, a correct stop), one side effect (an interrupted desk message, fixed), no
  permission prompt.
- `BRAIN_OBSERVE_READS` (on by default): see Changed, `hooks/observe-mutations.sh`.

### Changed
- `hooks/observe-mutations.sh` runs on every tool (`PostToolUse` matcher `*`; until now `Bash|Write|Edit|MultiEdit`) and
  writes one line per call: file tools with their path, Grep and Glob with the pattern, Agent with its description,
  WebSearch with the query, WebFetch with the host only, the rest with the tool's name; shell reads (cat, grep, sed -n)
  still leave no line. A subagent's calls (the `agent_id` field, else a transcript named `agent-*.jsonl`) go to
  `_drafts/observations-agent_<instance>_<day>.md`, each line starting with eight characters of the agent id; the main file
  stays the consolidation input, and the hyphen keeps the agent file out of its `observations_*` pattern. On the author's
  install on 13 December about 250 of a day's 447 lines came from subagents and were read as the house's own work. Every
  line is at most 160 characters including its prefix, and the token and password mask applies to every tool's line (until
  now only to Bash). Measured 14-19 December with reads included: about 89 lines and 7.7 KB a day, the hook 265-275 ms.
  `BRAIN_OBSERVE_READS=0` restores the mutation-only stream; `BRAIN_DRAFTS_DIR` puts the files elsewhere. `setup.sh` moves
  the existing entry under the new matcher on a re-run.
- `setup.sh` keeps every option on a re-run (B3). `brain-kit.env` now also carries `BRAIN_PROJECT`, `BRAIN_CAVEMAN`,
  `BRAIN_IDLE_COMPACTION`, `BRAIN_THINKING_UPDATES`, `BRAIN_PRUNE_REPORT`, `BRAIN_TIMERS`, `BRAIN_PERMISSION_MODE` and
  `BRAIN_WORD_GATE`, and a run without the flag takes each from there; the caveman question shows the earlier answer as
  its default. Until now a re-run without the flag put each of these back to its default, and `UPGRADE.md`'s "a re-run
  keeps every choice" held only for the root, the vault, embeddings, the profile and self-compact.
- `setup.sh` no longer takes the checkout for the project (B2). When the project resolves to the cloned folder itself,
  as it did in the Quick start, the installer skips the context window, the two client settings, the permission mode
  and self-compact, prints why, and does not record the clone as `BRAIN_PROJECT`; everything user-level is installed as
  before. Until now those writes landed in `<clone>/.claude/settings.json`.
- `scripts/update.sh` copies `scripts/word_gate/*.py` with the other files.

### Documentation
- README "Recommended Claude Code settings": the Concise row gains the measurement on four more of the author's
  instances (the week before against the week after the setting, 2,322 answers with a mean of 348 characters and 79
  length-gate blocks against 1,879 with a mean of 310 and 43; one instance did not get shorter), and a row for the
  permission mode. New sections "The word gate" and the installer options of this release; the architecture drawing and
  the prostheses table carry the two hooks.
- From the outside reading of 1.9.4, verified on `306be3d`: the README lists all seven installer questions (it said
  three); the delivery gate's description matches the 1.9.3 list (an option or a question left to the human; a bare "not
  tested" no longer blocks); the rule "coming from more than one release back, apply the sections oldest to newest"
  moved to the top of UPGRADE; UPGRADE and WINDOWS.md carry a Windows update path (`update.sh` in Git Bash, the venv
  interpreter where `python3` may be the Store placeholder); README commands that use `$BRAIN_ROOT` set it first, since
  the installer writes no shell profile.

### Measured on this release
- The acceptance script for this release (59 checks in a throwaway home against the 1.9.4 tree: the observation stream,
  the word gate, the settings writer's path mode, the installer's wiring, matcher move, checkout guard, re-run and
  permission mode, syntax): Linux 59 of 59 on the final tree; Mac (bash 3.2.57, Python 3.9.6) 43 of 43 with the installer
  group skipped, since the stock Mac Python is below the 3.10 the installer asks for, as on every release. The container
  acceptance run (clean install, re-install, upgrade from 1.1.1, bash 3.2 syntax on 34 shell files, Python 3.9 compile on
  43 scripts, secret scan, recall over 2,003 notes): 22 of 23 on the first run, the one failure being the internal-trace
  scan, which found three lines in the new word gate files carrying names from the author's house; the names were
  replaced and the scan re-run, 3 of 3. Clean install 4 s with 23 hook entries, upgrade from 1.1.1 rc 0 with the user's
  settings and env kept, recall median 222 ms.
- Windows, measured after the release on the same day, on a fresh Windows 11 Enterprise Evaluation 26H2 virtual machine
  (8 GB, no Git, no Python, no jq) set up along WINDOWS.md: the winget step failed in an SSH session with
  `0x8a15000f` and the page's download path was used instead (Git 2.56.1, Python 3.12.10, jq 1.8.2); then the
  acceptance script 59 of 59 in Git Bash, a real `--no-embed` install rc 0 with 23 hook entries, `install-check.sh`
  5 of 5, the observation stream and the word gate exercised on the installed hooks, and the upgrade from a 1.9.4
  install moved the observe entry under `*` once (23 entries). The acceptance script itself needed three Windows
  changes (a `--binary` jq for the raw trees, CR-tolerant state reading, the installer's `C:/` path form for the
  seeded 1.9.4 entry); the kit did not.

## [1.9.4] - 2026-12-12

One documentation release (issue #46): the consolidation skill's task text, the lines a model hands to its subagent, is
written in the positive form, what the output is, in place of a list of prohibitions. No code changes. `scripts/update.sh`
refreshes the skill on an install where `setup.sh` put it and nobody edited it by hand.

### Changed
- `skills/brain-consolidate/SKILL.md`: step 2 gives a four-part task text (goal, why, output, done-when with the
  subagent's own check) in the positive form: "exactly one file, written with the Write tool, with these five sections;
  every statement comes from the prompt file, every note name from its valid-notes list, a credential-looking value is
  written as `<redacted>`". The description and the limits follow the same form ("the report draws only on the prompt
  file" where 1.9.3 said "the agent adds no information that is not in the decision records"). A new section, "Why the
  positive form", carries the measurement: on 5 December 2026 the author's task said "Write only; Edit is not allowed",
  and the subagent used Edit twice on its own report file to fix a mistake of its own, then rewrote the file with Write.
  The vault was untouched; the rule was still crossed twice within one run, by the reflex of correcting one's own output.
  A prohibition names one thing to avoid and leaves every other path open; a statement of the output leaves one path.
- `docs/DISCIPLINE.md` 6: one sentence pointing at that task text, and "report them as noise" in place of "treat them as
  noise, not as a note to create".

### Measured
- The 5 December incident above is the measurement behind the change. No code moved: `bash -n` on every shell file and
  `py_compile` on every script pass as in 1.9.3, and the container acceptance run (clean install, re-install, upgrade from
  1.9.3, bash 3.2 syntax, secret scan, recall on 2,003 notes) was repeated on this tree: 23 of 23 in 76 s; clean install
  4 s, upgrade from a 1.9.3 install rc 0 with the user's settings and env kept, recall median 237 ms. Not run on a Mac or
  on Windows: the change is one markdown file.

## [1.9.3] - 2026-12-12

What the author's install has run and measured since 1.9.2, in one release (issue #44; closes #39, #40, #41, #43). The
focus file repeats only its new lines, and nothing at all when the session itself just edited it; a pruning report
counts what the kit and your rules cost every second Monday; the installer writes two Claude Code settings that each
cost the author an answer on screen; the delivery gate drops the phrase class that was wrong 15 times out of 15; the
usage report stops counting Code Mode's REPL records as API calls; two notes on the client's Concise style and Code
Mode, with the numbers. Nothing new to wire: `UPGRADE.md`, "Coming from 1.9.2".

### Added
- `BRAIN_FOCUS_DIFF` (on by default): once the focus file has been shown in a stretch of a session, `hooks/_focus_inject.sh`
  prints only the lines not shown before when the file changes, under a header saying the whole file was shown earlier.
  A change this very session made itself (an Edit, Write or MultiEdit on the file after the previous prompt, read from
  the transcript) prints nothing - the model wrote the line a moment ago; a change that only removes lines prints
  nothing; a change larger than 70% of the file prints the whole file again; after a compaction the whole file comes
  back once, as in 1.9.0. The shown copy is `brain-kit-state/quiet_<session>_FOCUSTXT_<instance>`, the transcript size
  at the previous prompt `..._FOCUSOFF_<instance>`, both next to the quiet mark and cleared with it; one line per
  decision (`own`, `lines`, `removed`, `full`) in `brain-kit-state/focus-diff.log`. Measured on the author's install:
  on 30 Nov 2026 the focus file was printed in full 37 times in one session, 270,946 of the 512,153 characters the
  prompt hooks printed, and most of the changes were the session's own edit; with lines-only output the prompt hooks'
  text per turn fell from 4,877 to 2,858 characters over the first week (1-8 Dec), the focus share of it from 53% to
  30%. `0` prints the whole file at every change.
- `scripts/prune_report.py` and `scripts/systemd/brain-prune-report.{service,timer}`: one page of counts every second
  Monday (06:10, even ISO weeks; `--force` any day, `--days N`, `--out DIR`) in `<vault>/_drafts/prune-report-<date>.md`,
  deleting nothing: the gates' decisions and blocks in the window from their logs, the verdict ledger's rows per
  verdict, the hooks wired in `settings.json` and any entry whose file is gone, each `CLAUDE.md`'s size, sections and
  words in capitals, the auto-memory files and how many have not changed in 90 days, skills, timers, the flags waiting
  in `_drafts`; the last section turns them into questions with the number next to each (a gate with 0 blocks, a flag
  older than a week, a `CLAUDE.md` past 20 KB, memory files older than 90 days). `setup.sh` installs the timer with the
  others (`--prune-report=no` leaves it); without systemd it prints the cron line. The author's house ran the page for
  two weeks before this: two runs, three decisions taken by the human from a number on it (fourteen memory notes kept,
  one hook removed, one gate removed after 19 false blocks against 0 real ones).
- `scripts/claude_settings.py`: writes one key or one `env` entry into a `settings.json` and leaves the rest of the
  file alone; a key that is present is kept and reported unless `--force`. `setup.sh` uses it for the context window
  and for the two settings below.
- `setup.sh` writes two Claude Code settings into `<project>/.claude/settings.json`, only when the key is absent (#39):
  `"idleCompaction": false` (`--idle-compaction=keep` skips it) - Claude Code 2.1.337 compacted a session that was only
  waiting for the human, at 440k and at 248k of a 1M window on 7 Dec 2026, and the answer to the human's last question
  went off the screen with it; thirteen "auto" compactions since 22 Nov on that install had the same cause - and
  `CLAUDE_CODE_THINKING_DISPLAY_UPDATES=0` in `env` (`--thinking-updates=keep` skips it) - with the thinking display in
  its "updates" mode an answer written between two tool calls is folded into the collapsible thinking view and never
  shown: eleven such answers in five days, three of them answers the human was waiting for. The variable takes effect
  in the running session, so the installer no longer says "restart the session: settings env is read at startup"; it
  says what it wrote.
- `README.md`, "Recommended Claude Code settings" (#43): the two settings above, the client's Concise output style
  (seven days before and after on the author's install, screen answers only: 1,001 answers, mean 520 characters, 48
  over 1,500, 30 length-gate blocks, against 527 answers, mean 384, 7 over 1,500, 2 blocks; the kit does not switch it
  on) and Code Mode (`CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1`; 23 hours on two instances: tool calls per request 5 to 6
  times higher, total tokens +18% on one and -46% on the other, turns that run for hours; not set by the kit).
- `docs/DISCIPLINE.md` 5, the answer-once rule (#40): the answer to the human is the final text of the turn, written
  once - not a sentence before the first tool call that the end expands, not an answer between two tool calls, not a
  closing recap. Eleven mid-turn answers lost in five days on the author's install are the measurement behind it.

### Changed
- `hooks/delivery-gate-stop.sh`, `patterns/delivery-open-ends.en.txt`, `patterns/delivery-open-ends.tr.txt`: the gate
  matches one class, an option or a question handed back to the human. The 1.9.2 lists also matched a check the answer
  said it did not do ("not tested", "unverified", "could not measure"); on the author's install, 1-8 Dec 2026, that
  class blocked 15 times and every one of them was a report about something outside the task (what was not measured,
  and why), while the option class blocked 5 times, all real. The fallback list inside the hook and the reason text
  follow. A project file of your own (`<project>/.claude/delivery-patterns`) is not touched.

### Fixed
- `scripts/usage_report.py` (#41): a Code Mode session's REPL-side tool calls, written to the transcript as assistant
  records with `model: "<synthetic>"`, zero usage and no `requestId`, were counted as API calls: one 23-hour session
  reported 8,202 calls for 1,531 real ones and a context per call of 47k instead of 252k; token totals were right.
  A call is now keyed on `requestId` (then `message.id`, then `uuid`), and a record with a `<synthetic>` model or an
  all-zero usage is skipped. `README.md` and `docs/DISCIPLINE.md` 9 name the third trap.

### Measured
- Linux (Ubuntu 24.04, bash 5.2.21, Python 3.12.3, jq 1.7), 43 checks of the items above against the 1.9.2 tree in a
  throwaway home (`sinama193.sh`): 43 of 43. Among them: the focus file prints in full on the first prompt, nothing while
  unchanged, one line under the lines-only header when a line is added from outside, nothing when the session's own
  Edit record stands in the transcript after the previous prompt (log: `own`), nothing when a line is only removed
  (`removed`), the whole file again when the change is larger than 70% of it (`full`), with `BRAIN_FOCUS_DIFF=0`, and
  after the quiet marks are cleared, where 1.9.2 printed the whole file for the same one-line change; a 1,600-character
  added line is clipped in the lines-only output with the focus-rule warning first; without a session id everything is
  printed. The gate passes "was not tested" where 1.9.2 blocked it, blocks "let me know if", "shall I also ...?" and
  "want me to" (the fallback list inside the hook too), passes the Turkish "sınanmadı" and blocks "istersen" from the
  shipped Turkish file, and neither pattern file carries the dropped class. `claude_settings.py` creates a missing file,
  reports an unchanged value, keeps a key you set and overrides it only with `--force`, adds an env entry beside the
  ones there, and leaves a file that is not JSON alone with exit 1. The pruning report writes its six sections from
  fabricated logs (2 decisions and 0 blocks, 2 and 1), ledger rows, a wired hook whose file is gone, a 33-byte
  `CLAUDE.md`, a memory file and a flag dated 2025, lists the silent gate, the old flag and the old file under
  Decisions, honours `--out` and `--days`, and says "no gate log" and "ledger not found" instead of raising when there
  is nothing to read. `setup.sh` refuses a wrong value for each of the three new flags and lists them in `--help`.
- Mac (macOS 27.2.1, Apple silicon, bash 3.2.57, 12 December 2026), the same 43 checks in a throwaway directory, both
  trees unpacked from an archive, nothing installed: 43 of 43 with Homebrew Python 3.14.6, and 43 of 43 again with
  Apple's Python 3.9.6.
- Linux acceptance run (Ubuntu 24.04 container: README prerequisites, clean install, re-install, upgrade from 1.9.2,
  bash 3.2 syntax on 32 shell files, Python 3.9 compile and a 3.10+ construct scan on 28 scripts, secret scan over 111
  commits, recall on a vault of 2,003 notes): 23 of 23 in 78 s. The clean install takes 4 s, wires 21 hook entries and
  writes both settings (`written idleCompaction=false`, `written env CLAUDE_CODE_THINKING_DISPLAY_UPDATES=0`); the
  re-install reports both `unchanged`; the upgrade from a 1.9.2 install writes them, ends with 22 entries (the user's
  own kept), no entry missing, no matcher left on an older value, no duplicate, and the user's three env values as they
  were; the container has no systemd, so the installer prints the cron line for the pruning report; recall median 239 ms
  over 2,003 notes, the positive check finds a note written a moment earlier in 201 ms; the largest hook output is
  8,454 characters, under the 9,000 ceiling, and every hook exits 0.
- Not measured on Windows: no machine is available. The new code is shell and Python that the Mac run exercised under
  bash 3.2 and Python 3.9; the Windows layer (`_platform.sh`) is untouched, and the lines-only check reads the transcript
  path through `brain_fp` as the other hooks do.

## [1.9.2] - 2026-12-06

Two things the author's install has run for a week and four open bugs, in one release (issues #37, #16, #24, #25,
#26). The due block repeats only its new lines; a new Stop gate sends back an answer that ends on "not tested" or
"let me know if"; the consolidation script reads both spellings of the superseded field and retries a report that
failed its gate; a plain line in `brain-kit.env` no longer overrides a variable you exported; a vault path with an
apostrophe installs; the verdict ledger survives a non-UTF-8 byte in the path; private mode sees MultiEdit and
NotebookEdit. One new hook to wire and one matcher to move: `UPGRADE.md`, "Coming from 1.9.1".

### Added
- `hooks/delivery-gate-stop.sh` (#37; `full` profile): a Stop hook that blocks, once per turn, an answer whose final
  text ends on a check it says it did not do ("not tested", "unverified", "I did not measure") or on an option handed
  back to the human ("let me know if", "want me to", "shall I also ...?"). The reason carries the phrase and three
  rules: do the thing now if it is inside the task, record it if it is outside, never offer it; and add at most two
  lines, the answer on screen is not rewritten or repeated. Fenced code and double-quoted text are not scanned, the
  second pass of the same Stop goes through, a subagent's transcript is not read, "do you approve?" is not an open
  end on purpose. English phrases built in (`patterns/delivery-open-ends.en.txt`); `<project>/.claude/delivery-patterns`
  or `BRAIN_DELIVERY_RX_FILE` replaces them (a Turkish set ships as `patterns/delivery-open-ends.tr.txt`);
  `BRAIN_DELIVERY_GATE=0` turns it off; `HOOK_DRY_RUN` reports instead of blocking; one line per decision in
  `brain-kit-state/delivery-gate.log`. On the author's install the same gate ran for five days before this release:
  140 turn endings, 10 blocks, 5 of them real (two option sentences withdrawn, three measurements done in the same
  turn), the other 5 on turns with no tool call where the sentence reported a state; the six rewrites cost 1.73 million
  cached input tokens and 1,282 output tokens in all; 0.47-0.55 s per Stop.
- `hooks/_env.sh` (#24): one loader, sourced by every hook in place of `set -a; . brain-kit.env; set +a`. It remembers
  the `BRAIN_*` variables exported when the hook starts, sources the file as before and puts those values back, so
  the README's rule - an exported value wins - now holds for every line form, the `NAME="${NAME:-value}"` lines
  `setup.sh` writes and a plain `NAME=value` or `export NAME=value` line you add. Until 1.9.1 a plain line replaced
  the exported value in the hooks while the three scripts kept it; on a fork a stale plain `BRAIN_DIR` line sent every
  hook to a directory that no longer existed, silently. A file the shell cannot read to the end now gets one line on
  the hook's stderr naming it. No process is started for the save and the restore.
- `BRAIN_DUE_DIFF` (#37, on by default): once the due block has been shown in a stretch of a session,
  `hooks/due-inject.sh` prints only the lines not shown before when the block changes, under a header saying the
  whole block was shown earlier; a change that only removes lines prints nothing; after a compaction the whole block
  comes back once, as in 1.9.0. The lines shown so far are in `brain-kit-state/quiet_<session>_DUETXT_<instance>`,
  next to the quiet mark and cleared and swept with it. Measured on the author's install over five days, 132 changes
  of the block: 119 printed nothing and the rest 3,076 characters in all, where printing the whole block at every
  change would have been 579,577; the hook's run time did not move (1.20-1.25 s with, 1.21-1.29 s without). `0`
  prints the whole block at every change, as 1.9.0 did.

### Fixed
- `setup.sh` (#25): a vault or root path holding an apostrophe (`/Users/me/John's Vault`) was written into
  `brain-kit.env` as `NAME="${NAME:-/Users/me/John's Vault}"`, which bash cannot read past (it pairs single quotes
  inside that word), so every setting below the line was empty and the hooks fell back to the default vault with one
  "unexpected EOF" line on stderr. `q()` now writes the quote as `$(printf '\047')`, the one spelling that reads back
  as an apostrophe under bash 3.2, bash 5 and dash alike (`'\''` broke the parse in bash, `\'` kept the backslash);
  backslash, double quote, dollar and backtick are escaped as before, and an exported value still wins over the line.
- `scripts/brain_consolidate.py` (#37): `superseded-by:` and `superseded_by:` are one field (`_fm` maps the hyphen
  form to the underscore key; on the author's vault 260 notes carried one spelling and 31 the other), and a note that
  is already superseded under either spelling, or by `status: superseded`, is no longer offered as a supersede
  candidate - the `neighbors()` docstring promised that and the code did not check. With `--llm`, a report that fails
  the gate is tried once more with the gate's findings appended to the prompt, and the attempt with fewer failures is
  written; until now the failed report was written as it came, and on the author's install one waited six days behind
  its flag over a single ghost link. The retry is one `verify-fail-retry` line in the run log.
- `scripts/brain_verdict.py` (#26): `report` and `moment` exited 1 with a traceback when the vault path held a byte
  that is not valid UTF-8 and the locale was a UTF-8 one (Python carries the byte as a surrogate and stdout refused to
  encode it); inside the hook the `VERDICT:` line then appeared without its instruction. stdout and stderr are now
  reconfigured with `surrogateescape` at start, so the byte goes out as it came in, the way `brain_env.load()` reads it.
- `hooks/vault-write-guard.sh`, `setup.sh` (#16): private mode's write side is wired on
  `Write|Edit|MultiEdit|NotebookEdit` and reads `notebook_path` as well as `file_path`; until 1.9.1 a MultiEdit or
  NotebookEdit into the vault went through unseen while the flag file said writes were off. A re-run of `setup.sh`
  moves an entry wired under `Write|Edit` to the new matcher (the 1.9.1 wiring step).

### Measured
- Linux (Ubuntu 24.04, bash 5.2.21, Python 3.12.3, jq 1.7), 41 checks of the items above against the 1.9.1 tree in a
  throwaway home (`sinama192.sh`): 41 of 41. Among them: the due block prints its three lines once, nothing while
  unchanged, one line under the lines-only header when one item is added, nothing when one is removed, and the whole
  block again with `BRAIN_DUE_DIFF=0` or after the quiet marks are cleared, where 1.9.1 printed all three lines for
  the one-line change; the gate blocks "was not tested ... let me know if" with the phrase in the reason and passes a
  finished answer, the phrase inside fenced code, the phrase inside double quotes, the second pass of the Stop and
  `BRAIN_DELIVERY_GATE=0`, reports under `HOOK_DRY_RUN`, takes the project's own pattern file in place of the built-in
  list, reads the transcript's last text when the client sends no `last_assistant_message`, and logs every decision;
  `_fm` gives `superseded_by` for the hyphen spelling where 1.9.1 kept the hyphen key, the superseded neighbour is
  left out where 1.9.1 offered it, and a fake CLI that fails the gate once is called twice and the clean report written
  where 1.9.1 called it once and kept the failed one; the apostrophe path reads back unchanged under bash and sh with
  an exported value still winning, where 1.9.1's line stopped at "unexpected EOF"; the loader gives the exported value
  over a plain line under bash and sh, a real hook guards the exported vault instead of the stale line's folder, and
  an unreadable file is named on stderr; `report` exits 0 on the non-UTF-8 path where 1.9.1 exited 1; a NotebookEdit
  and a MultiEdit into the vault are denied and a write outside it is not touched; `bash -n` and `py_compile` pass on
  every file.
- Mac (macOS 27.2.1, Apple silicon, bash 3.2.57, Apple Python 3.9.6, jq 1.7.1, 6 December 2026), the same 41 checks in a
  throwaway directory, both trees unpacked from archives, nothing installed: 41 of 41. The first run of the checks on
  both systems read 37 of 41: the gate's reason came out without the phrase (a `'` inside a jq string ends the
  string; brackets now), and the project pattern file was never read because a tab-separated `read` of the hook input
  dropped the empty `transcript_path` field and put the cwd in its place (one `@sh` assignment now). Both are in the
  hook that shipped.
- Linux acceptance run (Ubuntu 24.04 container: README prerequisites, clean install, re-install, upgrade from 1.9.1,
  bash 3.2 syntax, secret scan, recall on a vault of 2,003 notes): 23 of 23. Clean install in 3 s with 21 hook entries;
  a re-install keeps the user's own lines and entries; the upgrade from a 1.9.1 install ends with 22 entries (the
  user's own kept), no entry missing, no matcher left on the older value, no duplicate, and the user's three env values
  as they were; recall median 217 ms over 2,003 notes, the positive check finds a note written a moment earlier in
  205 ms; the largest hook output stays under the 9,000-character ceiling and every hook exits 0.
- Not measured on Windows: no machine is available. The changes are shell and Python that the Mac run exercised
  under bash 3.2; the Windows layer (`_platform.sh`) is untouched.

## [1.9.1] - 2026-12-01

Four ranking fixes that have run on the author's install since September (issues #30, #33, #34, #35): the index no
longer loses the tail of a long section, the dense engine applies the superseded penalty that BM25 already applied, a
note opened from a shell command counts as read, and a note whose name says it summarises never weighs more than
`hub`. No new hook. One wiring line changes (`recall-usage-count.sh` on `Read|Bash`) and the index is split once more
with the new chunker: both steps are in `UPGRADE.md`, "Coming from 1.9.0".

### Fixed
- `scripts/brain_embed.py`, `scripts/brain_index.py` (#33): a section longer than 4,000 characters was cut and its
  tail was in no chunk, so neither engine could find it. `pieces()` splits such a section into consecutive pieces of
  at most 3,400 characters under the same heading (cut at blank lines, then at line ends, then by character; a piece
  after the first starts with the heading line), and the index stores one row per piece. On one 37,822-character
  record of the author's vault, 12 sections: 12 chunks and 28,275 characters before, three of them cut and 25.1% of
  the file in no chunk; 18 pieces and 37,756 characters after, nothing cut. `chunk_file()` stays as a name and returns
  the same pieces. `brain_index.py update --rechunk` splits every file again and keeps each vector whose text did not
  change, so the upgrade re-embeds only the pieces of long sections. The file-scan path (`brain_bm25._corpus`, used
  when `BRAIN_INDEX` is not `sqlite`) still cuts at 4,000 characters; its comment says so.
- `scripts/brain_searchd.py` (#35): the dense daemon ranked by cosine alone, so a note whose `status:` says it is
  superseded (or that carries `superseded-by:`) lost nothing on that side while both BM25 paths halved its score. The
  daemon now reads `files.sup` with the row and multiplies the cosine by `SUP_W` (0.5, the value `brain_bm25` uses)
  before ordering, so the fusion sees the penalised value. No age decay on the dense side, as before: the cosine is
  compared with absolute thresholds there.
- `hooks/recall-usage-count.sh`, `scripts/brain_usage_count.py`, `setup.sh` (#34): a note opened with `cat`, `sed`,
  `head`, `tail`, `less`, `more`, `bat` or `nl` in a Bash call now counts as read. The hook is wired on `Read|Bash`;
  the Python side takes the `.md` paths the command names, a relative path against the call's working directory and
  a preceding `cd`, at most five per call. On the author's install 283 of 382 vault note reads in one two-day window
  came through Bash, and the counter saw none of them.
- `scripts/brain_bm25.py`, `scripts/brain_index.py` (#30): a note whose name says it summarises (hub, handoff,
  handover, closing, compact) never weighs more than `hub` (0.85), whatever its `weight:` tag says, and the index's
  `hw` column carries the same cap. Measured on the author's vault over 12 prompts: of the 16 top-5 slots the
  multiplier moved, 4 were instance hubs tagged canon and off topic; after the cap, 0. `README.md` and
  `docs/DISCIPLINE.md` say so.

### Measured
- Linux (Ubuntu 24.04, bash 5.2, Python 3.12, numpy 1.26), 16 checks of the items above against the 1.9.0 tree in a
  throwaway home (`sinama191.sh`): 16 of 16. Among them: a 9,000-character section becomes 11 index rows where 1.9.0
  stored 4 and a short note keeps its 3; a word in that section's tail is found by BM25 over the index in 1.9.1 and not
  in 1.9.0; `update --rechunk` keeps the vector of every unchanged piece and invents none; a `cat` and a `sed` after
  `cd ~/...` in a Bash call each add one to the counter, a `Read` adds one as before, an `ls` adds nothing; the dense
  daemon returns 0.5 for a superseded note and 1.0 for the live copy of the same text where 1.9.0 returned 1.0 for
  both; a canon-tagged hub page is stored with `hw` 0.85. The wiring step was run against a settings file that held
  the hook under `Read` next to a user's own hook: the kit hook moved to `Read|Bash`, the user's stayed, a second run
  changed nothing.
- Mac (macOS 27.2.1, Apple silicon, bash 3.2.57, 1 December 2026), the same 16 checks in a throwaway directory, both
  trees unpacked from archives, nothing installed: 16 of 16 under the stock Python 3.9.6 (numpy from the user site),
  and 14 of 14 under Homebrew Python 3.14.6 with the two dense checks skipped because that interpreter has no numpy.
  The first stock-Python run read 14 of 16: the check script had looked for numpy under the caller's home and then run
  the checks under a throwaway one, where the user site is not on the path; the script now passes the real user base
  through and looks for numpy where the checks run.
- Linux acceptance run (Ubuntu 24.04 container: README prerequisites, clean install, re-install, upgrade from 1.9.0,
  bash 3.2 syntax, secret scan, recall on a vault of 2,003 notes): 23 of 23. Clean install in 3 s with 20 hook entries;
  a re-install keeps the user's own lines and entries; the upgrade from a 1.9.0 install moves the usage hook from
  `Read` to `Read|Bash` and leaves the other 20 entries and the user's three env values as they were; recall median
  229 ms over 2,003 notes, the positive check finds a note written a moment earlier in 199 ms. The first run of the
  same suite read 20 of 23: its one real failure was that upgrade check, which found the hook still under `Read`; the
  wiring change above came out of it, and the other two non-passes were the container failing to fetch the archive's
  package index at that moment.
- Not measured on Windows: no machine is available. The changes are Python and one `case` line in a POSIX shell
  script; nothing was run there.

## [1.9.0] - 2026-11-30

Quiet hooks (issue #32). The hooks stop repeating themselves: a block that has not changed is not printed again,
recall shows strong matches only, and the lines that were information lose their standing instructions. On the
author's install the hook text in front of the model averaged about 6,500 characters per prompt before these changes
and between 1,150 and 1,500 after; they have run on three instances there since 29 and 30 November 2026, and this
release is the kit's counterpart of what runs there. One switch, `BRAIN_QUIET`, on by default; `0` gives 1.8.0's
output. A second switch, `BRAIN_SIGNALS=quiet`, records the two word-triggered reminders without printing them and is
off unless set. No new hook to wire and nothing to re-run: `scripts/update.sh` brings the code (`UPGRADE.md`, "Coming
from 1.8.0").

### Changed
- `hooks/due-inject.sh`: the due block is printed once per day and per stretch of a session between two compactions,
  and again when its content changes. The header names the block (`DUE (<instance>; shown again only when it
  changes):`) and an `@expect` line is marked `EXPECTATION:` without the standing "write the outcome". Before, an
  overdue expectation came back on every prompt of the day.
- `hooks/_focus_inject.sh`: a focus file that has not changed since it was shown is not printed again; when that last
  showing was truncated, one line says the whole file is not in context. The git lines are printed when they change.
  The header is informational, and the long-line warning is printed as before. On the author's install one 10,741
  character focus file had been 68,189 of the 84,086 characters the hooks printed in the turns counted.
- `scripts/brain_recall_print.py`: the record list is the strong matches only, at most three, each as its title line
  with the path and without the excerpt lines; belief lines are not printed; a docs hit that is there only by the
  docs pull is left out; the header counts what was shown and what was not. When nothing is strong the block is one
  line, `AUTO-RECALL: no strong match (N fair not shown).` A manual search (`scripts/brain-search`) is not filtered.
- `scripts/brain_decision_recall.py`: the list is shown once per record in a stretch of a session, holds the strong
  matches only, in informational wording, and nothing is printed when no note matches strongly. Before, six writes
  to one handover record brought the same seven notes six times.
- Strength needs the dense engine: a BM25-only hit has no cosine and always reads FAIR. In a turn where the dense
  engine did not answer, neither renderer cuts by strength: prompt recall prints 1.8.0's list shortened to three
  lines, decision-time recall prints 1.8.0's two views. An install without the embedding model keeps its recall.
  While the dense engine does answer, a note that matches by keywords alone has no cosine, reads FAIR and is not
  shown; its name is in `recall-quiet.log` and `scripts/brain-search` finds it.
- `hooks/time-inject.sh`: the clock line no longer ends with the fixed note about relative dates.
- `hooks/sessionstart-compact-pointer.sh`: after a compaction the "already shown" marks of this session are removed,
  so the due block, the focus, the git lines and each record's decision-time list appear once more in the new
  context. The marks are `quiet_<session>_*` files in `<agent-config-dir>/brain-kit-state/`; the renderer sweeps
  those older than two days.

### Added
- `brain-kit-state/recall-quiet.log`: one line per recall with the names of the notes shown and the notes left out
  (`epoch|session|shown|left out`, a `+` in front of a name that was over the cap, and a fifth field
  `decision:<file>` for decision-time recall). Without it nothing could answer "was a note that got cut needed
  later".
- `brain-kit-state/expect-reminder.log`, written by `hooks/_expect_remind.sh`: one line per firing of the expectation
  reminder (`time|instance|place|matched words|printed or counted`). Until now nothing recorded the firings, so
  nobody could say how many of them met a real prediction; the word list can now be pruned from what the log shows.
- `BRAIN_SIGNALS=quiet`: the expectation reminder is counted in its log and not printed, and the correction signal
  (`hooks/salience-inject.sh`) keeps writing the matched word to its session and day files while the SALIENCE line,
  the VERDICT block and the follow-up from `hooks/salience-postwrite.sh` are not printed. Unset, both print as in
  1.8.0.

### Measured
- Mac (macOS 27.2.1, Apple silicon, 30 November 2026), throwaway home, `./setup.sh --no-embed --no-timers
  --yes-defaults`: exit code 0 in 1.3 s, `scripts/install-check.sh` five of five. The six prompt hooks were then run
  for three prompts of one session with nothing changing in between, on a focus file of about 4,000 characters with one overdue
  item, one open expectation and a project repository, the dense engine unreachable: 4,824 characters on the first
  prompt and 512 on the second and the third, against 5,431 on every prompt with `BRAIN_QUIET=0`. After a compaction
  the first prompt printed 4,824 again. Exit code 0 and empty stderr on every run.
- The same Mac, 31 checks of the items above, each run against the 1.8.0 tree next to this one: 31 of 31 under
  Homebrew Python 3.14.6 and 31 of 31 under the stock Python 3.9.6, `/bin/bash` 3.2.57. Seven of them compare
  the output with 1.8.0's: with `BRAIN_QUIET=0` and `BRAIN_SIGNALS` unset the changed hooks and scripts print what
  1.8.0 prints for the same input. Linux (Ubuntu 24.04, bash 5.2, Python 3.12): 31 of 31.
- Upgrade on the same Mac: a 1.8.0 install in a second throwaway home, updated with `scripts/update.sh --yes --to
  v1.9.0` from a local clone: exit code 0, `brain-kit.env` and `settings.json` byte for byte as before,
  install-check five of five.
- Linux acceptance run (Ubuntu 24.04 container: clean install, re-install, upgrade from 1.8.0, bash 3.2 syntax,
  secret scan, recall on a vault of 2,003 notes): 22 of 23, recall median 259 ms. The one failure belongs to the
  run and shows the rule above at work: the throwaway home reached the build machine's own dense daemon on port
  8799, which answered for a vault it does not hold, so the control note matched by keywords alone and was not
  shown. With that daemon out of reach the same check passes and the note is the first line.
- Not measured on Windows: no machine is available. The changes use `cksum`, `sed`, `awk` and Python, which Git Bash
  carries, but nothing was run there.

## [1.8.0] - 2026-11-12

The mechanisms the kit already carried now run by default (issue #29): the verdict ledger, the freshness line and the
hygiene filter are on, and the caveman question is answered yes. New: a status block for the page a prompt names.
Fixed: one truth for self-compact, and `@due` markers inside code examples are no longer reminders. The principle
behind the defaults: a mechanism that comes with the install runs; what stays off is what needs something the machine
may not have (tmux, `gh`, the embedding model) or what measured worse (the RRF recency bonus, the repeat filter).
No new hook to wire: `scripts/update.sh` brings the changed hooks and scripts, and one more `./setup.sh` seeds the
verdict ledger and installs caveman (`UPGRADE.md`, "Coming from 1.7.1"). The four defaults go back with `0` in
`brain-kit.env`; the two fixes have no switch.

### Added
- The status block, in `scripts/brain_recall_print.py`. When the prompt names a page of the vault - an instance hub
  `<name>-instance-hub.md` at the vault root, or `moc/MOC-<Name>.md` - that page's `## Status` section (`## Durum`
  is read too) is printed above the recall block: at most two pages (`BRAIN_STATUS_PAGES`) and 1,200 characters each
  (`BRAIN_STATUS_CHARS`), with the date of the newest dated line in the section, quoted lines left out. "Where were
  we on X" is then answered from the page's current state instead of five excerpts; a page without the section is
  named with a one-line hint to add one. A name matches as a whole word, an apostrophe suffix or a Turkish case
  ending allowed ("Nova's", "Nova'yı"), never inside another word; a name under four characters never matches. It
  runs where recall runs, so a prompt of three words or fewer and private mode print nothing. `BRAIN_STATUS_BLOCK=0`
  or the file `<agent-config-dir>/brain-status.disabled` turns it off, no restart. The author's install has run the
  same block since 4 October 2026; the one difference is the date: the block showed the file's modification time,
  this one shows the newest date written in the section. `INTRO_PROMPT.md` and the operating-rules block say what
  the section is for.
- `vault-seed/knowledge/verdict-ledger.md`: the verdict ledger with its table header, copied into the vault by
  `setup.sh` when it is not there, so the first row the VERDICT block asks for has a file to land in.

### Fixed
- `hooks/due-inject.sh` read an `@due` marker inside fenced code or inline backticks as a reminder, while it already
  skipped an `@expect` marker there (1.6.0). A note that quotes the format, `@due 2026-01-01 example`, raised an
  OVERDUE line on every prompt for good. Both markers are now read by the same rule: a marker inside a code span or a
  fenced block is a format example, and backticks pair from the left as in `scripts/brain_expect.py` (issue #29).
- `hooks/context-inject.sh` and `hooks/sessionstart-compact-pointer.sh` read a missing `BRAIN_SELF_COMPACT` line as
  `1`, while README and `docs/self-compact.md` say the default is off and `setup.sh` writes `0` on a no. On an install
  whose `brain-kit.env` has no such line, an executable `scripts/self-compact.sh` was enough to get the "self-compact
  now" order and the pointer's "carry on" line. One truth now: self-compact is on only when the file says `1` and the
  script is executable, which is what `setup.sh` writes on a yes.

### Changed
- `BRAIN_RECALL_FRESHNESS` is on by default. The line of a vault knowledge note that has `last_verified:` ends in
  `verified N days ago, basis: X`, and in STALE past `BRAIN_STALE_DAYS` (30) unless the basis is `measured`, so a
  note nobody has checked for months is read with that in view instead of as current fact. It changes that line and
  nothing else: the tier and the header counts stay, a note without `last_verified:` prints as before. `0` turns it off.
- `BRAIN_RECALL_NEUTRALIZE` is on by default. What prompt recall and decision-time recall print goes through
  `scripts/brain_neutralize.py`: zero-width characters are removed and a quoted harness tag is printed as
  `[tag: name]`, so a note that quotes a transcript, a mail or a web page cannot put a live-looking tag into the
  context. Only the printed copy changes; the vault is never edited. `0` restores the raw bytes.
- `BRAIN_VERDICT` is on by default: the verdict ledger (issue #8). On a correction the SALIENCE line is followed by
  the VERDICT block, with the time of the corrected prompt, the notes recall showed and the notes the model opened,
  and the one row to add to `knowledge/verdict-ledger.md`. With it come the two things the switch already carried:
  the recall renderer drops a FAIR handover note unrelated to the prompt on its first showing, and a `not-surfaced`
  row gives its note the capped BM25 boost. No model call. With the ledger off, a correction is lost in the chat; the
  author's install has kept one since 5 October 2026. `0` turns all of it off, and the hook and the scripts then
  print what 1.7.1 printed.
- The caveman question defaults to yes: `[Y/n]` in the installer, and yes under `--yes-defaults` or a non-interactive
  run without `--caveman=`. An explicit `n` or `--caveman=no` keeps it out, and a copy from an earlier install is
  still never removed. Compressed replies are the largest saving on a token budget (about 65-75% fewer output
  tokens), and the skill touches no memory feature; 1.2.0 to 1.7.1 defaulted to no.

### Measured
- A real Mac (macOS 27.2.1, Homebrew Python 3.14, 12 November 2026), the release tree copied over and installed into
  an empty home with `--yes-defaults --no-embed --no-timers`: exit code 0 in 1 s, 20 hook entries, the caveman skill
  and the seeded verdict ledger in place, `scripts/install-check.sh` five of five. Every one of the 20 hook entries
  then ran on a payload written by hand with exit code 0 and empty stderr; the recall hook printed the status block
  of the named map dated by its newest line, the salience hook printed the VERDICT block and named the ledger, and
  the compaction pointer printed its "confirm before continuing" line, since the install said no to self-compact.
  The temporary home was removed afterwards; nothing of the Mac's own install was touched.
- Linux, two `--no-embed --yes-defaults` installs into empty roots: without a flag the caveman skill is installed,
  with `--caveman=no` it is not; both exit 0 with 20 hook entries and the seeded ledger.
- `hooks/due-inject.sh` on a focus file with eleven lines, three of them code examples: 1.7.1 printed nine items,
  this tree prints the six real ones, with `BRAIN_EXPECT=1` and `0` alike.
- The renderer on a knowledge note verified 42 days ago with basis `read from code`: the STALE form with the
  variable unset, the 1.7.1 line with `0`. On a strong hit whose excerpt holds a zero-width character: the excerpt
  without it with the variable unset, with it with `0`.
- `hooks/salience-inject.sh` on a correcting prompt: VERDICT block and ledger name with the variable unset, the
  SALIENCE line alone with `0`; `brain_bm25.py` with no ledger in the vault answers as before; `brain_verdict.py
  report` on the seed file reads it as a ledger with no rows.
- The two self-compact hooks with the script executable and the line absent, `0` and `1`: the older wording for
  absent and `0`, the self-compact order for `1`.
- Not measured on Windows: no machine was available on the day. The hooks that changed are the ones measured there
  for 1.7.0, and no path or shell behaviour changed in them; a Windows run is added to the next release's notes.

## [1.7.1] - 2026-11-11

The expectation counter and the verdict ledger read the vault the hooks read (issue #22). Nothing to wire and no hook
changes: `scripts/update.sh` brings the changed scripts and the new `scripts/brain_env.py`.

### Fixed
- `scripts/brain_expect.py` and `scripts/brain_verdict.py` took `BRAIN_ROOT` and `BRAIN_DIR` from the environment
  only. The hooks source `<agent-config-dir>/brain-kit.env` on every run; a script started from a shell does not. With
  the vault path set only in that file, which is where `setup.sh` and `INTRO_PROMPT.md` put it, the counter fell back
  to `~/brain/vault` and printed that vault's numbers without a warning: "open 0" while the DUE block showed an open
  line. Both scripts, and `scripts/desk_ledger.py`, which has read the file since 1.2.0, now share one reader,
  `scripts/brain_env.py`. It reads the file by the shell's rules and runs nothing: a later line overrides an earlier
  one, `NAME="${NAME:-value}"` keeps a value that is already set and not empty, quoting and `$NAME` follow the shell,
  and a line that would run a command is skipped. A variable exported non-empty before the script starts wins.
- A value the shell would compute (`$(...)`, backticks, `$'...'`, a `${...}` operator other than `-`, `=`, `+`) is
  not applied by the reader: the name keeps the value it had, and one line on stderr names the variable and the line
  number, never the value. `brain_verdict.py moment`, the one call a hook makes, does not read the file at all,
  because the hook has already sourced it; the hook's output is the same as in 1.7.0.
- `scripts/desk_ledger.py` read the file with a smaller parser: the first of two assignments won, and a comment after
  a value became part of it. It uses the shared reader now.
- `scripts/brain_expect.py` prints one line on stderr when the vault it resolved does not exist, so a mistyped path no
  longer gives a believable "open 0".
- On Windows the reader turns a path stored in Git Bash's form (`/c/Users/me/brain`) into `c:/Users/me/brain`, the
  step the shell does for a hook when it starts Python.

### Changed
- README "Configuration" and the header `setup.sh` writes into a new `brain-kit.env` say which lines an exported
  variable wins over, and name the three scripts that read the file themselves.

### Measured
- Two installs side by side on Linux, 1.7.0 and this tree, vault path only in `brain-kit.env` in the form `setup.sh`
  writes, one open `@expect` line due tomorrow: the DUE hook shows the line in both; the counter says "open 0" in
  1.7.0 and "open 1" here.
- Thirteen one-line forms of the file through the reader, nothing in the environment: five plain and quoted forms
  give the value the shell gives; six computed forms (`$(true)`, `"$(cat ...)"`, backticks, `${NAME%/}`, `$''`, an
  unquoted `$(echo a b)`) leave the name unset with one stderr line each; a default that is not taken and a temporary
  assignment in front of a command behave as in the shell. The reader before this fix made the unrun text the vault
  path in five of the six.
- `BRAIN_DIR=$(true)` in the file, sourced by a shell first: the counter and `brain_verdict.py report` print the same
  stdout as 1.7.0. `hooks/salience-inject.sh` with `BRAIN_VERDICT=1` on a correcting prompt: output identical to
  1.7.0, exit code 0, empty stderr, and the ledger path it names is the vault's.
- Not measured on a Windows machine. The path conversion was checked against the function on Linux only; the hooks,
  which are what was measured on Windows for 1.7.0, are unchanged.

## [1.7.0] - 2026-11-11

Windows support: the kit installs and works natively on Windows 10 and 11 in Git Bash (issue #27). Until now the
README sent Windows users to WSL. Nothing changes on macOS or Linux; `scripts/update.sh` brings the changed hooks.
There is no new hook to wire. The pages that still described the kit as it was before Windows support were brought
in line with it (issue #28).

### Added
- `docs/WINDOWS.md`: the install on Windows step by step, written for the model that does it. Prerequisites with
  their `winget` commands, the shell to use, the installer, what healthy output looks like, and a table from each
  failure to its fix.
- `scripts/install-check.sh`, on every system: five checks that hand the hooks a real payload instead of looking
  for files. It writes a test note without links, expects the hygiene hook to report it, the index hook to count
  it and recall to find it, then removes the note. Exit code 0 only when all five pass.
- `hooks/_platform.sh`, sourced by every hook after `brain-kit.env`. It returns at once outside Windows. On
  Windows it puts the kit's `python3` and an LF-only `jq` in front of the hooks' PATH, converts `C:\...` paths to
  the form Git Bash compares, and gives `BRAIN_MEMORY2` the Windows name of the agent's per-project memory folder.
- `setup.sh` on Windows: a Task Scheduler entry `brain-kit index sweep` (every 2 minutes, started through
  `pythonw.exe` and `scripts/brain_sweep_task.py`, so no window opens) does what the launchd agent does on macOS.
- `.gitattributes`: every text file is checked out with LF line ends. Git for Windows defaults to
  `core.autocrlf=true`, which gave a Windows clone CR LF scripts, pattern files and `VERSION`.

### Fixed
- `setup.sh` stopped with exit code 49 and no message when a `python3` on PATH did not run (on Windows that name
  is a Microsoft Store placeholder). A name that does not run is now skipped, `python` is tried as well, and the
  message for a missing Python or jq names the `winget` command.
- `setup.sh` called `.venv/bin/pip`; a Windows venv has `Scripts`. The installer, the write hook and the sweeper
  now use the interpreter where the venv has it.
- `setup.sh` on Windows checks that torch loads right after installing it and names the missing Microsoft Visual
  C++ runtime; before, the install ran for minutes and failed at the index build with `WinError 126 ... c10.dll`.
- The write hooks compared the file path of a tool call with the vault path as text. On Windows the first is
  `C:\Users\...` and the second `/c/Users/...`, so `postwrite-check.sh`, `brain-embed-after-write.sh`,
  `salience-postwrite.sh` and `recall-usage-count.sh` exited 0 and did nothing: new notes never reached the index.
- Values read from a native `jq.exe` or Python carried a trailing carriage return on Windows, so
  `sessionstart-compact-pointer.sh` compared `compact` with `compact\r` and never printed its block.
- Seven hooks walked up from the project folder with `while [ "$d" != "/" ]`. On a Windows path `dirname` stops at
  `C:` and the loop never ended; a relative path did the same on any system. The loop now stops when `dirname`
  makes no progress.
- `scripts/brain_usage_count.py` imported `fcntl`, which Windows does not have; the lock uses `msvcrt` there.
- `scripts/brain_index.py` and `scripts/brain_bm25.py` spell a note's relative path with forward slashes on
  every system.
- `hooks/time-inject.sh` passed the session file's path inside a Python code string, where a Windows Python could
  not open it; the path is an argument now.
- The operating-rules block that `setup.sh` appends to `CLAUDE.md` names the vault as `C:/Users/...` on Windows,
  a form the agent's file tools open.
- The hooks rely on Git Bash translating `/c/Users/...` for a native Python. A shell that sets
  `MSYS_NO_PATHCONV=1` (common with docker and kubectl) hands that switch to the agent and so to every hook, and
  the translation stops. `hooks/_platform.sh` drops the switch for the hook's own children.

### Not on Windows
- Self-compact (it needs tmux) and the session-bound instance identity (it reads the process list in a way Git
  Bash cannot). The dense recall daemon has not been set up as a Windows service.

### Measured
- A clean Windows 11 machine (build 26100, 4 GB of memory), Git for Windows, Python 3.12, jq 1.8.2 and the Visual
  C++ runtime from winget: `./setup.sh --yes-defaults` exit code 0 with no manual step, 1449 s, of which the first
  load of the embedding model took 816 s; 20 hook entries, index 2 files, 9 chunks, 9 vectors, the scheduled task
  created and run by Task Scheduler.
- The hooks with payloads in the three path forms a Windows session can produce (`C:\...`, `C:/...`, `/c/...`) and
  a Windows-form project folder: the hygiene hook reported the linkless note in all three, the index went from 2
  to 5 files, the compaction pointer printed its block, the usage counter counted. Before: 0 of 3 notes indexed
  and no report, with every hook exiting 0.
- `scripts/install-check.sh` on that install: 5 of 5 in 13 s, and the vector the write left missing was filled by
  the scheduled sweeper (244 s on that machine).
- The commands of `docs/WINDOWS.md` run as written from CMD on a fresh clone (Git's `core.autocrlf=true`, files
  checked out with LF): prerequisite checks, `./setup.sh --yes-defaults --no-embed` exit code 0, install check
  5 of 5, 70 s in all.
- A real Claude Code session on that machine (2.1.318, headless, hook events included in the output): a prompt, a
  Read and a Write of a decision record gave 18 hook answers, all exit code 0 with an empty stderr; the write was
  followed by the decision-time recall, the index line and the orphan report, and the usage counter counted the
  Read. A manual compaction wrote the snapshot and printed the pointer to it; the prompt after it ran its 11 hooks
  clean. Claude Code hands hooks `C:\Users\...` in `file_path`, `cwd` and `transcript_path`, `C:/Users/...` in
  `CLAUDE_PROJECT_DIR`, and names the project's memory folder `C--Users-<name>-<project>`.
- The same session started from a shell that carries `MSYS_NO_PATHCONV=1`: before that fix the compaction
  snapshot was not written (Python got `/c/Users/...`); after it, prompt, compaction and the prompt after it ran
  clean and the snapshot was there.
- The release tree on a real Mac (macOS 27.2.1, Apple silicon, bash 3.2.57, Homebrew Python, jq 1.7.1), because
  every hook now sources `hooks/_platform.sh`: `./setup.sh --no-embed --no-timers --yes-defaults` exit code 0 in
  2 s, `scripts/install-check.sh` 5 of 5, and each of the 20 wired hook entries run once with a payload of its
  event (prompt, Write of a decision record, compaction, session start, end of turn): exit code 0 and an empty
  stderr 20 times, the snapshot written and the pointer to it printed. These payloads were written by hand and
  run over ssh, not in an agent session; the agent session on a Mac was measured on the 1.6.0 tree.
- Linux, in an Ubuntu 24.04 container: a clean `--no-embed` install, a re-install and an upgrade from 1.6.0 by
  `setup.sh` all exit code 0, 20 hook entries wired, `brain-kit.env` and the user's own settings kept; `bash -n`
  under bash 3.2.57 passes for the 30 shell files. An installed 1.6.0 moved to this release with
  `scripts/update.sh --to v1.7.0`: exit code 0, `hooks/_platform.sh`, `scripts/install-check.sh` and
  `docs/WINDOWS.md` arrived, and the install check passed 5 of 5 without `setup.sh` running again.

## [1.6.0] - 2026-11-11

Expectation memory, on by default, with one switch to turn it off, `BRAIN_EXPECT=0` (issues #18 and #19). There is no new hook to
wire: `scripts/update.sh` brings the two changed hooks, the new sourced file `hooks/_expect_remind.sh` and the new
script, and every hook reads `brain-kit.env` when it runs.
With `BRAIN_EXPECT=0`, both changed hooks print the same bytes as 1.5.0, also on a vault that already contains
`@expect` lines. No vault format change.

The first build of 1.6.0, published for a few hours on 11 November 2026, had the feature off by default. The version
number did not change. A copy installed in those hours has it off: `BRAIN_EXPECT=1` in `brain-kit.env` turns it on.

### Added
- The line: `@expect YYYY-MM-DD[ HH:MM] <what I expect> · measure: <how it will show> · written: YYYY-MM-DD`, a
  prediction written next to the work before its outcome is known. It is closed on the same line as
  `@expect✓ held: <what happened>`, `@expect✗ missed: <what happened>` or `@expect✓ void: <why it no longer applies>`.
- `hooks/due-inject.sh`: open `@expect` lines in the focus file and in your own decision records
  appear in the DUE block on the schedule of `@due` lines (overdue, today, tomorrow, the coming week once a day), marked
  `EXPECTATION - write the outcome:`, and the header then says how to close one. Closed lines are not shown, and
  neither is a marker inside fenced code or an inline code span, which is a format example. Backticks pair from the
  left, the same rule `scripts/brain_expect.py` uses, so a real line written between two code spans is shown and
  counted alike. `@due` lines print as before.
- `hooks/postwrite-check.sh`: when the text a Write or Edit just put into a decision record, a
  knowledge note, a hub note (`moc/`) or a focus file holds prediction wording and no `@expect` marker, one fixed
  reminder sentence follows as `additionalContext`, with the file name and at most four of the words it found. The
  words are a setting, `BRAIN_EXPECT_RX` (extended regex, case ignored; default
  `expect|estimate|predict|likely|probably|should hold|to watch`), matched as whole words, so "expected",
  "unexpected" and "unlikely" do not count; text inside fenced code, inline backticks and double quotes is not
  scanned. It never blocks and is printed at most once per instance in 15 minutes; a write that carries
  `@expect` restarts that period (state in `brain-kit-state/expect-reminder/instance-<name>`). When the same write is
  blocked for an empty note, a ghost link or an orphan, the sentence is appended to that reason. Under `HOOK_DRY_RUN`
  a reported block leaves the quiet period untouched. The first design (#18) reminded on any decision record of 300
  characters or more without the line; on a fork it matched 432 of 1,240 writes in three days and none of the
  predictions written to other places, so #19 replaced it before release.
- `hooks/_expect_remind.sh`, sourced and not wired: the one definition of that check, `expect_remind <where>
  [instance]`, reading the text on stdin. A script of your own that writes a status line or a ledger entry can call it
  and share the quiet period (`docs/DISCIPLINE.md` §11); such a script loads `brain-kit.env` first, since only the
  hooks read it on their own. The function returns 0 on every path, so a caller under `set -euo pipefail` goes on.
  Without the file, check (d) stays silent and the other checks run as before. The hook is wired in the `full` profile only, so a `--minimal` install gets
  the DUE half of the feature and not the reminder.
- `scripts/brain_expect.py`, read-only, over the scope `due-inject.sh` scans: open lines and how many are past their
  date, held, missed, void, and the hit rate held / (held + missed), with void in neither. `--open` lists every open
  line, `--closed` every closed line with the missed ones first. A marker in fenced code or inside an inline code span
  is not counted; the listed text keeps its code spans, so a measure written as code (`make check`) is shown.
- Docs: two rows in the README configuration table (`BRAIN_EXPECT`, `BRAIN_EXPECT_RX`), notes in the hooks table and
  the prostheses table, `docs/DISCIPLINE.md` §11 on when a line is worth writing, what the reminder looks for and how a
  script calls it, a paragraph in `docs/BELIEFS.md` (a missed expectation is a candidate `falsified` entry; the ledger
  is still written by hand), the DUE item in `INTRO_PROMPT.md`, and UPGRADE "Coming from 1.5.0".

Measured on the released tree, in an acceptance run that did not use the author's test rig. With the switch off in
sixteen ways (unset, `0`, empty, other words and numbers, a padded `1`, in the environment and in `brain-kit.env`), both
changed hooks gave the same stdout, stderr, exit code and `brain-kit-state` files as 1.5.0 in 560 of 560 comparisons
(224 for `due-inject.sh`, 336 for `postwrite-check.sh`), on a fixture vault with more than thirty `@expect` lines
(open, closed, fenced, inside a code span, between two code spans), for three instance names and seventeen kinds of
write. With the switch on, 129 checks passed, and 15 of 15 in a clean Ubuntu 24.04 install; a 1.5.0 install updated
with `scripts/update.sh` received the two new files and the switch worked without running `setup.sh` again (15 of 15).
Of 16 single-line faults put into the new code, 15 turned a check red; the sixteenth weakens one of two tests of the
same switch, so the output does not change. `bash -n` passes under bash 3.2.57, and the off comparison and the
reminder checks were also run inside a bash 3.2.57 container during review. Not measured: macOS and BSD tools at run
time, and an install with the embedding model.

Latency, measured by the author on the first review candidate (the off path did not change afterwards; the on path of
`due-inject.sh` gained one awk call per scanned line), median of 20 runs on a fixture: `due-inject.sh` 539 ms in
1.5.0, 534 ms off, 703 ms on (it then also prints eight expectation lines); `postwrite-check.sh` on a decision record
37 ms in 1.5.0, 37 ms off, 57 ms on when the text holds no prediction word. A write that does hold one also resolves
the instance name, the same process walk the prompt hooks do (160 ms measured inside a session on the test server).

Known limit: `scripts/brain_expect.py` reads `BRAIN_ROOT` and `BRAIN_DIR` from the environment only. If your vault
path is set only in `brain-kit.env`, the hooks see that vault and the counter counts the default one, without a
warning; run it as `BRAIN_DIR=<your vault> python3 scripts/brain_expect.py` until the next release.

Changed after the release, version number unchanged (11 November 2026): the example decision record in `vault-seed/`
now ends with a RELATED section and one link. Without it, the first Edit of that note made `postwrite-check.sh` report
the kit's own example as an orphan; this showed up in a real session on a Mac. The seed is copied into a new vault
only, so an existing vault keeps its copy: add a link to that note yourself, or delete the note once you have real
records.

## [1.5.0] - 2026-10-15

Recall hygiene and record provenance (issue #14). One new hook to wire, so an upgrade runs `setup.sh` once more
(UPGRADE.md, "Coming from 1.4.0 or 1.4.1"). Every new behaviour is off by default: with no new variable set to `1` and
no flag file, every touched hook and script prints the same bytes as 1.4.1. No vault format change.

### Added
- `BRAIN_RECALL_NEUTRALIZE=1` (`scripts/brain_neutralize.py`): prompt recall and decision-time recall remove zero-width
  characters (U+200B, U+200C, U+200D, U+2060, U+FEFF) from what they print and rewrite harness tags such as
  `<system-reminder>` as `[tag: system-reminder]`. A note that quotes a transcript can no longer put a live-looking
  tag into the context. Only the printed copy changes.
- `BRAIN_RECALL_FRESHNESS=1` / `BRAIN_STALE_DAYS` (30): a vault knowledge note with `last_verified:` shows
  `verified N days ago, basis: X` on its recall line, and STALE past the limit unless its basis is `measured`. Display
  only; tiers and counts do not change.
- `BRAIN_RECALL_FLOOR=1`: a docs hit added by the docs pull, or scored under `BRAIN_DENSE_MIN` by the dense engine,
  prints as its title line only.
- Private mode. `brain-recall.off` in `<project>/.claude/` or the agent config dir: prompt and decision-time recall
  read no note into the session, and prompt recall prints one `AUTO-RECALL OFF` line on every prompt instead. The
  flag narrows recall only; other wired injectors (the focus line, due reminders, the compact handover pointer,
  the pre-compact snapshot) are not affected.
  `brain-write.off`: the new `hooks/vault-write-guard.sh` (`PreToolUse`, `Write|Edit`, both profiles; a full install
  now has 20 entries, a minimal one 16) denies a Write or Edit inside the vault. Both take effect without a restart;
  `brain-search` keeps working.
- `origin_session:` in the decision record template, and `BRAIN_SHOW_SESSION=1`, which adds the session id's first 8
  characters to the clock line so the model can fill the field in.
- `docs/DISCIPLINE.md` §10: the editing contract (a status change replaces the one status line in place; no second
  status line, no deleted record). README "Compact Instructions": what a `CLAUDE.md` section that steers the
  compaction summary should keep.

## [1.4.1] - 2026-10-10

Documentation only (issue #4). No hook, script or vault format change; nothing to do on upgrade.

### Added
- `docs/WIKI.md`: the layout and article shape a docs root (`BRAIN_WIKI_DIR`, `BRAIN_WIKI_DIRS`) is read best in. A
  `wiki/` root with one folder per namespace, a `schema.md` and an index article; front matter with `namespace:` and
  `topic:`; code paths written so that the `code:` line under a docs hit lists them. It says what the kit reads from
  an article and what it does not (no script reads `namespace:`), and how to give each namespace its own scoped root.
- A paragraph under README "Configuration" and a sentence in `docs/DISCIPLINE.md` §3 point at it.

## [1.4.0] - 2026-10-09

Decision-time recall (issue #11): recall now also runs at the moment a decision record is written, not only when a
prompt arrives. One new hook to wire, so an upgrade runs `setup.sh` once more (UPGRADE.md, "Coming from 1.3.0"). No
vault format change.

### Added
- `hooks/decision-recall.sh` on `PreToolUse` for `Write|Edit`, in both profiles (a full install now has 19 entries, a
  minimal one 15), with its logic in `scripts/brain_decision_recall.py`. When the target is `<vault>/decision/*.md`
  it prints A TOPIC, up to four notes closest to the file name's slug and the first 300 characters being written (the
  record itself left out), and B OBJECTION, up to four notes from `research/` or `digs/` in the same ranking. When no
  research note ranks, a second query adds lesson words; when that finds nothing either, one line says that no match is
  not the same as no record. Paths are compared after resolving symlinks, so a vault reached through a link or a mount
  point still matches `BRAIN_DIR`. Every other Write or Edit ends after a string check in the hook.
- The output is `hookSpecificOutput.additionalContext`, because a PreToolUse hook's plain stdout does not reach the
  model. Claude Code hands that context over together with the tool's result, so the model reads the list right after
  the record is written and corrects the record with an Edit when a note argues against it. It carries no permission decision: one would change how the user's writes get approved, so the write goes
  through the normal permission flow.
- Switches: `BRAIN_DECISION_RECALL=0`, or the file `<agent-config-dir>/brain-decision-recall.disabled`, which needs no
  restart. `BRAIN_DECISION_OBJECTION_DIRS` names the research folders (empty turns the objection view off) and
  `BRAIN_DECISION_WIDEN` the words of the second query. `BRAIN_ISOLATE_DIRS` silences it like the other hooks. Each
  firing adds one line to `<agent-config-dir>/brain-kit-state/decision-recall.log`.
- Why: on the author's install a decision was written while a research note that argued against it sat in the vault.
  Prompt recall found no strong match in the deciding turn and did not run at all in the tool turns that wrote the
  record. A private version of this hook has run on that install since 2026-10-09; there, adding decision words to a
  research note's `recall_hint` moved the note from outside the top 40 results to the first line of the objection view.
  The README section "Decision-time recall" shows how.
- README "Backfill: existing vaults": how to add a decision-language `recall_hint` to older research notes. The value
  goes in double quotes, the hint starts with the note's own topic text (recall reads the hint instead of `topic`, and
  a hint without the topic made a note drop out of its own topic query on the test vault), then the decision classes
  that should open the note and a one-sentence verdict. On the author's vault 91 records were backfilled on 2026-10-09.

Measured on scratch installs, never on a live config. Setup, 27 checks: fresh full and minimal installs, a re-run
without duplicate entries, an upgrade from a 1.3.0 install in both profiles keeping every earlier entry, and a user's
own `PreToolUse` group with the same matcher kept. Behaviour on a small fixture vault with BM25 only, 79 checks: both
views, the record left out of its own recall, the second query, the honest line, silence for every other target
(another folder, a `decision-old/decision/` prefix, a `.txt` file, bad or empty input, both switches, an isolated
project, a missing script, a broken recall module), symlinked vaults in both directions, and a research note that shares
no word with the decision appearing under B once its `recall_hint` names the decision, the backfill rule that a hint
without the topic text loses the topic query, a record with a generic name found by its content (Write) and by the
Edit's new text, and hits from the session's memory root and a docs root (the docs hit with its real path). Each of 23
deliberate faults in the new code turned at least one check red. In a headless Claude Code 2.1.295 session with only this hook loaded, the
model named the B OBJECTION note after a Write and the write went through; with the off file present it reported no such
context. A decision write took about 130 ms on the fixture vault, any other write about 5 ms. `bash -n` passes under
bash 3.2 and dash.

## [1.3.0] - 2026-10-06

A verdict ledger behind one new switch, `BRAIN_VERDICT`, off by default (issue #8). With the switch off nothing
changes. To try it, add `BRAIN_VERDICT=1` to `<agent-config-dir>/brain-kit.env`; `scripts/update.sh` installs the one
new script, and there is no new hook to wire.

### Added
- The kit had three signals for how much a note matters, and none said whether the note helped: `weight:` is the
  author's guess, the usage boost counts how often a note was opened, and `salience-inject.sh` only asked for a
  `weight: lesson` tag. With `BRAIN_VERDICT=1` the same hook, when it sees a correction, now also lists the notes recall
  showed and the notes the model opened in the last three turns that had any, read from the session transcript, and
  asks for one row in `knowledge/verdict-ledger.md` with one of four verdicts: `in-view` (the note was in context and
  the mistake happened anyway), `no-record`, `not-surfaced` or `not-a-correction`. The hook prints; it never writes the
  ledger. On the author's install a one-week trial (29 September to 5 October 2026) wrote 44 rows: 31 `in-view`, 2
  `not-surfaced`, 0 `no-record`, 11 `not-a-correction`; sixteen notes failed in view twice or more. Building the list
  took 0.16 s on a 26 MB transcript.
- `scripts/brain_verdict.py report` derives two counters per note from the ledger and keeps them apart: rule load
  (`in-view` rows) and misses (`not-surfaced` rows). Rule load ranks up to seven shelf candidates for a `RULES:` line
  you write into the focus file by hand; a verdict outside the four values is listed as unrecognised and not counted.
- Misses feed a capped boost in `brain_bm25.py` and in the SQLite path of `brain_index_search.py`: a query that shares
  one content word with a `not-surfaced` row's prompt multiplies the named note's score by 1.075, two or more words by
  1.15. It only raises, and `in-view` rows never enter ranking. The relevance gate reads the top note, so a query that
  found nothing can now return the boosted note; measured on a fixture vault, one query went from no result to the
  boosted note on top. The boost had two rows to work with in the trial week and is the least tested part.
- `brain_recall_print.py` drops a FAIR handover-style note (the repeat filter's `HUB_RX`) that shares no word with the
  prompt on its first showing as well. On the author's 23 September prompt and read pairs this cut 96 lines and lost
  none of the 95 notes that were opened. It reuses the repeat filter's test and keeps no state.

Measured with `BRAIN_VERDICT` unset, `0`, empty and `yes`: the hook, both BM25 paths, the renderer and the recall hook
end to end gave byte-identical output to 1.2.3 on the same fixtures (correction, negated, ordinary and notification
prompts, a burst of three, the self-compact line, an env-file setting, six queries per path, the repeat filter over two
showings). A harness of 154 checks passed, and each of eight deliberate faults in the new code turned at least one
check red.

## [1.2.3] - 2026-10-04

Four fixes from an audit of 1.2.2: settings that the README said reach every hook missed four of them, a minimal
install turned into a full one on the next installer run, installed skills were never updated, and two skill folders
shipped that nothing used. No new hook to wire, no vault format
change. Upgrading from 1.2.x takes a second updater run for the skills (UPGRADE.md, "Coming from 1.2.0, 1.2.1 or
1.2.2").

### Fixed
- Four hooks did not read `brain-kit.env`: `salience-inject.sh`, `salience-postwrite.sh`, `session-instance-bind.sh`
  and `time-inject.sh`. The README says every hook sources that file, but these four saw only exported variables, so
  `BRAIN_SALIENCE_RX`, `BRAIN_SALIENCE_NEG_RX`, `BRAIN_SALIENCE_BURST`, `BRAIN_SALIENCE_WINDOW` and `BRAIN_TITLE_MAP`
  written there changed nothing. They now source it the same way as the other thirteen, and an exported variable still
  wins. Measured with a scratch config directory: a Turkish `BRAIN_SALIENCE_RX` in the file produced the salience line
  with this release and no output with 1.2.2; a `BRAIN_TITLE_MAP` in the file bound the session by its title with this
  release, and 1.2.2 bound nothing. The README configuration table now lists `BRAIN_SALIENCE_RX`.
- `setup.sh --minimal` was forgotten on the next run. The profile was not recorded anywhere, so the documented upgrade
  step (run the installer again) wired the four full-only entries into a minimal install, two of them Stop gates. The
  installer now writes `BRAIN_PROFILE` into `brain-kit.env` with the other lines it owns and takes it as the default on
  a re-run; `--full` switches back. An install from 1.2.2 or earlier has no such line and counts as minimal when
  `settings.json` has the kit's prompt hooks and none of the four full-only entries. Measured in a scratch home: a
  minimal install re-run without the flag kept 14 hook entries (1.2.2: 14, then 18), a 1.2.2 minimal install re-run
  with this installer kept 14, and `--full` gave 18.
- `scripts/update.sh` never refreshed an installed skill, and `setup.sh` leaves an existing skill alone, so a skill
  kept the text of the release it was first installed from; a caveman copy from before 1.1.1 still carried wording
  later releases had removed. The updater now refreshes the skills the installer puts in place (caveman, five-gates,
  brain-consolidate), only where the folder already exists. It adds none, skips a symlink, and never looks at any
  other skill folder. A kit skill that matches no release's copy counts as edited and its folder is moved to
  `$BRAIN_ROOT/backups/<stamp>/skills/` before the new copy goes in; the dry run lists both groups. Measured on a
  scratch 1.2.2 install with caveman: the update refreshed caveman as an unedited copy, moved an edited five-gates to
  the backup, and left a symlinked skill and a skill of the user's own untouched.
- `skills/humanizer` and `skills/find-skills` are gone from the repository. No installer, updater or document
  referred to them, and no release ever installed them, but caveman's `SKILL.md` sent the model to
  `~/.claude/skills/humanizer/SKILL.md`, a path the kit never created. Its reference section now points at its own
  pattern list, and the caveman README no longer links the removed folder.

## [1.2.2] - 2026-09-29

Two small fixes for the person installing or running the kit day to day: the desk ledger now stamps the notes it
generates the way the 1.2.1 ranking expects, and the installer tells a Mac without Homebrew where to get Python and
`jq`. No hook changes, no vault format change.

### Fixed
- `scripts/desk_ledger.py` now writes `last_verified: <run day>` and `basis: measured` into every ledger note and into
  a newly created MOC note. Until now a ledger note carried only `date:`, so the 1.2.1 ranking, which counts age from
  `last_verified:`, treated the one kind of note the kit generates as never verified. The hourly run still leaves an
  unchanged note alone (the change check ignores both date lines); a note whose stamp is not today's is rewritten once,
  so `last_verified` moves at most once a day. Measured on a 171-note vault: 12 notes without the field, all 12 from the
  ledger. (#5)
- `setup.sh` on a Mac without Homebrew stopped with `Python >= 3.10 not found (try: brew install python@3.12)`, a hint
  the machine could not follow. The Python and `jq` messages now say where each comes from on macOS (python.org
  installer, or Homebrew where present) and on Debian/Ubuntu (`apt`), and the README prerequisites carry the same
  macOS sentence. The requirement itself is unchanged. Measured on macOS 27.0 with the stock Python 3.9.6: rc 1 in
  0.2 s, nothing written; with a 3.12 interpreter on PATH the tree installs in 1.3 s. (#1)

## [1.2.1] - 2026-09-28

A ranking release. The `superseded` penalty read the `status:` line with an expression that matched `closed` and
`reopened` and missed most of the words people actually write, so a finished record ranked as a dead one while an old
decision kept full weight next to the one that replaced it. Recency now counts from the day a note was last checked when
the note says so. No hook changes, no vault format change; the two front matter fields are optional.

### Ranking
- The `superseded` penalty now reads the status words that mean a note is stale or replaced (`superseded`,
  `replaced`, `distilled`, `rejected`, `dead`, `stale`, `archived`, `obsolete`; Turkish `eskidi`, `yerine-geçti`,
  `iptal`) and no longer `closed` or `reopened`: a finished, closed record kept full weight only when its author
  happened to write one of the words the old expression knew, and a closed record is not a dead decision. A
  `superseded-by:` line keeps its effect. On the author's vault the status line carried 79 different values and 171
  records had none; the penalty reached a few dozen of them. (#2)
- Recency reads `last_verified:` before `date:`. A knowledge note you checked again last week ranks by that day, not
  by the day it was written. Notes without the field behave as before. (#2)

### Documentation
- README: the two optional front matter fields, `last_verified:` and `basis:` (measured, read from code, unchecked),
  and a four-value status vocabulary for decision records (`open`, `done`, `stale`, `superseded`). The vault format
  does not change. (#2)
- README: Windows is supported through WSL only (the Linux path); the kit does not run natively there.

## [1.2.0] - 2026-09-24

An audit release. The kit was installed from scratch on Ubuntu 24.04 in a container and every hook was run
against the result, and most of what turned up was the kit being wrong in ways a user would not see: recall
re-scanned the whole vault on every prompt because the hooks never exported `BRAIN_INDEX` (5.8-6.8 s per
prompt on a 2,000-note vault), re-running the installer - the documented upgrade step - reset the vault path
and dropped the lines added to `brain-kit.env` by hand, the installer put a compressed-prose skill into every
project on the machine without a word in any document, and the 1.1.1 absence gate never fired on Ubuntu
because its name filter used an awk feature mawk does not have. The rest came from the author's own install,
which the kit is taken from: the recall repeat filter dropped notes a compaction had already taken out of the
model's context, a focus file past about 10,000 characters reached the model as a 2 KB preview with its
truncation warning cut off, and the post-compact line asked for confirmation right after the agent had
compacted itself in order to carry on. The vault format is untouched; no new hook needs wiring, but the
installer should run again (UPGRADE.md, "Coming from 1.1.1").

Measured for this release: clean install and upgrade on ubuntu:24.04: install rc 0 (4 s, `--no-embed`), upgrade 1.1.1 -> 1.2.0 rc 0, with all 3 checked `brain-kit.env` values kept on a same-version re-run and on the upgrade (1.1.1 kept 0 of 3); recall on a 2,000-note vault median 254 ms (min 236, max 269, n=5; the prompt hook timed end to end on a 2,002-note vault in the container, BM25 only; 1.1.1 in the same harness: 8,327 ms); the longest hook output 8,458 characters (`_focus_inject.sh` on a 40,705-character focus file, warning on line 1; 1.1.1: 12,420 characters, warning on the last line); every hook and script parsed by bash 3.2 (`docker run --rm -i bash:3.2 bash -n < file`)
25 files, 0 errors; gitleaks 0 findings in the git history and 0 in the working tree. macOS: not installed or run on a Mac for this release; what was checked is that every shell file parses under bash 3.2 (the `bash:3.2` container above) and that the BSD-only and GNU-only calls listed under Fixed are gone from the diff. A clean install on a Mac is the first measurement owed to the next release..

### Changed
- **caveman is opt-in.** `setup.sh` used to copy `skills/caveman` into `<agent-config-dir>/skills` on every
  install; its own text makes it mandatory in every session, so every project on the machine started
  answering in compressed prose, and no document said so. It is now a question that defaults to no
  (`--caveman=yes|no`). A copy from an earlier install is never removed; the installer says where it is.
- **The installer merges `brain-kit.env` instead of rewriting it.** It reads the existing file first and takes
  the values an earlier install wrote as this run's defaults (a flag, an answer or an exported variable still
  wins); the lines it owns are updated in place, every other line stays, and the old file is kept as
  `brain-kit.env.bak.<epoch>`. Measured before: a re-run put `BRAIN_DIR` back to the default, and two lines
  added to the file were gone. A BM25-only install stays BM25-only on a re-run; `BRAIN_EMBED=1 ./setup.sh`
  switches it.
- **The context window comes from the model.** Every model except Haiku used to count as 1M, so on a 200k
  model the 50% and 65% lines could never fire (a 153k context printed "15% of 1000k"). The window is now
  200k, or 1M when a model id ending in `[1m]` is in `ANTHROPIC_MODEL` or a settings file's `model` key, or when
  a context above 200k has been seen; `CLAUDE_CODE_AUTO_COMPACT_WINDOW` is clipped to it and
  `BRAIN_CTX_WINDOW` is taken as given. The installer suggests `auto` instead of 500000
  (`--context-window=<N|auto>`). A 1M session started with `--model <id>[1m]` on the command line is not
  visible to the hook until it passes 200k: set `BRAIN_CTX_WINDOW=1000000` for it.
- **The recall repeat filter is off by default** (`BRAIN_RECALL_REPEAT_FILTER=1` turns it on). The 1.1.x filter
  did not know about compaction: on the author's install a session that kept one id through 25 compactions
  lost notes the model no longer had (full recall blocks on prompts of 6+ words fell from 80% to 43%). When on,
  it now starts over at every compact boundary in the transcript (the prompt hook passes `transcript_path`),
  and it is always off without a session id - `brain-search` has none, and in 1.1.1 a repeated manual search
  printed hits once and then nothing, 5 times out of 5.
- **"No match" no longer means "not known".** On a real question with no hit, recall used to say "treat this
  as NOT KNOWN". A missing match is not a missing record - a project scope, a wording in another language or a
  note split into sections all lose it - so the line now says so and gives the `brain-search` command to run
  by the concrete name.
- **The focus hook's output stays within 8,500 characters, and a truncation warning is its first line.**
  Claude Code hands the model only a 2 KB preview of a hook output past about 10,000 characters; the old cap
  was 12,000 bytes and its warning was the last line (measured: a 12,432-character output, the warning at
  character 12,318; on the author's install 76 of 76 full showings over three days were cut). Tasks and git come
  first in the budget (1,500 characters), a cut focus ends with the path to Read, and a SUMMARY or NOW line
  longer than 1,500 characters gets a warning line. `BRAIN_FOCUS_MAX` is in characters now.
- **`postwrite-check.sh` reports and never deletes.** It removed every 0-byte `.md` in the whole vault on each
  write (a placeholder in another folder went in a test); it now reports only the note just written. Link
  targets come from one list of note names built once per call instead of one `find` per link (measured before:
  4.0 s per write at 1,000 notes, 19.7 s at 3,000, 45 s at 5,000; after: 57-62 ms at 1,000 notes, 97-112 ms at 3,000, 127-152 ms at 5,000; n=3 each, the hook timed on Ubuntu 24.04).
  `[[note#heading]]`, `[[folder/note]]` and `[[note.md]]` resolve to the note, and hidden folders are skipped.
- **The correction detector is quieter.** `" no "`, `"stop"` and `"i said"` left the pattern list: 3 of 3
  ordinary prompts set it off in a test, one of them as the hard "pattern analysis" line. That line no longer
  asks for confirmation, and a prompt that is the continuation line self-compact typed is not read as a
  correction.
- **After a compaction with self-compact installed, the pointer line no longer asks to confirm** - it tells the
  agent to carry on from the handoff record and the focus file. It also lists the memory files and CLAUDE.md
  files changed in the last 60 minutes, because after a compaction Claude Code can load an older copy of them
  (anthropics/claude-code#92949).
- **The write hook waits at most 3 s for the index lock**, not 30 (measured before: 29.1 s of waiting, then a
  skip); past that it starts the sweeper and says the write was deferred. The sweeper holds that lock only
  for its `update` step (about a second) and computes the vectors after releasing it, with a second lock so
  the timer and the hook never load two copies of the model (one note's round measured 12.1 s and 2.4 GB).
  The vector step is the new `brain_index.py embed`: a round budget (`BRAIN_EMBED_BUDGET`, 110 s, under the
  2-minute timer; not a number = 110 and a warning), a commit every 16 chunks. A manual
  `brain_index.py build|update --embed` still fills everything in one go.
- **Consolidation's headless call runs without tools.** The default is now `claude -p --tools ""
  --strict-mcp-config` with the prompt on stdin and the claude.ai connectors off: the prompt is built from
  notes other sessions wrote, and an instruction buried in one of them must not be able to run a command;
  on argv a 543,000-character prompt failed with "Argument list too long" on the author's install. A CLI named in
  `BRAIN_CONSOLIDATE_CMD` still gets the prompt as its last argument.

### Fixed
- **Every hook reads `brain-kit.env` with `set -a`,** so the settings in it reach the Python side:
  `BRAIN_INDEX=sqlite` never did, and recall re-scanned every file on every prompt (measured before: 5.8-6.8 s
  per prompt on 2,000 notes; after: median 254 ms, n=5, on the same 2,002-note vault). Recall's docs pass (`wiki_pull`) no longer runs a
  second BM25 + dense search when no docs root is configured or on disk.
- **The absence gate works on Ubuntu.** Its name filter used the interval `{3,}` in awk, which mawk (Ubuntu's
  and Debian's default awk) does not support: the name list came out empty and 6 of 6 test turns passed
  silently. Fenced code spanning several lines is dropped before the claim is looked for, a Read of a file
  whose path carries the name counts as a search, `\b` (which POSIX ERE does not define) is spelled out, and the block
  message gives `brain-search`'s full path - it is not on PATH (rc 127 in the test).
- **`time-inject.sh`** tried BSD `date -r` only: on Linux every prompt got a broken session line and an error
  on stderr. It now falls back to `date -d @epoch`, and a session older than 24 hours shows its start date.
- **`observe-mutations.sh` masks `Authorization: Bearer <token>`, `-p<password>` and `sshpass -p`**, which
  reached the observation file in a test, and uses no GNU-only sed flag.
- **The desk ledger reads `brain-kit.env`.** It runs from a timer with no shell to source the file, so a custom
  root or vault was invisible to it. Plain assignments and `NAME="${NAME:-value}"` lines are read, nothing in
  the file is executed, and an exported variable wins.
- **macOS.** There is no `setsid` there: the write hook started the sweeper with it, and the self-compact
  command in `docs/SELF_COMPACT_BLOCK.md` failed with "setsid: command not found". Both fall back to `nohup`,
  and on macOS the installer loads a launchd agent that runs the sweeper every 2 minutes (1.1.1 printed a cron
  line there, and without it new notes got no vectors). `postwrite-check.sh` no longer uses GNU `find -printf`.
- **Three traces of the author's own setup** left the shipped files: a pattern in `salience-inject.sh` and a
  local archive path and an internal skill name in the caveman skill.

### Documentation
- README: the disk figure is the measured one - about 13 GB (the venv 5.8 GB, 3.2 GB of it CUDA; the Hugging
  Face cache 4.3 GB; pip's cache 2.9 GB; 3.35 GB of memory at the peak of the install) - with the way to keep
  the 3.2 GB of `nvidia-*` and 0.9 GB of `triton` packages off a machine without an NVIDIA GPU (the CPU build
  of torch, installed into the venv first). Requirements name `python3-venv` and bash instead of "a POSIX
  shell"; `--minimal` is described as what it installs; every network call is listed (it said two - the
  model download and the update check - and left out pip, the desk ledger's `gh` calls and the consolidation
  path's `claude -p`); the clone line has the real address.
- `INTRO_PROMPT.md` has the model ask the installer's three questions itself and pass them as flags: a model
  runs the installer without a terminal, where the installer asks nothing.
- `setup.sh` copies `docs/` to `$BRAIN_ROOT/docs` and `scripts/update.sh` keeps it current; the context hook
  points at `$BRAIN_ROOT/docs/self-compact.md` instead of a path relative to a checkout.
- UPGRADE.md: "Coming from 1.1.1".

## [1.1.1] - 2026-09-23

A release about the moments the kit was silent when it should have spoken, and loud when it should have kept
quiet. Four of the five changes were found the same way: a session that did the wrong thing, a transcript
that showed why. The write hook cost 14 s per note because it loaded a 2 GB model every time; the context
warning came so late on a narrowed window that auto-compaction won the race; the number printed on the first
turn after a compaction was the pre-compaction one, which with self-compact would have ordered a second
compaction on the spot; and an agent said "I would need the device" about five rules whose issues and PRs
it had closed itself the month before, because nobody had searched for their names. The vault format is
untouched. Two of the additions are opt-in and the installer now asks before installing them.

### Changed
- **The write hook no longer loads the embedding model.** Measured over 24 hours of transcripts: 1453 runs
  of `brain-embed-after-write.sh`, the ones with a changed note averaging 14.4 s (max 50 s) against 0.6 s for
  unchanged ones - the whole difference was BGE-M3 loading from scratch on every edit, 330 minutes a day on
  the tool path. The hook now runs `brain_index.py update` without `--embed` (chunks and BM25 rows, about
  1 s; BM25 recall sees the note at once) and leaves the vectors to `scripts/brain_index_sweep.sh`, which
  the hook starts in the background and a 2-minute timer runs anyway. Dense recall lags a write by about
  15 s instead of the write costing 15 s. `BRAIN_EMBED_SYNC=1` restores the inline embed.
- **Context thresholds are two tiers at 50% and 65%.** The single 80% warning was measured against a
  narrowed `CLAUDE_CODE_AUTO_COMPACT_WINDOW` and came one tool result before auto-compaction. WARNING now
  says "compact at the next clean boundary, prepare the handoff note"; HARD says "compact now". The window
  is `BRAIN_CTX_WINDOW`, else `CLAUDE_CODE_AUTO_COMPACT_WINDOW` (from the environment or the project's
  `.claude/settings.json`), else the model default. `BRAIN_CTX_WARN` / `BRAIN_CTX_HARD` and
  `<project>/.claude/ctx-thresholds` still override. If you tuned your work around the 80% line, set
  `BRAIN_CTX_WARN` back.
- **No threshold order on the first turn after a compaction.** When the transcript's last event after the
  newest `usage` line is a compact boundary, the only number available is the pre-compaction one - the one
  that crossed the threshold. The hook now prints "first turn after compact, no measurement yet", gives no
  order, and clears its per-session delta file. Printing the stale number would have looped self-compact.
- **`brain_index.py` reports the vectors it wrote** (`embedded: N` on its summary line) so the sweeper can
  log a run that did something and stay quiet otherwise.
- **`scripts/update.sh`** also carries `scripts/brain-search`, `scripts/systemd/*` and `patterns/*`, and
  restores `scripts/self-compact.sh`'s executable bit to what it was before the update: whoever answered
  "no" to self-compact stays at no.

### Added
- **`scripts/self-compact.sh` + `docs/self-compact.md` + `docs/SELF_COMPACT_BLOCK.md`** - the agent compacts
  its own session, opt-in. At the hard threshold the context hook says "self-compact now"; the agent writes
  the handover note and the focus summary, starts the script as the last command of its turn, and ends the
  turn. The script waits for the turn to end (the pane shows "esc to interrupt" while busy), sends `/compact`
  with `tmux send-keys`, counts compact boundaries in the transcript from the JSON fields (a session's own
  tool output can contain the string), and types the continuation line when a new one appears. Every step is
  logged with a timestamp, starting with "started"; 30 minutes for the turn, 20 for the boundary;
  `SKIP_COMPACT=1` when the compact was typed by hand; a second copy for the same project exits with
  "already running", matched on the script's own process and never on the shell that launched it.
- **`scripts/brain_index_sweep.sh` + `scripts/systemd/brain-index-sweep.{service,timer}`** - the background
  embedder described above. Same mkdir lock as the hook, a lock older than 30 minutes is treated as a crash
  leftover, `BRAIN_SWEEP_THREADS` (4) caps torch, one log line per run that changed something or failed.
  `setup.sh` installs and enables the timer where `systemd --user` answers, prints the cron line elsewhere,
  and `--no-timers` skips it.
- **`hooks/unsearched-absence-stop.sh`** (`Stop`, `full` profile) - blocks a turn whose answer says a named
  thing is missing, unknown or waited for ("no record of `x-y-z`", "I would need the device", "waiting for")
  when nothing in the turn searched for that name (`brain-search`, `grep`, `rg`, a Grep or Glob call,
  `gh ... --search`). At most two blocks per turn, then it passes with a "brake" line in
  `brain-kit-state/absence-gate.log`. Fenced code in the answer is ignored, names are kebab-case with two or
  more hyphens, the English claim phrases are built in, and `<project>/.claude/absence-patterns` or
  `BRAIN_ABSENCE_RX_FILE` replaces them (`patterns/absence-claims.en.txt` is the built-in list,
  `patterns/absence-claims.tr.txt` a Turkish one). Under 70 ms on the turns it inspects. `BRAIN_ABSENCE_GATE=0`
  turns it off.
- **`scripts/brain-search`** - recall by hand: `brain-search "<query>" [k]` runs the same hook the prompt runs
  and prints the same block, with the short-prompt gate lifted so a one-word name query works. It is the
  search the absence gate asks for.
- **`scripts/desk_ledger.py` + `scripts/systemd/brain-desk-ledger.{service,timer}`** - hourly export of your
  repos' issues and PRs into `knowledge/desk-ledger-<owner>-<repo>.md` (exact titles and branch names, state
  with date, author, and the kebab-case identifiers mentioned in bodies and comments - the text itself is never
  copied), plus `moc/MOC-desk-ledger.md`. Sections are packed to 3500 characters because the index splits on
  `##` and reads the first 4000 of each. Repos from `--repo`, `BRAIN_DESK_REPOS` or `<BRAIN_ROOT>/desk-ledger.repos`;
  `setup.sh` installs the timer only when `gh` is present and you list repos, and skips silently otherwise.
- **Installer prompts and flags.** `setup.sh` asks two questions and installs neither feature on an empty
  answer: narrow the context window (writes `CLAUDE_CODE_AUTO_COMPACT_WINDOW` into the project's
  `.claude/settings.json`; suggested 500000), and install self-compact (tmux session name, default the current
  one). Non-interactive: `--context-window=<N|no>`, `--self-compact=<session|no>`, `--yes-defaults`,
  `--project=DIR`, `--desk-repos=...`, `--no-timers`; stdin not a terminal and no flag means no. Re-running the
  installer with "no" keeps an earlier "yes": not installing is not uninstalling.
- **Usage counter, remote mode.** `BRAIN_RECALL_REMOTE=1` sends the Read hook's increment to the dense daemon's
  new `GET /count?name=` endpoint instead of writing `recall_counts.json` - one writer for a vault that a second
  machine reads over a network share, where two writers race and the stale one wins. `brain_usage_count.bump()`
  is the shared body; the name is validated before it touches the file.

### Fixed
- **`scripts/update.sh` stopped part-way through whenever the release changed `update.sh` itself.** bash reads
  a script as it runs it, and the updater copies the new `scripts/update.sh` over the one that is running; from
  that line on it was executing the new file at the old byte offset, so the chmod, the backup summary, the
  `VERSION` write and the closing message never ran (exit 0, `VERSION` still the old number - measured on
  both 1.0.0 -> 1.1.0 shaped updates). The body now sits in one brace group, which bash parses in full
  before running the first command.

## [1.1.0] - 2026-09-23

A measurement release. 1529 prompt/read pairs from four real sessions over one week were matched up - which notes
recall injected, and which of those the model then opened - and four of the things recall did turned out to
be noise or worse. Nothing here changes what you write or where it lives; the vault format is untouched.
Measured on the author's vault against two gold sets: hit@1 0.600 -> 0.633 and MRR 0.722 -> 0.739 (n=30),
unchanged at hit@1 0.600 / MRR 0.717 (n=15), hit@3 unchanged in both.

### Changed
- **Usage reinforcement now counts reading, not showing.** The counter behind BM25's usage multiplier used
  to be written by the renderer, so a note scored a point every time recall *printed* it - a note the model
  ignored ten times outranked one it opened once. Notes sitting at the counter's cap were 71.7% of all
  injections and were opened 5.4% of the time, against 8.3% for notes below it. The multiplier is unchanged;
  it now reads a counter written by a new `PostToolUse` hook on `Read` (see Added). **Existing installs: the
  old counts measure the wrong thing - reset `<vault>/.index/recall_counts.json` to `{}` when you upgrade.**
- **A three-word prompt gets no recall block.** "go on", "yes do it", "thanks": 88 such blocks in the data,
  and not one note in them was opened. `BRAIN_RECALL_MIN_WORDS` (4) moves the line, `BRAIN_RECALL_FORCE=1`
  exempts a deliberate lookup.
- **A repeat that nobody used is dropped.** Within one session, a note already shown is not shown again if it
  is only FAIR and shares no word with the prompt (339 lines, 22% of all output, read 1.2% of the time
  against a 6.2% baseline), or if it reads like a handover note and has never been opened (171 lines, 3.5%).
  Every note still gets its first showing unconditionally, shared-docs hits are never filtered, and when
  everything is filtered the block is silent rather than claiming nothing matched. `BRAIN_RECALL_REPEAT_FILTER=0`
  restores the old behaviour. The per-session state lives in `<agent-config-dir>/brain-kit-state/seen_*.json`
  and is swept after two days.
- **The printed score is now the engine's own measure.** A line both engines found still prints the RRF value
  (`3.3bd`); a line only one found prints its cosine (`0.71d`) or its BM25 score as a fraction of the best one
  for that query (`0.83b`). The old number was derived from the rank, which the line order already shows, and
  four of five printed scores were therefore saying nothing (0.553 AUC at separating read notes from unread
  ones). The trailing `b`/`d`/`bd` letters are unchanged, so anything parsing them keeps working.
- **The dense daemon no longer encodes whole documents.** Queries are cut to 192 tokens and 1500 characters
  (`BRAIN_EMB_MAX_TOKENS`, `BRAIN_Q_MAX_CHARS`, and `BRAIN_DENSE_Q_MAX` on the client side). CPU encode time is
  linear in query length - 300 words took 2.8 s, 2000 words 30 s - so a pasted report blew past the client
  timeout and, because the daemon is single-threaded, blocked every other session's dense call behind it (29
  timeouts in one 24-hour window). After the caps, every length answers in 0.35-0.73 s, with the gold-set
  numbers unchanged.

### Added
- **`hooks/recall-usage-count.sh` + `scripts/brain_usage_count.py`** - `PostToolUse` on `Read`: when the model
  opens a note in the vault or a memory root, its basename is counted in `<vault>/.index/recall_counts.json`
  (flock + atomic rename, standard library, no output). Re-run `setup.sh` to wire it.
- **`BRAIN_RRF_RECENCY`** - a freshness bonus on the fused score, **off by default and staying off**: it is in
  the tree because the measurement is worth having. Same-day notes are the ones that get opened (17.0% against
  4.3% for notes older than a month), but applying that to the fusion cost hit@1 0.633 -> 0.533 and MRR 0.739
  -> 0.689 on the 30-query set. A fresh note does reach the top - it is just not the one that answers the
  question. `=1` if your own gold set disagrees.

## [1.0.0] - 2026-09-20

The first numbered release. Until now "the kit" meant whatever `main` happened to be, so an installed
copy could not tell you how old it was and an update was a diff by hand. From here on there is a
version next to the install, a tag per release, and one line at session start when a newer tag exists.

### Added
- **Update notice** - `hooks/update-notice.sh` (SessionStart). At most once a day, 2 s budget,
  `git ls-remote --tags` only. It tells; it never installs. Only a version number reaches the model:
  tags are filtered whole-line against `^v[0-9]+\.[0-9]+\.[0-9]+$`, so free text on the remote side
  cannot enter your context. No network, no tags, or a timeout means no output and exit 0.
  `BRAIN_UPDATE_CHECK=0` turns it off; `BRAIN_UPDATE_REMOTE` points it somewhere else (a fork).
- **`scripts/update.sh`** - applies a release when you ask for it. It moves to the *tag*, not to the tip
  of `main`; prints this file's section for the new version and the exact list of files it would
  replace; asks before writing (`--yes` skips, `--dry-run` stops); and copies anything you edited by
  hand into `$BRAIN_ROOT/backups/<stamp>/` before overwriting it. The vault, `settings.json` and your
  skills are never touched.
- **`UPGRADE.md`** - the instruction sheet, written for the model that will run the update, because a
  kit whose installer is a model should have model-readable upgrade instructions too.
- **Per-project context thresholds** - `context-inject.sh` reads `<project>/.claude/ctx-thresholds`
  (`WARN=` and `HARD=`, tokens or `k`). One window size does not fit a five-file repo and a monorepo:
  the warning belongs to the project, not to the machine. No restart needed - the file is read on every
  prompt. `BRAIN_CTX_WARN` remains the global default.
- **`scripts/usage_report.py`** - what a day of sessions actually cost, per project, from the
  transcripts: calls, sub-agent calls, user turns, context per call, cache-read / cache-create / input /
  output tokens and a single comparable "equivalent" figure. Deduplicated by `message.id`.
- **`docs/WATCHERS.md`** - the "keep the watcher outside the model" pattern: why a polling loop that
  lives inside the session burns tokens for nothing, and what to run instead.
- **`docs/DISCIPLINE.md` §9** - two lessons about measuring from transcripts, both learned the
  expensive way.

### Fixed
- `setup.sh` copied only `scripts/*.py`, so `scripts/context_budget.sh` never reached the install and
  the README's "run it after any change" advice pointed at a file that was not there. It now copies the
  shell scripts too, records `VERSION` in the install root, and writes `BRAIN_UPDATE_REMOTE` from the
  checkout's own origin - in its https form, so an ssh clone does not turn the daily check into an
  authenticated call, and only when the address is plain address characters, because every hook
  sources that file.
- `skills/find-skills` named its author as the one who approves an install and listed the projects of
  the author's own machine. It now speaks about the user and about whatever shares the skills folder.
