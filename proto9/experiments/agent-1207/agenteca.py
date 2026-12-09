# agenteca.py: the eca's screen (eca rules 1-4, 6): "X eca open [-a] | close | watch | peek <command>" for an agent whose llm is eca-llm (its CLI in a tmux session on the same conversation as the llm path, ecalib.py); a mixin of agent.Agent.
import hashlib
import os
import shlex
import signal
import subprocess
import time

import aoslib as L
import ecalib as E
from agentbase import log, reply

PEEKABLE = ('status', 'usage')
# what the screen's CLI gets from this agent's env, not from the tmux server's (ours; hole 170)
SCREEN_ENV = ('AOS_HOME', 'PATH', 'CLAUDE_CONFIG_DIR', 'CODEX_HOME')
USAGE = 'usage: eca open [-a] | close | watch | peek <command>   (peek: ' + ', '.join(PEEKABLE) + ')'


def tmux(*argv):
    try:
        p = subprocess.run(['tmux'] + list(argv), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, timeout=20)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 127, str(e)
    return p.returncode, p.stdout.decode('utf-8', 'replace')


def alive(pid):
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    try:
        with open(f'/proc/{pid}/stat') as fh:
            return fh.read().rsplit(')', 1)[1].split()[0] != 'Z'
    except OSError:
        return False


def end_cli(pids, grace=5.0):
    """The CLI in the pane gets SIGHUP from tmux but may take seconds to end (Claude Code does): wait up to grace s, then
    SIGTERM, then SIGKILL, so close returns with the CLI (and the aos-mcp it started) gone (ours)."""
    for sig, wait in ((None, grace), (signal.SIGTERM, 3.0), (signal.SIGKILL, 2.0)):
        left = [p for p in pids if alive(p)]
        if not left:
            return
        for p in left:
            if sig is not None:
                try:
                    os.kill(p, sig)
                except OSError:
                    pass
        end = time.time() + wait
        while time.time() < end and any(alive(p) for p in left):
            time.sleep(0.1)


