#!/bin/sh
# _env.sh - sourced by every hook in place of `set -a; . brain-kit.env; set +a` (1.9.2, issue #24).
#
# The README's rule is "a value exported before the hook starts wins over the file". Until 1.9.1 that held only for
# the lines setup.sh writes, NAME="${NAME:-value}". A plain line a user or a model adds, NAME=value or
# export NAME="value", is an assignment, so sourcing it replaced whatever the session had exported: a stale plain
# BRAIN_DIR line outlived the install it was written for and sent every hook to a directory that no longer existed,
# silently (measured on a fork, 11 November 2026). This file remembers the BRAIN_* variables that are exported when
# it runs, sources the file with `set -a` as before, and puts those values back. Nothing else changes: lines the
# environment does not set still fill in, the file is read once per hook, no process is started for the save and
# the restore. A file that bash cannot read to the end (issue #25's apostrophe case) gets one line on stderr naming
# it, where until now the hook carried on with the half-read values and said nothing.
#
# POSIX sh: vault-write-guard.sh runs under /bin/sh, the others under bash; `env`, `sed` and `eval` are all it uses.
# scripts/brain_env.py gives the Python scripts the same rule (issue #22), so hooks and scripts resolve a setting
# the same way whatever form its line has.
_bk_env="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/brain-kit.env"
if [ -f "$_bk_env" ]; then
  _bk_keep=""
  for _bk_v in $(env | sed -n 's/^\(BRAIN_[A-Za-z0-9_]*\)=.*/\1/p'); do
    eval "_bk_saved_$_bk_v=\$$_bk_v"; _bk_keep="$_bk_keep $_bk_v"
  done
  set -a
  . "$_bk_env" || echo "brain-kit: $_bk_env could not be read to the end (a line the shell cannot parse?); the settings after that line are missing" >&2
  set +a
  for _bk_v in $_bk_keep; do
    eval "$_bk_v=\$_bk_saved_$_bk_v; export $_bk_v; unset _bk_saved_$_bk_v"
  done
  unset _bk_keep _bk_v
fi
unset _bk_env
