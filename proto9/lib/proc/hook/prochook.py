# prochook.py: the hooks of a proc's own domain, a mixin for a P.Proc (aos-spec/proc/hook; used by the llm kernel, webchat).
# Given its domain, its events, its file and the add flags of its own at set-up (hook_setup): "<domain> hook
# ls|help|<event> add|rm|ls|help", the blockable gate and the notify queue. A hook added with a domain flag (the llm
# kernel's --content) gets the event with one more key the gate's caller passes; others get the event as it is.
# Callbacks for the domain (no-ops here, called outside the lock): hook_added, hook_removed, hook_outcome; the hooks'
# env: hook_env (ours plus AOS_HOOK_EVENT unless the domain overrides it).
import json, math, os, re, threading, time

import aos_lib as L
import aos_later
import proclib as P

EVENT_RE = re.compile(r'^[A-Za-z0-9_-]+$')
HOOK_TIMEOUT = 60              # seconds, the default timeout (aos-spec/proc/hook/impl)
SEALED = 'sealed'              # call_hook: the proc is ending (hook_seal) or the caller gone; not started
SEAL_WAIT = 5                  # seconds hook_seal waits before it logs that a hook is still being spawned


class Unreadable(L.HomeUnset):
    """The hooks file is there and cannot be read: no start, the file is left as it is ("Carrying on after a new install" in
    aos-spec/proc/updatable). A HomeUnset on purpose: whoever stops on that one stops on this one, and never writes the file over."""


def name_ok(name):
    """A hook's name ("Register: add" in aos-spec/proc/hook; mostly the target's file name, dots and all): not empty, no blank,
    "/" or unprintable character (ls is one TAB-separated line each). "help" is a name too: rm -- help takes it off."""
    return name != '' and all(c.isprintable() and not c.isspace() and c != '/' for c in name)


