# agentcompact.py: compact on a running agent (aos-spec/agent/compact): "agent compact [-k K] [instructions]"; a mixin.
# Hold the agent (its own hold, apart from ctl pause: the round waits at the same two points), ask its llm for a summary,
# history summarize, let go. Before the model call it waits at most min(the llm limit, COMPACT_WAIT) s ("Time limit before the model
# call"); a request from inside the agent's own running round (the peer's pid, aosserve.peer_pid) is refused at once; status says the phase.
# An eca on eca-llm --fresh or an agent on a direct llm (llm/openai-text, openai-image, openai-image-gen) with --fresh: exit 0,
# nothing to compact (before all else). An eca carrying claude (agentclaude.claude_on) on Claude Code whose compact item is not
# taken off: the CLI compacts its own (no -k). Which way is fixed once, at the call's entry, from the llm line as run then:
# eca-llm is told by --cli-compact.
# Either way, an eca-llm whose call would go without AOS_AGENT_SELF (looked at as the call goes out) is not called:
# compact fails, the history stays (agenttools.llm_selfless).
# --who (not in help; compact_auto asks it): prints who would compact now (cli, agent, none), does nothing.
import copy, json, os, threading, time

import aoslib as L
import aostime
from agentbase import COMPACT_ASK, COMPACT_KEEP, LLM_PARKED, log, read_text, reply
from agentbaseconst import COMPACT_WAIT
from agentclaude import CLI_COMPACT
from agenthook import LATE


CLI_NO_K = ('agent compact -k: Claude Code compacts this eca\'s own conversation (claude\'s compact item, on by default) and decides '
            'how much to keep; call it without -k, or take the item off first (X eca claude ext rm compact) (nothing done)')
WHILE = {'stop': 'waiting for a stop between steps', 'hooks': 'running before_llm hooks', 'screen': 'waiting for the screen'}     # "while ..." of a timeout
OWN_ROUND = ("compact refused: this request comes from inside this agent's running round ({}), and compact can start only when that step is "
             'over. Ask from a notify hook, a timer, or after the round.')
OWN_ROUND_TAIL = ". A request from a tool or hook of this agent's own round cannot work; ask from a notify hook, a timer, or after the round."


class Late(Exception):
    """Compact ran out of its time before the model call (str: the reason; "compact failed: " goes in front)."""


def secs(x):
    return f'{round(x, 1):g}'


def parent_pid(pid):
    """PPid of pid (/proc/<pid>/status: the name in /proc/<pid>/stat may hold spaces and brackets) -> int, or None (gone, unreadable)."""
    try:
        with open(f'/proc/{pid}/status', 'rb') as fh:
            for line in fh:
                if line.startswith(b'PPid:'):
                    return int(line[5:])
    except (OSError, ValueError):
        pass
    return None


DIRECT = ('openai-text', 'openai-image', 'openai-image-gen')     # the direct llms (aos-spec/llm/impl.md), by file name


def fresh_direct(argv):
    """A direct llm with --fresh: it sends the model only the round it answers. -> its name, or None."""
    name = os.path.basename(argv[0]) if argv else ''
    return name if name in DIRECT and '--fresh' in argv[1:] else None


# "agent status" in aos-spec/agent: the words of compact's phase in the "compacting:" line (agentcompact keeps compact_info["phase"] one of these keys)
COMPACT_PHASES = {'stop': 'waiting for a stop between steps', 'hooks': 'before_llm hooks', 'screen': 'waiting for the screen',
                  'model': 'model call', 'replace': 'replacing history'}


