#!/usr/bin/env python3
"""brain_usage_count - count the notes the model actually opened, for BM25's usage reinforcement.

stdin: a PostToolUse hook payload. If `tool_name` is Read and `tool_input.file_path` is a markdown note
inside the vault or a memory root, `<vault>/.index/recall_counts.json[basename]` gains one: {"c": n, "ts": …}.
If `tool_name` is Bash, the same happens for every .md note a reader command in `tool_input.command` names
(cat, sed, head, tail, less, more, bat, nl; a relative path is resolved against the payload's `cwd` and a
preceding `cd`; at most five paths per call) - since 1.9.1, issue #34: on the author's install 283 of 382
vault note reads in one two-day window came through Bash and the counter saw none of them.
brain_bm25.py reads that file as a small, capped multiplier (USE_W / USE_CAP), so a note's own reading
history nudges its future rank.

Why it lives here (23 Sep 2026): until this file existed the counter was written by the renderer, which
counted *injections* - every note recall printed scored as "used", including the ones the model skipped.
Measured over 1529 prompt/read pairs on the author's install: notes sitting at the counter's cap accounted
for 71.7% of all injections and were opened 5.4% of the time, while notes below the cap were opened 8.3%
of the time. The reinforcement was pushing unread notes up. The multiplier is unchanged; what feeds it is.

Remote mode (BRAIN_RECALL_REMOTE=1): the counter file is not touched; the increment goes to the dense
daemon as `GET /count?name=<basename>` (brain_searchd.py calls bump() below, under the same flock, on the
machine that owns the vault). For a second machine that reads the vault over a network share: two writers
on one JSON file over SMB race, and the stale reader overwrites the other side's increments. One writer,
the daemon's host, closes that. The tunnel or URL is BRAIN_SEARCHD_URL, as for search.

Prints nothing (a PostToolUse stdout lands in the model's context) and always exits 0. flock plus an atomic
rename, because several sessions on one machine share the file. Standard library only.

Env: BRAIN_ROOT (~/brain) . BRAIN_DIR (<root>/vault) . BRAIN_MEMORY (<root>/memory) . BRAIN_MEMORY2 .
     BRAIN_RECALL_REMOTE (0) . BRAIN_SEARCHD_URL (http://127.0.0.1:8799)
"""
import json
import os
import re
import shlex
import sys
import tempfile
import time
import urllib.parse
import urllib.request

try:                       # POSIX
    import fcntl
    def _lock(fh): fcntl.flock(fh, fcntl.LOCK_EX)
    def _unlock(fh): fcntl.flock(fh, fcntl.LOCK_UN)
except ImportError:        # Windows has no fcntl; msvcrt.locking waits about ten seconds for the byte, then raises
    import msvcrt
    def _lock(fh):
        fh.seek(0); msvcrt.locking(fh.fileno(), msvcrt.LK_LOCK, 1)
    def _unlock(fh):
        fh.seek(0); msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)

BRAIN_ROOT = os.path.expanduser(os.environ.get("BRAIN_ROOT", "~/brain"))
VAULT = os.path.abspath(os.path.expanduser(os.environ.get("BRAIN_DIR") or os.path.join(BRAIN_ROOT, "vault")))
COUNTS = os.path.join(VAULT, ".index", "recall_counts.json")
LOCK = os.path.join(VAULT, ".index", ".recall_counts.lock")
# The memory roots brain_bm25 indexes: the kit's own, and the per-project directory an agent CLI manages.
MEMORY = os.path.abspath(os.path.expanduser(os.environ.get("BRAIN_MEMORY") or os.path.join(BRAIN_ROOT, "memory")))
MEMORY2 = os.environ.get("BRAIN_MEMORY2") or ""
MEMORY2 = os.path.abspath(os.path.expanduser(MEMORY2)) if MEMORY2 else ""
REMOTE = os.environ.get("BRAIN_RECALL_REMOTE") == "1"
URL = os.environ.get("BRAIN_SEARCHD_URL", "http://127.0.0.1:8799").rstrip("/")
# What a counted name may look like: a basename, letters in any script, no path separators. The /count
# endpoint takes this string from the network, so it is validated here rather than trusted there.
NAME_RX = re.compile(r"^[^/\\\x00-\x1f]{1,200}$")


