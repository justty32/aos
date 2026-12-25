# watchact.py: probes procs, and handles guarded restarts and incident delivery.
"""Failed deliveries are reported and returned to the caller. Files and the policy: watchstate.py."""
import contextlib
import json
import math
import os
import re
import signal
import subprocess
import sys
import tempfile
from datetime import datetime

import aos_req
import procview
from watchstate import MAX_STARTS, TELL_ONLY, open_regular

OK = 0
TAKEN = 3
TIMED_OUT = 124
INCOMPLETE = 125
WAIT = 5.0       # seconds per request
MAIL_WAIT = 30.0  # seconds for mail-put, which itself gives up after 25
RESEND_WAIT = 600  # seconds before a notice that may have arrived is sent again
KILL_WAIT = 30.0  # seconds for termination and the kernel's cleanup
RUN_WAIT = 30.0   # seconds the policy's "run" program gets
RUN_TAIL = 4096   # bytes read of its output, for the last line
WHY_CHARS = 400   # most of a one-line reason kept
ADDED_END = ('It was added with "kernel add": its kernel did not start it and cannot. Start it where it was started; '
             'a "run" in the policy can do that.')
STAMP = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{3})?Z')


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


def _added(row):
    return row is not None and row.get('status') == 'added'


def why_gave_up(entry, detail):
    """The kernel's last answer to a failed start, after detail."""
    why = entry.get('start_why')
    if not why:
        return detail
    return f'last start failed: {why}' if detail == '-' else f'{detail}; last start failed: {why}'


def _killed_run(row, since):
    return (isinstance(since, str) and bool(since) and row is not None and row.get('status') == 'stopped'
            and row.get('by') == 'kill' and row.get('ran') == since)


