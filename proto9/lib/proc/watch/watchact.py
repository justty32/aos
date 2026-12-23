# watchact.py: keeps watch state, probes procs, and handles guarded restarts and incident delivery.
"""File and policy errors raise ValueError or OSError; failed deliveries are reported and returned to the caller."""
import fcntl
import json
import math
import os
import re
import stat
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime

import aos_req
import procview

OK = 0
TAKEN = 3
TIMED_OUT = 124
INCOMPLETE = 125
WAIT = 5.0       # seconds per request
MAIL_WAIT = 30.0  # seconds for mail-put, which itself gives up after 25
RESEND_WAIT = 600  # seconds before a notice that may have arrived is sent again
KILL_WAIT = 30.0  # seconds for termination and the kernel's cleanup
MAX_STARTS = 8   # start epochs retained per proc
STATE_FORMAT = 'watch.state/1'
TIMING = {'grace_sec': 60, 'probe_gap_sec': 30, 'probe_fails': 3, 'overdue_grace_sec': 60, 'background_sec': 300}
BUDGET = {'tries': 3, 'window_sec': 600, 'wait_sec': [0, 30, 120]}
TELL_ONLY = ('overdue', 'stalled', 'parked', 'unresponsive', 'missing', 'gave_up', 'not_woken', 'background')
ADVICE = {'background': 'The answer is held back and new words wait until that work ends. Look at it with "aos req <proc root> agent status"; '
                        '"aos req <proc root> agent ctl cancel" drops the round and stops the work.',
          'down': 'The watch never starts it, because its policy says "restart": "never". To start it: aos req <kernel> kernel start <proc>'}      # a letter's last words
STAMP = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{3})?Z')


def _open_regular(path, flags):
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
        with open(path, encoding='utf-8', opener=_open_regular) as f:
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


def utc_epoch(stamp):
    """Convert a UTC timestamp with whole seconds or milliseconds to epoch seconds; None if invalid or absent."""
    if not isinstance(stamp, str) or not STAMP.fullmatch(stamp):
        return None
    try:
        return datetime.fromisoformat(stamp[:-1] + '+00:00').timestamp()
    except (ValueError, OverflowError, OSError):
        return None


def deadline_stamp(line):
    """Return the deadline word on a round or compaction status line, or None when absent."""
    if line.startswith('round:'):
        _, sep, tail = line.rpartition(' deadline ')
    elif line.startswith('compacting:'):
        _, sep, tail = line.partition(' gives up at ')
    else:
        return None
    words = tail.split(maxsplit=1)
    return words[0] if sep and words else None


def _capture(endpoint, words, data=b'', timeout=WAIT):
    try:
        return aos_req.capture(endpoint, words, data=data, timeout=timeout)
    except TimeoutError as e:
        return TIMED_OUT, str(e)
    except (OSError, ValueError) as e:
        return None, str(e)


def _why(code, text):
    return ' '.join(text.split()) or f'exit {code}'


def _killed_run(row, since):
    return (isinstance(since, str) and bool(since) and row is not None and row.get('status') == 'stopped'
            and row.get('by') == 'kill' and row.get('ran') == since)


