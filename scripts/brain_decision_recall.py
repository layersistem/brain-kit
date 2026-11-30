#!/usr/bin/env python3
"""brain_decision_recall - decision-time recall, the body of hooks/decision-recall.sh (PreToolUse, Write|Edit).

Prompt recall (hooks/_auto_retrieve.sh) builds its query from what the user typed, and runs only when the user types.
The moment memory matters most, a decision record being written, happens in a tool turn where nothing recalls
anything, and the decision's own words ("cap the retry budget on the export job") rarely resemble the words of the
older lesson that argues against it ("we removed client-side throttling from the sync path"). When a Write or Edit
targets <vault>/decision/*.md this script returns two views. Claude Code delivers them with the tool's result, so the
model reads them right after the record is written (or refused) and fixes the record with an Edit if one argues against
it; showing them before the first write would mean refusing that write once, which this hook never does:

  A TOPIC      the closest notes to the decision: the file name's slug plus the first 300 characters being written.
               The record being written is left out, and so are the notes that go to B.
  B OBJECTION  the notes from the same ranking that live under a research folder (BRAIN_DECISION_OBJECTION_DIRS,
               default "research digs"), so a strategic lesson or a piece of counter-evidence is not outranked by
               routine notes. When none rank, a second query adds lesson words (BRAIN_DECISION_WIDEN); when that
               finds nothing either, one line says that no match is not the same as no record.

Origin (author's install, October 2026): a decision was written while a research note that argued against it sat in
the vault. Prompt recall showed no strong note in that turn and never ran during the tool turns that followed.

Quiet (1.9.0, issue #32; BRAIN_QUIET, on unless 0). Measured on the author's install before the change: six writes to
one handover record brought the same seven notes six times, under wording that asked for a line nobody wrote. With
quiet on the list is shown once per record in a stretch of a session between two compactions (the mark is
<agent-config-dir>/brain-kit-state/quiet_<session>_DECISION, cleared by hooks/sessionstart-compact-pointer.sh), it
holds the strong matches only, the wording is informational, and nothing is printed when no note matches strongly.
The names left out go to brain-kit-state/recall-quiet.log, as for prompt recall. Strength needs the dense engine: in
a write where it did not answer, the two views are 1.8.0's, still once per record. BRAIN_QUIET=0 is 1.8.0's output.

Output: one JSON object with hookSpecificOutput.additionalContext, because PreToolUse does not pass plain stdout to
the model. There is no permission decision in it: the write goes through the user's normal permission flow. Any error
prints nothing. A line per firing goes to <agent-config-dir>/brain-kit-state/decision-recall.log (epoch|file|A|B|widened).
Usage: brain_decision_recall.py < hook-input.json"""
import json
import os
import pathlib
import re
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
K = 14                 # one ranking feeds both views; B needs depth, since research notes rarely rank in the top 5
A_MAX = B_MAX = 4
SNIP = 300
WIDEN_DEFAULT = "research lesson precedent abandoned rejected failed removed counter evidence"


def vault_dir():
    root = os.environ.get("BRAIN_ROOT") or os.path.expanduser("~/brain")
    return os.environ.get("BRAIN_DIR") or os.path.join(root, "vault")


def target(o):
    """(path, query) when the tool call writes a decision record, else None. Paths are compared after resolving
    symlinks, so a vault reached through a link or a mount point matches the BRAIN_DIR it is configured as."""
    ti = o.get("tool_input") or {}
    fp = ti.get("file_path") or ""
    if not fp.endswith(".md"):
        return None
    dec = os.path.realpath(os.path.join(vault_dir(), "decision"))
    real = os.path.realpath(fp)
    if not real.startswith(dec + os.sep):
        return None
    slug = re.sub(r"^DR-\d{4}-\d{2}-\d{2}-?", "", pathlib.Path(fp).stem)
    slug = re.sub(r"[-_]+", " ", slug).strip()
    text = (ti.get("content") or "") + " " + (ti.get("new_string") or "")
    snip = re.sub(r"\s+", " ", text).strip()[:SNIP]
    q = (slug + " " + snip).strip()
    return (real, q) if q else None


def where(r, bw):
    """A hit's readable path: vault and docs-root hits resolve to the real file; anything else keeps its tagged path."""
    p = r.get("path") or ""
    tag, _, rest = p.partition("/")
    if tag == "vault" and rest:
        return os.path.join(vault_dir(), rest)
    if bw is not None and bw.is_wiki(r.get("root")) and rest:
        try:
            return str(bw.resolve(r.get("root"), rest))
        except Exception:
            return p
    return p


def line(r, path):
    h = (r.get("heading") or "").strip()[:70]
    return "    [%s] %s%s  (%s)" % (r.get("score", "?"), r.get("note", "?"), (" > " + h) if h else "", path)


