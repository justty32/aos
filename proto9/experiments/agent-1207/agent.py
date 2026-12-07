# agent.py: the running agent of the agent-1207 prototype (agent spec, running body v0.1.0-v0.1.11, on top of proc v0.1.0-v0.1.2 and call format v0.0.9) -- one process serving PROC/.sock (all argv), PROC/agent/.sock (argv after "agent") and, as a kernel for its subagents, PROC/kernel/ (kernlib); writing PROC/state (the proc's: running|stopping), PROC/agent/status (the agent's: idle|busy|paused|stopping), its own log PROC/log ("X log" prints it) and what it keeps across a restart, PROC/agent/save.json; exit codes go back in the reply's trailer (rule 6), 3 = taken, do not send again (ask, ctl pause -t); PROC = AOS_PROC_SELF from kernel exec; also loads an agent source folder (source v0.1.4) and runs in-process for a one-shot `S agent ask`.
import collections, copy, json, os, re, signal, sys, threading, time

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import aoslib as L
import kernlib

HERE = os.path.dirname(os.path.realpath(__file__))
EVENTS = ['received', 'done', 'tool', 'llm_failed', 'status', 'cancelled', 'before_received', 'before_tool', 'before_llm']
BEFORE_EVENTS = [e for e in EVENTS if e.startswith('before_')]     # v0.1.5: before_ names are kept for these
EVENT_RE = re.compile(r'^[A-Za-z0-9_-]+$')
GOAL_HOOKS = {'done': ('goal_remind', os.path.join(HERE, 'builtin', 'goal_remind'))}      # v0.1.7: event -> (hook name, target)
GOAL_TOOL = os.path.join(HERE, 'builtin', 'goal_done')
SELF_ENV = 'AOS_AGENT_SELF'   # v0.1.4: put in the env of the tools it calls = this agent's root (absolute)
PROC_ENV = 'AOS_PROC_SELF'    # kernel v0.1.0: kernel exec runs the target with no argv and this = the proc's root (absolute)
HOOK_ENV = 'AOS_HOOK_EVENT'   # v0.1.5: put in the env of a hook = the event's name (built-in and emitted alike)
MAX_WARNINGS = 10      # status keeps the last 10 distinct warnings (lines after the first)
LLM_TIMEOUT, TOOL_TIMEOUT, HOOK_TIMEOUT = 300, 300, 60    # llm / tool: ours (no spec); hook: source v0.1.3, v0.1.5
LOG = {'on': False}     # a running agent logs into PROC/log (its own file); a one-shot or read-only S command logs nowhere
ASK_TIMEOUT = 600      # v0.1.0 ask -t default
GOAL_NUDGES = 3        # v0.1.7 goal set -n default
TIMED_OUT = 124        # our exit code for an ask that timed out and was withdrawn (as timeout(1))
TAKEN = 3              # agent v0.1.0 #5: taken (the sentence or the request), not done yet; do not send it again


def log(msg):
    """The process log: a running agent writes its own, PROC/log (the kernel keeps none of a target's output, user-advice
    12-07); a one-shot has no PROC, so nothing. Never the output of a call: warnings go into status (v0.1.1)."""
    if LOG['on']:
        sys.stderr.write(f'agent[{os.getpid()}] {msg}\n')
        sys.stderr.flush()


def not_absolute(what, path):
    """v0.1.3 llm set, v0.1.4 tools add, v0.1.5 hook add (as kernel exec/add): only absolute paths; one that does not start
    with "/" and has "://" is not a unix path (user-advice 12-07, part 97), and what the agent calls is a root, a unix path.
    -> (exit code, English stdout) or None."""
    return L.path_check(what, path, 'the agent calls roots, which are unix paths (give an absolute one)')


def check_event(ev):
    """v0.1.5 rules for an event id; since v0.1.6 any valid id can take hooks, not only the eight in EVENTS."""
    if not EVENT_RE.match(ev or ''):
        return f'bad event id "{ev}": only letters, digits, _ and -'
    if ev == 'ls':
        return 'an event cannot be called "ls"'
    return None


def check_hook_event(ev):
    """v0.1.5: before_ names are kept for the built-in ones: a hook on a before_ event that does not exist is refused."""
    if ev.startswith('before_') and ev not in BEFORE_EVENTS:
        return (f'"{ev}" is not a built-in before_ event; before_ names are kept for the agent\'s own, and the ones there '
                f'are: {" ".join(BEFORE_EVENTS)}')
    return None


def check_emit(ev):
    """v0.1.6: what `agent emit` may not send -> (exit code, reason) or None."""
    bad = check_event(ev)
    if bad:
        return 2, bad
    if ev in EVENTS:
        return 1, f'cannot emit "{ev}": the nine built-in events ({" ".join(EVENTS)}) are the agent\'s own'
    if ev.startswith('before_'):
        return 1, f'cannot emit "{ev}": before_ events cannot be emitted'
    return None


def ask_timeout_text(t, mid, where, root):
    """v0.1.0 ask -t: the English stdout of an ask that timed out. where: 'gate' | 'queue' | 'next' (withdrawn: exit 124)
    or 'round' | 'stalled:<reason>' (taken in: exit 3, the last line is the id)."""
    head = f'ask timed out after {t:g}s. '
    if where == 'gate':
        return (head + 'The message had not been taken in yet (it was still waiting on the before_received hooks, so it never got '
                'an id), so it was withdrawn: the agent never saw it and will not answer it. Say or ask again if you still '
                'want an answer.')
    if where.startswith('stalled'):
        return (head + f'The message (id {mid}) was taken in, but its round stopped without an answer '
                f'({where[len("stalled:"):] or "the model call failed or was blocked"}). It stays in the history and goes to '
                f'the model again with the next message said to the agent, and gets that answer. Use "{root} agent listen '
                f'{mid}" to get it later, or "{root} agent ctl cancel" before then to drop it.\n{mid}')
    if where in ('queue', 'next'):
        at = ('it was still waiting in the queue (--queue) for the current round to finish' if where == 'queue'
              else 'it was waiting for the agent\'s next call to the model')
        return (head + f'The message (id {mid}) had not been taken in yet ({at}), so it was withdrawn: the agent never saw it '
                'and will not answer it. Say or ask again if you still want an answer.')
    return (head + f'The message (id {mid}) was already taken into the current round, so it could not be withdrawn: the agent '
            f'may still answer it. Use "{root} agent listen {mid}" to get the answer later, or "{root} agent ctl cancel" to '
            f'drop the whole round (and every message in it).\n{mid}')


