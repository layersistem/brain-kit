#!/bin/bash
# PostToolUse (*) - continuous observation stream (1.9.5: every tool, reads included; until 1.9.4 Bash|Write|Edit|MultiEdit).
# Appends one line per tool call to
#   <vault>/_drafts/observations_<instance>_<YYYY-MM-DD>.md
# Excluded from retrieval. Read by brain_consolidate.py: anything here that no decision record
# explains is flagged "[NO-DR]" in the proposal - work that happened but was never written down.
# Zero model calls, append-only, secrets masked, <=160 chars per line including the prefix.
#
# A subagent's calls go to a separate file, observations-agent_<instance>_<day>.md, each line starting with the first
# eight characters of the agent id. The main file stays the consolidation input; the hyphenated name keeps the agent
# file out of brain_consolidate.py's observations_*_*.md pattern on purpose. On the author's install, 13 Dec 2026,
# about 250 of a day's 447 lines came from subagents and were read as the house's own work. The agent is recognised
# from the agent_id field of the hook input (Claude Code 2.1.346 and later), else from a transcript named agent-*.jsonl.
#
# Reads: Read, Grep and Glob leave one line each; shell reads (cat, grep, sed -n) do not - they are noise here and the
# notes the model opened are counted by recall-usage-count.sh. Measured 14-19 Dec 2026 on the author's install with
# reads included: about 89 lines and 7.7 KB a day, the hook itself 265-275 ms. BRAIN_OBSERVE_READS=0 restores the
# mutation-only stream. BRAIN_DRAFTS_DIR puts the files elsewhere than <vault>/_drafts.
INPUT=$(cat)
ENVF="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/brain-kit.env"; [ -f "$ENVF" ] && { set -a; . "$ENVF"; set +a; }
. "$(dirname "$0")/_platform.sh" 2>/dev/null   # Windows: python3, jq, path forms; does nothing elsewhere
# Identity derives from the SESSION project dir (CLAUDE_PROJECT_DIR), never from the shell cwd.
SESSION_ROOT="${CLAUDE_PROJECT_DIR:-$PWD}"
VAULT="${BRAIN_DIR:-${BRAIN_ROOT:-$HOME/brain}/vault}"
. "$(dirname "$0")/_instance.sh" 2>/dev/null; I="$(pid_instance 2>/dev/null)"; [ -z "$I" ] && I="${BRAIN_INSTANCE:-}"   # session-bound identity first (see _instance.sh)
if [ -z "$I" ]; then                       # walk up from cwd for a .brain-instance marker
  _d="$SESSION_ROOT"
  while [ "$_d" != "/" ] && [ -n "$_d" ]; do
    if [ -f "$_d/.brain-instance" ]; then I=$(head -1 "$_d/.brain-instance" | tr -cd 'a-zA-Z0-9_-'); break; fi
    _up=$(dirname "$_d"); [ "$_up" = "$_d" ] && break; _d=$_up
  done
