#!/usr/bin/env python3
# shell_pty.py: drives the bare `aoscall` (the zsh it starts) in a pty from a step script and saves the screen to a file; used by tests/shell.sh
"""usage: shell_pty.py --proto DIR --cwd DIR --home DIR --tmp DIR --out FILE [--env K=V]... [--redirect-stdout FILE] [SCRIPT]
SCRIPT: one step per line.  `exit` sends exit; `T:text` sends text (\\t \\r \\x15 escapes) and waits a fixed 1.2 s; any other
line is a command: it is sent with `; echo @@do''neN` appended and we wait (up to 5 s) for @@doneN on the screen.
Prints `EXIT <rc>` (or `EXIT TIMEOUT`)."""
import argparse, codecs, fcntl, os, pty, select, signal, struct, sys, termios, time

ap = argparse.ArgumentParser()
ap.add_argument('--proto', required=True)
ap.add_argument('--cwd', required=True)
ap.add_argument('--home', required=True)
ap.add_argument('--tmp', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--env', action='append', default=[])
ap.add_argument('--redirect-stdout')
ap.add_argument('script', nargs='?')
a = ap.parse_args()

steps = []
if a.script:
    for ln in open(a.script, encoding='utf-8').read().split('\n'):
        if ln.strip() and not ln.startswith('#'):
            steps.append(ln)

cmd = ['/usr/bin/env', '-i', f'HOME={a.home}', 'PATH=/usr/bin:/bin', 'TERM=xterm', f'TMPDIR={a.tmp}'] + a.env
if a.redirect_stdout:
    cmd += ['/bin/sh', '-c', 'exec "$0" > "$1"', os.path.join(a.proto, 'aoscall'), a.redirect_stdout]
else:
    cmd += [os.path.join(a.proto, 'aoscall')]

pid, fd = pty.fork()
if pid == 0:
    os.chdir(a.cwd)
    os.execv(cmd[0], cmd)
    os._exit(127)

fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', 40, 200, 0, 0))
buf = b''
eof = False
status = None


def pump(t):
    """read what is there for up to t seconds"""
    global buf, eof
    end = time.time() + t
    while not eof:
        left = end - time.time()
        if left <= 0:
            break
        r, _, _ = select.select([fd], [], [], left)
        if r:
            try:
                d = os.read(fd, 65536)
            except OSError:
                d = b''
            if not d:
                eof = True
            else:
                buf += d


def wait_for(s, t):
    global buf
    end = time.time() + t
    b = s.encode()
    while time.time() < end:
        if b in buf:
            return True
        if eof:
            return False
        pump(0.1)
    return b in buf


def send(s):
    os.write(fd, s.encode())


def finish(rc_text):
    with open(a.out, 'wb') as f:
        f.write(buf)
    print('EXIT', rc_text)
    sys.exit(0)


class Timeout(Exception):
    pass


def on_alarm(*_):
    raise Timeout()


signal.signal(signal.SIGALRM, on_alarm)
signal.alarm(40)
try:
    if not a.redirect_stdout:
        wait_for('[aos', 8)
        pump(0.3)
    sent_exit = False
    for i, st in enumerate(steps, 1):
        if st == 'exit':
            send('exit\r')
            sent_exit = True
            break
        if st.startswith('T:'):
            send(codecs.decode(st[2:], 'unicode_escape'))
            pump(1.2)
            continue
        send(f"{st}; echo @@do''ne{i}\r")
        if not wait_for(f'@@done{i}', 5):
            sys.stderr.write(f'shell_pty: step {i} timed out waiting for its marker\n')
    end = time.time() + 8
    while not eof and time.time() < end:
        pump(0.1)
    if not eof:
        raise Timeout()
    _, status = os.waitpid(pid, 0)
    rc = os.waitstatus_to_exitcode(status)
    finish(str(rc))
except Timeout:
    try:
        os.kill(pid, signal.SIGKILL)     # only our own forked pid
        os.waitpid(pid, 0)
    except OSError:
        pass
    finish('TIMEOUT')
