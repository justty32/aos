# agent.py: the running agent of the agent-1207 prototype -- this file is the Agent class (its state, status, warnings, what it keeps across a restart), run (a running agent) and ask_once (a one-shot), the parts are mixins in agent*.py: agenttalk, agentround, agenttools, agenthook, agentusage, agentctl, agentcompact, agentgoal, agentcalls (the calls), agenthist (agent history), agentmedia (the pictures given with a message), agentmail, agenteca and agentwca (an eca, a wca), agentext (which extensions it carries: each level's meta (its meta.json unless its .aosm points elsewhere) -> "ext", taken on, then registered in its own meta.json; user 12-09 paragraphs 299, 337-340, 12-14 evening); with agentbase (shared constants and helpers), agentsrc (a source folder) and agenttimer (the timer proc) (spec-1208: agent.md 0.2.1 -- talk, ctl, history, llm, tools, hooks, restart, cwd, parked rounds and retry, --from, being stopped, usage (tokens, the event llm), timer (rules 51-55: the timer proc is ./timerproc) and mail (rules 56-60, mail 0.2.1: agentmail.py, X/agent/mail/.exec = ./mail-exec; the mail door X/agent/mail/door/, maildoor.py and ./mail-put); extensions goal, tools-call and compact; on hook.md, llm.md, proc.md, kernel.md and the base spec's call rules; it was running body v0.1.0-v0.1.13) -- one process serving PROC/.sock (all argv), PROC/agent/.sock (argv after "agent"), PROC/ext/.sock (X ext: the domains on X, extdom) and, when it is a kernel too, PROC/kernel/ (kernlib); writing PROC/state (the proc's: running|stopping), PROC/agent/status (the agent's: idle|busy|paused|stopping), its own log PROC/log ("X log" prints it) and what it keeps across a restart, PROC/agent/save.json (the timer proc keeps its list in PROC/agent/timer/list.json); exit codes go back in the reply's trailer (rule 6), 3 = taken, do not send again (ask, ctl pause -t); PROC = AOS_PROC_SELF from kernel exec; also loads an agent source folder (source v0.1.5: no cwd of its own) and runs in-process for a one-shot `S agent ask`.
import collections, copy, json, os, re, signal, sys, threading

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import aoslib as L
import kernlib
import agentmail, maildoor
import agentcalls, agentcompact, agentctl, agentgoal, agenthist, agenthook, agentmedia, agentround, agenttalk, agenttools, agentusage
import agenteca, agentext, agentwca, ecalib
from agentbase import (ASK_TIMEOUT, HOOK_ENV, LOG, MAX_WARNINGS, PROC_ENV, SELF_ENV, TAKEN, TIMED_OUT,
                       drop_files, from_check, log, no_lone_surrogate, place_mail_exec, read_text, write_file)     # agent-src reads some of these off agent
from agentsrc import hook_lines, load_source, tool_get, tool_jsons, tool_lines     # agent-src reads some of these off agent
from agenttimer import TimerLink

# ---------- the running agent ----------

