# ecalib.py: what eca-llm (the eca's llm) and agenteca.py (the screen) share: X/eca, session.json, the CLI's env, the screen's tmux.
# The CLIs (claude, codex, pi, agy) go on one conversation ("Same conversation" in aos-spec/agent/eca: its id in X/eca/session.json);
# the argv of a run is in ecaargv.py; eca-llm's own flags (own_opts) are here too.
import glob
import subprocess
import hashlib
import json
import os
import shutil
import uuid

import aospath

AOS_MCP = aospath.prog('aos-mcp')
ECA_ATTACH = aospath.prog('eca-attach')      # X/eca/.exec is a symlink to this ("open -a" in aos-spec/agent/eca/main-screen)
# the words eca-attach does on the caller's side, its help rows ("help" in aos-spec/base/call); the agent declares them
# as "exec eca ..." in X/.decl/eca.json from this same table (agentdecl)
ATTACH_ROWS = [('open -a [--wait [S]]', 'open the screen and put this terminal on it (the other eca words are requests)',
                (), {'needs': ['tty']})]      # fields help does not print (aoshelp): its declaration says it needs a terminal
CLIS = ('claude', 'codex', 'pi', 'agy')     # agy: the Antigravity CLI, through its ACP server (ecaagy.py)
NO_SCREEN = ('agy',)      # CLIs with no screen: the interactive mode cannot take the agent's tools (eca open refuses them, agenteca.eca_open)
SELF_ENV = 'AOS_AGENT_SELF'
A2A_WAIT = 30.0       # T of "Delivered" in aos-spec/agent/eca/eca-a2a: 30 s unless --a2a-wait says otherwise
# every English line eca-llm prints when the screen stops the llm path has this in it; a round stopped with it is retried
# when the screen goes ("When the screen is gone" in aos-spec/agent/eca/main-screen; agentscreen.py)
SCREEN_MARK = 'the eca screen'
LLM_NAMES = ('eca-llm', 'aos-eca-llm')     # eca-llm in lib/, aos-eca-llm its command in bin/ (and bin/eca-llm, for now)


def eca_dir(root):
    d = os.path.join(root, 'eca')
    os.makedirs(d, exist_ok=True)
    e = os.path.join(d, '.exec')
    if not (os.path.islink(e) and os.readlink(e) == ECA_ATTACH):
        if os.path.lexists(e):
            os.unlink(e)
        os.symlink(ECA_ATTACH, e)
    return d


# what a Claude Code session puts in the env of everything it runs, naming that session (its inbox socket and the token
# for it, its session ids, its pid, "a child of a Claude Code session"): a CLI we start (a screen, a turn without one)
# is not that session, so it never gets them -- run from under a live session (a test, a person's shell in it), the
# screen's SessionStart hook would otherwise keep that session's inbox as the screen's and eca-a2a would talk into the
# live session. A real Claude Code sets its own; CLAUDE_CONFIG_DIR (the account) is kept.
FOREIGN_ENV = ('CLAUDE_CODE_MESSAGING_SOCKET', 'CLAUDE_CODE_MESSAGING_TOKEN', 'CLAUDE_CODE_SESSION_ID',
               'CLAUDE_CODE_BRIDGE_SESSION_ID', 'CLAUDE_CODE_CHILD_SESSION', 'CLAUDE_PID', 'CLAUDECODE')


def cli_env():
    """Our env without FOREIGN_ENV: the env a CLI we start gets."""
    return {k: v for k, v in os.environ.items() if k not in FOREIGN_ENV}


def read_session(root, cli):
    """-> the CLI's session id this agent goes on with, or '' (none yet, or one of another CLI)."""
    try:
        with open(os.path.join(root, 'eca', 'session.json')) as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return ''
    if isinstance(d, dict) and d.get('cli') == cli and isinstance(d.get('session'), str):
        return d['session']
    return ''


def write_session(root, cli, sid):
    d = eca_dir(root)
    tmp = os.path.join(d, '.session.json.tmp')
    with open(tmp, 'w') as fh:
        json.dump({'cli': cli, 'session': sid}, fh)
        fh.write('\n')
    os.replace(tmp, os.path.join(d, 'session.json'))


def new_id():
    return str(uuid.uuid4())


