#!/bin/bash
# PreToolUse (every tool) - WORD GATE, tool side (1.9.5). While the session's mode is LOCKED (word-gate-prompt.sh),
# a tool call that changes something is denied with the reason on screen; in a WARN turn it is counted in
# <agent-config-dir>/brain-kit-state/word-gate.log and let through. A change is every tool outside the read list
# (Read, Grep, Glob, WebSearch, WebFetch, Skill, the REPL ...) and every Bash command outside the read-only allow
# list (cat, grep, ls, head, tail, git log/show/diff/status ...; no redirection, no expansion, no unknown flag). A
# subagent without isolation and a message to another session pass: the lock protects files, not conversation.
# BRAIN_WORD_GATE=0 turns the gate off. Code: scripts/word_gate/tool_hook.py, README "The word gate".
. "$(dirname "$0")/_env.sh" 2>/dev/null
. "$(dirname "$0")/_platform.sh" 2>/dev/null
[ "${BRAIN_WORD_GATE:-1}" = "0" ] && exit 0
command -v python3 >/dev/null 2>&1 || exit 0
. "$(dirname "$0")/_instance.sh" 2>/dev/null; I="$(pid_instance 2>/dev/null)"; [ -z "$I" ] && I="${BRAIN_INSTANCE:-}"
export WORD_GATE_INSTANCE="$I"
exec python3 "${BRAIN_ROOT:-$HOME/brain}/scripts/word_gate/tool_hook.py"
