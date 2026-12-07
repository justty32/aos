# agent.py: the running agent of the agent-1207 prototype (agent spec, running body v0.1.0-v0.1.6, on top of proc v0.1.0) -- one process serving BODY/.sock and writing BODY/state; also loads an agent source folder (source v0.1.3) and runs in-process for a one-shot `S agent ask`.
import copy, json, os, re, signal, sys, threading, time

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import aoslib as L

HERE = os.path.dirname(os.path.realpath(__file__))
EVENTS = ['received', 'done', 'tool', 'llm_failed', 'status', 'before_received', 'before_tool', 'before_llm']
EVENT_RE = re.compile(r'^[A-Za-z0-9_-]+$')
GOAL_HOOK = os.path.join(HERE, 'builtin', 'goal_nag')
GOAL_TOOL = os.path.join(HERE, 'builtin', 'goal_done')
LLM_TIMEOUT, TOOL_TIMEOUT, HOOK_TIMEOUT = 300, 300, 60
GOAL_LIMIT = 10


def log(msg):
    sys.stderr.write(f'agent[{os.getpid()}] {msg}\n')
    sys.stderr.flush()


def check_event(ev):
    if not EVENT_RE.match(ev or ''):
        return f'bad event id "{ev}": only letters, digits, _ and -'
    if ev == 'ls':
        return 'an event cannot be called "ls"'
    if ev not in EVENTS:
        return f'unknown event "{ev}"; known: {" ".join(EVENTS)}'
    return None


# ---------- the source folder (source v0.1.3) ----------

def load_source(S):
    """Defaults of a source folder S: S/agent/{llm,system,tools/,hooks/<event>/{notify,blockable}/}. Warnings go to stderr."""
    ad = os.path.join(S, 'agent')
    d = {'llm_line': '', 'llm': [], 'system': '', 'history': [], 'tools': {}, 'hooks': {}}
    p, raw, _ = L.read_named(ad, 'llm')
    if p:
        lines = raw.strip().splitlines()
        d['llm_line'] = lines[0].strip() if lines else ''
        parts = d['llm_line'].split()
        if parts:          # a relative llm path is taken from the folder the llm file is in (S/agent/)
            path = parts[0] if os.path.isabs(parts[0]) else os.path.normpath(os.path.join(ad, parts[0]))
            d['llm'] = [path] + parts[1:]
    _, raw, entries = L.read_named(ad, 'system')
    if entries is not None:   # role JSON: role "system" -> the system text, the others -> the starting history
        d['system'] = '\n'.join(e['text'] for e in entries if e['role'] == 'system')
        d['history'] = [{'role': e['role'], 'text': e['text']} for e in entries if e['role'] != 'system']
    else:
        d['system'] = raw
    td_dir = os.path.join(ad, 'tools')
    for n in sorted(os.listdir(td_dir)) if os.path.isdir(td_dir) else []:
        if n.startswith('.'):
            continue
        path = os.path.join(td_dir, n)
        try:
            name = L.read_tooldef(path)['name']
        except ValueError as e:
            log(f'source tool skipped: {e}')
            continue
        if name in d['tools']:
            log(f'source tool skipped: {path}: name "{name}" already taken')
            continue
        d['tools'][name] = path
    hd = os.path.join(ad, 'hooks')
    for ev in sorted(os.listdir(hd)) if os.path.isdir(hd) else []:
        bad = check_event(ev)
        if bad:
            log(f'source hooks skipped: {bad}')
            continue
        for kind in ('notify', 'blockable'):
            kd = os.path.join(hd, ev, kind)
            if not os.path.isdir(kd):
                continue
            if kind == 'blockable' and not ev.startswith('before_'):
                log(f'source hooks skipped: {kd}: only before_ events can be blockable')
                continue
            for n in sorted(os.listdir(kd)):
                if not n.startswith('.'):
                    d['hooks'].setdefault(ev, {})[n] = {'target': os.path.join(kd, n), 'blockable': kind == 'blockable',
                                                       'timeout': HOOK_TIMEOUT}
    return d


