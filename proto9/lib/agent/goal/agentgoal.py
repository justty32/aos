# agentgoal.py: the goal of a running agent (aos-spec/agent/goal): goal set/clear/done/remind and the "agent goal" calls; a mixin of agent.Agent.
import json, os

import aos_later
import aos_lib as L
from aos_wire import LineError, read_argv_line
from agentbase import GOAL_HOOKS, GOAL_NUDGES, GOAL_TOOL, HOOK_TIMEOUT, read_text, reply


def same_prog(a, b):
    """The same program: equal, or two paths that lead to the same file (one of them through a link)."""
    if a == b:
        return True
    return isinstance(a, str) and isinstance(b, str) and os.path.realpath(a) == os.path.realpath(b)


GOAL_DESC = 'Call this only when the current goal is reached. The goal: '      # then the goal's text: what the model reads for the tool goal_done

SEND_BACKS = 1        # how often goal_done before any work is sent back for one goal (0: never)
NOT_YET = ('the goal is not marked done: no tool has worked since it was set. Do the goal with your tools first, then call goal_done. '
           'If the goal needs no tool, call goal_done again.')
CHECK_TIMEOUT = 20      # seconds for the check of goal set --check when -t gives none ("goal set" in aos-spec/agent/goal)
CHECK_MOST = 280        # the most -t takes: goal_done is a tool, a tool may run TOOL_TIMEOUT (300) s, and it waits 295 s
CHECK_SHOWN = 500       # characters of a failed check's output given back


def check_words(line):
    """The program of goal set --check, one line of text -> its words ("Programs to run later" in aos-spec/base/req; a target in
    $AOS_HOME kept as $AOS_HOME/...: "Kept paths" in aos-spec/proc/portable). Raises UsageError."""
    try:
        words = read_argv_line(line.strip())
    except LineError as e:
        raise L.UsageError(f'agent goal set: --check cannot be split into words: {e}; no goal set') from None
    if not words:
        raise L.UsageError('agent goal set: --check is empty; no goal set')
    words, bad = L.later_words('agent goal set --check', words, 'the agent runs it as a file (give an absolute path)')
    if bad:
        raise L.UsageError(f'{bad[1]}; no goal set')
    return [L.home_fold(words[0])] + words[1:]


