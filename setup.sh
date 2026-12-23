#!/usr/bin/env bash
# brain-kit installer - persistent memory + consolidation for Claude Code and other agent CLIs.
# Usage: ./setup.sh [--minimal|--full] [--no-embed] [--project=DIR] [--context-window=<N|auto>] [--self-compact=<session|no>]
#                   [--caveman=<yes|no>] [--desk-repos="owner/a owner/b"] [--no-timers] [--yes-defaults]
#                   [--idle-compaction=<off|keep>] [--thinking-updates=<off|keep>] [--prune-report=<yes|no>]
#                   [--permission-mode=<auto|bypass|keep>] [--word-gate=<yes|no>]
#   --minimal          16 of the 23 hook entries: no postwrite check, no observation stream, no word gate, no Stop gates;
#                      no consolidation skill.
#                      Recorded as BRAIN_PROFILE in brain-kit.env, so a re-run keeps it; --full switches back.
#   --no-embed         BM25 recall only: no torch, no model download, embedding hook and sweeper stay idle
#   --project=DIR      the project whose .claude/settings.json and CLAUDE.md the opt-ins touch (default:
#                      CLAUDE_PROJECT_DIR, else the current directory)
#   --context-window=  N writes CLAUDE_CODE_AUTO_COMPACT_WINDOW=N into <project>/.claude/settings.json (env);
#                      "auto" (or "no") writes nothing: the hooks use the model's own window. Asked interactively
#                      when the flag is absent; default: auto.
#   --self-compact=    a tmux session name installs self-compact for that session; "no" leaves it off. Asked
#                      interactively when the flag is absent; default: no.
#   --caveman=         "yes" installs the caveman skill (compressed chat replies in EVERY session of EVERY
#                      project - it is a user-level skill); "no" leaves it out. Asked interactively when the
#                      flag is absent; default: yes (1.8.0; no until 1.7.1). An earlier install's copy is never
#                      removed by this script.
#   --desk-repos=      "owner/repo ..." installs the hourly desk ledger for those repos (needs gh); absent = skipped
#   --no-timers        do not install systemd user timers or the macOS launchd agent (print the cron lines instead)
#   --yes-defaults     no prompts at all: every question takes its default (window auto, self-compact no, caveman yes)
#   --idle-compaction= "off" (default, 1.9.3) writes "idleCompaction": false into <project>/.claude/settings.json so the
#                      client does not compact a session that is merely waiting for you (an answer on screen was lost
#                      that way); "keep" writes nothing. A value you set yourself is never overwritten.
#   --thinking-updates= "off" (default, 1.9.3) writes CLAUDE_CODE_THINKING_DISPLAY_UPDATES=0 into the same file's env,
#                      so an answer written between two tool calls is shown, not folded into the thinking view;
#                      "keep" writes nothing. Takes effect in the running session; no restart.
#   --prune-report=    "yes" (default, 1.9.3) schedules scripts/prune_report.py (Monday 06:10, even ISO weeks) with the
#                      other timers; "no" leaves it to be run by hand
#   --permission-mode= "auto" (1.9.5) writes permissions.defaultMode = "auto" into <project>/.claude/settings.json: the
#                      client's own classifier stops a destructive step and asks about nothing else; "bypass" writes
#                      "bypassPermissions"; "keep" (default) writes nothing. A value you set yourself is never overwritten.
#   --word-gate=       "yes" (default in the full profile, 1.9.5) wires the word gate: until the user gives an explicit
#                      order, a tool call that changes something is blocked and the reason says so; "no" leaves it out.
#                      Turkish orders are what was measured; see README "The word gate".
#   A re-run without a flag keeps the earlier install's choice for every option above (1.9.5; until 1.9.4 only the root,
#   the vault, embeddings, the profile and self-compact were kept).
# Env: BRAIN_ROOT (~/brain) . BRAIN_DIR (<root>/vault) . CLAUDE_CONFIG_DIR (~/.claude) .
#      BRAIN_INSTANCE (main).  Idempotent: never overwrites notes, settings or existing skills. A re-run takes its
#      defaults from the existing <config>/brain-kit.env and keeps every line you added to that file.
set -euo pipefail
KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROFILE=""; EMBED=""; PROJECT=""; CTXWIN=""; SELFC=""; CAVE=""; DESK=""; TIMERS=""; YESDEF=0; IDLEC=""; THINK=""; PRUNE=""; PERM=""; WGATE=""
for a in "$@"; do case "$a" in
  --minimal) PROFILE=minimal ;;
  --full) PROFILE=full ;;
  --no-embed) EMBED=0 ;;
  --project=*) PROJECT="${a#*=}" ;;
  --context-window=*) CTXWIN="${a#*=}" ;;
  --self-compact=*) SELFC="${a#*=}" ;;
  --caveman=*) CAVE="${a#*=}" ;;
  --desk-repos=*) DESK="${a#*=}" ;;
  --no-timers) TIMERS=0 ;;
  --yes-defaults) YESDEF=1 ;;
  --idle-compaction=*) IDLEC="${a#*=}" ;;
  --thinking-updates=*) THINK="${a#*=}" ;;
  --prune-report=*) PRUNE="${a#*=}" ;;
  --permission-mode=*) PERM="${a#*=}" ;;
  --word-gate=*) WGATE="${a#*=}" ;;
  -h|--help) sed -n '2,43p' "$0"; exit 0 ;;
  *) echo "unknown flag: $a" >&2; exit 2 ;;
