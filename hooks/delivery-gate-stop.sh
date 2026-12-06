#!/bin/bash
. "$(dirname "$0")/_dryrun.sh"   # dry-run layer: HOOK_DRY_RUN=1 -> report instead of block
# Stop hook - DELIVERY GATE (1.9.2). Blocks a turn whose final answer leaves an open end: a check it says it did
# not do ("not tested", "unverified", "I did not measure"), or an option handed back to the human instead of a
# finished delivery ("let me know if", "want me to", "shall I also ...?").
#
# The failure it exists for: a model finishes most of a task and closes with "I haven't tested the migration path,
# let me know if you want me to". The human then spends a turn saying "yes, test it", on work that was inside the
# task to begin with. On the author's install the same gate (word matching, no model call) ran for five days before
# this release: 140 turn endings, 10 blocks, 5 of them real - two option sentences withdrawn, three measurements
# done in the same turn; the other five fell on turns with no tool call, where the sentence was a report, not an
# offer. The cost of a false block is one extra message; the cost of a miss is a task handed back half done.
#
# RULE: the last assistant text of the turn, with fenced code and double-quoted text removed, is matched against
# the open-end phrases. A match blocks once, with the phrase in the reason: do the thing now if it is inside the
# task, record it if it is outside, never offer it; and add at most two lines - the answer on screen is not
# rewritten or repeated (a second full answer is what a gate must not cause). The second pass of the same Stop
# (stop_hook_active) goes through, so one block per turn at most. A subagent's transcript is not read.
#
# Phrases: English built in (patterns/delivery-open-ends.en.txt next to the hooks' folder). Your own language or
# phrasing: <project>/.claude/delivery-patterns, or BRAIN_DELIVERY_RX_FILE=<file> - one extended regex per line,
# joined with "|", replacing the built-in list. A Turkish set ships as patterns/delivery-open-ends.tr.txt. "Do you
# approve?" is not an open end on purpose: it is the one honest ending for work that had no order.
# BRAIN_DELIVERY_GATE=0 disables the hook. Every decision is one line in <agent-config-dir>/brain-kit-state/
# delivery-gate.log (time, pass or block, the matched phrase) so the gate's rate can be read, not guessed.
. "$(dirname "$0")/_env.sh" 2>/dev/null   # brain-kit.env, an exported value wins over every line form (1.9.2, #24)
. "$(dirname "$0")/_platform.sh" 2>/dev/null   # Windows: python3, jq, path forms; does nothing elsewhere
[ "${BRAIN_DELIVERY_GATE:-1}" = "0" ] && exit 0
INPUT=$(cat)
# One jq call, values quoted for the shell: a tab-separated `read` drops an empty field (an input without
# transcript_path put the cwd into TP - measured on the first run of the 1.9.2 checks).
eval "$(printf '%s' "$INPUT" | jq -r '@sh "ACTIVE=\((.stop_hook_active // false) | tostring) TP=\(.transcript_path // "") CWD=\(.cwd // "")"' 2>/dev/null)"
[ "$ACTIVE" = "true" ] && exit 0
case "$(basename "${TP:-x}")" in agent-*) exit 0 ;; esac
# The answer: the field the client sends with the Stop event; else the last assistant text in the transcript's tail.
LAST=$(printf '%s' "$INPUT" | jq -r '.last_assistant_message // empty' 2>/dev/null)
if [ -z "$LAST" ]; then
  { [ -z "$TP" ] || [ ! -f "$TP" ]; } && exit 0
  LAST=$(tail -c 4000000 "$TP" | tail -n +2 | jq -rc 'select(.type=="assistant") | [.message.content[]? | select(.type=="text") | .text] | join("\n") | select(length > 0)' 2>/dev/null | tail -1)
fi
[ -z "$LAST" ] && exit 0
# Fenced code is an example, a double-quoted span is someone else's words (an error line, the human's sentence).
PLAIN=$(printf '%s\n' "$LAST" | awk '/^[[:space:]]*```/{k=!k; next} !k' | sed 's/"[^"]*"//g')
CFG="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
RX_FILE="${BRAIN_DELIVERY_RX_FILE:-$CWD/.claude/delivery-patterns}"
[ -f "$RX_FILE" ] || RX_FILE="$(dirname "$0")/../patterns/delivery-open-ends.en.txt"
if [ -f "$RX_FILE" ]; then
  RX=$(grep -v '^[[:space:]]*#' "$RX_FILE" | grep -v '^[[:space:]]*$' | paste -sd '|' -)
else
  RX="(not|never|haven't|have not|didn't|did not|wasn't|was not) (yet )?(been )?(tested|verified|checked|measured|confirmed|run)|(untested|unverified|unchecked|unmeasured|unconfirmed)|let me know (if|whether|when)|(would|do) you (like|want) me to|want me to|(shall|should) i [a-z]+"
fi
[ -z "$RX" ] && exit 0
M=$(printf '%s' "$PLAIN" | grep -oiE "$RX" 2>/dev/null | head -1 | cut -c1-80)
LOG="$CFG/brain-kit-state/delivery-gate.log"; mkdir -p "$CFG/brain-kit-state" 2>/dev/null
if [ -z "$M" ]; then
  printf '%s|pass|\n' "$(date '+%Y-%m-%d %H:%M:%S')" >> "$LOG" 2>/dev/null
  exit 0
fi
printf '%s|block|%s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$M" >> "$LOG" 2>/dev/null
dry_guard "delivery-gate-stop" "open end"
jq -n --arg m "$M" '{decision:"block", reason:("DELIVERY GATE: the answer leaves an open end: [" + $m + "]. If that thing is inside the task, do it now (test, check, measure, run) and write the result. If it is outside the task, record it where your work is tracked and do not offer it: with an order you do it, without one you do not ask. The answer already on screen stays - add at most two lines saying what you completed; do not rewrite or repeat it.")}'
exit 0
