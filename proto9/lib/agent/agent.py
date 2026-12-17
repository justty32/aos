# agent.py: the running agent: the Agent class (state, status, warnings), run and ask_once.
# run is a running agent: one process serving PROC/.sock (all argv), PROC/agent/.sock (argv after "agent"), PROC/ext/.sock
# (X ext, extdom) and, when it is a kernel too, PROC/kernel/ (kernlib); writing PROC/state (the proc's: running|stopping),
# PROC/agent/status (the agent's: idle|busy|paused|stopping) and its log lines; PROC = AOS_PROC_SELF from kernel exec.
# ask_once is a one-shot `S agent ask`, run in-process. The parts are mixins in agent*.py: agenttalk, agentround,
# agenttimeout, agenttools, agenthook, agentusage, agentctl, agentcompact, agentgoal, agentcalls (the calls), agenthist,
# agentmedia, agentmail and maildoor, agenteca and agentscreen (an eca), agentwca (a wca), agentext (what it carries at
# each level), agenthelp (help and unknown words at each level), agentsave (what it keeps across a restart, PROC/agent/save.json); with agentbase (shared constants and
# helpers), agentsrc (a source folder) and agenttimer (the timer proc). Exit codes go back in the reply's trailer; 3 =
# taken, do not send again (ask, ctl pause -t).
import collections, copy, os, signal, sys, threading

import aospath  # noqa: F401  (the folders of the modules: an entry imported it first)
import aoslib as L
import kernlib
import agentmail, maildoor
import agentcalls, agentcompact, agentctl, agentgoal, agenthist, agenthook, agentmedia, agentround, agenttalk, agenttools, agentusage
import agenteca, agentext, agentextkern, agenthelp, agentsave, agentscreen, agenttimeout, agentwca
from agentbase import (ASK_TIMEOUT, HOOK_ENV, LOG, MAX_WARNINGS, PROC_ENV, SELF_ENV, TAKEN, TIMED_OUT,
                       drop_files, from_check, log, place_mail_exec, read_text, write_file)     # agent-src reads some of these off agent
from agentsrc import hook_lines, load_source, tool_get, tool_jsons, tool_lines     # agent-src reads some of these off agent
from agenttimer import TimerLink

# ---------- the running agent ----------

