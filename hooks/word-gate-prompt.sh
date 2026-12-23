#!/bin/bash
# UserPromptSubmit - WORD GATE, prompt side (1.9.5). Reads the user's message, writes the session's mode (OPEN, WARN,
# LOCKED) under <agent-config-dir>/brain-kit-state/word-gate/ and prints a MODE line when the mode matters. A strong
# phrase (read only, sadece sohbet, salt oku, a bare "dokunma") locks; an explicit order (go ahead, do it, apply /
# yap, başla, devam, uygula, düzelt ...) opens; a question, a stop word or a problem report is a warning turn. The
# tool side is word-gate-tool.sh. Measured in the author's house, 28 Nov to 12 Dec 2026: 46 blocks, 20 right, 26 wrong
# because the order used a verb the list did not know; the Turkish grammar is what was measured, the English list is
# a plain word list. BRAIN_WORD_GATE=0 turns both hooks off; BRAIN_WORD_GATE_PROBLEM=block makes a problem report a
# locked turn (default: warn); BRAIN_WORD_GATE_QUIET=1 prints nothing. Code: scripts/word_gate/, README "The word gate".
. "$(dirname "$0")/_env.sh" 2>/dev/null   # brain-kit.env, an exported value wins over every line form
. "$(dirname "$0")/_platform.sh" 2>/dev/null   # Windows: python3, jq, path forms; does nothing elsewhere
[ "${BRAIN_WORD_GATE:-1}" = "0" ] && exit 0
command -v python3 >/dev/null 2>&1 || exit 0
. "$(dirname "$0")/_instance.sh" 2>/dev/null; I="$(pid_instance 2>/dev/null)"; [ -z "$I" ] && I="${BRAIN_INSTANCE:-}"
export WORD_GATE_INSTANCE="$I"
exec python3 "${BRAIN_ROOT:-$HOME/brain}/scripts/word_gate/prompt_hook.py"
