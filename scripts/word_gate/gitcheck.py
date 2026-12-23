"""Does a git read run a program? A configuration key (repository, user or system; outside a repository 'git diff'
still uses diff.external) or a post-index-change hook that runs a program on a read command rejects: core.fsmonitor,
diff.external, filter.*, diff.*.textconv/command, log.showsignature, core.sshcommand/gitproxy, partial clone keys,
remote.*.uploadpack, gpg.program and gpg.*.program, submodule.*. The key list is split on NUL (-z): 'remote.my
origin.uploadpack' is one key. The list is a block list: a key not on it that runs a program passes. Submodules: every
gitlink directory in the work tree with a .git is checked the same way, deeper than 2 rejects. A directory that does
not exist, or a configuration that cannot be read, rejects. Results are cached per real path.
"""
import os
import re
import subprocess

RUNS_PROGRAM = re.compile(r'^(core\.fsmonitor|diff\.external|filter\..*|diff\..*\.(textconv|command)|log\.showsignature|'
                          r'core\.(sshcommand|gitproxy)|remote\..*\.(uploadpack|promisor)|extensions\.partialclone|'
                          r'gpg\.program|gpg\..*\.program|submodule\..*)$', re.I)
DEPTH = 2
_CACHE = {}


def _git(d, *a):
    return subprocess.run(['git', '-C', d] + list(a), capture_output=True, text=True, timeout=5)


def runs_program(d, depth=0):
    """A reason (str) or None; d is the directory the shell would be in (resolved physically)."""
    if not os.path.isdir(d):
        return 'git directory not resolved: ' + d[-40:]
    key = os.path.realpath(d)
    if key not in _CACHE:
        try:
            _CACHE[key] = _check(key, depth)
        except (OSError, subprocess.SubprocessError):
            _CACHE[key] = 'git configuration not readable'
    return _CACHE[key]


def _check(d, depth):
    r = _git(d, 'config', '--list', '--name-only', '-z')
    bad = [k for k in r.stdout.split('\0') if RUNS_PROGRAM.match(k)] if r.returncode == 0 else ['unreadable']
    if bad:
        return 'git configuration ' + bad[0][:30]
    h = _git(d, 'rev-parse', '--git-path', 'hooks/post-index-change')
    k = os.path.join(d, h.stdout.strip())
    if os.path.isfile(k) and os.access(k, os.X_OK):
        return 'git hook post-index-change'
    t = _git(d, 'rev-parse', '--show-toplevel')
    if t.returncode != 0:
        return None
    top = t.stdout.strip()
    s = _git(top, 'ls-files', '--stage', '-z')
    if s.returncode != 0:
        return 'git submodule list not readable'
    subs = [os.path.join(top, x.split('\t', 1)[1]) for x in s.stdout.split('\0') if x.startswith('160000 ')]
    for a in subs:
        if not os.path.exists(os.path.join(a, '.git')):
            continue
        if depth + 1 > DEPTH:
            return 'git submodule depth'
        n = runs_program(a, depth + 1)
        if n:
            return 'submodule ' + n
    return None
