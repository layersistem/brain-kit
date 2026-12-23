"""Is a Bash command read-only? An allow list of commands, a flag dictionary (flags.py) and a git check (gitcheck.py).

Words come from shell.tokenize (quotes resolved, no expansion). A command name carries no path; an environment
prefix only from ENV_ALLOWED. find flags from FIND_ALLOWED; sort/date/file/rg and the git subcommands from the flag
dictionary. git: the only general options are --no-pager and -C, a %G format rejects (it runs gpg), no cwd rejects,
every candidate directory goes through gitcheck. cd and git -C resolve their bash forms; a tilde expands only when
the prefix is unquoted and empty, '+' or a user name. Builtins that take a variable name (test/[ -v -R, printf -v)
and [ ] $ ` in an allowed environment value reject (bash evaluates a subscript arithmetically). sed only as
`sed -n N[,M]p file`.
"""
import os
import re

from flags import GIT_SHORT, TABLE, rejected_flag
from gitcheck import runs_program
from shell import Reject, tokenize, path as _path

READ_COMMANDS = {'cat', 'grep', 'egrep', 'fgrep', 'rg', 'ls', 'head', 'tail', 'wc', 'find', 'stat', 'sha256sum',
                 'md5sum', 'file', 'pwd', 'echo', 'printf', 'cd', 'du', 'df', 'date', 'ps', 'diff', 'cmp', 'cut',
                 'tr', 'nl', 'realpath', 'readlink', 'basename', 'dirname', 'which', 'whoami', 'id', 'uname',
                 'true', 'test', '[', 'sort', 'jq', 'git', 'sed'}
ENV_ALLOWED = {'LC_ALL', 'LANG', 'LC_COLLATE', 'TZ', 'NO_COLOR', 'COLUMNS'}
FIND_ALLOWED = {'-name', '-iname', '-path', '-ipath', '-wholename', '-iwholename', '-regex', '-iregex', '-type',
                '-xtype', '-maxdepth', '-mindepth', '-newer', '-newermt', '-mtime', '-mmin', '-atime', '-amin',
                '-ctime', '-cmin', '-size', '-empty', '-user', '-group', '-perm', '-links', '-samefile', '-prune',
                '-print', '-print0', '-printf', '-ls', '-o', '-or', '-a', '-and', '-not', '-true', '-false',
                '-readable', '-writable', '-executable', '-depth', '-mount', '-xdev', '-follow', '-L', '-H', '-P'}
SED_SCRIPT = re.compile(r'(\d+|\$)(,(\d+|\$))?p')
CD_FLAG = re.compile(r'-[LPe@]+')
NAME_TAKING = {'test': ('-v', '-R'), '[': ('-v', '-R')}
ENV_BAD = re.compile(r'[\[\]$`]')


def _git(words, dirs):
    d, args = '', [w[0] for w in words]
    while args[:1] in (['--no-pager'], ['-C']):
        n = 1 if args[0] == '--no-pager' else 2
        if n == 2:
            if len(args) < 2:
                raise Reject('git -C without a value')
            d = os.path.join(d, _path(words[1]))
        args, words = args[n:], words[n:]
    if not args or args[0] not in GIT_SHORT:
        raise Reject('git ' + (args[0][:20] if args else ''))
    if any('%G' in a for a in args[1:]):
        raise Reject('git signature format %G')
    if not dirs:
        raise Reject('git: no cwd, configuration cannot be checked')
    for x in dirs:
        reason = runs_program(os.path.join(x, d) if d else x)
        if reason:
            raise Reject(reason)
    b = rejected_flag('git ' + args[0], args[1:])
    if b:
        raise Reject('git flag ' + b[:20])


def _cd(words, dirs):
    """The candidate directories a bash cd leads to: -L (default) resolves '..' textually, -P physically; with -L bash
    falls back to the physical path, so both candidates are kept."""
    rest, physical = list(words[1:]), False
    while rest and rest[0][0].startswith('-') and rest[0][0] != '-':
        if rest[0][0] == '--':
            rest = rest[1:]
            break
        if not CD_FLAG.fullmatch(rest[0][0]):
            raise Reject('cd flag ' + rest[0][0][:10])
        for ch in rest[0][0][1:]:
            physical = ch == 'P' if ch in 'LP' else physical
        rest = rest[1:]
    if len(rest) > 1:
        raise Reject('cd: too many arguments')
    if rest and rest[0][0] == '-':
        raise Reject('cd: previous directory unknown')
    if rest and rest[0][1]:
        raise Reject('cd with an unquoted glob')
    h = _path(rest[0]) if rest else os.path.expanduser('~')
    new = [os.path.realpath(os.path.join(d, h)) for d in dirs] + ([] if physical else [os.path.normpath(os.path.join(d, h)) for d in dirs])
    return list(dict.fromkeys(dirs + new))


def _command(words, dirs=()):
    """The read-only check of one command; returns the words without the environment prefix."""
    while words and re.match(r'^[A-Za-z_]\w*=', words[0][0]):
        name, value = words[0][0].split('=', 1)
        if name not in ENV_ALLOWED:
            raise Reject('environment prefix: ' + name)
        if ENV_BAD.search(value):
            raise Reject('environment value: ' + name)
        words = words[1:]
    if not words:
        return words
    name, args, globbed = words[0][0], [w[0] for w in words[1:]], any(w[1] for w in words[1:])
    if name not in READ_COMMANDS:
        raise Reject('not allowed: ' + name[:30])
    if any(a in NAME_TAKING.get(name, ()) for a in args) or (name == 'printf' and args[:1] != ['--'] and args[:1]
                                                             and args[0].startswith('-')):
        raise Reject(name + ': option that takes a variable name')
    if globbed and name in ('find', 'sort', 'git', 'rg', 'date', 'sed', 'file'):
        raise Reject(name + ' with an unquoted glob')
    if name == 'find':
        bad = [a for a in args if a.startswith('-') and len(a) > 1 and a not in FIND_ALLOWED
               and not re.match(r'^-\d+[a-zA-Z]?$', a)]
        if bad:
            raise Reject('find ' + bad[0][:20])
    if name == 'git':
        _git(words[1:], dirs)
    if name == 'sed' and not (len(args) >= 2 and args[0] == '-n' and SED_SCRIPT.fullmatch(args[1])
                              and not any(a.startswith('-') for a in args[2:])):
        raise Reject('sed')
    if name in TABLE and rejected_flag(name, args):
        raise Reject(name + ' flag ' + rejected_flag(name, args)[:20])
    return words


def bash_reads(cmd, cwd=None):
    """(is read-only, reason). With cwd the git configuration is checked in the hook's directory and at every cd target
    in the command (subshells included, cumulatively); without cwd, git rejects."""
    dirs = [cwd] if cwd else []
    try:
        for words in tokenize(cmd):
            words = _command(words, dirs)
            if words and words[0][0] == 'cd':
                dirs = _cd(words, dirs)
                if len(dirs) > 8:
                    raise Reject('cd: too many directories for the git check')
    except Reject as r:
        return False, str(r)
    return True, ''
