# ecaa2aset.py: eca-a2a's two settings files for the screen's Claude Code (--settings) and the hooks they hang.
# The hooks that import ecaa2a (eca-a2a-hook) need none of this, so it is only loaded where the settings are written.
import os
import shlex

import ecalib as E

import aos_path
from aos_file import write_json
from ecaa2aevents import a2a_dir

HOOK = aos_path.prog('eca-a2a-hook')
STEPS_HOOK = aos_path.prog('eca-steps-hook')     # one line a step into X/eca/steps/ (agent/eca/steps)
STEPS_EVENTS = ('PreToolUse', 'PostToolUse', 'PostToolUseFailure')   # in both settings files, with eca-a2a or without; a tool
# that fails comes as PostToolUseFailure, not PostToolUse (Claude Code 2.1.346): without it a failed step looks unfinished
SETTINGS = 'settings.json'
SESSION_SETTINGS = 'screen-settings.json'     # X/eca/: the settings of a screen without eca-a2a (the session hook only)
SESSION_ONLY = 'session'                      # eca-a2a-hook's second word then: keep the session id, write no events
# StopFailure (a turn ended by an API error; Claude Code runs no Stop then): only the busy mark is taken off for it
# Interrupt (one Escape ended a turn; no Stop then; Claude Code 2.1.352, 2.1.353): the busy mark of that turn goes, eca_stop too
# PreCompact and PostCompact: the compaction mark, so the wait for a receipt does not count a compaction (ecaa2a.working)
HOOK_EVENTS = ('SessionStart', 'UserPromptSubmit', 'Stop', 'StopFailure', 'Interrupt', 'PreCompact', 'PostCompact')


def steps_hooks(root):
    """The hooks of ./eca-steps-hook X (every tool, before and after it runs), for the settings of either kind."""
    cmd = shlex.quote(STEPS_HOOK) + ' ' + shlex.quote(root)
    return {ev: [{'matcher': '*', 'hooks': [{'type': 'command', 'command': cmd}]}] for ev in STEPS_EVENTS}



def guard_hooks(root):
    """The guard's hook group (ecaguardstart.hooks: PreToolUse, matcher Bash, behind `test -e X/eca/guard/mode`), to be
    added after steps_hooks' group."""
    import ecaguardstart as G
    return G.hooks(root)



def add_hooks(hooks, root):
    """The steps' hooks, then the guard's and the notice of memory kills (ecakmemkill) into hooks (a dict of event -> groups)."""
    import ecakmemkill
    hooks.update(steps_hooks(root))
    for more in (guard_hooks(root), ecakmemkill.hooks(root)):
        for ev, groups in more.items():
            hooks.setdefault(ev, []).extend(groups)



def write_settings(root, cl=False, theirs=None):
    """The settings the screen's Claude Code is started with (--settings <this file>; nothing of the user's own settings
    is written): crossSessionInbound accept (a message from outside is taken in, not held for a person to approve) and
    the hooks that tell us its inbox, the receipts and the answers, and when a turn runs (for mail_gate) or it compacts; and the
    steps (steps_hooks) and the guard (guard_hooks); claude's (ecaclaude.screen_merge) when the eca carries it (cl, the
    agent's claude_on), which
    raises ecaclaude.Blocked (eca open fails, nothing started) when S/eca/claude/hooks.json cannot be read. theirs: the
    --merge-settings file as read (ecaclaudemerge.read), merged under all of it. -> the file's path."""
    cmd = shlex.quote(HOOK) + ' ' + shlex.quote(root)
    hooks = {ev: [{'hooks': [{'type': 'command', 'command': cmd}]}] for ev in HOOK_EVENTS}
    add_hooks(hooks, root)
    import ecaclaude as C     # here: the hooks that import this module need none of it
    doc = C.screen_merge(root, {'crossSessionInbound': 'accept', 'hooks': hooks}, True, cl)     # claude's when carried
    f = os.path.join(a2a_dir(root), SETTINGS)
    if theirs:
        import ecaclaudemerge as MS
        doc = MS.lay(root, 'eca open', doc, theirs)
    write_json(f, doc, indent=1, ensure_ascii=True)
    return f



def write_session_settings(root, cl=False, theirs=None):
    """The settings of a Claude Code screen opened without eca-a2a ("A person switches the conversation in the screen" in
    aos-spec/agent/eca/claude/session): one SessionStart hook, eca-a2a-hook X session, that keeps the CLI's session
    id in X/eca/session.json; no inbox, no events; and the steps (steps_hooks) and the guard (guard_hooks); claude's
    when the eca carries it (cl).
    Nothing of the user's own settings is written; theirs as in write_settings. -> the file's path."""
    cmd = shlex.quote(HOOK) + ' ' + shlex.quote(root) + ' ' + SESSION_ONLY
    f = os.path.join(E.eca_dir(root), SESSION_SETTINGS)
    hooks = {'SessionStart': [{'hooks': [{'type': 'command', 'command': cmd}]}]}
    add_hooks(hooks, root)
    import ecaclaude as C
    doc = C.screen_merge(root, {'hooks': hooks}, False, cl)     # claude's when carried (its inbox refused)
    if theirs:
        import ecaclaudemerge as MS
        doc = MS.lay(root, 'eca open', doc, theirs)
    write_json(f, doc, indent=1, ensure_ascii=True)
    return f

