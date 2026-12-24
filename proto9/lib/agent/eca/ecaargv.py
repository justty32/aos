# ecaargv.py: the argv of one CLI run on the agent's conversation: a turn without a screen, the screen's, and the flags that attach aos-mcp.
# Used by eca-llm (ecallmturn.py: turn_argv) and eca open (agentecaopen.py: screen_argv); what they share besides (session.json, the screen's name) is in ecalib.py.
import json
import os

import ecalib as E

# "Joining a running turn" in aos-spec/agent/eca: a round's claude with stdin open; --verbose is what -p wants for stream-json
# output, --replay-user-messages tells when each message is taken in
STREAM = ['--input-format', 'stream-json', '--output-format', 'stream-json', '--verbose', '--replay-user-messages']


def mcp_argv(cli, root):
    """The flags that attach aos-mcp (the agent's own tools) to one run of the CLI. root '' = no running agent: none."""
    if not root:
        return []
    if cli == 'claude':
        f = os.path.join(E.eca_dir(root), 'mcp.json')
        with open(f, 'w') as fh:
            json.dump({'mcpServers': {'aos': {'command': E.AOS_MCP, 'args': [root]}}}, fh)
            fh.write('\n')
        # not --strict-mcp-config: the person's own MCP servers stay
        return ['--mcp-config', f, '--allowedTools', 'mcp__aos']
    if cli == 'codex':
        # codex does not hand its own env to an MCP server: the root goes in args, PATH in env
        env = '{%s = %s, PATH = %s}' % (E.SELF_ENV, json.dumps(root), json.dumps(os.environ.get('PATH', os.defpath)))
        return ['-c', 'mcp_servers.aos.command=' + json.dumps(E.AOS_MCP), '-c', 'mcp_servers.aos.args=' + json.dumps([root]),
                '-c', 'mcp_servers.aos.env=' + env, '-c', 'mcp_servers.aos.default_tools_approval_mode="approve"']
    # pi: a one-line extension registering the server
    f = os.path.join(E.eca_dir(root), 'pi-aos-mcp.mjs')
    server = {'command': E.AOS_MCP, 'args': [root], 'exposure': 'direct', 'description': 'the aos tools of this agent'}
    with open(f, 'w') as fh:
        fh.write('// written by eca-llm before each pi run; do not edit\n'
                 'export default function (pi) { pi.registerMcpServer("aos", %s); }\n' % json.dumps(server))
    return ['-e', f]


def turn_argv(cli, flags, root, sid, system, last_file=None, add_dirs=(), stream=False):
    """One turn without a screen (the llm path). -> (argv, the prompt goes on stdin?, the session id to keep or None).
    sid '' = a new conversation (claude and pi: we name it; codex names its own thread, read back from its events).
    add_dirs: the folders of this round's pictures; claude is let read them (--add-dir; "Images to the CLI adapter" in
    aos-spec/agent/eca), none: no flag. stream (claude): stdin and stdout in stream-json, stdin kept open
    (ecallmstream.py), else one JSON result."""
    keep = None
    if cli == 'claude':
        argv = ['claude', '-p'] + (STREAM if stream else ['--output-format', 'json']) + flags + \
            (['--add-dir'] + list(add_dirs) if add_dirs else [])
        if root:
            if sid:
                argv += ['--resume', sid]
            else:
                keep = E.new_id()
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
        keep = sid or E.new_id()
        argv += ['--session-dir', os.path.join(E.eca_dir(root), 'pi-sessions'), '--session-id', keep]
        keep = None if sid else keep
    else:
        argv += ['--no-session']
    if system:
        argv += ['--append-system-prompt', system]
    return argv + mcp_argv(cli, root), False, keep


def screen_argv(cli, flags, root, sid, system, env=None):
    """The interactive CLI in the screen, on the same conversation as the llm path ("Same conversation" in aos-spec/agent/eca). -> (argv, the session
    id to keep or None). codex with no conversation yet: a new one that the llm path does not know (codex names it).
    A CLI in E.NO_SCREEN (agy) never comes here: eca open refuses it first (agenteca.eca_open). env: the llm line's --env."""
    keep = None
    if cli == 'claude':
        # the pictures of the agent are read from its own folder ("Images to the CLI adapter" in aos-spec/agent/eca): a Read
        # rule, not --add-dir (in the screen --add-dir stops on a question whether to trust that folder, seen with 2.1.345);
        # "//" = an absolute path
        media = os.path.join(root, 'agent', 'media')
        os.makedirs(media, exist_ok=True)
        argv = ['claude'] + flags + ['--allowedTools', f'Read(/{media}/**)']
        if sid and E.claude_saved(sid, env):
            argv += ['--resume', sid]
        elif sid:
            # the id is kept but Claude Code saved nothing under it (a screen left before the first words:
            # every later --resume died with "No conversation found"): the same id as a new conversation, as eca-llm does
            argv += ['--session-id', sid]
        else:
            keep = E.new_id()
            argv += ['--session-id', keep]
        if system:
            argv += ['--append-system-prompt', system]
        return argv + mcp_argv(cli, root), keep
    if cli == 'codex':
        argv = ['codex'] + (['resume', sid] if sid else []) + flags
        if system:
            argv += ['-c', 'developer_instructions=' + json.dumps(system, ensure_ascii=False)]
        return argv + mcp_argv(cli, root), None
    keep = sid or E.new_id()
    argv = ['pi', '--no-approve'] + flags + ['--session-dir', os.path.join(E.eca_dir(root), 'pi-sessions'),
                                              '--session-id', keep]
    if system:
        argv += ['--append-system-prompt', system]
    return argv + mcp_argv(cli, root), (None if sid else keep)