def hook_lines(hooks, all_=False, event=None):
    out = []
    for ev in sorted(hooks):
        hs = hooks[ev]
        if event is not None and ev != event:
            continue
        if not hs:
            continue
        if event is None and not all_:
            out.append(f'{ev}\t{len(hs)}')
            continue
        for n, h in hs.items():
            kind = 'blockable' if h['blockable'] else 'notify'
            out.append(f'{n}\t{kind}\t{h["target"]}' if event is not None else f'{ev}\t{n}\t{kind}\t{h["target"]}')
    return ''.join(x + '\n' for x in out)


def tool_lines(tools):
    out = ''
    for name, path in tools.items():
        try:
            desc = L.read_tooldef(path)['description']
        except ValueError as e:
            desc = f'(broken: {e})'
        out += f'{name}\t{" ".join(desc.split())}\n'
    return out


def tool_get(tools, name):
    if name not in tools:
        return 1, f'no tool named "{name}"\n'
    try:
        td = L.read_tooldef(tools[name])
    except ValueError as e:
        return 1, f'{e}\n'
    td['name'] = name
    return 0, json.dumps(td, ensure_ascii=False, indent=2) + '\n'


def parse_range(spec, n):
    """N, A-B or A- (1-based) -> list of 0-based indexes; raises UsageError."""
    m = re.fullmatch(r'(\d+)(?:(-)(\d*))?', spec or '')
    if not m:
        raise L.UsageError(f'bad range "{spec}": use N, A-B or A-')
    a = int(m.group(1))
    b = a if not m.group(2) else (int(m.group(3)) if m.group(3) else n)
    if a < 1 or b > n or a > b:
        raise L.UsageError(f'range "{spec}" is outside 1-{n}')
    return list(range(a - 1, b))


def read_text(words, stdin):
    if words:
        return ' '.join(words)
    return stdin.read().decode('utf-8', 'replace').rstrip('\n') if stdin is not None else ''


# ---------- the running agent ----------

