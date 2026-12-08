# agent.py: the running agent of the agent-1207 prototype (spec-1208: agent.md 0.2.1 -- talk, ctl, history, llm, tools, hooks, restart, cwd, parked rounds and retry, --from, being stopped, usage (tokens, the event llm), timer (rules 51-55: the timer proc is ./timerproc) and mail (rules 56-60, mail 0.2.1: agentmail.py, X/agent/mail/.exec = ./mail-exec); extensions goal, tools-call and compact; on hook.md, llm.md, proc.md, kernel.md and the base spec's call rules; it was running body v0.1.0-v0.1.13) -- one process serving PROC/.sock (all argv), PROC/agent/.sock (argv after "agent") and, as a kernel for its subagents, PROC/kernel/ (kernlib); writing PROC/state (the proc's: running|stopping), PROC/agent/status (the agent's: idle|busy|paused|stopping), its own log PROC/log ("X log" prints it) and what it keeps across a restart, PROC/agent/save.json (the timer proc keeps its list in PROC/agent/timer/list.json); exit codes go back in the reply's trailer (rule 6), 3 = taken, do not send again (ask, ctl pause -t); PROC = AOS_PROC_SELF from kernel exec; also loads an agent source folder (source v0.1.5: no cwd of its own) and runs in-process for a one-shot `S agent ask`.
import base64, collections, copy, json, os, re, signal, subprocess, sys, threading, time

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import aoslib as L
import kernlib
import agentmail

HERE = os.path.dirname(os.path.realpath(__file__))
# agent rule 19: the built-in events (12 since spec-1208; "llm" is fired since round 12: agent rule 41).
EVENTS = ['received', 'done', 'tool', 'llm_failed', 'status', 'cancelled', 'started', 'parked', 'llm',
          'before_received', 'before_tool', 'before_llm']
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
TAKEN = 3              # agent rule 5: taken (the sentence or the request), not done yet; do not send it again
TOOL_FAILED = 4        # tools-call rule 2: the tool ran but failed (it may have done part of it)
LLM_PARKED = 3         # llm rule 5: taken, no answer yet -> the round is parked (agent rule 30)
TIMERPROC = os.path.join(HERE, 'timerproc')       # agent rule 51, timer rule 1: the timer proc
MAIL_EXEC = os.path.join(HERE, 'mail-exec')       # agent rule 57: X/agent/mail/.exec is a symlink to this
TIMER_WAIT = 15        # ours: a timer command waits at most 15 s for the timer proc to be up (agent rule 53)
TIMER_TRIES = 3        # agent rule 54: three failed starts in a row and it is not started again
TIMER_FAILED_START = 5     # ours: a timer proc that ends before it says it is up, or within 5 s, did not come up
COMPACT_KEEP = 6       # compact rule 2: the last K entries stay (6 by default)
COMPACT_ASK = ('Write a summary of the conversation above. It will replace those entries in the history, so keep what is '
               'needed to go on: facts, decisions, names, file paths, numbers, and what is still to be done. Reply with the '
               'summary only.')      # compact rule 3: the English asking for it (the caller's instructions follow it)


def log(msg):
    """The process log: a running agent writes its own, PROC/log (the kernel keeps none of a target's output, user-advice
    12-07); a one-shot has no PROC, so nothing. Never the output of a call: warnings go into status (v0.1.1)."""
    if LOG['on']:      # proc rules 11, 14: "<time> agent: <one sentence>" on our stderr, which the kernel joined to PROC/log
        L.logline('agent', msg)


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
        return 1, f'cannot emit "{ev}": the {len(EVENTS)} built-in events ({" ".join(EVENTS)}) are the agent\'s own'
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


def ask_parked_text(reason, mid, root):
    """agent rule 30: an ask (no -k) whose round got exit 3 from the llm (taken, no answer yet) ends at once with exit 3:
    the reason as it is (the llm's stdout), then what became of the message; the last line is its id."""
    reason = reason.rstrip('\n')
    return (f'{reason}\nThe model took the round with this message (id {mid}) but has no answer yet (it exited 3), so the '
            f'round is parked: the message stays in the history, and it will not go along with the next message (that one '
            f'starts a round of its own). "{root} agent ctl retry {mid}" runs the parked round again; "{root} agent listen '
            f'{mid}" gets its answer then.\n{mid}')


def stopped_text(mid, root):
    """agent rules 44, 47: an ask (or the line a chat waits on) still waiting when the agent is stopped: exit 3."""
    return (f'agent stopped. The message (id {mid}) is kept: it will be answered after the agent is started again. Use '
            f'"{root} agent listen {mid}" to get the answer then.\n{mid}')


def from_check(frm):
    """agent rule 35: --from <root> takes absolute paths only (as kernel rule 9 reads them) -> (exit code, English) or None."""
    return L.path_check('--from', frm, 'a --from is the root of who said it (give an absolute path)')


def watch_hangup(conn, ev, why):
    """tools-call rule 4: the caller closed the whole connection (not just its writing half, which is how stdin ends)
    before the reply was read -> set ev (the tool is stopped). Ends when ev is set. A unix socket shows POLLHUP only when
    both halves are shut."""
    import select
    try:
        po = select.poll()
        po.register(conn.fileno(), select.POLLHUP | select.POLLERR)
    except (OSError, ValueError):
        return
    while not ev.is_set():
        try:
            r = po.poll(100)
        except OSError:
            return
        if any(m & (select.POLLHUP | select.POLLERR) for _, m in r):
            why['hup'] = True
            ev.set()
            return


# ---------- the source folder (source v0.1.3) ----------

def load_source(S):
    """Defaults of a source folder S: S/agent/{llm,system,tools/,hooks/<event>/{notify,blockable}/}. Warnings go to
    d['warnings'] (never stderr): the running one shows them in its status; the read-only S commands drop them."""
    ad = os.path.join(S, 'agent')
    d = {'llm_line': '', 'llm': [], 'system': '', 'history': [], 'tools': {}, 'hooks': {}, 'warnings': []}
    log = d['warnings'].append       # no S/agent/cwd any more (source v0.1.5, part 126): the cwd is the proc's, not the agent's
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


def tool_jsons(tools, descs=None, warn=None):
    """agent rule 18: tools ls -j -- one tooldef JSON a line, the one sent to the model (name = the registered name,
    description = the --desc one when given); one that cannot be read is left out (warn(msg) when given)."""
    out = ''
    for name, path in tools.items():
        try:
            td = L.read_tooldef(path)
        except ValueError as e:
            if warn:
                warn(f'tool "{name}" left out of tools ls -j: {e}')
            continue
        td['name'] = name
        if descs and name in descs:
            td['description'] = descs[name]
        out += json.dumps(td, ensure_ascii=False) + '\n'
    return out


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

def usage_of(reply):
    """agent rule 38: the reply's "usage" when it is an object whose in and out are whole numbers 0 or more (other keys
    such as "cached" are kept as they are, not looked at); else None (taken as not given: not an error, not guessed)."""
    u = reply.get('usage') if isinstance(reply, dict) else None
    ok = lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= 0
    return u if isinstance(u, dict) and ok(u.get('in')) and ok(u.get('out')) else None