class EcaMixin:
    """eca 0.2.0 rules 1-4 and 6 (the screen); rule 5 (the llm) is ./eca-llm. An agent is an eca when its llm is
    eca-llm (ours: no separate mark in the source)."""

    def eca_cli(self):
        with self.cv:
            return E.split_llm(list(self.llm))

    def screen_name(self):
        # ours: one tmux session per agent root, a name tmux takes (no dots or colons)
        return 'aos-eca-' + hashlib.sha1(self.root().encode()).hexdigest()[:10]

    def screen_up(self):
        return tmux('has-session', '-t', '=' + self.screen_name())[0] == 0

    def h_eca(self, argv, stdin, out):
        cli = self.eca_cli()
        if cli is None:
            return reply(out, 2, 'this agent is no eca: its llm is not eca-llm (agent llm set <eca-llm> claude|codex|pi '
                                 '[flags])')
        if not self.proc:
            return reply(out, 2, 'eca: a one-shot agent has no screen')
        if not argv:
            raise L.UsageError(USAGE)
        sub, rest = argv[0], argv[1:]
        if sub == 'open':
            if rest in (['-a'], ['--attach']):     # eca rule 1: only when it runs itself; this came over a socket
                return reply(out, 2, f'open -a attaches only when you run it yourself; open it, then run '
                                     f'"tmux attach -t {self.screen_name()}"')
            if rest:
                raise L.UsageError(USAGE)
            return self.eca_open(cli, out)
        if sub == 'close' and not rest:
            return self.eca_close(out)
        if sub == 'watch' and not rest:
            return self.eca_watch(out)
        if sub == 'peek' and len(rest) == 1:
            return self.eca_peek(cli, rest[0], out)
        raise L.UsageError(USAGE)

    def eca_open(self, cli, out):
        """eca rule 1: open the screen (not again when it is open); the last line is its name."""
        name = self.screen_name()
        if self.screen_up():
            out.write(name + '\n')
            return 0
        kind, flags = cli
        if not E.found('tmux'):
            return reply(out, 1, 'eca open: tmux is not on PATH')
        if not E.found(kind):
            return reply(out, 1, f'eca open: {kind} is not on PATH')
        with self.cv:
            system = self.system
        sid = E.read_session(self.proc, kind)
        argv, keep = E.screen_argv(kind, flags, self.proc, sid, system)
        if keep:
            E.write_session(self.proc, kind, keep)     # eca rule 6: the llm path goes on with this conversation
        # the pane's env is the tmux server's, not ours (a server someone else started keeps its own): the names that
        # pick the CLI's account and the aos tree go over as ours, set or unset (step 6, hole 170)
        envs, unset = [], []
        for v in SCREEN_ENV:
            if v in os.environ:
                envs += ['-e', f'{v}={os.environ[v]}']
            else:
                unset += ['-u', v]
        cmd = ' '.join(shlex.quote(a) for a in (['env'] + unset if unset else []) + argv)
        rc, msg = tmux('new-session', '-d', '-s', name, '-x', '200', '-y', '50', '-c', self.cwd or self.proc,
                       '-e', f'{E.SELF_ENV}={self.proc}', *envs, cmd)
        if rc != 0:
            return reply(out, 1, f'eca open: tmux new-session exited {rc}: {msg.strip()[:300]}')
        log(f'eca: screen open: {name} ({kind})')
        out.write(f'{name}\n')
        return 0

    def eca_close(self, out):
        """eca rule 2: close the screen, the conversation kept; refused while it answers."""
        if not self.screen_up():
            out.write('no screen open\n')
            return 0
        with self.cv:
            busy = self.state == 'busy'
        if busy:
            return reply(out, 1, 'eca close: it is answering (agent status: busy); close it after this round')
        rc, pids = tmux('list-panes', '-s', '-t', '=' + self.screen_name(), '-F', '#{pane_pid}')
        pids = [int(x) for x in pids.split() if x.isdigit()] if rc == 0 else []
        rc, msg = tmux('kill-session', '-t', '=' + self.screen_name())
        if rc != 0:
            return reply(out, 1, f'eca close: tmux kill-session exited {rc}: {msg.strip()[:300]}')
        end_cli(pids)
        log(f'eca: screen closed: {self.screen_name()}')
        return 0

    def eca_watch(self, out):
        """eca rule 3: follow what it does, until this round is answered (ours: the history lines added, one a line
        "<role>: <first line>"; no round running: one line saying so). Leaving does not touch it."""
        with self.cv:
            n0, busy = len(self.history), self.state == 'busy'
        if not busy:
            out.write(f'no round running (agent status: {self.state})\n')
            return 0
        n = n0
        while True:
            with self.cv:
                new, n, busy = self.history[n:], len(self.history), self.state == 'busy'
            for h in new:
                out.write(f'{h.get("role", "?")}: {L.one_line(str(h.get("text", "")), 300)}\n')
            out.flush()
            if not busy:
                return 0
            time.sleep(0.2)

    def eca_peek(self, cli, what, out):
        """eca rule 4: answered at once, not queued, not in the conversation; only status and usage."""
        w = what.lstrip('/')
        if w not in PEEKABLE:
            return reply(out, 2, f'cannot peek /{w}: it needs the live conversation or changes it; use "X agent say /{w}" '
                                 f'instead (it waits its turn). Can peek: {", ".join(PEEKABLE)}')
        kind, flags = cli
        if w == 'status':
            with self.cv:
                st = self.state
            sid = E.read_session(self.proc, kind)
            scr = (f'open (tmux attach -t {self.screen_name()})' if self.screen_up() else 'closed')
            out.write(f'agent: {st}\ncli: {" ".join([kind] + flags)}\nsession: {sid or "none yet"}\nscreen: {scr}\n')
            return 0
        return self.h_agent(['tokens'], b'', out)       # usage: what agent tokens says (agent rule 40)