esac; done
say(){ printf '\n== %s\n' "$1"; }
ok(){ printf '   ok  %s\n' "$1"; }
die(){ printf '\nFAILED: %s\n' "$1" >&2; exit 1; }
# The option values are checked further down, after the earlier install's choices are read (1.9.5, B3).
# Windows (docs/WINDOWS.md): Claude Code runs hooks in Git Bash (Git for Windows), so that is the shell this installer
# supports there. A path given in the Windows form (C:\Users\me\brain) is stored in Git Bash's form (/c/Users/me/brain),
# the form $HOME has and the hooks compare against. PYTHONUTF8: the Python steps below read and write settings.json
# and the notes as UTF-8, not in the Windows code page.
WIN=0; case "$(uname -s 2>/dev/null)" in MINGW*|MSYS*|CYGWIN*) WIN=1; export PYTHONUTF8=1 ;; esac
posix(){ if [ "$WIN" = 1 ] && command -v cygpath >/dev/null 2>&1; then case "$1" in [A-Za-z]:[\\/]*) cygpath -u "$1"; return ;; esac; fi; printf '%s' "$1"; }
shown(){ if [ "$WIN" = 1 ] && command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s' "$1"; fi; }   # the form a model's file tools open: C:/Users/me/brain
CLAUDE_DIR="$(posix "${CLAUDE_CONFIG_DIR:-$HOME/.claude}")"
# Upgrade keeps your settings (1.2.0): the values an earlier install wrote to <config>/brain-kit.env are this run's
# defaults. The file is read in a subshell with those variables unset, so its own values come through rather than the
# ones its "${VAR:-...}" form would take from this shell. A flag, an answer or an exported variable still wins.
OWNED="BRAIN_ROOT BRAIN_DIR BRAIN_EMBED BRAIN_INDEX BRAIN_UPDATE_CHECK BRAIN_UPDATE_REMOTE BRAIN_SELF_COMPACT BRAIN_PROFILE BRAIN_PROJECT BRAIN_CAVEMAN BRAIN_IDLE_COMPACTION BRAIN_THINKING_UPDATES BRAIN_PRUNE_REPORT BRAIN_TIMERS BRAIN_PERMISSION_MODE BRAIN_WORD_GATE"
prior_env(){ # $1 = env file -> PREV_<name> for each variable above (empty when the file or the line is missing)
  for v in $OWNED; do eval "PREV_$v=''"; done
  [ -f "$1" ] || return 0
  eval "$(bash -c 'unset '"$OWNED"'; set +eu; . "$1" >/dev/null 2>&1
    for v in '"$OWNED"'; do printf "PREV_%s=%q\n" "$v" "${!v-}"; done' _ "$1" 2>/dev/null)"
}
prior_env "$CLAUDE_DIR/brain-kit.env"; CLAUDE_DIR0="$CLAUDE_DIR"
BRAIN_ROOT="${BRAIN_ROOT:-${PREV_BRAIN_ROOT:-$HOME/brain}}"
PROJECT="${PROJECT:-${CLAUDE_PROJECT_DIR:-${PREV_BRAIN_PROJECT:-$PWD}}}"   # 1.9.5 (B3): a re-run keeps the earlier project
ASK=0; [ -t 0 ] && [ "$YESDEF" = "0" ] && ASK=1
if [ "$ASK" = "1" ]; then
  read -r -p "brain root [$BRAIN_ROOT]: " _a || true; [ -n "${_a:-}" ] && BRAIN_ROOT="$_a"
  read -r -p "agent config dir [$CLAUDE_DIR]: " _b || true; [ -n "${_b:-}" ] && CLAUDE_DIR="$_b"
  read -r -p "project dir (its .claude/settings.json and CLAUDE.md take the opt-ins) [$PROJECT]: " _c || true; [ -n "${_c:-}" ] && PROJECT="$_c"
fi
BRAIN_ROOT="$(posix "$BRAIN_ROOT")"; CLAUDE_DIR="$(posix "$CLAUDE_DIR")"; PROJECT="$(posix "$PROJECT")"
[ "$CLAUDE_DIR" = "$CLAUDE_DIR0" ] || prior_env "$CLAUDE_DIR/brain-kit.env"   # another config dir: its own file decides
# The profile is kept across re-runs (1.2.3): --minimal or --full decides; without either, an exported BRAIN_PROFILE, then
# the earlier install's choice, then full. Until 1.2.2 the choice was not recorded, so the documented upgrade step
# ("run setup.sh again") turned a minimal install into a full one and wired the four full-only entries, two of them Stop
# gates. An install from 1.2.2 or earlier has no BRAIN_PROFILE line; it counts as minimal when the kit's prompt hook is
# wired in settings.json and none of the four full-only entries is.
if [ -z "$PROFILE" ] && [ -z "${BRAIN_PROFILE:-}" ] && [ -z "${PREV_BRAIN_PROFILE:-}" ] && [ -f "$CLAUDE_DIR/settings.json" ] \
   && grep -q "_auto_retrieve\.sh" "$CLAUDE_DIR/settings.json" \
   && ! grep -qE "(postwrite-check|observe-mutations|identical-answer-stop|unsearched-absence-stop|delivery-gate-stop)\.sh" "$CLAUDE_DIR/settings.json"; then
  PREV_BRAIN_PROFILE=minimal
fi
[ -n "$PROFILE" ] || PROFILE="${BRAIN_PROFILE:-${PREV_BRAIN_PROFILE:-full}}"
case "$PROFILE" in full|minimal) ;; *) die "BRAIN_PROFILE takes 'full' or 'minimal' (got '$PROFILE')" ;; esac
PROJECT="${PROJECT%/}"
# 1.9.5 (B3): without a flag, every option keeps the earlier install's choice; a flag, an exported value or an answer wins.
IDLEC="${IDLEC:-${PREV_BRAIN_IDLE_COMPACTION:-off}}"; THINK="${THINK:-${PREV_BRAIN_THINKING_UPDATES:-off}}"
PRUNE="${PRUNE:-${PREV_BRAIN_PRUNE_REPORT:-yes}}"; TIMERS="${TIMERS:-${PREV_BRAIN_TIMERS:-1}}"
PERM="${PERM:-${PREV_BRAIN_PERMISSION_MODE:-keep}}"
# The word gate: on in the full profile unless --word-gate=no (a re-run keeps the answer); off in the minimal profile
# unless --word-gate=yes is given.
if [ -z "$WGATE" ]; then if [ "$PROFILE" = minimal ]; then WGATE=no; else WGATE="${PREV_BRAIN_WORD_GATE:-yes}"; fi; fi
case "$IDLEC" in off|keep) ;; *) die "--idle-compaction takes off or keep (got '$IDLEC')" ;; esac
case "$THINK" in off|keep) ;; *) die "--thinking-updates takes off or keep (got '$THINK')" ;; esac
case "$PRUNE" in yes|no) ;; *) die "--prune-report takes yes or no (got '$PRUNE')" ;; esac
case "$PERM" in auto|bypass|keep) ;; *) die "--permission-mode takes auto, bypass or keep (got '$PERM')" ;; esac
case "$WGATE" in yes|no) ;; *) die "--word-gate takes yes or no (got '$WGATE')" ;; esac
# 1.9.5 (B2): the checkout itself is not a project. Quick start runs ./setup.sh inside the clone, where PROJECT defaulted
# to $PWD, so the project writes (context window, client settings, self-compact) landed in the clone's own .claude/.
PROJ_IS_KIT=0; [ "$(cd "$PROJECT" 2>/dev/null && pwd -P)" = "$(cd "$KIT" && pwd -P)" ] && PROJ_IS_KIT=1
# The context-window opt-in (23 Sep 2026; 1.2.0: the suggestion is "auto"). "auto" writes nothing: the hooks use the
# model's own window (200k, or 1M for a "[1m]" model), and context-inject.sh clips a configured window to it. A number
# narrows the window through CLAUDE_CODE_AUTO_COMPACT_WINDOW in the project's .claude/settings.json; the hooks' warning
# (50%) and hard (65%) lines are fractions of it. 1.1.x suggested 500000 - more than a 200k model's whole window, where
# the 50% and 65% lines could then never fire.
if [ -z "$CTXWIN" ]; then
  CTXWIN=auto
  if [ "$ASK" = "1" ]; then
    read -r -p "Context window for the warnings and auto-compact: 'auto' uses the model's own window, a number of tokens narrows it (written to the project's .claude/settings.json) [auto]: " _d || true
    CTXWIN="${_d:-auto}"
  fi