class CompactMixin:
    """the extension compact: a mixin of agent.Agent."""

    # ----- compact -----
    def compact_init(self):
        """Agent.__init__ (PLUG 'at' init): compact's fields (the hold, self.compacting, is the body's)."""
        self.compact_info = None  # while compacting: {"asked", "budget", "until", "phase", "since", "since_m", "limit", "spent"} (agentcompact; wall times for status, monotonic ones for the limits)
        self.compact_ev = None    # set on ctl stop: the compact running gives up ("compact fails" in aos-spec/agent/compact)

    def compact_lines(self):
        """(with self.cv held; PLUG 'at' status_lines) "compact pauses first" in aos-spec/agent/compact: line 1 is paused once it holds, then this line."""
        return [self.compact_line()] if self.compacting and self.compact_info else []

    def compact_stop(self):
        """(with self.cv held; PLUG 'at' stopping_locked) "compact fails" in aos-spec/agent/compact: a compact half done gives up, the history stays."""
        if self.compact_ev is not None:
            self.compact_ev.set()

    def compact_line(self):
        """(with self.cv held) "compacting: <phase> since <t>, asked <t0>, gives up at <t>" (times as in the log; none in the last phase): the
        time stamps are for a status file that is read later ("agent status" in aos-spec/agent)."""
        i, ts = self.compact_info, aostime.utc_iso
        line = f'compacting: {COMPACT_PHASES[i["phase"]]} since {ts(i["since"])}, asked {ts(i["asked"])}'
        if i['phase'] == 'model':
            return line + f', gives up at {ts(i["since"] + i["limit"])}'
        return line if i['phase'] == 'replace' else line + f', gives up at {ts(i["asked"] + i["budget"])}'

    def h_compact(self, argv, stdin, out):
        if not self.has_ext('compact'): raise L.UsageError(self.ext_missing('compact'))      # not in the ext list ("Extensions at the agent level" in aos-spec/agent/ext)
        if argv == ['--who']:      # compact_auto's question, not in help: only as the one word (never a flag, nor a note)
            return reply(out, *self.compact(None, '', True))
        p = L.AP('agent compact')
        p.add_argument('-k', '--keep', type=int)      # none: COMPACT_KEEP (agentcompact; claude's compact item takes no -k)
        p.add_argument('note', nargs='*')
        a = L.parse_words(p, argv, 'note')     # "say" in aos-spec/agent: flags among or after the words too, -- as say/ask
        if a.keep is not None and a.keep < 0:
            raise L.UsageError('agent compact: -k must be 0 or more')
        return reply(out, *self.compact(a.keep, read_text(a.note, stdin), caller=L.peer_pid()))      # the caller's pid: a request from inside the round is refused

    def compact(self, keep, note, who=False, caller=None):
        """X agent compact [-k K] [instructions] (compact_run; what the request answers) -> (exit code, text). caller: the pid on the other end of the
        request (aosserve.peer_pid), or None."""
        rc, text, _ = self.compact_run(keep, note, caller, who)
        return rc, text

    def compact_run(self, keep, note, caller=None, who=False):
        """Hold the agent (not ctl pause: self.compacting, the same two stops), wait for it to stop between steps, ask its own llm once for a summary of
        the entries before the last K (and before the first sentence not answered yet), history summarize them into one, let go; waits until done.
        keep None: COMPACT_KEEP. Before the model call it gives up after min(the llm limit, COMPACT_WAIT) s ("Time limit before the model call"
        in aos-spec/agent/compact). -> (exit code, text, kind): kind compacted | nothing | failed | refused (not started: one is running already, or
        the caller is inside the round)."""
        run, why = self.llm_run_argv()      # the line as called now, with --claude-carried when it carries claude
        fresh = self.fresh_of(run)
        cli = not fresh and self.cli_compacts(run)
        if who:
            return 0, 'none' if fresh else 'cli' if cli else 'agent', 'nothing'
        if fresh:      # "No compacting with a new conversation every round" in aos-spec/agent/eca: before -k is looked at
            return 0, fresh, 'nothing'
        if cli and keep is not None:      # "The compact item" in aos-spec/agent/eca/claude/compact: the CLI compacts its own, no -k
            return 2, CLI_NO_K, 'failed'
        keep = COMPACT_KEEP if keep is None else keep
        with self.cv:
            if self.stopping:
                return 1, 'agent stopped', 'failed'
            what = self.inside_round(caller)      # "compact pauses first": a request from the round itself would wait for a stop that cannot come
            if what:
                return 1, OWN_ROUND.format(what), 'refused'
            if self.compacting:      # one at a time; the live seconds are told here, the status file holds time stamps
                i, now = self.compact_info, time.time()
                return 1, (f'compact refused: one is running already ({COMPACT_PHASES[i["phase"]]} for {secs(now - i["since"])} s, asked '
                           f'{secs(now - i["asked"])} s ago); it finishes by itself, and its result goes to the compacted or compact_failed event '
                           'and X/log'), 'refused'
            now, mono = time.time(), time.monotonic()
            budget = min(self.llm_limit(), COMPACT_WAIT)      # fixed now: a later "agent llm timeout" does not move it
            self.compacting = True
            self.compact_ev = threading.Event()
            self.compact_info = {'asked': now, 'budget': budget, 'until': mono + budget, 'phase': 'stop', 'since': now, 'since_m': mono,
                                 'limit': None, 'spent': {}}
        self.update_state()
        t0, ev, tail = time.monotonic(), True, ' (the history is as it was)'
        try:
            try:
                rc, text, ev = self.compact_go(keep, note, run, why, cli)
            except Late as e:      # the reason says it all
                rc, text, tail = 1, str(e), ''
            out = text
            if rc and ev and not self.stopping:
                self.emit('compact_failed', json.dumps({'agent': self.proc, 'reason': text}, ensure_ascii=False).encode())
                out = 'compact failed: ' + text + tail
            kind = 'compacted' if rc == 0 and text.startswith('compacted') else 'nothing' if rc == 0 else 'failed'
            log(f'compact ({kind}, {secs(time.monotonic() - t0)} s): {L.one_line(out, 300)}')
            return rc, out, kind
        finally:
            with self.cv:
                self.compacting = False
                self.compact_ev = self.compact_info = None
                self.cv.notify_all()
            self.update_state()
            self.save()

    def compact_go(self, keep, note, run, why, cli):
        """compact_run after it took the hold -> (exit code, text, whether a failure goes out as compact_failed); raises Late when its time is up."""
        if cli:
            rc, why_ = self.cli_compact_check()
            if why_:
                return rc, why_, False
            keep = 0      # no last K kept besides: what is not answered yet stays (compact1)
            run.insert(2, CLI_COMPACT)      # eca-llm runs /compact: decided here, not again on its side
        # "compact pauses first" in aos-spec/agent/compact: wait under cv until the round (if any) is between two steps; step() leaves its wait and clears
        # gate_waiting in one cv hold, and loop() claims a round under cv too, so compact's model call and a round's never run at once
        with self.cv:
            while not self.stopping and self.round is not None and not self.gate_waiting:
                rem = self.compact_info['until'] - time.monotonic()
                if rem <= 0:
                    raise Late(self.compact_late())
                self.cv.wait(min(rem, 0.2))
            if self.stopping:
                return 1, 'agent stopped', False
        self.update_state()
        rc, text = self.compact1(keep, note, run, why, cli)
        return rc, text, text != 'agent stopped'

    def inside_round(self, pid):
        """What the process pid is, or has among its parents (up to 64 up), of the round's own children (RoundProcs): "tool X", "hook X", "the model
        call"; None = nothing (also pid 0 or None, and one that is gone: "not self")."""
        if not isinstance(pid, int) or pid <= 0:
            return None
        mine = {p.pid: what for p, what in self.round_procs.copy().items()}
        for _ in range(64):
            if pid in mine:
                return mine[pid]
            pid = parent_pid(pid)
            if not pid or pid <= 1:
                return None
        return None

    def compact_phase(self, name, limit=None):
        """Into the phase name (COMPACT_PHASES): the one before it is counted (for the timeout text), status says so."""
        now, mono = time.time(), time.monotonic()
        with self.cv:
            i = self.compact_info
            i['spent'][i['phase']] = i['spent'].get(i['phase'], 0) + mono - i['since_m']
            i.update(phase=name, since=now, since_m=mono, limit=limit)
        self.update_state()

    def compact_late(self):
        """The reason of a timeout before the model call: where it was, and the seconds in each phase so far ("Time limit before the model call")."""
        with self.cv:
            i = self.compact_info
            spent = dict(i['spent'])
            spent[i['phase']] = spent.get(i['phase'], 0) + time.monotonic() - i['since_m']
            ph = i['phase']
        got = ', '.join(f'{k} {secs(spent[k])} s' for k in WHILE if k in spent)
        return (f'timed out after {i["budget"]:g} s before the model call, while {WHILE[ph]} ({got}); history is unchanged'
                + (OWN_ROUND_TAIL if ph == 'stop' else ''))

    def cli_compacts(self, run):
        """run (llm_run_argv) is eca-llm claude told --claude-carried, the compact item is on (by default: "compact is on
        by default" in aos-spec/agent/eca/claude/compact) and nothing keeps it from working (ecaclaude.compact_why)."""
        import ecaclaude as C
        import ecalib as E
        e, o = E.split_llm(run or []), E.a2a_of(run or [])
        return bool(self.proc and e and o and o['claude']) and not C.compact_why(*e) and C.compact_on(self.proc)

    def fresh_of(self, run):
        """eca-llm --fresh, or a direct llm with --fresh: "nothing to compact: ..." (why), else ''."""
        import ecalib as E
        o = E.a2a_of(run or [])
        if o and o.get('fresh'):     # eca-llm --fresh: every round is a new conversation, there is none to shorten
            return ('nothing to compact: its llm is eca-llm --fresh (a new conversation every round; notes.md is its '
                    'memory), so the history is left as it is')
        fd = fresh_direct(run or [])
        return (f'nothing to compact: its llm is {fd} --fresh (the model sees each round alone; notes.md is its memory), '
                'so the history is left as it is') if fd else ''

    def cli_compact_check(self):
        """aos-spec/agent/eca/claude/compact, before anything is done (-k was refused already) -> (exit code, why) or (0, ''): the screen open (1);
        no conversation yet (0, "nothing to compact", no event)."""
        import ecalib as E
        from ecaclaudellm import SCREEN_COMPACT
        if self.screen_up():
            return 1, SCREEN_COMPACT
        sid = E.read_session(self.proc, 'claude')
        if not sid or not E.claude_saved(sid):
            return 0, 'nothing to compact: Claude Code has no conversation for this agent yet'
        return 0, ''

    def compact1(self, keep, note, llm, why, cli):
        """llm, why: the line as fixed at the entry (llm_run_argv); cli: the CLI compacts (llm has --cli-compact)."""
        with self.cv:
            h = self.history
            open_ = {id(e) for g in self.stopped_groups() + ([self.round] if self.round else []) for e in g['entries'].values()}
            end = max(len(h) - keep, 0)
            first = next((i for i, e in enumerate(h) if id(e) in open_), None)
            if first is not None:      # "Which part is replaced" in aos-spec/agent/compact: what is not answered yet stays, and all after it
                end = min(end, first)
            while 0 < end < len(h) and h[end].get('role') == 'tool':     # not between a call and its results
                end -= 1
            if end < 2:
                return 0, 'nothing to compact'      # no event; it goes on ("compact resumes")
            snap = list(h[:end])
            seg = copy.deepcopy(snap)
            system = self.system
            ev = self.compact_ev
        if why:      # no llm set, or it cannot be called
            self.fire('llm_failed', {'exit': None, 'reason': why, 'compact': True})
            return 1, why
        ask = COMPACT_ASK + ('\n' + note.strip() if note and note.strip() else '')
        req = {'system': system, 'history': seg + [{'role': 'user', 'text': ask}], 'tools': []}    # no "round" ("Writing the summary")
        if self.proc:
            req['agent'] = self.proc      # as a round's call ("Calling the llm" in aos-spec/agent/main/llm)
        self.compact_phase('hooks')
        until = self.compact_info['until']
        blocked = self.gate('before_llm', {'history_len': len(req['history']), 'compact': True}, until)
        if self.stopping:      # first: a ctl stop that ended a hook is not a hook blocking, and not a timeout
            return 1, 'agent stopped'
        if blocked is LATE:
            raise Late(self.compact_late())
        if blocked is not None:
            return 1, f'a before_llm hook "{blocked[0]}" blocked the call for the summary: {blocked[1]}'
        env = self.llm_env()      # as the call goes out, after before_llm (a hook may have taken llm-self off)
        why = self.llm_selfless(llm, env, compact=True)      # eca-llm with no AOS_AGENT_SELF: no conversation to summarize
        if why:
            self.fire('llm_failed', {'exit': None, 'reason': why, 'compact': True})
            return 1, why
        ns = {}
        limit = self.llm_limit()      # the llm time limit (aos-spec/agent/timeout): the same limit as a round's call
        self.compact_phase('screen')
        # "No open while running outside the screen" in aos-spec/agent/eca: eca-llm runs the CLI for the summary too; no screen opened meanwhile.
        # False: stopping, or its time before the model call is up (not marked: no llm_end)
        if not self.llm_begin('compact', until):
            if self.stopping:
                return 1, 'agent stopped'
            raise Late(self.compact_late())
        self.compact_phase('model', limit)
        t0 = time.time()
        try:
            rc, out = L.run_capture(llm[0], llm[1:], json.dumps(req, ensure_ascii=False).encode(), timeout=limit,
                                     cancel=ev, procs=self.children, cwd=self.cwd, nostart=ns, env=env)
        finally:
            self.llm_end()
            if cli:      # killed (time limit, stop) or failed: eca-llm may not have cleared its marks
                import ecaclaudellm
                ecaclaudellm.compact_clear(self.proc)
        sec = round(time.time() - t0, 3)
        if self.stopping:      # "compact fails" in aos-spec/agent/compact: a ctl stop half way: given up, the history stays
            return 1, 'agent stopped'
        if self.timed_out(rc, sec, limit, ns):      # aos-spec/agent/timeout (nothing goes again: compact is not a round)
            log(f'llm timed out after {limit:g} s (compact): killed')
            self.fire('llm_failed', {'exit': rc, 'reason': out.strip(), 'sec': sec, 'timeout': limit, 'compact': True})
            return 1, f'llm failed: {out.strip()} (killed, with all it started)'
        if rc == LLM_PARKED and 'why' not in ns:      # "compact fails": not parked, no parked event (it is not a round)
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
        if reply_.get('media'):      # "compact fails" in aos-spec/agent/compact: the model drew while writing the summary; the pictures are not taken in
            return 1, 'the reply for the summary has images (it is asked with no tools, and pictures are not taken in)'
        summary = reply_.get('text', '').strip()
        if not summary:
            return 1, 'the summary is empty'
        self.compact_phase('replace')
        with self.cv:      # "Replacing with the summary" in aos-spec/agent/compact: compare, then change (same objects and the same content as when asked)
            h = self.history
            if len(h) < end or any(a is not b for a, b in zip(h[:end], snap)) or h[:end] != seg:
                return 1, 'the history changed while the summary was being written (history rm, set, a cancel ...)'
            h[:end] = [{'role': 'user', 'text': f'(summary of {end} earlier entries, compacted {L.now_ts()})\n{summary}'}]
            kept = len(h) - 1
            self.usage['last'] = None      # "compact's usage" in aos-spec/agent/compact: not known again until the next model call
        self.emit('compacted', json.dumps({'agent': self.proc, 'replaced': end, 'kept': kept}, ensure_ascii=False).encode())
        return 0, f'compacted {end} entries into 1, kept {kept}'


PLUG = {'name': 'compact', 'mixins': (CompactMixin,),     # this extension's plug (agent_plug.py)
        'calls': {('agent', 'compact'): 'h_compact'},
        'help': {'rows': {('agent',): ('goal', [('compact [-k N] [words]', 'replace older history with a summary; -k keeps the last lines', [
                          ('-k N', 'keep the last N entries as they are (refused where Claude Code compacts the eca itself)'),
                          ('[words]', 'what the summary should mind, given to the model with the request; or on stdin')])])},
                 'here': {('agent', 'compact'): ('has_ext', 'compact')}},
        'at': {'init': 'compact_init', 'status_lines': 'compact_lines', 'stopping_locked': 'compact_stop'}}