def counted(fp):
    """True for a file the corpus contains: a .md note under the vault or a memory root, excluding the
    directories brain_bm25._corpus skips (hidden, _drafts, _archive) and the agent's own MEMORY.md index."""
    if not fp or not fp.lower().endswith(".md"):
        return False
    p = os.path.abspath(os.path.expanduser(fp))
    nc = os.path.normcase                             # Windows: folder names that differ only in case are one folder
    root = next((r for r in ([VAULT, MEMORY] + ([MEMORY2] if MEMORY2 else [])) if nc(p).startswith(nc(r) + os.sep)), None)
    if root is None:
        return False
    rel = p[len(root) + 1:].split(os.sep)            # the same exclusions brain_bm25._corpus applies
    return not (any(x.startswith(".") for x in rel) or rel[-1] == "MEMORY.md"
                or "_drafts" in rel or "_archive" in rel)


def bump(b):
    """recall_counts.json[b].c += 1 under flock, written through an atomic rename. Also the body of the
    daemon's /count endpoint. Returns False for a name that is not a plausible note basename."""
    if not b or not NAME_RX.match(b) or b == "MEMORY.md" or not b.lower().endswith(".md"):
        return False
    d = os.path.dirname(COUNTS)
    os.makedirs(d, exist_ok=True)
    with open(LOCK, "a+") as lk:
        _lock(lk)
        try:
            try:
                with open(COUNTS, encoding="utf-8") as fh:
                    c = json.load(fh)
            except Exception:
                c = {}
            if not isinstance(c, dict):
                c = {}
            e = c.get(b) or {"c": 0}
            if not isinstance(e, dict):
                e = {"c": int(e or 0)}
            e["c"] = int(e.get("c", 0) or 0) + 1
            e["ts"] = int(time.time())
            c[b] = e
            fd, tmp = tempfile.mkstemp(dir=d, prefix=".rc-")
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(c, fh, ensure_ascii=False)
            os.replace(tmp, COUNTS)
        finally:
            _unlock(lk)
    return True


READERS = {"cat", "sed", "head", "tail", "less", "more", "bat", "nl"}
OPS = {";", "&&", "||", "|", "&", "(", ")", ">", ">>", "<"}


def bash_paths(cmd, cwd):
    """The .md paths a Bash command's reader words name, absolute. A `cd DIR` earlier in the command is the base of the
    relative paths after it; $HOME and ~ are expanded; a word with a glob character is left out (it names no one file)."""
    try:
        lx = shlex.shlex(cmd.replace("$HOME", os.path.expanduser("~")), posix=True, punctuation_chars=True)
        lx.whitespace_split = True
        toks = list(lx)
    except ValueError:                                # an unbalanced quote: nothing to count
        return []
    base, out, words = cwd or os.getcwd(), [], []
    for tok in toks + [";"]:
        if tok not in OPS:
            words.append(tok)
            continue
        if words and words[0] == "cd" and len(words) > 1:
            base = os.path.join(base, os.path.expanduser(words[1]))
        elif words and os.path.basename(words[0]) in READERS:
            for w in words[1:]:
                if w.endswith(".md") and not w.startswith("-") and not any(ch in w for ch in "*?["):
                    out.append(os.path.normpath(os.path.join(base, os.path.expanduser(w))))
        words = []
    return out[:5]


def main():
    try:
        o = json.load(sys.stdin)
    except Exception:
        return
    tool, ti = o.get("tool_name") or "", o.get("tool_input") or {}
    if tool == "Read":
        paths = [ti.get("file_path") or ""]
    elif tool == "Bash":
        paths = bash_paths(ti.get("command") or "", o.get("cwd") or "")
    else:
        return
    for fp in paths:
        if not counted(fp):
            continue
        b = os.path.basename(os.path.abspath(os.path.expanduser(fp)))
        if REMOTE:
            urllib.request.urlopen(URL + "/count?" + urllib.parse.urlencode({"name": b}), timeout=2).read()
        else:
            bump(b)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
