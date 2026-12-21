# agent_state.py: the running agent's own state: its fields, status lines and warnings; a mixin of agent.Agent.
# StateMixin: __init__ (the fields), apply_source (a source's defaults), update_state (PROC/agent/status and PROC/state),
# merge_stalled (a stopped round waiting for the next message), the llm line's warning, warn; compact_line (the "compacting:" status line).
# RoundProcs: the round thread's own children, so compact knows a request from inside the round.
import collections, copy, os, threading

import aoslib as L
import aostime
import kernlib
from agentbase import HOOK_ENV, MAX_WARNINGS, PROC_ENV, SELF_ENV, log, write_file


# "agent status" in aos-spec/agent: the words of compact's phase in the "compacting:" line (agentcompact keeps compact_info["phase"] one of these keys)
COMPACT_PHASES = {'stop': 'waiting for a stop between steps', 'hooks': 'before_llm hooks', 'screen': 'waiting for the screen',
                  'model': 'model call', 'replace': 'replacing history'}


class RoundProcs:
    """What the round thread passes as run_capture's procs=: a process it runs (its llm call, a tool, a blocking hook) goes into the agent's
    children as always (kill_children sees all) and into agent.round_procs with what it is ("tool X", "hook X", "the model call"), so a
    request from inside that process is known ("compact refused" in aos-spec/agent/compact). Only the round thread uses it."""
    def __init__(self, agent, what):
        self.agent, self.what = agent, what

    def add(self, p):
        self.agent.children.add(p)
        self.agent.round_procs[p] = self.what

    def discard(self, p):
        self.agent.round_procs.pop(p, None)
        self.agent.children.discard(p)


class StateMixin:
    """The agent's own fields, status and warnings: a mixin of agent.Agent."""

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
        self.round_procs = {}     # the round thread's own children: process -> "tool X" | "hook X" | "the model call" (RoundProcs; not notify hooks)
        self.hookq = collections.deque()     # the notify hooks, one line for the whole agent, run one at a time
        self.hook_busy = False
        self.hook_quit = False
        self.hook_worker = None
        self.save_lock = threading.Lock()
        self.follow_lock = threading.Lock()   # one src merge at a time (agentfollow)
        self.original = None      # the base of the items (agentfollow): what the source gave, None = no base kept
        self.usage = {'last': None, 'calls': 0, 'known': 0, 'in': 0, 'out': 0}     # "agent keeps last and total" in aos-spec/agent/tokens (kept: "Carry on from the instance")
        self.mail = self.mail_new()      # "The mailbox is carried on" in aos-spec/agent/mail
        self.compacting = False   # "compact pauses first" in aos-spec/agent/compact: the hold (the round waits like under ctl pause), one at a time
        self.compact_info = None  # while compacting: {"asked", "budget", "until", "phase", "since", "since_m", "limit", "spent"} (agentcompact; wall times for status, monotonic ones for the limits)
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
            elif (self.paused or self.compacting) and (self.round is None or self.gate_waiting):      # compact holds the agent like ctl pause
                s = 'paused'
            elif self.round is not None:
                s = 'busy'
            else:
                s = 'idle'
            lines = [s]
            if self.compacting and self.compact_info:      # "compact pauses first" in aos-spec/agent/compact: line 1 is paused once it holds, then this line
                lines.append(self.compact_line())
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

    def compact_line(self):
        """(with self.cv held) "compacting: <phase> since <t>, asked <t0>, gives up at <t>" (times as in the log; none in the last phase): the
        time stamps are for a status file that is read later ("agent status" in aos-spec/agent)."""
        i, ts = self.compact_info, aostime.utc_iso
        line = f'compacting: {COMPACT_PHASES[i["phase"]]} since {ts(i["since"])}, asked {ts(i["asked"])}'
        if i['phase'] == 'model':
            return line + f', gives up at {ts(i["since"] + i["limit"])}'
        return line if i['phase'] == 'replace' else line + f', gives up at {ts(i["asked"] + i["budget"])}'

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