class GoalMixin:
    """goal (extension goal) and "agent goal ...": a mixin of agent.Agent."""

    # ----- goal -----
    def goal_init(self):
        """Agent.__init__ (PLUG 'at' init): no goal yet."""
        self.goal = None

    def goal_text(self):
        g = self.goal
        return '' if not g else (f'status: {g["status"]}\nreminders: {g["count"]}\nnudges: {g["nudges"]}\n'
                                 f'total: {g["total"]}\nmax: {g["max"] if g["max"] is not None else "none"}\n'
                                 + (f'check: {aos_later.text(g["check"])}\n' if g.get('check') else '')
                                 + (f'check timeout: {g["check_timeout"]:g}\n' if g.get('check_timeout') else '') +
                                 f'goal: {g["text"]}\n')

    def goal_emit(self, event):
        """goal_set / goal_done / goal_paused go out through emit ("The three goal events" in aos-spec/agent/goal); the content is the goal as JSON."""
        self.emit(event, self.goal_json())

    def goal_json(self):
        """The current goal as JSON, in bytes: the content of the three events, and the stdin of a check."""
        with self.cv:
            g = dict(self.goal or {})
        data = {'agent': self.proc, 'status': g.get('status'), 'goal': g.get('text'), 'reminders': g.get('count'),
                'nudges': g.get('nudges'), 'total': g.get('total'), 'max': g.get('max')}
        return json.dumps(data, ensure_ascii=False).encode()

    def goal_check(self, words, limit=CHECK_TIMEOUT):
        """Run the goal's check ("goal set --check" in aos-spec/agent/goal) for at most limit s, not under the lock -> None when it passed (exit 0), else the
        English for why the goal is not done."""
        ns = {}
        try:
            run = aos_later.replace(words)
        except aos_later.CannotCall as e:
            ns['why'] = str(e)
        else:
            rc, out = L.run_capture(run[0], run[1:], self.goal_json(), timeout=limit, env=self.tool_env(), procs=self.children,
                                    cwd=self.cwd, nostart=ns)
        if 'why' in ns:
            return f'its check could not be called ({ns["why"]})'
        return None if rc == 0 else f'its check did not pass (exit {rc}): {L.one_line(out, CHECK_SHOWN)}'

    def goal_mark_done(self, force):
        """goal done ("goal done and goal clear" in aos-spec/agent/goal): force skips the check -> (exit code, text)."""
        with self.cv:
            g = self.goal
        if not g:
            return 1, 'no goal'
        why = self.goal_first_ask(g) if not force else None
        if why:
            return 1, why
        why = self.goal_check(g['check'], g.get('check_timeout', CHECK_TIMEOUT)) if g.get('check') and g['status'] != 'done' and not force else None
        if why:
            return 1, f'the goal is not done: {why}'
        with self.cv:
            if self.goal is not g:
                return 1, 'the goal was changed while its check ran; nothing marked'
            changed, g['status'] = g['status'] != 'done', 'done'
        if changed:
            self.goal_emit('goal_done')
        return 0, ''

    def goal_first_ask(self, g):
        """"goal_done before any work" in aos-spec/agent/goal: the model of this agent calls goal_done, and no other tool of its
        rounds has worked since goal set -> why it is sent back, at most SEND_BACKS times for a goal; else None. Only a round of our own is looked
        at (its phase says goal_done runs now): an eca's CLI has tools of its own, which we do not see."""
        with self.cv:
            if g['status'] == 'done' or g.get('worked') or g.get('sent_back', 0) >= SEND_BACKS or (self.phase or {}).get('phase') != 'tool goal_done':
                return None
            g['sent_back'] = g.get('sent_back', 0) + 1
        return NOT_YET

    def goal_tool_ran(self, name, ok):
        """PLUG 'at' tool_ran: a tool of a round ran; one that worked, goal_done apart, is work on the goal."""
        with self.cv:
            if self.goal and ok and name != 'goal_done':
                self.goal['worked'] = True

    def goal_set(self, text, nudges=GOAL_NUDGES, max_=None, check=None, check_timeout=None):
        """A new goal ("goal set" in aos-spec/agent/goal); hangs one notify hook (done -> goal remind --tools K) and the goal_done tool,
        whose description then holds the goal. A name someone else already has is left alone (not hung).
        nudges: -n N (in a row); max_: -m M (in all; None = no cap); check: the words of --check; check_timeout: its -t."""
        with self.cv:
            self.goal = {'status': 'active', 'text': text, 'count': 0, 'nudges': nudges, 'total': 0, 'max': max_,
                         **({'check': check} if check else {}), **({'check_timeout': check_timeout} if check_timeout else {})}
            for ev, (name, target) in GOAL_HOOKS.items():
                hs = self.hooks.setdefault(ev, {})
                if name not in hs:
                    hs[name] = {'target': target, 'blockable': False, 'timeout': HOOK_TIMEOUT}
            if 'goal_done' not in self.tools:
                self.tools['goal_done'] = GOAL_TOOL
            if same_prog(self.tools['goal_done'], GOAL_TOOL):      # the model knows the goal from its first round on, not from the first reminder
                self.descs['goal_done'] = GOAL_DESC + text
        self.goal_emit('goal_set')

    def goal_clear(self):
        with self.cv:
            self.goal = None
            for ev, (name, target) in GOAL_HOOKS.items():   # only take away what goal set put there
                hs = self.hooks.get(ev, {})
                if same_prog(hs.get(name, {}).get('target'), target):
                    del hs[name]
                if not hs:
                    self.hooks.pop(ev, None)
            if same_prog(self.tools.get('goal_done'), GOAL_TOOL):
                del self.tools['goal_done']
                self.descs.pop('goal_done', None)

    def goal_take_off(self):
        """X agent ext rm goal ("Adding and removing goal" in aos-spec/agent/goal): a goal there is cleared as goal clear
        does (the goal, its hook and its tool go), then goal is taken off; added back it has no goal. Run under the lock
        with unregistering it (ExtList.on_rm_locked), so no goal set comes in between. -> ''."""
        with self.cv:
            if self.goal is not None:
                self.goal_clear()
        return ''

    def goal_remind(self, tools=0):
        """`goal remind [--tools K]` ("goal remind" in aos-spec/agent/goal) (the done hook calls it with the event's "tools"; people may too, K = 0):
        K > 0 = progress: the count in a row goes back to 0, and it reminds all the same ("How reminders are
        counted"). When nothing is waiting and the goal is on, say the reminder; after N reminders in a row without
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
                msg = f'goal: {g["text"]} (reminder {g["total"]})'      # N counts them all
        if paused:
            self.goal_emit('goal_paused')
        return self.say(msg)

    def h_goal(self, argv, stdin, out):
        if not self.has_ext('goal'): raise L.UsageError(self.ext_missing('goal'))      # not in the ext list ("Extensions at the agent level" in aos-spec/agent/ext)
        if not argv:
            with self.cv:
                text = self.goal_text()
            out.write(text)      # after the lock: a reader may stall
            return 0
        sub, rest = argv[0], argv[1:]
        if sub == 'set':
            p = L.AP('agent goal set')
            p.add_argument('-n', '--nudges', type=int, default=GOAL_NUDGES)
            p.add_argument('-m', '--max', type=int)      # reminders in all; none = no cap
            p.add_argument('--check', metavar='LINE')
            p.add_argument('-t', '--timeout', type=float, metavar='SEC')      # seconds the check may run
            p.add_argument('text', nargs='*')
            a = L.parse_words(p, rest)     # flags among or after the words too, -- as say/ask
            if a.nudges < 1:
                raise L.UsageError('agent goal set: -n must be 1 or more')
            if a.max is not None and a.max < 1:
                raise L.UsageError('agent goal set: -m must be 1 or more')
            if a.timeout is not None and a.check is None:
                raise L.UsageError('agent goal set: -t is the time limit of the check, so it needs --check; no goal set')
            if a.timeout is not None and not 0 < a.timeout <= CHECK_MOST:
                raise L.UsageError(f'agent goal set: -t must be above 0 and at most {CHECK_MOST} (the model\'s goal_done is a tool, '
                                   'and a tool may run 300 s); no goal set')
            text = read_text(a.text, stdin)
            if not text.strip():
                raise L.UsageError('agent goal set: empty goal')
            self.goal_set(text, a.nudges, a.max, check_words(a.check) if a.check is not None else None, a.timeout)
            return 0
        if sub == 'done':
            p = L.AP('agent goal done')
            p.add_argument('--force', action='store_true')      # mark it done without the check
            return reply(out, *self.goal_mark_done(p.parse_args(rest).force))
        if sub == 'clear':
            if rest:      # a wrong call does nothing: "goal clear --zz" must not clear ("Common exit codes" in aos-spec/base/call)
                raise L.UsageError('agent goal clear takes no arguments (nothing done)')
            self.goal_clear()
            return 0
        if sub == 'remind':
            p = L.AP('agent goal remind')
            p.add_argument('--tools', type=int, default=0, metavar='K')
            a = p.parse_args(rest)
            return reply(out, *self.goal_remind(a.tools))
        raise L.UsageError(f'agent goal: unknown command "{sub}"')


PLUG = {'name': 'goal', 'mixins': (GoalMixin,),     # this extension's plug (agent_plug.py)
        'calls': {('agent', 'goal'): 'h_goal'},
        'help': {'rows': {('agent',): ('tokens', [('goal', 'a goal it is reminded of until done: set, done, clear, remind')]),
                          ('agent', 'goal'): (None, [('set [-n N] [-m M] [--check LINE [-t SEC]] <words>',
                                                     'the goal; -n reminders a round, -m in all; --check: a program that must exit 0, within -t s (20)'),
                                                    ('done [--force]', 'mark the goal done, when its check passes; --force: without the check'),
                                                    ('clear', 'drop the goal'),
                                                    ('remind [--tools K]', 'remind the model of the goal now')])},
                 'here': {('agent', 'goal'): ('has_ext', 'goal')}},
        'saved': {'goal': 'hooks'},
        'ext': {'names': {'agent': (None, ('goal',))},
                'switch': {('agent', 'goal'): {'rm_locked': 'goal_take_off'}}},     # under the lock: no goal set between clearing it and the rm
        'at': {'init': 'goal_init', 'tool_ran': 'goal_tool_ran'}}
