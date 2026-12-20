# ecaopts: eca-llm's own flags (own_opts), the ones the agent puts in, and the agent's llm line split by them.
import os

CLIS = ('claude', 'codex', 'pi', 'agy')     # agy: the Antigravity CLI, through its ACP server (ecaagy.py)
A2A_WAIT = 30.0       # T of "Delivered" in aos-spec/agent/eca/eca-a2a: 30 s unless --a2a-wait says otherwise
LLM_NAMES = ('eca-llm', 'aos-eca-llm')     # eca-llm in lib/, aos-eca-llm its command in bin/ (and bin/eca-llm, for now)

A2A_CLIS = ('claude',)     # eca-a2a: the CLIs with an inbox here (codex and pi: none), the implementation's to say


# eca-llm's own flags the agent puts in, not set by hand -> the key of own_opts' opts
AGENT_FLAGS = {'--claude-carried': 'claude', '--cli-compact': 'compact'}
UNLISTED_WHY = 'its eca ext list has no eca-a2a ("X eca ext add eca-a2a" takes it on)'


def agent_free(argv):
    """argv (eca-llm <cli> ...) with the agent's own flags (--a2a-unlisted, AGENT_FLAGS) taken out of eca-llm's own-flag
    prefix: only the agent says them (agentclaude.llm_run_argv), one written into the line by hand counts for nothing."""
    out, i = list(argv[:2]), 2
    while i < len(argv):
        f = argv[i]
        if f == '--a2a-unlisted' or f in AGENT_FLAGS:
            i += 1
        elif f in ('--a2a-wait', '--eca-kernel', '--bin') and (f != '--bin' or argv[1] == 'agy'):     # as own_opts: a value follows
            out, i = out + argv[i:i + 2], i + 2
        elif f in ('--fresh', '--a2a', '--no-a2a') or f.startswith(('--a2a-wait=', '--eca-kernel=')):
            out, i = out + [f], i + 1
        else:
            break
    return out + list(argv[i:])


def own_opts(flags, cli=None):
    """eca-llm's own flags, before the CLI's: --no-a2a / --a2a (the last counts; eca-a2a is on where the CLI has an inbox,
    A2A_CLIS, off when the CLI's flags carry their own --settings), --a2a-wait S (T of "Delivered" in aos-spec/agent/eca/eca-a2a), --fresh (a new
    conversation each round without a screen), --eca-kernel K (the eca kernel's root, an absolute path: opts "kernel"), --bin P (agy's program); and the agent's own, put in by it at each call
    (agentclaude.llm_run_argv): --a2a-unlisted, --claude-carried (opts "claude": it carries the claude extension),
    --cli-compact (opts "compact": this call is the CLI's /compact). -> (opts, the CLI's flags); bad value: ValueError."""
    opts, i, no, unlisted = {'a2a': True, 'wait': A2A_WAIT, 'off': '', 'fresh': False, 'bin': '', 'kernel': '', 'claude': False,
                             'compact': False}, 0, False, False
    while i < len(flags):
        f = flags[i]
        if f == '--a2a-unlisted':     # put in by the agent: its source does not list eca-a2a
            unlisted, i = True, i + 1
        elif f in AGENT_FLAGS:        # put in by the agent: what it decided for this call (aos-spec/agent/eca/claude)
            opts[AGENT_FLAGS[f]], i = True, i + 1
        elif f == '--fresh':
            opts['fresh'], i = True, i + 1
        elif f == '--bin' and i + 1 < len(flags) and cli in (None, 'agy'):     # the CLI's program, not on PATH
            opts['bin'], i = flags[i + 1], i + 2
        elif f == '--eca-kernel' or f.startswith('--eca-kernel='):
            v = f.split('=', 1)[1] if '=' in f else (flags[i + 1] if i + 1 < len(flags) else '')
            if not v.startswith('/'):
                raise ValueError(f'--eca-kernel wants the eca kernel\'s root, an absolute path, not "{v}"')
            opts['kernel'] = v
            i += 1 if '=' in f else 2
        elif f in ('--a2a', '--no-a2a'):
            no = f == '--no-a2a'
            i += 1
        elif f == '--a2a-wait' or f.startswith('--a2a-wait='):
            v = f.split('=', 1)[1] if '=' in f else (flags[i + 1] if i + 1 < len(flags) else '')
            try:
                w = float(v)
            except ValueError:
                raise ValueError(f'--a2a-wait wants seconds (a number >= 0), not "{v}"')
            if not w >= 0:
                raise ValueError(f'--a2a-wait wants seconds (a number >= 0), not "{v}"')
            opts['wait'] = w
            i += 1 if '=' in f else 2
        else:
            break
    rest = list(flags[i:])
    if cli is not None and cli not in A2A_CLIS:
        opts['off'] = f'{cli} has no inbox'
    elif unlisted:
        opts['off'] = UNLISTED_WHY
    elif no:
        opts['off'] = '--no-a2a'
    elif any(f == '--settings' or f.startswith('--settings=') for f in rest):
        opts['off'] = "the CLI's flags have their own --settings, left as they are"
    opts['a2a'] = not opts['off']
    return opts, rest


def split_llm(llm):
    """The agent's llm argv -> (cli, the CLI's flags without eca-llm's own, which a2a_of gives) when it is eca-llm, else None."""
    if not llm or os.path.basename(os.path.realpath(llm[0])) not in LLM_NAMES or len(llm) < 2 or llm[1] not in CLIS:
        return None
    try:
        return llm[1], own_opts(llm[2:])[1]
    except ValueError:
        return llm[1], list(llm[2:])


def a2a_of(llm):
    """The agent's llm argv -> eca-llm's own options (own_opts), or None when it is no eca or they are bad."""
    if split_llm(llm) is None:
        return None
    try:
        return own_opts(llm[2:], llm[1])[0]
    except ValueError:
        return None