class WatchPass:
    """One pass for kernel K, with mutable state, checked settings and a fixed time in epoch seconds."""

    def __init__(self, kernel, mail_put, timing, budget, advice, notify, at, procs):
        self.procs = procs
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
        added = _added(row)      # "kernel add": no since, its kernel never started it
        running = added or row is not None and row.get('status') == 'running'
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
        failed = entry.get('fails', 0) >= self.timing['probe_fails']
        if added:      # no start time, so no grace by age
            return failed
        began = utc_epoch(since)
        return began is not None and self.at - began > self.timing['grace_sec'] and failed

    def unlatch(self, proc_id, row, entry, act):
        """Clear a latch when the proc runs again; on an acting pass return false if its recovery delivery failed."""
        if entry.get('gave_up') is not True or row is None or row.get('status') not in ('running', 'added'):
            return True
        entry['gave_up'] = False
        entry['starts'] = []
        return self._recover(proc_id, entry, row) if act else True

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
            if status == 'sleeping' and row.get('boot_behavior') == 'stay':      # its kernel leaves it so on purpose ("exec --boot-behavior")
                status = None
        # A wake that failed says "unwoken", whatever ended the run before it. Else: no by: the kernel was cut off; by sleep: it was asked to
        # sleep (stopped: an older kernel). One its kernel is about to start again ("restarting") is not judged.
        failed = status == 'sleeping' and row.get('unwoken') and not row.get('restarting') or status == 'stopped' and by == 'sleep'
        if not (status in ('sleeping', 'stopped') and (by in (None, 'shutdown') or failed)):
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
        code, text = _capture(self.kernel, ['kernel', 'start', '--if-since', since, proc_id])
        if code == OK:
            entry.pop('start_why', None)
            return 'started', 'requested a guarded start; the kernel accepted it'
        entry['start_why'] = _why(code, text)[:WHY_CHARS]
        return 'failed', f'the guarded start did not succeed: {entry["start_why"]}'

    def _paid_round(self, row):
        path = os.path.join(row['path'], 'agent', 'status')
        try:
            with open(path, encoding='utf-8', opener=open_regular) as status:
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

    def _run(self, proc_id, what, argv):
        """The policy's "run", once, without a shell; -> how it ended and its last line. Its output goes to a file, not a pipe: a
        daemon it leaves behind would hold a pipe open."""
        env = {**os.environ, 'AOS_WATCH_KERNEL': self.kernel, 'AOS_WATCH_PROC': proc_id, 'AOS_WATCH_WHAT': what}
        try:
            out = tempfile.TemporaryFile()
        except OSError as e:      # no room for its output: this one is not run, the other procs are still watched
            return f'run: not run: {" ".join(str(e).split())}'
        with out:
            try:
                p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, env=env,
                                     start_new_session=True)
            except (OSError, ValueError) as e:
                return f'run: not run: {" ".join(str(e).split())}'
            try:
                how = f'exit {p.wait(timeout=RUN_WAIT)}'
            except subprocess.TimeoutExpired:
                with contextlib.suppress(OSError):
                    os.killpg(p.pid, signal.SIGKILL)
                p.wait()
                how = f'killed after {RUN_WAIT:g} s'
            size = out.seek(0, os.SEEK_END)
            out.seek(max(0, size - RUN_TAIL))
            lines = out.read().decode('utf-8', 'replace').strip().splitlines()
        return f'run: {how}' + (f', last line: {" ".join(lines[-1].split())[:WHY_CHARS]}' if lines else '')

    def act(self, proc_id, row, entry, verdict, detail, own, pending_fails, save):
        """Act on the verdict and deliver incidents; return (verdict, detail, delivered). Save before killing, starting or running."""
        action = 'no start requested'
        never = own['restart'] == 'never'
        if pending_fails is not None:
            verdict, action = self._finish_restart(proc_id, row, entry, pending_fails, save)
            detail = why_gave_up(entry, action) if verdict == 'gave_up' else action
        elif verdict == 'unresponsive' and _added(row):
            action = 'not restarted: it was added, and its kernel cannot start it'
        elif verdict == 'unresponsive' and own['unresponsive']:
            verdict, action = self._restart(proc_id, row, entry, save)
            detail = why_gave_up(entry, action) if verdict == 'gave_up' else action
        elif never and verdict in ('down', 'unresponsive'):
            action = f'not {"started" if verdict == "down" else "restarted"}: the policy says never'
        elif verdict == 'down' or verdict == 'not_woken' and own['start_unwoken']:
            outcome, action = self._start(proc_id, row, entry, save)
            if outcome == 'gave_up':
                verdict, detail = 'gave_up', why_gave_up(entry, '-')
            elif outcome == 'failed' or verdict == 'not_woken' and outcome != 'started':
                detail = f'{detail}; {action}'
        if verdict == 'left' and 'unwoken_at' in entry and 'ended' not in (entry.get('incident') or {}):
            return verdict, detail, True      # still in grace: an open incident has not ended
        if verdict in ('ok', 'left'):
            entry.pop('ran', None)
            entry.pop('start_why', None)
            return verdict, detail, self._recover(proc_id, entry, row)
        if own['run']:
            ran = entry.get('ran')
            if ran is None or ran['what'] != verdict:      # a new incident; recorded before it runs, so never twice
                ran = entry['ran'] = {'what': verdict, 'said': 'run: started, result not recorded'}
                save()
                ran['said'] = self._run(proc_id, verdict, own['run'])
            detail = ran['said'] if detail == '-' else f'{detail}; {ran["said"]}'
        inc = entry.get('incident')
        if inc is not None and 'ended' in inc:      # its recovery was never told, and now something is wrong again
            del entry['incident']
            inc = None
        # as a crash: a letter only when the starts are spent; one without "since" is never started, so it is told at once
        quiet = verdict == 'not_woken' and own['start_unwoken'] and bool(row.get('since'))
        told_of = verdict in TELL_ONLY and not quiet or never and verdict == 'down'
        if told_of and (inc is None or inc['what'] != verdict):
            inc = entry['incident'] = {'what': verdict, 'at': self.at, 'told': False}
        if inc is not None and inc.get('told') is not True:
            text = self._proc_text(proc_id, inc['what'], detail if inc['what'] == verdict else '-', action, row)
            if not self._deliver(proc_id, inc['what'], inc, inc['at'], text):
                return verdict, detail, False
            inc['told'] = True
        return verdict, detail, True

    def _recover(self, proc_id, entry, row=None):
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
        text = self._proc_text(proc_id, 'recovered', f'{inc["what"]} has ended', 'closed the incident', row)
        if not self._deliver(proc_id, 'recovered', inc, inc['ended'], text):
            return False
        del entry['incident']
        return True

    def _proc_text(self, proc_id, what, detail, action, row=None):
        end = self.advice.get(what, ADDED_END if _added(row) and what != 'recovered' else f'To clear a latch, run "kernel start {proc_id}" by hand.')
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
        level = self.procs.get(about, {}).get('level', 'high')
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
            words = ['attention', 'ask', '--from', notify['from'], '--kind', 'review', '--level', level, '--topic', topic]
            code, out = _capture(notify['attention'], words, json.dumps({'title': title, 'text': text}).encode('utf-8'))
            if code in (OK, TAKEN):
                return True, False
            unsure = code in (TIMED_OUT, INCOMPLETE)
            why = _why(code, out)
        else:
            why = 'no notification destination configured'
        print(f'! {about} {what}: not told: {" ".join(why.split())}', file=sys.stderr)
        return False, unsure