def claude_saved(sid):
    """Has Claude Code a saved conversation under this id? It keeps one file per conversation,
    <its config folder>/projects/<the folder it ran in>/<id>.jsonl, written at the first words (seen with 2.1.345)."""
    conf = os.environ.get('CLAUDE_CONFIG_DIR') or os.path.join(os.path.expanduser('~'), '.claude')
    return bool(glob.glob(os.path.join(glob.escape(conf), 'projects', '*', glob.escape(sid) + '.jsonl')))


def found(cli):
    return shutil.which(cli) is not None


def screen_name(root):
    """The tmux session of the screen ("open" in aos-spec/agent/eca/main-screen) for the agent at root (ours: one per root, a name tmux takes, no dots or colons).
    It is also the name of the tmux server it runs on (tmux -L <name>: one server per screen, never the user's default
    server), so that server can be ended alone, nothing of the user's with it."""
    return 'aos-eca-' + hashlib.sha1(root.encode()).hexdigest()[:10]


def tmux_argv(root):
    """tmux on the screen's own server (tmux -L <screen name>; its socket is $TMUX_TMPDIR/tmux-<uid>/<name>)."""
    return ['tmux', '-L', screen_name(root)]


def attach_cmd(root):
    """What a person types to see the screen (printed by eca open, peek status, eca-llm's messages)."""
    n = screen_name(root)
    return f'tmux -L {n} attach -t {n}'


# set on the screen's own server when it opens: prefix Ctrl-] (Ctrl-] Ctrl-] sends one to
# the CLI), no Ctrl-b, and the detach keys on the status line; attach() below sets them again
SCREEN_KEYS = ('set-option', '-g', 'prefix', 'C-]', ';', 'set-option', '-g', 'prefix2', 'None', ';', 'unbind-key', 'C-b',
               ';', 'bind-key', 'C-]', 'send-prefix', ';', 'set-option', '-g', 'status-right', ' detach: Ctrl-] d ')


def attach(name):
    """Put the person's terminal on the screen NAME (session NAME on the server tmux -L NAME) and never return: the one
    piece "aos exec X eca open -a" uses ("open -a" in aos-spec/agent/eca). The prefix is set
    again (a screen opened before it was set at open); inside tmux ($TMUX set) it attaches nested, TMUX cleared for this
    one command. The exit code is tmux attach's (0 after a detach); 127 when tmux cannot be run."""
    subprocess.run(['tmux', '-L', name] + list(SCREEN_KEYS), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)
    env = dict(os.environ)
    nested = env.pop('TMUX', '') != ''
    print(f'attaching to {name}{", nested in your tmux" if nested else ""}; detach: Ctrl-] d', flush=True)
    try:
        os.execvpe('tmux', ['tmux', '-L', name, 'attach', '-t', '=' + name], env)
    except OSError as e:
        print(f'error: cannot run tmux: {e}', flush=True)
        os._exit(127)


def screen_open(root):
    """The screen is still there (tmux has that session), whether anyone is attached or not."""
    if not root or not found('tmux'):
        return False
    try:
        p = subprocess.run(tmux_argv(root) + ['has-session', '-t', '=' + screen_name(root)], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return p.returncode == 0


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
        elif f in ('--a2a-wait', '--bin') and (f != '--bin' or argv[1] == 'agy'):     # as own_opts: a value follows
            out, i = out + argv[i:i + 2], i + 2
        elif f in ('--fresh', '--a2a', '--no-a2a') or f.startswith('--a2a-wait='):
            out, i = out + [f], i + 1
        else:
            break
    return out + list(argv[i:])


def own_opts(flags, cli=None):
    """eca-llm's own flags, before the CLI's: --no-a2a / --a2a (the last counts; eca-a2a is on where the CLI has an inbox,
    A2A_CLIS, off when the CLI's flags carry their own --settings), --a2a-wait S (T of "Delivered" in aos-spec/agent/eca/eca-a2a), --fresh (a new
    conversation each round without a screen), --bin P (agy's program); and the agent's own, put in by it at each call
    (agentclaude.llm_run_argv): --a2a-unlisted, --claude-carried (opts "claude": it carries the claude extension),
    --cli-compact (opts "compact": this call is the CLI's /compact). -> (opts, the CLI's flags); bad value: ValueError."""
    opts, i, no, unlisted = {'a2a': True, 'wait': A2A_WAIT, 'off': '', 'fresh': False, 'bin': '', 'claude': False,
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
