# ecalib.py: what eca-llm (the eca's llm, eca rule 5) and agenteca.py (the screen, eca rules 1-4, 6) share -- the three CLIs (Claude Code, codex, pi): the argv to run one turn without a screen and the argv of the screen, both on the same conversation (eca rule 6: the CLI's session id kept in X/eca/session.json), with aos-mcp attached so the CLI sees the agent's tools (eca rule 5: through X agent tools call).
import glob
import subprocess
import hashlib
import json
import os
import shutil
import uuid

HERE = os.path.dirname(os.path.realpath(__file__))
AOS_MCP = os.path.join(HERE, 'aos-mcp')
ECA_ATTACH = os.path.join(HERE, 'eca-attach')       # X/eca/.exec is a symlink to this (eca rule 1, -a)
CLIS = ('claude', 'codex', 'pi')
SELF_ENV = 'AOS_AGENT_SELF'
A2A_WAIT = 30.0       # eca-a2a rule 3: T, 30 s unless --a2a-wait says otherwise
# every English line eca-llm prints when the screen stops the llm path has this in it; a round stopped with it is retried
# when the screen goes (hole 180, agenteca.py)
SCREEN_MARK = 'the eca screen'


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
# live session (line alt-leak-1212). A real Claude Code sets its own; CLAUDE_CONFIG_DIR (the account) is kept.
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


def mcp_argv(cli, root):
    """The flags that attach aos-mcp (the agent's own tools) to one run of the CLI. root '' = no running agent: none."""
    if not root:
        return []
    if cli == 'claude':
        f = os.path.join(eca_dir(root), 'mcp.json')
        with open(f, 'w') as fh:
            json.dump({'mcpServers': {'aos': {'command': AOS_MCP, 'args': [root]}}}, fh)
            fh.write('\n')
        # not --strict-mcp-config: the person's own MCP servers stay (proto8 cli_mcp.py)
        return ['--mcp-config', f, '--allowedTools', 'mcp__aos']
    if cli == 'codex':
        # codex does not hand its own env to an MCP server (proto8, 11-11): the root goes in args, PATH in env
        env = '{%s = %s, PATH = %s}' % (SELF_ENV, json.dumps(root), json.dumps(os.environ.get('PATH', os.defpath)))
        return ['-c', 'mcp_servers.aos.command=' + json.dumps(AOS_MCP), '-c', 'mcp_servers.aos.args=' + json.dumps([root]),
                '-c', 'mcp_servers.aos.env=' + env, '-c', 'mcp_servers.aos.default_tools_approval_mode="approve"']
    # pi: a one-line extension registering the server (proto8 cli_pi.py)
    f = os.path.join(eca_dir(root), 'pi-aos-mcp.mjs')
    server = {'command': AOS_MCP, 'args': [root], 'exposure': 'direct', 'description': 'the aos tools of this agent'}
    with open(f, 'w') as fh:
        fh.write('// written by eca-llm before each pi run; do not edit\n'
                 'export default function (pi) { pi.registerMcpServer("aos", %s); }\n' % json.dumps(server))
    return ['-e', f]


def found(cli):
    return shutil.which(cli) is not None


def screen_name(root):
    """The tmux session of eca rule 1 for the agent at root (ours: one per root, a name tmux takes, no dots or colons).
    It is also the name of the tmux server it runs on (tmux -L <name>: one server per screen, never the user's default
    server; user 12-09 paragraph 287, choice a), so aos9-down can end that server and nothing of the user's."""
    return 'aos-eca-' + hashlib.sha1(root.encode()).hexdigest()[:10]


def tmux_argv(root):
    """tmux on the screen's own server (tmux -L <screen name>; its socket is $TMUX_TMPDIR/tmux-<uid>/<name>)."""
    return ['tmux', '-L', screen_name(root)]


def attach_cmd(root):
    """What a person types to see the screen (printed by eca open, peek status, eca-llm's messages, aos9-up)."""
    n = screen_name(root)
    return f'tmux -L {n} attach -t {n}'


# set on the screen's own server when it opens (user 12-09 paragraphs 288, 292): prefix Ctrl-] (Ctrl-] Ctrl-] sends one to
# the CLI), no Ctrl-b, and the detach keys on the status line; attach() below sets them again
SCREEN_KEYS = ('set-option', '-g', 'prefix', 'C-]', ';', 'set-option', '-g', 'prefix2', 'None', ';', 'unbind-key', 'C-b',
               ';', 'bind-key', 'C-]', 'send-prefix', ';', 'set-option', '-g', 'status-right', ' detach: Ctrl-] d ')