class Agent:
    def __init__(self, body=None, src=''):
        self.body, self.src = body, src
        self.cv = threading.Condition(threading.RLock())
        self.llm, self.system, self.history = [], '', []
        self.tools, self.hooks = {}, {}
        self.goal = None
        self.inbox, self.answers, self.known = [], {}, set()
        self.round = None
        self.n = 0
        self.paused = self.stopping = self.gate_waiting = False
        self.state = None
        self.children = set()
        self.hook_threads = []
        self.update_state()

    def apply_source(self, d):
        self.llm, self.system = list(d['llm']), d['system']
        self.history = copy.deepcopy(d['history'])
        self.tools = dict(d['tools'])
        self.hooks = copy.deepcopy(d['hooks'])

    # ----- state (proc v0.1.0 #2, agent v0.1.1 #2) -----
    def update_state(self):
        with self.cv:
            if self.stopping:
                s = 'stopping'
            elif self.paused and (self.round is None or self.gate_waiting):
                s = 'paused'
            elif self.round is not None:
                s = 'busy'
            else:
                s = 'idle'
            if s == self.state:
                return
            old, self.state = self.state, s
            if self.body:
                tmp = os.path.join(self.body, '.state.tmp')
                with open(tmp, 'w') as fh:
                    fh.write(s + '\n')
                os.replace(tmp, os.path.join(self.body, 'state'))
        if old is not None:
            self.fire('status', {'from': old, 'to': s})

    # ----- hooks (v0.1.5) -----
    def _hooks(self, event, blockable):
        with self.cv:
            return [(n, dict(h)) for n, h in self.hooks.get(event, {}).items() if h['blockable'] == blockable]

    def fire(self, event, data):
        ev = json.dumps({'event': event, 'agent': self.body, **data}, ensure_ascii=False).encode()
        for n, h in self._hooks(event, False):
            t = threading.Thread(target=L.call_capture, args=(h['target'], [], ev),
                                 kwargs={'timeout': h['timeout'], 'procs': self.children}, daemon=True)
            t.start()
            self.hook_threads.append(t)

    def gate(self, event, data):
        """Fire the notify hooks, then run the blockable ones in order; the first non-0 (or crash, or timeout) blocks. Returns the reason or None."""
        self.fire(event, data)
        ev = json.dumps({'event': event, 'agent': self.body, **data}, ensure_ascii=False).encode()
        for n, h in self._hooks(event, True):
            rc, out = L.call_capture(h['target'], [], ev, timeout=h['timeout'], procs=self.children)
            if rc != 0:
                return out.strip() or f'blocked by hook {n} (exit {rc})'
        return None

    # ----- talking (v0.1.0) -----
    def say(self, text, queue=False):
        if self.stopping:
            return 1, 'agent is stopping'
        reason = self.gate('before_received', {'text': text, 'queue': queue})
        if reason is not None:
            return 1, reason
        with self.cv:
            self.n += 1
            mid = f'm{self.n}'
            self.inbox.append({'id': mid, 'text': text, 'queue': queue})
            self.known.add(mid)
            self.cv.notify_all()
        self.fire('received', {'id': mid, 'text': text, 'queue': queue})
        return 0, mid

    def listen(self, mid):
        with self.cv:
            if mid not in self.known:
                return 2, f'unknown id "{mid}"'
            while mid not in self.answers:
                self.cv.wait()
            return self.answers[mid]

    # ----- the loop -----
    def loop(self):
        while True:
            with self.cv:
                while not self.stopping and (not self.inbox or self.paused):
                    self.cv.wait()
                if self.stopping:
                    break
                m = self.inbox.pop(0)
                r = {'ids': [m['id']], 'cancel': threading.Event(), 'tools_used': 0, 'added': []}
                self.round = r
                self.add(r, {'role': 'user', 'text': m['text']})
            self.update_state()
            try:
                self.run_round(r)
            except Exception as e:
                log(f'round failed: {e!r}')
                self.finish(r, 1, f'internal error: {e!r}')
        with self.cv:
            for m in self.inbox:
                self.answers[m['id']] = (1, 'agent stopped')
            self.inbox.clear()
            self.cv.notify_all()

    def add(self, r, e):
        self.history.append(e)
        r['added'].append(e)

    def step(self, r, absorb):
        """Between two steps: wait while paused; before asking the model, take in the new non-queued messages. False = drop this round."""
        with self.cv:
            while self.paused and not r['cancel'].is_set() and not self.stopping:
                self.gate_waiting = True
                self.update_state()
                self.cv.wait()
            self.gate_waiting = False
            if absorb and not r['cancel'].is_set():
                keep = []
                for m in self.inbox:
                    if m['queue']:
                        keep.append(m)
                    else:
                        r['ids'].append(m['id'])
                        self.add(r, {'role': 'user', 'text': m['text']})
                self.inbox[:] = keep
        self.update_state()
        return not (r['cancel'].is_set() or self.stopping)

    def tooldefs(self):
        with self.cv:
            items = list(self.tools.items())
        out = []
        for name, path in items:
            try:
                td = L.read_tooldef(path)
            except ValueError as e:
                log(f'tool "{name}" left out: {e}')
                continue
            td['name'] = name
            out.append(td)
        return out

    def run_round(self, r):
        while True:
            if not self.step(r, True):
                return self.finish(r, 1, 'cancelled')
            with self.cv:
                n = len(self.history)
            reason = self.gate('before_llm', {'history_len': n})
            if reason is not None:
                return self.finish(r, 1, f'blocked before llm: {reason}')
            with self.cv:
                llm = list(self.llm)
            if not llm:
                self.fire('llm_failed', {'exit': None, 'reason': 'no llm set'})
                return self.finish(r, 1, 'llm failed: no llm set')
            tools = self.tooldefs()
            with self.cv:
                req = {'system': self.system, 'history': copy.deepcopy(self.history), 'tools': tools}
            rc, out = L.call_capture(llm[0], llm[1:], json.dumps(req, ensure_ascii=False).encode(), timeout=LLM_TIMEOUT,
                                     cancel=r['cancel'], procs=self.children)
            if r['cancel'].is_set() or self.stopping:
                return self.finish(r, 1, 'cancelled')
            reply = None
            if rc == 0:
                try:
                    reply = json.loads(out)
                except ValueError:
                    pass
                if not isinstance(reply, dict) or not isinstance(reply.get('text', ''), str) \
                        or not isinstance(reply.get('calls') or [], list):
                    reply, out = None, f'llm reply is not {{"text", "calls"}} JSON: {out.strip()[:200]}'
            if reply is None:
                reason = out.strip() or f'exit {rc}'
                self.fire('llm_failed', {'exit': rc, 'reason': reason})
                return self.finish(r, 1, f'llm failed: {reason}')
            calls = reply.get('calls') or []
            entry = {'role': 'assistant', 'text': reply.get('text', '')}
            if calls:
                entry['calls'] = calls
            with self.cv:
                self.add(r, entry)
            if not calls:
                return self.finish(r, 0, entry['text'])
            for c in calls:
                if not self.step(r, False):
                    return self.finish(r, 1, 'cancelled')
                name = c.get('name') if isinstance(c, dict) else None
                text, ok = self.run_tool(r, c if isinstance(c, dict) else {})
                if r['cancel'].is_set() or self.stopping:
                    return self.finish(r, 1, 'cancelled')
                with self.cv:
                    self.add(r, {'role': 'tool', 'id': c.get('id', '') if isinstance(c, dict) else '',
                                         'name': name, 'ok': ok, 'text': text})

    def run_tool(self, r, c):
        name, args, cid = c.get('name'), c.get('args', {}), c.get('id', '')
        with self.cv:
            path = self.tools.get(name)
        if not path:
            return f'error: no tool named "{name}"', False
        try:
            td = L.read_tooldef(path)
        except ValueError as e:
            return f'error: {e}', False
        errs = L.validate(args, td.get('inputSchema'))
        if errs:   # v0.1.4: not run; the error goes back to the model as the result
            return 'invalid arguments: ' + '; '.join(errs), False
        reason = self.gate('before_tool', {'name': name, 'args': args, 'id': cid})
        if reason is not None:
            return f'blocked: {reason}', False
        env = dict(os.environ)
        if self.body:
            env['AGENT_BODY'] = self.body
        rc, out = L.call_capture(path, [], json.dumps(args, ensure_ascii=False).encode(), timeout=TOOL_TIMEOUT,
                                 cancel=r['cancel'], env=env, procs=self.children)
        r['tools_used'] += 1
        ok = rc == 0
        text = out.rstrip('\n') if ok else f'error (exit {rc}): {out.rstrip()}'
        self.fire('tool', {'name': name, 'args': args, 'id': cid, 'ok': ok, 'exit': rc, 'result': text})
        return text, ok

    def finish(self, r, rc, text):
        with self.cv:
            if rc and r['cancel'].is_set():   # cancel drops the round: what it put in the history goes too (our reading)
                ids = {id(e) for e in r['added']}
                self.history[:] = [e for e in self.history if id(e) not in ids]
            for i in r['ids']:
                self.answers[i] = (rc, text)
            if self.round is r:
                self.round = None
            pending = len(self.inbox)
            self.cv.notify_all()
        self.update_state()
        if rc == 0:
            self.fire('done', {'ids': r['ids'], 'answer': text, 'tools_used': r['tools_used'], 'pending': pending})

    # ----- ctl (proc v0.1.0 #1, agent v0.1.1 #1) -----
    def stop(self):
        with self.cv:
            if self.stopping:
                return
            self.stopping = True
            if self.round:
                self.round['cancel'].set()
            self.cv.notify_all()
        self.update_state()

    def kill_children(self):
        for p in list(self.children):
            L.killpg(p)

    def ctl(self, what):
        with self.cv:
            if what == 'pause':
                self.paused = True
            elif what == 'resume':
                self.paused = False
            elif what == 'cancel':
                if self.round is None:
                    return 1, 'nothing to cancel'
                self.round['cancel'].set()
            self.cv.notify_all()
        if what == 'stop':
            self.stop()
        self.update_state()
        return 0, ''

    # ----- goal (v0.1.6) -----
    def goal_text(self):
        g = self.goal
        return '' if not g else f'status: {g["status"]}\nreminders: {g["count"]}\ngoal: {g["text"]}\n'

    def goal_set(self, text):
        with self.cv:
            self.goal = {'status': 'active', 'text': text, 'count': 0}
            hs = self.hooks.setdefault('done', {})
            if 'goal' not in hs:
                hs['goal'] = {'target': GOAL_HOOK, 'blockable': False, 'timeout': HOOK_TIMEOUT}
            if 'goal_done' not in self.tools:
                self.tools['goal_done'] = GOAL_TOOL

    def goal_clear(self):
        with self.cv:
            self.goal = None
            hs = self.hooks.get('done', {})
            if hs.get('goal', {}).get('target') == GOAL_HOOK:   # only take away what goal set put there
                del hs['goal']
            if not hs:
                self.hooks.pop('done', None)
            if self.tools.get('goal_done') == GOAL_TOOL:
                del self.tools['goal_done']

    def goal_remind(self, ev):
        with self.cv:
            g = self.goal
            if not g or g['status'] != 'active' or self.inbox or ev.get('pending') or self.stopping:
                return 0, ''
            if ev.get('tools_used'):
                g['count'] = 0
            if g['count'] >= GOAL_LIMIT:
                g['status'] = 'paused'
                msg = f'goal paused after {GOAL_LIMIT} reminders without progress: {g["text"]}'
            else:
                g['count'] += 1
                msg = f'goal: {g["text"]} (reminder {g["count"]})'
        rc, mid = self.say(msg)
        return rc, mid

    # ----- the calls -----
    def handle(self, argv, stdin, out):
        if not argv:
            raise L.UsageError('usage: ctl stop|pause|resume|cancel | state | status | src | agent ...')
        head, rest = argv[0], argv[1:]
        if head == 'ctl':
            return self.h_ctl(rest, out)
        if head in ('state', 'status'):
            out.write(self.state + '\n')
            return 0
        if head == 'src':
            out.write(self.src + '\n')
            return 0
        if head == 'agent':
            return self.h_agent(rest, stdin, out)
        raise L.UsageError(f'unknown command "{head}"; known: ctl state status src agent')

    def h_ctl(self, argv, out):
        if len(argv) != 1 or argv[0] not in ('stop', 'pause', 'resume', 'cancel'):
            raise L.UsageError('usage: ctl stop|pause|resume|cancel')
        rc, msg = self.ctl(argv[0])
        if msg:
            out.write(msg + '\n')
        return rc

    def h_agent(self, argv, stdin, out):
        if not argv:
            raise L.UsageError('usage: agent say|ask|listen|chat|ctl|status|history|system|llm|tools|hook|goal ...')
        sub, rest = argv[0], argv[1:]
        if sub in ('say', 'ask'):
            p = L.AP(f'agent {sub}')
            p.add_argument('--queue', action='store_true')
            p.add_argument('text', nargs='*')
            a = p.parse_args(rest)
            text = read_text(a.text, stdin)
            if not text.strip():
                raise L.UsageError(f'agent {sub}: empty message (give it in argv or on stdin)')
            rc, mid = self.say(text, a.queue)
            if rc or sub == 'say':
                out.write(mid + '\n')
                return rc
            rc, ans = self.listen(mid)
            out.write(ans + '\n')
            return rc
        if sub == 'listen':
            if len(rest) != 1:
                raise L.UsageError('usage: agent listen <id>')
            rc, ans = self.listen(rest[0])
            out.write(ans + '\n')
            return rc
        if sub == 'chat':
            for line in stdin:
                text = line.decode('utf-8', 'replace').strip()
                if not text:
                    continue
                rc, mid = self.say(text)
                if rc:
                    out.write(f'(refused: {mid})\n')
                    continue
                rc, ans = self.listen(mid)
                out.write(ans + '\n')
            return 0
        if sub == 'ctl':
            return self.h_ctl(rest, out)
        if sub in ('status', 'state'):
            out.write(self.state + '\n')
            return 0
        if sub == 'history':
            return self.h_history(rest, stdin, out)
        if sub == 'system':
            if not rest:
                with self.cv:
                    s = self.system
                out.write(s if not s or s.endswith('\n') else s + '\n')
                return 0
            if rest == ['set']:
                text = stdin.read().decode('utf-8', 'replace')
                with self.cv:
                    self.system = text
                return 0
            raise L.UsageError('usage: agent system [set]')
        if sub == 'llm':
            if not rest:
                with self.cv:
                    out.write(' '.join(self.llm) + '\n')
                return 0
            if rest[0] == 'set' and len(rest) >= 2:   # everything after the path is kept as the llm's own argv (not parsed here)
                path = os.path.abspath(rest[1])
                if not L.resolve(path, []):
                    out.write(f'cannot call {path}\n')
                    return 1
                with self.cv:
                    self.llm = [path] + rest[2:]
                return 0
            raise L.UsageError('usage: agent llm [set <path> [args...]]')
        if sub == 'tools':
            return self.h_tools(rest, out)
        if sub == 'hook':
            return self.h_hook(rest, out)
        if sub == 'goal':
            return self.h_goal(rest, stdin, out)
        raise L.UsageError(f'agent: unknown command "{sub}"')

    def h_history(self, argv, stdin, out):
        if not argv:
            raise L.UsageError('usage: agent history ls|append|rm|set|summarize ...')
        sub, rest = argv[0], argv[1:]
        if sub == 'ls':
            p = L.AP('agent history ls')
            p.add_argument('range', nargs='?')
            p.add_argument('-a', '--all', action='store_true')
            p.add_argument('-n', type=int)
            p.add_argument('-l', '--long', action='store_true')
            p.add_argument('-j', '--json', action='store_true')
            p.add_argument('--tools', choices=['skip', 'brief', 'full'], default='brief')
            a = p.parse_args(rest)
            with self.cv:
                h = copy.deepcopy(self.history)
            if a.range:
                idx = parse_range(a.range, len(h))
            elif a.all:
                idx = list(range(len(h)))
            else:
                k = 20 if a.n is None else max(a.n, 0)
                idx = list(range(max(len(h) - k, 0), len(h)))
            for i in idx:
                e = h[i]
                calls = e.get('calls') or []
                if a.tools == 'skip' and (e['role'] == 'tool' or (calls and not e.get('text'))):
                    continue
                if a.json:
                    if a.tools == 'skip':
                        e.pop('calls', None)
                    out.write(json.dumps(e, ensure_ascii=False) + '\n')
                    continue
                t = e.get('text', '')
                if e['role'] == 'tool' and a.tools == 'brief':
                    t = f'{e.get("name") or e.get("id")}: {"ok" if e.get("ok", True) else "failed"}'
                elif calls and a.tools == 'brief':
                    t = (t + ' ' if t else '') + '[call ' + ', '.join(str(c.get('name')) for c in calls) + ']'
                elif calls and a.tools == 'full':
                    t = (t + ' ' if t else '') + 'calls=' + json.dumps(calls, ensure_ascii=False)
                t = t.replace('\\', '\\\\').replace('\n', '\\n').replace('\t', '\\t')
                if not a.long and len(t) > 200:
                    t = t[:200] + '...'
                out.write(f'{i + 1}\t{e["role"]}\t{t}\n')
            return 0
        if sub == 'append':
            p = L.AP('agent history append')
            p.add_argument('--role', choices=['user', 'assistant', 'tool'], default='user')
            p.add_argument('--id', default='')
            a = p.parse_args(rest)
            e = {'role': a.role, 'text': stdin.read().decode('utf-8', 'replace').rstrip('\n')}
            if a.role == 'tool':
                e['id'] = a.id
            with self.cv:
                self.history.append(e)
                out.write(f'{len(self.history)}\n')
            return 0
        if sub == 'rm':
            if len(rest) != 1:
                raise L.UsageError('usage: agent history rm <range>')
            with self.cv:
                idx = parse_range(rest[0], len(self.history))
                del self.history[idx[0]:idx[-1] + 1]
            return 0
        if sub == 'set':
            if len(rest) != 1:
                raise L.UsageError('usage: agent history set <n>')
            text = stdin.read().decode('utf-8', 'replace').rstrip('\n')
            with self.cv:
                i = parse_range(rest[0], len(self.history))
                if len(i) != 1:
                    raise L.UsageError('agent history set takes one line number')
                self.history[i[0]]['text'] = text
            return 0
        if sub == 'summarize':
            p = L.AP('agent history summarize')
            p.add_argument('--role', choices=['user', 'assistant'], default='user')
            p.add_argument('range')
            a = p.parse_args(rest)
            text = stdin.read().decode('utf-8', 'replace').rstrip('\n')
            with self.cv:
                idx = parse_range(a.range, len(self.history))
                self.history[idx[0]:idx[-1] + 1] = [{'role': a.role, 'text': text}]
            return 0
        raise L.UsageError(f'agent history: unknown command "{sub}"')

    def h_tools(self, argv, out):
        if not argv:
            raise L.UsageError('usage: agent tools add|rm|ls|get ...')
        sub, rest = argv[0], argv[1:]
        if sub == 'ls':
            with self.cv:
                tools = dict(self.tools)
            out.write(tool_lines(tools))
            return 0
        if sub == 'get':
            if len(rest) != 1:
                raise L.UsageError('usage: agent tools get <name>')
            with self.cv:
                tools = dict(self.tools)
            rc, text = tool_get(tools, rest[0])
            out.write(text)
            return rc
        if sub == 'add':
            p = L.AP('agent tools add')
            p.add_argument('--name')
            p.add_argument('target')
            a = p.parse_args(rest)
            path = os.path.abspath(a.target)
            try:
                td = L.read_tooldef(path)
            except ValueError as e:
                out.write(f'not a tool (tooldef v0.1.0): {e}\n')
                return 1
            name = a.name or td['name']
            with self.cv:
                if name in self.tools:
                    out.write(f'name "{name}" is taken (use --name)\n')
                    return 1
                self.tools[name] = path
            out.write(name + '\n')
            return 0
        if sub == 'rm':
            if len(rest) != 1:
                raise L.UsageError('usage: agent tools rm <name>')
            with self.cv:
                if rest[0] not in self.tools:
                    out.write(f'no tool named "{rest[0]}"\n')
                    return 1
                del self.tools[rest[0]]
            return 0
        raise L.UsageError(f'agent tools: unknown command "{sub}"')

    def h_hook(self, argv, out):
        if not argv:
            raise L.UsageError('usage: agent hook ls [-a] | agent hook <event> add|rm|ls ...')
        if argv[0] == 'ls':
            p = L.AP('agent hook ls')
            p.add_argument('-a', '--all', action='store_true')
            a = p.parse_args(argv[1:])
            with self.cv:
                out.write(hook_lines(self.hooks, a.all))
            return 0
        ev, rest = argv[0], argv[1:]
        bad = check_event(ev)
        if bad:
            out.write(bad + '\n')
            return 2
        if not rest:
            raise L.UsageError(f'usage: agent hook {ev} add|rm|ls ...')
        sub, rest = rest[0], rest[1:]
        if sub == 'ls':
            with self.cv:
                out.write(hook_lines(self.hooks, event=ev))
            return 0
        if sub == 'add':
            p = L.AP(f'agent hook {ev} add')
            p.add_argument('-b', '--blockable', action='store_true')
            p.add_argument('-t', '--timeout', type=float, default=HOOK_TIMEOUT)
            p.add_argument('--name')
            p.add_argument('target')
            a = p.parse_args(rest)
            if a.blockable and not ev.startswith('before_'):
                out.write(f'only before_ events can take a blockable hook, not "{ev}"\n')
                return 1
            path = os.path.abspath(a.target)
            if not L.resolve(path, []):
                out.write(f'cannot call {path}\n')
                return 1
            name = a.name or os.path.basename(path)
            with self.cv:
                hs = self.hooks.setdefault(ev, {})
                if name in hs:
                    out.write(f'hook "{name}" is already on {ev} (use --name)\n')
                    return 1
                hs[name] = {'target': path, 'blockable': a.blockable, 'timeout': a.timeout}
            out.write(name + '\n')
            return 0
        if sub == 'rm':
            if len(rest) != 1:
                raise L.UsageError(f'usage: agent hook {ev} rm <name>')
            with self.cv:
                hs = self.hooks.get(ev, {})
                if rest[0] not in hs:
                    out.write(f'no hook "{rest[0]}" on {ev}\n')
                    return 1
                del hs[rest[0]]
                if not hs:
                    self.hooks.pop(ev, None)
            return 0
        raise L.UsageError(f'agent hook {ev}: unknown command "{sub}"')

    def h_goal(self, argv, stdin, out):
        if not argv:
            with self.cv:
                out.write(self.goal_text())
            return 0
        sub, rest = argv[0], argv[1:]
        if sub == 'set':
            text = read_text(rest, stdin)
            if not text.strip():
                raise L.UsageError('agent goal set: empty goal')
            self.goal_set(text)
            return 0
        if sub == 'done':
            with self.cv:
                if not self.goal:
                    out.write('no goal\n')
                    return 1
                self.goal['status'] = 'done'
            return 0
        if sub == 'clear':
            self.goal_clear()
            return 0
        if sub == 'remind':     # our own, internal: what the goal hook calls on "done"
            try:
                ev = json.loads(stdin.read() or b'{}')
            except ValueError:
                ev = {}
            rc, msg = self.goal_remind(ev if isinstance(ev, dict) else {})
            if msg:
                out.write(msg + '\n')
            return rc
        raise L.UsageError(f'agent goal: unknown command "{sub}"')

    def wait_hooks(self, t=5):
        end = time.time() + t
        for th in self.hook_threads:
            th.join(max(end - time.time(), 0))
        self.kill_children()


