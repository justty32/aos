#!/usr/bin/env python3
# agent-cli-stdin.py X R: agent-cli.sh (f), a request that takes stdin ("agent timer add"): the wait is said, and a caller gone or a stop before the end does nothing.
import os, select, signal, socket, subprocess, sys, time

X, R = sys.argv[1], sys.argv[2]
ADD = ['agent', 'timer', 'add', '--after', '1h']
started = []      # the only processes this may kill


def check(name, ok, detail=''):
    print(name, 'yes' if ok else 'no', flush=True)
    if not ok and detail:
        print(f'{name}: {detail}', file=sys.stderr, flush=True)


def add_argv(name, x=X, head=()):
    return ['aos', 'req', x, *head, *ADD[:3], '--name', name, *ADD[3:], '--', '/bin/true']


class Client:
    """One aos req whose stdin this process holds open: one end of a socketpair, or a pipe."""
    def __init__(self, argv, pipe=False):
        if pipe:
            r, self.w = os.pipe()
        else:
            a, b = socket.socketpair()
            r, self.w = b.detach(), a.detach()
        self.p = subprocess.Popen(argv, stdin=r, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        os.close(r)
        started.append(self.p)
        self.got = {self.p.stdout: b'', self.p.stderr: b''}
        self.open = set(self.got)

    def read(self, secs, until=lambda: False):
        """Take in what it writes until until(), or both its streams are at their end, or secs went by."""
        end = time.monotonic() + secs
        while self.open and not until() and time.monotonic() < end:
            for f in select.select(list(self.open), [], [], max(end - time.monotonic(), 0))[0]:
                b = os.read(f.fileno(), 65536)
                self.got[f] += b
                if not b:
                    self.open.discard(f)

    def out(self):
        return self.got[self.p.stdout].decode('utf-8', 'replace')

    def err(self):
        return self.got[self.p.stderr].decode('utf-8', 'replace')

    def noted(self):
        return any(line.startswith('note: ') and '/dev/null' in line for line in self.err().split('\n')[:-1])

    def wait(self, secs):
        """-> its exit code, None when it is still running after secs."""
        self.read(secs)
        try:
            return self.p.wait(0.5)
        except subprocess.TimeoutExpired:
            return None

    def release(self):
        if self.w is not None:
            os.close(self.w)
            self.w = None

    def kill(self):
        self.p.send_signal(signal.SIGKILL)
        self.p.wait(10)
        self.release()

    def said(self):
        return f'rc={self.p.poll()} out={self.out()!r} err={self.err()!r}'


def run(*argv):
    try:
        r = subprocess.run(['aos', 'req', *argv], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=20)
    except subprocess.TimeoutExpired:
        return None, '', 'timed out'
    return r.returncode, r.stdout, r.stderr


def listed(name):
    """Is the timer there? None when ls did not answer (neither yes nor no)."""
    rc, out, _ = run(X, 'agent', 'timer', 'ls')
    return None if rc != 0 else name in out.split()


def gone_caller(tag, c, before=b''):
    """c is killed before its input ended: the timer is not added."""
    if before:
        os.write(c.w, before)
        c.read(2)
    else:
        c.read(5, c.noted)      # by then the request is surely waiting for its input
    check(f'{tag}-waiting', c.p.poll() is None, c.said())
    c.kill()
    time.sleep(1)
    there = listed(f's-{tag}')
    check(f'{tag}-not-done', there is False, f'in ls: {there}')


def main():
    # held open, then ended properly
    c = Client(add_argv('s-held'))
    c.read(6, c.noted)
    check('held-note', c.noted() and c.out() == '' and c.p.poll() is None, c.said())
    os.write(c.w, b'hello')
    c.release()
    rc = c.wait(20)
    check('held-then-added', rc == 0 and listed('s-held') is True, c.said())

    gone_caller('killed', Client(add_argv('s-killed')))
    gone_caller('killed-pipe', Client(add_argv('s-killed-pipe'), pipe=True), before=b'abc')
    gone_caller('relayed', Client(add_argv('s-relayed', R, ('kernel', 'procs', 'a1'))))

    # words in argv: stdin is not waited for
    c = Client(['aos', 'req', X, 'agent', 'say', 'hello there'])
    rc = c.wait(20)
    check('say-words-returns', rc == 0 and 'note:' not in c.err(), c.said())
    c.release()

    t = time.monotonic()
    rc, out, err = run(*add_argv('s-null')[2:])
    t = time.monotonic() - t
    check('devnull', rc == 0 and t < 3 and 'note:' not in err and listed('s-null') is True, f'rc={rc} {t:.1f}s out={out!r} err={err!r}')

    # the agent stopped while the input is held open (last: it restarts the agent)
    c = Client(add_argv('s-stopped'))
    c.read(5, c.noted)
    kill = run(R, 'kernel', 'kill', 'a1')
    rc = c.wait(15)
    check('stopped-nonzero', kill[0] == 0 and rc not in (0, None), f'kill={kill} {c.said()}')
    check('stopped-said', 'stopping before the whole input came' in c.out(), c.said())      # not only that the timer proc was gone already
    c.release()
    start = run(R, 'kernel', 'start', 'a1')
    there, end = None, time.monotonic() + 30
    while there is None and time.monotonic() < end:
        time.sleep(0.2)
        there = listed('s-stopped') if run(X, 'agent', 'status')[0] == 0 else None
    check('stopped-not-done', there is False, f'start={start} in ls: {there}')

    # the kernel that passes a request on stops while the input is held open: no end of it is made up
    c = Client(add_argv('s-relay-stopped', R, ('kernel', 'procs', 'a1')))
    c.read(5, c.noted)
    down = subprocess.run(['aos-shutdown', R], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    rc = c.wait(15)
    check('relay-stopped-nonzero', down.returncode == 0 and rc not in (0, None), f'shutdown={down} {c.said()}')
    c.release()
    boot = subprocess.run(['aos-boot', R], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    there, end = None, time.monotonic() + 30
    while there is None and time.monotonic() < end:
        time.sleep(0.2)
        there = listed('s-relay-stopped') if run(X, 'agent', 'status')[0] == 0 else None
    check('relay-stopped-not-done', there is False, f'boot={boot} in ls: {there}')


try:
    main()
finally:
    for p in started:
        if p.poll() is None:
            p.kill()