fi
case "$CTXWIN" in auto|AUTO|no|NO|n|N|"") CTXWIN=auto ;; *[!0-9]*) die "--context-window takes a number of tokens or 'auto' (got '$CTXWIN')" ;; esac
if [ -z "$SELFC" ]; then
  SELFC=no
  if [ "$ASK" = "1" ]; then
    read -r -p "Install self-compact (requires tmux; the agent compacts itself at the hard threshold)? [y/N] " _f || true
    case "${_f:-}" in y|Y|yes|YES)
      command -v tmux >/dev/null 2>&1 || echo "   (tmux is not on PATH here; the script needs it at run time)"
      _cur=""; [ -n "${TMUX:-}" ] && _cur=$(tmux display-message -p '#S' 2>/dev/null || true)
      read -r -p "tmux session name${_cur:+ [$_cur]}: " _g || true
      SELFC="${_g:-$_cur}"; [ -n "$SELFC" ] || { echo "   no session name given - self-compact not installed"; SELFC=no; } ;;
    esac
  fi
fi
if [ "$WIN" = 1 ] && [ "$SELFC" != "no" ] && [ -n "$SELFC" ]; then
  echo "   self-compact needs tmux, which Git Bash on Windows does not have - not installed"; SELFC=no
fi
case "$SELFC" in no|NO|n|N|"") SELFC=no ;; *[!A-Za-z0-9_.:-]*) die "--self-compact takes a tmux session name or 'no' (got '$SELFC')" ;; esac
[ "$PROJ_IS_KIT" = 1 ] && [ "$SELFC" != no ] && { echo "   self-compact not installed: the project is this checkout (step 8 says how)"; SELFC=no; }
# caveman: asked, default yes (1.8.0, issue #29). 1.2.0 to 1.7.1 defaulted to no, and until 1.1.1 it was copied into
# <config>/skills on every install without a word in any document. It is a style choice the person installing makes,
# in the question or with --caveman=no; the default is yes because compressed replies are the largest saving on a
# token budget (about 65-75% fewer output tokens) and the skill touches no memory feature.
if [ -z "$CAVE" ]; then
  CAVE="${PREV_BRAIN_CAVEMAN:-yes}"   # 1.9.5 (B3): a re-run keeps the earlier answer
  if [ "$ASK" = "1" ]; then
    _yn="[Y/n]"; [ "$CAVE" = "no" ] && _yn="[y/N]"
    read -r -p "Install the caveman skill? The agent then answers in compressed prose (about 65-75% fewer output tokens) in every session of every project - it is a user-level skill. $_yn " _k || true
    case "${_k:-}" in n|N|no|NO) CAVE=no ;; y|Y|yes|YES) CAVE=yes ;; esac
  fi
fi
case "$CAVE" in yes|YES|y|Y) CAVE=yes ;; no|NO|n|N|"") CAVE=no ;; *) die "--caveman takes 'yes' or 'no' (got '$CAVE')" ;; esac
if [ -z "$DESK" ] && [ "$ASK" = "1" ] && command -v gh >/dev/null 2>&1; then
  read -r -p "Desk ledger: GitHub repos to export hourly into the vault (owner/repo, space separated; empty = skip): " _h || true
  DESK="${_h:-}"
fi
# Embeddings: --no-embed decides; without it, an exported BRAIN_EMBED, then the earlier install's choice, then on.
# (A re-run without the flag no longer turns a BM25-only install into a 13 GB one; BRAIN_EMBED=1 ./setup.sh does.)
[ -n "$EMBED" ] || EMBED="${BRAIN_EMBED:-${PREV_BRAIN_EMBED:-1}}"
[ "$EMBED" = "0" ] || EMBED=1
_pd="${PREV_BRAIN_DIR:-}"; [ "$_pd" = "${PREV_BRAIN_ROOT:-}/vault" ] && _pd=""   # the old default follows a new root
VAULT="$(posix "${BRAIN_DIR:-${_pd:-$BRAIN_ROOT/vault}}")"; HOOKS="$BRAIN_ROOT/hooks"
SETTINGS="$CLAUDE_DIR/settings.json"; INST="${BRAIN_INSTANCE:-main}"
say "brain-kit installer (profile=$PROFILE, embeddings=$EMBED)"
echo "   root=$BRAIN_ROOT   vault=$VAULT   config=$CLAUDE_DIR   instance=$INST"
echo "   project=$PROJECT   context-window=$CTXWIN   self-compact=$SELFC   caveman=$CAVE   permission-mode=$PERM   word-gate=$WGATE   desk-ledger=${DESK:-skipped}"
[ "$PROJ_IS_KIT" = 1 ] && echo "   the project is this checkout: the project writes are skipped (run from your project, or pass --project=DIR)"
[ -n "${PREV_BRAIN_ROOT:-}" ] && echo "   defaults taken from the existing $CLAUDE_DIR/brain-kit.env (your own lines in it are kept)"
PYBIN=""
# A name that is on PATH but does not run is skipped, not fatal: on Windows `python3` and `python` can be the
# Microsoft Store placeholders, which exit non-zero - under `set -e` that ended the installer with no message
# (exit code 49, measured on a clean Windows 11). `python` is in the list for Windows: python.org and winget
# install python.exe and no python3.exe.
for c in python3.13 python3.12 python3.11 python3.10 python3 python; do
  command -v "$c" >/dev/null 2>&1 || continue
  m=$("$c" -c 'import sys;print(sys.version_info[1] if sys.version_info[0]==3 else 0)' 2>/dev/null | tr -d '\r') || m=0
  if [ "${m:-0}" -ge 10 ] 2>/dev/null; then PYBIN="$c"; break; fi
