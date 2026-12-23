"""Message and tool classes.

Message modes: OPEN | WARN (this turn only) | LOCKED (persistent, or this turn only for a problem report) | EXTERNAL
(machine input: a task notification, a system reminder, a cross-session message, a continuation). A strong phrase
locks until an explicit order opens; a weak word or a question is a warning turn (counted, not blocked); a problem
report without a request is a locked turn whose persistent mode does not change. Machine input does not change the
mode; a continuation after compaction, a slash command and an interruption are the user's turn and carry the mode.

Tool classes: every tool outside the read list changes something (fail closed); a Bash command is read-only only
when readers.bash_reads says so; a consultation (consult.py) is not a change.
"""
import re

from consult import consult
from context import object_touch, touch_lock
from orders import Q_RX, STRONG, WEAK, opens, tr_lower
from problems import problem
from quotes import own_text, triggers
from readers import bash_reads
from state import EXTERNAL, LOCKED, OPEN, WARN

MACHINE = ('<task-notification>', '<system-reminder>', 'Another Claude session sent a message',
           '<cross-session-message', 'This session is being continued from a previous conversation',
           '<command-name>', '<local-command-', '[Request interrupted by user', '<artifact-content-authored',
           '[SYSTEM NOTIFICATION')
PASTE = re.compile(r'^\s*<pasted_content\b[^>]*>')
CONTINUATION = ('This session is being continued from a previous conversation', '<command-name>', '<local-command-',
                '[Request interrupted by user')
# a strong phrase that DEFINES a mode ('sohbet modunda', 'read only kipindeyken') next to an explicit order: the order wins
DEFINES = re.compile(r'\b(?:sohbet|salt[ -]?oku\w*|read[ -]?only|readonly)\s*(?:mod|kip)\w*(?:n?d[ae]|yken|ken)\b')
# a status sentence 'X salt okunur(dur)' describes an object; the second person and 'salt okunur kal/ol' are lock phrases
STATUS = re.compile(r'\bsalt[ -]?okunur(?:d[uıi]r?|lar|ler|muş|mış)?\b(?!\s+(?:ol|kal)(?:[ıiu]n)?\b)')


def external_mode(prev_persistent, prev_turn=None):
    """The mode of a machine turn: EXTERNAL, except that a problem turn's block (turn LOCKED while the persistent mode
    is not) carries into the machine turn, so a subagent started in an evaluation turn cannot open writing."""
    return LOCKED if prev_turn == LOCKED and prev_persistent != LOCKED else EXTERNAL


def blocks(turn, persistent):
    """The gate's decision: block when the turn is LOCKED or the persistent mode is LOCKED (machine turns included:
    a locked model may not open itself through a notification)."""
    return turn == LOCKED or persistent == LOCKED


def classify(prompt, prev_persistent, prev_turn=None):
    """(turn mode, persistent mode, marks)."""
    p = prompt or ''
    if p.lstrip().startswith(MACHINE):
        return (prev_persistent if p.lstrip().startswith(CONTINUATION) else external_mode(prev_persistent, prev_turn)), \
            prev_persistent, ['machine']
    tl = tr_lower(p)
    own = own_text(tl)
    strong = triggers(STRONG, own) or touch_lock(own)
    opener = opens(own_text(tl, tail=False))
    if strong and opener and DEFINES.search(own):
        return OPEN, OPEN, ['strong', 'opener']
    if strong and opener and not (triggers(STRONG, STATUS.sub(' ', own)) or touch_lock(own)):
        return OPEN, OPEN, ['strong', 'opener', 'status']
    if strong:
        return LOCKED, LOCKED, ['strong']
    if opener:
        return OPEN, OPEN, ['opener']
    marks = sorted(set(m.group(1) or m.group(0) for m in WEAK.finditer(tl)))
    if object_touch(own):
        marks.append('bound')
    if tl.rstrip().endswith('?') or Q_RX.search(tl):
        marks.append('question')
    if problem(tl):
        marks.append('problem')
    if 'problem' in marks and 'question' not in marks:
        return LOCKED, prev_persistent, marks
    if marks:
        return (LOCKED if prev_persistent == LOCKED else WARN), prev_persistent, marks
    return prev_persistent, prev_persistent, []


READ_TOOLS = {'Read', 'Grep', 'Glob', 'LS', 'WebSearch', 'WebFetch', 'ToolSearch', 'Skill', 'TaskGet',
              'TaskList', 'TaskOutput', 'ListAgents', 'ReadNotifications', 'ListMcpResourcesTool',
              'ReadMcpResourceTool', 'ReadMcpResourceDirTool', 'REPL', 'Poll'}
# REPL and Poll (Code Mode): the REPL container is not blocked; every shell command, write()/edit() helper and tools.X
# call inside it reaches PreToolUse on its own and is judged one by one (measured 15 Dec 2026: cat passed, write() and
# touch were blocked).


def tool_changes(tool, tool_input, cwd=None):
    """(changes, target). Every tool outside the read list changes something (fail closed). A consultation is not a
    change: the lock protects files."""
    tool_input = tool_input if isinstance(tool_input, dict) else {}
    if consult(tool, tool_input):
        return False, ''
    if tool == 'Bash':
        cmd = str(tool_input.get('command', ''))
        ok, reason = bash_reads(cmd, cwd)
        return (not ok), (reason + ' | ' + mask(cmd))[:120]
    if tool in READ_TOOLS:
        return False, ''
    target = tool_input.get('file_path') or tool_input.get('notebook_path') or tool_input.get('url') or ''
    return True, str(target)[:120]


def mask(s):
    s = re.sub(r'(?i)(\w*(pass|token|key|secret|pwd)\w*\s*[=:]\s*)\S+', r'\1<tok>', s)
    s = re.sub(r'(?<![\w/.-])[A-Za-z0-9_\-+=]{32,}', '<tok>', s)
    return re.sub(r'\s+', ' ', s)[:80]
