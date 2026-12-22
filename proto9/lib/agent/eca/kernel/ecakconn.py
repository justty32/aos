# ecakconn.py: eca-run's one connection to the eca kernel K -- send take or adopt, read until the slot line or the end, keep it open.
# The request's wire ("Exit codes and frames" in aos-spec/base/req: o, e frames, the closing frame x N) read as it
# comes; the request never ends while the slot is held, so this is not aos_req.capture. K at K/.sock, the domain's words
# after "eca-kernel" (as "aos req K eca-kernel take ...").
import socket

import aos_req
from aos_sock import NotOk, connect
from aos_wire import Unframe, argv_line
from ecakbase import DOMAIN, SLOT_RE


class Unreachable(Exception):
    """K takes no requests now (no K/.sock, cannot connect, or it closed before its closing frame): try again later."""


class Conn:
    """One take or adopt. ask() -> ('slot', number, key) | ('end', exit code, K's first line); Unreachable when K is
    not there or the reply broke off. Then send() the scope line, gone() blocks until K closes it."""

    def __init__(self, K):
        self.K, self.c, self.out, self.rc = K, None, b'', None
        self.u = Unframe(self._o, lambda b: None)      # K's e frames (none expected) are not eca-run's to show

    def _o(self, b):
        self.out += b

    def ask(self, argv):
        t = aos_req.find(self.K)
        if t is None or t[0] != 'sock':
            raise Unreachable(f'{self.K} takes no requests now (no .sock there)')
        try:
            self.c = connect(t[1])
            self.c.sendall(argv_line([DOMAIN] + argv))
        except (OSError, NotOk) as e:
            self.close()
            raise Unreachable(f'cannot reach {self.K} ({e})')
        while True:
            line = self.out.split(b'\n', 1)[0].decode('utf-8', 'replace')
            if b'\n' in self.out and self.rc is None and SLOT_RE.match(line):
                m = SLOT_RE.match(line)
                return 'slot', int(m.group(1)), m.group(2)
            if self.rc is not None:
                return 'end', self.rc, line.strip() or f'{self.K} answered {self.rc}'
            if not self.read():
                self.close()
                raise Unreachable(f'{self.K} closed the connection before answering')

    def read(self):
        """One piece of the reply; False when the connection ended (closed, or broken off before the closing frame)."""
        try:
            b = self.c.recv(65536)
        except OSError:
            b = b''
        if not b:
            return self.rc is not None
        self.u.feed(b)
        self.rc = self.u.end()[0]
        return True

    def send(self, text):
        try:
            self.c.sendall(text.encode())
        except OSError:
            pass      # K is gone: gone() sees it

    def gone(self):
        """Block until K ends the request or the connection breaks (K stopped or died: None or 1; adopted away: 0)."""
        while self.rc is None and self.read():
            pass
        self.close()
        return self.rc

    def close(self):
        if self.c is not None:
            try:
                self.c.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            self.c.close()
            self.c = None
