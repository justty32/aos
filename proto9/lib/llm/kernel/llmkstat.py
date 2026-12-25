# llmkstat.py: typed token snapshots from the llm kernel's ledger, one series per caller and model; its lines of kernel.use (use_lines).
# "llm readings" in aos-spec/llm/kernel/tokens; the kernel's ledger lock protects the epoch file, not the scan of day files.
import json
import os
import secrets
import tempfile
from contextlib import nullcontext
from datetime import datetime, timezone

import aos_use
from llmkbase import DAY_RE

FORMAT = 'llm.tokens/v1'
EPOCH_FILE = 'ledger.epoch'
EPOCH_BYTES = 8
OK, BAD_CALL = 0, 2
COUNTERS = ('calls', 'in', 'out', 'unknown')


def project(d):
    """Return the token value of one ledger dict, or None for a bad row, as in llm tokens."""
    if not (isinstance(d, dict) and isinstance(d.get('model'), str) and isinstance(d.get('from'), str)):
        return None
    n_in, n_out = d.get('in'), d.get('out')
    if any(n is not None and (type(n) is not int or n < 0) for n in (n_in, n_out)):
        return None
    if d.get('sent') is False and n_in is None and n_out is None:      # never sent: nothing spent, nothing unknown
        return {'model': d['model'], 'calls': 1, 'in': 0, 'out': 0, 'unknown': 0}
    if n_in is None or n_out is None:
        return {'model': d['model'], 'calls': 1, 'in': 0, 'out': 0, 'unknown': 1}
    return {'model': d['model'], 'calls': 1, 'in': n_in, 'out': n_out, 'unknown': 0}


def _write_epoch(llm_dir, token, oldest):
    fd, tmp = tempfile.mkstemp(prefix='.ledger.epoch.', dir=llm_dir)  # Mode 0600, in the same folder as the epoch.
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as fh:
            fh.write(f'{token}\n{oldest}\n')
        os.replace(tmp, os.path.join(llm_dir, EPOCH_FILE))
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass


def renew(llm_dir, oldest):
    """Replace the epoch with a new token and oldest day ('' for none); return the token or raise OSError."""
    token = secrets.token_hex(EPOCH_BYTES)
    _write_epoch(llm_dir, token, oldest)
    return token


def day_begins(llm_dir, day):
    """Under the ledger lock, before the first line of a day file: a file of that day recorded as the oldest was there once, so its calls
    are gone: take the epoch away (the next reading makes a new one)."""
    path = os.path.join(llm_dir, EPOCH_FILE)
    try:
        with open(path, encoding='utf-8') as fh:
            fh.readline()
            if fh.readline().strip() == day:
                os.unlink(path)
    except (OSError, UnicodeError):
        pass


def epoch(llm_dir, oldest):
    """Under the ledger lock, return the epoch for oldest day ('' for none) or raise OSError on I/O failure.

    A recorded day that is no longer the oldest (a later day, an earlier one, or none) renews it; with none recorded, the first day is recorded."""
    try:
        with open(os.path.join(llm_dir, EPOCH_FILE), encoding='utf-8') as fh:
            token = fh.readline().strip()
            recorded = fh.readline()
    except FileNotFoundError:
        return renew(llm_dir, oldest)
    except UnicodeError as e:
        raise OSError(f'{EPOCH_FILE} is not UTF-8') from e
    previous = recorded.strip()
    if not token or (previous and oldest != previous):
        return renew(llm_dir, oldest)
    if recorded != oldest + '\n':
        _write_epoch(llm_dir, token, oldest)
    return token


def _rows(path):
    # Decode each line separately so a bad line does not hide later ones.
    try:
        with open(path, 'rb') as fh:
            for line in fh:
                try:
                    yield json.loads(line.decode('utf-8'))
                except (ValueError, RecursionError):
                    continue
    except FileNotFoundError:
        return


def snapshots(llm_dir, now, lock=None):
    """Return snapshots at epoch seconds now, or [] with no ledger; hold lock for the epoch only and raise OSError on I/O failure."""
    ledger = os.path.join(llm_dir, 'ledger')
    try:
        entries = os.scandir(ledger)
    except FileNotFoundError:
        return []
    with entries:
        days = sorted(e.name for e in entries if DAY_RE.fullmatch(e.name) and e.is_file())
    with (lock if lock is not None else nullcontext()):
        token = epoch(llm_dir, days[0] if days else '')
    at = datetime.fromtimestamp(now, timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
    totals = {}
    for day in days:
        for d in _rows(os.path.join(ledger, day)):
            value = project(d)
            if value is None:
                continue
            pair = d['from'], value['model']
            if pair not in totals:
                totals[pair] = value
                continue
            total = totals[pair]
            for key in COUNTERS:
                total[key] += value[key]
    rows = [{'format': FORMAT, 'series': json.dumps([caller, model], ensure_ascii=False), 'epoch': token, 'at': at, 'value': value}
            for (caller, model), value in totals.items()]
    return sorted(rows, key=lambda row: row['series'])


def use_lines(part):
    """kernel.use of the llm part: a total of the calls being sent and a line for each call running or waiting, as llm queue
    has them. Copies under the lock."""
    most = part.max_running()[0]
    with part.cv:
        q = [(e['n'], e['frm'], e['state'] != 'waiting', e['sent'] or e['t'], e['model']) for e in part.q]
    K, ep, line = part.root, part.use_epoch, aos_use.line
    res = [line(ep, K, None, 'call', sum='who', used=sum(x[2] for x in q), unit='call',
                **({} if most == float('inf') else {'max': int(most) if most == int(most) else most}))]
    return res + [line(ep, K, frm, 'call', n, state='running' if run else 'waiting', since=int(t), used=int(run), unit='call',
                       note=model) for n, frm, run, t, model in q]


def readings(llm_dir, argv, now, lock):
    """Return (exit code, text) for readings at epoch seconds now; check argv before I/O and let OSError propagate."""
    if argv != [FORMAT]:
        return BAD_CALL, f'readings: give one format; offered: {FORMAT}'
    return OK, ''.join(json.dumps(row) + '\n' for row in snapshots(llm_dir, now, lock))
