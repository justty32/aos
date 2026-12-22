# ecakstat.py: projects eca ledger rows and reads fresh typed snapshots of held slots.
# See "Scope snapshots" and "Load snapshot" in aos-spec/agent/eca/kernel/impl/stat.
import json
import os
import secrets
import time
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_EVEN, localcontext
from math import isfinite

from aos_args import UsageError
from ecakbase import NOT_NOW, OK, say

LOAD, SCOPE = FORMATS = ('eca.load/v1', 'eca.scope/v1')
BOOT_ID_FILE = '/proc/sys/kernel/random/boot_id'
EPOCH_BYTES = 8
USEC_PLACES = 6                 # microseconds per second are 10**6
WHOLE = Decimal(1)


def _boot_id():
    try:
        with open(BOOT_ID_FILE, encoding='utf-8') as fh:
            return fh.read().strip() or None
    except (OSError, UnicodeError):
        return None


BOOT_ID = _boot_id()
LOAD_EPOCH = secrets.token_hex(EPOCH_BYTES)


def _nonnegative(x):
    return (type(x) is int or (type(x) is float and isfinite(x))) and x >= 0


def project(row):
    """Return the scope value of one booked ledger row, or None for an invalid or unbooked row."""
    if not isinstance(row, dict) or not _nonnegative(row.get('sec')):
        return None
    cpu, peak = row.get('cpu_sec'), row.get('mem_peak')
    if cpu is not None and not _nonnegative(cpu):
        return None
    if peak is not None and (type(peak) is not int or peak < 0):
        return None
    names = ('cli', 'how', 'from')
    if not all(isinstance(row.get(name), str) for name in names):
        return None
    usec = None
    if cpu is not None:
        d = Decimal(cpu) if type(cpu) is int else Decimal(repr(cpu))
        with localcontext() as ctx:
            ctx.prec = max(len(d.as_tuple().digits), d.adjusted() + USEC_PLACES + 2)
            usec = int(d.scaleb(USEC_PLACES).quantize(WHOLE, rounding=ROUND_HALF_EVEN))
    return {'cpu_usec': usec, 'mem_peak': peak, **{name: row[name] for name in names}}


def _scope_int(fd, name, key=None):
    try:
        def opener(path, flags):
            return os.open(path, flags, dir_fd=fd)

        with open(name, encoding='utf-8', opener=opener) as fh:
            if key is None:
                return int(fh.read().strip())
            for line in fh:
                words = line.split()
                if len(words) == 2 and words[0] == key:
                    return int(words[1])
    except (OSError, ValueError):
        pass
    return None


def _scope_files(path):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    except OSError:
        return None
    try:
        st = os.fstat(fd)
        if st.st_nlink == 0:
            return None
        cpu = _scope_int(fd, 'cpu.stat', 'usage_usec')
        mem = _scope_int(fd, 'memory.current')
        if cpu is None and mem is None:
            return None
        return st.st_ino, {'cpu_usec': cpu, 'mem': mem, 'mem_peak': _scope_int(fd, 'memory.peak')}
    except OSError:
        return None
    finally:
        os.close(fd)


def read_scope(path):
    """Read cgroup folder path; return (epoch, value) or None if its identity or both live readings are unavailable."""
    if BOOT_ID is None:
        return None
    reading = _scope_files(path)
    if reading is None:
        return None
    inode, value = reading
    return f'{BOOT_ID}:{inode}', value


def _snapshot(fmt, series, epoch, now, value):
    t = now() if callable(now) else now
    at = datetime.fromtimestamp(t, timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
    return {'format': fmt, 'series': series, 'epoch': epoch, 'at': at, 'value': value}


def snapshots(part, fmt, now):
    """Return snapshots for an offered format of part, at epoch seconds now or using now as a clock after each read."""
    with part.cv:
        held = [(x['n'], x['scope'], x['cli'], x['how'], x['frm']) for x in part.held()]
    scopes = {}
    for n, path, cli, how, frm in held:
        if path is not None and (path not in scopes or n > scopes[path][0]):
            scopes[path] = n, cli, how, frm
    if fmt == LOAD:
        mem = 0 if all(path is not None for _, path, _, _, _ in held) else None
        if mem is not None:
            for path in scopes:
                reading = _scope_files(path)
                current = None if reading is None else reading[1]['mem']
                if current is None:
                    mem = None
                    break
                mem += current
        return [_snapshot(LOAD, part.root, LOAD_EPOCH, now, {'running': len(held), 'mem': mem})]
    rows = []
    for path, (_, cli, how, frm) in sorted(scopes.items()):
        reading = read_scope(path)
        if reading is not None:
            epoch, value = reading
            rows.append(_snapshot(SCOPE, path, epoch, now, {**value, 'cli': cli, 'how': how, 'from': frm}))
    return rows


def readings(part, argv, out):
    """Write typed snapshot JSON lines to out; return the exit code or raise UsageError before reading for bad argv."""
    if len(argv) != 1 or argv[0] not in FORMATS:
        raise UsageError(f'readings: give one format; offered: {" ".join(FORMATS)}')
    fmt = argv[0]
    if fmt == SCOPE and BOOT_ID is None:
        return say(out, NOT_NOW, part.fail_text('readings: cannot read the boot id'))
    for row in snapshots(part, fmt, time.time):
        out.write(json.dumps(row, ensure_ascii=False) + '\n')
    return OK
