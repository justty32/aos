# agenthist.py: agent history ls|append|rm|set|summarize ("history" in aos-spec/agent): a mixin of agent.Agent. On an eca,
# rm, set and summarize are refused at the door ("history rm, set and summarize are refused" in aos-spec/agent/eca).
import copy, json

import aoslib as L
from agentbase import parse_range, reply
from agentmedia import media_mark, to_marks

ECA_REFUSED = ('rm', 'set', 'summarize')      # refused on an eca: its CLI keeps the conversation (agenthelp does not list them there)


def eca_refused(sub, X):
    """The one line (exit 2) of history rm|set|summarize on an eca."""
    return (f'agent history {sub}: this agent is an eca: its CLI keeps the conversation and aos does not change it, so '
            f'history {sub} is refused (nothing changed); instead, "{X} agent compact" replaces older entries with a '
            f'summary, and "{X} agent ctl cancel" drops a round not wanted')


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
                self.history[i[0]].pop('media', None)      # "history with images": what is put there is words only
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