def ask_stalled_text(reason, mid, root):
    """v0.1.3 "the one who asks does not just wait": an ask (no -k) whose round stopped (llm failed / blocked) ends at once
    with exit 3 (taken, do not send it again). "llm failed|blocked: <reason>" (the reason as it is, any number of lines);
    then, in English, what became of the message; the last line is its id."""
    why = ('a before_llm hook blocked the model call' if reason.startswith('llm blocked:')
           else 'the model call did not go through')
    reason = reason.rstrip('\n')
    return (f'{reason}\nThe round that took in this message (id {mid}) stopped without an answer: {why}. The message is not lost: '
            f'it stays in the history and goes to the model again with the next message said to the agent, which answers it '
            f'too (one answer for all of them). Use "{root} agent listen {mid}" to get that answer later (listen keeps waiting), '
            f'or ask with -k (--keep-waiting) to wait for it instead of ending at once. To drop it instead, "{root} agent ctl '
            f'cancel" before the next message (it drops every message waiting from that round).\n{mid}')


# ---------- the source folder (source v0.1.3) ----------

def load_source(S):
    """Defaults of a source folder S: S/agent/{llm,system,tools/,hooks/<event>/{notify,blockable}/}. Warnings go to
    d['warnings'] (never stderr): the running one shows them in its status; the read-only S commands drop them."""
    ad = os.path.join(S, 'agent')
    d = {'llm_line': '', 'llm': [], 'system': '', 'history': [], 'tools': {}, 'hooks': {}, 'warnings': [], 'cwd': None}
    log = d['warnings'].append
    p, raw, _ = L.read_named(ad, 'cwd')      # source v0.1.4: the default cwd (a relative one is taken from S/agent/, as llm)
    if p and raw.strip():
        c = raw.strip().splitlines()[0].strip()
        c = os.path.normpath(c if os.path.isabs(c) else os.path.join(ad, c))
        if os.path.isdir(c):
            d['cwd'] = c
        else:
            log(f'source cwd skipped: {p}: {c} is not a folder')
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
        if name in d['tools']:      # user-advice 12-07: the first in sorted order wins, the others become warnings
            log(f'source tool skipped: {path}: name "{name}" already taken by {d["tools"][name]} (the first in sorted order)')
            continue
        d['tools'][name] = path
    hd = os.path.join(ad, 'hooks')
    for ev in sorted(os.listdir(hd)) if os.path.isdir(hd) else []:
        bad = check_event(ev) or check_hook_event(ev)
        if bad:
            log(f'source hooks skipped: {os.path.join(hd, ev)}: {bad}')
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


def tool_lines(tools, descs=None):
    out = ''
    for name, path in tools.items():
        try:
            desc = L.read_tooldef(path)['description']
        except ValueError as e:
            desc = f'(broken: {e})'
        if descs and name in descs:     # v0.1.4 tools add --desc
            desc = descs[name]
        out += f'{name}\t{" ".join(desc.split())}\n'
    return out


def tool_get(tools, name, descs=None):
    if name not in tools:
        return 1, L.err_text(f'no tool named "{name}"')
    try:
        td = L.read_tooldef(tools[name])
    except ValueError as e:
        return 1, L.err_text(str(e))
    td['name'] = name
    if descs and name in descs:
        td['description'] = descs[name]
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


def reply(out, rc, text):
    """Write a command's result; the exit code goes back in the trailer (call format v0.0.9 rule 6). A failure says why in
    English, with "error: " in front as our habit (agent v0.1.0 #5 asks for none; nothing on stderr ever); exit 3 (taken,
    not done yet) is not a failure, so it has no "error: "."""
    if rc and rc != TAKEN:
        out.write(L.err_text(text))
    elif text:
        out.write(text if text.endswith('\n') else text + '\n')
    return rc


def write_file(path, text, tmpdir=None):
    """Write by a temp file and a rename. tmpdir: where the temp file goes (PROC/state's goes in PROC/agent/, so not even
    for a moment is there anything but proc entries at the top level, call format v0.0.10 rule 9)."""
    tmp = os.path.join(tmpdir or os.path.dirname(path), '.' + os.path.basename(path) + '.tmp')
    with open(tmp, 'w') as fh:
        fh.write(text)
    os.replace(tmp, path)


def read_file(path):
    try:
        with open(path, encoding='utf-8', errors='replace') as fh:
            return fh.read()
    except OSError:
        return ''


# ---------- the running agent ----------

