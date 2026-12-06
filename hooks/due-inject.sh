#!/bin/bash
# UserPromptSubmit - prospective memory ("remember to do X on Monday at 11:30").
# The focus file says what you are in the middle of; nothing says what is DUE. This hook scans this
# instance's focus file and its own decision records for lines carrying
#     @due YYYY-MM-DD[ HH:MM] free text
# and prints, on every prompt: overdue items (with days late), today's (with a "NOW" tag once the
# hour has passed) and tomorrow's. Once per day - on the first prompt of the day - it also lists the
# coming week (2-7 days out), the way a person scans "what's on this week" over the first coffee and
# then stops thinking about it; the far horizon stays blurry on purpose. Done: change `@due` to `@due✓`
# on that line - the hook stops seeing it. Silent when nothing is due. Companion of time-inject.sh:
# the clock says what time it is, this says what that time means for you.
# Config: BRAIN_ROOT/BRAIN_DIR/BRAIN_INSTANCE as in _focus_inject.sh; day-state in <config>/brain-kit-state.
# BRAIN_EXPECT (issue #18; on by default, `0` turns it off): `@expect YYYY-MM-DD[ HH:MM] text` lines - a prediction written before the
# outcome is known - come back on the same schedule, marked as an expectation whose outcome is to be written. Closed
# lines (`@expect✓ held:`, `@expect✗ missed:`, `@expect✓ void:`) are not seen, like `@due✓`. Unset or any other value:
# the @expect pattern is not read at all, also on a vault that already holds @expect lines.
# A marker inside fenced code or inline backticks is a format example, not a reminder - for both markers (1.8.0, issue
# #29; until 1.7.1 only @expect was read that way, and a note quoting `@due 2026-01-01 example` raised an OVERDUE line
# on every prompt for good). Backticks pair from the left, the way scripts/brain_expect.py reads them: on a line split
# at backticks the even fields are code, except a last field after an unclosed backtick.
# Quiet (1.9.0, issue #32; BRAIN_QUIET, on unless 0): a block that has not changed is not printed again. The block is
# printed once per day and per stretch of a session between two compactions, and again when its content changes; the
# mark is <config>/brain-kit-state/quiet_<session>_DUE_<instance>, which sessionstart-compact-pointer.sh clears after a
# compaction. The header then says what the block is, and an @expect line is tagged without the standing instruction.
# Measured on the author's install before the change: an overdue expectation came back on every prompt of the day.
# Without a session id in the hook input nothing is remembered and the block is printed every time. With
# BRAIN_QUIET=0 the output is 1.8.0's. 1.9.2: a changed block prints only its new lines (see the quiet branch below).
ENV_FILE="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/brain-kit.env"
SESSION_ROOT="${CLAUDE_PROJECT_DIR:-$PWD}"
. "$(dirname "$0")/_env.sh" 2>/dev/null   # brain-kit.env, an exported value wins over every line form (1.9.2, #24)
. "$(dirname "$0")/_platform.sh" 2>/dev/null   # Windows: python3, jq, path forms; does nothing elsewhere
BRAIN_ROOT="${BRAIN_ROOT:-$HOME/brain}"
VAULT="${BRAIN_DIR:-$BRAIN_ROOT/vault}"
INPUT=$(cat)
. "$(dirname "$0")/_instance.sh" 2>/dev/null; I="$(pid_instance 2>/dev/null)"; [ -z "$I" ] && I="${BRAIN_INSTANCE:-}"   # session-bound identity first (see _instance.sh)
if [ -z "$I" ]; then
  _d="$SESSION_ROOT"
  while [ "$_d" != "/" ] && [ -n "$_d" ]; do
    if [ -f "$_d/.brain-instance" ]; then I=$(head -1 "$_d/.brain-instance" | tr -d '[:space:]'); break; fi
    _up=$(dirname "$_d"); [ "$_up" = "$_d" ] && break; _d=$_up
  done
fi
[ -z "$I" ] && [ -f "$VAULT/.brain-instance" ] && I=$(head -1 "$VAULT/.brain-instance" | tr -d '[:space:]')
[ -z "$I" ] && I="main"

