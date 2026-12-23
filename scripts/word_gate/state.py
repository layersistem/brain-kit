"""Word gate state and log.

Mode file: <state dir>/<session_id>, two lines: the turn's mode and the persistent mode.
Forced mode (for checks): <state dir>/_force holding LOCKED | WARN | OPEN.
Log: <agent-config-dir>/brain-kit-state/word-gate.log, tab separated: time, instance, model, mode, tool, target, decision
(block | warn | mode). State dir: WORD_GATE_DIR, else <agent-config-dir>/brain-kit-state/word-gate.
"""
import datetime
import json
import os

OPEN, WARN, LOCKED, EXTERNAL = 'OPEN', 'WARN', 'LOCKED', 'EXTERNAL'


def config_dir():
    return os.environ.get('CLAUDE_CONFIG_DIR') or os.path.join(os.path.expanduser('~'), '.claude')


def project_root():
    return os.environ.get('CLAUDE_PROJECT_DIR') or os.getcwd()


def state_dir():
    d = os.environ.get('WORD_GATE_DIR') or os.path.join(config_dir(), 'brain-kit-state', 'word-gate')
    os.makedirs(d, exist_ok=True)
    return d


def _safe(sid):
    return ''.join(c for c in str(sid) if c.isalnum() or c in '-_')[:64] or 'nosid'


def read(sid):
    """(turn mode, persistent mode). A _force file sets both."""
    d = state_dir()
    ff = os.path.join(d, '_force')
    if os.path.exists(ff):
        with open(ff) as h:
            k = h.read().strip() or OPEN
        return k, (LOCKED if k == LOCKED else OPEN)
    f = os.path.join(d, _safe(sid))
    if not os.path.exists(f):
        return OPEN, OPEN
    with open(f) as h:
        s = (h.read().split('\n') + ['', ''])[:2]
    turn = s[0] if s[0] in (OPEN, WARN, LOCKED, EXTERNAL) else OPEN
    persistent = s[1] if s[1] in (OPEN, LOCKED) else OPEN
    return turn, persistent


def write(sid, turn, persistent):
    f = os.path.join(state_dir(), _safe(sid))
    tmp = f + '.w'
    with open(tmp, 'w') as h:
        h.write(turn + '\n' + persistent + '\n')
    os.replace(tmp, f)


def instance():
    """The session's instance name: the wrapper's WORD_GATE_INSTANCE, BRAIN_INSTANCE, the nearest .brain-instance file,
    else the project directory's name."""
    for k in ('WORD_GATE_INSTANCE', 'BRAIN_INSTANCE'):
        if os.environ.get(k):
            return os.environ[k][:32]
    d = project_root()
    for _ in range(12):
        bi = os.path.join(d, '.brain-instance')
        if os.path.exists(bi):
            with open(bi) as h:
                return h.read().strip()[:32] or '?'
        up = os.path.dirname(d)
        if up == d:
            break
        d = up
    return os.path.basename(os.path.abspath(project_root()))[:32]


def model(transcript):
    """The model name on the last assistant line of the transcript; '?' when it cannot be read."""
    try:
        with open(transcript, 'rb') as h:
            h.seek(0, 2)
            h.seek(max(0, h.tell() - 65536))
            lines = h.read().decode('utf-8', 'ignore').splitlines()
        for s in reversed(lines):
            if '"model"' not in s:
                continue
            try:
                m = (json.loads(s).get('message') or {}).get('model')
            except ValueError:
                continue
            if m:
                return str(m)[:40]
    except (OSError, TypeError):
        pass
    return '?'


MACHINE_ORIGIN = {'task_notification', 'scheduled', 'peer', 'task-notification', 'system'}


def origin(transcript, prompt_id):
    """The prompt's origin as the transcript records it (turnOrigin / promptSource / origin.kind), '' when not found.
    The hook input carries no origin field; the user line reaches the transcript before the hook runs."""
    if not prompt_id:
        return ''
    try:
        with open(transcript, 'rb') as h:
            h.seek(0, 2)
            h.seek(max(0, h.tell() - 262144))
            lines = h.read().decode('utf-8', 'ignore').splitlines()
    except (OSError, TypeError):
        return ''
    for s in reversed(lines):
        if prompt_id not in s or '"user"' not in s:
            continue
        try:
            e = json.loads(s)
        except ValueError:
            continue
        if not isinstance(e, dict) or e.get('promptId') != prompt_id or e.get('type') != 'user':
            continue
        o = e.get('origin') if isinstance(e.get('origin'), dict) else {}
        for k in (e.get('turnOrigin'), e.get('promptSource'), o.get('kind')):
            if k in MACHINE_ORIGIN:
                return str(k)
    return ''


def log(inst, mdl, mode, tool, target, decision):
    path = os.environ.get('WORD_GATE_LOG') or os.path.join(config_dir(), 'brain-kit-state', 'word-gate.log')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    row = [datetime.datetime.now().isoformat(timespec='seconds'), inst, mdl, mode, tool, target, decision]
    with open(path, 'a') as h:
        h.write('\t'.join(str(a).replace('\t', ' ').replace('\n', ' ') for a in row) + '\n')