fi
[ -z "$I" ] && [ -f "$VAULT/.brain-instance" ] && I=$(head -1 "$VAULT/.brain-instance" | tr -cd 'a-zA-Z0-9_-')
[ -z "$I" ] && exit 0   # no identity resolved -> don't log under a shared "default" bucket, skip
{ read -r TOOL; read -r TP; read -r AGENT; } < <(printf '%s' "$INPUT" | jq -r '(.tool_name // ""), (.transcript_path // ""), (.agent_id // "")' 2>/dev/null)
[ -z "$AGENT" ] && case "${TP##*/}" in agent-*.jsonl) AGENT="${TP##*/agent-}"; AGENT="${AGENT%.jsonl}" ;; esac
AGENT="${AGENT:0:8}"; AGENT="${AGENT//[^a-zA-Z0-9_-]/}"
READS="${BRAIN_OBSERVE_READS:-1}"
T='~'   # ${FP/#$HOME/~} re-expands ~ to $HOME under bash 5.2; a variable does not
clip() { if [ "${#1}" -gt "$2" ]; then printf '%s...' "${1:0:$(($2-3))}"; else printf '%s' "$1"; fi; }
field() { printf '%s' "$INPUT" | jq -r "$1 // empty" 2>/dev/null | tr '\n' ' '; }
LINE=""
case "$TOOL" in
  Write|Edit|MultiEdit|NotebookEdit)
    FP=$(field '.tool_input.file_path // .tool_input.notebook_path')
    case "$FP" in ""|*/_drafts/*|*/.index/*) exit 0 ;; esac
    LINE="$TOOL . ${FP/#$HOME/$T}" ;;
  Bash)
    CMD=$(printf '%s' "$INPUT" | jq -r '.tool_input.command // empty')
    HEAD="${CMD%%<<*}"
    printf '%s' "$HEAD" | grep -qE 'git[[:space:]]+(commit|push|checkout|reset)|docker[[:space:]]+(compose|exec|cp|restart|rm)|rsync|scp[[:space:]]|ssh[[:space:]].*(git|docker|python3|sed -i|>)|rm[[:space:]]+-rf?|mv[[:space:]]|gh[[:space:]]+(issue|pr)[[:space:]]+(create|edit|comment|close)' || exit 0
    # mask anything that looks like a token or password. 1.2.0: "Authorization: Bearer <token>" kept the token (only the
    # word "Bearer" was masked), a password glued to -p (mysql -pS3cret, sshpass -p S3cret) was not masked at all, and
    # the case-insensitive `I` flag exists only in GNU sed - BSD sed rejects it and the log line came out empty on
    # macOS. Case is now spelled out in bracket classes, which every sed reads the same way.
    HEAD=$(printf '%s' "$HEAD" | tr '\n' ' ' | sed -E \
      -e 's/(sshpass +-p) +[^ ]+/\1 ***/g' \
      -e "s/(^|[ \"'])-p[^ \"']+/\\1-p***/g")
    LINE="Bash . ${HEAD:0:200}" ;;
  Read)
    [ "$READS" = "0" ] && exit 0
    FP=$(field '.tool_input.file_path')
    case "$FP" in ""|*/_drafts/*|*/.index/*|*/tool-results/*) exit 0 ;; esac
    LINE="Read . ${FP/#$HOME/$T}" ;;
  Grep|Glob)
    [ "$READS" = "0" ] && exit 0
    PT=$(field '.tool_input.pattern'); PP=$(field '.tool_input.path')
    LINE="$TOOL . $(clip "$PT" 60)${PP:+ . ${PP/#$HOME/$T}}" ;;
  Agent)
    AD=$(field '.tool_input.description'); AM=$(field '.tool_input.subagent_type // .tool_input.model')
    LINE="Agent . $(clip "$AD" 80)${AM:+ . $AM}" ;;
  WebSearch)
    LINE="WebSearch . $(clip "$(field '.tool_input.query')" 100)" ;;
  WebFetch)
    LINE="WebFetch . $(field '.tool_input.url' | sed -E 's#^(https?://[^/]+).*#\1#')" ;;   # the host only
  Skill)
    LINE="Skill . $(field '.tool_input.skill')" ;;
  SendMessage)
    LINE="SendMessage . $(field '.tool_input.to')" ;;
  AskUserQuestion|Monitor|TaskStop|ListAgents|ReadNotifications|CronCreate|CronDelete|ScheduleWakeup|Workflow)
    [ "$READS" = "0" ] && exit 0
    LINE="$TOOL" ;;
  mcp__*)
    [ "$READS" = "0" ] && exit 0
    LINE="$TOOL" ;;
  *) exit 0 ;;   # ToolSearch, TaskGet and other internal tools leave no trace
esac
[ -z "$LINE" ] && exit 0
# The token and password mask applies to every tool's line (1.9.5; until then only to Bash: a Grep pattern of the form
# "token=abc123" went through in the clear on the author's install).
LINE=$(printf '%s' "$LINE" | sed -E \
  -e 's/([Tt][Oo][Kk][Ee][Nn]|[Ss][Ee][Cc][Rr][Ee][Tt]|[Pp][Aa][Ss][Ss]([Ww][Oo][Rr][Dd])?|[Kk][Ee][Yy]|[Aa][Uu][Tt][Hh][Oo][Rr][Ii][Zz][Aa][Tt][Ii][Oo][Nn])[=: ]+([Bb][Ee][Aa][Rr][Ee][Rr] +)?[^ ]+/\1=***/g' \
  -e 's/[Bb][Ee][Aa][Rr][Ee][Rr] +[^ ]+/Bearer ***/g' \
  -e 's/(sk-|ghp_|hvs\.|xox[bp]-)[A-Za-z0-9_-]+/\1***/g')
D="${BRAIN_DRAFTS_DIR:-$VAULT/_drafts}"; mkdir -p "$D"
DAY=$(date +%F); NOW=$(date +%H:%M)
if [ -n "$AGENT" ]; then
  OUT="$D/observations-agent_${I}_${DAY}.md"; PRE="- $AGENT . $NOW . "
  [ -f "$OUT" ] || printf '# Observation stream, subagents of %s - %s (automatic, excluded from retrieval and from consolidation)\n' "$I" "$DAY" > "$OUT"
else
  OUT="$D/observations_${I}_${DAY}.md"; PRE="- $NOW . "
  [ -f "$OUT" ] || printf '# Observation stream %s - %s (automatic, excluded from retrieval; consolidation input)\n' "$I" "$DAY" > "$OUT"
fi
MAX=$((160 - ${#PRE}))
[ "${#LINE}" -gt "$MAX" ] && LINE="${LINE:0:$((MAX-3))}..."
printf '%s%s\n' "$PRE" "$LINE" >> "$OUT"
exit 0
