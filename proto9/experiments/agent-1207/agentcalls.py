# agentcalls.py: the calls a running agent answers on PROC/.sock and PROC/agent/.sock -- the proc's own (ctl stop, state, src, log, cwd), the kernel domain handed to kernlib, and "agent ..." dispatched to the parts, with "agent history ..."; a mixin of agent.Agent.
import copy, json, os

import aoslib as L
from agentbase import ASK_TIMEOUT, COMPACT_KEEP, from_check, not_absolute, parse_range, read_file, read_text, reply


class CallsMixin:
    """the calls (proc rules 1, 4, 6, 16; "agent ..." and "agent history ..."): a mixin of agent.Agent."""

    # ----- the calls -----
    def handle(self, argv, stdin, out):
        """PROC/.sock: the proc's own (ctl stop|pause|resume, state, status, src, log, cwd), the kernel domain (agent
        v0.1.10: it is a kernel for its subagents) and the agent domain. Whatever changed is saved (kept across a restart)."""
        try:
            return self.handle1(argv, stdin, out)
        finally:
            self.save()

    def handle1(self, argv, stdin, out):
        usage = 'usage: ctl stop | state | status | src | log | cwd [set <abs>] | ext ls|add ... | kernel ... | agent ... | eca ... (an eca) | wca ... (a wca)'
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
        if head == 'ext':        # X ext: the domains on X (user 12-09 paragraphs 313, 314; extdom.py, agentext.ext_plug)
            return self.ext_call('X', rest, out)
        if rest[:1] == ['ext'] and self.ext_here(head):     # X <subdomain> ext (registered in agentext.DOMS)
            return self.ext_call(head, rest[1:], out)
        if head == 'kernel':     # X ext has kernel: X kernel exec ... (three cuts); else no kernel here (agent rule 27)
            if self.kernel is None:
                raise L.UsageError(self.ext_missing('kernel'))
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
        if head == 'eca':          # eca rules 1-4: the screen, for an agent whose llm is eca-llm (agenteca.py)
            return self.h_eca(rest, stdin, out)
        if head == 'wca': return self.h_wca(rest, stdin, out)      # wca rules 4, 7: conv, new (agentwca.py)
        raise L.UsageError(f'unknown call "{" ".join(argv)}" (nothing done); {usage}')     # proc rule 6

    def h_agent(self, argv, stdin, out):
        if not argv:
            raise L.UsageError('usage: agent say|ask|listen|chat|ctl|status|history|system|llm|tools|hook|emit|goal|tokens|'
                               'compact|timer|mail|ext ...')
        sub, rest = argv[0], argv[1:]
        if sub in ('say', 'ask'):
            p = L.AP(f'agent {sub}')
            p.add_argument('--queue', action='store_true')
            p.add_argument('--from', dest='frm')     # agent rule 35: who said it (an absolute root; not checked)
            if sub == 'ask':
                p.add_argument('-t', '--timeout', type=float, default=ASK_TIMEOUT)
                p.add_argument('-k', '--keep-waiting', action='store_true')    # rule 14: do not end when the round stops
            # hole 179 (user 12-09 paragraphs 259-261, choice a): the words may be several; a word starting with "-" is
            # read as a flag wherever it is (before, after or among the words: "hi -t 5 there" = the words "hi there",
            # 5 s); after "--" all is words; one quoted argument ("fix the -t bug") is one word; an unknown -x is a usage
            # error. Round 15 (hole 173) took everything from the first word on as words; this replaces it.
            p.add_argument('text', nargs='*')
            a = L.parse_words(p, rest)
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
        if sub in ('goal', 'compact') and not self.has_ext(sub):     # user 12-09 paragraph 299: not in the ext list
            raise L.UsageError(self.ext_missing(sub))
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
            a = L.parse_words(p, rest, 'note')     # hole 179: flags among or after the words too, -- as say/ask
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
        if sub == 'ext':         # X agent ext: goal, compact, tools-call, llm-self, aos-mcp
            return self.ext_call('agent', rest, out)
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