done
if [ -z "$PYBIN" ]; then
  if [ "$WIN" = 1 ]; then
    die "Python >= 3.10 not found. Windows: winget install -e --id Python.Python.3.12  (or the installer from https://www.python.org/downloads/windows/ with 'Add python.exe to PATH' ticked), then open a NEW Git Bash window and run ./setup.sh again. The python and python3 names that open the Microsoft Store are placeholders, not Python. Steps: docs/WINDOWS.md"
  elif [ "$(uname -s 2>/dev/null)" = "Darwin" ]; then
    die "Python >= 3.10 not found. macOS ships 3.9, which is too old: install a current Python from https://www.python.org/downloads/macos/ (the .pkg puts python3.12 on PATH), or with Homebrew if you use it: brew install python@3.12"
  else
    die "Python >= 3.10 not found. Debian/Ubuntu: sudo apt install python3 python3-venv; other distributions: the python3 (3.10 or newer) package of your package manager"
  fi
fi
if ! command -v jq >/dev/null 2>&1; then
  if [ "$WIN" = 1 ]; then
    die "jq not found - the write hooks need it. Windows: winget install -e --id jqlang.jq  then open a NEW Git Bash window and run ./setup.sh again. Steps: docs/WINDOWS.md"
  elif [ "$(uname -s 2>/dev/null)" = "Darwin" ]; then
    die "jq not found - the write hooks need it. Homebrew: brew install jq; without Homebrew: the macOS binary from https://jqlang.github.io/jq/download/"
  else
    die "jq not found - the write hooks need it. Debian/Ubuntu: sudo apt install jq"
  fi
fi
[ -d "$KIT/scripts" ] && [ -d "$KIT/hooks" ] || die "incomplete checkout: scripts/ or hooks/ missing"
say "(1/8) directories"
mkdir -p "$VAULT"/{decision,knowledge,memory,moc,focus,_drafts,.index} \
         "$BRAIN_ROOT/scripts" "$BRAIN_ROOT/patterns" "$HOOKS" "$CLAUDE_DIR/skills"
say "(2/8) python environment"
# The venv's interpreter: bin/python on macOS and Linux, Scripts/python.exe on Windows (there is no .venv/bin there).
VPY="$BRAIN_ROOT/.venv/bin/python"; [ "$WIN" = 1 ] && VPY="$BRAIN_ROOT/.venv/Scripts/python.exe"
[ -x "$VPY" ] || "$PYBIN" -m venv "$BRAIN_ROOT/.venv" || die "venv failed"
[ -x "$VPY" ] || die "venv created but $VPY is missing"
if [ "$EMBED" = "1" ]; then
  echo "   installing embedding deps (first run downloads torch - minutes)..."
  "$VPY" -m pip install --quiet -r "$KIT/requirements.txt" || die "pip install failed"
  # Windows: torch needs the Microsoft Visual C++ runtime and a fresh Windows does not have it; without this test the
  # install ran for five minutes and then failed at the index build with "WinError 126 ... c10.dll".
  if [ "$WIN" = 1 ] && ! "$VPY" -c "import torch" >/dev/null 2>&1; then
    die "torch is installed but does not load. On Windows it needs the Microsoft Visual C++ runtime: winget install -e --id Microsoft.VCRedist.2015+.x64  then run ./setup.sh again (nothing is downloaded twice). Steps: docs/WINDOWS.md"
  fi
  ok "embedding deps installed"
else
  ok "skipped (--no-embed) - BM25 recall is stdlib-only and needs nothing"
