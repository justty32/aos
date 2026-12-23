# ecaagy.py: eca-llm's agy path, one turn of the Antigravity CLI through its ACP server (`agy acp`, JSON-RPC on stdio).
# Off-screen rounds can accept more prompts through ecaagyjoin.py ("Joining a running turn" in aos-spec/agent/eca and its impl).
# The only way found to hand agy the agent's tools (aos-mcp as a client MCP server of the session; agy has no per-run
# MCP flag) and a system text (the session's _meta systemPrompt append); the conversation goes on by session/resume <id>.
# The system text goes with session/new and with every session/resume (agy 1.6.0: an append on resume replaces the
# session's text and it stays), so `agent system set` takes effect at the next round; an empty system on resume sends
# no _meta: an empty append does not clear agy's text either (agy 1.6.1, 12-19: the text given before stays), so after
# an empty `agent system set` agy keeps the last text it was given. A Windows agy under WSL gets the cwd as a Windows
# path (wslpath -w); given the Linux path it reads C:\home\... and says nothing. With an eca kernel in the line: behind aos-eca-run.
import json
import os
import queue
import subprocess
import tempfile
import threading

import ecalib as E
import ecallmrun as R
import ecallmslot as SL


def split_model(flags):
    """--model M (agy acp takes none: set by session/set_model) -> (M or '', the other flags for `agy acp`)."""
    rest, model, i = [], '', 0
    while i < len(flags):
        f = flags[i]
        if f == '--model' and i + 1 < len(flags):
            model, i = flags[i + 1], i + 2
        elif f.startswith('--model='):
            model, i = f.split('=', 1)[1], i + 1
        else:
            rest.append(f)
            i += 1
    return model, rest


def mcp_servers(root, exe):
    """aos-mcp for this agent. A Windows agy (a .exe run under WSL) starts the server through wsl.exe into this same
    distro (WSL_DISTRO_NAME, set by WSL); any other agy starts aos-mcp itself."""
    if not root:
        return []
    distro = os.environ.get('WSL_DISTRO_NAME', '')
    if distro and exe.lower().endswith('.exe'):
        return [{'name': 'aos', 'command': 'wsl.exe', 'args': ['-d', distro, '-e', E.AOS_MCP, root], 'env': []}]
    return [{'name': 'aos', 'command': E.AOS_MCP, 'args': [root], 'env': []}]


def agy_cwd(cwd, exe):
    """The cwd as agy should see it: for a Windows agy (a .exe run under WSL) the `wslpath -w` form; the cwd as given
    when it is not one, or when wslpath fails or is missing."""
    if not (os.environ.get('WSL_DISTRO_NAME', '') and exe.lower().endswith('.exe')):
        return cwd
    try:
        r = subprocess.run(['wslpath', '-w', cwd], capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError, ValueError):     # ValueError: output that is not UTF-8
        return cwd
    w = r.stdout[:-1] if r.stdout.endswith('\n') else r.stdout      # only its own newline: a blank may be the cwd's
    return w if r.returncode == 0 and w and '\n' not in w else cwd


def system_meta(system):
    """The session's system text as agy takes it on session/new and session/resume."""
    return {'antigravity': {'systemPrompt': {'append': system}}}