class HookMixin:
    """The hooks of a proc's domain (a mixin; self.cv, self.end, self.log, self.fail_text and self.children are the proc's)."""

    def hook_setup(self, domain, events, path, what, flags=None):
        """domain: what the calls start with ("llm"); events: the only events there are; path: the hooks file;
        what: how the events' owner is called in the message that lists them ("llm kernel"); flags: the add flags of
        the domain's own, flag -> key ({"--content": "content"}): given, the record has key: true, ls shows the key
        as one more column, and the gate adds that key of its `more` to this hook's event."""
        self.hdomain, self.hevents, self.hpath, self.hwhat = domain, list(events), path, what
        self.hflags = dict(flags or {})
        self.hooks = {}              # event -> {name: {"target", "blockable", "timeout"[, key: true]}} (kept in self.hpath)
        self.hookq, self.hook_worker, self.hook_busy = [], None, False
        self.hspawning, self.hsealed = 0, False     # being spawned now (Starting); none starts from now on (hook_seal)

    def hooks_load(self):
        try:
            with open(self.hpath, encoding='utf-8') as fh:
                d = json.load(fh)
            hooks = {ev: dict(hs) for ev, hs in d.items() if ev in self.hevents and isinstance(hs, dict)}
        except FileNotFoundError:       # not there: nothing kept
            self.hooks = {}
            return
        except (OSError, ValueError, AttributeError, RecursionError) as e:      # there and unreadable (a top level that is not an object too): refuse
            raise Unreadable(f'{self.hpath}: cannot be read ({getattr(e, "strerror", None) or e}); not started, the file is left as it is')
        self.hooks = self.hooks_paths(hooks, L.home_unfold)      # L.HomeUnset is not caught: no start, the file is left as it is

    @staticmethod
    def hooks_paths(hooks, f):
        """A copy of hooks with each hook's target run through f (L.home_fold to write, L.home_unfold to read: "Kept paths"
        in aos-spec/proc/portable); what is of another shape stays as it is."""
        return {ev: {n: dict(h, target=f(h['target'])) if isinstance(h, dict) and isinstance(h.get('target'), str) else h
                     for n, h in hs.items()} for ev, hs in hooks.items()}

    def hooks_save(self):
        P.write_file(self.hpath, json.dumps(self.hooks_paths(self.hooks, L.home_fold), ensure_ascii=False))

    # ----- for the domain to override (called outside the lock; what they raise is logged by its type only) -----
    def hook_added(self, event, name, record):
        """A hook was added (record: as kept in the hooks file)."""

    def hook_removed(self, event, name, record):
        """A hook was taken off."""

    def hook_outcome(self, event, name, kind, record):
        """A hook ran: kind 'ok' (exit 0), 'blocked' (exited non-0 by itself; a notify hook blocks nothing), 'crashed'
        (ended by a signal), 'timeout' (killed at its timeout), 'missing' (could not be started: let through)."""

    def hook_env(self, event):
        """The env a hook runs in: ours, plus AOS_HOOK_EVENT. A domain carried inside another program (the llm part on an
        agent) overrides it to leave the carrier's own variables out."""
        return dict(os.environ, AOS_HOOK_EVENT=event)

    def hook_tell(self, fn, *args):
        try:
            fn(*args)
        except Exception as e:      # the domain's own code; its text may hold what the hook saw: only the type
            self.log(f'{fn.__name__} failed ({type(e).__name__})')

    def h_hook(self, argv, out):
        rows = [('ls [-a]', 'each event and how many hooks it has; -a every hook')] + \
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
                text = hook_lines(self.hooks, a.all, flags=self.hflags.values())
            out.write(text)      # after the lock: a reader may stall
            return 0
        ev, rest = argv[0], argv[1:]
        if not EVENT_RE.match(ev):
            return P.reply(out, 2, self.fail_text(f'bad event id "{ev}": only letters, digits, _ and - ("Events" in aos-spec/proc/hook)'))
        if ev not in self.hevents:          # only the events it names: a word this level does not know (exit 2)
            raise L.unknown_word(ev, rows, f'{self.hdomain} hook')
        more = ''.join(f' [{f}]' for f in self.hflags)
        ev_rows = [(f'add [-b] [-t S] [--name N]{more} [--] <target> [argv...]', f'run a program on {ev}'), ('rm <name>', 'take a hook off by its name'),
                   ('ls', f'list the hooks on {ev}'), L.HELP_ROW]
        if not rest:
            raise L.unknown_word('', ev_rows, f'{self.hdomain} hook {ev}')
        rc = L.help_at(rest, ev_rows, out, f'{self.hdomain} hook {ev}')
        if rc is not None:
            return rc
        sub, rest = rest[0], rest[1:]
        if sub == 'ls' and not rest:
            with self.cv:
                text = hook_lines(self.hooks, event=ev, flags=self.hflags.values())
            out.write(text)
            return 0
        if sub == 'add':
            p = L.AP(f'{self.hdomain} hook {ev} add',
                     usage=f'{self.hdomain} hook {ev} add [-b] [-t S] [--name N]{more} [--] <target> [argv...]')
            p.add_argument('-b', '--blockable', action='store_true')
            p.add_argument('-t', '--timeout', type=float, default=HOOK_TIMEOUT)
            p.add_argument('--name')
            for f, k in self.hflags.items():
                p.add_argument(f, dest='hflag_' + k, action='store_true')
            a, words = L.parse_later(p, rest)      # "Registered by a request" in aos-spec/base/req
            if a.blockable and not ev.startswith('before_'):      # "Blocking hooks" in aos-spec/proc/hook (the agent's: exit 1)
                return P.reply(out, 1, self.fail_text(f'only before_ events can take a blockable hook, not "{ev}"'))
            words, bad = L.later_words(f'{self.hdomain} hook {ev} add', words,
                                       'a hook is a root, a unix path (give an absolute one)')
            if bad:
                return P.reply(out, bad[0], self.fail_text(bad[1]))
            if not 0 < a.timeout < math.inf:      # nan is refused too
                return P.reply(out, 2, self.fail_text('-t must be a number of seconds above 0'))
            try:      # checked with it replaced now; kept unreplaced (later-detail.md)
                path = aos_later.replace(words[:1])[0]
            except aos_later.CannotCall as e:
                return P.reply(out, 1, self.fail_text(f'cannot call {words[0]}: {e}'))
            if not L.runnable(path):
                return P.reply(out, 1, self.fail_text(f'cannot call {path}'))
            name = a.name or os.path.basename(path)
            if not name_ok(name):
                return P.reply(out, 2, self.fail_text(f'bad hook name "{name}" (give --name)'))
            with self.cv:
                hs = self.hooks.setdefault(ev, {})
                if name in hs:
                    return P.reply(out, 1, self.fail_text(f'hook "{name}" is already on {ev} (use --name)'))
                rec = hs[name] = {'target': words[0], **({'argv': words[1:]} if words[1:] else {}),
                                  'blockable': a.blockable, 'timeout': a.timeout,
                                  **{k: True for k in self.hflags.values() if getattr(a, 'hflag_' + k)}}
                self.hooks_save()
                rec = dict(rec)
            kinds = ['blockable' if a.blockable else 'notify'] + [k for k in self.hflags.values() if rec.get(k)]
            self.log(f'hook {name} added on {ev} ({", ".join(kinds)})')
            self.hook_tell(self.hook_added, ev, name, rec)
            out.write(name + '\n')
            return 0
        if sub == 'rm' and rest[:1] == ['--']:      # "To pass help as an argument instead, put it on stdin or after --" in aos-spec/base/call-help
            rest = rest[1:]
        if sub == 'rm' and len(rest) == 1:
            with self.cv:
                hs = self.hooks.get(ev, {})
                if rest[0] not in hs:
                    return P.reply(out, 1, self.fail_text(f'no hook "{rest[0]}" on {ev}'))
                rec = hs.pop(rest[0])
                if not hs:
                    self.hooks.pop(ev, None)
                self.hooks_save()
            self.log(f'hook {rest[0]} taken off {ev}')
            self.hook_tell(self.hook_removed, ev, rest[0], rec)
            return 0
        if sub in ('ls', 'rm'):
            raise L.UsageError(f'usage: {self.hdomain} hook {ev} ls | rm <name> (nothing done)')
        raise L.unknown_word(sub, ev_rows, f'{self.hdomain} hook {ev}')

    def call_hook(self, event, n, h, ev, cancel=None):
        """Run one hook (outside the lock). -> None: it could not be started; SEALED: the proc is ending (hook_seal) or cancel
        (an Event) is set, not started; else (exit code, its output). One the proc ended (hook_seal, cancel): no outcome.
        Being spawned (hspawning: from the last look at the seal until its process is in self.children) is waited for."""
        ns = {}
        try:      # "Words with $" in aos-spec/base/req: replaced now from our own env (not AOS_HOOK_EVENT, added for it)
            words = aos_later.replace([h['target']] + list(h.get('argv') or []))
        except aos_later.CannotCall as e:
            ns['why'] = str(e)
        else:
            env = self.hook_env(event)
            st = Starting(self)
            def count():      # run_capture's last step before Popen, after its one lookup (a stuck file system stalls
                with self.cv:  # there, uncounted): the seal looked at once more, then counted as being spawned until settled
                    if self.hsealed or (cancel is not None and cancel.is_set()):
                        return SEALED, ''
                    st.on, self.hspawning = True, self.hspawning + 1
            try:
                t0 = time.monotonic()
                rc, out = L.run_capture(words[0], words[1:], ev, timeout=h['timeout'], procs=st, cancel=cancel,
                                         env=env, nostart=ns, before=count)
            finally:
                st.settle()
            if rc == SEALED:
                return SEALED
        if 'why' in ns:     # "A hook cannot be called" in aos-spec/proc/hook: let it through; one English warning line in the log
            if self.hsealed or (cancel is not None and cancel.is_set()):     # but the proc ended or the caller left first
                return SEALED
            self.log(f'{event} hook {n} could not be started ({ns["why"]}); let the call through')
            self.hook_tell(self.hook_outcome, event, n, 'missing', dict(h))
            return None
        if (rc < 0 and self.hsealed) or (rc == 130 and cancel is not None and cancel.is_set()):     # ended by the proc
            return rc, out                                                                           # or cancel: no outcome
        kind = ('ok' if rc == 0 else 'crashed' if rc < 0 else      # run_capture: 124 and the time used up = it was killed
                'timeout' if rc == 124 and time.monotonic() - t0 >= h['timeout'] else 'blocked')
        self.hook_tell(self.hook_outcome, event, n, kind, dict(h))
        return rc, out

    def gate(self, event, data, more=None, cancel=None, hooks=None):
        """The event -- the notify hooks queued ("Notify-only hooks" in aos-spec/proc/hook), then the blockable ones in ls order:
        the first non-0 (a crash or a timeout too) blocks ("Blocking hooks", "Several blocking hooks on one event", "The
        reason for a block"). more: {key: value} for the hooks added with a domain flag of that key (the llm kernel's
        "content"): their event is data plus those keys; every other hook gets data alone. -> (name, reason) or None.
        cancel (a threading.Event, the caller gone): once set the hook running is ended and no other starts. hooks: the
        event's [(name, record)] the caller read under self.cv and judged on (else read here)."""
        evs = {}

        def ev_for(h):
            ks = tuple(k for k in self.hflags.values() if h.get(k) is True and more and k in more)
            if ks not in evs:
                d = dict(data, **{k: more[k] for k in ks})
                try:
                    evs[ks] = json.dumps(d, ensure_ascii=False).encode()
                except UnicodeEncodeError:      # a lone surrogate (an escape in what the caller sent): as \u....
                    evs[ks] = json.dumps(d).encode()
            return evs[ks]
        with self.cv:
            hs = list(self.hooks.get(event, {}).items()) if hooks is None else list(hooks)
            for n, h in hs:
                if not h['blockable']:
                    self.hookq.append((event, n, dict(h), ev_for(h)))
            if self.hookq and self.hook_worker is None:
                self.hook_worker = threading.Thread(target=self.hook_loop, daemon=True)
                self.hook_worker.start()
            self.cv.notify_all()
        for n, h in hs:
            if not h['blockable']:
                continue
            res = self.call_hook(event, n, h, ev_for(h), cancel)
            if res is None:
                continue
            if res is SEALED:      # the proc is ending, or the caller gone: its caller answers that, not this
                return n, 'not run: stopping or cancelled'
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

    def hook_seal(self):
        """At the end, before the proc ends self.children: no hook starts from now on (SEALED); -> once each one being spawned
        is a child or could not start, however long (given up, it would outlive the proc); one not spawned yet never is."""
        with self.cv:
            self.hsealed = True
            late = not self.cv.wait_for(lambda: not self.hspawning, SEAL_WAIT) and self.hspawning
        if late:
            self.log(f'{late} hook(s) still being spawned after {SEAL_WAIT} s; waiting for them, to end them')
            with self.cv:
                self.cv.wait_for(lambda: not self.hspawning)      # Starting.settle wakes it

    def hook_drain(self):
        """At the end: let the notify hooks run out (at most 2 s), then drop what is left."""
        with self.cv:
            self.cv.wait_for(lambda: not (self.hookq or self.hook_busy), 2)
            self.hookq.clear()


class Starting:
    """run_capture's procs set for one hook: being spawned (on, in hspawning) ends once its process is a child, or settle."""

    def __init__(self, proc):
        self.proc, self.on = proc, False

    def add(self, p):
        self.proc.children.add(p)      # first: hook_seal waits for this, so the proc ends it with the rest
        self.settle()

    def discard(self, p):
        self.proc.children.discard(p)

    def settle(self):
        with self.proc.cv:
            if self.on:
                self.on = False
                self.proc.hspawning -= 1
                self.proc.cv.notify_all()


def hook_lines(hooks, all_=False, event=None, flags=()):
    """The hook lists ("List the hooks of one event", "List the events" in aos-spec/proc/hook; the same as the agent's hook ls).
    flags: the keys of the domain's own add flags; each one a hook has is one more column after the target."""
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
            tg = aos_later.text([h['target']] + list(h.get('argv') or []))     # unreplaced, the whole string of words
            tg += ''.join(f'\t{k}' for k in flags if h.get(k) is True)
            out.append(f'{n}\t{kind}\t{tg}' if event is not None else f'{ev}\t{n}\t{kind}\t{tg}')
    return ''.join(x + '\n' for x in out)