fi
say "(3/8) scripts, hooks, environment file"
cp -f "$KIT"/scripts/*.py "$BRAIN_ROOT/scripts/"
mkdir -p "$BRAIN_ROOT/scripts/word_gate"; cp -f "$KIT"/scripts/word_gate/*.py "$BRAIN_ROOT/scripts/word_gate/"   # 1.9.5
cp -f "$KIT"/scripts/*.sh "$BRAIN_ROOT/scripts/" 2>/dev/null || true
cp -f "$KIT/scripts/brain-search" "$BRAIN_ROOT/scripts/brain-search"
chmod +x "$BRAIN_ROOT"/scripts/*.sh "$BRAIN_ROOT/scripts/brain-search" 2>/dev/null || true
cp -f "$KIT"/patterns/*.txt "$BRAIN_ROOT/patterns/" 2>/dev/null || true
mkdir -p "$BRAIN_ROOT/docs"; cp -f "$KIT"/docs/*.md "$BRAIN_ROOT/docs/"   # the hooks point at <root>/docs (1.2.0)
[ -f "$KIT/VERSION" ] && cp -f "$KIT/VERSION" "$BRAIN_ROOT/VERSION"   # what the update check compares against
ORIGIN=$(git -C "$KIT" remote get-url origin 2>/dev/null || true)     # tags are read from where you cloned
# An ssh clone would make the daily check an authenticated call - the host learns which account asks.
# The https form of the same address reads a public repo's tags with no key and no identity.
ORIGIN=$(printf '%s' "$ORIGIN" | sed -E 's#^(ssh://)?git@([^:/]+)[:/](.+)$#https://\2/\3#; s#\.git$##')
# Every hook sources the file written below, so the address goes in only when it is plain address
# characters. Anything else is left out and the check falls back to the upstream repository. A shell
# pattern looks at the whole value; grep would pass a value of several lines if one line is clean.
case "$ORIGIN" in *[!A-Za-z0-9._:/@+~-]*) ORIGIN="" ;; esac
cp -f "$KIT"/hooks/*.sh "$HOOKS/"; chmod +x "$HOOKS"/*.sh
if [ "$WIN" = 1 ]; then
  # What hooks/_platform.sh puts on the hooks' PATH (the reasons are in that file):
  #   <root>/.venv/Scripts/python3.exe  the venv's own launcher under the name the hooks call
  #   sitecustomize.py in the venv      Python ends its output lines with LF, not CR LF
  #   <root>/winbin/jq                  the real jq with --binary, for the same reason
  #   <root>/winbin/bash.path           where Git Bash is, for the scheduled sweeper (step 7)
  [ -f "$BRAIN_ROOT/.venv/Scripts/python3.exe" ] || cp -f "$VPY" "$BRAIN_ROOT/.venv/Scripts/python3.exe"
  SITE="$(posix "$("$VPY" -c 'import sysconfig;print(sysconfig.get_paths()["purelib"])' | tr -d '\r')")"
  if [ ! -f "$SITE/sitecustomize.py" ] || grep -q "brain-kit" "$SITE/sitecustomize.py"; then
    cat > "$SITE/sitecustomize.py" <<'SITEPY'
# brain-kit (Windows), written by setup.sh. The hooks read this interpreter's output in Git Bash and compare it as
# text; with the Windows default every line ends in CR LF and no comparison matches. Output lines end in LF instead.
import sys
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(newline="\n")
    except Exception:
        pass
SITEPY
  fi
  mkdir -p "$BRAIN_ROOT/winbin"
  cat > "$BRAIN_ROOT/winbin/jq" <<'JQSH'
#!/bin/sh
# brain-kit (Windows), written by setup.sh. A native jq.exe ends its lines with CR LF unless told --binary, and the
# hooks compare its output as text. hooks/_platform.sh puts this folder first on the hooks' PATH; this wrapper takes
# the folder off PATH again and calls the real jq with the flag.
d=${0%/*}; P=":$PATH:"
while :; do case "$P" in *":$d:"*) P="${P%%":$d:"*}:${P#*":$d:"}" ;; *) break ;; esac; done
PATH="${P#:}"; PATH="${PATH%:}"; export PATH
exec jq --binary "$@"
JQSH
  chmod +x "$BRAIN_ROOT/winbin/jq"
  cygpath -w "$(command -v bash)" > "$BRAIN_ROOT/winbin/bash.path"
  ok "Windows layer: python3.exe in the venv, LF line ends for Python and jq ($BRAIN_ROOT/winbin)"
fi
# self-compact: "no" now keeps an earlier opt-in (not installing is not uninstalling); a fresh install stays off.
SC_ON=0; [ "$SELFC" != "no" ] && SC_ON=1; [ "$SELFC" = "no" ] && [ "${PREV_BRAIN_SELF_COMPACT:-0}" = "1" ] && SC_ON=1
# The env file is merged, not rewritten (1.2.0). The lines of the variables this script owns are replaced in place,
# or appended when missing; every other line - your own settings, comments - stays as it was, and the earlier file
# is kept as brain-kit.env.bak.<epoch>. 1.1.x wrote the file from scratch on every run, so the upgrade step ("run
# setup.sh again") reset BRAIN_DIR to the default and dropped the lines added by hand. A second assignment of an
# owned variable further down is dropped: its value is already in the first one.
ENVF="$CLAUDE_DIR/brain-kit.env"
# Each value lands inside "${NAME:-...}" in a file every hook sources: backslash, double quote, dollar and backtick are
# escaped; a single quote becomes $(printf '\047') (issue #25, 1.9.2) - bash pairs single quotes inside that word, so a
# path like /Users/me/John's Vault left the file unreadable past that line and every setting below it empty, and no
# other spelling of the quote reads the same under bash 3.2, bash 5 and dash (measured; the two escapes tried first
# either broke the parse or kept a backslash in the path).
q(){ printf '%s' "$1" | sed "s/[\\\\\"\$\`]/\\\\&/g; s/'/\$(printf '\\\\047')/g"; }
NEWL=$(printf '%s="${%s:-%s}"\n' \
  BRAIN_ROOT BRAIN_ROOT "$(q "$BRAIN_ROOT")" \
  BRAIN_DIR BRAIN_DIR "$(q "$VAULT")" \
  BRAIN_EMBED BRAIN_EMBED "$EMBED" \
  BRAIN_INDEX BRAIN_INDEX "$(q "${PREV_BRAIN_INDEX:-sqlite}")" \
  BRAIN_UPDATE_CHECK BRAIN_UPDATE_CHECK "$(q "${PREV_BRAIN_UPDATE_CHECK:-1}")" \
  BRAIN_UPDATE_REMOTE BRAIN_UPDATE_REMOTE "$(q "${PREV_BRAIN_UPDATE_REMOTE:-$ORIGIN}")" \
  BRAIN_SELF_COMPACT BRAIN_SELF_COMPACT "$SC_ON" \
  BRAIN_PROFILE BRAIN_PROFILE "$PROFILE" \
  BRAIN_PROJECT BRAIN_PROJECT "$(q "$([ "$PROJ_IS_KIT" = 1 ] && printf '%s' "${PREV_BRAIN_PROJECT:-}" || printf '%s' "$PROJECT")")" \
  BRAIN_CAVEMAN BRAIN_CAVEMAN "$CAVE" \
  BRAIN_IDLE_COMPACTION BRAIN_IDLE_COMPACTION "$IDLEC" \
  BRAIN_THINKING_UPDATES BRAIN_THINKING_UPDATES "$THINK" \
  BRAIN_PRUNE_REPORT BRAIN_PRUNE_REPORT "$PRUNE" \
  BRAIN_TIMERS BRAIN_TIMERS "$TIMERS" \
  BRAIN_PERMISSION_MODE BRAIN_PERMISSION_MODE "$PERM" \
  BRAIN_WORD_GATE BRAIN_WORD_GATE "$WGATE")
SRC=/dev/null
[ -f "$ENVF" ] && { cp -p "$ENVF" "$ENVF.bak.$(date +%s)"; SRC="$ENVF"; }
{ [ "$SRC" = /dev/null ] && echo "# written by brain-kit setup.sh - every hook sources this. A variable exported before a hook or script starts wins over every line of this file, whatever its form (1.9.2, issue #24); lines you add are kept on re-runs."
  awk 'NR == FNR { n = $0; sub(/=.*/, "", n); line[n] = $0; order[++k] = n; next }
    { s = $0; sub(/^[ \t]*/, "", s); sub(/^export[ \t]+/, "", s); n = s
      if (sub(/=.*/, "", n) && (n in line)) { if (!(n in done)) { print line[n]; done[n] = 1 }; next }
      print }
    END { for (i = 1; i <= k; i++) if (!(order[i] in done)) print line[order[i]] }' <(printf '%s\n' "$NEWL") "$SRC"
} > "$ENVF.new" && mv -f "$ENVF.new" "$ENVF"
ok "$BRAIN_ROOT/scripts, $HOOKS, $BRAIN_ROOT/patterns, $BRAIN_ROOT/docs, $ENVF (merged; your own lines kept)"
say "(4/8) hook wiring in $SETTINGS"
[ -f "$SETTINGS" ] || echo '{}' > "$SETTINGS"
cp -f "$SETTINGS" "$SETTINGS.bak.$(date +%s)"
W=("UserPromptSubmit::::session-instance-bind.sh"   # first: every later hook reads the identity it binds
   "UserPromptSubmit::::_focus_inject.sh" "UserPromptSubmit::::_auto_retrieve.sh"
   "UserPromptSubmit::::time-inject.sh" "UserPromptSubmit::::due-inject.sh"
   "UserPromptSubmit::::context-inject.sh" "UserPromptSubmit::::salience-inject.sh"
   "PreToolUse::Write|Edit::decision-recall.sh"     # issue #11: recall when a decision record is written
   "PreToolUse::Write|Edit|MultiEdit|NotebookEdit::vault-write-guard.sh"   # issue #14: private mode's write side, silent without its flag file; #16 (1.9.2): the four file tools
   "PostToolUse::Write|Edit::salience-postwrite.sh"
   "PostToolUse::Write|Edit::brain-embed-after-write.sh"
   "PostToolUse::Read|Bash::recall-usage-count.sh"  # ranking input: notes the model opened (Read, or cat/sed/head/tail in Bash since 1.9.1), not ones it was shown
   "PreCompact::::precompact-snapshot.sh"
   "SessionStart::startup|resume|compact|clear::session-instance-bind.sh"
   "SessionStart::compact::sessionstart-compact-pointer.sh"
   "SessionStart::startup|resume::update-notice.sh")