class Agent(agentmail.MailMixin):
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
        self.cwd = None           # proc v0.1.2 cwd (the proc's; the agent has none of its own, v0.1.13): where its tools,
                                  # hooks and llm run (None = the caller's, a one-shot)
        self.cwd_set = None       # one given by "cwd set" (kept across a restart, so it wins then)
        self.kernel = None        # agent v0.1.10: a running agent is a kernel for its subagents (PROC/kernel/)
        self.inbox, self.answers, self.known = [], {}, set()
        self.round = None
        self.stalled = None       # v0.1.3: {"ids", "added", "reason"} of a round that stopped (llm failed / before_llm blocked)
        self.stall_notes = {}     # id -> the reason (as it is) its round last stopped or was parked (an ask without -k ends on it, 3)
        self.parked = []          # agent rule 30: the parked rounds (llm exit 3), each {"ids", "added", "reason", "entries", "seq"}
        self.retryq = []          # agent rule 31: stopped rounds put back by ctl retry, run before new messages
        self.seq = 0              # the order stopped rounds stopped in (ctl retry with no id runs them in that order)
        self.down = False         # agent rules 43-50: the loop has ended (stopped): callers still waiting answer now
        self.ext = {}             # tools-call: ext id -> the cancel event of a call from outside still running
        self.ext_n = 0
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
        self.usage = {'last': None, 'calls': 0, 'known': 0, 'in': 0, 'out': 0}     # agent rule 39 (kept: rule 26)
        self.mail = self.mail_new()      # agent rule 58: the mailbox (kept)
        self.compacting = False   # compact rule 1: one at a time; status line 2 says "compacting"
        self.compact_ev = None    # set on ctl stop: the compact running gives up (compact rule 6)
        self.timer = None         # agent rules 51-55: the TimerLink of a running agent
        self.srvs = []            # PROC/.sock and PROC/agent/.sock (taken away the moment it starts to stop: rule 60)
        self.up = threading.Event()   # set after started (and the new_mail of what came while it was stopped): agent
                                      # rule 58 -- a mail command before that waits, so it does not take the spool first
        self.update_state()

    def apply_source(self, d):
        self.llm, self.system = list(d['llm']), d['system']
        self.history = copy.deepcopy(d['history'])
        self.tools = dict(d['tools'])
        self.descs = {}
        self.hooks = copy.deepcopy(d['hooks'])
        self.warnings = list(d['warnings'])[-MAX_WARNINGS:]
        self.update_state()

    # ----- kept across a restart (kernel start / wake, agent rules 26, 34): PROC/agent/save.json -----
    SAVED = ('n', 'llm', 'system', 'history', 'tools', 'descs', 'hooks', 'goal', 'cwd_set', 'usage', 'mail')

    def group_out(self, g, where):
        """A stopped round for save.json: its history entries by their place in the history (they are the same objects)."""
        at = {id(e): i for i, e in enumerate(self.history)}
        return {'ids': list(g['ids']), 'added': [at[id(e)] for e in g['added'] if id(e) in at],
                'entries': {i: at[id(e)] for i, e in g['entries'].items() if id(e) in at},
                'reason': g.get('reason', ''), 'seq': g.get('seq', 0), 'where': where}

    def group_in(self, d):
        h = self.history
        ok = lambda i: isinstance(i, int) and 0 <= i < len(h)
        return {'ids': list(d.get('ids') or []), 'added': [h[i] for i in d.get('added') or [] if ok(i)],
                'entries': {k: h[i] for k, i in (d.get('entries') or {}).items() if ok(i)},
                'reason': d.get('reason', ''), 'seq': d.get('seq', 0)}

    def save(self):
        if not self.proc:
            return
        with self.cv:
            d = {k: getattr(self, k) for k in self.SAVED}
            # agent rule 34: the stopped rounds go with the ids; ones put back by ctl retry but not run yet go back
            # where they came from; who was answered what (so listen <id> still works after a restart)
            gs = ([self.group_out(self.stalled, 'stalled')] if self.stalled else []) + \
                 [self.group_out(g, 'parked') for g in self.parked] + \
                 [self.group_out(g, g.get('kind', 'stalled')) for g in self.retryq]
            d.update(groups=gs, known=sorted(self.known), answers={k: list(v) for k, v in self.answers.items()})
            d = json.dumps(d, ensure_ascii=False)
        with self.save_lock:
            write_file(os.path.join(self.proc, 'agent', 'save.json'), d)

    def restore(self):
        """After apply_source: what the agent had when it stopped wins over the source's defaults. False = nothing
        readable kept (then it starts from its source: started's "init" is true, agent rule 21)."""
        try:
            with open(os.path.join(self.proc, 'agent', 'save.json'), encoding='utf-8') as fh:
                d = json.load(fh)
            if not isinstance(d, dict):
                return False
        except (OSError, ValueError):
            return False
        with self.cv:
            for k in self.SAVED:
                if k in d:
                    setattr(self, k, d[k])
            self.known = set(d.get('known') or [])
            self.answers = {k: tuple(v) for k, v in (d.get('answers') or {}).items()}
            for gd in d.get('groups') or []:
                g = self.group_in(gd)
                if not g['ids']:
                    continue
                self.seq = max(self.seq, g['seq'])
                if gd.get('where') == 'parked':
                    self.parked.append(g)
                else:
                    self.merge_stalled(g)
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
            if self.compacting:      # compact rule 1: line 1 is paused (it is ctl pause), then this line
                lines.append('compacting')
            if self.stalled:
                lines.append(f'waiting: {" ".join(self.stalled["ids"])} (their round stopped: {self.stalled["reason"]}; '
                             'they go to the model with the next message, or agent ctl retry; agent ctl cancel drops them)')
            for g in self.parked:      # agent rule 30 (this line is ours)
                lines.append(f'parked: {" ".join(g["ids"])} (the model took the round, no answer yet: '
                             f'{L.one_line(g["reason"], 300)}; agent ctl retry reruns it)')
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

    def merge_stalled(self, g):
        """(with self.cv held) a stopped round that waits to go along with the next message (agent rule 14); when one
        waits already, they become one."""
        if self.stalled is None:
            self.seq += 1
            self.stalled = {'ids': [], 'added': [], 'entries': {}, 'reason': g.get('reason', ''), 'seq': self.seq}
        st = self.stalled
        st['ids'] += [i for i in g['ids'] if i not in st['ids']]
        st['added'] += [e for e in g['added'] if not any(e is x for x in st['added'])]
        st['entries'].update(g['entries'])
        st['reason'] = g.get('reason') or st['reason']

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
            self.call_hook(event, n, h, ev)

    def call_hook(self, event, n, h, ev):
        """Run one hook -> (exit code, stdout), or None when it could not be started at all (hook rule 12: the target is
        not there, cannot be executed, or nobody answers its socket): then the agent logs one English warning line and
        lets it through, blockable or not."""
        ns = {}
        rc, out = L.call_capture(h['target'], [], ev, timeout=h['timeout'], procs=self.children, env=self.hook_env(event),
                                 cwd=self.cwd, nostart=ns)
        if 'why' in ns:
            log(f'{event} hook {n} could not be started ({ns["why"]}); let it through')
            return None
        return rc, out

    def gate(self, event, data):
        """Queue the notify hooks, then run the blockable ones in order; the first non-0 (or crash, or timeout) blocks
        (hook rules 9, 10); one that could not be started lets it through and the next one runs (hook rule 12).
        Returns (hook name, reason) or None."""
        self.fire(event, data)
        ev = json.dumps({'event': event, 'agent': self.proc, **data}, ensure_ascii=False).encode()
        for n, h in self._hooks(event, True):
            res = self.call_hook(event, n, h, ev)
            if res is None:
                continue
            rc, out = res
            if rc != 0:
                return n, out.strip() or f'blocked by hook {n} (exit {rc})'
        return None

    def gate_tool(self, name, cid, args):
        """agent rule 22: before_tool. The notify hooks get the event as it is now (the args before any change); then the
        blockable ones in order, each with the args as the ones before it left them ("orig_args" = the first ones, once
        changed). A blockable hook: non-0 / crash / timeout blocks; 0 with an empty stdout lets it through unchanged; 0 with
        {"args": {...}} lets it through with those args; 0 with anything else lets it through unchanged and logs a warning
        (never told to the model). One that could not be started counts as no change (agent rule 25).
        -> (blocked (name, reason) or None, args, orig_args or None)."""
        base = {'name': name, 'id': cid, 'args': args}
        self.fire('before_tool', base)
        orig, cur = args, args
        for n, h in self._hooks('before_tool', True):
            d = {'name': name, 'id': cid, 'args': cur}
            if cur is not orig:
                d['orig_args'] = orig
            ev = json.dumps({'event': 'before_tool', 'agent': self.proc, **d}, ensure_ascii=False).encode()
            res = self.call_hook('before_tool', n, h, ev)
            if res is None:
                continue
            rc, out = res
            if rc != 0:
                return (n, out.strip() or f'blocked by hook {n} (exit {rc})'), cur, None
            if not out.strip():
                continue
            try:
                v = json.loads(out)
            except ValueError:
                v = None
            if isinstance(v, dict) and list(v) == ['args'] and isinstance(v['args'], dict):
                cur = v['args']
                continue
            log(f'before_tool hook {n} printed something other than {{"args": {{...}}}}; ignored it')
        return None, cur, (orig if cur is not orig else None)

    # ----- talking (agent rules 1-6, 14, 30, 35-37, 43-50) -----
    def say(self, text, queue=False, box=None, frm=None):
        """box (from ask -t): box['abort'] set = the ask gave up while the before_received hooks ran, so do not take it in;
        box['mid'] is set the moment it is taken in. frm: --from (agent rule 35), kept with the message (rule 37)."""
        if self.stopping:
            return 1, 'agent is stopping'
        fd = {'from': frm} if frm else {}
        blocked = self.gate('before_received', {'text': text, 'queue': queue, **fd})
        if blocked is not None:     # say "taken" = past the blockable before_received hooks (user-advice 12-07)
            return 1, f'not taken: the before_received hook "{blocked[0]}" blocked it: {blocked[1]}'
        with self.cv:
            if box is not None and box.get('abort'):
                return 1, 'withdrawn (the ask timed out while the before_received hooks ran)'
            if self.stopping:
                return 1, 'agent is stopping'
            self.n += 1
            mid = f'm{self.n}'
            self.inbox.append({'id': mid, 'text': text, 'queue': queue, **fd})
            self.known.add(mid)
            if box is not None:
                box['mid'] = mid
            self.cv.notify_all()
        self.fire('received', {'id': mid, 'text': text, 'queue': queue, **fd})
        return 0, mid

    def listen(self, mid, end=None):
        """Wait for the answer; with end (a time.time()), give up then and return None. Agent rule 43: when the agent is
        stopped, a listen still waiting ends now, exit 1 "agent stopped" (the message is kept: listen again after a restart)."""
        with self.cv:
            if mid not in self.known:
                return 1, f'unknown id "{mid}"'
            while mid not in self.answers:
                if self.down:
                    return 1, 'agent stopped'
                if end is None:
                    self.cv.wait()
                    continue
                left = end - time.time()
                if left <= 0:
                    return None
                self.cv.wait(left)
            return self.answers[mid]

    def ask(self, text, queue=False, timeout=ASK_TIMEOUT, keep=False, frm=None):
        """agent rule 2: say, wait for the answer at most timeout s; on timeout withdraw it if it was not taken in yet
        (exit 124), else exit 3 (taken: do not send it again; the last line is its id). Rule 14: when the round it is in
        stops (llm failed / before_llm blocked) it ends at once with exit 3 ("llm failed|blocked: ...", the message stays);
        rule 30: so when the round is parked (the llm exited 3); keep (-k, --keep-waiting) waits on for the answer or the -t
        instead. Rule 44: when the agent is stopped, exit 3 at once (kept; -k too)."""
        end = time.time() + timeout
        box = {}
        th = threading.Thread(target=lambda: box.__setitem__('said', self.say(text, queue, box, frm)), daemon=True)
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
            while mid not in self.answers and (keep or mid not in self.stall_notes) and not self.down:
                left = end - time.time()
                if left <= 0:
                    break
                self.cv.wait(left)
            if mid in self.answers:
                return self.answers[mid]
            if self.down and not self.oneshot:
                return TAKEN, stopped_text(mid, self.root())
            if not keep and mid in self.stall_notes:
                note = self.stall_notes[mid]
                if note.startswith('parked: '):
                    return TAKEN, ask_parked_text(note[len('parked: '):], mid, self.root())
                return TAKEN, ask_stalled_text(note, mid, self.root())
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

    def chat(self, stdin, out, keep=False, frm=None):
        """agent rule 4: read a line, say it, print its answer, the next line... until stdin ends. Rule 14: when the round of
        a line stops (llm failed / blocked), print "(llm failed: <reason>)" (or "(llm blocked: ...)") and read the next
        line; that one takes the stopped ones along and their one answer is printed once. Rule 30: a parked round prints
        "(parked: <reason>)" and the next line starts a round of its own. keep (-k): wait as before. Rule 47: when the agent
        is stopped while a line waits for its answer, end at once with exit 3 (the line is kept). Exit (rules 4, 6, 48):
        0 all answered; 1 a line was refused or failed; 3 a line still waits in a stopped or parked round (the last line
        printed is its id; 3 wins over 1)."""
        bad, pending = False, []      # pending: the ids of our lines whose rounds stopped or were parked (not answered yet)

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
            pending = [p for p in pending if not shown(p)]     # answered meanwhile (a retry, or someone else's round)
            rc, mid = self.say(text, frm=frm)
            if rc:
                out.write(f'(refused: {L.one_line(mid)})\n')
                bad = True
                continue
            with self.cv:
                while mid not in self.answers and (keep or mid not in self.stall_notes) and not self.down:
                    self.cv.wait()
                answered = mid in self.answers
                note = None if answered or self.down else self.stall_notes[mid]
            if not answered and self.down:
                out.write(stopped_text(mid, self.root()) + '\n')
                return TAKEN
            if note is not None:
                out.write(f'({L.one_line(note)})\n')
                pending.append(mid)
                continue
            shown(mid)
            with self.cv:      # the stopped ones that rode along share this answer (printed once): no longer pending
                pending = [p for p in pending if p not in self.answers]
        pending = [p for p in pending if not shown(p)]
        if pending:
            out.write(pending[-1] + '\n')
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
                while not self.stopping and (self.paused or (not self.inbox and not self.retryq)):
                    self.cv.wait()
                if self.stopping:
                    break
                if self.retryq:     # agent rule 31: a round put back by ctl retry goes before the messages not taken in
                    g = self.retryq.pop(0)
                    r = {'ids': list(g['ids']), 'cancel': threading.Event(), 'tools_used': 0, 'added': list(g['added']),
                         'entries': dict(g['entries']), 'retry': True, 'kind': g.get('kind', 'stalled')}
                else:
                    m = self.inbox.pop(0)
                    r = {'ids': [m['id']], 'cancel': threading.Event(), 'tools_used': 0, 'added': [], 'entries': {}}
                    if self.stalled:    # agent rule 14: the sentences of a stopped round ride along, share this round's answer
                        r['ids'][:0] = self.stalled['ids']
                        r['added'] = list(self.stalled['added'])
                        r['entries'].update(self.stalled['entries'])
                        self.stalled = None
                    self.take(r, m)
                self.round = r
            self.update_state()
            try:
                self.run_round(r)
            except Exception as e:
                log(f'round failed: {type(e).__name__}')
                self.warn(f'a round failed inside the agent: {e!r}')
                self.finish(r, 1, f'internal error: {e!r}')
        # agent rule 26: what was not answered when it stopped stays in the history, as a round that did not go through
        # (it goes with the next message after a restart); the messages not taken in yet too (rule 44 keeps them)
        with self.cv:
            if self.inbox:
                g = {'ids': [], 'added': [], 'entries': {}, 'reason': 'the agent stopped'}
                for m in self.inbox:
                    self.take(g, m)
                    g['ids'].append(m['id'])
                self.inbox.clear()
                self.merge_stalled(g)
            for g in self.retryq:
                self.keep_group(g, g.get('kind', 'stalled'))
            self.retryq.clear()
            self.down = True
            self.cv.notify_all()

    def keep_group(self, g, kind):
        """(with self.cv held) a stopped round goes back where it waits: parked (rule 30) or along with the next one."""
        if kind == 'parked':
            self.seq += 1
            g['seq'] = self.seq
            self.parked.append(g)
        else:
            self.merge_stalled(g)

    def add(self, r, e):
        self.history.append(e)
        r['added'].append(e)

    def take(self, r, m):
        """A sentence into the round's history; its entry is kept by id (ctl cancel <id> drops just that one). Its --from
        goes into that history entry (agent rule 37)."""
        e = {'role': 'user', 'text': m['text']}
        if m.get('from'):
            e['from'] = m['from']
        self.add(r, e)
        r['entries'][m['id']] = e

    def halted(self):
        """Why a round ended without its answer: a cancel, or the agent stopping."""
        return 'agent stopped' if self.stopping else 'cancelled'

    def step(self, r, absorb):
        """Between two steps: wait while paused; before asking the model, take in the new non-queued messages (not in a
        round put back by ctl retry: agent rule 31). False = drop this round."""
        with self.cv:
            while self.paused and not r['cancel'].is_set() and not self.stopping:
                self.gate_waiting = True
                self.update_state()
                self.cv.wait()
            self.gate_waiting = False
            if absorb and not r.get('retry') and not r['cancel'].is_set():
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
            if not llm:      # agent rule 16: never called out: "exit" is null
                self.fire('llm_failed', {'exit': None, 'reason': 'no llm set'})
                return self.finish(r, 1, 'llm failed: no llm set', stall=True)
            tools = self.tooldefs()
            with self.cv:
                # agent rule 29: "round" = the sentences this round answers (with their --from, rule 37)
                rnd = []
                for i in r['ids']:
                    e = r['entries'].get(i) or {}
                    rnd.append({'id': i, 'text': e.get('text', ''), **({'from': e['from']} if e.get('from') else {})})
                req = {'system': self.system, 'history': copy.deepcopy(self.history), 'tools': tools, 'round': rnd}
            ns = {}
            t0 = time.time()
            rc, out = L.call_capture(llm[0], llm[1:], json.dumps(req, ensure_ascii=False).encode(), timeout=LLM_TIMEOUT,
                                     cancel=r['cancel'], procs=self.children, cwd=self.cwd, nostart=ns)
            sec = round(time.time() - t0, 3)
            if r['cancel'].is_set() or self.stopping:
                return self.finish(r, 1, self.halted())
            if rc == LLM_PARKED and 'why' not in ns and not self.oneshot:
                # agent rule 30: taken, no answer yet -> parked; no llm_failed, the event parked (reason = its stdout)
                self.fire('parked', {'ids': list(r['ids']), 'reason': out})
                return self.finish(r, 1, out, park=True)
            reply = None
            if rc == 0:
                try:
                    reply = json.loads(out)
                except ValueError:
                    pass
                # agent rule 15: keys the agent does not know are left alone (not an error)
                if not isinstance(reply, dict) or not isinstance(reply.get('text', ''), str) \
                        or not isinstance(reply.get('calls') or [], list):
                    reply, out = None, f'llm reply is not {{"text", "calls"}} JSON: {out.strip()[:200]}'
            if reply is None:
                reason = ns.get('why') or out.strip() or f'exit {rc}'
                # agent rule 16: "exit" = the llm's exit code (0 when its reply was not readable; 125 no trailer);
                # null when it could not be called at all (no path, not executable, nobody on its socket); rule 41: "sec"
                # too, but not with a null exit (it never went out)
                self.fire('llm_failed', {'exit': None, 'reason': reason} if 'why' in ns else
                          {'exit': rc, 'reason': reason, 'sec': sec})
                return self.finish(r, 1, f'llm failed: {reason}', stall=True)
            self.llm_done(reply, sec)
            calls = reply.get('calls') or []
            entry = {'role': 'assistant', 'text': reply.get('text', '')}
            if calls:
                entry['calls'] = calls
            else:      # agent rule 33: the round's last assistant entry carries the ids it answers
                entry['ids'] = list(r['ids'])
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

    def llm_done(self, reply, sec, compact=False):
        """A model call that went through (exit 0, a readable reply): agent rules 38, 39 -- last (not for compact's call:
        compact rule 11) and total; rule 41 -- the event llm {"agent", "sec"} (+ "usage" as it is when it has one;
        + "compact": true for compact's call, compact rule 12)."""
        u = usage_of(reply)
        with self.cv:
            us = self.usage
            us['calls'] += 1
            if u is not None:
                us['known'] += 1
                us['in'] += u['in']
                us['out'] += u['out']
            if not compact:
                us['last'] = copy.deepcopy(u)
        self.fire('llm', {'sec': sec, **({'usage': u} if u is not None else {}), **({'compact': True} if compact else {})})

    def tokens(self, as_json):
        """agent rule 40: X agent tokens."""
        with self.cv:
            us = copy.deepcopy(self.usage)
        last, k = us['last'], us['known']
        if as_json:
            return json.dumps({'last': last, 'total': {'calls': us['calls'], 'known': k, 'in': us['in'], 'out': us['out']}},
                              ensure_ascii=False) + '\n'
        s = 'last\t' + (f'{last["in"]}\t{last["out"]}' if last else '-\t-') + '\n'
        s += f'total\t{us["calls"]}\t' + (f'{us["in"]}\t{us["out"]}' if k else '-\t-') + '\n'
        if us['calls'] > k:
            s += f'({us["calls"] - k} calls without usage)\n'
        return s

    def tool_env(self):
        env = dict(os.environ)
        if self.proc:
            env[SELF_ENV] = self.proc
            env[kernlib.KERNEL_ENV] = self.proc     # our own: a tool that starts a subagent hangs it under this agent
        return env

    def run_tool(self, r, c):
        """A tool call of the model: find, check the inputSchema (agent rule 17), before_tool (rule 22: -b may block or
        change the args), run, the event tool (rule 24). The history keeps the model's own args."""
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
        if errs:   # agent rule 17: not run; the error goes back to the model as the result
            return 'invalid arguments: ' + '; '.join(errs), False
        blocked, args2, orig = self.gate_tool(name, cid, args)
        if blocked is not None:
            return f'blocked: {blocked[1]}', False
        t0 = time.time()
        rc, out = L.call_capture(path, [], json.dumps(args2, ensure_ascii=False).encode(), timeout=TOOL_TIMEOUT,
                                 cancel=r['cancel'], env=self.tool_env(), procs=self.children, cwd=self.cwd)
        sec = round(time.time() - t0, 3)
        r['tools_used'] += 1
        ok = rc == 0
        text = out.rstrip('\n') if ok else f'error (exit {rc}): {out.rstrip()}'
        self.fire('tool', {'name': name, 'args': args2, **({'orig_args': orig} if orig is not None else {}), 'id': cid,
                           'ok': ok, 'exit': rc, 'result': text, 'sec': sec})     # agent rule 41: "sec"
        return text, ok

    def tools_call(self, name, data, conn=None):
        """tools-call rules 1-7: a tool called from outside (X agent tools call <name>, the args JSON on stdin): the same
        way as the model's (find, inputSchema, before_tool, run, the event tool) but apart from the rounds: not in the
        history, not counted in done's "tools", any number at once, busy or paused. -> (exit code, stdout, raw):
        0 = it ran and exited 0 (stdout = its stdout as it is); 4 = it ran and failed; other = it did not run."""
        with self.cv:
            if self.stopping:
                return 1, 'tools call: the agent is stopping, so it takes no new calls (the tool did not run)', False
            path = self.tools.get(name)
        if not path:
            return 1, f'tools call: no tool named "{name}" (agent tools ls lists them); the tool did not run', False
        try:
            args = json.loads(data) if data.strip() else {}
        except ValueError as e:
            return 1, f'tools call: the arguments on stdin are not JSON ({e}); the tool did not run', False
        if not isinstance(args, dict):
            return 1, 'tools call: the arguments on stdin are not a JSON object; the tool did not run', False
        try:
            td = L.read_tooldef(path)
        except ValueError as e:
            return 1, f'tools call: {e}; the tool did not run', False
        errs = L.validate(args, td.get('inputSchema'))
        if errs:
            return 1, 'tools call: invalid arguments: ' + '; '.join(errs) + '; the tool did not run', False
        with self.cv:
            self.ext_n += 1
            cid = f'ext-{self.ext_n}'      # tools-call rules 6, 7: ours, apart from the model's ids (c<N>-<K>)
            ev = threading.Event()
            self.ext[cid] = ev
        try:
            blocked, args2, orig = self.gate_tool(name, cid, args)
            if blocked is not None:
                return 1, f'tools call: the before_tool hook "{blocked[0]}" blocked it: {blocked[1]}', False
            why = {}
            if conn is not None:      # tools-call rule 4: the caller closed the whole connection -> stop the tool
                threading.Thread(target=watch_hangup, args=(conn, ev, why), daemon=True).start()
            ns = {}
            t0 = time.time()
            rc, out = L.call_capture(path, [], json.dumps(args2, ensure_ascii=False).encode(), timeout=TOOL_TIMEOUT,
                                     cancel=ev, env=self.tool_env(), procs=self.children, cwd=self.cwd, nostart=ns,
                                     partial=True)
            sec = round(time.time() - t0, 3)
        finally:
            with self.cv:
                self.ext.pop(cid, None)
            ev.set()       # ends the hang-up watcher
        if 'why' in ns:
            return 1, f'tools call: the tool could not be started ({ns["why"]}); it did not run', False
        ok = rc == 0
        text = out.rstrip('\n') if ok else f'error (exit {rc}): {out.rstrip()}'
        self.fire('tool', {'name': name, 'args': args2, **({'orig_args': orig} if orig is not None else {}), 'id': cid,
                           'ok': ok, 'exit': rc, 'result': text, 'sec': sec})
        if ok:
            return 0, out, True
        if rc in (124, 130):      # the agent ended it: what it printed, then a line saying so
            body = out
            why_ = ('it ran out of its time (%d s)' % TOOL_TIMEOUT if rc == 124 else
                    'the caller closed the connection' if why.get('hup') else 'the agent is stopping')
            body = body + ('' if not body or body.endswith('\n') else '\n')
            return TOOL_FAILED, body + f'tools call: the agent stopped the tool ({why_}); it may have done part of it.\n', True
        return TOOL_FAILED, out, True

    def finish(self, r, rc, text, stall=False, park=False):
        """stall (agent rule 14: the llm call failed, or before_llm blocked it): the round stops and goes back to idle; its
        sentences stay in the history unanswered and go with the next one (listen keeps waiting). park (rule 30: the llm
        exited 3): the same, but the round waits on its own until ctl retry. The agent stopping (rule 26): the round is
        kept as one that did not go through (it goes with the next message after a restart)."""
        cancelled = None
        with self.cv:
            g = {'ids': list(r['ids']), 'added': list(r['added']), 'entries': dict(r['entries'])}
            if rc and self.stopping and not self.oneshot:
                g['reason'] = 'the agent stopped'
                self.keep_group(g, 'parked' if r.get('kind') == 'parked' else 'stalled')
            elif rc and r['cancel'].is_set():   # ctl cancel: all this round put in the history goes, the sentences too
                ids = {id(e) for e in r['added']}
                self.history[:] = [e for e in self.history if id(e) not in ids]
                cancelled = list(r['ids'])
                for i in r['ids']:
                    self.answers[i] = (1, 'cancelled')
                    self.stall_notes.pop(i, None)
            elif (stall or park) and self.oneshot:     # a one-shot has no next round: it fails (1), the reason on one line
                for i in r['ids']:
                    self.answers[i] = (1, L.one_line(text if stall else 'llm parked the round: ' + text))
            elif park:
                g['reason'] = text
                self.keep_group(g, 'parked')
                for i in r['ids']:
                    self.stall_notes[i] = 'parked: ' + text
            elif stall:
                g['reason'] = L.one_line(text, 300)     # for the status "waiting:" line (and an ask -k timeout)
                self.merge_stalled(g)
                for i in r['ids']:      # an ask (no -k) waiting on one of them ends at once, the reason as it is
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
        if rc == 0:     # "tools" = how many tool calls ran in this round
            self.fire('done', {'ids': r['ids'], 'answer': text, 'tools': r['tools_used'], 'pending': pending})
        self.save()

    # ----- ctl (proc rule 1; agent rules 7, 9-12, 31, 32) -----
    def stop(self):
        with self.cv:
            if self.stopping:
                return
            self.stopping = True
            if self.round:
                self.round['cancel'].set()
            for ev in self.ext.values():      # tools-call rule 3: the calls from outside still running are ended (exit 4)
                ev.set()
            if self.compact_ev is not None:     # compact rule 6: a compact half done gives up, the history stays
                self.compact_ev.set()
            self.cv.notify_all()
        # agent rule 60: X/.sock and X/agent/.sock go the moment it starts to stop (the calls in hand are still answered);
        # a put after this finds X/agent/mail/.exec (mail rule 4)
        L.stop_listening(self.srvs)
        if self.timer is not None:      # agent rule 53: the timer first (no more times; the calls it runs are ended)
            self.timer.stop()
        self.update_state()

    def stopped_groups(self):
        """(with self.cv held) every stopped round: along-with-the-next (stalled), parked, put back by retry."""
        return ([self.stalled] if self.stalled else []) + list(self.parked) + list(self.retryq)

    def drop_group(self, g):
        """(with self.cv held) drop a stopped round: what it put in the history goes (its sentences too), their listen (and
        ask -k) get "cancelled"."""
        ids = {id(e) for e in g['added']}
        self.history[:] = [e for e in self.history if id(e) not in ids]
        for i in g['ids']:
            self.answers[i] = (1, 'cancelled')
            self.stall_notes.pop(i, None)
        if g is self.stalled:
            self.stalled = None
        self.parked = [x for x in self.parked if x is not g]
        self.retryq = [x for x in self.retryq if x is not g]
        return list(g['ids'])

    def drop_one(self, g, mid):
        """agent rule 10 (with self.cv held): drop just that sentence of a stopped round -- its line in the history goes,
        its listen (and ask -k) get "cancelled"; the others keep waiting. When it was the last one, the rest of that round
        (the model's calls and their results) goes too."""
        e = g['entries'].pop(mid, None)
        if e is not None:
            self.history[:] = [x for x in self.history if x is not e]
            g['added'] = [x for x in g['added'] if x is not e]
        g['ids'].remove(mid)
        self.answers[mid] = (1, 'cancelled')
        self.stall_notes.pop(mid, None)
        if not g['ids']:
            self.drop_group(g)

    def kill_children(self):
        for p in list(self.children):
            L.killpg(p)

    def ctl(self, what, timeout=None, mid=None):
        """agent rule 7 X agent ctl pause|resume|cancel|retry (no stop: that is the proc's X ctl stop). pause -t S: wait at
        most S s for it to stop; then exit 3 (the request stays, it stops later). Rules 9, 10, 32 cancel [<id>]: no id =
        the round running and every stopped round (along-with-the-next, parked, put back by retry); an id = just that
        sentence of a stopped round. Fires cancelled {"ids"} for what it dropped (a running round's ids go out when the
        round has ended). Rule 31 retry [<id>]: put the stopped rounds (or the one with that id) back, in the order they
        stopped; they run after the round running now, before the messages not taken in."""
        dropped = None
        with self.cv:
            if what == 'pause':
                self.paused = True
            elif what == 'resume':
                self.paused = False
            elif what == 'retry':
                gs = [g for g in ([self.stalled] if self.stalled else []) + list(self.parked)]
                if mid is not None:
                    gs = [g for g in gs if mid in g['ids']]
                    if not gs:
                        why = ('no such id' if mid not in self.known else 'already answered or dropped'
                               if mid in self.answers else 'it is queued, running, or put back by retry already')
                        return 1, (f'nothing to retry: {mid} is not in a stopped round ({why}); only rounds that stopped '
                                   '(the model call failed or was blocked) or were parked can be retried')
                elif not gs:
                    return 1, 'nothing to retry: no round has stopped or been parked'
                for g in sorted(gs, key=lambda g: g.get('seq', 0)):
                    g['kind'] = 'stalled' if g is self.stalled else 'parked'
                    if g is self.stalled:
                        self.stalled = None
                    else:
                        self.parked = [x for x in self.parked if x is not g]
                    self.retryq.append(g)
            elif what == 'cancel' and mid is not None:
                g = next((g for g in self.stopped_groups() if mid in g['ids']), None)
                if g is not None:
                    self.drop_one(g, mid)
                    dropped = [mid]
                elif mid not in self.known:
                    return 1, f'unknown id "{mid}"'
                elif self.round is not None and mid in self.round['ids']:
                    return 1, (f'{mid} is in the round running now, not waiting: "agent ctl cancel" (no id) drops that whole '
                               'round')
                else:
                    return 1, (f'{mid} is not waiting in a stopped round (only those can be dropped one by one; '
                               'answered, dropped or still in the inbox)')
            elif what == 'cancel':
                gs = self.stopped_groups()
                if self.round is None and not gs:
                    return 1, 'nothing to cancel: the agent is not in a round, and no stopped round has messages waiting'
                if self.round is not None:
                    self.round['cancel'].set()
                dropped = [i for g in gs for i in self.drop_group(g)]
            self.cv.notify_all()
        self.update_state()
        if dropped:
            self.fire('cancelled', {'ids': dropped})
        if what != 'pause':
            return 0, ''
        end = None if timeout is None else time.time() + timeout
        with self.cv:      # pause answers once it really stopped between two steps (status: paused)
            while self.state != 'paused':
                if self.stopping:
                    return 1, 'the agent is stopping'
                if not self.paused:
                    return 1, 'resumed (by someone else) before it came to a stop'
                if end is not None and time.time() >= end:     # agent rule 7 pause -t: 3, the request stays
                    return TAKEN, (f'pause timed out after {timeout:g}s: the agent is still inside a step (a tool or the '
                                   'model call is running). The pause request stays: it stops at the next point between '
                                   f'two steps (watch "{self.root()} agent status" for paused). "{self.root()} agent ctl '
                                   'resume" takes the request back.')
                self.cv.wait(0.2 if end is None else max(min(0.2, end - time.time()), 0.01))
        return 0, ''

    # ----- compact (extension compact 0.1.0) -----
    def compact(self, keep, note):
        """X agent compact [-k K] [instructions]: ctl pause (unless paused already), ask its own llm once for a summary of
        the entries before the last K (and before the first sentence not answered yet), history summarize them into one,
        ctl resume (unless it was paused already); waits until done. -> (exit code, text)."""
        with self.cv:
            if self.compacting:
                return 1, 'compact: one is running already (one at a time); call it again when that one is done'
            if self.stopping:
                return 1, 'agent stopped'
            self.compacting = True
            self.compact_ev = threading.Event()
            was_paused = self.paused
        self.update_state()
        try:
            if not was_paused:      # compact rule 1: pause first (it stops between two steps)
                rc, msg = self.ctl('pause')
                if rc:
                    return 1, ('agent stopped' if self.stopping else
                               f'compact: the agent did not stop between two steps ({msg}); nothing changed')
            rc, text = self.compact1(keep, note)
            if rc and text != 'agent stopped':
                self.emit('compact_failed', json.dumps({'agent': self.proc, 'reason': text}, ensure_ascii=False).encode())
                text = 'compact failed: ' + text + ' (the history is as it was)'
            return rc, text
        finally:
            with self.cv:
                self.compacting = False
                self.compact_ev = None
                if not was_paused and not self.stopping:     # compact rule 5: go on (one paused before stays paused)
                    self.paused = False
                self.cv.notify_all()
            self.update_state()
            self.save()

    def compact1(self, keep, note):
        with self.cv:
            h = self.history
            open_ = {id(e) for g in self.stopped_groups() + ([self.round] if self.round else []) for e in g['entries'].values()}
            end = max(len(h) - keep, 0)
            first = next((i for i, e in enumerate(h) if id(e) in open_), None)
            if first is not None:      # compact rule 2: what is not answered yet stays, and all after it
                end = min(end, first)
            while 0 < end < len(h) and h[end].get('role') == 'tool':     # not between a call and its results
                end -= 1
            if end < 2:
                return 0, 'nothing to compact'      # compact rule 2: no event; it goes on (rule 5)
            snap = list(h[:end])
            seg = copy.deepcopy(snap)
            system, llm = self.system, list(self.llm)
            ev = self.compact_ev
        if not llm:
            self.fire('llm_failed', {'exit': None, 'reason': 'no llm set', 'compact': True})
            return 1, 'no llm set'
        ask = COMPACT_ASK + ('\n' + note.strip() if note and note.strip() else '')
        req = {'system': system, 'history': seg + [{'role': 'user', 'text': ask}], 'tools': []}    # no "round" (rule 3)
        blocked = self.gate('before_llm', {'history_len': len(req['history']), 'compact': True})
        if blocked is not None:
            return 1, f'a before_llm hook "{blocked[0]}" blocked the call for the summary: {blocked[1]}'
        ns = {}
        t0 = time.time()
        rc, out = L.call_capture(llm[0], llm[1:], json.dumps(req, ensure_ascii=False).encode(), timeout=LLM_TIMEOUT,
                                 cancel=ev, procs=self.children, cwd=self.cwd, nostart=ns)
        sec = round(time.time() - t0, 3)
        if self.stopping:      # compact rule 6: a ctl stop half way: given up, the history stays
            return 1, 'agent stopped'
        if rc == LLM_PARKED and 'why' not in ns:      # rule 6: not parked, no parked event (it is not a round)
            return 1, f'the llm exited 3 (taken, no answer yet), so there is no summary: {L.one_line(out, 300)}'
        reply_ = None
        if rc == 0:
            try:
                reply_ = json.loads(out)
            except ValueError:
                pass
            if not isinstance(reply_, dict) or not isinstance(reply_.get('text', ''), str) \
                    or not isinstance(reply_.get('calls') or [], list):
                reply_, out = None, f'llm reply is not {{"text", "calls"}} JSON: {out.strip()[:200]}'
        if reply_ is None:
            reason = ns.get('why') or out.strip() or f'exit {rc}'
            self.fire('llm_failed', {'exit': None, 'reason': reason, 'compact': True} if 'why' in ns else
                      {'exit': rc, 'reason': reason, 'sec': sec, 'compact': True})
            return 1, f'llm failed: {L.one_line(reason, 300)}'
        self.llm_done(reply_, sec, compact=True)
        if reply_.get('calls'):
            return 1, 'the reply for the summary has calls (it is asked with no tools)'
        summary = reply_.get('text', '').strip()
        if not summary:
            return 1, 'the summary is empty'
        with self.cv:      # compact rule 4: compare, then change (same objects and the same content as when asked)
            h = self.history
            if len(h) < end or any(a is not b for a, b in zip(h[:end], snap)) or h[:end] != seg:
                return 1, 'the history changed while the summary was being written (history rm, set, a cancel ...)'
            h[:end] = [{'role': 'user', 'text': f'(summary of {end} earlier entries, compacted {L.now_ts()})\n{summary}'}]
            kept = len(h) - 1
            self.usage['last'] = None      # compact rule 11: not known again until the next model call
        self.emit('compacted', json.dumps({'agent': self.proc, 'replaced': end, 'kept': kept}, ensure_ascii=False).encode())
        return 0, f'compacted {end} entries into 1, kept {kept}'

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
        usage = 'usage: ctl stop | state | status | src | log | cwd [set <abs>] | kernel ... | agent ...'
        if not argv:
            raise L.UsageError(usage)
        head, rest = argv[0], argv[1:]
        if head == 'ctl':     # proc rule 1 stop
            u = ('usage: ctl stop   (the proc\'s ctl; pause, resume, cancel, retry are "agent ctl ...")')
            if rest == ['stop']:
                self.stop()
                return 0
            if rest[:1] in (['pause'], ['resume']):     # agent rule 12: this agent does not do the proc's pause / resume
                return reply(out, 2, f'ctl {rest[0]} is not supported by this agent; "agent ctl {rest[0]}" is a different '
                                     'thing')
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
                if self.timer is not None:      # timer rule 4: a target it runs itself runs in the agent's cwd now
                    self.timer.set_cwd(c)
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
        if head == 'log' and not rest:     # proc rules 4, 16: the last 20 lines (at most 1 KB, from a whole line)
            b = L.log_tail(os.path.join(self.proc, 'log')) if self.proc else None
            if b is None:
                return reply(out, 1, f'{self.root()} keeps no log ({self.root()}/log is not there)')
            out.write(b)
            return 0
        if head == 'agent':
            return self.h_agent(rest, stdin, out)
        raise L.UsageError(f'unknown call "{" ".join(argv)}" (nothing done); {usage}')     # proc rule 6

    def h_agent(self, argv, stdin, out):
        if not argv:
            raise L.UsageError('usage: agent say|ask|listen|chat|ctl|status|history|system|llm|tools|hook|emit|goal|tokens|'
                               'compact|timer|mail ...')
        sub, rest = argv[0], argv[1:]
        if sub in ('say', 'ask'):
            p = L.AP(f'agent {sub}')
            p.add_argument('--queue', action='store_true')
            p.add_argument('--from', dest='frm')     # agent rule 35: who said it (an absolute root; not checked)
            if sub == 'ask':
                p.add_argument('-t', '--timeout', type=float, default=ASK_TIMEOUT)
                p.add_argument('-k', '--keep-waiting', action='store_true')    # rule 14: do not end when the round stops
            p.add_argument('text', nargs='*')     # words starting with "-" go after "--" (argparse)
            a = p.parse_args(rest)
            if sub == "ask" and a.timeout <= 0:
                raise L.UsageError('agent ask: -t must be more than 0 seconds')
            if a.frm is not None and from_check(a.frm):
                return reply(out, *from_check(a.frm))
            frm = os.path.normpath(a.frm) if a.frm else None
            text = read_text(a.text, stdin)
            if not text.strip():
                raise L.UsageError(f'agent {sub}: empty message (give it in argv or on stdin)')
            if sub == 'ask':
                rc, ans = self.ask(text, a.queue, a.timeout, a.keep_waiting, frm)
                return reply(out, rc, ans)
            return reply(out, *self.say(text, a.queue, frm=frm))
        if sub == 'listen':
            if len(rest) != 1:
                raise L.UsageError('usage: agent listen <id>')
            return reply(out, *self.listen(rest[0]))
        if sub == 'chat':
            p = L.AP('agent chat')
            p.add_argument('-k', '--keep-waiting', action='store_true')    # rule 14: as ask -k
            p.add_argument('--from', dest='frm')       # rule 35: for every line it reads
            a = p.parse_args(rest)
            if a.frm is not None and from_check(a.frm):
                return reply(out, *from_check(a.frm))
            return self.chat(stdin, out, a.keep_waiting, os.path.normpath(a.frm) if a.frm else None)
        if sub == 'ctl':
            usage = ('usage: agent ctl pause [-t S] | resume | cancel [<id>] | retry [<id>]   (no stop here: the proc\'s '
                     '"ctl stop" does that)')
            if not rest or rest[0] not in ('pause', 'resume', 'cancel', 'retry'):
                raise L.UsageError(usage)
            if rest[0] in ('cancel', 'retry') and len(rest) == 2 and not rest[1].startswith('-'):
                return reply(out, *self.ctl(rest[0], mid=rest[1]))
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
            return self.h_tools(rest, stdin, out, getattr(out, 'c', None))
        if sub == 'hook':
            return self.h_hook(rest, out)
        if sub == 'goal':
            return self.h_goal(rest, stdin, out)
        if sub == 'tokens':      # agent rule 40
            p = L.AP('agent tokens')
            p.add_argument('-j', '--json', action='store_true')
            a = p.parse_args(rest)
            out.write(self.tokens(a.json))
            return 0
        if sub == 'compact':     # extension compact
            p = L.AP('agent compact')
            p.add_argument('-k', '--keep', type=int, default=COMPACT_KEEP)
            p.add_argument('note', nargs='*')
            a = p.parse_args(rest)
            if a.keep < 0:
                raise L.UsageError('agent compact: -k must be 0 or more')
            return reply(out, *self.compact(a.keep, read_text(a.note, stdin)))
        if sub == 'timer':       # agent rule 51: handed to the timer proc, its trailer is ours
            if self.timer is None:
                return reply(out, 1, 'agent timer: this agent has no timer proc (a one-shot agent has none)')
            data = stdin.read() if stdin is not None and rest[:1] == ['add'] else b''     # only add keeps a stdin (timer rule 2)
            rc, text = self.timer.call(rest, data)
            out.write(text)
            return rc
        if sub == 'mail':        # agent rule 56
            return self.h_mail(rest, stdin, out)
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
                role = e['role'] + (f' (from {e["from"]})' if e.get('from') else '')     # agent rule 37 (the form is ours)
                out.write(f'{i + 1}\t{role}\t{t}\n')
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

    def h_tools(self, argv, stdin, out, conn=None):
        if not argv:
            raise L.UsageError('usage: agent tools add|rm|ls [-j]|get|call ...')
        sub, rest = argv[0], argv[1:]
        if sub == 'ls':
            p = L.AP('agent tools ls')
            p.add_argument('-j', '--json', action='store_true')     # agent rule 18
            a = p.parse_args(rest)
            with self.cv:
                tools, descs = dict(self.tools), dict(self.descs)
            out.write(tool_jsons(tools, descs, self.warn) if a.json else tool_lines(tools, descs))
            return 0
        if sub == 'call':     # the extension tools-call
            if len(rest) != 1:
                raise L.UsageError('usage: agent tools call <name>   (the args JSON on stdin; none = {})')
            rc, text, raw = self.tools_call(rest[0], stdin.read().decode('utf-8', 'replace'), conn)
            if raw:            # tools-call rule 2: 0 and 4 print what the tool printed, as it is
                out.write(text)
                return rc
            return reply(out, rc, text)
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


