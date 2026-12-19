# ecaguardstart.py: how the eca guard is attached to one start of Claude Code, the screen's and a round's off screen (aos-spec/agent/eca/guard).
# The hook group (PreToolUse, matcher Bash, behind `test -e X/eca/guard/mode`), the mode as it reads at a start (the
# same reading as eca-guard-hook's mode_of), and "When the guard cannot be attached": the CLI's flags carry their own
# --settings, so nothing of ours goes in; or the agent's llm call to Claude Code goes without AOS_AGENT_SELF (no llm-self),
# so eca-llm has no root to attach it for (selfless, the agent's test); mode block -> the CLI is not started, mode log ->
# one warning line in X/log.
# Off screen it is attached only when the mode at the start is log or block: an eca with no mode file (or "off") gets
# nothing at all. Imports nothing heavy: ecaa2a (imported by the screen's hooks) takes the group from here.
import os
import shlex
import time

import aospath

GUARD_HOOK = aospath.prog('eca-guard-hook')
MODES = ('off', 'log', 'block')


def mode_path(root):
    return os.path.join(root, 'eca', 'guard', 'mode')


def hooks(root):
    """The hook of eca-guard-hook X: PreToolUse, matcher Bash (it judges Bash only, so no other tool starts it). Behind
    `test -e X/eca/guard/mode`: with no mode file (the default, off) only that test runs, no Python. ->
    {'PreToolUse': [group]}."""
    cmd = 'test -e %s && exec %s %s || :' % (shlex.quote(mode_path(root)), shlex.quote(GUARD_HOOK), shlex.quote(root))
    return {'PreToolUse': [{'matcher': 'Bash', 'hooks': [{'type': 'command', 'command': cmd}]}]}


def mode(root):
    """The first word of X/eca/guard/mode, as eca-guard-hook reads it: off when missing, not a plain file (opened
    without waiting, not read) or another word."""
    try:
        fd = os.open(mode_path(root), os.O_RDONLY | os.O_NONBLOCK)
    except OSError:
        return 'off'
    try:
        if os.fstat(fd).st_mode & 0o170000 != 0o100000:
            return 'off'
        words = os.read(fd, 64).decode('ascii', 'replace').split()
    except OSError:
        return 'off'
    finally:
        os.close(fd)
    return words[0].lower() if words and words[0].lower() in MODES else 'off'


def own_settings(flags):
    """The CLI's flags carry their own settings file (left alone: nothing of ours can go in)."""
    return any(f == '--settings' or f.startswith('--settings=') for f in flags)


OWN = ("the CLI's flags have their own --settings", 'take the --settings out of the flags')
SELFLESS = ('the llm call goes without AOS_AGENT_SELF (the agent does not carry llm-self)', 'X agent ext add llm-self')


def unattached(root, who, why=OWN):
    """The guard cannot be attached to this start (why: the flags' own --settings, OWN; no AOS_AGENT_SELF, SELFLESS):
    mode block -> the English reason the CLI is not started; mode log -> one warning line in X/log, None; off -> None."""
    m = mode(root)
    if m == 'off':
        return None
    head = (f'{why[0]}, so the eca guard (X/eca/guard/mode says {m}) cannot be '
            'attached ("When the guard cannot be attached" in aos-spec/agent/eca/guard)')
    if m == 'block':
        return f'{head}; the CLI is not started: {why[1]}, or set the mode to log or off'
    import aoslog
    aoslog.append_log(root, f'{time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())} {who}: warning: {head}; it runs '
                            'without the guard\n')
    return None


def offscreen(root, flags, who='eca-llm'):
    """A round off screen -> (hooks to add to this start's settings, {} for none; the reason the CLI is not started, or
    None). Hooks only when the mode at this start is log or block and the flags have no --settings of their own."""
    if own_settings(flags):
        return {}, unattached(root, who)
    return (hooks(root) if mode(root) != 'off' else {}), None


def selfless(root, run, env, who='agent'):
    """The agent at root is about to run its llm `run` (the argv as called) with `env`: eca-llm claude with no
    AOS_AGENT_SELF naming root in env has no root, so the guard is not attached (eca-llm reads no mode then) -> as
    unattached, by the mode: the reason the call is refused (block), else None (log: a warning line)."""
    import ecalib as E
    e = E.split_llm(run or [])
    if not root or not e or e[0] != 'claude' or env.get(E.SELF_ENV) == root:
        return None
    return unattached(root, who, SELFLESS)
