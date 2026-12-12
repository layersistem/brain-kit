#!/usr/bin/env python3
"""prune_report - the pruning report (1.9.3): one page of counts, every two weeks, about what the kit and your own rules
cost and whether each part still earns its place. It reads; it never deletes. Every line under "Decisions" is a question
for you with the number it rests on, not a recommendation.

Sections: 1 the gates - decisions and blocks inside the window, from brain-kit-state/*.log; 2 the verdict ledger - rows
per verdict; 3 the hooks wired in settings.json, and entries whose file no longer exists; 4 rule load - each CLAUDE.md
(bytes, sections, lines, words written in capitals), the auto-memory files and how many have not changed in 90 days,
skills, timers; 5 flags waiting in <vault>/_drafts; 6 decisions - a gate that blocked nothing in the window, memory files
older than 90 days, a flag older than seven days, a CLAUDE.md past 20 KB.

Written to <vault>/_drafts/prune-report-<date>.md (drafts stay out of recall) and the path is printed. From the timer
(scripts/systemd/brain-prune-report.timer, Monday 06:10) it runs on even ISO weeks and exits 0 without writing on an odd
one; --force runs it any day. --days N sets the window (default 14), --out DIR the folder. Env: BRAIN_ROOT, BRAIN_DIR,
CLAUDE_CONFIG_DIR, CLAUDE_PROJECT_DIR (the project whose settings.json and CLAUDE.md are read; else the directory you
run from); brain-kit.env is read first, the way the other scripts read it. Standard library only; a missing file is a
line in the report, never a traceback.

Why: a rule set that is never pruned rots. The author's house ran this page for two weeks before it entered the kit
(5 and 7 Dec 2026): two runs, three decisions taken by the human from a number on the page - fourteen memory notes kept,
one hook removed, one gate removed (19 false blocks against 0 real ones in its window)."""
import datetime as dt
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import brain_env
    brain_env.load()
except Exception:
    pass

ARGS = sys.argv[1:]
FORCE = "--force" in ARGS


def opt(name, default):
    if name in ARGS and ARGS.index(name) + 1 < len(ARGS):
        return ARGS[ARGS.index(name) + 1]
    return default


DAYS = int(opt("--days", "14")) if opt("--days", "14").isdigit() and int(opt("--days", "14")) > 0 else 14
NOW = dt.datetime.now()
if not FORCE and NOW.isocalendar()[1] % 2 == 1:
    sys.exit(0)
CFG = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
ROOT = os.environ.get("BRAIN_ROOT") or os.path.expanduser("~/brain")
VAULT = os.environ.get("BRAIN_DIR") or os.path.join(ROOT, "vault")
PROJECT = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
STATE = os.path.join(CFG, "brain-kit-state")
SINCE_S = (NOW - dt.timedelta(days=DAYS)).strftime("%Y-%m-%d")
OUT_DIR = opt("--out", os.path.join(VAULT, "_drafts"))
L = []


def head(t):
    L.extend(["", "## " + t, ""])