class TimerLink:
    """agent rules 51-55, timer rule 1: the agent's side of its timer proc (./timerproc X), a child of the agent (its own
    session; not in any kernel), talked to on its stdin and stdout (JSON lines). Started after started (rule 53); a
    "X agent timer ..." that comes before it is up waits for it (at most TIMER_WAIT s). When it ends it is started again;
    TIMER_TRIES failed starts in a row (ended before it said it is up, or within TIMER_FAILED_START s) and it is not
    (rule 54: a warning in status, "X agent timer ..." fails). Its stderr is the agent's (X/log, timer rule 7). When the
    agent stops, its stdin is closed (rule 53); when the agent is gone (kill -9), its stdin ends all the same (rule 55)."""

    def __init__(self, a):
        self.a = a
        self.cv = threading.Condition()
        self.wlock = threading.Lock()
        self.p = None
        self.gen = 0             # one more each time it is started (a reply waited for from an older one never comes)
        self.ready = self.gave_up = self.quit = False
        self.replies, self.k = {}, 0
        self.thread = None

    def start(self):
        self.thread = threading.Thread(target=self.supervise, daemon=True)
        self.thread.start()

    def send(self, d):
        with self.wlock:
            p = self.p
            if p is None:
                return False
            try:
                p.stdin.write((json.dumps(d, ensure_ascii=False) + '\n').encode())
                p.stdin.flush()
                return True
            except (OSError, ValueError):
                return False

    def supervise(self):
        fails = 0
        while True:
            t0 = time.time()
            try:
                p = subprocess.Popen([sys.executable, TIMERPROC, self.a.proc], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     start_new_session=True, cwd=self.a.proc)
            except OSError as e:
                p = None
                log(f'the timer proc could not be run: {e}')
            if p is not None:
                with self.cv:
                    if self.quit:
                        p.stdin.close()
                    self.p, self.ready = p, False
                    self.gen += 1
                self.send({'op': 'cwd', 'cwd': self.a.cwd})
                for line in p.stdout:
                    try:
                        m = json.loads(line)
                    except ValueError:
                        continue
                    if m.get('ready'):
                        with self.cv:
                            self.ready = True
                            self.cv.notify_all()
                    elif 'emit' in m:       # timer rule 6: timer_failed goes out through emit
                        self.a.emit(str(m['emit']), json.dumps(m.get('data'), ensure_ascii=False).encode())
                    elif 'id' in m:
                        with self.cv:
                            self.replies[m['id']] = m
                            self.cv.notify_all()
                rc = p.wait()
            with self.cv:
                was_ready = self.ready
                self.p, self.ready = None, False
                self.cv.notify_all()
                if self.quit:
                    return
            if p is not None and was_ready and time.time() - t0 >= TIMER_FAILED_START:
                fails = 0
                log(f'the timer proc ended (exit {rc}); starting it again')
                continue
            fails += 1
            if fails >= TIMER_TRIES:      # agent rule 54
                with self.cv:
                    self.gave_up = True
                    self.cv.notify_all()
                log(f'the timer proc did not come up {fails} times in a row; not starting it again')
                self.a.warn(f'timer: the timer proc did not come up {fails} times in a row (see {self.a.proc}/log); '
                            '"agent timer ..." fails and no timer is called until the agent is started again')
                return
            log(f'the timer proc did not come up (exit {None if p is None else rc}); starting it again')
            time.sleep(0.2)

    def set_cwd(self, c):
        self.send({'op': 'cwd', 'cwd': c})

    def call(self, argv, stdin):
        """Hand "agent timer <argv>" (and its stdin) to the timer proc; its reply and exit code are ours (timer rule 1,
        base spec call rule 6). -> (exit code, text)."""
        end = time.time() + TIMER_WAIT
        with self.cv:
            while not (self.ready or self.gave_up or self.quit) and time.time() < end:
                self.cv.wait(max(end - time.time(), 0.01))
            if self.quit or self.a.stopping:
                return 1, L.err_text('agent timer: the agent is stopping')
            if self.gave_up:
                return 1, L.err_text(f'agent timer: the timer proc did not come up {TIMER_TRIES} times in a row, so it is '
                                     f'not run any more (see "{self.a.root()} log"); start the agent again to try again')
            if not self.ready:
                return 1, L.err_text(f'agent timer: the timer proc is not up (waited {TIMER_WAIT} s)')
            self.k += 1
            k, gen = self.k, self.gen
        if not self.send({'id': k, 'argv': list(argv), 'stdin': base64.b64encode(stdin or b'').decode()}):
            return 1, L.err_text('agent timer: could not hand the call to the timer proc (it ended)')
        with self.cv:
            while k not in self.replies and self.gen == gen and self.p is not None:
                self.cv.wait(1)
            m = self.replies.pop(k, None)
        if m is None:
            return 1, L.err_text('agent timer: the timer proc ended before it answered (the change may or may not have '
                                 'been made: look with "agent timer ls")')
        return int(m.get('rc', 1)), str(m.get('out', ''))

    def stop(self):
        with self.cv:
            self.quit = True
            self.cv.notify_all()
        with self.wlock:
            if self.p is not None:
                try:
                    self.p.stdin.close()
                except OSError:
                    pass

    def join(self, t):
        if self.thread is not None:
            self.thread.join(t)


