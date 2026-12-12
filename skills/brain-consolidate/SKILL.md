---
name: brain-consolidate
description: >
  Nightly consolidation for the brain vault (the waking equivalent of sleep consolidation).
  Use when asked to "consolidate", "distil today's decisions", "scan for superseded notes",
  at the end of a session or before a compaction. Collects a window of decision records,
  finds their older neighbours, and produces a five-part PROPOSAL report. The report is a
  proposal: the human applies what they approve.
---

# brain-consolidate

Decision records pile up. Reusable knowledge stays buried inside them, older records that a
newer decision has invalidated are never marked, and contradictions sit there unnoticed. This
skill turns that cleanup into a reviewable proposal.

## Flow (3 steps)

1. **Build the prompt**

   ```bash
   python3 "$BRAIN_ROOT/scripts/brain_consolidate.py" --since YYYY-MM-DD --until YYYY-MM-DD
   ```

   Writes `<vault>/_drafts/consolidation_<until>_prompt.md`. Default window: yesterday..today.
   No arguments needed for the normal nightly run.

2. **Write the report.** Hand the prompt file to a subagent with the strongest model you have:
   this is a judgement task, not a formatting task. Give the task in four parts, and in the
   positive form - say what the output is, in place of a list of things to avoid (1.9.4; the
   measurement is under "Why the positive form"). A task text that has run on the author's install:

   > **Goal:** read `<vault>/_drafts/consolidation_<until>_prompt.md` and write the consolidation report.
   > **Why:** the window's decision records hold knowledge worth keeping, notes a newer decision has
   > superseded, and contradictions; only a reading of all of them together shows these. The human
   > applies what they approve from your report.
   > **Output:** exactly one file, `<vault>/_drafts/consolidation_<until>.md`, written with the Write
   > tool, with the five sections DISTILL, SUPERSEDE, CONFLICT/DUPLICATE, WEIGHT, SKILL DISTILLATION
   > CANDIDATES. Every statement in it comes from the prompt file; every note name comes from its
   > valid-notes list; a value that looks like a credential is written as `<redacted>`.
   > **Done when:** `python3 "$BRAIN_ROOT/scripts/brain_consolidate.py" --verify <that file>` passes.
   > Run it yourself before you report back, and report its output.

   Gate the result yourself as well before showing it:

   ```bash
   python3 "$BRAIN_ROOT/scripts/brain_consolidate.py" --verify <report.md>
   ```

   That checks all five sections exist and that every `[[wikilink]]` points at an existing note.

3. **Show the human the report.** The human applies the approved items:
   - distil -> write or edit the target note in `knowledge/` or `memory/`
   - supersede -> add `status: superseded` and `superseded_by:` to the old note
   - weight -> add `weight:` to the decision record's frontmatter

   Every change to the vault is one the human approved. That is the whole safety model.

## Why the positive form

Measured on the author's install, 5 December 2026. The task handed to the subagent said "Write
only; Edit is not allowed". The subagent used Edit twice on its own report file, to fix a mistake
of its own, and then rewrote the file with Write. The vault was untouched; the rule had still been
crossed twice within one run, by the reflex of correcting one's own output. A prohibition names one
thing to avoid and leaves every other path open; a statement of the output ("exactly one file,
written with Write") leaves one path. Since that day the author's house writes the task as above,
and the limits below are written the same way: each names what is in scope.

## Limits

- The report draws only on the prompt file: its statements come from the decision records in it,
  its note names from the valid-notes list, and a value that looks like a credential appears as
  `<redacted>`.
- "Superseded" means a newer decision that genuinely invalidates the older one. A related note
  is related, and is listed as such.
- Kill switch `<BRAIN_ROOT>/.brain-loop.disabled` and the daily call cap in `distill_lock.py`
  both apply to scheduled runs.
- The headless path (`--llm`) shells out to `claude -p --tools "" --strict-mcp-config` with the
  prompt on stdin (no tools, no MCP servers: the prompt is built from notes other sessions wrote),
  or to the CLI `BRAIN_CONSOLIDATE_CMD` names (prompt as its last argument). If that CLI is not on
  PATH, use an in-session subagent instead - the prompt file is the same.
- Two runs on the same day overwrite `consolidation_<until>.md`; archive the earlier report with a
  time/status suffix first. The latest run is the one that counts.
  Archived reports for the same window are fed back into the next prompt as "EARLIER RUNS", so a
  re-run lists only what is new or still open.
- A compact-hub whose body already says it was handed over ("superseded by / read that one first")
  is a handover and is reported as one; `status: superseded` is proposed on a real content conflict.
- The prompt carries the observation stream (`observe-mutations.sh`). `[NO-DR]` lines are candidates
  for a missing decision record; a hook self-test line is noise, and is reported as noise.
