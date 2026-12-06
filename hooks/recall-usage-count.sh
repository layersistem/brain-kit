#!/bin/sh
# PostToolUse (Read|Bash) - usage reinforcement, counted from the right event. When the model opens a note that
# lives in the vault or in a memory root, scripts/brain_usage_count.py adds one to
# <vault>/.index/recall_counts.json and brain_bm25.py reads that as a small capped boost on the note's rank.
#
# Until 23 Sep 2026 this count was written by the renderer instead, and it counted what recall *printed*.
# A note that kept being injected and kept being ignored therefore rose in the ranking: measured over 1529
# prompt/read pairs, notes at the counter's cap were 71.7% of all injections and were opened 5.4% of the
# time, against 8.3% for notes below the cap. The multiplier did not change - the event behind it did.
#
# Since 1.9.1 (issue #34) a Bash call counts too: a note opened with cat, sed, head, tail, less, more, bat or nl is
# a read like any other, and on the author's install 283 of 382 vault note reads in one two-day window came that
# way. The Python side takes the .md paths such a command names (a relative path against the call's cwd and a
# preceding cd). The payload spells the path as the model typed it, so the pre-check below also looks for the
# vault path with $HOME stripped (a `~/...` spelling) and for the memory root's name.
#
# Most Read and Bash calls are source files or commands, so the payload is checked for a plausible path before
# anything is started; that keeps the common case at one `case` statement and no child process. Prints nothing: a
# PostToolUse stdout lands in the model's context, and a counter has nothing to say there.
#
# Second machine: with BRAIN_RECALL_REMOTE=1 the Python side sends the increment to the dense daemon
# (GET /count on BRAIN_SEARCHD_URL) instead of writing the counter file over a network share - one writer.
#
# Config: BRAIN_ROOT, BRAIN_DIR, BRAIN_MEMORY, BRAIN_MEMORY2, BRAIN_RECALL_REMOTE, BRAIN_SEARCHD_URL
#         (via <claude-dir>/brain-kit.env).
ENV_FILE="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/brain-kit.env"
SESSION_ROOT="${CLAUDE_PROJECT_DIR:-$PWD}"
. "$(dirname "$0")/_env.sh" 2>/dev/null   # brain-kit.env, an exported value wins over every line form (1.9.2, #24)
. "$(dirname "$0")/_platform.sh" 2>/dev/null   # Windows: python3, jq, path forms; does nothing elsewhere
BRAIN_ROOT="${BRAIN_ROOT:-$HOME/brain}"
VAULT="${BRAIN_DIR:-$BRAIN_ROOT/vault}"
export BRAIN_ROOT BRAIN_DIR BRAIN_MEMORY BRAIN_RECALL_REMOTE BRAIN_SEARCHD_URL
export BRAIN_MEMORY2="${BRAIN_MEMORY2:-$HOME/.claude/projects/$(printf '%s' "${SESSION_ROOT:-}" | tr '/ _' '---')/memory}"
IN=$(cat)
VREL="${VAULT#"$HOME"}"                    # "/brain/vault": matches both /home/me/brain/vault and ~/brain/vault in a command
case "$IN" in
  *"$VAULT"*|*"$VREL"*|*"/memory/"*) ;;
  *tool_name*Bash*.md*) ;;                 # a Bash call that names a .md file by a relative path: the Python side resolves it against cwd
  *) case "${OSTYPE:-}" in msys*|cygwin*) ;; *) exit 0 ;; esac ;;   # Windows: the payload spells the path C:\\..., the script decides
esac
CNT="$BRAIN_ROOT/scripts/brain_usage_count.py"
[ -f "$CNT" ] || exit 0
printf '%s' "$IN" | python3 "$CNT" >/dev/null 2>&1
exit 0