class Agent:
    def __init__(self, proc=None, src=''):
        # v0.1.4 gives AOS_AGENT_SELF to tools only; one inherited from whoever started us (e.g. this is a one-shot
        # `S agent ask` run inside another agent's tool) must not reach our hooks, llm or tools. One agent per process.
        # Likewise AOS_PROC_SELF (kernel v0.1.0): read once by run(); a tool or hook is also run with no argv, and one that is
        # an agent source folder must not take it for "kernel exec started me here".
        # user-advice 12-07: drop all three inherited ones (AOS_HOOK_EVENT too: a hook that runs a one-shot ask), give only ours.
        for v in (SELF_ENV, PROC_ENV, HOOK_ENV, kernlib.KERNEL_ENV):   # AOS_KERNEL too: tools get ours, see run_tool
            os.environ.pop(v, None)
        self.proc, self.src = proc, src
        self.cv = threading.Condition(threading.RLock())
        self.llm, self.system, self.history = [], '', []
        self.tools, self.hooks = {}, {}
        self.descs = {}           # v0.1.4 tools add --desc: name -> the description sent to the model
        self.goal = None
        self.cwd = None           # proc v0.1.2 cwd: where its tools, hooks and llm run (None = the caller's, a one-shot)
        self.cwd_set = None       # one given by "cwd set" (kept across a restart, so it wins then)
        self.kernel = None        # agent v0.1.10: a running agent is a kernel for its subagents (PROC/kernel/)
        self.inbox, self.answers, self.known = [], {}, set()
        self.round = None
        self.stalled = None       # v0.1.3: {"ids", "added", "reason"} of a round that stopped (llm failed / before_llm blocked)
        self.stall_notes = {}     # v0.1.3: id -> the reason (as it is) its round last stopped (an ask without -k ends on it, 3)
        self.oneshot = False      # a one-shot S agent ask: nobody can say a next sentence, so a stopped round answers rc 1
        self.warnings = []
        self.n = 0
        self.paused = self.stopping = self.gate_waiting = False
        self.state = self.state_text = None
        self.children = set()
        self.hookq = collections.deque()     # v0.1.5: the notify hooks, one line for the whole agent, run one at a time
        self.hook_busy = False
        self.hook_quit = False
        self.hook_worker = None
        self.save_lock = threading.Lock()
        self.update_state()

    def apply_source(self, d):
        self.llm, self.system = list(d['llm']), d['system']
        self.history = copy.deepcopy(d['history'])
        self.tools = dict(d['tools'])
        self.descs = {}
        self.hooks = copy.deepcopy(d['hooks'])
        self.warnings = list(d['warnings'])[-MAX_WARNINGS:]
        self.cwd = d['cwd']
        self.update_state()

    # ----- kept across a restart (kernel start / wake, agent v0.1.9): PROC/agent/save.json -----
    SAVED = ('n', 'llm', 'system', 'history', 'tools', 'descs', 'hooks', 'goal', 'cwd_set')

    def save(self):
        if not self.proc:
            return
        with self.cv:
            d = json.dumps({k: getattr(self, k) for k in self.SAVED}, ensure_ascii=False)
        with self.save_lock:
            write_file(os.path.join(self.proc, 'agent', 'save.json'), d)

    def restore(self):
        """After apply_source: what the agent had when it stopped wins over the source's defaults."""
        try:
            with open(os.path.join(self.proc, 'agent', 'save.json'), encoding='utf-8') as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            return False
        with self.cv:
            for k in self.SAVED:
                if k in d:
                    setattr(self, k, d[k])
        return True

    # ----- state (proc v0.1.0 #2, agent v0.1.1 #2) -----
    def update_state(self):
        """First line idle|busy|paused|stopping; then (ours) a "waiting:" line for a stopped round, then "warning:" lines.
        The status event fires only when the first line changes."""
        with self.cv:
            if self.stopping:
                s = 'stopping'
            elif self.paused and (self.round is None or self.gate_waiting):
                s = 'paused'
            elif self.round is not None:
                s = 'busy'
            else:
                s = 'idle'
            lines = [s]
            if self.stalled:
                lines.append(f'waiting: {" ".join(self.stalled["ids"])} (their round stopped: {self.stalled["reason"]}; '
                             'they go to the model with the next message; agent ctl cancel drops them)')
            lines += ['warning: ' + w for w in self.warnings]
            text = ''.join(x.replace('\n', ' ') + '\n' for x in lines)
            if text == self.state_text:
                return
            old, self.state, self.state_text = self.state, s, text
            if self.proc:       # v0.1.1: the agent's own status, apart from the proc's PROC/state
                write_file(os.path.join(self.proc, 'agent', 'status'), text)
                if s == 'stopping':
                    write_file(os.path.join(self.proc, 'state'), 'stopping\n', os.path.join(self.proc, 'agent'))
            self.cv.notify_all()
        if old is not None and old != s:
            self.fire('status', {'from': old, 'to': s})

    def warn(self, msg):
        """v0.1.1: a warning goes into status (line 2 on), never into a call's output; the last MAX_WARNINGS distinct ones."""
        with self.cv:
            if msg in self.warnings:
                return
            self.warnings = (self.warnings + [msg])[-MAX_WARNINGS:]
        self.update_state()

    # ----- hooks (v0.1.5) -----
    def _hooks(self, event, blockable):
        with self.cv:
            return [(n, dict(h)) for n, h in self.hooks.get(event, {}).items() if h['blockable'] == blockable]

    def hook_env(self, event):
        return dict(os.environ, **{HOOK_ENV: event})

    def fire(self, event, data):
        self.fire_raw(event, json.dumps({'event': event, 'agent': self.proc, **data}, ensure_ascii=False).encode())

    def fire_raw(self, event, ev):
        """Notify: queue the hooks in the agent's one line (event order; on one event, the hook ls order); not waited for."""
        hs = self._hooks(event, False)
        if not hs:
            return
        with self.cv:
            if self.hook_quit:
                return
            for n, h in hs:
                self.hookq.append((event, n, h, ev))
            if self.hook_worker is None:
                self.hook_worker = threading.Thread(target=self.hook_loop, daemon=True)
                self.hook_worker.start()
            self.cv.notify_all()

    def hook_loop(self):
        """v0.1.5: one notify hook at a time; each has its timeout (60 s or -t): when it runs out it is killed, the next goes."""
        while True:
            with self.cv:
                while not self.hookq and not self.hook_quit:
                    self.hook_busy = False
                    self.cv.notify_all()
                    self.cv.wait()
                if self.hook_quit:
                    self.hook_busy = False
                    self.cv.notify_all()
                    return
                event, n, h, ev = self.hookq.popleft()
                self.hook_busy = True
            L.call_capture(h['target'], [], ev, timeout=h['timeout'], procs=self.children, env=self.hook_env(event),
                           cwd=self.cwd)

    def gate(self, event, data):
        """Queue the notify hooks, then run the blockable ones in order; the first non-0 (or crash, or timeout) blocks.
        Returns (hook name, reason) or None."""
        self.fire(event, data)
        ev = json.dumps({'event': event, 'agent': self.proc, **data}, ensure_ascii=False).encode()
        for n, h in self._hooks(event, True):
            rc, out = L.call_capture(h['target'], [], ev, timeout=h['timeout'], procs=self.children, env=self.hook_env(event),
                                     cwd=self.cwd)
            if rc != 0:
                return n, out.strip() or f'blocked by hook {n} (exit {rc})'
        return None

    # ----- talking (v0.1.0) -----
    def say(self, text, queue=False, box=None):
        """box (from ask -t): box['abort'] set = the ask gave up while the before_received hooks ran, so do not take it in;
        box['mid'] is set the moment it is taken in."""
        if self.stopping:
            return 1, 'agent is stopping'
        blocked = self.gate('before_received', {'text': text, 'queue': queue})
        if blocked is not None:     # say "taken" = past the blockable before_received hooks (user-advice 12-07)
            return 1, f'not taken: the before_received hook "{blocked[0]}" blocked it: {blocked[1]}'
        with self.cv:
            if box is not None and box.get('abort'):
                return 1, 'withdrawn (the ask timed out while the before_received hooks ran)'
            self.n += 1
            mid = f'm{self.n}'
            self.inbox.append({'id': mid, 'text': text, 'queue': queue})
            self.known.add(mid)
            if box is not None:
                box['mid'] = mid
            self.cv.notify_all()
        self.fire('received', {'id': mid, 'text': text, 'queue': queue})
        return 0, mid

    def listen(self, mid, end=None):
        """Wait for the answer; with end (a time.time()), give up then and return None."""
        with self.cv:
            if mid not in self.known:
                return 1, f'unknown id "{mid}"'
            while mid not in self.answers:
                if end is None:
                    self.cv.wait()
                    continue
                left = end - time.time()
                if left <= 0:
                    return None
                self.cv.wait(left)
            return self.answers[mid]

    def ask(self, text, queue=False, timeout=ASK_TIMEOUT, keep=False):
        """v0.1.0 ask with -t: say, wait for the answer at most timeout s; on timeout withdraw it if it was not taken in yet
        (exit 124), else exit 3 (taken: do not send it again; the last line is its id). v0.1.3: when the round it is in
        stops (llm failed / before_llm blocked) it ends at once with exit 3 ("llm failed|blocked: ...", the message stays);
        keep (-k, --keep-waiting) waits on for the answer or the -t instead."""
        end = time.time() + timeout
        box = {}
        th = threading.Thread(target=lambda: box.__setitem__('said', self.say(text, queue, box)), daemon=True)
        th.start()
        th.join(max(end - time.time(), 0))
        with self.cv:
            if 'mid' not in box and 'said' not in box:      # still in the before_received hooks: never let it in
                box['abort'] = True
                return TIMED_OUT, ask_timeout_text(timeout, None, 'gate', self.root())
        th.join()
        rc, mid = box['said']
        if rc:
            return rc, mid
        with self.cv:
            while mid not in self.answers and (keep or mid not in self.stall_notes):
                left = end - time.time()
                if left <= 0:
                    break
                self.cv.wait(left)
            if mid in self.answers:
                return self.answers[mid]
            if not keep and mid in self.stall_notes:
                return TAKEN, ask_stalled_text(self.stall_notes[mid], mid, self.root())
            for i, m in enumerate(self.inbox):
                if m['id'] == mid:
                    del self.inbox[i]
                    msg = ask_timeout_text(timeout, mid, 'queue' if m['queue'] else 'next', self.root())
                    self.answers[mid] = (1, 'withdrawn: ' + msg)     # listen on it: exit 1, "withdrawn: ..." (user-advice 12-07)
                    self.cv.notify_all()
                    return TIMED_OUT, msg
            if self.stalled and mid in self.stalled['ids']:
                return TAKEN, ask_timeout_text(timeout, mid, 'stalled:' + self.stalled['reason'], self.root())
            return TAKEN, ask_timeout_text(timeout, mid, 'round', self.root())

    def chat(self, stdin, out, keep=False):
        """v0.1.0 chat: read a line, say it, print its answer, the next line... until stdin ends. Decide page question 6 b
        (part 91): when the round of a line stops (llm failed / blocked), print "(llm failed: <reason>)" (or "(llm blocked:
        ...)") and read the next line; that one takes the stopped ones along and their one answer is printed once. keep (-k):
        wait as before. Exit: 0 all answered; 1 a line was refused or failed (cancelled, agent stopped); 3 the last line
        still waits in a stopped round (the last line printed is its id)."""
        bad, waiting = False, None      # waiting: the id of our last line whose round stopped (not answered yet)

        def shown(mid):
            """Print the answer of mid if it has one now; True when printed."""
            nonlocal bad
            with self.cv:
                res = self.answers.get(mid)
            if res is None:
                return False
            rc, ans = res
            if rc:
                out.write(f'({L.one_line(ans)})\n')
                bad = True
            else:
                out.write(ans + '\n')
            return True
        for line in stdin:
            text = line.decode('utf-8', 'replace').strip()
            if not text:
                continue
            if waiting and shown(waiting):     # answered meanwhile (someone else's round took it along)
                waiting = None
            rc, mid = self.say(text)
            if rc:
                out.write(f'(refused: {L.one_line(mid)})\n')
                bad = True
                continue
            with self.cv:
                while mid not in self.answers and (keep or mid not in self.stall_notes):
                    self.cv.wait()
                note = None if mid in self.answers else self.stall_notes[mid]
            if note is not None:
                out.write(f'({L.one_line(note)})\n')
                waiting = mid
                continue
            waiting = None
            shown(mid)
        if waiting and not shown(waiting):
            out.write(waiting + '\n')
            return TAKEN
        return 1 if bad else 0

    def root(self):
        return self.proc or 'X'

    # ----- emit (v0.1.6) -----
    def emit(self, event, data):
        bad = check_emit(event)
        if bad:
            return bad
        if self.stopping:
            return 1, 'agent is stopping'
        self.fire_raw(event, data)     # as given: no "agent" added; every hook runs as notify, not waited for
        return 0, ''

    # ----- the loop -----
    def loop(self):
        while True:
            with self.cv:
                while not self.stopping and (not self.inbox or self.paused):
                    self.cv.wait()
                if self.stopping:
                    break
                m = self.inbox.pop(0)
                r = {'ids': [m['id']], 'cancel': threading.Event(), 'tools_used': 0, 'added': [], 'entries': {}}
                if self.stalled:    # v0.1.3: the sentences of a stopped round ride along and share this round's answer
                    r['ids'][:0] = self.stalled['ids']
                    r['added'] = list(self.stalled['added'])
                    r['entries'].update(self.stalled['entries'])
                    self.stalled = None
                self.round = r
                self.take(r, m)
            self.update_state()
            try:
                self.run_round(r)
            except Exception as e:
                log(f'round failed: {e!r}')
                self.warn(f'a round failed inside the agent: {e!r}')
                self.finish(r, 1, f'internal error: {e!r}')
        with self.cv:
            for m in self.inbox:
                self.answers[m['id']] = (1, 'agent stopped')
            self.inbox.clear()
            for i in (self.stalled or {}).get('ids', []):
                self.answers[i] = (1, 'agent stopped')
            self.stalled = None
            self.cv.notify_all()

    def add(self, r, e):
        self.history.append(e)
        r['added'].append(e)

    def take(self, r, m):
        """A sentence into the round's history; its entry is kept by id (agent v0.1.8: ctl cancel <id> drops just that one)."""
        e = {'role': 'user', 'text': m['text']}
        self.add(r, e)
        r['entries'][m['id']] = e

    def halted(self):
        """Why a round ended without its answer: a cancel, or the agent stopping (user-advice 12-07: the calls in flight
        then end with "agent stopped", exit 1)."""
        return 'agent stopped' if self.stopping else 'cancelled'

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
                        self.take(r, m)
                self.inbox[:] = keep
        self.update_state()
        return not (r['cancel'].is_set() or self.stopping)

    def tooldefs(self):
        with self.cv:
            items = list(self.tools.items())
            descs = dict(self.descs)
        out = []
        for name, path in items:
            try:
                td = L.read_tooldef(path)
            except ValueError as e:
                self.warn(f'tool "{name}" left out of the model call: {e}')
                continue
            td['name'] = name
            if name in descs:
                td['description'] = descs[name]
            out.append(td)
        return out

    def run_round(self, r):
        while True:
            if not self.step(r, True):
                return self.finish(r, 1, self.halted())
            with self.cv:
                n = len(self.history)
            blocked = self.gate('before_llm', {'history_len': n})
            if blocked is not None:
                return self.finish(r, 1, f'llm blocked: the before_llm hook "{blocked[0]}" blocked it: {blocked[1]}', stall=True)
            with self.cv:
                llm = list(self.llm)
            if not llm:
                self.fire('llm_failed', {'exit': None, 'reason': 'no llm set'})
                return self.finish(r, 1, 'llm failed: no llm set', stall=True)
            tools = self.tooldefs()
            with self.cv:
                req = {'system': self.system, 'history': copy.deepcopy(self.history), 'tools': tools}
            rc, out = L.call_capture(llm[0], llm[1:], json.dumps(req, ensure_ascii=False).encode(), timeout=LLM_TIMEOUT,
                                     cancel=r['cancel'], procs=self.children, cwd=self.cwd)
            if r['cancel'].is_set() or self.stopping:
                return self.finish(r, 1, self.halted())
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
                return self.finish(r, 1, f'llm failed: {reason}', stall=True)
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
                    return self.finish(r, 1, self.halted())
                name = c.get('name') if isinstance(c, dict) else None
                text, ok = self.run_tool(r, c if isinstance(c, dict) else {})
                if r['cancel'].is_set() or self.stopping:
                    return self.finish(r, 1, self.halted())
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
        blocked = self.gate('before_tool', {'name': name, 'args': args, 'id': cid})
        if blocked is not None:
            return f'blocked: {blocked[1]}', False
        env = dict(os.environ)
        if self.proc:
            env[SELF_ENV] = self.proc
            env[kernlib.KERNEL_ENV] = self.proc     # our own: a tool that starts a subagent hangs it under this agent
        rc, out = L.call_capture(path, [], json.dumps(args, ensure_ascii=False).encode(), timeout=TOOL_TIMEOUT,
                                 cancel=r['cancel'], env=env, procs=self.children, cwd=self.cwd)
        r['tools_used'] += 1
        ok = rc == 0
        text = out.rstrip('\n') if ok else f'error (exit {rc}): {out.rstrip()}'
        self.fire('tool', {'name': name, 'args': args, 'id': cid, 'ok': ok, 'exit': rc, 'result': text})
        return text, ok

    def finish(self, r, rc, text, stall=False):
        """stall (v0.1.3: the llm call failed, or v0.1.5: before_llm blocked it): the round stops and goes back to idle;
        its sentences stay in the history unanswered and go with the next one (listen keeps waiting)."""
        cancelled = None
        with self.cv:
            if rc and r['cancel'].is_set():   # v0.1.1 cancel: all this round put in the history goes, the sentences too
                ids = {id(e) for e in r['added']}
                self.history[:] = [e for e in self.history if id(e) not in ids]
                if not self.stopping:          # v0.1.8: the event cancelled, with the ids dropped
                    cancelled = list(r['ids'])
            if stall and self.oneshot:     # a one-shot has no next round: it fails (1), the reason on one line
                text = L.one_line(text)
            if stall and not self.oneshot and not self.stopping:
                reason = L.one_line(text, 300)     # for the status "waiting:" line (and an ask -k timeout)
                self.stalled = {'ids': list(r['ids']), 'added': list(r['added']), 'reason': reason,
                                'entries': dict(r['entries'])}
                for i in r['ids']:      # an ask (no -k) waiting on one of them ends at once (v0.1.3), the reason as it is
                    self.stall_notes[i] = text
            else:
                for i in r['ids']:
                    self.answers[i] = (rc, text)
                    self.stall_notes.pop(i, None)
            if self.round is r:
                self.round = None
            pending = len(self.inbox)
            self.cv.notify_all()
        self.update_state()
        if cancelled:
            self.fire('cancelled', {'ids': cancelled})
        if rc == 0:     # v0.1.5: "tools" = how many tool calls ran in this round
            self.fire('done', {'ids': r['ids'], 'answer': text, 'tools': r['tools_used'], 'pending': pending})
        self.save()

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

    def drop_stalled(self):
        """cancel while the sentences of a stopped round wait for the next one (with self.cv held): as a cancelled round,
        what that round put in the history goes (those sentences too), their listen (and ask -k) get "error: cancelled"."""
        st, self.stalled = self.stalled, None
        ids = {id(e) for e in st['added']}
        self.history[:] = [e for e in self.history if id(e) not in ids]
        for i in st['ids']:
            self.answers[i] = (1, 'cancelled')
            self.stall_notes.pop(i, None)
        return list(st['ids'])

    def drop_one(self, mid):
        """v0.1.8 ctl cancel <id> (with self.cv held): drop just that sentence waiting from a stopped round -- its line in
        the history goes, its listen (and ask -k) get "error: cancelled"; the others keep waiting. When it was the last
        one, the rest of that round (the model's calls and their results) goes too."""
        st = self.stalled
        e = st['entries'].pop(mid)
        self.history[:] = [x for x in self.history if x is not e]
        st['added'] = [x for x in st['added'] if x is not e]
        st['ids'].remove(mid)
        self.answers[mid] = (1, 'cancelled')
        self.stall_notes.pop(mid, None)
        if not st['ids']:
            self.drop_stalled()

    def kill_children(self):
        for p in list(self.children):
            L.killpg(p)

    def ctl(self, what, timeout=None, mid=None):
        """v0.1.1 X agent ctl pause|resume|cancel (no stop: that is the proc's X ctl stop). pause -t S: wait at most S s
        for it to stop; then exit 3 (the request stays, it stops later). v0.1.8 cancel [<id>]: no id = the round running,
        or every sentence waiting from a stopped round; an id = just that waiting sentence. Fires cancelled {"ids"} for
        what it dropped (a running round's ids go out when the round has ended)."""
        dropped = None
        with self.cv:
            if what == 'pause':
                self.paused = True
            elif what == 'resume':
                self.paused = False
            elif what == 'cancel' and mid is not None:
                if self.stalled and mid in self.stalled['ids']:
                    self.drop_one(mid)
                    dropped = [mid]
                elif mid not in self.known:
                    return 1, f'unknown id "{mid}"'
                elif self.round is not None and mid in self.round['ids']:
                    return 1, (f'{mid} is in the round running now, not waiting: "agent ctl cancel" (no id) drops that whole '
                               'round')
                else:
                    return 1, (f'{mid} is not waiting from a stopped round (only those can be dropped one by one; '
                               'answered, dropped or still in the inbox)')
            elif what == 'cancel':
                if self.round is not None:
                    self.round['cancel'].set()
                elif self.stalled:      # user-advice 12-07 (4th round): the round already stopped; cancel drops what waits from it
                    dropped = self.drop_stalled()
                else:
                    return 1, 'nothing to cancel: the agent is not in a round, and no stopped round has messages waiting'
            self.cv.notify_all()
        self.update_state()
        if dropped:
            self.fire('cancelled', {'ids': dropped})
        if what != 'pause':
            return 0, ''
        end = None if timeout is None else time.time() + timeout
        with self.cv:      # user-advice 12-07: pause answers once it really stopped between two steps (status: paused)
            while self.state != 'paused':
                if self.stopping:
                    return 1, 'the agent is stopping'
                if not self.paused:
                    return 1, 'resumed (by someone else) before it came to a stop'
                if end is not None and time.time() >= end:     # v0.1.1 pause -t: 3, the request stays
                    return TAKEN, (f'pause timed out after {timeout:g}s: the agent is still inside a step (a tool or the '
                                   'model call is running). The pause request stays: it stops at the next point between '
                                   f'two steps (watch "{self.root()} agent status" for paused). "{self.root()} agent ctl '
                                   'resume" takes the request back.')
                self.cv.wait(0.2 if end is None else max(min(0.2, end - time.time()), 0.01))
        return 0, ''

    # ----- goal (v0.1.7) -----
    def goal_text(self):
        g = self.goal
        return '' if not g else (f'status: {g["status"]}\nreminders: {g["count"]}\nnudges: {g["nudges"]}\n'
                                 f'total: {g["total"]}\nmax: {g["max"] if g["max"] is not None else "none"}\n'
                                 f'goal: {g["text"]}\n')

    def goal_emit(self, event):
        """v0.1.7: goal_set / goal_done / goal_paused go out through emit; the content is the goal as JSON."""
        with self.cv:
            g = dict(self.goal or {})
        data = {'agent': self.proc, 'status': g.get('status'), 'goal': g.get('text'), 'reminders': g.get('count'),
                'nudges': g.get('nudges'), 'total': g.get('total'), 'max': g.get('max')}
        self.emit(event, json.dumps(data, ensure_ascii=False).encode())

    def goal_set(self, text, nudges=GOAL_NUDGES, max_=None):
        """v0.1.7: a new goal; hangs one notify hook (done -> goal remind --tools K) and the goal_done tool.
        A name someone else already has is left alone (not hung). nudges: -n N (in a row); max_: -m M (in all; None = no cap)."""
        with self.cv:
            self.goal = {'status': 'active', 'text': text, 'count': 0, 'nudges': nudges, 'total': 0, 'max': max_}
            for ev, (name, target) in GOAL_HOOKS.items():
                hs = self.hooks.setdefault(ev, {})
                if name not in hs:
                    hs[name] = {'target': target, 'blockable': False, 'timeout': HOOK_TIMEOUT}
            if 'goal_done' not in self.tools:
                self.tools['goal_done'] = GOAL_TOOL
        self.goal_emit('goal_set')

    def goal_clear(self):
        with self.cv:
            self.goal = None
            for ev, (name, target) in GOAL_HOOKS.items():   # only take away what goal set put there
                hs = self.hooks.get(ev, {})
                if hs.get(name, {}).get('target') == target:
                    del hs[name]
                if not hs:
                    self.hooks.pop(ev, None)
            if self.tools.get('goal_done') == GOAL_TOOL:
                del self.tools['goal_done']
                self.descs.pop('goal_done', None)

    def goal_remind(self, tools=0):
        """v0.1.7 `goal remind [--tools K]` (the done hook calls it with the event's "tools"; people may too, K = 0):
        K > 0 = progress: the count in a row goes back to 0, and it reminds all the same (user-advice 12-07, part 82: 5th
        question b). When nothing is waiting and the goal is on, say the reminder; after N reminders in a row without
        progress, or M in all (goal set -m M; none = no cap), pause it and say so. -> (exit code, text)."""
        with self.cv:
            g = self.goal
            if not g:
                return 1, 'no goal'
            if tools > 0:      # progress, whatever the goal's status (a paused one stays paused)
                g['count'] = 0
            if g['status'] != 'active':
                return 0, f'not reminded: the goal is {g["status"]}'
            if self.stopping:
                return 1, 'the agent is stopping'
            if self.inbox:
                return 0, f'not reminded: {len(self.inbox)} message(s) waiting'
            if self.round is not None:
                return 0, 'not reminded: the agent is in a round'
            paused = g['count'] >= g['nudges'] or (g['max'] is not None and g['total'] >= g['max'])
            if paused:
                g['status'] = 'paused'
                msg = (f'goal paused after {g["nudges"]} reminders without progress: {g["text"]}' if g['count'] >= g['nudges']
                       else f'goal paused after {g["total"]} reminders in all (the most set): {g["text"]}')
            else:
                g['count'] += 1
                g['total'] += 1
                msg = f'goal: {g["text"]} (reminder {g["total"]})'      # user-advice 12-07: N counts them all
        if paused:
            self.goal_emit('goal_paused')
        return self.say(msg)

    # ----- the calls -----
    def handle(self, argv, stdin, out):
        """PROC/.sock: the proc's own (ctl stop|pause|resume, state, status, src, log, cwd), the kernel domain (agent
        v0.1.10: it is a kernel for its subagents) and the agent domain. Whatever changed is saved (kept across a restart)."""
        try:
            return self.handle1(argv, stdin, out)
        finally:
            self.save()

    def handle1(self, argv, stdin, out):
        usage = 'usage: ctl stop|pause|resume | state | status | src | log | cwd [set <abs>] | kernel ... | agent ...'
        if not argv:
            raise L.UsageError(usage)
        head, rest = argv[0], argv[1:]
        if head == 'ctl':     # proc v0.1.0 stop; proc v0.1.2 (optional) pause [-t S] / resume = the agent's own
            u = ('usage: ctl stop | pause [-t S] | resume   (the proc\'s ctl; cancel is "agent ctl cancel")')
            if rest == ['stop']:
                self.stop()
                return 0
            if rest == ['resume']:
                return reply(out, *self.ctl('resume'))
            if rest[:1] == ['pause']:
                p = L.AP('ctl pause')
                p.add_argument('-t', '--timeout', type=float)
                a = p.parse_args(rest[1:])
                if a.timeout is not None and a.timeout <= 0:
                    raise L.UsageError('ctl pause: -t must be more than 0 seconds')
                return reply(out, *self.ctl('pause', a.timeout))
            raise L.UsageError(u)
        if head == 'cwd':     # proc v0.1.2 (optional): cwd, cwd set <abs>
            if not rest:
                out.write((self.cwd or os.getcwd()) + '\n')
                return 0
            if rest[0] == 'set' and len(rest) == 2:
                bad = L.path_check('cwd set', rest[1], 'a cwd is a unix folder (give an absolute path)')
                if bad:
                    return reply(out, *bad)
                c = os.path.normpath(rest[1])
                if not os.path.isdir(c):
                    return reply(out, 1, f'cwd set: {c} is not a folder')
                with self.cv:
                    self.cwd = self.cwd_set = c
                return 0
            raise L.UsageError('usage: cwd | cwd set <absolute folder>')
        if head == 'kernel' and self.kernel is not None:     # agent v0.1.10: X kernel exec ... (three cuts, as a kernel)
            return self.kernel.cmd(rest, stdin, out)
        if head in ('state', 'status'):    # the proc's state (= the file PROC/state); the agent's is "agent status"
            out.write(read_file(os.path.join(self.proc, 'state')) if self.proc else 'running\n')
            return 0
        if head == 'src':
            out.write(self.src + '\n')
            return 0
        if head == 'log':      # proc v0.1.1 (optional): X/log is a readable file, its own log; "X log" prints it
            out.write(read_file(os.path.join(self.proc, 'log')) if self.proc else '')
            return 0
        if head == 'agent':
            return self.h_agent(rest, stdin, out)
        raise L.UsageError(f'unknown command "{head}"; {usage}')

    def h_agent(self, argv, stdin, out):
        if not argv:
            raise L.UsageError('usage: agent say|ask|listen|chat|ctl|status|history|system|llm|tools|hook|emit|goal ...')
        sub, rest = argv[0], argv[1:]
        if sub in ('say', 'ask'):
            p = L.AP(f'agent {sub}')
            p.add_argument('--queue', action='store_true')
            if sub == 'ask':
                p.add_argument('-t', '--timeout', type=float, default=ASK_TIMEOUT)
                p.add_argument('-k', '--keep-waiting', action='store_true')    # v0.1.3: do not fail when the round stops
            p.add_argument('text', nargs='*')     # words starting with "-" go after "--" (argparse)
            a = p.parse_args(rest)
            if sub == "ask" and a.timeout <= 0:
                raise L.UsageError('agent ask: -t must be more than 0 seconds')
            text = read_text(a.text, stdin)
            if not text.strip():
                raise L.UsageError(f'agent {sub}: empty message (give it in argv or on stdin)')
            if sub == 'ask':
                rc, ans = self.ask(text, a.queue, a.timeout, a.keep_waiting)
                return reply(out, rc, ans)
            return reply(out, *self.say(text, a.queue))
        if sub == 'listen':
            if len(rest) != 1:
                raise L.UsageError('usage: agent listen <id>')
            return reply(out, *self.listen(rest[0]))
        if sub == 'chat':
            p = L.AP('agent chat')
            p.add_argument('-k', '--keep-waiting', action='store_true')    # decide page question 6 b: as ask -k
            a = p.parse_args(rest)
            return self.chat(stdin, out, a.keep_waiting)
        if sub == 'ctl':
            usage = 'usage: agent ctl pause [-t S] | resume | cancel [<id>]   (no stop here: the proc\'s "ctl stop" does that)'
            if not rest or rest[0] not in ('pause', 'resume', 'cancel'):
                raise L.UsageError(usage)
            if rest[0] == 'cancel' and len(rest) == 2 and not rest[1].startswith('-'):
                return reply(out, *self.ctl('cancel', mid=rest[1]))
            if rest[0] != 'pause':
                if len(rest) != 1:
                    raise L.UsageError(usage)
                return reply(out, *self.ctl(rest[0]))
            p = L.AP('agent ctl pause')
            p.add_argument('-t', '--timeout', type=float)       # v0.1.1: none = no limit
            a = p.parse_args(rest[1:])
            if a.timeout is not None and a.timeout <= 0:
                raise L.UsageError('agent ctl pause: -t must be more than 0 seconds')
            return reply(out, *self.ctl('pause', a.timeout))
        if sub in ('status', 'state'):
            with self.cv:
                out.write(self.state_text)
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
            if rest[:2] == ['set', '--']:    # "--" before the path is taken and dropped (argparse habit)
                rest = ['set'] + rest[2:]
            if rest[0] == 'set' and len(rest) >= 2:   # everything after the path is kept as the llm's own argv (not parsed here)
                bad = not_absolute('agent llm set', rest[1])
                if bad:
                    return reply(out, *bad)
                path = os.path.normpath(rest[1])
                if not L.resolve(path, []):
                    return reply(out, 1, f'cannot call {path}')
                with self.cv:
                    self.llm = [path] + rest[2:]
                return 0
            raise L.UsageError('usage: agent llm [set <path> [args...]]')
        if sub == 'tools':
            return self.h_tools(rest, stdin, out)
        if sub == 'hook':
            return self.h_hook(rest, out)
        if sub == 'goal':
            return self.h_goal(rest, stdin, out)
        if sub == 'emit':
            if len(rest) != 1:
                raise L.UsageError('usage: agent emit <event>   (the content on stdin)')
            return reply(out, *self.emit(rest[0], stdin.read()))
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

    def h_tools(self, argv, stdin, out):
        if not argv:
            raise L.UsageError('usage: agent tools add|rm|ls|get ...')
        sub, rest = argv[0], argv[1:]
        if sub == 'ls':
            with self.cv:
                tools, descs = dict(self.tools), dict(self.descs)
            out.write(tool_lines(tools, descs))
            return 0
        if sub == 'get':
            if len(rest) != 1:
                raise L.UsageError('usage: agent tools get <name>')
            with self.cv:
                tools, descs = dict(self.tools), dict(self.descs)
            rc, text = tool_get(tools, rest[0], descs)
            out.write(text)     # a failure is already "error: ..."
            return rc
        if sub == 'add':
            p = L.AP('agent tools add')
            p.add_argument('--name')
            p.add_argument('--desc', help='the description sent to the model instead of the tooldef\'s; "-" = read it from stdin')
            p.add_argument('target')
            a = p.parse_args(rest)
            bad = not_absolute('agent tools add', a.target)
            if bad:
                return reply(out, *bad)
            if a.desc == '-':      # our own: a description with spaces cannot ride in argv over .sock (call format 7)
                a.desc = stdin.read().decode('utf-8', 'replace').strip()
            path = os.path.normpath(a.target)
            try:
                td = L.read_tooldef(path)
            except ValueError as e:
                return reply(out, 1, f'not a tool (tooldef v0.1.0): {e}')
            name = a.name or td['name']
            with self.cv:
                if name in self.tools:
                    return reply(out, 1, f'name "{name}" is taken (use --name)')
                self.tools[name] = path
                if a.desc is not None:
                    self.descs[name] = a.desc
            out.write(name + '\n')
            return 0
        if sub == 'rm':
            if len(rest) != 1:
                raise L.UsageError('usage: agent tools rm <name>')
            with self.cv:
                if rest[0] not in self.tools:
                    return reply(out, 1, f'no tool named "{rest[0]}"')
                del self.tools[rest[0]]
                self.descs.pop(rest[0], None)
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
            return reply(out, 2, bad)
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
            reserved = check_hook_event(ev)
            if reserved:      # v0.1.5: with or without -b
                return reply(out, 1, reserved)
            if a.blockable and not ev.startswith('before_'):
                return reply(out, 1, f'only before_ events can take a blockable hook, not "{ev}"')
            bad = not_absolute(f'agent hook {ev} add', a.target)
            if bad:
                return reply(out, *bad)
            path = os.path.normpath(a.target)
            if not L.resolve(path, []):
                return reply(out, 1, f'cannot call {path}')
            name = a.name or os.path.basename(path)
            with self.cv:
                hs = self.hooks.setdefault(ev, {})
                if name in hs:
                    return reply(out, 1, f'hook "{name}" is already on {ev} (use --name)')
                hs[name] = {'target': path, 'blockable': a.blockable, 'timeout': a.timeout}
            out.write(name + '\n')
            return 0
        if sub == 'rm':
            if len(rest) != 1:
                raise L.UsageError(f'usage: agent hook {ev} rm <name>')
            with self.cv:
                hs = self.hooks.get(ev, {})
                if rest[0] not in hs:
                    return reply(out, 1, f'no hook "{rest[0]}" on {ev}')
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
            p = L.AP('agent goal set')
            p.add_argument('-n', '--nudges', type=int, default=GOAL_NUDGES)
            p.add_argument('-m', '--max', type=int)      # v0.1.7: reminders in all; none = no cap
            p.add_argument('text', nargs='*')
            a = p.parse_args(rest)
            if a.nudges < 1:
                raise L.UsageError('agent goal set: -n must be 1 or more')
            if a.max is not None and a.max < 1:
                raise L.UsageError('agent goal set: -m must be 1 or more')
            text = read_text(a.text, stdin)
            if not text.strip():
                raise L.UsageError('agent goal set: empty goal')
            self.goal_set(text, a.nudges, a.max)
            return 0
        if sub == 'done':
            with self.cv:
                if not self.goal:
                    return reply(out, 1, 'no goal')
                changed = self.goal['status'] != 'done'
                self.goal['status'] = 'done'
            if changed:
                self.goal_emit('goal_done')
            return 0
        if sub == 'clear':
            self.goal_clear()
            return 0
        if sub == 'remind':
            p = L.AP('agent goal remind')
            p.add_argument('--tools', type=int, default=0, metavar='K')
            a = p.parse_args(rest)
            return reply(out, *self.goal_remind(a.tools))
        raise L.UsageError(f'agent goal: unknown command "{sub}"')

    def wait_hooks(self, t=5):
        """At the end: let the notify line run out for at most t s, then drop what is left and kill what still runs."""
        end = time.time() + t
        with self.cv:
            while (self.hookq or self.hook_busy) and time.time() < end:
                self.cv.wait(max(min(end - time.time(), 0.2), 0.01))
            self.hook_quit = True
            self.hookq.clear()
            self.cv.notify_all()
        self.kill_children()


