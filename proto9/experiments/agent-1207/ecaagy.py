# ecaagy.py: eca-llm's agy path, one turn of the Antigravity CLI through its ACP server (`agy acp`, JSON-RPC on stdio).
# The only way found to hand agy the agent's tools (aos-mcp as a client MCP server of the session; agy has no per-run
# MCP flag) and a system text (the session's _meta systemPrompt append); the conversation goes on by session/resume <id>.
import json
import os
import subprocess
import tempfile

import ecalib as E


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


class Acp:
    def __init__(self, argv, env):
        # stderr into a file, not a pipe no one reads while the turn runs (a full pipe would stall agy)
        self.err = tempfile.TemporaryFile(mode='w+', encoding='utf-8', errors='replace')
        self.p = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.err,
                                  env=env, text=True, encoding='utf-8', errors='replace', bufsize=1)
        self.n = 0
        self.text = []
        self.usage = None

    def send(self, obj):
        self.p.stdin.write(json.dumps(obj, ensure_ascii=False) + '\n')
        self.p.stdin.flush()

    def call(self, method, params):
        """-> the result dict; raises RuntimeError on an error answer or when agy ends first."""
        self.n += 1
        i = self.n
        self.send({'jsonrpc': '2.0', 'id': i, 'method': method, 'params': params})
        for line in self.p.stdout:
            try:
                m = json.loads(line)
            except ValueError:
                continue
            if not isinstance(m, dict):
                continue
            if m.get('id') == i and 'method' not in m:
                if 'error' in m:
                    raise RuntimeError(f'{method}: {json.dumps(m["error"], ensure_ascii=False)[:500]}')
                return m.get('result') or {}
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
        raise RuntimeError(f'agy acp ended during {method}')

    def permit(self, m):
        """When agy asks: the agent's own tools (aos-mcp) are let run once, as claude's --allowedTools mcp__aos; anything
        else it asks about is rejected once (what agy runs without asking is not seen here; its own flags decide that).
        Only the *_once options: never a lasting grant or refusal kept by agy."""
        prm = m.get('params') or {}
        tc = prm.get('toolCall') or {}
        raw = tc.get('rawInput') or tc.get('args') or {}
        ours = tc.get('name') == 'call_mcp_tool' and isinstance(raw, dict) and raw.get('ServerName') == 'aos'
        opts = prm.get('options') or []
        want = 'allow_once' if ours else 'reject_once'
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


def turn(exe, flags, root, sid, system, text, env):
    """One turn. -> (rc, the answer text or the English reason, the session id to keep or '', usage dict or None).
    sid '' = a new session (its id is kept, when root); root '' = no tools, the session not kept."""
    model, rest = split_model(flags)
    try:
        a = Acp([exe, 'acp'] + rest, env)
    except OSError as e:
        return 1, f'cannot run agy: {e}', '', None
    try:
        a.call('initialize', {'protocolVersion': 1, 'clientCapabilities': {}})
        cwd, srv = os.getcwd(), mcp_servers(root, exe)
        if sid:
            a.call('session/resume', {'sessionId': sid, 'cwd': cwd, 'mcpServers': srv})
        else:
            params = {'cwd': cwd, 'mcpServers': srv}
            if system:
                params['_meta'] = {'antigravity': {'systemPrompt': {'append': system}}}
            sid = a.call('session/new', params).get('sessionId') or ''
            if not sid:
                return 1, 'agy acp gave no session id', '', None
        if model:
            a.call('session/set_model', {'sessionId': sid, 'modelId': model})
        r = a.call('session/prompt', {'sessionId': sid, 'prompt': [{'type': 'text', 'text': text}]})
    except (RuntimeError, OSError) as e:
        err = a.close()
        tail = ' | '.join([x for x in err.strip().splitlines() if x.strip()][-4:])[:800]
        return 1, f'agy: {e}' + (f' ({tail})' if tail else ''), '', None
    a.close()
    stop = r.get('stopReason')
    if stop not in ('end_turn', None):
        return 1, f'agy stopped the turn: {stop}', sid if root else '', r.get('usage')
    return 0, ''.join(a.text).strip(), sid if root else '', r.get('usage')
