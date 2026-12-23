#!/usr/bin/env python3
"""UserPromptSubmit: read the mode from the user's message, write the session's mode file, print a MODE line when it
matters.

A strong phrase (sadece sohbet, read only, salt oku, sadece cevap, a bare 'dokunma') sets the persistent LOCKED mode.
An explicit order (yap / başla / devam / uygula / düzelt / yaz ... in a sentence that is not a question; the English
list in openers.py) opens it. A weak word (dur, bekle, konuşalım, stop, wait) or a question is a WARN turn: nothing is
blocked, a change in that turn is counted in the log. A problem report without a request (hata var, çalışmıyor) is an
evaluation turn: by default a WARN turn as well (BRAIN_WORD_GATE_PROBLEM=warn, the setting the author's house ran
with); BRAIN_WORD_GATE_PROBLEM=block makes it a LOCKED turn whose persistent mode does not change. Machine input (a
task notification, a system reminder, a cross-session message) never changes the mode and is outside the lock for
that turn; a continuation after compaction, a slash command and an interruption are the user's turn and carry the mode.
The hook never stops a prompt; on any error it exits 0 without output. BRAIN_WORD_GATE_QUIET=1 writes the mode but
prints nothing.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import classify as C  # noqa: E402
import state as S  # noqa: E402

TEXT = {
    'LOCKED': 'MODE: LOCKED (persistent). File and record changes are turned back at the gate; write the proposal as '
              'text. Only an explicit order from the user (do it, go ahead, apply, fix / yap, başla, devam, uygula, '
              'düzelt ...) opens it.',
    'WARN': 'MODE: WARN (a question, a problem report or a stop word). This turn is an evaluation; a change made in it '
            'is counted in the gate log.',
    'PROBLEM': 'MODE: LOCKED (this turn: a problem report). File and record changes are turned back at the gate; look '
               'into the problem and propose the fix as text. An explicit order (fix, apply / düzelt, yap, uygula ...) '
               'starts it.',
    'OPENED': 'MODE: OPEN (the lock is lifted).',
}


def decide(prompt, prev_turn, prev_persistent, machine, warn_on_problem):
    if machine:
        turn, persistent, marks = C.external_mode(prev_persistent, prev_turn), prev_persistent, ['machine']
    else:
        turn, persistent, marks = C.classify(prompt, prev_persistent, prev_turn)
    if warn_on_problem and turn == S.LOCKED and persistent != S.LOCKED:
        turn = S.WARN
    return turn, persistent, marks


def main():
    d = json.load(sys.stdin)
    sid = d.get('session_id', 'nosid')
    prev_turn, prev_persistent = S.read(sid)
    warn_on_problem = os.environ.get('BRAIN_WORD_GATE_PROBLEM', 'warn') != 'block'
    machine = bool(S.origin(d.get('transcript_path'), d.get('prompt_id')))
    turn, persistent, marks = decide(d.get('prompt', ''), prev_turn, prev_persistent, machine, warn_on_problem)
    S.write(sid, turn, persistent)
    if marks and marks != ['machine']:
        S.log(S.instance(), S.model(d.get('transcript_path')), turn, '-prompt-', ','.join(marks), 'mode')
    if os.environ.get('BRAIN_WORD_GATE_QUIET') == '1':
        return
    if turn == S.LOCKED and persistent != S.LOCKED:
        print(TEXT['PROBLEM'])
    elif turn == S.LOCKED or (turn == S.WARN and not warn_on_problem):
        print(TEXT[turn])
    elif prev_persistent == S.LOCKED and persistent == S.OPEN:
        print(TEXT['OPENED'])


if __name__ == '__main__':
    try:
        main()
    except Exception:   # the hook never stops a prompt
        pass
    sys.exit(0)
