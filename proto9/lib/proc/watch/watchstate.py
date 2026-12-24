# watchstate.py: what aos-watch reads and keeps: reading and checking the policy and state files, and writing the state under its lock.
"""File and policy errors raise ValueError or OSError."""
import fcntl
import json
import math
import os
import stat
import tempfile
from contextlib import contextmanager

POLICY_FORMAT = 'watch.policy/1'
RESTART = ('on-failure', 'always', 'never')
UNRESPONSIVE = ('restart', 'notify')
NOT_WOKEN = ('notify', 'start')
LEVELS = ('high', 'normal', 'low')     # of the attention request; the first is the default
MAX_STARTS = 8   # start epochs retained per proc
STATE_FORMAT = 'watch.state/1'
TIMING = {'grace_sec': 60, 'probe_gap_sec': 30, 'probe_fails': 3, 'overdue_grace_sec': 60, 'background_sec': 300}
BUDGET = {'tries': 3, 'window_sec': 600, 'wait_sec': [0, 30, 120]}
TELL_ONLY = ('overdue', 'stalled', 'parked', 'unresponsive', 'missing', 'gave_up', 'not_woken', 'background')
ADVICE = {'background': 'The answer is held back and new words wait until that work ends. Look at it with "aos req <proc root> agent status"; '
                        '"aos req <proc root> agent ctl cancel" drops the round and stops the work.',
          'down': 'The watch never starts it, because its policy says "restart": "never". To start it: aos req <kernel> kernel start <proc>'}      # a letter's last words


def open_regular(path, flags):
    fd = os.open(path, flags | os.O_NONBLOCK)
    try:
        if stat.S_ISREG(os.fstat(fd).st_mode):
            return fd
        raise OSError('not a regular file')
    except OSError:
        os.close(fd)
        raise


def read_object(path, missing_ok=False):
    """Read a UTF-8 JSON object; return {} for an allowed missing file, else raise ValueError on failure."""
    try:
        with open(path, encoding='utf-8', opener=open_regular) as f:
            obj = json.load(f)
    except FileNotFoundError as e:
        if missing_ok:
            return {}
        raise ValueError(f'{path}: {e.strerror}') from e
    except (OSError, ValueError, RecursionError) as e:
        raise ValueError(f'{path}: {getattr(e, "strerror", None) or e}') from e
    if not isinstance(obj, dict):
        raise ValueError(f'{path}: expected a JSON object')
    return obj


def _finite(n):
    return type(n) is int or (type(n) is float and math.isfinite(n))


def _seconds(n):
    return _finite(n) and n >= 0


def settings(path, policy):
    """Return checked timing, budget and advice dictionaries merged with defaults; raise ValueError for invalid policy."""
    timing, budget = policy.get('timing', {}), policy.get('budget', {})
    if not isinstance(timing, dict) or not isinstance(budget, dict):
        raise ValueError(f'{path}: timing and budget must be objects')
    timing, budget = {**TIMING, **timing}, {**BUDGET, **budget}
    for key in ('grace_sec', 'probe_gap_sec', 'overdue_grace_sec', 'background_sec'):
        if not _seconds(timing[key]):
            raise ValueError(f'{path}: {key} must be a finite, non-negative number')
    if type(timing['probe_fails']) is not int or timing['probe_fails'] < 1:
        raise ValueError(f'{path}: probe_fails must be a positive integer')
    tries = budget['tries']
    if type(tries) is not int or not 0 <= tries <= MAX_STARTS:
        raise ValueError(f'{path}: budget.tries must be an integer from 0 to {MAX_STARTS}')
    wait = budget['wait_sec']
    if not _seconds(budget['window_sec']) or not isinstance(wait, list) or not wait or not all(map(_seconds, wait)):
        raise ValueError(f'{path}: budget needs a non-negative window_sec and a non-empty list of non-negative wait_sec')
    advice = policy.get('advice', {})
    if not isinstance(advice, dict) or not all(isinstance(text, str) for text in advice.values()):
        raise ValueError(f'{path}: advice must be an object of strings')
    return timing, budget, {**ADVICE, **advice}