class Agent(agenthook.HookMixin, agenttalk.TalkMixin, agentround.RoundMixin, agenttimeout.TimeoutMixin,
            agenttools.ToolsMixin, agentusage.UsageMixin, agentctl.CtlMixin, agentcompact.CompactMixin,
            agentgoal.GoalMixin, agentcalls.CallsMixin, agenthist.HistMixin, agentmedia.MediaMixin, agentmail.MailMixin,
            maildoor.DoorMixin, agenteca.EcaMixin, agentscreen.ScreenMixin, agentwca.WcaMixin, agentext.ExtMixin,
            agentextkern.KernelExtMixin, agentsave.SaveMixin, agenthelp.HelpMixin):
    def __init__(self, proc=None, src=''):
        # AOS_AGENT_SELF goes to tools only ("The agent itself is found by AOS_AGENT_SELF" in aos-spec/agent); one inherited
        # from whoever started us (e.g. a one-shot `S agent ask` run inside another agent's tool) must not reach our hooks,
        # llm or tools. One agent per process.
        # Likewise AOS_PROC_SELF ("exec" in aos-spec/proc/kernel): read once by run(); a tool or hook is also run with no argv, and one that is
        # an agent source folder must not take it for "kernel exec started me here".
        # So drop all three inherited ones (AOS_HOOK_EVENT too: a hook that runs a one-shot ask), give only ours.
        self.up_kernel = os.environ.get(kernlib.KERNEL_ENV)    # the kernel over it: its tools get it unless it is one
        for v in (SELF_ENV, PROC_ENV, HOOK_ENV, kernlib.KERNEL_ENV):   # AOS_KERNEL too: tools get ours, see tool_env
            os.environ.pop(v, None)
        self.proc, self.src = proc, src
        self.cv = threading.Condition(threading.RLock())
        self.llm, self.system, self.history = [], '', []
        self.src_llm, self.llm_warn = [], None     # the source's llm line, and the start's warning on it (apply_source)
        self.llm_timeout = None   # "llm timeout" in aos-spec/agent/timeout: seconds one llm call may take (None = the default: 300, an eca's 10800)
        self.tools, self.hooks = {}, {}
        self.descs = {}           # tools add --desc: name -> the description sent to the model
        self.goal = None
        self.cwd = None           # the proc's cwd (aos-spec/proc/cwd; the agent has none of its own): where its tools,
                                  # hooks and llm run (None = the caller's, a one-shot)
        self.cwd_set = None       # one given by "cwd set" (kept across a restart, so it wins then)
        self.kernel = None        # X ext add kernel: a kernel for its subagents too (PROC/kernel/), agentext
        self.extl = {}       # X ext, X <subdomain> ext: {level: what it took on} (agentext; registered in meta.json)
        self.inbox, self.answers, self.known = [], {}, set()
        self.media_pending, self.media_tmp = {}, None     # agentmedia: pictures being taken in (name -> how many messages), a one-shot's folder
        self.round = None
        self.stalled = None       # "Failed llm call" in aos-spec/agent: {"ids", "added", "reason"} of a round that stopped (llm failed / before_llm blocked)
        self.stall_notes = {}     # id -> the reason (as it is) its round last stopped or was parked (an ask without -k ends on it, 3)
        self.parked = []          # "Park when the llm returns 3" in aos-spec/agent/park: the parked rounds (llm exit 3), each {"ids", "added", "reason", "entries", "seq"}
        self.retryq = []          # "ctl retry" in aos-spec/agent: stopped rounds put back by ctl retry, run before new messages
        self.seq = 0              # the order stopped rounds stopped in (ctl retry with no id runs them in that order)
        self.down = False         # "Callers still waiting at stop" in aos-spec/agent: the loop has ended (stopped): callers still waiting answer now
        self.ext = {}             # tools-call: ext id -> the cancel event of a call from outside still running
        self.ext_n = 0
        self.oneshot = False      # a one-shot S agent ask: nobody can say a next sentence, so a stopped round answers rc 1
        self.warnings = []
        self.n = 0
        self.paused = self.stopping = self.gate_waiting = False
        self.state = self.state_text = None
        self.children = set()
        self.hookq = collections.deque()     # the notify hooks, one line for the whole agent, run one at a time
        self.hook_busy = False
        self.hook_quit = False
        self.hook_worker = None
        self.save_lock = threading.Lock()
        self.usage = {'last': None, 'calls': 0, 'known': 0, 'in': 0, 'out': 0}     # "agent keeps last and total" in aos-spec/agent/tokens (kept: "Carry on from the instance")
        self.mail = self.mail_new()      # "The mailbox is carried on" in aos-spec/agent/mail
        self.compacting = False   # "compact pauses first" in aos-spec/agent/compact: one at a time; status line 2 says "compacting"
        self.compact_ev = None    # set on ctl stop: the compact running gives up ("compact fails" in aos-spec/agent/compact)
        self.timer = None         # "Hooking up to agent" in aos-spec/agent/timer: the TimerLink of a running agent
        self.srvs = []            # PROC/.sock and PROC/agent/.sock (taken away the moment it starts to stop: "Remove socks first when stopping" in aos-spec/agent/mail)
        self.up = threading.Event()   # set after started (and the new_mail of what came while it was stopped): "Taking in
                                      # letters at start" in aos-spec/agent/mail -- a mail command before that waits, so it does not take the spool first
        self.update_state()

    def apply_source(self, d):
        self.llm, self.system, self.extl = list(d['llm']), d['system'], {k: list(v) for k, v in d['ext'].items()}
        self.src_llm, self.llm_warn = list(d['llm']), d.get('llm_warn')     # agent/source.md: the start's llm warning
        self.llm_timeout = d.get('llm_timeout')      # "Where the limit comes from" in aos-spec/agent/timeout: S/agent/llm-timeout, if the source has one
        self.history = copy.deepcopy(d['history'])
        self.tools, self.descs = dict(d['tools']), {}
        self.hooks = copy.deepcopy(d['hooks'])
        self.warnings = list(d['warnings'])[-MAX_WARNINGS:]
        self.update_state()

    # ----- state ("state" in aos-spec/proc, "agent status" in aos-spec/agent) -----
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
            if self.compacting:      # "compact pauses first" in aos-spec/agent/compact: line 1 is paused (it is ctl pause), then this line
                lines.append('compacting')
            if self.stalled:
                lines.append(f'waiting: {" ".join(self.stalled["ids"])} (their round stopped: {self.stalled["reason"]}; '
                             'they go to the model with the next message, or agent ctl retry; agent ctl cancel drops them)')
            for g in self.parked:      # "Park when the llm returns 3" in aos-spec/agent/park (this line is ours)
                lines.append(f'parked: {" ".join(g["ids"])} (the model took the round, no answer yet: '
                             f'{L.one_line(g["reason"], 300)}; agent ctl retry reruns it)')
            lines += ['warning: ' + w for w in self.warnings]
            text = ''.join(x.replace('\n', ' ') + '\n' for x in lines)
            if text == self.state_text:
                return
            old, self.state, self.state_text = self.state, s, text
            if self.proc:       # "agent status" in aos-spec/agent: the agent's own status, apart from the proc's PROC/state
                write_file(os.path.join(self.proc, 'agent', 'status'), text)
                if s == 'stopping':
                    write_file(os.path.join(self.proc, 'state'), 'stopping\n', os.path.join(self.proc, 'agent'))
            self.cv.notify_all()
        if old is not None and old != s:
            self.fire('status', {'from': old, 'to': s})

    def merge_stalled(self, g):
        """(with self.cv held) a stopped round that waits to go along with the next message ("Failed llm call" in aos-spec/agent); when one
        waits already, they become one."""
        if self.stalled is None:
            self.seq += 1
            self.stalled = {'ids': [], 'added': [], 'entries': {}, 'reason': g.get('reason', ''), 'seq': self.seq}
        st = self.stalled
        st['ids'] += [i for i in g['ids'] if i not in st['ids']]
        st['added'] += [e for e in g['added'] if not any(e is x for x in st['added'])]
        st['entries'].update(g['entries'])
        st['reason'] = g.get('reason') or st['reason']
        if g.get('cut'):        # "Reminder when sent again" in aos-spec/agent/timeout: a round cut off by the time limit goes again with the reminder
            st['cut'] = g['cut']

    def llm_unwarn(self):
        """agent/source.md: the line is fixed (llm set): the start's warning on the llm line leaves status."""
        with self.cv:
            if self.llm_warn in self.warnings:
                self.warnings.remove(self.llm_warn)
            self.llm_warn = None
        self.update_state()

    def llm_restored(self):
        """After restore: a line kept from before other than the source's is the one checked at start (agent/source.md)."""
        if self.llm == self.src_llm:
            return
        self.llm_unwarn()
        why = self.llm_run(self.llm)[1] if self.llm else None
        if why:
            self.llm_warn = f'llm kept from before: {why}'
            log('warning: ' + self.llm_warn)
            self.warn(self.llm_warn)

    def warn(self, msg):
        """A warning goes into status (line 2 on), never into a call's output; the last MAX_WARNINGS distinct ones."""
        with self.cv:
            if msg in self.warnings:
                return
            self.warnings = (self.warnings + [msg])[-MAX_WARNINGS:]
        self.update_state()


