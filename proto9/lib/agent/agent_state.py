# agent_state.py: the running agent's own state: its fields, status lines and warnings; a mixin of agent.Agent.
# StateMixin: __init__ (the fields), apply_source (a source's defaults), update_state (PROC/agent/status and PROC/state),
# merge_stalled (a stopped round waiting for the next message), the llm line's warning, warn.
# RoundProcs: the round thread's own children, so compact knows a request from inside the round.
import collections, copy, os, threading, time

import kernlib
import agent_plug
from agentbase import HOOK_ENV, MAX_WARNINGS, PROC_ENV, SELF_ENV, log, short_reason, write_file
from aos_time import utc_iso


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


def yield_note(r):
    """The data of the reminder of a round (or stopped group) that gave way to a person at the screen ("Reminder when sent again" in aos-spec/agent/timeout):
    {'at', 'ran'} of this time when a model call was stopped (r['yield'] with a ran), else what it carried from before (r['yielded']), else None."""
    y = r.get('yield')
    if y and y.get('ran') is not None:
        return {'at': y['at'], 'ran': y['ran']}
    return r.get('yielded')


def wake_text(t):
    """The time t (epoch seconds) as status and letters show it: local, to the minute, with the zone."""
    return time.strftime('%Y-%m-%d %H:%M %z', time.localtime(t))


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
        self.cwd = None           # the proc's cwd (aos-spec/proc/cwd; the agent has none of its own): where its tools,
                                  # hooks and llm run (None = the caller's, a one-shot)
        self.cwd_set = None       # one given by "cwd set" (kept across a restart, so it wins then)
        self.kernel = None        # X ext add kernel: a kernel for its subagents too (PROC/kernel/), agentext
        self.extl = {}       # X ext, X <subdomain> ext: {level: what it took on} (agentext; registered in meta.json)
        self.inbox, self.answers, self.known = [], {}, set()
        self.media_pending, self.media_tmp = {}, None     # agentmedia: pictures being taken in (name -> how many messages), a one-shot's folder
        self.round = None
        self.phase = None
        self.stalled = None       # "Failed llm call" in aos-spec/agent: {"ids", "added", "reason"} of a round that stopped (llm failed / before_llm blocked);
                                  # 'wake': a plug runs it again by itself then (epoch seconds, agentreset), void once anything else takes the round
        self.stall_notes = {}     # id -> the reason (as it is) its round last stopped or was parked (an ask without -k ends on it, 3)
        self.parked = []          # "Park when the llm returns 3" in aos-spec/agent/park: the parked rounds (llm exit 3), each {"ids", "added", "reason", "entries", "seq"}
        self.retryq = []          # "ctl retry" in aos-spec/agent: stopped rounds put back by ctl retry, run before new messages
                                  # (kind "yielded": a round that gave way to a person at the screen waits here too, at the front)
        self.held = None          # a dict while a plug holds the loop (no round starts; the plug sets it, sets None and notifies)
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
        self.compacting = False   # "compact pauses first" in aos-spec/agent/compact: the hold (the round waits like under ctl pause), one at a time
        agent_plug.call(self, self.PLUGS, 'init')      # the plugs' own fields (PLUG 'at' init): mail, goal, compact, timer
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
    def set_phase(self, phase, limit=None):
        """Publish the round's next phase and its optional time limit in seconds."""
        with self.cv:
            step = self.phase['step'] + 1 if self.phase is not None else 1
            self.phase = {'phase': phase, 'since': time.time(), 'step': step, 'limit': limit}
            self.update_state()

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
            if self.round is not None and self.phase:
                p = self.phase
                line = f'round: {",".join(self.round["ids"])} {p["phase"]} since {utc_iso(p["since"])} step {p["step"]}'
                if p['limit'] is not None and p['limit'] > 0:
                    try:
                        line += f' deadline {utc_iso(p["since"] + p["limit"])}'
                    except (OverflowError, OSError, ValueError):
                        pass  # An unrepresentable deadline must not stop the round.
                lines.append(line)
            for got in agent_plug.call(self, self.PLUGS, 'status_lines'):      # the plugs' lines after line 1 (compact: "compacting:")
                lines += got
            if self.stalled:
                lines.append(f'waiting: {" ".join(self.stalled["ids"])} (their round stopped: {self.stalled["reason"]}; they go to the model '
                             + (f'by themselves at {wake_text(self.stalled["wake"])}, ' if self.stalled.get('wake') else '') +
                             'with the next message, or agent ctl retry; agent ctl cancel drops them)')
            for g in self.parked:      # "Park when the llm returns 3" in aos-spec/agent/park (this line is ours)
                lines.append(f'parked: {" ".join(g["ids"])} (the model took the round, no answer yet: '
                             f'{short_reason(g["reason"])}; agent ctl retry reruns it)')
            lines += ['warning: ' + w for w in self.warnings]
            lines += self.unsaved_lines()      # save.json, or the timers' list, cannot be written (agentsave)
            text = ''.join(x.replace('\n', ' ') + '\n' for x in lines)
            same = text == self.state_text
            if same and not self.status_behind:
                return
            old, self.state, self.state_text = self.state, s, text
            if self.proc:       # "agent status" in aos-spec/agent: the agent's own status, apart from the proc's PROC/state
                self.write_status(s, text)
            if not same:      # only a file written late: nobody waiting has to look again
                self.cv.notify_all()
        if old is not None and old != s:
            self.fire('status', {'from': old, 'to': s})

    def write_status(self, s, text):
        """(with self.cv held) PROC/agent/status, and PROC/state when stopping. A file that cannot be written is not an error: it
        is out of date until a later write works, tried at each save too (agentsave's status_behind); said once in the log."""
        files = [(os.path.join(self.proc, 'agent', 'status'), text, None)]
        if s == 'stopping':
            files.append((os.path.join(self.proc, 'state'), 'stopping\n', os.path.join(self.proc, 'agent')))
        behind = False
        for path, body, tmpdir in files:
            try:
                write_file(path, body, tmpdir)
            except OSError as e:
                if not (behind or self.status_behind):
                    log(f'{path} cannot be written ({e.strerror or e}): out of date until the next write')
                behind = True
        self.status_behind = behind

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
        if g.get('wake'):      # read back at a start (agentsave)
            st['wake'] = g['wake']
        if g.get('yielded'):    # likewise the reminder of one that gave way
            st['yielded'] = g['yielded']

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