class Acp:
    def __init__(self, argv, env):
        # stderr into a file, not a pipe no one reads while the turn runs (a full pipe would stall agy)
        self.err = tempfile.TemporaryFile(mode='w+', encoding='utf-8', errors='replace')
        self.p = subprocess.Popen(SL.wrap('agy', argv), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=self.err, env=env, text=True, encoding='utf-8', errors='replace', bufsize=1)
        self.n = 0
        self.text = []
        self.usage = None
        self.q = queue.Queue()
        threading.Thread(target=self.pump, daemon=True).start()

    def pump(self):
        """Queue stdout messages in order and put None at the end of the stream."""
        try:
            with self.p.stdout as stream:
                for line in stream:
                    try:
                        m = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(m, dict):
                        self.q.put(m)
        finally:
            self.q.put(None)

    def send(self, obj):
        self.p.stdin.write(json.dumps(obj, ensure_ascii=False) + '\n')
        self.p.stdin.flush()

    def request(self, method, params):
        """Send a request and return its id without waiting for a reply."""
        self.n += 1
        self.send({'jsonrpc': '2.0', 'id': self.n, 'method': method, 'params': params})
        return self.n

    def handle(self, m):
        """Return a response dict; handle requests and updates without returning a response."""
        if 'id' in m and 'method' not in m:
            return m
        if m.get('method') == 'session/request_permission':
            self.permit(m)
        elif m.get('method') == 'session/update':
            u = (m.get('params') or {}).get('update') or {}
            if u.get('sessionUpdate') == 'agent_message_chunk':
                c = u.get('content') or {}
                if c.get('type') == 'text':
                    self.text.append(c.get('text') or '')
        elif 'id' in m and 'method' in m:      # a request we do not serve: say so, agy goes on
            self.send({'jsonrpc': '2.0', 'id': m['id'], 'error': {'code': -32601, 'message': 'not supported'}})
        return None

    def call(self, method, params):
        """-> the result dict; raises RuntimeError on an error answer or when agy ends first."""
        i = self.request(method, params)
        while True:
            m = self.q.get()
            if m is None:
                raise RuntimeError(f'agy acp ended during {method}')
            response = self.handle(m)
            if response is None or response.get('id') != i:
                continue
            if 'error' in response:
                raise RuntimeError(f'{method}: {json.dumps(response["error"], ensure_ascii=False)[:500]}')
            return response.get('result') or {}

    def permit(self, m):
        """When agy asks: every tool is let run once, the aos tools (aos-mcp) and agy's own (run_command, write_file, ...)
        alike, as a Claude Code eca runs with its permissions skipped. A refusal made agy cancel the whole round and
        leave no answer (12-19, argon). Only the *_once options: never a lasting grant kept by agy."""
        prm = m.get('params') or {}
        opts = prm.get('options') or []
        want = 'allow_once'
        pick = next((o for o in opts if o.get('kind') == want), None)
        if pick:
            out = {'outcome': 'selected', 'optionId': pick.get('optionId')}
        else:
            out = {'outcome': 'cancelled'}
        self.send({'jsonrpc': '2.0', 'id': m['id'], 'result': {'outcome': out}})

    def close(self):
        try:
            self.p.stdin.close()
        except OSError:
            pass
        try:
            self.p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.p.kill()
            self.p.wait()
        try:
            self.err.seek(0)
            return self.err.read()
        except OSError:
            return ''
        finally:
            self.err.close()


def turn(exe, flags, root, sid, system, text, env, join=False):
    """One turn. -> (rc, answer or English reason, session id to keep or '', usage dict or None, usage rows).
    Usage rows are (the time.time() it came, usage dict) in response order; None for a non-joined call.
    sid '' = a new session (its id is kept, when root); root '' = no tools, the session not kept."""
    model, rest = split_model(flags)
    R.end_staying(root, 'the llm is agy now')      # not through R.spawn: agy is started here
    try:
        a = Acp([exe, 'acp'] + rest, env)
    except OSError as e:
        return 1, f'cannot run agy: {e}', '', None, []
    try:
        a.call('initialize', {'protocolVersion': 1, 'clientCapabilities': {}})
        params = {'cwd': agy_cwd(os.getcwd(), exe), 'mcpServers': mcp_servers(root, exe)}
        if system:
            params['_meta'] = system_meta(system)
        if sid:
            a.call('session/resume', dict(params, sessionId=sid))
        else:
            sid = a.call('session/new', params).get('sessionId') or ''
            if not sid:
                return 1, 'agy acp gave no session id', '', None, []
        if model:
            a.call('session/set_model', {'sessionId': sid, 'modelId': model})
        if join and root:
            from ecaagyjoin import join_prompt
            stop, usage, usage_rows = join_prompt(a, sid, text, root)
        else:
            r = a.call('session/prompt', {'sessionId': sid, 'prompt': [{'type': 'text', 'text': text}]})
            stop, usage = r.get('stopReason'), r.get('usage')
            usage_rows = [(None, usage)] if isinstance(usage, dict) else []
    except (RuntimeError, OSError) as e:
        err = a.close()
        why = SL.refused(a.p.returncode, err)      # no slot at the eca kernel: agy never started
        if why:
            return 1, why, '', None, []
        tail = ' | '.join([x for x in err.strip().splitlines() if x.strip()][-4:])[:800]
        return 1, f'agy: {e}' + (f' ({tail})' if tail else ''), '', None, []
    a.close()
    if stop not in ('end_turn', None):
        return 1, f'agy stopped the turn: {stop}', sid if root else '', usage, usage_rows
    return 0, ''.join(a.text).strip(), sid if root else '', usage, usage_rows
