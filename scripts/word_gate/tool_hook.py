#!/usr/bin/env python3
"""PreToolUse: while the mode is LOCKED, a tool call that changes something is blocked; in a WARN turn it is counted,
not blocked.

A change is every tool outside the read list and every Bash command outside the read-only allow list (fail closed).
There is no exception for record files. The block is a JSON permissionDecision=deny with a systemMessage on screen
(WORD_GATE_DENY=exit2 writes the reason to stderr and exits 2 instead). If the mode cannot be read the gate counts
as OPEN and lets the call through: a hook error does not stop the work.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import classify as C  # noqa: E402
import state as S  # noqa: E402


def block(tool, target):
    reason = ('WORD GATE: %s blocked (%s). Nothing is changed; write the proposal as text. An explicit order from the '
              'user (do it, go ahead, apply, fix / yap, başla, devam, uygula, düzelt ...) opens the gate.' % (tool, target[:60]))
    if os.environ.get('WORD_GATE_DENY', 'json') == 'exit2':
        print(reason, file=sys.stderr)
        sys.exit(2)
    print(json.dumps({'systemMessage': 'WORD GATE: %s blocked; an explicit order (do it / go ahead / yap / başla / devam ...) opens it.' % tool,
                      'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
                                             'permissionDecisionReason': reason}}, ensure_ascii=False))
    sys.exit(0)


def main():
    d = json.load(sys.stdin)
    tool = d.get('tool_name', '')
    turn, persistent = S.read(d.get('session_id', 'nosid'))
    if not C.blocks(turn, persistent) and turn != S.WARN:
        return
    try:
        changes, target = C.tool_changes(tool, d.get('tool_input'), d.get('cwd'))
    except Exception:   # a classifier error counts as a change while locked
        changes, target = True, 'classifier error'
    if not changes:
        return
    decision = 'block' if C.blocks(turn, persistent) else 'warn'
    try:
        S.log(S.instance(), S.model(d.get('transcript_path')), S.LOCKED if decision == 'block' else turn, tool, target, decision)
    except OSError:
        pass
    if decision == 'block':
        block(tool, target)


if __name__ == '__main__':
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        pass
    sys.exit(0)
