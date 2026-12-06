#!/bin/bash
# UserPromptSubmit - a clock for the model. The harness only stamps the DATE at session start
# (no time of day, no session age); this prints, on every prompt: now (local, with weekday),
# how long this session has been open, and how long since the previous prompt.
# Source of session start: ~/.claude/sessions/<pid>.json (sessionId -> startedAt, epoch ms).
# Why: without it a long session cannot resolve "yesterday" or "an hour ago", and after a
# compaction it does not know how much wall-clock time passed. Injecting beats instructing:
# the model has no clock inside; a "figure out the time" instruction produces a guess.
CFG="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
ENV_FILE="$CFG/brain-kit.env"   # 1.2.3: same settings source as every other hook (TZ set there applies to the clock)
. "$(dirname "$0")/_env.sh" 2>/dev/null   # brain-kit.env, an exported value wins over every line form (1.9.2, #24)
. "$(dirname "$0")/_platform.sh" 2>/dev/null   # Windows: python3, jq, path forms; does nothing elsewhere
INPUT=$(cat)
SID=$(printf '%s' "$INPUT" | python3 -c 'import sys,json
try: print(json.load(sys.stdin).get("session_id",""))
except Exception: print("")' 2>/dev/null)
NOW=$(date +%s)
LINE="⏱ NOW $(date '+%F %a %H:%M %Z')"
if [ -n "$SID" ]; then
  START=$(grep -l "\"sessionId\":\"$SID\"" "$CFG"/sessions/*.json 2>/dev/null | head -1 \
    | xargs -I{} python3 -c 'import sys,json;print(int(json.load(open(sys.argv[1], encoding="utf-8")).get("startedAt",0)//1000))' {} 2>/dev/null)
  if [ -n "$START" ] && [ "$START" -gt 0 ] 2>/dev/null; then
    # 1.2.0: `date -r <epoch>` is BSD/macOS only - GNU date reads the argument as a FILE, so on Linux every prompt
    # printed "(started )" and left "No such file or directory" on stderr. GNU `date -d @<epoch>` is the fallback.
    # A session older than a day also prints the start date: "started 14:05" says nothing once 14:05 has come round again.
    E=$((NOW-START)); FMT='+%H:%M'; [ "$E" -ge 86400 ] && FMT='+%F %H:%M'
    SS=$(date -r "$START" "$FMT" 2>/dev/null || date -d "@$START" "$FMT" 2>/dev/null)
    LINE="$LINE · session +$((E/3600))h $(( (E%3600)/60 ))m (started ${SS:-?})"
  fi
  ST="$CFG/brain-kit-state"; mkdir -p "$ST"; LAST_F="$ST/last_prompt_$SID"
  if [ -f "$LAST_F" ]; then
    L=$(cat "$LAST_F"); G=$((NOW-L))
    if [ "$G" -ge 3600 ]; then LINE="$LINE · since last prompt +$((G/3600))h $(( (G%3600)/60 ))m"
    elif [ "$G" -ge 120 ]; then LINE="$LINE · since last prompt +$((G/60))m"; fi
  fi
  echo "$NOW" > "$LAST_F"
  # Issue #14: BRAIN_SHOW_SESSION=1 shows the session id's first 8 characters, the value a record's origin_session:
  # field takes, so a later consolidation can find the transcript that produced the record. The model has no other
  # way to see its own session id.
  [ "${BRAIN_SHOW_SESSION:-0}" = "1" ] && LINE="$LINE · session $(printf '%s' "$SID" | cut -c1-8)"
fi
# 1.9.0 (issue #32): the suffix said the same thing on every prompt. BRAIN_QUIET=0 prints it as before.
if [ "${BRAIN_QUIET:-1}" != "0" ]; then echo "$LINE"; else echo "$LINE  (resolve relative dates against this line, write them absolute)"; fi
exit 0
