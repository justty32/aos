# llmkhook.py: the llm kernel's hooks (hook.md; llm kernel rules 15-19; from llm-kernel, 12-09: the 300-line limit) -- L/llm/hooks.json, llm hook ls|add|rm, the blockable before_call gate and the notify queue.
import json, os, threading

import aoslib as L
import proclib as P
from llmkbase import EVENTS, EVENT_RE, HOOK_TIMEOUT


class HookMixin:
    """The hooks of the llm domain (a mixin of llm-kernel's LLMKernel)."""

    # ----- hooks (hook.md; llm kernel rules 15-19) -----
    def hooks_load(self):
        try:
            with open(os.path.join(self.dir, 'hooks.json'), encoding='utf-8') as fh:
                d = json.load(fh)
            self.hooks = {ev: dict(hs) for ev, hs in d.items() if ev in EVENTS and isinstance(hs, dict)}
        except (OSError, ValueError, AttributeError):
            self.hooks = {}

    def hooks_save(self):
        P.write_file(os.path.join(self.dir, 'hooks.json'), json.dumps(self.hooks, ensure_ascii=False))

    def h_hook(self, argv, out):
        if not argv:
            raise L.UsageError('usage: llm hook ls [-a] | llm hook <event> add|rm|ls ...')
        if argv[0] == 'ls':
            p = L.AP('llm hook ls')
            p.add_argument('-a', '--all', action='store_true')
            a = p.parse_args(argv[1:])
            with self.cv:
                out.write(hook_lines(self.hooks, a.all))
            return 0
        ev, rest = argv[0], argv[1:]
        if not EVENT_RE.match(ev):
            return P.reply(out, 2, self.fail_text(f'bad event id "{ev}": only letters, digits, _ and - (hook rule 3)'))
        if ev not in EVENTS:          # rule 15: one event only
            return P.reply(out, 1, self.fail_text(f'no event "{ev}" here; the events of the llm kernel are: '
                                                  f'{" ".join(EVENTS)}'))
        if not rest:
            raise L.UsageError(f'usage: llm hook {ev} add|rm|ls ...')
        sub, rest = rest[0], rest[1:]
        if sub == 'ls' and not rest:
            with self.cv:
                out.write(hook_lines(self.hooks, event=ev))
            return 0
        if sub == 'add':
            p = L.AP(f'llm hook {ev} add')
            p.add_argument('-b', '--blockable', action='store_true')
            p.add_argument('-t', '--timeout', type=float, default=HOOK_TIMEOUT)
            p.add_argument('--name')
            p.add_argument('target')
            a = p.parse_args(rest)
            bad = L.path_check(f'llm hook {ev} add', a.target, 'a hook is a root, a unix path (give an absolute one)')
            if bad:
                return P.reply(out, bad[0], self.fail_text(bad[1]))
            if a.timeout <= 0:
                return P.reply(out, 2, self.fail_text('-t is more than 0 seconds'))
            path = os.path.normpath(a.target)
            if not L.resolve(path, []):
                return P.reply(out, 1, self.fail_text(f'cannot call {path}'))
            name = a.name or os.path.basename(path)
            if not EVENT_RE.match(name):
                return P.reply(out, 2, self.fail_text(f'bad hook name "{name}" (give --name)'))
            with self.cv:
                hs = self.hooks.setdefault(ev, {})
                if name in hs:
                    return P.reply(out, 1, self.fail_text(f'hook "{name}" is already on {ev} (use --name)'))
                hs[name] = {'target': path, 'blockable': a.blockable, 'timeout': a.timeout}
                self.hooks_save()
            self.log(f'hook {name} added on {ev} ({"blockable" if a.blockable else "notify"})')
            out.write(name + '\n')
            return 0
        if sub == 'rm' and len(rest) == 1:
            with self.cv:
                hs = self.hooks.get(ev, {})
                if rest[0] not in hs:
                    return P.reply(out, 1, self.fail_text(f'no hook "{rest[0]}" on {ev}'))
                del hs[rest[0]]
                if not hs:
                    self.hooks.pop(ev, None)
                self.hooks_save()
            self.log(f'hook {rest[0]} taken off {ev}')
            return 0
        raise L.UsageError(f'usage: llm hook {ev} add [-b] [-t S] [--name N] <target> | rm <name> | ls')

    def call_hook(self, n, h, ev):
        ns = {}
        rc, out = L.call_capture(h['target'], [], ev, timeout=h['timeout'], procs=self.children,
                                 env=dict(os.environ, AOS_HOOK_EVENT='before_call'), nostart=ns)
        if 'why' in ns:     # hook rule 12, llm kernel rule 19: let it through; one English warning line in L/log
            self.log(f'before_call hook {n} could not be started ({ns["why"]}); let the call through')
            return None
        return rc, out

    def gate(self, data):
        """rule 15: before_call -- the notify hooks queued (one line, hook rule 8), then the blockable ones in ls order:
        the first non-0 (a crash or a timeout too) blocks (hook rules 9-11). -> (name, reason) or None."""
        ev = json.dumps(data, ensure_ascii=False).encode()
        with self.cv:
            hs = list(self.hooks.get('before_call', {}).items())
            for n, h in hs:
                if not h['blockable']:
                    self.hookq.append((n, dict(h), ev))
            if self.hookq and self.hook_worker is None:
                self.hook_worker = threading.Thread(target=self.hook_loop, daemon=True)
                self.hook_worker.start()
            self.cv.notify_all()
        for n, h in hs:
            if not h['blockable']:
                continue
            res = self.call_hook(n, h, ev)
            if res is None:
                continue
            rc, out = res
            if rc != 0:
                return n, out.strip() or f'exit {rc}'
        return None

    def hook_loop(self):
        while True:
            with self.cv:
                while not self.hookq:
                    self.hook_busy = False
                    self.cv.notify_all()
                    if self.end.is_set():
                        return
                    self.cv.wait(0.5)
                n, h, ev = self.hookq.pop(0)
                self.hook_busy = True
            self.call_hook(n, h, ev)


def hook_lines(hooks, all_=False, event=None):
    """hook rules 6, 7 (the same lists as the agent's hook ls)."""
    out = []
    for ev in sorted(hooks):
        hs = hooks[ev]
        if (event is not None and ev != event) or not hs:
            continue
        if event is None and not all_:
            out.append(f'{ev}\t{len(hs)}')
            continue
        for n, h in hs.items():
            kind = 'blockable' if h['blockable'] else 'notify'
            out.append(f'{n}\t{kind}\t{h["target"]}' if event is not None else f'{ev}\t{n}\t{kind}\t{h["target"]}')
    return ''.join(x + '\n' for x in out)