class Agent(agenthook.HookMixin, agenttalk.TalkMixin, agentround.RoundMixin, agenttools.ToolsMixin,
            agentusage.UsageMixin, agentctl.CtlMixin, agentcompact.CompactMixin, agentgoal.GoalMixin,
            agentcalls.CallsMixin, agenthist.HistMixin, agentmedia.MediaMixin, agentmail.MailMixin, maildoor.DoorMixin, agenteca.EcaMixin, agentwca.WcaMixin, agentext.ExtMixin):
    def __init__(self, proc=None, src=''):
        # v0.1.4 gives AOS_AGENT_SELF to tools only; one inherited from whoever started us (e.g. this is a one-shot
        # `S agent ask` run inside another agent's tool) must not reach our hooks, llm or tools. One agent per process.
        # Likewise AOS_PROC_SELF (kernel v0.1.0): read once by run(); a tool or hook is also run with no argv, and one that is
        # an agent source folder must not take it for "kernel exec started me here".
        # user-advice 12-07: drop all three inherited ones (AOS_HOOK_EVENT too: a hook that runs a one-shot ask), give only ours.
        self.up_kernel = os.environ.get(kernlib.KERNEL_ENV)    # the kernel over it: its tools get it unless it is one
        for v in (SELF_ENV, PROC_ENV, HOOK_ENV, kernlib.KERNEL_ENV):   # AOS_KERNEL too: tools get ours, see tool_env
            os.environ.pop(v, None)
        self.proc, self.src = proc, src
        self.cv = threading.Condition(threading.RLock())
        self.llm, self.system, self.history = [], '', []
        self.llm_timeout = None   # agent rule 67: seconds one llm call may take (None = the default: 300, an eca's 10800)
        self.tools, self.hooks = {}, {}
        self.descs = {}           # v0.1.4 tools add --desc: name -> the description sent to the model
        self.goal = None
        self.cwd = None           # proc v0.1.2 cwd (the proc's; the agent has none of its own, v0.1.13): where its tools,
                                  # hooks and llm run (None = the caller's, a one-shot)
        self.cwd_set = None       # one given by "cwd set" (kept across a restart, so it wins then)
        self.kernel = None        # X ext add kernel: a kernel for its subagents too (PROC/kernel/), agentext
        self.extl = {}       # X ext, X <subdomain> ext: {level: what it took on} (agentext; 12-09 paras 299-340; registered in meta.json)
        self.inbox, self.answers, self.known = [], {}, set()
        self.media_pending, self.media_tmp = {}, None     # agentmedia: pictures being taken in (name -> how many messages), a one-shot's folder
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
        self.llm, self.system, self.extl = list(d['llm']), d['system'], {k: list(v) for k, v in d['ext'].items()}
        self.llm_timeout = d.get('llm_timeout')      # agent rule 67: S/agent/llm-timeout, if the source has one
        self.history = copy.deepcopy(d['history'])
        self.tools, self.descs = dict(d['tools']), {}
        self.hooks = copy.deepcopy(d['hooks'])
        self.warnings = list(d['warnings'])[-MAX_WARNINGS:]
        self.update_state()

    # ----- kept across a restart (kernel start / wake, agent rules 26, 34): PROC/agent/save.json -----
    SAVED = ('n', 'llm', 'llm_timeout', 'system', 'history', 'tools', 'descs', 'hooks', 'goal', 'cwd_set', 'usage', 'mail')

    def group_out(self, g, where):
        """A stopped round for save.json: its history entries by their place in the history (they are the same objects)."""
        at = {id(e): i for i, e in enumerate(self.history)}
        return {'ids': list(g['ids']), 'added': [at[id(e)] for e in g['added'] if id(e) in at],
                'entries': {i: at[id(e)] for i, e in g['entries'].items() if id(e) in at},
                'reason': g.get('reason', ''), 'seq': g.get('seq', 0), 'where': where,
                **({'cut': g['cut']} if g.get('cut') else {})}      # agent rule 67: it was cut off by the time limit

    def group_in(self, d):
        h = self.history
        ok = lambda i: isinstance(i, int) and 0 <= i < len(h)
        return {'ids': list(d.get('ids') or []), 'added': [h[i] for i in d.get('added') or [] if ok(i)],
                'entries': {k: h[i] for k, i in (d.get('entries') or {}).items() if ok(i)},
                'reason': d.get('reason', ''), 'seq': d.get('seq', 0),
                **({'cut': d['cut']} if isinstance(d.get('cut'), (int, float)) and d['cut'] > 0 else {})}

    def save(self):
        if not self.proc:
            return
        with self.cv:
            self.media_gc()      # agent rule 64: a picture no message points to goes (under the lock the snapshot is taken in)
            d = {k: getattr(self, k) for k in self.SAVED}
            # agent rule 34: the stopped rounds go with the ids; ones put back by ctl retry but not run yet go back
            # where they came from; who was answered what (so listen <id> still works after a restart)
            gs = ([self.group_out(self.stalled, 'stalled')] if self.stalled else []) + \
                 [self.group_out(g, 'parked') for g in self.parked] + \
                 [self.group_out(g, g.get('kind', 'stalled')) for g in self.retryq]
            if self.round is not None:      # agent rule 34: the round running now too (kill -9 gives finish() no chance)
                r = self.round
                gs.append({**self.group_out(r, 'running'), 'kind': 'parked' if r.get('kind') == 'parked' else 'stalled'})
            d.update(groups=gs, known=sorted(self.known), answers={k: list(v) for k, v in self.answers.items()})
            d = re.sub(r'[\ud800-\udfff]', '\ufffd', json.dumps(d, ensure_ascii=False))      # line alt-mailb-1213b: a lone surrogate as U+FFFD, so it is written
        with self.save_lock:
            write_file(os.path.join(self.proc, 'agent', 'save.json'), d)

    def restore(self):
        """After apply_source: what the agent had when it stopped wins over the source's defaults. False = nothing
        readable kept (then it starts from its source: started's "init" is true, agent rule 21)."""
        try:
            with open(os.path.join(self.proc, 'agent', 'save.json'), encoding='utf-8') as fh:
                d = no_lone_surrogate(json.load(fh), fh.name)      # one kept from before: U+FFFD, so the agent starts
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
                if gd.get('where') == 'running':
                    # agent rule 26: the round running when it was cut off (kill -9): as if it had stopped normally
                    # at its last save -- it waits for the next message (a parked one run again is parked again)
                    g['reason'] = agentround.CUT_OFF
                    self.keep_group(g, 'parked' if gd.get('kind') == 'parked' else 'stalled')
                    log(f'the round {" ".join(g["ids"])} was running when the agent was cut off: it waits '
                        f'({"parked" if gd.get("kind") == "parked" else "for the next message"})')
                elif gd.get('where') == 'parked':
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
        if g.get('cut'):        # agent rule 67: a round cut off by the time limit goes again with the reminder
            st['cut'] = g['cut']

    def warn(self, msg):
        """v0.1.1: a warning goes into status (line 2 on), never into a call's output; the last MAX_WARNINGS distinct ones."""
        with self.cv:
            if msg in self.warnings:
                return
            self.warnings = (self.warnings + [msg])[-MAX_WARNINGS:]
        self.update_state()