def place_mail_exec(proc):
    """agent rule 57: X/agent/mail/.exec, so a letter can still be put while it is stopped or asleep (mail rule 4); put
    on the first start and left there (a symlink to ./mail-exec)."""
    d = os.path.join(proc, 'agent', 'mail')
    os.makedirs(d, exist_ok=True)
    e = os.path.join(d, '.exec')
    if os.path.islink(e) and os.readlink(e) == MAIL_EXEC:
        return
    if os.path.lexists(e):
        os.unlink(e)
    os.symlink(MAIL_EXEC, e)


def run(S, proc):
    """`S/.exec` with no argv and AOS_PROC_SELF=PROC (kernel v0.1.0): become a running agent with S's defaults (and what
    it had when it last stopped, PROC/agent/save.json: kernel start / wake, agent v0.1.9), serving PROC/.sock (all argv),
    PROC/agent/.sock (argv after "agent", so PROC/agent is a root too: rule 4 looks down only) and, as a kernel for its
    subagents (agent v0.1.10), PROC/kernel/; writing PROC/state (the proc's), PROC/agent/status (the agent's) and its own
    log PROC/log, until ctl stop or SIGTERM. cwd (proc v0.1.2; the agent has none of its own, running body v0.1.13): a
    "cwd set" kept from before (v0.1.9) > the cwd it was started in (kernel exec --cwd, else PROC: kernel v0.1.5)."""
    proc = os.path.abspath(proc)
    ad = os.path.join(proc, 'agent')
    os.makedirs(ad, exist_ok=True)
    # proc rules 11, 12: the kernel that started us (AOS_PROC_SELF) has joined our stdout and stderr to PROC/log already;
    # we only print our log lines on stderr ("<time> agent: ...", and "<time> kernel: ..." for the kernel part)
    LOG['on'] = True
    write_file(os.path.join(proc, 'state'), 'running\n', ad)
    sl = os.path.join(proc, 'status')
    if os.path.islink(sl):       # rounds 1-8 kept a link PROC/status -> state; the top level holds proc entries only now
        os.unlink(sl)
    if not os.path.lexists(os.path.join(ad, 'state')):      # agent: state = status
        os.symlink('status', os.path.join(ad, 'state'))
    a = Agent(proc, S)
    a.apply_source(load_source(S))
    a.cwd = os.getcwd()          # the proc's cwd: kernel exec --cwd, else PROC (kernel rule 5); no source default (agent rule 28)
    restored = a.restore()
    if restored:
        a.cwd = a.cwd_set or a.cwd
        log(f'restored from {ad}/save.json ({len(a.history)} history lines)')
    a.update_state()
    a.kernel = kernlib.Kernel(proc)
    place_mail_exec(proc)
    a.timer = TimerLink(a)       # started after started (agent rule 53); a timer call before that waits for it
    sp, asp = os.path.join(proc, '.sock'), os.path.join(ad, '.sock')

    def agent_sock(argv, stdin, out):
        try:
            return a.h_agent(argv, stdin, out)
        finally:
            a.save()
    srvs = [L.serve(sp, a.handle, 'agent'), L.serve(asp, agent_sock, 'agent')]
    a.srvs = srvs
    a.kernel.serve()
    signal.signal(signal.SIGTERM, lambda *_: a.stop())
    signal.signal(signal.SIGINT, lambda *_: a.stop())
    log(f'up: {proc} (src {S}, cwd {a.cwd})')
    a.kernel.log(f'up: {proc} (the kernel of agent {proc})')
    a.kernel.wake_all()
    # agent rule 58: it can take calls; the letters the .exec put while it was stopped are taken in (numbered) now ...
    rows = a.mail_take_spool()
    # agent rule 21: started -- it can take calls now and the procs it started are awake; before it starts any work.
    # init: true = from the source (first start, or nothing readable kept), false = going on from what it kept.
    a.fire('started', {'init': not restored})
    a.mail_event(rows)       # ... and told in one new_mail after started (mail rule 9)
    if rows:
        a.save()
    a.up.set()
    if not a.stopping:
        a.timer.start()      # agent rule 53: the timer after started
    t = threading.Thread(target=a.loop, daemon=True)
    t.start()
    while t.is_alive():
        t.join(0.2)
    a.timer.stop()           # agent rule 53: the timer first (stop() did it already), then the procs it started
    a.timer.join(5)
    # the calls in flight end (listen: "agent stopped"; a chat sees the end of its stdin) and get their trailers out;
    # the subagents go to sleep with it (they wake when it starts again)
    L.stop_serving_all(srvs, 2)       # also takes our own .sock entries away (call rule 3)
    a.kernel.shutdown()
    a.wait_hooks(2)
    a.save()
    log('stopped')
    return 0


def ask_once(S, text, queue=False, timeout=ASK_TIMEOUT, frm=None):
    """Source v0.1.1 `S agent ask`: start one in-process, give it the sentence, print the answer, end it.
    -t (our own here, like the running ask): on timeout the one-shot agent is ended either way, so nothing answers later.
    A failed or blocked llm call answers "llm failed|blocked: ..." at once (no next round can come), -k or not."""
    a = Agent(None, S)
    a.oneshot = True
    a.apply_source(load_source(S))
    t = threading.Thread(target=a.loop, daemon=True)
    t.start()
    rc, ans = a.ask(text, queue, timeout, frm=frm)
    if rc == TAKEN:     # never 3 here (user-advice 12-07, part 87): the one-shot is ended now, nothing answers later
        rc, ans = TIMED_OUT, (f'ask timed out after {timeout:g}s. The message was already taken in, but this was a one-shot '
                              f'agent (S agent ask), so it was ended now and will not answer; there is nothing to listen to '
                              'later.')
    a.stop()
    t.join(5)
    a.wait_hooks(5)
    return rc, ans
