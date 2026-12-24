# agentecatty.py: "X eca tty", the agent's side of a relayed "eca open -a": a tmux client of its own on a pty, only bytes crossing the request; a mixin of agent.Agent.
import fcntl
import os
import re
import select
import signal
import struct
import termios
import time

import ecascreen as S
import ecatty
from agentbase import reply

USAGE_TTY = 'usage: eca tty [<rows> <cols> <TERM> [<key>]]'
TYPED_MAX = 1 << 20      # typed bytes waiting for the tmux client: over this the caller is not read


def _set_size(fd, rows, cols):
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', min(max(rows, 1), 9999), min(max(cols, 1), 9999), 0, 0))


def _wait(fd, events, seconds):
    p = select.poll()
    p.register(fd, events)
    return p.poll(seconds * 1000)


def _pty_read(master):
    """-> bytes, b'' when nothing is there now, None when the pty is over."""
    try:
        return os.read(master, 65536) or None
    except BlockingIOError:
        return b''
    except OSError:      # EIO: no one holds the other end any more
        return None


def _drain(client, master, conn, shown, out):
    """The client is ending: for at most 1 s pass on what it (and tmux, putting its terminal back) still writes."""
    end = time.monotonic() + 1
    while time.monotonic() < end:
        if shown and not out.done:
            if _wait(conn, select.POLLOUT, 0.05):
                out.write(shown)
                shown = b''
            continue
        ended = client.poll() is not None      # looked at before the read: nothing written before its end is missed
        shown = _pty_read(master)
        if shown is None or (not shown and ended):
            return
        if not shown:
            _wait(master, select.POLLIN, 0.05)


def _type_rest(master, typed):
    """The caller ended its input: what it typed before that still goes to tmux, for at most 1 s, and tmux gets a moment to take it."""
    end = time.monotonic() + 1
    while typed and time.monotonic() < end:
        if _wait(master, select.POLLOUT, 0.05):
            try:
                del typed[:os.write(master, typed[:4096])]
            except BlockingIOError:
                time.sleep(0.01)
            except OSError:
                return
    time.sleep(0.15)


def _pump(client, master, stdin, first, out):
    """The one loop: records from the caller to the pty, the pty's bytes to the caller; -> the request's exit code. Nothing here blocks: the caller is written
    to only when the connection takes more, so its leaving (or the agent stopping) is seen even when it reads nothing."""
    conn = stdin.fileno()
    records, typed, shown, data, pty_on = ecatty.Records(), bytearray(), b'', first, True
    while True:
        try:
            for kind, b in records.feed(data):
                if kind == b'd':
                    typed += b
                else:
                    _set_size(master, *struct.unpack('>HH', b))
                    client.send_signal(signal.SIGWINCH)      # the pty is not its controlling terminal: nothing else tells it
        except ValueError:
            return 2
        data = b''
        if client.poll() is not None:
            _drain(client, master, conn, shown, out)
            return client.returncode if client.returncode >= 0 else 128 - client.returncode
        reading = len(typed) <= TYPED_MAX
        p = select.poll()
        p.register(conn, (select.POLLIN if reading else 0) | (select.POLLOUT if shown else 0))      # a hang-up is told either way
        want = (0 if shown else select.POLLIN) | (select.POLLOUT if typed else 0)
        if pty_on and want:
            p.register(master, want)
        ev = dict(p.poll(100))
        e = ev.get(conn, 0)
        if shown and e & select.POLLOUT:
            out.write(shown)
            shown = b''
        if out.done:
            break
        if reading and e & (select.POLLIN | select.POLLHUP | select.POLLERR):
            try:
                data = stdin.read1(65536)
            except OSError:
                data = b''
            if not data:
                _type_rest(master, typed)
                break
        elif e & (select.POLLHUP | select.POLLERR):
            break
        e = ev.get(master, 0)
        if e & select.POLLOUT and typed:
            try:
                del typed[:os.write(master, typed[:4096])]
            except BlockingIOError:
                pass
            except OSError:
                pty_on = False
                typed.clear()
        if e and not shown and pty_on:
            b = _pty_read(master)
            pty_on, shown = b is not None, b or b''
    client.terminate()      # the caller's input ended, or the caller is gone
    _drain(client, master, conn, shown, out)
    return 0


class TtyMixin:
    """eca tty: a request that lasts as long as the person looks."""

    def eca_tty(self, words, stdin, out):
        """words: what follows "tty". None: exit 0, nothing done (this agent relays its screen). <rows> <cols> <TERM> [<key>]: stdout is the line "relay" and then
        the terminal's bytes; stdin is ecatty records until it ends ("open -a" in aos-spec/agent/eca). key: the screen's prefix (default C-])."""
        if not words:
            return 0
        key = ecatty.leave_key(words[3]) if len(words) == 4 else ecatty.LEAVE_KEY
        if len(words) not in (3, 4) or not key or not all(re.fullmatch(r'[1-9][0-9]{0,3}', w) for w in words[:2]) or not re.fullmatch(r'[A-Za-z0-9._+-]{1,64}', words[2]):
            return reply(out, 2, USAGE_TTY)
        if not self.screen_up():
            return reply(out, 1, 'eca tty: no screen is open ("eca open" opens one); nothing done')
        try:
            stdin.fileno()
        except (AttributeError, OSError, ValueError):
            return reply(out, 2, 'eca tty: a terminal is relayed only over a sock, not over .in/.out; nothing done')
        try:
            first = stdin.read1(65536)      # before anything is started: a caller that says nothing leaves no tmux client waiting
        except OSError:
            first = b''
        if not first:
            return 0
        master, slave = os.openpty()
        client = None
        try:
            try:
                _set_size(master, int(words[0]), int(words[1]))
                client = S.attach_on(self.root(), slave, words[2], key)
            except OSError as e:
                return reply(out, 1, f'eca tty: cannot run tmux: {e}')
            finally:
                os.close(slave)
            os.set_blocking(master, False)
            out.write('relay\n')
            rc = _pump(client, master, stdin, first, out)
            return 1 if rc == 0 and self.stopping else rc      # tmux says 0 when its server is closed by the agent stopping: no detach
        finally:
            if client is not None:
                if client.poll() is None:
                    client.kill()
                client.wait()
            os.close(master)
