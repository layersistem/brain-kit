#!/bin/sh
# UserPromptSubmit - AUTO RECALL: run the incoming prompt through brain_recall.py (hybrid: BM25 in-process
# + BGE-M3 dense from the optional brain_searchd daemon, fused by RRF) and inject the top-k vault/memory
# hits into context. Without the daemon this is plain BM25 - zero model, ~100 ms, no network. Any failure
# is silent: recall must never break the session. Score: "3.3bd" = RRF x100 when both engines found the
# note; a single engine prints its own measure instead - "0.71d" is the cosine, "0.83b" the BM25 score as a
# fraction of the best one for this query (23 Sep 2026; the old rank-derived number carried no information).
#
# Config: BRAIN_ROOT, BRAIN_DIR (via <claude-dir>/brain-kit.env or the environment).
#         BRAIN_RECALL_K   - how many notes to inject (default 5)
#         BRAIN_RECALL_MIN_WORDS - prompts shorter than this get no recall at all (default 4, i.e. <= 3
#         words is silent); BRAIN_RECALL_FORCE=1 exempts a deliberate manual call.
#         BRAIN_ISOLATE_DIRS - space separated dir globs where this hook stays quiet.
#         BRAIN_INDEX=sqlite - brain_bm25 reads <vault>/.index/brain.db (brain_index.py) instead
#         of rescanning every file; falls back to the file scan on its own if the DB is missing.
#         BRAIN_WIKI_DIR / BRAIN_WIKI_DIRS - optional shared docs roots, each scoped per session by
#         BRAIN_WIKI_SCOPE_RX / _SCOPE_RXS (scripts/brain_wiki.py); with one set, output follows the
#         trust order DOCS -> CODE -> RECORD, i.e. notes/memory (see scripts/brain_recall_print.py).
#
# 7 Sep 2026: the output renderer moved to scripts/brain_recall_print.py. It used to be an inline single-quoted
# `python3 -c '...'` block here; one apostrophe in a comment broke the quoting and, this being a global
# UserPromptSubmit hook, every session on the machine got "A hook blocked your prompt" until it was fixed.
# No Python lives in this file any more.
ENV_FILE="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/brain-kit.env"
# Identity and scope derive from the SESSION project dir (CLAUDE_PROJECT_DIR), never from the shell cwd:
# a `cd` into another project inside a session must not change who you are or whose memory you read.
SESSION_ROOT="${CLAUDE_PROJECT_DIR:-$PWD}"
# 1.2.0: the file is read with `set -a`, so every setting in it reaches the Python side. Before, the file only set
# shell variables and BRAIN_INDEX=sqlite never got past this hook: brain_bm25 re-scanned the whole vault on every
# prompt (measured on a 2000-note vault: 5.8-6.8 s per prompt, against 0.24 s with the variable exported).
. "$(dirname "$0")/_env.sh" 2>/dev/null   # brain-kit.env, an exported value wins over every line form (1.9.2, #24)
. "$(dirname "$0")/_platform.sh" 2>/dev/null   # Windows: python3, jq, path forms; does nothing elsewhere
BRAIN_ROOT="${BRAIN_ROOT:-$HOME/brain}"
export BRAIN_ROOT BRAIN_DIR
for d in ${BRAIN_ISOLATE_DIRS:-}; do
  case "${SESSION_ROOT:-}" in $d|$d/*) exit 0 ;; esac
done
# Private mode (issue #14): a brain-recall.off file in <project>/.claude/ or in the agent config dir reads no note into
# this session, from the next prompt on, no restart. It is never silent: every prompt gets the line below, so a flag
# left behind cannot turn into a session that quietly lost its memory. The docs-topic marker is cleared as on a skipped
# prompt. brain-search (BRAIN_RECALL_FORCE=1) still answers: a manual lookup is a deliberate call the model can see.
if [ "${BRAIN_RECALL_FORCE:-0}" != "1" ]; then
  for f in "$SESSION_ROOT/.claude/brain-recall.off" "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/brain-recall.off"; do
    [ -f "$f" ] || continue
    rm -f "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/brain-kit-state/wiki_topic.${BRAIN_INSTANCE:-default}" 2>/dev/null
    echo "AUTO-RECALL OFF (private mode): $f exists, so no note was read into this turn. Delete that file to turn recall back on."
    exit 0
  done
fi
BM="$BRAIN_ROOT/scripts/brain_recall.py"
[ -f "$BM" ] || BM="$BRAIN_ROOT/scripts/brain_bm25.py"   # older installs without the hybrid layer
[ -f "$BM" ] || exit 0
PR="$BRAIN_ROOT/scripts/brain_recall_print.py"
[ -f "$PR" ] || exit 0
# Third root: the per-project memory directory some agent CLIs manage themselves.
export BRAIN_MEMORY2="${BRAIN_MEMORY2:-$HOME/.claude/projects/$(printf '%s' "${SESSION_ROOT:-}" | tr '/ _' '---')/memory}"
export BRAIN_WIKI_DIR BRAIN_WIKI_DIRS BRAIN_WIKI_SCOPE_RX BRAIN_WIKI_SCOPE_RXS   # docs roots + scopes from brain-kit.env - the renderer resolves docs hits to real paths
IN=$(cat)
# 23 Sep 2026: the session id is read alongside the prompt, because the renderer keeps a per-session
# "already shown you this note" list (scripts/brain_recall_print.py). 1.2.0: the transcript path too - that
# list is reset at every compact, which the renderer sees in the transcript. Still one python call: line 1 is
# the session id, line 2 the transcript path, everything from line 3 on is the prompt (which may span lines).
OUT=$(printf '%s' "$IN" | python3 -c 'import sys,json
try:
    o = json.load(sys.stdin)
    print(o.get("session_id","") or "")
    print((o.get("transcript_path","") or "").replace("\n", ""))
    print(o.get("prompt","") or "")
except Exception:
    print("")
    print("")
    print("")' 2>/dev/null)
RECALL_SESSION_ID=$(printf '%s\n' "$OUT" | sed -n 1p); export RECALL_SESSION_ID
RECALL_TRANSCRIPT=$(printf '%s\n' "$OUT" | sed -n 2p); export RECALL_TRANSCRIPT
PROMPT=$(printf '%s\n' "$OUT" | sed -n '3,$p')
[ -z "$PROMPT" ] && exit 0
# Metacognition (17 Aug 2026): confidence tag per note (STRONG/FAIR) and a count in the header; when nothing matched a
# real question (>= 6 words) the renderer says so out loud instead of staying silent.
export RECALL_PROMPT_WORDS=$(printf '%s' "$PROMPT" | wc -w | tr -d ' ')
export RECALL_PROMPT_TEXT="$PROMPT"                      # hashed only - docs-topic marker for an optional Stop gate
export RECALL_INSTANCE="${BRAIN_INSTANCE:-}"             # marker file name, if the install names its instances
# Short-prompt gate (23 Sep 2026, measured on the author's install over 1529 prompt/read pairs): prompts of
# three words or fewer ("go on", "yes do it", "thanks") produced 88 recall blocks and not one of the notes in
# them was opened afterwards. The block is pure noise there and costs the whole hook's latency, so it is not
# produced at all. The docs-topic marker is cleared by hand on the way out: the renderer used to do that when
# it found no docs match, and a stale marker would leave an optional Stop gate locked on a topic that moved on.
# BRAIN_RECALL_FORCE=1 exempts a deliberate lookup (a wrapper that calls this hook by hand with one keyword is
# a statement of intent, unlike the automatic firing this gate is about).
if [ "${RECALL_PROMPT_WORDS:-9}" -lt "${BRAIN_RECALL_MIN_WORDS:-4}" ] && [ "${BRAIN_RECALL_FORCE:-0}" != "1" ]; then
  rm -f "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/brain-kit-state/wiki_topic.${RECALL_INSTANCE:-default}" 2>/dev/null
  exit 0
fi
python3 "$BM" "$PROMPT" "${BRAIN_RECALL_K:-5}" 2>/dev/null | python3 "$PR" 2>/dev/null
exit 0