[ "$PROFILE" = "full" ] && W+=("PostToolUse::Write|Edit::postwrite-check.sh"
                               "PostToolUse::*::observe-mutations.sh"   # 1.9.5: every tool, reads included (was Bash|Write|Edit|MultiEdit); the merge below moves the old entry
                               "Stop::::identical-answer-stop.sh"
                               "Stop::::unsearched-absence-stop.sh"    # "no record of X" without a search for X
                               "Stop::::delivery-gate-stop.sh")        # 1.9.2: an answer that ends on "not tested" or "let me know if"
[ "$WGATE" = "yes" ] && W+=("UserPromptSubmit::::word-gate-prompt.sh"   # 1.9.5: the session's mode from the user's words
                            "PreToolUse::::word-gate-tool.sh")          # 1.9.5: a changing tool is denied while the mode is locked
"$PYBIN" - "$SETTINGS" "$HOOKS" "${W[@]}" <<'PY' || die "settings merge failed (restore the .bak)"
import json, sys, pathlib
p = pathlib.Path(sys.argv[1]); hd = sys.argv[2]
cfg = json.loads(p.read_text() or "{}"); hooks = cfg.setdefault("hooks", {})
for spec in sys.argv[3:]:
    ev, mt, sc = spec.split("::"); cmd = "bash '%s/%s'" % (hd, sc)
    arr = hooks.setdefault(ev, [])
    cur = next((g for g in arr if any(h.get("command") == cmd for h in g.get("hooks", []))), None)
    if cur is not None and cur.get("matcher", "") == mt:
        continue                                   # already wired - idempotent re-run
    if cur is not None:                            # wired under an older release's matcher: move it (1.9.1, recall-usage-count on Read|Bash)
        cur["hooks"] = [h for h in cur["hooks"] if h.get("command") != cmd]
        if not cur["hooks"]:
            arr.remove(cur)
    grp = next((g for g in arr if g.get("matcher", "") == mt), None)
    if grp is None:
        grp = {"matcher": mt, "hooks": []} if mt else {"hooks": []}; arr.append(grp)
    grp["hooks"].append({"type": "command", "command": cmd})
p.write_text(json.dumps(cfg, indent=2))
print("   ok  %d hook entries total (yours were kept)" % sum(len(g.get("hooks", [])) for e in hooks.values() for g in e))
PY
say "(5/8) skills"
for sk in caveman five-gates brain-consolidate; do
  [ "$PROFILE" = "minimal" ] && [ "$sk" = "brain-consolidate" ] && continue
  if [ "$sk" = "caveman" ] && [ "$CAVE" != "yes" ]; then
    # Not installing is not uninstalling: a copy from an earlier release stays, and the line says how to drop it.
    if [ -e "$CLAUDE_DIR/skills/caveman" ]; then
      ok "caveman not chosen, but $CLAUDE_DIR/skills/caveman is there from an earlier install - left alone; delete that folder to turn it off"
    else ok "caveman not installed (opt-in: --caveman=yes)"; fi
    continue
  fi
  if [ -e "$CLAUDE_DIR/skills/$sk" ]; then ok "$sk already installed - left alone"
  else cp -R "$KIT/skills/$sk" "$CLAUDE_DIR/skills/$sk"; ok "$sk installed"; fi
