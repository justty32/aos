# procview.py: read-only views of a kernel's procs from its listing and their files.
"""Listing errors are returned as text; unknown file facts are omitted."""
import json
import os
import stat

import aos_req

DEFAULT_TIMEOUT = 5.0       # seconds per request
REQUEST_TIMEOUT = 124       # aos_req.capture timed out
TAIL_BYTES = 64 * 1024      # most of the eca ledger to read
GOAL_CHARS = 120            # most of the goal's first line to keep
ECA_LLM = ('eca-llm', 'aos-eca-llm')      # an llm line's program that starts a CLI
WAIT_NOTES = {'waiting': 'llm', 'parked': 'llm', 'compacting': 'compact'}


def ls(kernel, timeout=DEFAULT_TIMEOUT):
    """Return (rows, error) for kernel ls -j at a folder endpoint; error is None on success."""
    try:
        code, text = aos_req.capture(kernel, ['kernel', 'ls', '-j'], timeout=timeout)
    except TimeoutError:
        code, text = REQUEST_TIMEOUT, ''
    except OSError as exc:
        return [], f'cannot ask for kernel ls: {exc.strerror or exc}'
    if code == REQUEST_TIMEOUT and timeout is not None:
        return [], f'no answer in {timeout:g} s'
    if code:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        error = next((line for line in reversed(lines) if line.startswith('error:')), None)
        return [], error or (lines[0] if lines else f'kernel ls exited with code {code}')
    rows = []
    # Split on LF only so Unicode line separators inside JSON strings stay intact.
    for line_no, line in enumerate(text.split('\n'), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except (ValueError, RecursionError):
            return [], f'kernel ls -j: invalid JSON on line {line_no}'
        proc_id = row.get('id') if isinstance(row, dict) else None
        if not isinstance(proc_id, str) or proc_id in ('', '.', '..') or '/' in proc_id or '\0' in proc_id:
            return [], f'kernel ls -j: missing or invalid proc id on line {line_no}'
        rows.append(row)
    return rows, None


def _open_regular(path, flags):
    # Do not block on a FIFO even if a file changes just before the open.
    fd = os.open(path, flags | os.O_NONBLOCK)
    try:
        if stat.S_ISREG(os.fstat(fd).st_mode):
            return fd
        raise OSError('not a regular file')
    except OSError:
        os.close(fd)
        raise


def _read_lines(path, first_only=False):
    try:
        with open(path, encoding='utf-8', opener=_open_regular) as fh:
            return fh.readline().splitlines() if first_only else fh.read().splitlines()
    except (OSError, UnicodeError):
        return []


def _read_object(path):
    try:
        with open(path, encoding='utf-8', opener=_open_regular) as fh:
            obj = json.load(fh)
    except FileNotFoundError:
        return {}, None
    except (OSError, ValueError, RecursionError) as exc:
        return {}, f'cannot read {os.path.basename(path)}: {exc}'
    if not isinstance(obj, dict):
        return {}, f'{os.path.basename(path)} is not a JSON object'
    return obj, None


def _last_usage(path):
    try:
        with open(path, 'rb', opener=_open_regular) as fh:
            end = fh.seek(0, os.SEEK_END)
            start = max(0, end - TAIL_BYTES)
            fh.seek(start)
            tail = fh.read(end - start)
        if start:
            # The first line in this window may have started before it.
            _, _, tail = tail.partition(b'\n')
        tail = tail.rstrip(b'\r\n')
        if tail:
            obj = json.loads(tail.rsplit(b'\n', 1)[-1].decode('utf-8'))
            if isinstance(obj, dict):
                return obj
    except (OSError, ValueError, RecursionError):
        pass
    return {}


def _saved_facts(path, out):
    save, error = _read_object(path)
    if error is not None:
        out['save_error'] = error
        return
    llm = save.get('llm')
    if isinstance(llm, list) and llm and all(isinstance(w, str) for w in llm) and os.path.basename(llm[0]) in ECA_LLM:
        out['eca_slots'] = any(w.split('=', 1)[0] == '--eca-kernel' for w in llm)
    goal = save.get('goal')
    text = goal.get('text') if isinstance(goal, dict) else None
    if isinstance(text, str) and text:
        out['goal'] = {key: goal[key] for key in ('status', 'total', 'max') if key in goal}
        out['goal']['text'] = text.splitlines()[0][:GOAL_CHARS]
    usage = save.get('usage')
    if isinstance(usage, dict):
        out['usage'] = usage
    inbox = save.get('inbox')
    if isinstance(inbox, list):
        out['inbox'] = [{key: item[key] for key in ('id', 'from') if key in item}
                        for item in inbox if isinstance(item, dict) and isinstance(item.get('id'), str)]
    groups = save.get('groups')
    if isinstance(groups, list):
        out['groups'] = len(groups)


def proc_facts(path):
    """Read facts from one proc folder; missing facts are omitted and an unreadable save is flagged."""
    out = {}
    state = _read_lines(os.path.join(path, 'state'), first_only=True)
    if state and state[0]:
        out['state'] = state[0]
    meta, _ = _read_object(os.path.join(path, 'meta.json'))
    if isinstance(meta.get('ext'), list):
        out['ext'] = meta['ext']
    agent = os.path.join(path, 'agent')
    status = _read_lines(os.path.join(agent, 'status'))
    if status and status[0]:
        out['agent'], out['notes'] = status[0], status[1:]
    _saved_facts(os.path.join(agent, 'save.json'), out)
    eca = os.path.join(path, 'eca')
    session, _ = _read_object(os.path.join(eca, 'session.json'))
    for key in ('cli', 'session'):
        if isinstance(session.get(key), str) and session[key]:
            out['eca_' + key] = session[key]
    if os.path.exists(os.path.join(eca, 'busy')):
        out['eca_busy'] = True
    if os.path.exists(os.path.join(eca, 'a2a', 'waiting')):
        out['eca_screen_wait'] = True
    turn = _last_usage(os.path.join(eca, 'usage.jsonl'))
    if isinstance(turn.get('cli'), dict):
        out['cli_turn'] = turn['cli']
        if isinstance(turn.get('at'), str) and turn['at']:
            out['cli_turn_at'] = turn['at']
    if os.path.isdir(os.path.join(path, 'kernel', 'procs')):
        out['is_kernel'] = True
    return out


def _file_rows(procs):
    try:
        return [{'id': name, 'from_files': True} for name in sorted(os.listdir(procs))
                if os.path.isdir(os.path.join(procs, name))]
    except OSError:
        return []


def walk(kernel, depth=None, timeout=DEFAULT_TIMEOUT, errors=None):
    """List proc rows parent first to max depth (top procs at 0), using files when a listing fails.

    A nested listing error appears on the nested kernel's row. If errors is a list, append the top endpoint's listing error to it on failure.
    """
    rows = []

    def visit(endpoint, level, parent, ancestors):
        real = os.path.realpath(endpoint)
        if real in ancestors:
            return
        ancestors = ancestors | {real}
        procs = os.path.join(endpoint, 'kernel', 'procs')
        listing, err = ls(endpoint, timeout=timeout)
        if err is not None:
            if parent is not None:
                parent['ls_error'] = err
            elif isinstance(errors, list):
                errors.append(err)
            listing = _file_rows(procs)
        for item in listing:
            path = os.path.join(procs, item['id'])
            row = {**item, **proc_facts(path), 'kernel': endpoint, 'path': path, 'depth': level}
            rows.append(row)
            if row.get('is_kernel') and row.get('status') == 'running' and (depth is None or level < depth):
                visit(path, level + 1, row, ancestors)

    visit(os.fspath(kernel), 0, None, set())
    return rows


def row_waits(row):
    """Return wait facts from the row's status notes and eca screen marker, in that order."""
    waits = []
    for line in row.get('notes', ()):
        label, sep, _ = line.partition(':')
        if sep and label in WAIT_NOTES:
            waits.append({'on': WAIT_NOTES[label], 'src': 'status'})
    if row.get('eca_screen_wait'):
        waits.append({'on': 'screen', 'src': 'screen'})
    return waits


def row_spent(row):
    """Return saved numeric usage and the separate CLI turn cost, or None without saved usage."""
    usage = row.get('usage')
    if not isinstance(usage, dict):
        return None
    spent = {key: value for key, value in usage.items() if type(value) in (int, float)}
    spent['src'] = 'agent'
    turn = row.get('cli_turn')
    if isinstance(turn, dict) and 'total_cost_usd' in turn:
        spent['cli_turn_usd'] = turn['total_cost_usd']
    return spent
