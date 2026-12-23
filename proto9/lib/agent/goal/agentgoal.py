# agentgoal.py: the goal of a running agent (aos-spec/agent/goal): goal set/clear/done/remind and the "agent goal" calls; a mixin of agent.Agent.
import json, os

import aos_lib as L
from agentbase import GOAL_HOOKS, GOAL_NUDGES, GOAL_TOOL, HOOK_TIMEOUT, read_text, reply


def same_prog(a, b):
    """The same program: equal, or two paths that lead to the same file (one of them through a link)."""
    if a == b:
        return True
    return isinstance(a, str) and isinstance(b, str) and os.path.realpath(a) == os.path.realpath(b)


GOAL_DESC = 'Call this only when the current goal is reached. The goal: '      # then the goal's text: what the model reads for the tool goal_done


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
                                 f'goal: {g["text"]}\n')

    def goal_emit(self, event):
        """goal_set / goal_done / goal_paused go out through emit ("The three goal events" in aos-spec/agent/goal); the content is the goal as JSON."""
        with self.cv:
            g = dict(self.goal or {})
        data = {'agent': self.proc, 'status': g.get('status'), 'goal': g.get('text'), 'reminders': g.get('count'),
                'nudges': g.get('nudges'), 'total': g.get('total'), 'max': g.get('max')}
        self.emit(event, json.dumps(data, ensure_ascii=False).encode())

    def goal_set(self, text, nudges=GOAL_NUDGES, max_=None):
        """A new goal ("goal set" in aos-spec/agent/goal); hangs one notify hook (done -> goal remind --tools K) and the goal_done tool,
        whose description then holds the goal. A name someone else already has is left alone (not hung). nudges: -n N (in a row); max_: -m M (in all; None = no cap)."""
        with self.cv:
            self.goal = {'status': 'active', 'text': text, 'count': 0, 'nudges': nudges, 'total': 0, 'max': max_}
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
                out.write(self.goal_text())
            return 0
        sub, rest = argv[0], argv[1:]
        if sub == 'set':
            p = L.AP('agent goal set')
            p.add_argument('-n', '--nudges', type=int, default=GOAL_NUDGES)
            p.add_argument('-m', '--max', type=int)      # reminders in all; none = no cap
            p.add_argument('text', nargs='*')
            a = L.parse_words(p, rest)     # flags among or after the words too, -- as say/ask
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


PLUG = {'name': 'goal', 'mixins': (GoalMixin,),     # this extension's plug (agent_plug.py)
        'calls': {('agent', 'goal'): 'h_goal'},
        'help': {'rows': {('agent',): ('tokens', [('goal', 'a goal it is reminded of until done: set, done, clear, remind')]),
                          ('agent', 'goal'): (None, [('set [-n N] [-m M] <words>', 'the goal; -n reminders a round, -m in all'),
                                                    ('done', 'mark the goal done'),
                                                    ('clear', 'drop the goal'),
                                                    ('remind [--tools K]', 'remind the model of the goal now')])},
                 'here': {('agent', 'goal'): ('has_ext', 'goal')}},
        'saved': {'goal': 'hooks'},
        'ext': {'names': {'agent': (None, ('goal',))},
                'switch': {('agent', 'goal'): {'rm_locked': 'goal_take_off'}}},     # under the lock: no goal set between clearing it and the rm
        'at': {'init': 'goal_init'}}
