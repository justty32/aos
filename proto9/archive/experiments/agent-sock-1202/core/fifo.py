"""The write-only named pipes NAME.in (one for every tool with pipe=True commands). The agent holds each open O_RDWR,
so writers never block while it runs and a writer closing never gives the agent an EOF. Every line goes to
core/dispatch.py's pipe_line."""
import asyncio
import os
import stat

from core.call import MAX_LINE
from core.errors import SetupError
from core.text import log

FIFO_FLUSH_S = 1.0                        # a pipe line without "\n" is taken as a whole line after this quiet time
FIFO_MODE = 0o200


def make_fifos(agent):
    from core.dispatch import pipe_line
    return [FifoIn(agent, top + ".in", (lambda t: lambda text: pipe_line(agent, t, text))(top))
            for top in agent.reg.pipes()]


class FifoIn:
    """A named pipe in the agent's directory that callers write lines into. The agent holds it open O_RDWR,
    so writers never block while it runs and a writer closing never gives the agent an EOF."""

    def __init__(self, agent, name, on_line):
        self.agent, self.name, self.on_line = agent, name, on_line
        self.fd = self.ino = self.flush_handle = None
        self.buf, self.skipping = bytearray(), False
        self.lines = 0
        self.reading = False

    def check(self):
        """Setup-time check: absent, or a named pipe (left by a crashed agent; reused, so blocked writers get through)."""
        try:
            st = os.stat(self.name, dir_fd=self.agent.dir_fd, follow_symlinks=False)
        except FileNotFoundError:
            return
        if not stat.S_ISFIFO(st.st_mode):
            raise SetupError("%s exists and is not a named pipe; not touching it. Move it away and start again."
                             % os.path.join(self.agent.dir, self.name))

    def open(self):
        dfd = self.agent.dir_fd
        try:
            os.mkfifo(self.name, 0o600, dir_fd=dfd)
        except FileExistsError:
            os.chmod(self.name, 0o600, dir_fd=dfd, follow_symlinks=True)   # checked above: a FIFO, not a link
            log("reusing named pipe %s left by an earlier run" % self.name)
        fd = os.open(self.name, os.O_RDWR | os.O_NONBLOCK | os.O_CLOEXEC | os.O_NOFOLLOW, dir_fd=dfd)
        st = os.fstat(fd)
        if not stat.S_ISFIFO(st.st_mode) or st.st_uid != os.getuid():
            os.close(fd)
            raise SetupError("%s is not a named pipe owned by this user; not using it" % self.name)
        os.fchmod(fd, FIFO_MODE)             # callers see write-only; the agent already holds it open
        self.fd, self.ino = fd, st.st_ino

    def start(self, loop):
        loop.add_reader(self.fd, self._readable)
        self.reading = True

    def _readable(self):
        try:
            data = os.read(self.fd, 65536)
        except (BlockingIOError, InterruptedError):
            return
        except OSError as e:
            self.agent.pipes.problem(self.name, "read failed: %s" % e)
            return
        if not data:
            return
        self.buf += data
        while True:
            i = self.buf.find(b"\n")
            if i < 0:
                break
            line = bytes(self.buf[:i])
            del self.buf[:i + 1]
            if self.skipping:                # the tail of an over-long line
                self.skipping = False
                continue
            if len(line) > MAX_LINE:
                self.agent.pipes.problem(self.name, "a line longer than %d bytes was dropped" % MAX_LINE)
                continue
            self._line(line)
        if self.skipping:                    # still inside an over-long line: nothing to keep
            self.buf.clear()
        elif len(self.buf) > MAX_LINE:
            self.buf.clear()
            self.skipping = True
            self.agent.pipes.problem(self.name, "a line longer than %d bytes was dropped" % MAX_LINE)
        if self.flush_handle:
            self.flush_handle.cancel()
            self.flush_handle = None
        if self.buf or self.skipping:        # e.g. printf 'x' > say.in: no newline ever comes
            self.flush_handle = asyncio.get_running_loop().call_later(FIFO_FLUSH_S, self._flush)

    def _flush(self):
        """Quiet for FIFO_FLUSH_S with a partial line: the partial line is a whole line; an over-long one has ended."""
        self.flush_handle = None
        line, skipping = bytes(self.buf), self.skipping
        self.buf.clear()
        self.skipping = False
        if line and not skipping:
            self._line(line)

    def _line(self, raw):
        text = raw.decode("utf-8", "replace").strip()
        if text:
            self.lines += 1
            self.on_line(text)

    def close(self, loop=None):
        """Stop reading and remove the pipe (only the inode we made or adopted)."""
        if self.flush_handle:
            self.flush_handle.cancel()
            self.flush_handle = None
        if self.fd is None:
            return
        if self.reading and loop is not None:
            try:
                loop.remove_reader(self.fd)
            except Exception:
                pass
        try:
            if os.stat(self.name, dir_fd=self.agent.dir_fd, follow_symlinks=False).st_ino == self.ino:
                os.unlink(self.name, dir_fd=self.agent.dir_fd)
        except OSError as e:
            if not isinstance(e, FileNotFoundError):
                log("could not remove %s: %s" % (self.name, e))
        try:
            os.close(self.fd)
        except OSError:
            pass
        self.fd = None
