"""A shell command split into words the way the shell reads it; the read-only decision is made on the words.

Everything the shell would expand at run time (backslash, $, backtick, braces, a comment, a heredoc, process
substitution) makes the command not read-only (fail closed). Quotes are resolved. path(): the tilde expansion bash
applies to a cd or git -C word.
"""
import os
import re


class Reject(Exception):
    pass


SEPARATORS = ';&|()\n'
ALLOWED_TARGETS = {'/dev/null', '/dev/stdout', '/dev/stderr'}
USER = re.compile(r'[A-Za-z_][\w.-]*')
FD = re.compile(r'\d+-?|-')


def _word(c, i):
    """(value, has glob, new i, tilde). Quotes resolved; anything that needs shell expansion raises Reject. tilde: 'plain'
    when the word starts with an unquoted ~ and the prefix (up to the first unquoted '/') carries no quote, else
    'quoted', else ''."""
    value, glob, empty = '', False, True
    tilde = 'plain' if c[i:i + 1] == '~' else ''
    while i < len(c) and c[i] not in ' \t<>' + SEPARATORS:
        ch = c[i]
        if ch in '\'"' and tilde == 'plain' and '/' not in value:
            tilde = 'quoted'
        if ch == "'":
            j = c.find("'", i + 1)
            if j < 0:
                raise Reject('unclosed quote')
            value, i = value + c[i + 1:j], j + 1
        elif ch == '"':
            j = i + 1
            while j < len(c) and c[j] != '"':
                if c[j] in '$`\\':
                    raise Reject('expansion inside double quotes')
                j += 1
            if j >= len(c):
                raise Reject('unclosed quote')
            value, i = value + c[i + 1:j], j + 1
        elif ch in '\\$`{}':
            raise Reject('shell expansion: ' + ch)
        elif ch == '#' and empty:
            raise Reject('comment')
        else:
            glob = glob or ch in '*?['
            value, i = value + ch, i + 1
        empty = False
    return value, glob, i, tilde


def tokenize(c):
    """A list of commands, each a list of (value, has glob, tilde). A redirection that is not allowed raises Reject."""
    commands, words, i = [], [], 0
    while i < len(c):
        ch, nxt = c[i], c[i + 1:i + 2]
        if ch in ' \t':
            i += 1
        elif ch == '&' and nxt == '>':
            i = _redirect(c, i + 1, '&')
        elif ch in SEPARATORS:
            commands.append(words) if words else None
            words, i = [], i + 1
        elif ch in '<>':
            i = _redirect(c, i, '')
        else:
            v, g, i, t = _word(c, i)
            if i < len(c) and c[i] in '<>' and v.isdigit() and c[i - 1].isdigit():
                continue   # a file descriptor number (2>/dev/null)
            words.append((v, g, t))
    if words:
        commands.append(words)
    return commands


def _redirect(c, i, prefix):
    op = c[i]
    i += 1
    if c[i:i + 1] in ('>', '&', '|'):
        op, i = op + c[i], i + 1
    while c[i:i + 1] in (' ', '\t'):
        i += 1
    if i >= len(c) or c[i] in SEPARATORS + '<>':   # heredoc, <>, process substitution
        raise Reject('redirection form')
    target, _, i, _ = _word(c, i)
    if op == '<':
        return i
    if op in ('>&', '<&') and FD.fullmatch(target):
        return i
    if target not in ALLOWED_TARGETS:
        raise Reject('redirection: ' + prefix + op + target[:30])
    return i


def path(w):
    """Where a cd or git -C word leads in bash. ~ and ~user expand, ~+ is PWD; ~-, ~N, ~+x, a quoted prefix and a ~
    inside an assignment-shaped word are rejected."""
    v = w[0]
    if re.match(r'[A-Za-z_]\w*=', v) and '~' in v:
        raise Reject('~ in an assignment-shaped word')
    if v[:1] != '~':
        return v
    prefix = v[1:].split('/', 1)[0]
    if w[2] != 'plain':
        raise Reject('quoted ~ prefix')
    if prefix == '+':
        return '.' + v[2:]
    if prefix and not USER.fullmatch(prefix):
        raise Reject('~ form: ~' + prefix[:10])
    return os.path.expanduser(v)
