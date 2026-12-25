# ecakmem.py: the memory limit of the scope eca-run puts its CLI in -- which limit, what to do under a cap, and the note when it is not in force.
# The limit: the rows with "then": "kill" of K/eca-kernel/limits.json (ecaklimit), read by eca-run itself at each start; DEFAULT_MEM
# when none fits. The note: one line in X's log, once for each reason; X/eca/mem-note holds the last one said (X = AOS_AGENT_SELF).
import json, math, os, stat, time

from aos_box import RECORD_MAX, limits_only
from aos_cgcap import capped
from aos_log import append_log
from ecakbase import iso
from ecaklimit import Broken, Limits, size
from ecakslotfile import write_private

DEFAULT_MEM = '8G'
PAGE = os.sysconf('SC_PAGE_SIZE')      # the kernel keeps memory.max in whole pages


def mem_limit(K, cli, how, frm):
    """-> (bytes or None for no limit, the "max" as written) for one start of cli, how, by frm (its --from name or None).
    K '' (the llm line names no eca kernel): there is no table; the "mem" of the agent's own list, else the default."""
    if not K:
        mx = own_list(frm).get('mem', DEFAULT_MEM)
        return (size(mx), mx) if size(mx) else (size(DEFAULT_MEM), DEFAULT_MEM)
    try:
        rows = Limits(os.path.join(K, 'eca-kernel')).table()
    except (Broken, ValueError):
        rows = []
    return choose(rows, cli, how, frm)


def choose(rows, cli, how, frm):
    """Among the kill rows whose cli and how fit, those naming frm win over "each"; of those the smallest (null: the largest)."""
    fit = [r for r in rows if r['then'] == 'kill' and r.get('cli', cli) == cli and r.get('how', how) == how]
    best = [r for r in fit if r['who'] == frm] or [r for r in fit if r['who'] == 'each']
    mx = min((r['max'] for r in best), key=lambda m: math.inf if m is None else size(m)) if best else DEFAULT_MEM
    return (None, mx) if mx is None else (size(mx), mx)


def own_list(x):
    """The list X was started with (X/ns/list.json), {} when there is none or it cannot be read."""
    if not x:
        return {}
    try:
        fd = os.open(os.path.join(x, 'ns', 'list.json'), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'rb') as fh:
            if not stat.S_ISREG(os.fstat(fh.fileno()).st_mode):
                return {}
            data = fh.read(RECORD_MAX + 1)
        doc = json.loads(data) if len(data) <= RECORD_MAX else {}
        return doc if isinstance(doc, dict) else {}
    except (OSError, ValueError, RecursionError):
        return {}


def own_cap(x):
    """-> (the cgroup folder of the "mem" of X's own list, that "mem" as written), (None, '') when there is none or it is not
    the nearest cap around this process."""
    mx = own_list(x).get('mem')
    folder = capped() if mx and size(mx) else None
    try:
        with open(os.path.join(folder or '/', 'memory.max')) as fh:
            mine = int(fh.read(64)) == size(mx) // PAGE * PAGE
    except (OSError, ValueError):      # hidden in a box, or a cap on cpu only
        mine = False
    return (folder, str(mx)) if mine else (None, '')


def smaller_own(x, limit, written, K):
    """While all ecas of K together have a limit, X's CLI leaves the cap of X's own list for a scope of its own (plan):
    -> (limit, written, K), or that list's "mem" and '' when it is the smaller."""
    folder, mx = own_cap(x)
    return (size(mx), mx, '') if folder and (limit is None or size(mx) < limit) else (limit, written, K)


def plan(cap, x, limit, total=False):
    """cap: aos_cgcap.caps(); total: all ecas of the kernel together have a limit (ecaktotal), so a CLI leaves a cap of
    its agent's own list also when that one is the smaller (limit is then that "mem"). -> (place, cpus, why): 'free' (no cap: a scope of its own), 'move' (a scope out of the cap,
    with the cpu cap cpus along) or 'stay' (no scope; why: the sentence of the note, '' when nothing is missing)."""
    if cap is None:
        return 'free', None, ''
    if total and cap != 'unseen' and cap[2] == 1 and limits_only(own_list(x)):
        return 'move', cap[1], ''
    if limit is None:
        return 'stay', None, ''
    if cap == 'unseen':
        return 'stay', None, 'it stays under a cap that cannot be seen from here'
    mem, cpus, levels = cap
    if mem is not None and mem <= limit:
        return 'stay', None, ''
    if levels == 1 and limits_only(own_list(x)):      # more levels: one is around more than this agent, and the CLI would leave it too
        return 'move', cpus, ''
    return 'stay', None, 'it stays under a cap that is not the agent\'s own list of limits (it is around more than this agent, or a box)'


def in_force(scope):
    """Has the scope's cgroup folder a memory.max other than "max"?"""
    if scope is None:
        return False
    try:
        with open(os.path.join(scope, 'memory.max')) as fh:
            return fh.read(64).strip() != 'max'
    except OSError:
        return False


def note(x, written, why, total=''):
    """why the CLI of X runs without its limit (written), total: that of all ecas together when it runs outside it; logged
    unless it was the last said. '' both: in force (or there is none), the mark goes. why None: cannot be told, nothing
    done. No X: nothing."""
    if not x or why is None:
        return
    path = os.path.join(x, 'eca', 'mem-note')
    every = f'outside the memory limit of {total} for all ecas together'
    try:
        if not why and not total:
            os.unlink(path)
            return
        text = (f'the CLI runs without its memory limit of {written}{" and " + every if total else ""}: {why}.' if why and written is not None
                else f'the CLI runs {every}: {why or "it stays under a cap that is there already"}.')
        try:
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(fd, 'rb') as fh:
                if fh.read(4096).decode('utf-8', 'replace') == text + '\n':
                    return
        except FileNotFoundError:
            pass
        if append_log(x, f'{iso(time.time())} eca-run: {text}\n'):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            write_private(path, text + '\n')
    except OSError:
        pass      # the note only tells; the CLI runs all the same
