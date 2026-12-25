# ecalib.py: what eca-llm (the eca's llm) and agenteca.py (the screen) share: X/eca, session.json, the CLI's env.
# The CLIs (claude, codex, pi, agy) go on one conversation ("Same conversation" in aos-spec/agent/eca: its id in X/eca/session.json);
# the argv of a run is in ecaargv.py; eca-llm's own flags are in ecaopts.py, the screen's tmux in ecascreen.py (both offered here too).
import glob
import json
import os
import shutil
import uuid

import aos_file
import aos_mt
import aos_path

AOS_MCP = aos_path.prog('aos-mcp')
ECA_ATTACH = aos_path.prog('eca-attach')      # X/eca/.exec is a stub of this ("open -a" in aos-spec/agent/eca/main-screen)
FORK_RECAP = os.path.join('eca', 'fork-recap.txt')
# the words eca-attach does on the caller's side, its help rows ("help" in aos-spec/base/call)
ATTACH_ROWS = [('open -a [--wait [S]]', 'open the screen and put this terminal on it; leave: Ctrl-] then d (AOS_ECA_LEAVE_KEY=C-x: another first key)')]
NO_SCREEN = ('agy',)      # CLIs with no screen: the interactive mode cannot take the agent's tools (eca open refuses them, agenteca.eca_open)
SELF_ENV = 'AOS_AGENT_SELF'
# every English line eca-llm prints when the screen stops the llm path has this in it; a round stopped with it is retried
# when the screen goes ("When the screen is gone" in aos-spec/agent/eca/main-screen; agentscreen.py)
SCREEN_MARK = 'the eca screen'
LATE_MARK = 'the round goes on by itself once'      # in the reason of a round cut at the time limit whose words are in the CLI's inbox (agentbasetext.screen_way)
INBOX_MARK = 'by itself once that CLI has started'      # in the reason of a round only that kept out of the screen (agentscreen)


def eca_dir(root):
    d = os.path.join(root, 'eca')
    os.makedirs(d, exist_ok=True)
    aos_mt.place_stub(d, ECA_ATTACH)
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


def start_env(root, who, env):
    """env: the --env of the llm line ({name: value}) -> the env this start of the CLI gets on top of ours: env as written,
    and TMPDIR, a folder of this eca (ecatmp.py; none added when a person set one). One warning line in X/log when a
    value starts with "~/" or "$", which nothing expands."""
    def warn(text):
        import aos_log
        from aos_time import utc_iso
        aos_log.append_log(root, f'{utc_iso()} {who}: warning: {text}\n')
    import ecatmp
    raw = sorted(n for n, v in (env or {}).items() if v.startswith(('~/', '$')))
    if raw and root:
        warn(f'--env {" ".join(raw)}: a value starting with "~/" or "$" is not expanded; it is given to the CLI as written')
    return dict(ecatmp.start(root, env or {}, warn), **(env or {}))


def line_lines(root, kind, opts, flags=()):
    """peek status's lines on eca-llm's own flags (opts, of the llm line) and the eca guard at X = root; '' for none.
    flags: the CLI's own; with them the guard line says why the guard cannot go into a start of it."""
    o, out = opts or {}, ''
    if o.get('env'):
        out += f'env: {" ".join(sorted(o["env"]))}\n'
    if o.get('merge'):
        out += f'settings: {o["merge"]}, merged under aos\'s own\n'
    import ecaguardstart as G
    mode = G.mode(root)
    if mode != 'off':
        import ecaguardrules
        off = ecaguardrules.rules_off(root)
        why = G.why_not(root, kind, flags, sorted(o.get('env') or {}), mode)
        out += f'guard: {mode}' + (f'; off: {" ".join(off)}' if off else '') + (f'; not attached: {why[0]}' if why else '') + '\n'
    return out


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
    aos_file.write_json(os.path.join(eca_dir(root), 'session.json'), {'cli': cli, 'session': sid}, ensure_ascii=True)


def fork_recap(root):
    """Read this root's UTF-8 fork recap as given, or return '' if absent; unreadable files raise."""
    try:
        with open(os.path.join(root, FORK_RECAP), encoding='utf-8', newline='') as fh:
            return fh.read()
    except FileNotFoundError:
        return ''


def fork_recap_done(root):
    """After a successful turn, remove this root's fork recap if present; other unlink failures raise OSError."""
    try:
        os.unlink(os.path.join(root, FORK_RECAP))
    except FileNotFoundError:
        pass


def new_id():
    return str(uuid.uuid4())


def claude_saved(sid, env=None):
    """Has Claude Code a saved conversation under this id? It keeps one file per conversation,
    <its config folder>/projects/<the folder it ran in>/<id>.jsonl, written at the first words (seen with 2.1.345).
    env: the --env of the llm line, whose CLAUDE_CONFIG_DIR or HOME the CLI gets over ours."""
    env = env or {}
    conf = env.get('CLAUDE_CONFIG_DIR', os.environ.get('CLAUDE_CONFIG_DIR')) or \
        os.path.join(env.get('HOME') or os.path.expanduser('~'), '.claude')
    return bool(glob.glob(os.path.join(glob.escape(conf), 'projects', '*', glob.escape(sid) + '.jsonl')))


def found(cli):
    return shutil.which(cli) is not None

# moved to ecaopts / ecascreen; callers still reach them as ecalib.<name>
from ecaopts import CLIS, A2A_WAIT, LLM_NAMES, A2A_CLIS, AGENT_FLAGS, UNLISTED_WHY, agent_free, own_opts, shown, mask_env, split_llm, a2a_of  # noqa: F401,E402
from ecascreen import screen_name, tmux_argv, attach_cmd, SCREEN_KEYS, attach, screen_open  # noqa: F401,E402
