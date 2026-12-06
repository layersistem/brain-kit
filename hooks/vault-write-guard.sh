#!/bin/sh
# PreToolUse (Write|Edit|MultiEdit|NotebookEdit) - PRIVATE MODE, write side (issue #14). With a brain-write.off file in
# <project>/.claude/ or in the agent config dir, a Write, Edit, MultiEdit or NotebookEdit whose target lies inside the
# vault (BRAIN_DIR, symlinks resolved) is denied, with the flag's path in the reason so the model can tell the user how
# to lift it. The flag takes effect on the next tool call, no restart. Its read-side twin, brain-recall.off, lives in
# _auto_retrieve.sh. Without the flag file this hook reads nothing and prints nothing: two file tests, then exit 0.
# Scope (issue #16, 1.9.2): the four file tools; the target is `file_path`, or `notebook_path` for NotebookEdit. Until
# 1.9.1 the hook was wired on Write|Edit only, so a MultiEdit or NotebookEdit into the vault went through unseen.
# A shell command that writes into the vault is not seen here.
CFG="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
SESSION_ROOT="${CLAUDE_PROJECT_DIR:-$PWD}"
OFF=""
for f in "$SESSION_ROOT/.claude/brain-write.off" "$CFG/brain-write.off"; do
  [ -f "$f" ] && { OFF="$f"; break; }
done
[ -n "$OFF" ] || exit 0
ENV_FILE="$CFG/brain-kit.env"
. "$(dirname "$0")/_env.sh" 2>/dev/null   # brain-kit.env, an exported value wins over every line form (1.9.2, #24)
. "$(dirname "$0")/_platform.sh" 2>/dev/null   # Windows: python3, jq, path forms; does nothing elsewhere
BRAIN_ROOT="${BRAIN_ROOT:-$HOME/brain}"
VAULT="${BRAIN_DIR:-$BRAIN_ROOT/vault}"
python3 -c 'import json, os, sys
try:
    ti = json.load(sys.stdin).get("tool_input") or {}
    p = ti.get("file_path") or ti.get("notebook_path") or ""
    v = os.path.realpath(sys.argv[1])
    t = os.path.realpath(p) if p else ""
    if t and (t == v or t.startswith(v + os.sep)):
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
              "permissionDecisionReason": "Vault writes are off in private mode: %s exists. Delete that file to write to %s again." % (sys.argv[2], v)}}))
except Exception:
    pass' "$VAULT" "$OFF" 2>/dev/null
exit 0
