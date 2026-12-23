"""brain-kit word gate (1.9.5).

Until the user gives an explicit order, a tool call that changes something is blocked and the reason says so; only
"stop / wait / cancel" or a read-only phrase closes the gate again. A question or a statement of fact is not an order.
Two hooks: prompt_hook.py (UserPromptSubmit) classifies the message and writes the session's mode; tool_hook.py
(PreToolUse) blocks a changing tool while the mode is locked. Ported from the author's house, where it ran from
26 November 2026 (the Turkish grammar is what was measured there; the English opener list is a plain word list).
"""
