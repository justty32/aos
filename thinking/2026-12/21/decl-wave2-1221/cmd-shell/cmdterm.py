#!/usr/bin/env python3
# cmdterm.py: library of the shell tests of base/cmd: aos on a pseudo terminal, typing into the sub-zsh it starts (import it from cmd-shell-*.py in this folder).
# AOS is the aos executable (argv 1 of the script); TMP is a temp folder made at import and removed by cleanup(); fail() ends the script with exit 1.
import fcntl, os, pty, re, select, shutil, signal, struct, subprocess, sys, tempfile, termios, time

sys.dont_write_bytecode = True
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07]*\x07|\x1b[=>]')
AOS = os.path.abspath(sys.argv[1])  # the aos executable
try:
    _ok = subprocess.run([AOS, '-h'], stdin=subprocess.DEVNULL, capture_output=True).returncode == 0
except OSError:
    _ok = False
if not _ok:
    sys.stderr.write('%s: probe: %s -h failed\n' % (os.path.basename(sys.argv[0]), AOS)); sys.exit(1)
TMP = tempfile.mkdtemp(prefix='cmd-shell-')
KIDS = []
os.makedirs(os.path.join(TMP, 'tmpdir'))


def fail(msg):
    sys.stderr.write('%s: %s\n' % (os.path.basename(sys.argv[0]), msg))
    cleanup(); sys.exit(1)


def cleanup():
    for pid in KIDS:
        try:
            os.kill(pid, signal.SIGKILL); os.waitpid(pid, 0)
        except OSError:
            pass
    shutil.rmtree(TMP, ignore_errors=True)


class Term:
    """aos on a pty (stdin, stdout and stderr are the terminal); run() types one line and reads what it printed up to a marker."""
    def __init__(self, env, cwd, argv=None):
        self.buf = ''
        pid, self.fd = pty.fork()
        if pid == 0:
            os.chdir(cwd)
            os.execve(AOS, argv or [AOS], env)
        KIDS.append(pid); self.pid = pid
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack('HHHH', 50, 500, 0, 0))

    def ready(self, secs=15):
        """Wait for the first prompt (the [aos ...] prefix)."""
        self.read_until(r'\[aos\*? [^\]]*\]', secs)
        return self

    def read_until(self, pat, secs=8):
        end = time.time() + secs; rx = re.compile(pat)
        while time.time() < end:
            m = rx.search(self.buf)
            if m:
                out, self.buf = self.buf[:m.start()], self.buf[m.end():]
                return out, m
            r, _, _ = select.select([self.fd], [], [], 0.2)
            if r:
                try:
                    d = os.read(self.fd, 65536)
                except OSError:
                    break
                if not d:
                    break
                self.buf += ANSI.sub('', d.decode('utf-8', 'replace')).replace('\r\n', '\n').replace('\r', '')
        fail('no %r in %r' % (pat, self.buf[-300:]))

    def run(self, cmd):
        """Type CMD; return (its output, its exit status)."""
        self.fd and os.write(self.fd, ('%s; print -r -- "@@$?@@"\n' % cmd).encode())
        out, m = self.read_until(r'@@(\d+)@@\n')
        return out.split('@@$?@@"\n')[-1], int(m.group(1))

    def leave(self, s, what='aos'):
        """Wait for the next prompt, type S (a line with exit, or Ctrl-D), return the exit status of aos."""
        self.read_until(r'\[aos\*? [^\]]*\]', 8); time.sleep(0.3)
        self.send(s)
        return self.finish(what=what)

    def send(self, s):
        os.write(self.fd, s.encode())

    def finish(self, secs=8, what='aos'):
        """The exit status of aos itself (waits for the end)."""
        end = time.time() + secs
        while time.time() < end:
            p, st = os.waitpid(self.pid, os.WNOHANG)
            if p:
                KIDS.remove(self.pid)
                return os.waitstatus_to_exitcode(st)
            try:
                if select.select([self.fd], [], [], 0.1)[0]:
                    self.buf += os.read(self.fd, 65536).decode('utf-8', 'replace')
            except OSError:
                time.sleep(0.1)
        fail('%s did not end (buffer %r)' % (what, self.buf[-200:]))


def put(path, text, mode=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        f.write(text)
    if mode:
        os.chmod(path, mode)


def _term(*a):
    cleanup(); os._exit(1)


signal.signal(signal.SIGTERM, _term)


def check(cond, what):
    if not cond:
        fail(what)


def sh(path, body):
    put(path, '#!/bin/sh\n' + body + '\n', 0o755)


def env_of(home, **kw):
    e = {'HOME': home, 'PATH': os.environ['PATH'], 'TERM': 'dumb', 'TMPDIR': os.path.join(TMP, 'tmpdir'), 'LANG': 'C'}
    e.update(kw)
    return {k: v for k, v in e.items() if v is not None}