def attach(name):
    """Put the person's terminal on the screen NAME (session NAME on the server tmux -L NAME) and never return: the one
    piece "aos exec X/eca open -a" uses (user 12-09 paragraphs 288-290). The prefix is set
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
    """eca rule 6: the screen of rule 1 is still there (tmux has that session), whether anyone is attached or not."""
    if not root or not found('tmux'):
        return False
    try:
        p = subprocess.run(tmux_argv(root) + ['has-session', '-t', '=' + screen_name(root)], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return p.returncode == 0


def turn_argv(cli, flags, root, sid, system, last_file=None, add_dirs=()):
    """One turn without a screen (the llm path). -> (argv, the prompt goes on stdin?, the session id to keep or None).
    sid '' = a new conversation (claude and pi: we name it; codex names its own thread, read back from its events).
    add_dirs: the folders of this round's pictures; claude is let read them (--add-dir, eca rule 5), none: no flag."""
    keep = None
    if cli == 'claude':
        argv = ['claude', '-p', '--output-format', 'json'] + flags + (['--add-dir'] + list(add_dirs) if add_dirs else [])
        if root:
            if sid:
                argv += ['--resume', sid]
            else:
                keep = new_id()
                argv += ['--session-id', keep]
        else:
            argv += ['--no-session-persistence']
        if system:
            argv += ['--append-system-prompt', system]
        return argv + mcp_argv(cli, root), True, keep
    if cli == 'codex':
        argv = ['codex', 'exec'] + (['resume', sid] if sid else []) + flags
        if system:
            argv += ['-c', 'developer_instructions=' + json.dumps(system, ensure_ascii=False)]
        argv += mcp_argv(cli, root) + ['--skip-git-repo-check', '--json', '-o', last_file]
        if not root:
            argv += ['--ephemeral']
        return argv + ['-'], True, None
    argv = ['pi', '-p', '--no-approve'] + flags
    if root:
        keep = sid or new_id()
        argv += ['--session-dir', os.path.join(eca_dir(root), 'pi-sessions'), '--session-id', keep]
        keep = None if sid else keep
    else:
        argv += ['--no-session']
    if system:
        argv += ['--append-system-prompt', system]
    return argv + mcp_argv(cli, root), False, keep


def screen_argv(cli, flags, root, sid, system):
    """The interactive CLI in the screen, on the same conversation as the llm path (eca rule 6). -> (argv, the session
    id to keep or None). codex with no conversation yet: a new one that the llm path does not know (codex names it)."""
    keep = None
    if cli == 'claude':
        # the pictures of the agent are read from its own folder (eca rule 5): a Read rule, not --add-dir (in the screen
        # --add-dir stops on a question whether to trust that folder, seen 12-11 with 2.1.345); "//" = an absolute path
        media = os.path.join(root, 'agent', 'media')
        os.makedirs(media, exist_ok=True)
        argv = ['claude'] + flags + ['--allowedTools', f'Read(/{media}/**)']
        if sid and claude_saved(sid):
            argv += ['--resume', sid]
        elif sid:
            # the id is kept but Claude Code saved nothing under it (a screen left before the first words, seen 12-11:
            # every later --resume died with "No conversation found"): the same id as a new conversation, as eca-llm does
            argv += ['--session-id', sid]
        else:
            keep = new_id()
            argv += ['--session-id', keep]
        if system:
            argv += ['--append-system-prompt', system]
        return argv + mcp_argv(cli, root), keep
    if cli == 'codex':
        argv = ['codex'] + (['resume', sid] if sid else []) + flags
        if system:
            argv += ['-c', 'developer_instructions=' + json.dumps(system, ensure_ascii=False)]
        return argv + mcp_argv(cli, root), None
    keep = sid or new_id()
    argv = ['pi', '--no-approve'] + flags + ['--session-dir', os.path.join(eca_dir(root), 'pi-sessions'),
                                              '--session-id', keep]
    if system:
        argv += ['--append-system-prompt', system]
    return argv + mcp_argv(cli, root), (None if sid else keep)


A2A_CLIS = ('claude',)     # eca-a2a: the CLIs with an inbox here (codex and pi: none), the implementation's to say


UNLISTED_WHY = 'its eca ext list has no eca-a2a ("X eca ext add eca-a2a" takes it on)'


def own_opts(flags, cli=None):
    """eca-llm's own flags, right after the CLI's name and before the CLI's flags (ours, round 16; round 17: on by default,
    the user's part 263): the extension eca-a2a (while the screen is open, this round's words go into the screen's CLI) is
    on where the CLI has an inbox (A2A_CLIS); --no-a2a turns it off; --a2a is still taken and changes nothing (the last of
    the two counts); --a2a-wait S sets T of eca-a2a rule 3 (default 30 s). It is off too when the CLI's flags have their
    own --settings (ours, hole 197: theirs is neither merged nor overridden). cli: the CLI's name (None: not looked at).
    --fresh (ours, for aos9-hire --fresh-each): without a screen every round is a new
    conversation (no --resume; the id of the newest is still kept in X/eca/session.json, so a screen opened later goes on
    with the last one); the screen itself is one conversation as before.
    -> ({'a2a': bool, 'wait': float, 'off': why it is off or '', 'fresh': bool}, the CLI's flags). A bad --a2a-wait
    value raises ValueError."""
    opts, i, no, unlisted = {'a2a': True, 'wait': A2A_WAIT, 'off': '', 'fresh': False}, 0, False, False
    while i < len(flags):
        f = flags[i]
        if f == '--a2a-unlisted':     # put in by the agent: its source does not list eca-a2a (user 12-09 paragraph 299)
            unlisted, i = True, i + 1
        elif f == '--fresh':
            opts['fresh'], i = True, i + 1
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
        opts['off'] = "the CLI's flags have their own --settings, left as they are (hole 197)"
    opts['a2a'] = not opts['off']
    return opts, rest


def split_llm(llm):
    """The agent's llm argv -> (cli, the CLI's flags) when it is eca-llm, else None (then the agent is no eca). eca-llm's
    own flags (own_opts) are left out; a2a_of gives them."""
    if not llm or os.path.basename(os.path.realpath(llm[0])) != 'eca-llm' or len(llm) < 2 or llm[1] not in CLIS:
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