@contextmanager
def state_lock(path, act):
    """Yield whether to proceed; acting acquires STATE.lock until exit, returning false if another pass holds it."""
    if not act:
        yield True
        return
    fd = os.open(path + '.lock', os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError(f'{path}.lock: not a regular file')
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
        else:
            yield True
    finally:
        os.close(fd)


def read_state(path):
    """Return the state object, or an empty state when absent; an unreadable or malformed one gives an empty state marked 'damaged'."""
    try:
        return _checked_state(path)
    except ValueError as e:
        return {'format': STATE_FORMAT, 'procs': {}, 'damaged': {'why': str(e)}}


def _checked_state(path):
    """Return the state object, or an empty state when absent; raise ValueError for unreadable or malformed state."""
    data = read_object(path, missing_ok=True)
    if data.get('format', STATE_FORMAT) != STATE_FORMAT:
        raise ValueError(f'{path}: expected format {STATE_FORMAT}')
    procs = data.setdefault('procs', {})
    if not isinstance(procs, dict):
        raise ValueError(f'{path}: procs must be an object')
    for i, entry in procs.items():
        if not isinstance(entry, dict):
            raise ValueError(f'{path}: expected state object for proc {i!r}')
        starts = entry.get('starts', [])
        if not isinstance(starts, list) or not all(map(_finite, starts)):
            raise ValueError(f'{path}: invalid start history for proc {i!r}')
        if len(starts) > MAX_STARTS:
            entry['starts'] = starts[-MAX_STARTS:]
        fails = entry.get('fails', 0)
        if type(fails) is not int or fails < 0 or ('fail_at' in entry and not _finite(entry['fail_at'])):
            raise ValueError(f'{path}: invalid probe history for proc {i!r}')
        ran = entry.get('ran')
        if ran is not None and not (isinstance(ran, dict) and isinstance(ran.get('what'), str) and isinstance(ran.get('said'), str)):
            raise ValueError(f'{path}: invalid run record for proc {i!r}')
        if not isinstance(entry.get('start_why', ''), str):
            raise ValueError(f'{path}: invalid start record for proc {i!r}')
        if 'unwoken_at' in entry and not _finite(entry['unwoken_at']):
            raise ValueError(f'{path}: invalid unwoken time for proc {i!r}')
        inc = entry.get('incident')
        if inc is not None and (not isinstance(inc, dict) or inc.get('what') not in (*TELL_ONLY, 'down') or not _finite(inc.get('at'))):
            raise ValueError(f'{path}: invalid incident for proc {i!r}')
        if inc is not None and not all(_finite(inc[key]) for key in ('ended', 'unsure_at') if key in inc):
            raise ValueError(f'{path}: invalid incident for proc {i!r}')
    note = data.get('damaged')
    if 'damaged' in data and not (isinstance(note, dict) and isinstance(note.get('why'), str)
                                  and all(_finite(note[key]) for key in ('at', 'unsure_at') if key in note)):
        raise ValueError(f'{path}: invalid damaged record')
    data['format'] = STATE_FORMAT
    return data


def write_state(path, data):
    """Replace the state file under its lock, or raise OSError if it cannot be written."""
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=os.path.dirname(os.path.abspath(path)), delete=False) as f:
        tmp = f.name
        try:
            json.dump(data, f, ensure_ascii=True, indent=2)
            f.write('\n')
            f.flush()
            os.fsync(f.fileno())
            f.close()
            os.replace(tmp, path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)


def policy(path):
    """-> (procs, timing, budget, advice, notify); procs: id -> what the policy says of it, checked, with the defaults."""
    obj = read_object(path)
    if obj.get('format') != POLICY_FORMAT:
        raise ValueError(f'{path}: expected format {POLICY_FORMAT}')
    timing, budget, advice = settings(path, obj)
    procs = obj.get('procs')
    if not isinstance(procs, dict):
        raise ValueError(f'{path}: procs must be an object')
    restarts = {}
    for proc_id, own in procs.items():
        if not isinstance(own, dict):
            raise ValueError(f'{path}: expected an object for proc {proc_id!r}')
        restart = own.get('restart', RESTART[0])
        if restart not in RESTART:
            raise ValueError(f'{path}: restart for proc {proc_id!r} must be on-failure, always or never')
        unresponsive = own.get('unresponsive', 'notify' if restart == 'never' else UNRESPONSIVE[0])
        if unresponsive not in UNRESPONSIVE:
            raise ValueError(f'{path}: unresponsive for proc {proc_id!r} must be restart or notify')
        if restart == 'never' and unresponsive == 'restart':
            raise ValueError(f'{path}: unresponsive for proc {proc_id!r} cannot be restart when its restart is never')
        not_woken = own.get('not_woken', NOT_WOKEN[0])
        if not_woken not in NOT_WOKEN:
            raise ValueError(f'{path}: not_woken for proc {proc_id!r} must be notify or start')
        if restart == 'never' and not_woken == 'start':
            raise ValueError(f'{path}: not_woken for proc {proc_id!r} cannot be start when its restart is never')
        level = own.get('level', LEVELS[0])
        if level not in LEVELS:
            raise ValueError(f'{path}: level for proc {proc_id!r} must be high, normal or low')
        run = own.get('run')
        if 'run' in own and not (isinstance(run, list) and run and all(isinstance(w, str) and '\0' not in w for w in run)
                                 and os.path.isabs(run[0])):
            raise ValueError(f'{path}: run for proc {proc_id!r} must be a list of strings whose first is an absolute path')
        restarts[proc_id] = {'restart': restart, 'unresponsive': unresponsive == 'restart', 'start_unwoken': not_woken == 'start',
                             'level': level, 'run': run}
    return restarts, timing, budget, advice, obj.get('notify')