class WatchPass:
    """One pass for kernel K, with mutable state, checked settings and a fixed time in epoch seconds."""

    def __init__(self, kernel, mail_put, timing, budget, advice, notify, at):
        self.kernel = kernel
        self.mail_put = mail_put
        self.timing = timing
        self.budget = budget
        self.advice = advice
        self.notify = notify
        self.at = at

    def state_damage(self, state, path, act):
        """Report a damaged state file and, on an acting pass, move it aside and tell once; return false while a notice is untold."""
        bad = path + '.bad'
        note = state.get('damaged')
        found = note is not None and 'at' not in note
        if not found:
            if not os.path.lexists(bad):      # never damaged, or a person has cleaned up
                state.pop('damaged', None)
                return True
            if note is None:
                note = state['damaged'] = {'why': 'moved aside by an earlier pass', 'at': self.at, 'told': False}
        why = ' '.join(note['why'].split())
        doing = 'the pass goes on with an empty state' if found else f'the old file is kept as {bad}, remove it to end this notice'
        print(f'! state-file damaged: {why}; {doing}', file=sys.stderr)
        if not act:
            return not found and note.get('told') is True
        if found:
            note['at'], note['told'] = self.at, False
            os.replace(path, bad)
        if note.get('told') is not True:
            text = (f'Kernel {self.kernel}, state file {path}: damaged. Why: {why}. Restart counts and gave_up marks were lost, '
                    f'and the watch went on with an empty state. The old file is {bad}; removing it ends this notice.')
            note['told'] = self._deliver('state-file', 'damaged', note, note['at'], text)
        return note['told']

    def probe(self, row, entry):
        """Update this proc's probe history in memory; return whether the current run is unresponsive."""
        running = row is not None and row.get('status') == 'running'
        since = row.get('since') if row is not None else None
        if not running or since != entry.get('since'):
            entry['fails'] = 0
            entry.pop('fail_at', None)
        if since is None:
            entry.pop('since', None)
        else:
            entry['since'] = since
        if not running:
            return False
        code, _ = _capture(row['path'], ['state'])
        if code == OK:
            entry['fails'] = 0
            entry.pop('fail_at', None)
            return False
        last = entry.get('fail_at')
        if last is None or not 0 <= self.at - last < self.timing['probe_gap_sec']:  # a time in the future counts as none
            entry['fails'] = entry.get('fails', 0) + 1
            entry['fail_at'] = self.at
        began = utc_epoch(since)
        return began is not None and self.at - began > self.timing['grace_sec'] and entry.get('fails', 0) >= self.timing['probe_fails']

    def unlatch(self, proc_id, row, entry, act):
        """Clear a latch when the proc runs again; on an acting pass return false if its recovery delivery failed."""
        if entry.get('gave_up') is not True or row is None or row.get('status') != 'running':
            return True
        entry['gave_up'] = False
        entry['starts'] = []
        return self._recover(proc_id, entry) if act else True

    def pending_restart(self, row, entry, restart):
        """Return the prior probe count if this stop matches a pending restart; discard other pending records.

        The record stays until a start succeeds or the budget is spent, so a refused start is not taken for someone's own stop."""
        pending = entry.get('pending')
        if (restart and entry.get('gave_up') is not True and isinstance(pending, dict) and pending.get('do') == 'restart'
                and _killed_run(row, pending.get('since'))):
            return pending.get('fails', 0)
        entry.pop('pending', None)
        return None

    def not_woken(self, row, entry):
        """Return a detail string once a proc its kernel did not wake after a restart has been seen so past grace, else ''."""
        status = by = None
        if row is not None and row.get('kind') == 'exec' and not row.get('staging'):
            status, by = row.get('status'), row.get('by')
        # No by: the kernel was cut off. Stopped by sleep: a wake failed; a proc still sleeping by it was asked to.
        if not (status in ('sleeping', 'stopped') and (by in (None, 'shutdown') or (status, by) == ('stopped', 'sleep'))):
            entry.pop('unwoken_at', None)
            return ''
        # Grace runs from when this watch first saw it, not from since: a kernel long down may be waking its procs right now.
        if entry.get('unwoken_at', math.inf) > self.at:
            entry['unwoken_at'] = self.at
        if self.at - entry['unwoken_at'] <= self.timing['grace_sec']:
            return ''
        return f'{status}, by {by or "-"}: its kernel did not wake it after a restart'

    def recent_starts(self, entry):
        """How many of the proc's starts fall inside the budget window."""
        return sum(0 <= self.at - start <= self.budget['window_sec'] for start in entry.get('starts', []))

    def _start_budget(self, entry):
        starts = entry.get('starts', [])
        count = self.recent_starts(entry)
        if count >= self.budget['tries']:
            return 'gave_up'
        wait = self.budget['wait_sec']
        if starts and 0 <= self.at - starts[-1] < wait[min(count, len(wait) - 1)]:
            return 'wait'
        return 'ready'

    def _start(self, proc_id, row, entry, save):
        budget = self._start_budget(entry)
        if budget == 'gave_up':
            entry['gave_up'] = True
            return 'gave_up', 'start budget exhausted; start it by hand to clear the latch'
        if budget == 'wait':
            return 'down', 'waiting for the restart delay'
        since = row.get('since')
        if not isinstance(since, str) or not since:
            return 'down', 'no since value; no start requested'
        # Every request counts: a proc that ends at once makes a start fail, and must still use up the budget.
        entry['starts'] = (entry.get('starts', []) + [self.at])[-MAX_STARTS:]
        save()      # a try that cannot be recorded is not made
        code, _ = _capture(self.kernel, ['kernel', 'start', '--if-since', since, proc_id])
        if code == OK:
            return 'started', 'requested a guarded start; the kernel accepted it'
        return 'down', 'the guarded start did not succeed'

    def _paid_round(self, row):
        path = os.path.join(row['path'], 'agent', 'status')
        try:
            with open(path, encoding='utf-8', opener=_open_regular) as status:
                for line in status:
                    stamp = deadline_stamp(line)
                    until = utc_epoch(stamp)
                    if until is not None and self.at - until < self.timing['overdue_grace_sec']:
                        return f'not restarted: a round is running until {stamp}'
        except FileNotFoundError:
            pass
        except (OSError, UnicodeError):
            return 'not restarted: cannot read agent/status'
        return ''

    def _finish_restart(self, proc_id, row, entry, fails, save):
        outcome, action = self._start(proc_id, row, entry, save)
        if outcome in ('started', 'gave_up'):
            entry.pop('pending', None)
        if outcome == 'started':
            entry['fails'] = 0
            entry.pop('fail_at', None)
            return 'unresponsive', f'restarted after {fails} failed probes'
        return ('gave_up' if outcome == 'gave_up' else 'unresponsive'), action

    def _restart(self, proc_id, row, entry, save):
        # Leave the proc running while the budget delays its next start or allows none.
        budget = self._start_budget(entry)
        if budget == 'gave_up':
            return 'unresponsive', 'not restarted: start budget exhausted'
        if budget == 'wait':
            return 'unresponsive', 'not restarted: waiting for the restart delay'
        since = row.get('since')
        if not isinstance(since, str) or not since:
            return 'unresponsive', 'not restarted: no since value'
        guarded = self._paid_round(row)
        if guarded:
            return 'unresponsive', guarded
        entry['pending'] = {'do': 'restart', 'since': since, 'at': self.at, 'fails': entry.get('fails', 0)}
        save()
        code, text = _capture(self.kernel, ['kernel', 'kill', '--if-since', since, proc_id], timeout=KILL_WAIT)
        if code != OK:
            # The kernel can finish a kill after the request ends without a reply.
            if code not in (TIMED_OUT, INCOMPLETE):
                entry.pop('pending', None)
            return 'unresponsive', f'not restarted: {_why(code, text)}'
        rows, err = procview.ls(self.kernel, timeout=WAIT)
        if err is not None:
            return 'unresponsive', f'not restarted: cannot confirm the stop ({err})'
        stopped = next((r for r in rows if r['id'] == proc_id), None)
        if not _killed_run(stopped, since):
            entry.pop('pending', None)
            return 'unresponsive', 'not restarted: the stop no longer matches this run'
        return self._finish_restart(proc_id, stopped, entry, entry.get('fails', 0), save)

    def act(self, proc_id, row, entry, verdict, detail, policy, restart, pending_fails, save):
        """Act on the verdict and deliver incidents; return (verdict, detail, delivered). Save before killing or starting."""
        action = 'no start requested'
        never = policy == 'never'
        if pending_fails is not None:
            verdict, action = self._finish_restart(proc_id, row, entry, pending_fails, save)
            detail = action
        elif verdict == 'unresponsive' and restart:
            verdict, action = self._restart(proc_id, row, entry, save)
            detail = action
        elif never and verdict in ('down', 'unresponsive'):
            action = f'not {"started" if verdict == "down" else "restarted"}: the policy says never'
        elif verdict == 'down':
            outcome, action = self._start(proc_id, row, entry, save)
            if outcome == 'gave_up':
                verdict, detail = 'gave_up', '-'
        if verdict == 'left' and 'unwoken_at' in entry and 'ended' not in (entry.get('incident') or {}):
            return verdict, detail, True      # still in grace: an open incident has not ended
        if verdict in ('ok', 'left'):
            return verdict, detail, self._recover(proc_id, entry)
        inc = entry.get('incident')
        if inc is not None and 'ended' in inc:      # its recovery was never told, and now something is wrong again
            del entry['incident']
            inc = None
        if (verdict in TELL_ONLY or never and verdict == 'down') and (inc is None or inc['what'] != verdict):
            inc = entry['incident'] = {'what': verdict, 'at': self.at, 'told': False}
        if inc is not None and inc.get('told') is not True:
            text = self._proc_text(proc_id, inc['what'], detail if inc['what'] == verdict else '-', action, row)
            if not self._deliver(proc_id, inc['what'], inc, inc['at'], text):
                return verdict, detail, False
            inc['told'] = True
        return verdict, detail, True

    def _recover(self, proc_id, entry):
        inc = entry.get('incident')
        if inc is None:
            return True
        if 'ended' not in inc:
            if inc.get('told') is not True and 'unsure_at' not in inc:      # nobody was told that it began
                del entry['incident']
                return True
            inc['ended'] = self.at
            inc.pop('unsure_at', None)
        # The incident stays until its recovery is told, so a letter that could not be sent is sent by a later pass.
        text = self._proc_text(proc_id, 'recovered', f'{inc["what"]} has ended', 'closed the incident')
        if not self._deliver(proc_id, 'recovered', inc, inc['ended'], text):
            return False
        del entry['incident']
        return True

    def _proc_text(self, proc_id, what, detail, action, row=None):
        end = self.advice.get(what, f'To clear a latch, run "kernel start {proc_id}" by hand.')
        end = end.replace('<proc root>', (row or {}).get('path') or '<proc root>')
        if what == 'down':
            end = end.replace('<kernel>', self.kernel).replace('<proc>', proc_id)
        return f'Kernel {self.kernel}, proc {proc_id}: {what}. Detail: {" ".join(detail.split())}. Watch: {action}. {end}'

    def _deliver(self, about, what, inc, at, text):
        """Tell it once. A notice that may have arrived (no answer in time, or a broken-off one) is not sent again on every pass."""
        last = inc.get('unsure_at')
        if last is not None and 0 <= self.at - last < RESEND_WAIT:
            print(f'! {about} {what}: sent, but not known to have arrived; sent again {RESEND_WAIT} s after the last try', file=sys.stderr)
            return False
        told, unsure = self._tell(about, what, at, text)
        inc.pop('unsure_at', None)
        if unsure:
            inc['unsure_at'] = self.at
        return told

    def _tell(self, about, what, at, text):
        """-> (whether it was told, whether it may have arrived all the same)."""
        unsure = False
        title = f'aos-watch: {about} {what}'
        topic = f'watch:{about}'
        notify = self.notify
        if not isinstance(notify, dict) or not isinstance(notify.get('from'), str) or not notify['from']:
            why = 'no notification destination and sender configured'
        elif isinstance(notify.get('mail'), str) and notify['mail']:
            root = notify['mail']
            ms = math.floor(at) * 1000 + int((at % 1) * 1000)
            letter = {'id': f'watch-{about}-{ms}', 'from': notify['from'], 'to': root, 'title': title, 'topic': topic, 'text': text}
            try:
                p = subprocess.run([self.mail_put, root], input=json.dumps(letter).encode('utf-8'),
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=MAIL_WAIT)
            except subprocess.TimeoutExpired:
                why, unsure = f'mail-put did not answer in {MAIL_WAIT:g} s', True
            except (OSError, ValueError) as e:
                why = str(e)
            else:
                if p.returncode == OK:
                    return True, False
                unsure = p.returncode in (TIMED_OUT, INCOMPLETE)
                why = _why(p.returncode, p.stdout.decode('utf-8', 'replace'))
        elif isinstance(notify.get('attention'), str) and notify['attention']:
            words = ['attention', 'ask', '--from', notify['from'], '--kind', 'review', '--level', 'high', '--topic', topic]
            code, out = _capture(notify['attention'], words, json.dumps({'title': title, 'text': text}).encode('utf-8'))
            if code in (OK, TAKEN):
                return True, False
            unsure = code in (TIMED_OUT, INCOMPLETE)
            why = _why(code, out)
        else:
            why = 'no notification destination configured'
        print(f'! {about} {what}: not told: {" ".join(why.split())}', file=sys.stderr)
        return False, unsure