def run(S, proc):
    """`S/.exec` with no argv and AOS_PROC_SELF=PROC ("exec" in aos-spec/proc/kernel): become a running agent with S's
    defaults (and what it had when it last stopped, PROC/agent/save.json: kernel start / wake, "Carry on from the instance"
    in aos-spec/agent), serving PROC/.sock (all argv), PROC/agent/.sock (argv after "agent", so PROC/agent is a root too)
    and, as a kernel for its subagents (aos-spec/proc/kernel/as-kernel), PROC/kernel/; writing PROC/state (the proc's),
    PROC/agent/status (the agent's) and its own log PROC/log, until ctl stop or SIGTERM. cwd (aos-spec/proc/cwd; "agent has
    no cwd of its own" in aos-spec/agent): a "cwd set" kept from before > the cwd it was started in (kernel exec --cwd,
    else PROC: "exec --cwd" in aos-spec/proc/kernel/exec)."""
    proc = os.path.abspath(proc)
    ad = os.path.join(proc, 'agent')
    os.makedirs(ad, exist_ok=True)
    # "Where the content comes from", "Who opens the file" in aos-spec/proc/log: the kernel that started us (AOS_PROC_SELF) has joined our stdout and stderr to PROC/log already;
    # we only print our log lines on stderr ("<time> agent: ...", and "<time> kernel: ..." for the kernel part)
    LOG['on'] = True
    write_file(os.path.join(proc, 'state'), 'running\n', ad)
    sl = os.path.join(proc, 'status')
    if os.path.islink(sl):       # older runs kept a link PROC/status -> state; the top level holds proc entries only ("Wrap the endpoint's top level" in aos-spec/base/req/top)
        os.unlink(sl)
    if not os.path.lexists(os.path.join(ad, 'state')):      # agent: state = status
        os.symlink('status', os.path.join(ad, 'state'))
    a = Agent(proc, S)
    a.apply_source(load_source(S))
    for w in a.warnings:         # a broken link in the source shows in X/log too, not only in status
        log('warning: ' + w)
    a.cwd = os.getcwd()          # the proc's cwd: kernel exec --cwd, else PROC ("exec --cwd" in aos-spec/proc/kernel/exec); no source default ("The source has no cwd" in aos-spec/agent/source)
    restored = a.restore()
    if restored:
        a.cwd = a.cwd_set or a.cwd
        a.llm_restored()
        log(f'restored from {ad}/save.json ({len(a.history)} history lines)')
    a.media_gc()                 # "No entry, no image" in aos-spec/agent/image: what no message points to any more (before it can take a call)
    a.ext_load()                 # takes on what the lists say (kernel, eca's X/eca/.exec too), registers it (agentext)
    a.image_start_warn()         # "image when X stops and starts again" in aos-spec/agent/image: pictures kept, image not listed
    a.wca_after_start()          # "Which wca extensions it carries" in aos-spec/agent/wca/as-wca: a wca without compact says so (agentwca)
    a.update_state()
    place_mail_exec(proc)
    maildoor.place_door(proc)    # X/agent/mail/door/: what a sender needs and nothing else
    a.timer = TimerLink(a)       # started after started ("timer when agent stops and starts" in aos-spec/agent/timer); a timer call before that waits for it
    sp, asp = os.path.join(proc, '.sock'), os.path.join(ad, '.sock')

    def agent_sock(argv, stdin, out):      # PROC/agent/.sock: the same calls as "agent ..." on PROC/.sock (help too)
        return a.handle(['agent'] + argv, stdin, out)
    signal.signal(signal.SIGTERM, lambda *_: a.stop())     # before it answers: a stop right after a call is not lost
    signal.signal(signal.SIGINT, lambda *_: a.stop())
    srvs = a.srvs = [L.serve(sp, a.handle, 'agent'), L.serve(asp, agent_sock, 'agent')]
    a.door_serve()               # X/agent/mail/door/.sock: one letter a call, nothing else (maildoor)
    a.ext_serve()                # X/ext/.sock (extdom), and X/kernel/... when a kernel
    log(f'up: {proc} (src {S}, cwd {a.cwd})')
    a.kernel_wake()
    # "Taking in letters at start" in aos-spec/agent/mail: it can take calls; the letters the .exec put while it was stopped are taken in (numbered) now ...
    unread = a.mail_unread()     # ... after what was in the box and not seen before it stopped ("new_mail" in aos-spec/agent/mail: told again)
    rows = a.mail_take_spool()
    # "When started fires" in aos-spec/agent/hook: it can take calls now and the procs it started are awake; before it starts any work.
    # init: true = from the source (first start, or nothing readable kept), false = going on from what it kept.
    a.fire('started', {'init': not restored})
    a.mail_event(rows, unread)       # ... and told in one new_mail after started ("new_mail" in aos-spec/agent/mail), with "unread"
    if rows:
        a.save()
    a.up.set()
    if not a.stopping:
        a.timer.start()      # "timer when agent stops and starts" in aos-spec/agent/timer: the timer after started
    t = threading.Thread(target=a.loop, daemon=True)
    t.start()
    a.screen_after_start()   # "When eca is stopped" in aos-spec/agent/eca/as-eca: no screen comes back; a round its screen stopped runs again
    while t.is_alive():
        t.join(0.2)
    a.timer.stop()           # "timer when agent stops and starts" in aos-spec/agent/timer: the timer first (stop() did it already), then the procs it started
    a.timer.join(5)
    # the calls in flight end (listen: "agent stopped"; a chat sees the end of its stdin) and get their trailers out;
    # the subagents go to sleep with it (they wake when it starts again)
    L.stop_serving_all(srvs, 2)       # also takes our own .sock entries away ("Cleanup" in aos-spec/base/req)
    a.kernel_down()
    a.wait_hooks(2)
    a.screen_stop_wait(5)    # "When eca is stopped" in aos-spec/agent/eca/as-eca: its screen closes with it (started by stop())
    a.save()
    drop_files(os.path.join(proc, 'state'), os.path.join(ad, 'status'))   # "agent status" in aos-spec/agent: ended, X state is not answered
    log('stopped')
    return 0


def ask_once(S, text, queue=False, timeout=ASK_TIMEOUT, frm=None, images=()):
    """"One-shot agent ask" in aos-spec/agent/source: start one in-process, give it the sentence, print the answer, end it.
    -t (ours): on timeout it is ended either way; a failed or blocked llm call answers at once, -k or not."""
    a = Agent(None, S)
    a.oneshot = True
    a.apply_source(load_source(S))
    media = []
    if images:      # "Copied images live in the instance" in aos-spec/agent/image: the pictures stay only until this ask is over (a folder of its own, taken away at the end)
        rc, media = a.media_take(list(images))
        if rc:
            a.media_cleanup()
            return rc, media
    t = threading.Thread(target=a.loop, daemon=True)
    t.start()
    rc, ans = a.ask(text, queue, timeout, frm=frm, media=media)
    if rc == TAKEN:     # never 3 here: the one-shot is ended now, nothing answers later
        rc, ans = TIMED_OUT, (f'ask timed out after {timeout:g}s. The message was already taken in, but this was a one-shot '
                              f'agent (S agent ask), so it was ended now and will not answer; there is nothing to listen to '
                              'later.')
    a.stop()
    t.join(5)
    a.wait_hooks(5)
    a.media_cleanup()
    return rc, ans
