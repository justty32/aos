# prochook.py: the hooks of a proc's own domain, a mixin for a P.Proc (aos-spec/proc/hook; used by the llm kernel, webchat).
# Given its domain, its events and its file at set-up (hook_setup): "<domain> hook ls|help|<event> add|rm|ls|help",
# the blockable gate and the notify queue.
import json, os, re, threading, time

import aoslib as L
import aoslater
import proclib as P

EVENT_RE = re.compile(r'^[A-Za-z0-9_-]+$')
HOOK_TIMEOUT = 60              # seconds, the default timeout (aos-spec/proc/hook/impl)


class HookMixin:
    """The hooks of a proc's domain (a mixin; self.cv, self.end, self.log, self.fail_text and self.children are the proc's)."""

    def hook_setup(self, domain, events, path, what):
        """domain: what the calls start with ("llm"); events: the only events there are; path: the hooks file;
        what: how the events' owner is called in the message that lists them ("llm kernel")."""
        self.hdomain, self.hevents, self.hpath, self.hwhat = domain, list(events), path, what
        self.hooks = {}              # event -> {name: {"target", "blockable", "timeout"}} (kept in self.hpath)
        self.hookq, self.hook_worker, self.hook_busy = [], None, False

    def hooks_load(self):
        try:
            with open(self.hpath, encoding='utf-8') as fh:
                d = json.load(fh)
            self.hooks = {ev: dict(hs) for ev, hs in d.items() if ev in self.hevents and isinstance(hs, dict)}
        except (OSError, ValueError, AttributeError):
            self.hooks = {}

    def hooks_save(self):
        P.write_file(self.hpath, json.dumps(self.hooks, ensure_ascii=False))

    def h_hook(self, argv, out):
        rows = [('ls [-a]', 'list the hooks (-a: of every event, empty ones too)')] + \
            [(ev, f'the hooks run on {ev}') for ev in self.hevents] + [L.HELP_ROW]
        if not argv:
            raise L.unknown_word('', rows, f'{self.hdomain} hook')
        rc = L.help_at(argv, rows, out, f'{self.hdomain} hook', lambda a: self.h_hook(a, out),
                       self.hevents.__contains__)      # "help" in aos-spec/base/call: an event is a level, help <event> goes down
        if rc is not None:
            return rc
        if argv[0] == 'ls':
            p = L.AP(f'{self.hdomain} hook ls')
            p.add_argument('-a', '--all', action='store_true')
            a = p.parse_args(argv[1:])
            with self.cv:
                out.write(hook_lines(self.hooks, a.all))
            return 0
        ev, rest = argv[0], argv[1:]
        if not EVENT_RE.match(ev):
            return P.reply(out, 2, self.fail_text(f'bad event id "{ev}": only letters, digits, _ and - ("Events" in aos-spec/proc/hook)'))
        if ev not in self.hevents:          # only the events it names: a word this level does not know (exit 2)
            raise L.unknown_word(ev, rows, f'{self.hdomain} hook')
        ev_rows = [('add [-b] [-t S] [--name N] [--] <target> [argv...]', f'run a program on {ev}'), ('rm <name>', 'take a hook off by its name'),
                   ('ls', f'list the hooks on {ev}'), L.HELP_ROW]
        if not rest:
            raise L.unknown_word('', ev_rows, f'{self.hdomain} hook {ev}')
        rc = L.help_at(rest, ev_rows, out, f'{self.hdomain} hook {ev}')
        if rc is not None:
            return rc
        sub, rest = rest[0], rest[1:]
        if sub == 'ls' and not rest:
            with self.cv:
                out.write(hook_lines(self.hooks, event=ev))
            return 0
        if sub == 'add':
            p = L.AP(f'{self.hdomain} hook {ev} add',
                     usage=f'{self.hdomain} hook {ev} add [-b] [-t S] [--name N] [--] <target> [argv...]')
            p.add_argument('-b', '--blockable', action='store_true')
            p.add_argument('-t', '--timeout', type=float, default=HOOK_TIMEOUT)
            p.add_argument('--name')
            a, words = L.parse_later(p, rest)      # "Registered by a request" in aos-spec/base/req
            words, bad = L.later_words(f'{self.hdomain} hook {ev} add', words,
                                       'a hook is a root, a unix path (give an absolute one)')
            if bad:
                return P.reply(out, bad[0], self.fail_text(bad[1]))
            if a.timeout <= 0:
                return P.reply(out, 2, self.fail_text('-t is more than 0 seconds'))
            try:      # checked with it replaced now; kept unreplaced (later-detail.md)
                path = aoslater.replace(words[:1])[0]
            except aoslater.CannotCall as e:
                return P.reply(out, 1, self.fail_text(f'cannot call {words[0]}: {e}'))
            if not L.runnable(path):
                return P.reply(out, 1, self.fail_text(f'cannot call {path}'))
            name = a.name or os.path.basename(path)
            if not EVENT_RE.match(name):
                return P.reply(out, 2, self.fail_text(f'bad hook name "{name}" (give --name)'))
            with self.cv:
                hs = self.hooks.setdefault(ev, {})
                if name in hs:
                    return P.reply(out, 1, self.fail_text(f'hook "{name}" is already on {ev} (use --name)'))
                hs[name] = {'target': words[0], **({'argv': words[1:]} if words[1:] else {}), 'blockable': a.blockable,
                            'timeout': a.timeout}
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
        if sub in ('ls', 'rm'):
            raise L.UsageError(f'usage: {self.hdomain} hook {ev} ls | rm <name> (nothing done)')
        raise L.unknown_word(sub, ev_rows, f'{self.hdomain} hook {ev}')

    def call_hook(self, event, n, h, ev):
        ns = {}
        try:      # "Words with $" in aos-spec/base/req: replaced now from our own env (not AOS_HOOK_EVENT, added for it)
            words = aoslater.replace([h['target']] + list(h.get('argv') or []))
        except aoslater.CannotCall as e:
            ns['why'] = str(e)
        else:
            rc, out = L.run_capture(words[0], words[1:], ev, timeout=h['timeout'], procs=self.children,
                                     env=dict(os.environ, AOS_HOOK_EVENT=event), nostart=ns)
        if 'why' in ns:     # "A hook cannot be called" in aos-spec/proc/hook: let it through; one English warning line in the log
            self.log(f'{event} hook {n} could not be started ({ns["why"]}); let the call through')
            return None
        return rc, out

    def gate(self, event, data):
        """The event -- the notify hooks queued ("Notify-only hooks" in aos-spec/proc/hook), then the blockable ones in ls order:
        the first non-0 (a crash or a timeout too) blocks ("Blocking hooks", "Several blocking hooks on one event", "The
        reason for a block"). -> (name, reason) or None."""
        ev = json.dumps(data, ensure_ascii=False).encode()
        with self.cv:
            hs = list(self.hooks.get(event, {}).items())
            for n, h in hs:
                if not h['blockable']:
                    self.hookq.append((event, n, dict(h), ev))
            if self.hookq and self.hook_worker is None:
                self.hook_worker = threading.Thread(target=self.hook_loop, daemon=True)
                self.hook_worker.start()
            self.cv.notify_all()
        for n, h in hs:
            if not h['blockable']:
                continue
            res = self.call_hook(event, n, h, ev)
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
                event, n, h, ev = self.hookq.pop(0)
                self.hook_busy = True
            self.call_hook(event, n, h, ev)

    def hook_drain(self):
        """At the end: let the notify hooks run out (at most 2 s), then drop what is left."""
        end = time.time() + 2
        with self.cv:
            while (self.hookq or self.hook_busy) and time.time() < end:
                self.cv.wait(0.1)
            self.hookq.clear()


def hook_lines(hooks, all_=False, event=None):
    """The hook lists ("List the hooks of one event", "List the events" in aos-spec/proc/hook; the same as the agent's hook ls)."""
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
            tg = aoslater.text([h['target']] + list(h.get('argv') or []))     # unreplaced, the whole string of words
            out.append(f'{n}\t{kind}\t{tg}' if event is not None else f'{ev}\t{n}\t{kind}\t{tg}')
    return ''.join(x + '\n' for x in out)