def run(S, body):
    """`S/.exec run BODY`: become a running agent with S's defaults, serving BODY/.sock until ctl stop or SIGTERM."""
    body = os.path.abspath(body)
    os.makedirs(body, exist_ok=True)
    a = Agent(body, S)
    a.apply_source(load_source(S))
    if not os.path.lexists(os.path.join(body, 'status')):
        os.symlink('state', os.path.join(body, 'status'))     # proc v0.1.0 #2: status is the same as state
    sp = os.path.join(body, '.sock')
    srv = L.serve(sp, a.handle)
    signal.signal(signal.SIGTERM, lambda *_: a.stop())
    signal.signal(signal.SIGINT, lambda *_: a.stop())
    log(f'up: {body} (src {S})')
    t = threading.Thread(target=a.loop, daemon=True)
    t.start()
    while t.is_alive():
        t.join(0.2)
    time.sleep(0.2)        # let the last replies (the ctl stop itself) go out
    L.stop_serving(srv, sp)
    a.wait_hooks(2)
    log('stopped')
    return 0


def ask_once(S, text, queue=False):
    """Source v0.1.1 `S agent ask`: start one in-process, give it the sentence, print the answer, end it."""
    a = Agent(None, S)
    a.apply_source(load_source(S))
    t = threading.Thread(target=a.loop, daemon=True)
    t.start()
    rc, mid = a.say(text, queue)
    if rc == 0:
        rc, ans = a.listen(mid)
    else:
        ans = mid
    a.stop()
    t.join(5)
    a.wait_hooks(5)
    return rc, ans
