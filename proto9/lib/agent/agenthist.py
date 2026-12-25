# agenthist.py: agent history ls|append|rm|set|summarize ("history" in aos-spec/agent) and agent clear ("clear" in aos-spec/agent): a
# mixin of agent.Agent. On an eca, rm, set and summarize are refused at the door ("history rm, set and summarize are refused" in aos-spec/agent/eca).
import json

import aos_json
import aos_lib as L
import agent_plug
from agentbase import count_error, parse_range, pull_range, reply
from agentmedia import media_mark, to_marks

ECA_REFUSED = ('rm', 'set', 'summarize')      # refused on an eca: its CLI keeps the conversation (agenthelp does not list them there)


def eca_refused(sub, X):
    """The one line (exit 2) of history rm|set|summarize on an eca."""
    return (f'agent history {sub}: this agent is an eca: its CLI keeps the conversation and aos does not change it, so '
            f'history {sub} is refused (nothing changed); instead, "{X} agent compact" replaces older entries with a '
            f'summary, "{X} agent clear" starts a new conversation, and "{X} agent ctl cancel" drops a round not wanted')


class HistMixin:
    """agent history ...: a mixin of agent.Agent."""

    def h_history(self, argv, stdin, out):
        if not argv:
            subs = 'ls|append' if self.ext_here('eca') else 'ls|append|rm|set|summarize'      # as agenthelp lists them
            raise L.UsageError(f'usage: agent history {subs} ...')
        sub, rest = argv[0], argv[1:]
        if sub in ECA_REFUSED and self.ext_here('eca'):     # before its arguments and stdin: nothing is read, nothing changes
            return reply(out, 2, eca_refused(sub, self.root()))
        if sub == 'ls':
            p = L.AP('agent history ls')
            p.add_argument('range', nargs='?')
            p.add_argument('-a', '--all', action='store_true')
            p.add_argument('-n', type=int)
            p.add_argument('-l', '--long', action='store_true')
            p.add_argument('-j', '--json', action='store_true')
            p.add_argument('--tools', choices=['skip', 'brief', 'full'], default='brief')
            spec, words = pull_range(rest, p)      # "Ranges" in aos-spec/agent/detail: a word like -3 or -3- is a range, not a flag
            a = p.parse_args(words)
            spec = one_range(spec, a.range)
            if a.n is not None and a.n < 0:
                raise count_error(str(a.n))
            with self.cv:
                h = aos_json.copy(self.history)
            if spec:      # a range wins over -a and -n
                idx = parse_range(spec, len(h))
            elif a.all:
                idx = list(range(len(h)))
            else:
                k = 20 if a.n is None else a.n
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
                if not a.long and len(t) > 203:       # 201 to 203: cut to 200 and '...' it would not be shorter
                    t = t[:200] + '...'
                t = ''.join(media_mark(m) + ' ' for m in e.get('media') or []) + t      # "history with images" in aos-spec/agent/image
                role = e['role'] + (f' (from {e["from"]})' if e.get('from') else '')     # "Where from is recorded" in aos-spec/agent/from (the form is ours)
                out.write(f'{i + 1}\t{role}\t{t}\n')
            return 0
        if sub == 'append':
            p = L.AP('agent history append')
            p.add_argument('--role', choices=['user', 'assistant', 'tool'], default='user')
            p.add_argument('--id', default='')
            p.add_argument('--image', action='append', default=[])      # "history with images" in aos-spec/agent/image
            a = p.parse_args(rest)
            if a.image and not self.has_ext('image'):      # "Without image": refused at the door, before anything else
                return reply(out, 2, self.image_missing())
            if a.image and a.role == 'tool':
                return reply(out, 2, 'agent history append: --image goes with --role user or assistant, not tool (a tool '
                             'entry has no pictures); nothing appended')
            e = {'role': a.role, 'text': stdin.read().decode('utf-8', 'replace').rstrip('\n')}
            if a.role == 'tool':
                e['id'] = a.id
            media = []
            if a.image:
                rc, media = self.media_take(a.image)
                if rc:
                    return reply(out, rc, media)
                e['media'] = media
            try:
                with self.cv:
                    if e.get('media') and not self.has_ext('image'):     # "ext rm image" came after media_take: marks only
                        to_marks(e)
                    self.history.append(e)
                    out.write(f'{len(self.history)}\n')
            finally:
                self.media_release(media)      # the hold, also when the pictures became marks
            return 0
        if sub == 'rm':
            usage = 'usage: agent history rm <range> | --all'
            words = rest[1:] if rest[:1] == ['--'] else rest      # after "--" the word is a range, "--all" too (a bad one)
            if len(words) != 1:
                raise L.UsageError(usage)
            with self.cv:
                if words[0] == '--all' and rest[0] != '--':      # "history rm --all" in aos-spec/agent: the record edit with "everything": no check, no event
                    del self.history[:]
                    return 0
                idx = parse_range(words[0], len(self.history))
                del self.history[idx[0]:idx[-1] + 1]
            return 0
        if sub == 'set':
            words = rest[1:] if rest[:1] == ['--'] else rest
            if len(words) != 1:
                raise L.UsageError('usage: agent history set <n>')
            with self.cv:
                parse_range(words[0], len(self.history), True)      # before stdin is read: a bad one is told at once, in a terminal too
            text = stdin.read().decode('utf-8', 'replace').rstrip('\n')
            with self.cv:
                i = parse_range(words[0], len(self.history), True)      # again: the history may have changed while stdin was read
                self.history[i[0]]['text'] = text
                self.history[i[0]].pop('media', None)      # "history with images": what is put there is words only
            return 0
        if sub == 'summarize':
            p = L.AP('agent history summarize')
            p.add_argument('--role', choices=['user', 'assistant'], default='user')
            p.add_argument('range', nargs='?')
            spec, words = pull_range(rest, p)
            a = p.parse_args(words)
            spec = one_range(spec, a.range)
            if not spec:
                raise L.UsageError('usage: agent history summarize [--role user|assistant] <range>')
            with self.cv:
                parse_range(spec, len(self.history))      # before stdin is read
            text = stdin.read().decode('utf-8', 'replace').rstrip('\n')
            with self.cv:
                idx = parse_range(spec, len(self.history))
                self.history[idx[0]:idx[-1] + 1] = [{'role': a.role, 'text': text}]
            return 0
        raise L.UsageError(f'agent history: unknown command "{sub}"')

    def h_clear(self, argv, out):
        """"clear" in aos-spec/agent: a new conversation. Refused (1, nothing changed) while stopping, while the eca screen is open or
        opening, while a compact runs, while a round is unfinished (running, stalled, parked, retry-queued); then, under the one lock, the
        CLI session of an eca or the webchat session of a wca is forgotten, the history is emptied and usage last is unknown."""
        if argv:
            raise L.UsageError('usage: agent clear')
        eca = self.ext_here('eca')
        claimed = False
        try:
            with self.cv:
                if self.stopping:
                    return reply(out, 1, 'agent is stopping')
                if eca:      # an eca open in flight writes session.json back: claim the opening for the time of the look
                    if getattr(self, 'screen_opening', False):
                        return reply(out, 1, CLEAR_SCREEN)
                    self.screen_opening = claimed = True
            if claimed and self.proc and self.screen_up():      # tmux runs here, not under the lock (it may take seconds)
                return reply(out, 1, CLEAR_SCREEN)
            if claimed:      # a CLI an eca left running (the plugs' say)
                why = next((w for w in agent_plug.call(self, self.PLUGS, 'cli_stays', 'clear') if w), None)
                if why:
                    return reply(out, 1, why)
            with self.cv:
                if self.stopping:
                    return reply(out, 1, 'agent is stopping')
                if self.compacting:
                    return reply(out, 1, 'cannot clear: a compact is running; call it again when it is done')
                ids = list(dict.fromkeys(i for g in ([self.round] if self.round else []) + self.stopped_groups() for i in g['ids']))
                if ids:
                    return reply(out, 1, f'cannot clear: {", ".join(ids)} {"is" if len(ids) == 1 else "are"} not answered yet; '
                                         f'wait for {"it" if len(ids) == 1 else "them"}, or run "agent ctl cancel" first')
                agent_plug.call(self, self.PLUGS, 'clear')      # the plugs at clear: eca first (a session id left behind would bring the old conversation back), wca
                del self.history[:]      # in place: others hold the list
                self.usage['last'] = None      # "tokens" in aos-spec/agent/tokens: not known again until the next model call
            return 0
        finally:
            if claimed:
                with self.cv:
                    self.screen_opening = False
                    self.cv.notify_all()


CLEAR_SCREEN = 'cannot clear: the screen is open; close it and run clear again'


def one_range(pulled, positional):
    """The range given as a word like -3 (pulled out before the flags) or as the positional one: both is an error."""
    if pulled and positional:
        raise L.UsageError(f'give one range, not "{positional}" and "{pulled}"')
    return pulled or positional