TODAY=$(date +%F); NOWM=$(date +%H:%M)
TOM=$(date -v+1d +%F 2>/dev/null || date -d tomorrow +%F)
WEEK=$(date -v+7d +%F 2>/dev/null || date -d '+7 days' +%F)
DAYS=(Sun Mon Tue Wed Thu Fri Sat)
epoch() { date -j -f %F "$1" +%s 2>/dev/null || date -d "$1" +%s; }
ST="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/brain-kit-state"; mkdir -p "$ST"; DAYF="$ST/due_day_$I"
FIRST=0; [ "$(cat "$DAYF" 2>/dev/null)" = "$TODAY" ] || FIRST=1
EXP=0; [ "${BRAIN_EXPECT:-1}" = 1 ] && EXP=1
QUIET=0; [ "${BRAIN_QUIET:-1}" != "0" ] && QUIET=1
ETAG="EXPECTATION - write the outcome:"; [ "$QUIET" = 1 ] && ETAG="EXPECTATION:"
PATS=(-e '@due [0-9]'); PATLS=(-e '@due [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}')   # one -e per pattern: GNU and BSD grep agree
[ "$EXP" = 1 ] && { PATS+=(-e '@expect [0-9]'); PATLS+=(-e '@expect [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}'); }
FILES=("$VAULT/focus/_FOCUS_$I.txt")
while IFS= read -r f; do
  [ -n "$f" ] && head -8 "$f" | grep -q "^instance: *$I *$" && FILES+=("$f")
