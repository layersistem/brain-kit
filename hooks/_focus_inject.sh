#!/bin/bash
# UserPromptSubmit - FOCUS FIRST: inject this instance's focus file verbatim, plus (optionally)
# open tasks and recent git state. The focus file is the one thing you must keep current; a stale
# focus misdirects every session.
#
# Config: BRAIN_ROOT, BRAIN_DIR (via <claude-dir>/brain-kit.env or the environment)
#         BRAIN_INSTANCE      - instance name (else .brain-instance, else "main")
#         BRAIN_FOCUS_DIRS    - only inject while cwd is under one of these globs (empty = always)
#         BRAIN_ISOLATE_DIRS  - dir globs where this hook stays quiet
#         BRAIN_TODO          - optional task file with a "## OPEN" section
#         BRAIN_PROJECT_GIT   - optional repo path; prints last commits + dirty files
#         BRAIN_FOCUS_MAX     - cap on the whole output in characters (default 8500)
#         BRAIN_FOCUS_LINE_MAX - longest SUMMARY / NOW line before a warning, and the clip for one line when the
#                               focus is truncated (default 1500 characters)
#         BRAIN_QUIET         - on unless 0 (1.9.0, issue #32): a focus file that has not changed since it was shown
#                               is not printed again, and the git lines are printed when they change
#
# 1.9.0 - quiet. Measured on the author's install: a 10,741 character focus file was 68,189 of the 84,086 characters
# the hooks printed in the turns counted, the same text again and again, and on another instance the git summary
# alone came to 15,008 characters. With BRAIN_QUIET on (the default) the focus is printed when the
# file changes and once after every compaction; an unchanged file prints nothing, or one line when its last showing
# was truncated, because the whole file is then not in context. The git lines follow the same rule on their own
# mark. The marks are <config>/brain-kit-state/quiet_<session>_FOCUS_<instance> and ..._GIT_<instance>;
# sessionstart-compact-pointer.sh clears them after a compaction. The long-line warning is printed as before. Without
# a session id in the hook input nothing is remembered and everything is printed. BRAIN_QUIET=0 is 1.8.0's output.
#
# 1.2.0 - the cap. Claude Code does not hand a hook's output to the model when it is longer than about 10,000
# characters: it saves it to a file and the model gets a 2 KB preview. The old cap was 12,000 bytes and its warning
# was the LAST line, so a long focus reached the model as a preview with the warning cut off (measured: a 12,432
# character output, warning at character 12,318). Now the whole output - focus, tasks, git - stays within
# BRAIN_FOCUS_MAX characters (8,500, under the 9,000 the other hooks keep to), and when the focus does not fit, the
# warning is the FIRST line: how long the file is,
# how much of it is shown, and the path to Read for the rest. Characters are counted, not bytes.
ENV_FILE="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/brain-kit.env"
# Identity and scope derive from the SESSION project dir (CLAUDE_PROJECT_DIR), never from the shell cwd:
# a `cd` into another project inside a session must not change who you are or whose memory you read.
SESSION_ROOT="${CLAUDE_PROJECT_DIR:-$PWD}"
. "$(dirname "$0")/_env.sh" 2>/dev/null   # brain-kit.env, an exported value wins over every line form (1.9.2, #24)
. "$(dirname "$0")/_platform.sh" 2>/dev/null   # Windows: python3, jq, path forms; does nothing elsewhere
BRAIN_ROOT="${BRAIN_ROOT:-$HOME/brain}"
VAULT="${BRAIN_DIR:-$BRAIN_ROOT/vault}"
INPUT=""; [ -t 0 ] || INPUT=$(cat)   # the hook payload (session id for the quiet marks); a run by hand has none