done
say "(6/8) vault seed and operating rules"
ID_FILE="$VAULT/.brain-instance"                   # instance name, read by focus + compact hooks
[ -f "$ID_FILE" ] || printf '%s\n' "$INST" > "$ID_FILE"
[ -f "$VAULT/focus/_FOCUS_$INST.txt" ] || cp "$KIT/vault-seed/focus/_FOCUS_main.txt" "$VAULT/focus/_FOCUS_$INST.txt"
cp -n "$KIT"/vault-seed/decision/*.md "$VAULT/decision/" 2>/dev/null || true
cp -n "$KIT"/vault-seed/knowledge/*.md "$VAULT/knowledge/" 2>/dev/null || true   # beliefs.md, verdict-ledger.md (1.8.0); never overwritten
CM="$CLAUDE_DIR/CLAUDE.md"
if grep -q "brain-kit-operating-rules" "$CM" 2>/dev/null; then ok "CLAUDE.md block already there"
else sed "s|<vault>|$(shown "$VAULT")|g" "$KIT/docs/CLAUDE_BLOCK.md" >> "$CM"; ok "operating rules appended to $CM"; fi
say "(7/8) background timers (index sweeper, desk ledger, pruning report)"
# The write hook only chunks a note (about 1 s); the vectors come from scripts/brain_index_sweep.sh, run by the
# hook and by this 2-minute timer. On macOS a launchd agent does the same (1.2.0; until then macOS got only the
# cron line, and without it new notes got no vectors). Without either (a container) the cron line does it.
SYSD=0; LAUNCHD=0
if [ "$TIMERS" = "1" ] && command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; then SYSD=1; fi
if [ "$TIMERS" = "1" ] && [ "$SYSD" = "0" ] && [ "$(uname -s)" = "Darwin" ] && command -v launchctl >/dev/null 2>&1; then LAUNCHD=1; fi
WINTASK=0; if [ "$TIMERS" = "1" ] && [ "$WIN" = 1 ] && command -v schtasks >/dev/null 2>&1; then WINTASK=1; fi
install_task(){ # Windows: a Task Scheduler entry that runs the sweeper every 2 minutes. pythonw.exe starts it, so no
  # console window opens; scripts/brain_sweep_task.py then runs the same brain_index_sweep.sh in Git Bash.
  local TN="brain-kit index sweep" PW SW
  PW=$(cygpath -w "$BRAIN_ROOT/.venv/Scripts/pythonw.exe"); SW=$(cygpath -w "$BRAIN_ROOT/scripts/brain_sweep_task.py")
  if MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*' schtasks /Create /F /SC MINUTE /MO 2 /TN "$TN" /TR "\"$PW\" \"$SW\"" >/dev/null 2>&1; then
    ok "scheduled task \"$TN\" created (every 2 min; remove with: schtasks /Delete /TN \"$TN\" /F)"
  else
    echo "   could not create the scheduled task \"$TN\". The write hook still starts the sweeper after each note the agent"
    echo "   writes; notes written outside the agent get their vectors when you run: bash \"$BRAIN_ROOT/scripts/brain_index_sweep.sh\""
  fi
}
install_agent(){ # macOS: a per-user launchd agent that runs the sweeper every 120 s, the systemd timer's job on Linux
  local LA="$HOME/Library/LaunchAgents" L="local.brain-kit.index-sweep" SWP
  SWP=$(printf '%s' "$BRAIN_ROOT/scripts/brain_index_sweep.sh" | sed 's/&/\&amp;/g; s/</\&lt;/g; s/>/\&gt;/g')
  mkdir -p "$LA"
  cat > "$LA/$L.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$L</string>
  <key>ProgramArguments</key><array><string>/bin/bash</string><string>$SWP</string></array>
  <key>StartInterval</key><integer>120</integer>
  <key>RunAtLoad</key><true/>
  <key>Nice</key><integer>10</integer>
</dict>
</plist>
PLIST
  launchctl bootout "gui/$(id -u)/$L" >/dev/null 2>&1 || launchctl unload "$LA/$L.plist" >/dev/null 2>&1 || true
  if launchctl bootstrap "gui/$(id -u)" "$LA/$L.plist" >/dev/null 2>&1 || launchctl load -w "$LA/$L.plist" >/dev/null 2>&1; then
    ok "launchd agent $L loaded ($LA/$L.plist, every 2 min)"
  else echo "   could not load $LA/$L.plist - try: launchctl bootstrap gui/\$(id -u) \"$LA/$L.plist\""; fi
}
UD="$HOME/.config/systemd/user"
install_unit(){ # $1 = unit base name
  mkdir -p "$UD"
  sed "s#%h/brain#$BRAIN_ROOT#g" "$KIT/scripts/systemd/$1.service" > "$UD/$1.service"
  cp -f "$KIT/scripts/systemd/$1.timer" "$UD/$1.timer"
  systemctl --user daemon-reload && systemctl --user enable --now "$1.timer" >/dev/null 2>&1 && ok "$1.timer enabled" || echo "   could not enable $1.timer - see: systemctl --user status $1.timer"
}
if [ "$EMBED" = "1" ]; then
  if [ "$SYSD" = "1" ]; then install_unit brain-index-sweep
  elif [ "$LAUNCHD" = "1" ]; then install_agent
  elif [ "$WINTASK" = "1" ]; then install_task
  elif [ "$WIN" = 1 ]; then echo "   no scheduled task (--no-timers): the write hook starts the sweeper after each note the agent writes"
  else echo "   no systemd --user or launchd agent here: add this cron line for the vector sweeper:"
       echo "     */2 * * * * bash \"$BRAIN_ROOT/scripts/brain_index_sweep.sh\""; fi
else ok "sweeper skipped (--no-embed: nothing to embed)"; fi
# The pruning report (1.9.3): scripts/prune_report.py writes one page of counts every second Monday (even ISO weeks) into
# <vault>/_drafts and deletes nothing; a systemd user timer where there is one, a cron line otherwise. By hand, any day:
# python3 scripts/prune_report.py --force
if [ "$PRUNE" = "yes" ]; then
  if [ "$SYSD" = "1" ]; then install_unit brain-prune-report
  elif [ "$TIMERS" = "1" ]; then echo "   no systemd --user here: add this cron line for the pruning report (or run it by hand with --force):"
       echo "     10 6 * * 1 python3 \"$BRAIN_ROOT/scripts/prune_report.py\""
  else ok "pruning report not scheduled (--no-timers); by hand: python3 \"$BRAIN_ROOT/scripts/prune_report.py\" --force"; fi
