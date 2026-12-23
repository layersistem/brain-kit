"""Flag dictionary: the flags a read-only command (git: a read-only subcommand) may carry.

Short flags come in two sets per command: ones that take no value and ones that do. A cluster (-abc) is read letter
by letter like getopt: after a no-value letter reading continues, a value letter eats the rest of the cluster. A
letter or a long flag not in the dictionary rejects; abbreviations are not accepted; digits in a cluster are free
(git log -5, rg -C3). A value given as a separate argument is not consumed: every argument starting with '-' is
checked as a flag, and '--' does not end the check, since it can be the value of a flag like -e.
"""
SORT_LONG = {'reverse', 'numeric-sort', 'general-numeric-sort', 'human-numeric-sort', 'month-sort', 'version-sort',
             'unique', 'key', 'field-separator', 'ignore-case', 'ignore-leading-blanks', 'dictionary-order',
             'ignore-nonprinting', 'stable', 'zero-terminated', 'check', 'merge', 'random-sort', 'debug'}
DATE_LONG = {'utc', 'universal', 'date', 'iso-8601', 'rfc-email', 'rfc-3339', 'reference', 'debug', 'file'}
FILE_LONG = {'brief', 'mime', 'mime-type', 'mime-encoding', 'extension', 'dereference', 'no-dereference', 'keep-going',
             'raw', 'no-buffer', 'print0', 'separator', 'exclude', 'exclude-quiet', 'files-from', 'no-pad',
             'special-files'}
RG_LONG = {'ignore-case', 'smart-case', 'case-sensitive', 'fixed-strings', 'word-regexp', 'line-regexp',
           'invert-match', 'count', 'count-matches', 'files', 'files-with-matches', 'files-without-match',
           'line-number', 'no-line-number', 'column', 'no-column', 'with-filename', 'no-filename', 'heading',
           'no-heading', 'context', 'after-context', 'before-context', 'context-separator', 'max-count', 'max-depth',
           'max-filesize', 'glob', 'iglob', 'glob-case-insensitive', 'type', 'type-not', 'type-list', 'hidden',
           'no-ignore', 'no-ignore-vcs', 'no-ignore-dot', 'no-ignore-parent', 'follow', 'multiline',
           'multiline-dotall', 'only-matching', 'quiet', 'json', 'color', 'sort', 'sortr', 'trim', 'vimgrep', 'null',
           'regexp', 'text', 'binary', 'pcre2', 'no-messages', 'stats', 'unrestricted', 'max-columns', 'encoding',
           'passthru', 'replace', 'pre-glob', 'byte-offset', 'crlf', 'pretty', 'no-config', 'include-zero',
           'no-require-git'}
GIT_LONG = {'oneline', 'stat', 'shortstat', 'numstat', 'summary', 'name-only', 'name-status', 'patch', 'no-patch',
            'max-count', 'skip', 'since', 'until', 'after', 'before', 'author', 'committer', 'grep', 'all-match',
            'invert-grep', 'regexp-ignore-case', 'format', 'pretty', 'graph', 'decorate', 'no-decorate', 'all',
            'branches', 'tags', 'reverse', 'follow', 'porcelain', 'short', 'long', 'branch', 'cached', 'staged',
            'word-diff', 'color', 'no-color', 'abbrev', 'abbrev-commit', 'no-abbrev', 'date', 'relative-date',
            'first-parent', 'merges', 'no-merges', 'ignore-space-change', 'ignore-all-space', 'ignore-blank-lines',
            'unified', 'minimal', 'patience', 'histogram', 'diff-filter', 'find-renames', 'no-renames', 'check',
            'quiet', 'exit-code', 'untracked-files', 'ignored', 'show-toplevel', 'show-prefix', 'show-cdup',
            'abbrev-ref', 'verify', 'symbolic-full-name', 'git-dir', 'is-inside-work-tree', 'others', 'deleted',
            'modified', 'stage', 'exclude-standard', 'full-name', 'line-number', 'count', 'files-with-matches',
            'ignore-case', 'word-regexp', 'extended-regexp', 'fixed-strings', 'perl-regexp', 'show-function',
            'function-context', 'contains', 'exact-match', 'always', 'raw', 'relative', 'text', 'no-ext-diff',
            'no-textconv', 'output-indicator-new', 'output-indicator-old', 'output-indicator-context',
            'line-porcelain', 'root', 'show-name', 'show-email', 'encoding', 'name-rev', 'no-prefix'}
_LOG = ('pusbwzRaiEFPmctrgMCBD', 'nSGLU')
# name: (long flags, short letters without a value, short letters with a value)
TABLE = {'sort': (SORT_LONG, 'bdfghiMnRrVsuzcCm', 'kt'), 'date': (DATE_LONG, 'uR', 'dfrI'),
         'file': (FILE_LONG, 'bihLkrn0NEs', 'feF'), 'rg': (RG_LONG, 'iSsFwxvclnNHhuLUoqa0Pbp', 'ABCmdgtTerjME')}
GIT_SHORT = {'log': _LOG, 'show': _LOG, 'shortlog': ('nsec', 'w'), 'diff': ('pusbwzRaMCBD', 'USG'),
             'status': ('sbzv', 'u'), 'blame': ('ltpcsewnfbMC', 'L'), 'rev-parse': ('q', ''),
             'ls-files': ('cdmoisukztvf', 'xX'), 'grep': ('niIvwclLhHoqzaEFGPWpr', 'efABCm'), 'describe': ('', '')}
TABLE.update({'git ' + sub: (GIT_LONG,) + k for sub, k in GIT_SHORT.items()})


def rejected_flag(name, args):
    """The first flag not in the dictionary, or None. name: 'sort', 'git log'; arguments after '--' are checked too."""
    long_flags, short, valued = TABLE[name]
    for a in args:
        if a == '--':
            continue
        if a.startswith('--'):
            if a[2:].split('=', 1)[0] not in long_flags:
                return a
        elif a.startswith('-') and len(a) > 1:
            for ch in a[1:]:
                if ch.isdigit():
                    continue
                if ch in valued:
                    break
                if ch not in short:
                    return a
    return None
