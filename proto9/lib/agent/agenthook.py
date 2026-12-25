# agenthook.py: the hooks of a running agent (aos-spec/agent/hook, aos-spec/agent/hook-tool); a mixin of agent.Agent.
# Notify hooks in one line, blockable gates (with a time limit when compact asks: gate until=), before_tool changing the args, emit, the
# "agent hook" calls, and letting the notify line run out at the end.
import json, math, os, threading, time

import aos_lib as L
import aos_json
import aos_later
from agentbase import HOOK_ENV, HOOK_TIMEOUT, check_emit, check_event, check_hook_event, log, reply
from agent_state import RoundProcs
from agentsrc import hook_lines, hook_words
from prochook import name_ok


LATE = object()      # gate(until=): "out of time" -- not a hook's verdict ("Time limit before the model call" in aos-spec/agent/compact)


class HookMixin:
    """hooks, emit and "agent hook ...": a mixin of agent.Agent."""

    # ----- hooks -----
    def _hooks(self, event, blockable):
        with self.cv:
            return [(n, dict(h)) for n, h in self.hooks.get(event, {}).items() if h['blockable'] == blockable]

    def hook_env(self, event):
        return dict(os.environ, **{HOOK_ENV: event})

    def fire(self, event, data):
        self.fire_raw(event, json.dumps({'event': event, 'agent': self.proc, **data}, ensure_ascii=False).encode())

    def fire_raw(self, event, ev):
        """Notify: queue the hooks in the agent's one line (event order; on one event, the hook ls order); not waited for."""
        hs = self._hooks(event, False)
        if not hs:
            return
        with self.cv:
            if self.hook_quit:
                return
            for n, h in hs:
                self.hookq.append((event, n, h, ev))
            if self.hook_worker is None:
                self.hook_worker = threading.Thread(target=self.hook_loop, daemon=True)
                self.hook_worker.start()
            self.cv.notify_all()

    def hook_loop(self):
        """One notify hook at a time; each has its timeout (60 s or -t): when it runs out it is killed, the next goes."""
        while True:
            with self.cv:
                while not self.hookq and not self.hook_quit:
                    self.hook_busy = False
                    self.cv.notify_all()
                    self.cv.wait()
                if self.hook_quit:
                    self.hook_busy = False
                    self.cv.notify_all()
                    return
                event, n, h, ev = self.hookq.popleft()
                self.hook_busy = True
            self.call_hook(event, n, h, ev)

    def call_hook(self, event, n, h, ev, rnd=False):
        """Run one hook -> (exit code, stdout), or None when it could not be started at all ("A hook cannot be called" in aos-spec/proc/hook: the target is
        not there, cannot be executed, or nobody answers its socket): then the agent logs one English warning line and
        lets it through, blockable or not. rnd: called by the round thread (a blocking hook of its round): the process is told as "hook N"
        (RoundProcs)."""
        ns = {}
        try:      # "Words with $" in aos-spec/base/req: replaced now from our own env (not AOS_HOOK_EVENT, added for it)
            words = aos_later.replace(hook_words(h))
        except aos_later.CannotCall as e:
            ns['why'] = str(e)
        else:
            cancel, done = threading.Event(), threading.Event()
            if h['blockable']:      # a stop does not wait for a gate: its process group ends (SIGKILL, run_capture's cancel); a notify hook runs out (wait_hooks)
                threading.Thread(target=self.hook_watch, args=(cancel, done), daemon=True).start()
            try:
                if rnd:
                    self.set_phase(f'hook {event}', h['timeout'])
                rc, out = L.run_capture(words[0], words[1:], ev, timeout=h['timeout'], cancel=cancel, env=self.hook_env(event),
                                         procs=RoundProcs(self, 'hook ' + n) if rnd else self.children, cwd=self.cwd, nostart=ns)
            finally:
                done.set()
        if 'why' in ns:
            log(f'{event} hook {n} could not be started ({ns["why"]}); let it through')
            return None
        return rc, out

    def hook_watch(self, cancel, done):
        """Sets cancel once the agent is stopping (ctl stop, SIGTERM), until done (the hook ended)."""
        with self.cv:
            while not (self.stopping or done.is_set()):
                self.cv.wait(0.2)
        if self.stopping:
            cancel.set()

    def gate(self, event, data, until=None, rnd=False):
        """Queue the notify hooks, then run the blockable ones in order; the first non-0 (or crash, or timeout) blocks
        ("Blocking hooks", "Several blocking hooks on one event" in aos-spec/proc/hook); one that could not be started lets
        it through and the next one runs ("A hook cannot be called"). rnd: the round thread's own gate (RoundProcs).
        until (time.monotonic(); compact's: "Time limit before the model call" in aos-spec/agent/compact): no hook is started once it is
        reached, and each one's limit is cut to what is left; a hook that ran into that cut is not a verdict (not blocked, no word of it as the
        hook's own): gate returns LATE then too.
        Returns (hook name, reason) or None, or LATE."""
        self.fire(event, data)
        ev = json.dumps({'event': event, 'agent': self.proc, **data}, ensure_ascii=False).encode()
        for n, h in self._hooks(event, True):
            cut = False
            if until is not None:
                rem = until - time.monotonic()
                if rem <= 0:
                    return LATE
                if rem < h['timeout']:
                    h, cut = dict(h, timeout=rem), True
            res = self.call_hook(event, n, h, ev, rnd)
            if res is None:
                continue
            rc, out = res
            if cut and rc == 124 and time.monotonic() >= until - 0.1:      # run_capture killed it at the cut limit
                return LATE
            if rc != 0:
                return n, out.strip() or f'blocked by hook {n} (exit {rc})'
        return None

    def gate_tool(self, name, cid, args, rnd=False):
        """before_tool ("A before_tool -b hook can change arguments" in aos-spec/agent/hook-tool). The notify hooks get the event as it is now (the args before any change); then the
        blockable ones in order, each with the args as the ones before it left them ("orig_args" = the first ones, once
        changed). A blockable hook: non-0 / crash / timeout blocks; 0 with an empty stdout lets it through unchanged; 0 with
        {"args": {...}} lets it through with those args; 0 with anything else lets it through unchanged and logs a warning
        (never told to the model). One that could not be started counts as no change ("When before_tool cannot be called").
        rnd: the round thread's own gate (its hook processes are the round's: RoundProcs). -> (blocked (name, reason) or None, args, orig_args or None)."""
        base = {'name': name, 'id': cid, 'args': args}
        self.fire('before_tool', base)
        orig, cur = args, args
        for n, h in self._hooks('before_tool', True):
            d = {'name': name, 'id': cid, 'args': cur}
            if cur is not orig:
                d['orig_args'] = orig
            ev = json.dumps({'event': 'before_tool', 'agent': self.proc, **d}, ensure_ascii=False).encode()
            res = self.call_hook('before_tool', n, h, ev, rnd)
            if res is None:
                continue
            rc, out = res
            if rc != 0:
                return (n, out.strip() or f'blocked by hook {n} (exit {rc})'), cur, None
            if not out.strip():
                continue
            try:
                v = aos_json.loads(out, around=1)      # "args" is one level down
            except ValueError:
                v = None
            if isinstance(v, dict) and list(v) == ['args'] and isinstance(v['args'], dict):
                cur = v['args']
                continue
            log(f'before_tool hook {n} printed something other than {{"args": {{...}}}}; ignored it')
        return None, cur, (orig if cur is not orig else None)

    # ----- emit ("emit" in aos-spec/agent/hook) -----
    def emit(self, event, data):
        bad = check_emit(event)
        if bad:
            return bad
        if self.stopping:
            return 1, 'agent is stopping'
        self.fire_raw(event, data)     # as given: no "agent" added; every hook runs as notify, not waited for
        return 0, ''

    def h_hook(self, argv, out):
        if not argv:
            raise L.UsageError('usage: agent hook ls [-a] | agent hook <event> add|rm|ls ...')
        if argv[0] == 'ls':
            p = L.AP('agent hook ls')
            p.add_argument('-a', '--all', action='store_true')
            p.add_argument('-l', '--long', action='store_true')      # every hook, its time limit too ("hook" in aos-spec/agent)
            a = p.parse_args(argv[1:])
            with self.cv:
                text = hook_lines(self.hooks, a.all, long=a.long)
            out.write(text)      # after the lock: a reader may stall
            return 0
        ev, rest = argv[0], argv[1:]
        bad = check_event(ev)
        if bad:
            return reply(out, 2, bad)
        if not rest:
            raise L.UsageError(f'usage: agent hook {ev} add|rm|ls ...')
        sub, rest = rest[0], rest[1:]
        if sub == 'ls':
            long = rest in (['-l'], ['--long'])
            if rest and not long:
                raise L.UsageError(f'usage: agent hook {ev} ls [-l]')
            with self.cv:
                text = hook_lines(self.hooks, event=ev, long=long)
            out.write(text)
            return 0
        if sub == 'add':      # add [-b] [-t S] [--name N] [--] <target> [argv...] ("Registered by a request" in aos-spec/base/req)
            p = L.AP(f'agent hook {ev} add', usage=f'agent hook {ev} add [-b] [-t S] [--name N] [--] <target> [argv...]')
            p.add_argument('-b', '--blockable', action='store_true')
            p.add_argument('-t', '--timeout', type=float, default=HOOK_TIMEOUT)
            p.add_argument('--name')
            a, words = L.parse_later(p, rest)
            if not 0 < a.timeout < math.inf:      # nan is refused too
                raise L.UsageError(f'agent hook {ev} add: -t must be a number of seconds above 0')
            reserved = check_hook_event(ev)
            if reserved:      # with or without -b
                return reply(out, 1, reserved)
            if a.blockable and not ev.startswith('before_'):
                return reply(out, 1, f'only before_ events can take a blockable hook, not "{ev}"')
            words, bad = L.later_words(f'agent hook {ev} add', words,
                                       'the agent calls roots, which are unix paths (give an absolute one)')
            if bad:
                return reply(out, *bad)
            try:      # checked with it replaced now; kept unreplaced (later-detail.md)
                path = aos_later.replace(words[:1])[0]
            except aos_later.CannotCall as e:
                return reply(out, 1, f'cannot call {words[0]}: {e}')
            if not L.runnable(path):
                return reply(out, 1, f'cannot call {path}')
            name = a.name or os.path.basename(path)
            if not name_ok(name):
                return reply(out, 2, f'bad hook name "{name}" (give --name)')
            with self.cv:
                hs = self.hooks.setdefault(ev, {})
                if name in hs:
                    return reply(out, 1, f'hook "{name}" is already on {ev} (use --name)')
                hs[name] = {'target': words[0], **({'argv': words[1:]} if words[1:] else {}), 'blockable': a.blockable,
                            'timeout': a.timeout}
            out.write(name + '\n')
            return 0
        if sub == 'rm':
            if rest[:1] == ['--']:      # "To pass help as an argument instead, put it on stdin or after --" in aos-spec/base/call-help
                rest = rest[1:]
            if len(rest) != 1:
                raise L.UsageError(f'usage: agent hook {ev} rm <name>')
            with self.cv:
                hs = self.hooks.get(ev, {})
                if rest[0] not in hs:
                    return reply(out, 1, f'no hook "{rest[0]}" on {ev}')
                del hs[rest[0]]
                if not hs:
                    self.hooks.pop(ev, None)
            return 0
        raise L.UsageError(f'agent hook {ev}: unknown command "{sub}"')

    def wait_hooks(self, t=5):
        """At the end: let the notify line run out for at most t s, then drop what is left and kill what still runs."""
        end = time.time() + t
        with self.cv:
            while (self.hookq or self.hook_busy) and time.time() < end:
                self.cv.wait(max(min(end - time.time(), 0.2), 0.01))
            self.hook_quit = True
            self.hookq.clear()
            self.cv.notify_all()
        self.kill_children()