def run(S, proc):
    """`S/.exec` with no argv and AOS_PROC_SELF=PROC (kernel v0.1.0): become a running agent with S's defaults (and what
    it had when it last stopped, PROC/agent/save.json: kernel start / wake, agent v0.1.9), serving PROC/.sock (all argv),
    PROC/agent/.sock (argv after "agent", so PROC/agent is a root too) and, as a kernel for its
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
    if os.path.islink(sl):       # rounds 1-8 kept a link PROC/status -> state; the top level holds proc entries only now (the recommended layout, request spec rule 9)
        os.unlink(sl)
    if not os.path.lexists(os.path.join(ad, 'state')):      # agent: state = status
        os.symlink('status', os.path.join(ad, 'state'))
    a = Agent(proc, S)
    a.apply_source(load_source(S))
    for w in a.warnings:         # user 12-09 paragraph 297: a broken link in the source shows in X/log too, not only in status
        log('warning: ' + w)
    a.cwd = os.getcwd()          # the proc's cwd: kernel exec --cwd, else PROC (kernel rule 5); no source default (agent rule 28)
    restored = a.restore()
    if restored:
        a.cwd = a.cwd_set or a.cwd
        log(f'restored from {ad}/save.json ({len(a.history)} history lines)')
    a.media_gc()                 # agent rule 64: what no message points to any more (before it can take a call)
    a.ext_load()                 # takes on what the lists say (kernel too), registers it: X/meta.json, X/<subdomain>/meta.json (agentext)
    a.wca_after_start()          # wca rule 17: a wca without compact says so (agentwca)
    a.update_state()
    place_mail_exec(proc)
    maildoor.place_door(proc)    # X/agent/mail/door/: what a sender needs and nothing else (line alt-door-1212)
    if a.eca_cli() is not None:      # an eca agent has its attach program X/eca/.exec from the start (eca rule 1, -a)
        ecalib.eca_dir(proc)
    a.timer = TimerLink(a)       # started after started (agent rule 53); a timer call before that waits for it
    sp, asp = os.path.join(proc, '.sock'), os.path.join(ad, '.sock')

    def agent_sock(argv, stdin, out):
        try:
            return a.h_agent(argv, stdin, out)
        finally:
            a.save()
    signal.signal(signal.SIGTERM, lambda *_: a.stop())     # before it answers: a stop right after a call is not lost
    signal.signal(signal.SIGINT, lambda *_: a.stop())
    srvs = a.srvs = [L.serve(sp, a.handle, 'agent'), L.serve(asp, agent_sock, 'agent')]
    a.door_serve()               # X/agent/mail/door/.sock: one letter a call, nothing else (maildoor)
    a.ext_serve()                # X/ext/.sock (extdom), and X/kernel/... when a kernel
    log(f'up: {proc} (src {S}, cwd {a.cwd})')
    a.kernel_wake()
    # agent rule 58: it can take calls; the letters the .exec put while it was stopped are taken in (numbered) now ...
    unread = a.mail_unread()     # ... after what was in the box and not seen before it stopped (mail rule 9: told again)
    rows = a.mail_take_spool()
    # agent rule 21: started -- it can take calls now and the procs it started are awake; before it starts any work.
    # init: true = from the source (first start, or nothing readable kept), false = going on from what it kept.
    a.fire('started', {'init': not restored})
    a.mail_event(rows, unread)       # ... and told in one new_mail after started (mail rule 9), with "unread"
    if rows:
        a.save()
    a.up.set()
    if not a.stopping:
        a.timer.start()      # agent rule 53: the timer after started
    t = threading.Thread(target=a.loop, daemon=True)
    t.start()
    a.screen_after_start()   # eca (user 12-09 paragraph 294): no screen comes back; a round its screen stopped runs again
    while t.is_alive():
        t.join(0.2)
    a.timer.stop()           # agent rule 53: the timer first (stop() did it already), then the procs it started
    a.timer.join(5)
    # the calls in flight end (listen: "agent stopped"; a chat sees the end of its stdin) and get their trailers out;
    # the subagents go to sleep with it (they wake when it starts again)
    L.stop_serving_all(srvs, 2)       # also takes our own .sock entries away (request spec rule 3)
    a.kernel_down()
    a.wait_hooks(2)
    a.screen_stop_wait(5)    # eca (user 12-09 paragraph 294): its screen closes with it (started by stop())
    a.save()
    drop_files(os.path.join(proc, 'state'), os.path.join(ad, 'status'))   # 12-09 paragraph 297: ended, X state is not answered
    log('stopped')
    return 0


def ask_once(S, text, queue=False, timeout=ASK_TIMEOUT, frm=None, images=()):
    """Source v0.1.1 `S agent ask`: start one in-process, give it the sentence, print the answer, end it.
    -t (ours): on timeout it is ended either way; a failed or blocked llm call answers at once, -k or not."""
    a = Agent(None, S)
    a.oneshot = True
    a.apply_source(load_source(S))
    media = []
    if images:      # agent rule 64: the pictures stay only until this ask is over (a folder of its own, taken away at the end)
        rc, media = a.media_take(list(images))
        if rc:
            a.media_cleanup()
            return rc, media
    t = threading.Thread(target=a.loop, daemon=True)
    t.start()
    rc, ans = a.ask(text, queue, timeout, frm=frm, media=media)
    if rc == TAKEN:     # never 3 here (user-advice 12-07, part 87): the one-shot is ended now, nothing answers later
        rc, ans = TIMED_OUT, (f'ask timed out after {timeout:g}s. The message was already taken in, but this was a one-shot '
                              f'agent (S agent ask), so it was ended now and will not answer; there is nothing to listen to '
                              'later.')
    a.stop()
    t.join(5)
    a.wait_hooks(5)
    a.media_cleanup()
    return rc, ans
