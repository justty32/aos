# ecakslotfile.py: eca-run's slot file X/eca/slot (X = AOS_AGENT_SELF) -- one JSON line saying whether it waits or holds.
# "X/eca/slot" in aos-spec/agent/eca/kernel/impl/run; the agent side reads it ("peek status"). Format, fixed:
# {"state": "waiting"|"held", "number": <n or null>, "key": <the slot's key or null>, "since": <unix seconds this state began>,
#  "cli", "how", "kernel": K, "pid": eca-run's pid, "start": its start time as aos_kill records one (so a file left by a
#  dead eca-run is told)}. The key lets "adopt" take the slot over: the file is mode 0600, never printed.
# Written through a temp file and a rename; removed when eca-run ends (only while it is still its own). No X: no file.
import json, os, time

from aos_kill import proc_id
from aos_log import append_log
from ecakbase import iso

WAIT_NOTE = 10         # ours: waiting longer than this many seconds is said once in X's log


def write_private(path, text):
    """aos_file.write_file, but mode 0600 from the moment the file exists: the temp file is made so (a new one, never one
    left there), then renamed over path. -> None; raises OSError."""
    tmp = os.path.join(os.path.dirname(path), f'.{os.path.basename(path)}.{os.getpid()}.tmp')
    try:
        os.unlink(tmp)
    except FileNotFoundError:
        pass
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as fh:
            os.fchmod(fd, 0o600)      # whatever the umask took away
            fh.write(text)
        os.replace(tmp, path)
    except OSError:
        os.unlink(tmp)
        raise


class SlotFile:
    def __init__(self, cli, how, K):
        x = os.environ.get('AOS_AGENT_SELF', '')
        self.x = x if x.startswith('/') and os.path.isdir(x) else None
        self.path = os.path.join(self.x, 'eca', 'slot') if self.x else None
        self.base = {'cli': cli, 'how': how, 'kernel': K, 'pid': os.getpid(), 'start': (proc_id(os.getpid()) or (0, None))[1]}
        self.noted = False

    def write(self, state, number, since=None, key=None):
        if self.path is None:
            return
        d = dict({'state': state, 'number': number, 'key': key, 'since': round(since or time.time(), 3)}, **self.base)
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            write_private(self.path, json.dumps(d) + '\n')
        except OSError:
            pass      # the slot is K's business; the file only tells the agent

    def remove(self):
        if self.path is None:
            return
        try:
            with open(self.path) as fh:
                d = json.loads(fh.read())
            if d.get('pid') == self.base['pid'] and d.get('start') == self.base['start']:
                os.unlink(self.path)
        except (OSError, ValueError, AttributeError):
            pass

    def note_wait(self, t0):
        """Once, when it has waited WAIT_NOTE s: one line in X's log (only when X keeps one)."""
        if self.x and not self.noted and time.time() - t0 >= WAIT_NOTE:
            self.noted = True
            append_log(self.x, f'{iso(time.time())} eca-run: waiting for an eca slot ({self.base["cli"]}, '
                               f'{self.base["how"]}) at {self.base["kernel"]}\n')
