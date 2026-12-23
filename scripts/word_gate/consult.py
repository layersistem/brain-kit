"""Consultation while locked: the gate protects files, not conversation. A subagent without isolation (its own tools go
through the same gate and cannot write) and a message to another session pass while the gate is locked; the lock
stays. Agent with isolation=worktree (git writes) or remote (runs outside this hook) is blocked. Anything not listed
is treated as a change (fail closed)."""
CONSULT_TOOLS = ('SendMessage',)


def consult(tool, tool_input):
    if tool == 'Agent':
        return not tool_input.get('isolation')
    return tool in CONSULT_TOOLS