for d in ${BRAIN_ISOLATE_DIRS:-}; do
  case "${SESSION_ROOT:-}" in $d|$d/*) exit 0 ;; esac
done
if [ -n "${BRAIN_FOCUS_DIRS:-}" ]; then
  hit=0
  for d in $BRAIN_FOCUS_DIRS; do
    case "$SESSION_ROOT" in $d|$d/*) hit=1; break ;; esac
  done
  [ "$hit" = "0" ] && exit 0
fi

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

FOCUS="$VAULT/focus/_FOCUS_$I.txt"
if [ ! -f "$FOCUS" ]; then
  echo "FOCUS: instance '$I' has no focus file yet - create $FOCUS (first line: SUMMARY: ...)."
  exit 0
fi
# The focus file is the CURRENT state plus pointers; history belongs in decision records. A focus that grows into a
# diary is re-sent on every prompt (measured: a 59 KB summary line cost 96 KB per prompt across every instance).
# Tasks and git come first in the budget (their own cap: 1,500 characters), the focus gets the rest.
QUIET=0; [ "${BRAIN_QUIET:-1}" != "0" ] && QUIET=1
SID=""; ST="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/brain-kit-state"
if [ "$QUIET" = 1 ] && [ -n "$INPUT" ]; then
  SID=$(printf '%s' "$INPUT" | python3 -c 'import sys,json
try: print(json.load(sys.stdin).get("session_id","") or "")
except Exception: print("")' 2>/dev/null)
  case "$SID" in *[!A-Za-z0-9-]*) SID="" ;; esac
  [ -n "$SID" ] && mkdir -p "$ST" 2>/dev/null
fi
TASKS_TAIL=$(
  if [ -n "${BRAIN_TODO:-}" ] && [ -f "$BRAIN_TODO" ]; then
    echo ""
    echo "-- OPEN TASKS --"
    awk '/^## OPEN/{f=1;next} /^## (DONE|CLOSED|CANCELLED)/{f=0} f&&/^### /{print "  - " substr($0,5)}' \
      "$BRAIN_TODO" 2>/dev/null | head -6
  fi
)
GIT_TAIL=$(
  if [ -n "${BRAIN_PROJECT_GIT:-}" ] && [ -d "$BRAIN_PROJECT_GIT/.git" ]; then
    echo ""
    echo "-- RECENT GIT (mutation evidence; compare it against the open tasks) --"
    git -C "$BRAIN_PROJECT_GIT" log --oneline -4 2>/dev/null | sed 's/^/  /'
    git -C "$BRAIN_PROJECT_GIT" status --porcelain 2>/dev/null | head -6 | sed 's/^/  dirty: /'
  fi
)
if [ -n "$SID" ] && [ -n "$GIT_TAIL" ]; then   # quiet: the git lines only when they changed
  GSUM=$(printf '%s' "$GIT_TAIL" | cksum); GF="$ST/quiet_${SID}_GIT_$I"
  if [ "$(cat "$GF" 2>/dev/null)" = "$GSUM" ]; then GIT_TAIL=""; else printf '%s' "$GSUM" > "$GF" 2>/dev/null; fi
fi
NL=$'\n'
FOCUS_TAIL="$TASKS_TAIL${TASKS_TAIL:+${GIT_TAIL:+$NL}}$GIT_TAIL"   # the blank line between the two sections, as before
export FOCUS_TAIL
# Quiet: FOCUS_SHOWN is "full" or "cut" when this very file was shown in this stretch of the session, else empty.
FOCUS_SHOWN=""; FOCUS_STATE=""; FOCUS_SUM=""
if [ -n "$SID" ]; then
  FOCUS_STATE="$ST/quiet_${SID}_FOCUS_$I"; FOCUS_SUM=$(cksum < "$FOCUS" | tr ' ' '-')
  if [ -f "$FOCUS_STATE" ]; then
    IFS='|' read -r _fs _fh < "$FOCUS_STATE"
    [ "$_fs" = "$FOCUS_SUM" ] && FOCUS_SHOWN="$_fh"
  fi
fi
export FOCUS_QUIET="$QUIET" FOCUS_SHOWN FOCUS_STATE FOCUS_SUM
# The renderer prints everything in one write at its very end, so a failure prints nothing and the fallback below
# takes over. The here-document is not inside $( ): bash 3.2 (macOS /bin/bash) scans a command substitution's text
# for quotes and parentheses, here-document or not.
if ! python3 - "$FOCUS" "$I" "${FOCUS#$VAULT/}" <<'PY' 2>/dev/null
import os, sys
path, inst, rel = sys.argv[1], sys.argv[2], sys.argv[3]
def num(name, d):
    v = os.environ.get(name, "").strip()
    return int(v) if v.isdigit() and int(v) > 0 else d
lim, lmax = num("BRAIN_FOCUS_MAX", 8500), num("BRAIN_FOCUS_LINE_MAX", 1500)
with open(path, encoding="utf-8", errors="replace") as fh:
    text = fh.read()
lines = text.splitlines()
tail = os.environ.get("FOCUS_TAIL", "")
if len(tail) > 1500:
    tail = tail[:1500] + "\n  ... [tasks/git trimmed]"
quiet, shown = os.environ.get("FOCUS_QUIET") == "1", os.environ.get("FOCUS_SHOWN", "")
statef, fsum = os.environ.get("FOCUS_STATE", ""), os.environ.get("FOCUS_SUM", "")
head = "CURRENT FOCUS (%s) - from %s; update it whenever the focus changes:" % (inst, rel)
if quiet:
    head = "FOCUS (%s) - from %s; printed again only when the file changes:" % (inst, rel)
rule = []
first = lines[0] if lines else ""
now = next((l for l in lines if l.startswith("NOW")), "")
long_ = [n for n, l in (("SUMMARY", first), ("NOW", now)) if len(l) > lmax]
if long_:
    rule.append("WARNING: focus rule - the %s line%s longer than %d characters (%s). Shorten it; history belongs in "
                "a decision record: %s" % (" and ".join(long_), "s are" if len(long_) > 1 else " is", lmax,
                ", ".join("%s %d" % (n, len(first if n == "SUMMARY" else now)) for n in long_), path))
def assemble(warns, shown, end):
    return "\n".join(warns + [head] + shown + ([end] if end else []) + ([tail] if tail else [])) + "\n"
out = assemble(rule, ["  " + l for l in lines], "")
how = "full"
if quiet and shown in ("full", "cut"):
    # The file has not changed since it was shown in this stretch of the session: no focus lines. Warnings and the
    # tasks and git lines still go out; with none of them the hook prints nothing at all.
    how = ""
    parts = list(rule)
    if shown == "cut":
        parts.append("FOCUS (%s): unchanged since it was last shown, and that showing was truncated - the whole file "
                     "is not in this context: %s" % (inst, path))
    out = "\n".join(parts + ([tail] if tail else [])).lstrip("\n")
    out = out + "\n" if out.strip() else ""
elif len(out) > lim:
    how = "cut"
    clipped = ["  " + (l if len(l) <= lmax else l[:lmax] + "... [line clipped]") for l in lines]
    end = "  ... TRUNCATED: the whole focus (%d characters) is not in this context - Read %s" % (len(text), path)
    def build(n):
        shown = clipped[:n]
        warn = ("WARNING: focus truncated - %s has %d characters and %d of them fit in this output (hook output cap %d). "
                "The rest is NOT in this context: Read %s. Move history into a decision record." %
                (rel, len(text), sum(len(x) + 1 for x in shown), lim, path))
        return assemble([warn] + rule, shown, end)
    lo, hi = 0, len(clipped)          # largest n whose output fits
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if len(build(mid)) <= lim:
            lo = mid
        else:
            hi = mid - 1
    out = build(lo)[:lim]
sys.stdout.buffer.write(out.encode("utf-8"))
if how and statef and fsum:      # after the write: a mark without a showing would hide the focus for good
    try:
        with open(statef, "w") as fh:
            fh.write("%s|%s\n" % (fsum, how))
    except Exception:
        pass
PY
then   # no python3: a byte cap on the whole output (a byte count is never below the character count), warning first
  OUT=$(echo "CURRENT FOCUS ($I) - from ${FOCUS#$VAULT/}; update it whenever the focus changes:"
        sed 's/^/  /' "$FOCUS" 2>/dev/null
        [ -n "$FOCUS_TAIL" ] && printf '%s\n' "$FOCUS_TAIL")
  if [ "$(printf '%s\n' "$OUT" | wc -c)" -gt 8000 ]; then
    echo "WARNING: focus truncated to 8000 bytes of output - Read $FOCUS for the rest."
    printf '%s\n' "$OUT" | head -c 8000; echo
  else
    printf '%s\n' "$OUT"
  fi
fi
exit 0