done < <(grep -l "${PATS[@]}" "$VAULT"/decision/*.md 2>/dev/null)
# One pass over each matching line, outside inline code spans only: an @expect marker (expectation memory on) is
# rewritten into the @due shape with its instruction, and a newline is put in front of every @due marker, so the loop
# below sees one item per line (a line-based parse only saw the last of several). Inside a code span nothing is
# touched: the marker stays ordinary text of the item before it, or of no item at all. Spans pair the backticks from
# the left: on a line split at backticks the even fields are code, except a last field after an unclosed backtick.
MARKAWK='function conv(s,   o, p) {
  o = ""
  if (ex) while ((p = match(s, /@expect [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]/))) {
    o = o substr(s, 1, p - 1) "@due " substr(s, p + 8, 10); s = substr(s, p + RLENGTH)
    if (match(s, /^ [0-9][0-9]:[0-9][0-9]/)) { o = o substr(s, 1, 6); s = substr(s, 7) }
    o = o " " tag
  }
  s = o s; gsub(/@due [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]/, "\n&", s)
  return s
}
{ n = split($0, f, "`"); o = ""
  for (i = 1; i <= n; i++) o = o (i > 1 ? "`" : "") ((i % 2 || i == n) ? conv(f[i]) : f[i])
  print o }'
FENCED="|"   # file:line inside fenced code: format examples, skipped for both markers
for f in "${FILES[@]}"; do
  [ -f "$f" ] && FENCED="$FENCED$(awk '/^[[:space:]]*```/{f=!f;next} f{printf "%s:%d|", FILENAME, FNR}' "$f" 2>/dev/null)"
done

OUT=$(grep -Hn "${PATLS[@]}" "${FILES[@]}" 2>/dev/null | while IFS= read -r line; do
  loc=${line%%:*}; rest=${line#*:}; ln=${rest%%:*}; body=${rest#*:}; loc=${loc#$VAULT/}
  # ([[ ]] and not `case`: bash 3.2 cannot parse a case pattern's `)` inside this $( ... ))
  [[ "$FENCED" == *"|$VAULT/$loc:$ln|"* ]] && continue
  printf '%s\n' "$body" | awk -v ex="$EXP" -v tag="$ETAG" "$MARKAWK" | grep '^@due ' | while IFS= read -r item; do
  d=${item:5:10}; tail=${item:15}
  hm=$(printf '%s' "$tail" | sed -n 's/^ \([0-9][0-9]:[0-9][0-9]\).*/\1/p')
  txt=$(printf '%s' "$tail" | sed 's/^ \([0-9][0-9]:[0-9][0-9]\)\{0,1\} *//' | cut -c1-140)
  if [[ "$d" < "$TODAY" ]]; then
    printf '  OVERDUE %sd (%s%s) %s  (%s:%s)\n' "$(( ( $(epoch "$TODAY") - $(epoch "$d") ) / 86400 ))" "$d" "${hm:+ $hm}" "$txt" "$loc" "$ln"
  elif [ "$d" = "$TODAY" ]; then
    if [ -n "$hm" ] && [[ "$hm" < "$NOWM" || "$hm" == "$NOWM" ]]; then tag="NOW ($hm)"; else tag="today${hm:+ $hm}"; fi
    printf '  %s - %s  (%s:%s)\n' "$tag" "$txt" "$loc" "$ln"
  elif [ "$d" = "$TOM" ]; then
    printf '  tomorrow%s - %s  (%s:%s)\n' "${hm:+ $hm}" "$txt" "$loc" "$ln"
  elif [ "$FIRST" = 1 ] && [[ "$d" < "$WEEK" || "$d" == "$WEEK" ]]; then
    dow=${DAYS[$(date -j -f %F "$d" +%w 2>/dev/null || date -d "$d" +%w)]}
    printf '  this week %s %s%s - %s  (%s:%s)\n' "$dow" "${d:5}" "${hm:+ $hm}" "$txt" "$loc" "$ln"
  fi
  done
done)
[ "$FIRST" = 1 ] && echo "$TODAY" > "$DAYF"
[ -n "$OUT" ] || exit 0
if [ "$QUIET" = 1 ]; then
  SID=$(printf '%s' "$INPUT" | python3 -c 'import sys,json
try: print(json.load(sys.stdin).get("session_id","") or "")
except Exception: print("")' 2>/dev/null)
  case "$SID" in *[!A-Za-z0-9-]*) SID="" ;; esac
  if [ -n "$SID" ]; then
    SUM=$(printf '%s|%s' "$TODAY" "$OUT" | cksum); QF="$ST/quiet_${SID}_DUE_$I"
    [ "$(cat "$QF" 2>/dev/null)" = "$SUM" ] && exit 0
    # Lines only (1.9.2; BRAIN_DUE_DIFF, on unless 0): once the block has been shown in this stretch of the session, a
    # change prints only the lines not shown before - a new item, an item whose day count moved - under a header that
    # says the whole block was shown earlier; a change that only removed lines prints nothing. The lines shown so far
    # are in <config>/brain-kit-state/quiet_<session>_DUETXT_<instance>, cleared with the other quiet marks after a
    # compaction, so the next stretch starts with the whole block again. Measured on the author's install over five
    # days (132 changes of the block): 119 printed nothing, the rest 3,076 characters in all where printing the whole
    # block each time would have been 579,577. With BRAIN_DUE_DIFF=0 a change prints the whole block, as in 1.9.0.
    DIFF=0; [ "${BRAIN_DUE_DIFF:-1}" != "0" ] && DIFF=1
    TXT="$ST/quiet_${SID}_DUETXT_$I"
    if [ "$DIFF" = 1 ] && [ -f "$QF" ] && [ -f "$TXT" ]; then
      NEWL=$(printf '%s\n' "$OUT" | grep -vxF -f "$TXT")
      printf '%s' "$SUM" > "$QF" 2>/dev/null; printf '%s\n' "$OUT" > "$TXT" 2>/dev/null
      [ -n "$NEWL" ] || exit 0
      echo "DUE ($I; new or changed lines only - the whole block was shown earlier in this stretch of the session):"
      printf '%s\n' "$NEWL"
      exit 0
    fi
    printf '%s' "$SUM" > "$QF" 2>/dev/null
    [ "$DIFF" = 1 ] && printf '%s\n' "$OUT" > "$TXT" 2>/dev/null
  fi
  echo "DUE ($I; shown again only when it changes):"
  printf '%s\n' "$OUT"
  exit 0
fi
HDR="DUE ($I; mark done by changing @due to @due✓; format: '@due YYYY-MM-DD[ HH:MM] text'; week horizon once a day):"
[ "$EXP" = 1 ] && case "$OUT" in *"EXPECTATION - write the outcome:"*) HDR="DUE ($I; mark done by changing @due to @due✓; format: '@due YYYY-MM-DD[ HH:MM] text'; week horizon once a day; close an expectation on its line as '@expect✓ held: <what happened>', '@expect✗ missed: <what happened>' or '@expect✓ void: <why it no longer applies>'):" ;; esac
echo "$HDR"
printf '%s\n' "$OUT"
