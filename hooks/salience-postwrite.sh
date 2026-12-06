#!/bin/bash
# PostToolUse (Write|Edit) - second half of salience-inject.sh: if a correction signal landed in this session (last 3 h)
# and a decision record is then written WITHOUT a `weight:` line, say so. The amygdala tagged the moment; the hippocampus
# should not file it as routine. Warning only; touches no file.
INPUT=$(cat)
ENV_FILE="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/brain-kit.env"   # 1.2.3: same settings source as every other hook
. "$(dirname "$0")/_env.sh" 2>/dev/null   # brain-kit.env, an exported value wins over every line form (1.9.2, #24)
. "$(dirname "$0")/_platform.sh" 2>/dev/null   # Windows: python3, jq, path forms; does nothing elsewhere
[ "${BRAIN_SIGNALS:-}" = "quiet" ] && exit 0   # 1.9.0 (issue #32): the signal was not printed, so its follow-up is not either
read -r SID FP < <(printf '%s' "$INPUT" | python3 -c 'import sys,json
try:
    o=json.load(sys.stdin); print(o.get("session_id",""), (o.get("tool_input") or {}).get("file_path",""))
except Exception: print("", "")' 2>/dev/null)
FP=$(brain_fp "$FP")
case "$FP" in */decision/*.md) ;; *) exit 0 ;; esac
[ -f "$FP" ] || exit 0
F="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/brain-kit-state/salience_${SID:-x}"; [ -f "$F" ] || exit 0
NOW=$(date +%s); RECENT=$(awk -F'|' -v n="$NOW" '($1+0) > n-10800 {c++} END{print c+0}' "$F")
[ "$RECENT" -gt 0 ] || exit 0
head -12 "$FP" | grep -qE '^weight: *(lesson|canon|approval|ders|kanon|onay)' && exit 0
echo "SALIENCE: $RECENT correction signal(s) this session and $(basename "$FP") has no weight. If it records the correction, add \`weight: lesson\` + \"## Lesson\" (ranked above routine, never decays). If unrelated, ignore."