def rd(p):
    try:
        with open(p, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except Exception:
        return ""


def age_days(p):
    return (NOW - dt.datetime.fromtimestamp(os.path.getmtime(p))).days


L.append("# Pruning report - %s - window: the last %d days (%s to today)" % (NOW.strftime("%Y-%m-%d %H:%M"), DAYS, SINCE_S))
L.append("")
L.append("This page counts; it deletes nothing. Each line under Decisions is a question for you, with the number it rests on.")

# 1. gates
head("1. Gates (brain-kit-state/*.log, lines dated inside the window)")
gates = {}
for name, blockword in (("delivery-gate", "|block|"), ("absence-gate", "block"), ("hook-dryrun", "would")):
    p = os.path.join(STATE, name + ".log")
    if not os.path.exists(p):
        continue
    n = b = 0
    for line in rd(p).splitlines():
        if len(line) < 10 or not line[:4].isdigit() or line[:10] < SINCE_S:
            continue
        n += 1
        if blockword in line.lower():
            b += 1
    gates[name] = (n, b)
L += ["| gate | decisions | blocks | block rate |", "|---|---|---|---|"]
for g, (n, b) in gates.items():
    L.append("| %s | %d | %d | %s |" % (g, n, b, ("%.1f%%" % (100.0 * b / n)) if n else "-"))
if not gates:
    L.append("| (no gate log in %s) | | | |" % STATE)
zero = [g for g, (n, b) in gates.items() if n and b == 0]

# 2. verdict ledger
head("2. Verdict ledger (rows dated inside the window)")
ledger = os.environ.get("BRAIN_VERDICT_LEDGER") or os.path.join(VAULT, "knowledge", "verdict-ledger.md")
verd = {}
for line in rd(ledger).splitlines():
    if not line.startswith("| 20"):
        continue
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    if len(cells) < 5 or cells[0][:10] < SINCE_S:
        continue
    verd[cells[4]] = verd.get(cells[4], 0) + 1
if verd:
    for k, v in sorted(verd.items(), key=lambda x: -x[1]):
        L.append("- %s: %d" % (k, v))
else:
    L.append("- no rows in the window (%s)" % (ledger if os.path.exists(ledger) else "ledger not found: " + ledger))

# 3. hooks
head("3. Hooks wired (settings.json)")
missing, total = [], 0
for sp in (os.path.join(CFG, "settings.json"), os.path.join(PROJECT, ".claude", "settings.json")):
    text = rd(sp)
    if not text:
        continue
    try:
        cfg = json.loads(text)
    except Exception:
        L.append("- %s: not JSON" % sp)
        continue
    hooks = (cfg or {}).get("hooks") or {}
    if not hooks:
        continue
    L.append("- %s:" % sp)
    for ev, arr in hooks.items():
        names = []
        for grp in arr or []:
            for hk in grp.get("hooks", []) or []:
                cmd = hk.get("command", "")
                total += 1
                for f in re.findall(r"[^\s'\"]+\.(?:sh|py)", cmd):
                    names.append(os.path.basename(f))
                    if not os.path.exists(os.path.expanduser(f)):
                        missing.append("%s/%s" % (ev, os.path.basename(f)))
        L.append("  - %s: %s" % (ev, ", ".join(sorted(set(names))) or "-"))
L.append("- entries: %d; wired to a file that does not exist: %s" % (total, ", ".join(missing) or "none"))

# 4. rule load
head("4. Rule load")
big = []
for cm in (os.path.join(CFG, "CLAUDE.md"), os.path.join(PROJECT, "CLAUDE.md"), os.path.join(PROJECT, ".claude", "CLAUDE.md"),
           os.path.join(VAULT, "CLAUDE.md")):
    t = rd(cm)
    if not t:
        continue
    size = len(t.encode("utf-8"))
    L.append("- %s: %s bytes, %d sections, %d lines, %d words in capitals (6+ letters)" % (
        cm, format(size, ","), len(re.findall(r"^## ", t, re.M)), t.count("\n"), len(re.findall(r"\b[A-Z]{6,}\b", t))))
    if size > 20000:
        big.append((cm, size))
slug = re.sub(r"[/\\:]", "-", PROJECT.rstrip("/\\"))
mem = os.path.join(CFG, "projects", slug, "memory")
files = [f for f in glob.glob(os.path.join(mem, "*.md")) if not f.endswith("MEMORY.md")]
old = sorted(os.path.basename(f) for f in files if age_days(f) > 90)
idx = rd(os.path.join(mem, "MEMORY.md"))
L.append("- auto-memory %s: %d files, %d not changed in 90 days; index %d lines" % (
    mem if os.path.isdir(mem) else "(not found: %s)" % mem, len(files), len(old), idx.count("\n")))
L.append("- skills: %d user-level in %s, %d in the project" % (
    len(glob.glob(os.path.join(CFG, "skills", "*"))), os.path.join(CFG, "skills"),
    len(glob.glob(os.path.join(PROJECT, ".claude", "skills", "*")))))
timers = len(glob.glob(os.path.expanduser("~/.config/systemd/user/*.timer"))) + \
    len(glob.glob(os.path.expanduser("~/Library/LaunchAgents/local.brain-kit.*.plist")))
L.append("- timers: %d (systemd user timers plus launchd agents named local.brain-kit.*)" % timers)
if old:
    L.append("- not changed in 90 days: " + ", ".join(old[:40]) + (" ..." if len(old) > 40 else ""))

# 5. flags
head("5. Flags waiting (<vault>/_drafts/*.flag)")
flags = sorted(glob.glob(os.path.join(VAULT, "_drafts", "*.flag")))
stale = []
for f in flags:
    a = age_days(f)
    L.append("- %s: %d days" % (os.path.basename(f), a))
    if a > 7:
        stale.append(os.path.basename(f))
if not flags:
    L.append("- none")

# 6. decisions
head("6. Decisions (yours; the page only asks)")
dec = []
for g in zero:
    dec.append("- %s: %d decisions and 0 blocks in %d days. Keep it, or take its entry out of settings.json?" % (g, gates[g][0], DAYS))
if old:
    dec.append("- %d auto-memory files have not changed in 90 days. Still true, or stale? Age alone is not a reason to delete." % len(old))
for f in stale:
    dec.append("- %s has waited more than seven days. Act on it, or remove it?" % f)
for cm, size in big:
    dec.append("- %s is %s bytes. Which of its sections does the model still need on every prompt?" % (cm, format(size, ",")))
L += dec or ["- none this time"]

try:
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "prune-report-%s.md" % NOW.strftime("%Y-%m-%d"))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")
    print(path)
except Exception as e:
    sys.stderr.write("prune_report: could not write the report under %s (%s)\n" % (OUT_DIR, e))
    sys.exit(1)