else ok "pruning report not scheduled (--prune-report=no); by hand: python3 \"$BRAIN_ROOT/scripts/prune_report.py\" --force"; fi
if [ -n "$DESK" ]; then
  if command -v gh >/dev/null 2>&1; then
    printf '%s\n' "# brain-kit desk ledger: one owner/repo per line (scripts/desk_ledger.py)" > "$BRAIN_ROOT/desk-ledger.repos"
    for r in $DESK; do printf '%s\n' "$r" >> "$BRAIN_ROOT/desk-ledger.repos"; done
    ok "repos written to $BRAIN_ROOT/desk-ledger.repos"
    if [ "$SYSD" = "1" ]; then install_unit brain-desk-ledger
    else echo "   no systemd --user here: add this cron line for the hourly ledger:"
         echo "     7 * * * * python3 \"$BRAIN_ROOT/scripts/desk_ledger.py\""; fi
    echo "   first run by hand: python3 \"$BRAIN_ROOT/scripts/desk_ledger.py\""
  else echo "   desk ledger skipped: gh is not on PATH"; fi
else ok "desk ledger skipped (no repos given)"; fi
say "(8/8) opt-ins: context window, self-compact, Claude Code settings"
PS="$PROJECT/.claude/settings.json"
if [ "$PROJ_IS_KIT" = 1 ]; then
  echo "   the project is the brain-kit checkout itself ($PROJECT): nothing is written into it. Run ./setup.sh from your"
  echo "   project directory, or with --project=DIR, to set the context window, the client settings and self-compact there (1.9.5)."
  CTXWIN=auto; IDLEC=keep; THINK=keep; PERM=keep
else mkdir -p "$PROJECT/.claude"; fi
if [ "$CTXWIN" != "auto" ]; then
  "$PYBIN" "$KIT/scripts/claude_settings.py" "$PS" env CLAUDE_CODE_AUTO_COMPACT_WINDOW "$CTXWIN" --force >/dev/null || die "could not write $PS"
  ok "CLAUDE_CODE_AUTO_COMPACT_WINDOW=$CTXWIN written to $PS"
else ok "context window: auto (nothing written; the hooks use the model's own window)"; fi
# Two settings the author's install runs with (1.9.3; measured on 7 Dec 2026, README "Recommended Claude Code settings").
# A key you set yourself is left as it is: scripts/claude_settings.py writes only an absent key and says what it found.
if [ "$IDLEC" = "off" ]; then
  R=$("$PYBIN" "$KIT/scripts/claude_settings.py" "$PS" key idleCompaction false 2>&1) && ok "$R (the client does not compact a session that is only waiting; --idle-compaction=keep writes nothing)" || echo "   $R"
else ok "idleCompaction left alone (--idle-compaction=keep)"; fi
if [ "$THINK" = "off" ]; then
  R=$("$PYBIN" "$KIT/scripts/claude_settings.py" "$PS" env CLAUDE_CODE_THINKING_DISPLAY_UPDATES 0 2>&1) && ok "$R (an answer written between tool calls stays on screen; takes effect in the running session; --thinking-updates=keep writes nothing)" || echo "   $R"
else ok "thinking-display updates left alone (--thinking-updates=keep)"; fi
# Permission mode (1.9.5): the author's instances run the client's auto mode, measured 15-19 Dec 2026 on the author's own
# install: one refusal by the client's classifier (a subagent whose command carried a force push, a correct stop), one side
# effect (an interrupted desk message, fixed), no permission prompt. "keep" writes nothing; an existing value stays.
case "$PERM" in
  auto|bypass)
    _pv=auto; [ "$PERM" = bypass ] && _pv=bypassPermissions
    R=$("$PYBIN" "$KIT/scripts/claude_settings.py" "$PS" path permissions.defaultMode "\"$_pv\"" 2>&1) && ok "$R (the launch flag claude --permission-mode $_pv does the same for one session)" || echo "   $R" ;;
  *) ok "permission mode left alone (--permission-mode=keep)" ;;
esac
SC="$BRAIN_ROOT/scripts/self-compact.sh"
if [ "$SELFC" != "no" ]; then
  chmod +x "$SC"
  mkdir -p "$PROJECT/.claude"; printf '%s\n' "$SELFC" > "$PROJECT/.claude/self-compact-session"
  PCM="$PROJECT/CLAUDE.md"
  if grep -q "brain-kit-self-compact" "$PCM" 2>/dev/null; then ok "self-compact block already in $PCM"
  else sed "s|<vault>|$VAULT|g; s|<brain-root>|$BRAIN_ROOT|g" "$KIT/docs/SELF_COMPACT_BLOCK.md" >> "$PCM"; ok "self-compact block appended to $PCM"; fi
  ok "self-compact on: tmux session '$SELFC' (log: $CLAUDE_DIR/brain-kit-state/self-compact.log)"
elif [ "$SC_ON" = "1" ]; then chmod +x "$SC"; ok "self-compact kept from the earlier install"
else chmod -x "$SC" 2>/dev/null || true; ok "self-compact not installed (the script stays in place without its executable bit)"; fi
say "building the index"
# After the seed, not before it: an index built earlier would miss the example decision record
# and the belief-ledger template this step just copied in.
if [ "$EMBED" = "1" ]; then
  BRAIN_ROOT="$BRAIN_ROOT" BRAIN_DIR="$VAULT" "$VPY" "$BRAIN_ROOT/scripts/brain_index.py" build --embed \
    && ok "brain.db built (BM25 + BGE-M3)" || die "index build failed"
else
  BRAIN_ROOT="$BRAIN_ROOT" BRAIN_DIR="$VAULT" "$VPY" "$BRAIN_ROOT/scripts/brain_index.py" build \
    && ok "brain.db built (BM25 only - no torch needed)" || die "index build failed"
fi
say "done - restart your agent session so the hooks load, then read README.md"
echo "   smoke test: BRAIN_ROOT=\"$BRAIN_ROOT\" BRAIN_INDEX=sqlite \"$VPY\" \"$BRAIN_ROOT/scripts/brain_bm25.py\" \"example decision\" 3"
echo "   manual recall: \"$BRAIN_ROOT/scripts/brain-search\" \"example decision\""
echo "   index stats: BRAIN_ROOT=\"$BRAIN_ROOT\" BRAIN_DIR=\"$VAULT\" \"$VPY\" \"$BRAIN_ROOT/scripts/brain_index.py\" stats"
echo "   re-embed after --no-embed: BRAIN_ROOT=\"$BRAIN_ROOT\" BRAIN_DIR=\"$VAULT\" \"$VPY\" \"$BRAIN_ROOT/scripts/brain_index.py\" build --embed"