def main():
    try:
        o = json.load(sys.stdin)
    except Exception:
        return
    hit = target(o)
    if not hit:
        return
    real, q = hit
    cfg = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
    name = pathlib.Path(real).name
    quiet = os.environ.get("BRAIN_QUIET", "1") != "0"
    sid = str(o.get("session_id") or "")
    mark = os.path.join(cfg, "brain-kit-state", "quiet_%s_DECISION" % sid) if quiet and re.fullmatch(r"[A-Za-z0-9-]+", sid) else ""
    shown = set()
    if mark:
        try:
            with open(mark, encoding="utf-8") as fh:
                shown = set(fh.read().split("\n"))
        except Exception:
            shown = set()
        if name in shown:
            return                             # this record's list is already in this stretch of the session
    sys.path.insert(0, str(HERE))
    import brain_recall as br                  # imported only for a decision write: every other Write/Edit stays cheap
    try:
        import brain_wiki as bw
    except Exception:
        bw = None
    dirs = os.environ.get("BRAIN_DECISION_OBJECTION_DIRS", "research digs").split()

    def objection(r):
        p = "/" + (r.get("path") or "")
        return any("/%s/" % d.strip("/") in p for d in dirs)

    def ranked(query):
        out = []
        for r in br.recall(query, K):
            p = where(r, bw)
            if os.path.realpath(p) != real:
                out.append((r, p))
        return out

    rows = ranked(q)
    dm = float(os.environ.get("BRAIN_DENSE_MIN", "0.62") or 0.62)

    def strong(r):                             # the prompt renderer's test (scripts/brain_recall_print.py)
        try:
            return str(r.get("score", "")).endswith("bd") or (r.get("cos") is not None and float(r["cos"]) >= dm)
        except Exception:
            return False

    dense = any("d" in str(r.get("score", "")) or r.get("dense_answered") for r, _ in rows)
    left = []
    if quiet and dense:                        # strength can be told only when the dense engine answered
        left = [r.get("note", "?") for r, _ in rows if not strong(r)]
        rows = [x for x in rows if strong(x[0])]
    a = [x for x in rows if not objection(x[0])][:A_MAX]
    b = [x for x in rows if objection(x[0])][:B_MAX]
    widened = 0
    if mark:
        try:
            os.makedirs(os.path.dirname(mark), exist_ok=True)
            with open(mark, "w", encoding="utf-8") as fh:
                fh.write("\n".join(sorted(x for x in shown | {name} if x)))
        except Exception:
            pass
    if quiet and dense:
        try:
            with open(os.path.join(cfg, "brain-kit-state", "recall-quiet.log"), "a", encoding="utf-8") as fh:
                clean = lambda names: ",".join(str(n).replace("|", "/").replace(",", ";") for n in names)
                fh.write("%d|%s|%s|%s|decision:%s\n" % (time.time(), sid or "-", clean(r.get("note", "?") for r, _ in a + b),
                                                        clean(dict.fromkeys(left)), name))
        except Exception:
            pass
        if not a and not b:
            return                             # no strong match: nothing to say
    elif dirs and not b:
        widened = 1
        b = [x for x in ranked(q + " " + os.environ.get("BRAIN_DECISION_WIDEN", WIDEN_DEFAULT)) if objection(x[0])][:B_MAX]
    if not a and not b and not dirs:
        return                                 # objection view switched off and nothing on topic: nothing to say
    root = os.environ.get("BRAIN_ROOT") or os.path.expanduser("~/brain")
    out = ["DECISION-TIME RECALL - %s (this list arrives with the write's result). What the vault already holds on "
           "this decision (a title seen is not a note read: open the ones that bear on it, and if one argues against "
           "the decision, Edit the record to say so):" % name]
    if a:
        out.append("  A TOPIC (closest notes):")
        out += [line(r, p) for r, p in a]
    if b:
        out.append("  B OBJECTION (%s - lessons and counter-evidence first):" % ", ".join(d.strip("/") + "/" for d in dirs))
        out += [line(r, p) for r, p in b]
    elif dirs:
        out.append("  B OBJECTION: nothing under %s matched - no match is not the same as no record. For a large "
                   "decision, search by the domain's own name: %s \"<name>\"" % (
                       ", ".join(d.strip("/") + "/" for d in dirs), os.path.join(root, "scripts", "brain-search")))
    out.append("  (off: touch %s)" % os.path.join(cfg, "brain-decision-recall.disabled"))
    if quiet and dense:
        out = ["DECISION-TIME RECALL - %s was written. Notes that match it strongly (shown once per record in a "
               "session; %d fair not shown):" % (name, len(dict.fromkeys(left)))]
        if a:
            out.append("  A TOPIC:")
            out += [line(r, p) for r, p in a]
        if b:
            out.append("  B OBJECTION (%s):" % ", ".join(d.strip("/") + "/" for d in dirs))
            out += [line(r, p) for r, p in b]
    ctx = "\n".join(out)
    if os.environ.get("BRAIN_RECALL_NEUTRALIZE", "1") != "0":   # issue #14: same filter as the prompt recall renderer; on unless turned off (1.8.0)
        sys.path.insert(0, str(HERE))
        import brain_neutralize
        ctx = brain_neutralize.neutralize(ctx)
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                             "additionalContext": ctx}}, ensure_ascii=False))
    try:
        st = os.path.join(cfg, "brain-kit-state")
        os.makedirs(st, exist_ok=True)
        with open(os.path.join(st, "decision-recall.log"), "a") as f:
            f.write("%d|%s|%d|%d|%d\n" % (time.time(), name, len(a), len(b), widened))
    except Exception:
        pass


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