def run(S, proc):
    """`S/.exec` with no argv and AOS_PROC_SELF=PROC (kernel v0.1.0): become a running agent with S's defaults (and what
    it had when it last stopped, PROC/agent/save.json: kernel start / wake, agent v0.1.9), serving PROC/.sock (all argv),
    PROC/agent/.sock (argv after "agent", so PROC/agent is a root too: rule 4 looks down only) and, as a kernel for its
    subagents (agent v0.1.10), PROC/kernel/; writing PROC/state (the proc's), PROC/agent/status (the agent's) and its own
    log PROC/log, until ctl stop or SIGTERM. cwd (proc v0.1.2): "cwd set" kept from before > kernel exec --cwd (the cwd
    it was started in, when that is not PROC) > S/agent/cwd > PROC."""
    proc = os.path.abspath(proc)
    ad = os.path.join(proc, 'agent')
    os.makedirs(ad, exist_ok=True)
    L.open_log(os.path.join(proc, 'log'))      # its own log (the kernel also sends its stdout+stderr there, kernel v0.1.3)
    LOG['on'] = True
    write_file(os.path.join(proc, 'state'), 'running\n', ad)
    sl = os.path.join(proc, 'status')
    if os.path.islink(sl):       # rounds 1-8 kept a link PROC/status -> state; the top level holds proc entries only now
        os.unlink(sl)
    if not os.path.lexists(os.path.join(ad, 'state')):      # agent: state = status
        os.symlink('status', os.path.join(ad, 'state'))
    started_in = os.getcwd()
    a = Agent(proc, S)
    a.apply_source(load_source(S))
    if started_in != proc:       # kernel exec --cwd (kernel v0.1.5) beats the source default
        a.cwd = started_in
    if a.restore():
        a.cwd = a.cwd_set or a.cwd
        log(f'restored from {ad}/save.json ({len(a.history)} history lines)')
    if a.cwd is None:
        a.cwd = proc
    a.update_state()
    a.kernel = kernlib.Kernel(proc)
    sp, asp = os.path.join(proc, '.sock'), os.path.join(ad, '.sock')

    def agent_sock(argv, stdin, out):
        try:
            return a.h_agent(argv, stdin, out)
        finally:
            a.save()
    srvs = [L.serve(sp, a.handle, 'agent'), L.serve(asp, agent_sock, 'agent')]
    a.kernel.serve()
    signal.signal(signal.SIGTERM, lambda *_: a.stop())
    signal.signal(signal.SIGINT, lambda *_: a.stop())
    log(f'up: {proc} (src {S}, cwd {a.cwd})')
    a.kernel.log(f'up: {proc} (the kernel of agent {proc})')
    a.kernel.wake_all()
    t = threading.Thread(target=a.loop, daemon=True)
    t.start()
    while t.is_alive():
        t.join(0.2)
    # the calls in flight end (listen: "agent stopped"; a chat sees the end of its stdin) and get their trailers out;
    # the subagents go to sleep with it (they wake when it starts again)
    L.stop_serving_all(srvs, 2)
    a.kernel.shutdown()
    a.wait_hooks(2)
    a.save()
    log('stopped')
    return 0


def ask_once(S, text, queue=False, timeout=ASK_TIMEOUT):
    """Source v0.1.1 `S agent ask`: start one in-process, give it the sentence, print the answer, end it.
    -t (our own here, like the running ask): on timeout the one-shot agent is ended either way, so nothing answers later.
    A failed or blocked llm call answers "llm failed|blocked: ..." at once (no next round can come), -k or not."""
    a = Agent(None, S)
    a.oneshot = True
    a.apply_source(load_source(S))
    t = threading.Thread(target=a.loop, daemon=True)
    t.start()
    rc, ans = a.ask(text, queue, timeout)
    if rc == TAKEN:     # never 3 here (user-advice 12-07, part 87): the one-shot is ended now, nothing answers later
        rc, ans = TIMED_OUT, (f'ask timed out after {timeout:g}s. The message was already taken in, but this was a one-shot '
                              f'agent (S agent ask), so it was ended now and will not answer; there is nothing to listen to '
                              'later.')
    a.stop()
    t.join(5)
    a.wait_hooks(5)
    return rc, ans
