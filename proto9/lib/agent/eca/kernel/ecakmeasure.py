# ecakmeasure.py: measuring the slots -- each one's cgroup (the scope eca-run made) read for memory and cpu, orphans watched.
# "Measuring" in aos-spec/agent/eca/kernel/impl: memory.current, memory.peak, cpu.stat usage_usec, cgroup.procs, every
# READ_EVERY s (and when the scope line comes, and when the slot ends); K only reads, never writes there nor signals.
# A mixin of ecakpart.EcaPart (self.cv, self.q, self.log, self.dispatch, self.finish).
import os, time

from ecakbase import READ_EVERY

CGROUP = '/sys/fs/cgroup'       # where cgroup v2 is mounted (systemd's place); a scope line must lead below it


def scope_dir(path):
    """The cgroup folder a "scope <path>" line names, or None: absolute, below /sys/fs/cgroup, no "..", a folder."""
    p = os.path.normpath(path)
    if not path.startswith(CGROUP + '/') or p != path.rstrip('/') or '/../' in path + '/' or not os.path.isdir(p):
        return None
    return p


def _int(path, name):
    try:
        with open(os.path.join(path, name)) as fh:
            return int(fh.read().split()[0])
    except (OSError, ValueError, IndexError):
        return None


def _usage(path):
    try:
        with open(os.path.join(path, 'cpu.stat')) as fh:
            for line in fh:
                k, _, v = line.partition(' ')
                if k == 'usage_usec':
                    return int(v)
    except (OSError, ValueError):
        pass
    return None


def read(path):
    """-> {"mem", "peak", "usage"} (bytes, bytes, microseconds of cpu) of the cgroup, or None when it is gone."""
    mem = _int(path, 'memory.current')
    if mem is None:
        return None
    return {'mem': mem, 'peak': _int(path, 'memory.peak'), 'usage': _usage(path)}


def populated(path):
    """Does the cgroup still hold a process (the CLI, or what it left running)? False when it is gone."""
    try:
        with open(os.path.join(path, 'cgroup.procs')) as fh:
            return bool(fh.read().strip())
    except OSError:
        return False


class MeasureMixin:
    """The readings of the slots (a mixin of ecakpart.EcaPart)."""
    last_read = 0.0

    def apply(self, e, r, now):
        """(under self.cv) One reading r of e's scope: memory now, its peak (the scope's, whole life), the slot's cpu
        and cores since the last one. The scope's cpu is of its whole life; a slot of take --again (base None) counts
        from its first reading, so that the ledger lines of one CLI add up to at most what it used."""
        e['mem'] = r['mem']
        e['peak'] = max(x for x in (e['peak'], r['peak'], r['mem']) if x is not None)
        if r['usage'] is not None:
            if e['base'] is None:
                e['base'] = r['usage']
            if e['prev'] is not None and now > e['prev'][1]:
                e['cpu'] = max(0, r['usage'] - e['prev'][0]) / 1e6 / (now - e['prev'][1])
            e['usage'], e['prev'] = max(0, r['usage'] - e['base']), (r['usage'], now)

    def set_scope(self, e, owner, path):
        """A "scope <path>" line on the connection holding e: from now on e is measured there (a first reading now)."""
        d = scope_dir(path)
        if d is None:
            self.log(f'slot {e["n"]}: scope line names no cgroup folder below {CGROUP}; it stays unmeasured')
            return
        r = read(d)
        with self.cv:
            if e['owner'] is not owner:
                return
            e['scope'], e['measured'] = d, True
            if r is not None:
                self.apply(e, r, time.time())

    def read_last(self, e):
        """Once more before e ends, while its scope may still be there (outside self.cv)."""
        r = read(e['scope']) if e['scope'] else None
        if r is not None:
            with self.cv:
                self.apply(e, r, time.time())

    def measure_tick(self, now):
        """From the tick: the orphans whose scope is empty end; every READ_EVERY s every scope is read and the waiting
        are judged again on the new readings."""
        with self.cv:
            orphans = [x for x in self.q if x['state'] == 'orphan']
        for e in orphans:
            if not populated(e['scope']):
                self.finish(e, 'its scope is empty now')
        if now - self.last_read < READ_EVERY:
            return
        self.last_read = now
        with self.cv:
            xs = [(x, x['scope']) for x in self.q if x['state'] != 'waiting' and x['scope']]
        got = [(x, read(p)) for x, p in xs]
        self.total.sync()
        with self.cv:
            for x, r in got:
                if r is not None:
                    self.apply(x, r, now)
            self.dispatch()
