# ecakslotfile.py: eca-run's slot file X/eca/slot (X = AOS_AGENT_SELF) -- one JSON line saying whether it waits or holds.
# "X/eca/slot" in aos-spec/agent/eca/kernel/impl/run; the agent side reads it ("peek status"). Format, fixed:
# {"state": "waiting"|"held", "number": <n or null>, "since": <unix seconds this state began>, "cli", "how", "kernel": K,
#  "pid": eca-run's pid, "start": its start time as aoskill records one (so a file left by a dead eca-run is told)}.
# Written through a temp file and a rename; removed when eca-run ends (only while it is still its own). No X: no file.
import json, os, time

from aoskill import proc_id
from aoslog import append_log
from ecakbase import iso

WAIT_NOTE = 10         # ours: waiting longer than this many seconds is said once in X's log


class SlotFile:
    def __init__(self, cli, how, K):
        x = os.environ.get('AOS_AGENT_SELF', '')
        self.x = x if x.startswith('/') and os.path.isdir(x) else None
        self.path = os.path.join(self.x, 'eca', 'slot') if self.x else None
        self.base = {'cli': cli, 'how': how, 'kernel': K, 'pid': os.getpid(), 'start': (proc_id(os.getpid()) or (0, None))[1]}
        self.noted = False

    def write(self, state, number, since=None):
        if self.path is None:
            return
        d = dict({'state': state, 'number': number, 'since': round(since or time.time(), 3)}, **self.base)
        tmp = f'{self.path}.{os.getpid()}.tmp'
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(tmp, 'w') as fh:
                fh.write(json.dumps(d) + '\n')
            os.replace(tmp, self.path)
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
