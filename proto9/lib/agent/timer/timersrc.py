# timersrc.py: applies the timers an agent's source folder carries (S/agent/timer/timers.json) to the timer proc's list at each start of the proc.
# File: a JSON object, name -> {"run": string | [words], "every"|"after"|"at": string (every, after: also a positive int),
# "missed": once|skip, "timeout": seconds > 0, "stdin": string, any other key ignored}. A timer added from it keeps its
# normalised definition as "source" in list.json: the same definition again leaves the timer alone (grid, next, last).
import json, math, os

import aos_json
import aos_lib as L
import aos_later
from timerclock import log
from timercmds import NAME_RE, DEFAULT_T

REL = os.path.join('agent', 'timer', 'timers.json')


def _keep(v, key):
    """v as it is, when it can be kept in list.json (UTF-8) and given to a program (no NUL): a JSON string may hold neither."""
    try:
        v.encode('utf-8')
    except UnicodeEncodeError:
        raise ValueError(f'"{key}" has half of a surrogate pair, which is not text') from None
    if '\0' in v:
        raise ValueError(f'"{key}" has a NUL character')
    return v


def _text(v, key):
    if isinstance(v, int) and not isinstance(v, bool) and v > 0 and key != 'at':
        return str(v)
    if isinstance(v, str) and v:
        return v
    raise ValueError(f'"{key}" must be a non-empty string' + ('' if key == 'at' else ' or a positive whole number'))


def normalise(e, folder):
    """One entry -> its definition (a dict); ValueError (with the reason) when it is not usable."""
    if not isinstance(e, dict):
        raise ValueError('the entry is not an object')
    run = e.get('run')
    if isinstance(run, str):
        try:
            words = aos_later.from_file(run, folder)
        except aos_later.CannotCall as x:
            raise ValueError(f'bad "run": {x}') from None
    elif isinstance(run, list) and run and all(isinstance(w, str) for w in run) and run[0]:
        words = list(run)
        if aos_later.word_kind(words[0]) is None and not words[0].startswith('/'):
            words[0] = os.path.normpath(os.path.join(folder, words[0]))
    else:
        raise ValueError('"run" is missing or is not a string or a non-empty array of strings')
    d = {'run': [_keep(w, 'run') for w in words]}
    for k in ('every', 'after', 'at'):
        d[k] = _text(e[k], k) if e.get(k) is not None else None
    d['missed'] = e.get('missed', 'once')
    if d['missed'] not in ('once', 'skip'):
        raise ValueError('"missed" must be "once" or "skip"')
    t = e.get('timeout', DEFAULT_T)
    if isinstance(t, bool) or not isinstance(t, (int, float)) or not 0 < t < math.inf:
        raise ValueError('"timeout" must be a number of seconds above 0')
    d['timeout'] = t
    d['stdin'] = e.get('stdin', '')
    if not isinstance(d['stdin'], str):
        raise ValueError('"stdin" must be a string')
    _keep(d['stdin'], 'stdin')
    return d


def _argv(name, d):
    a = ['--name', name, '-t', str(d['timeout']), '--missed', d['missed']]
    for k in ('every', 'after', 'at'):
        if d[k] is not None:
            a += ['--' + k, d[k]]
    return a + ['--'] + d['run']


def skipped(path, name, why):
    """The warning for an entry left out: one line of text that can be printed, whatever the file holds."""
    s = L.one_line(f'{path}: {json.dumps(name, ensure_ascii=False)} skipped: {why}')
    return s.encode('utf-8', 'backslashreplace').decode('utf-8')


def apply_source(T, S):
    """Apply S's timers.json to T's list ("by name"); -> the warnings (one line each). S empty: nothing is done."""
    if not S:
        return []
    path, there = os.path.join(S, REL), True
    folder = os.path.dirname(path)
    try:
        with open(path, encoding='utf-8') as fh:
            data = aos_json.load(fh)
        if not isinstance(data, dict):
            raise ValueError('not a JSON object')
    except FileNotFoundError:
        data, there = {}, False
    except (OSError, ValueError, RecursionError) as x:      # RecursionError: nested too deep
        return [f'{path}: not read, the timers are left as they are: {x}']
    warns, done = [], set()
    with T.cv:
        if there:      # a name the file no longer has is forgotten ("Timers from the source"); a source away for one start forgets nothing
            T.removed &= set(data)
    for name, e in data.items():
        if name in T.removed:       # taken out with rm in this instance: not added, whatever the definition is now
            continue
        try:
            if not NAME_RE.fullmatch(name):
                raise ValueError('the name may have only letters, digits, _ and -')
            d = normalise(e, folder)
        except ValueError as x:
            warns.append(skipped(path, name, x))
            continue
        with T.cv:
            old = T.timers.get(name)
            if old is not None and old.get('source') == d:
                done.add(name)
                continue
            if old is not None:
                if 'source' not in old:
                    log(f'{name}: the timer added by hand is replaced by the one in {path}')
                del T.timers[name]
        try:
            rc, out = T.add(_argv(name, d), d['stdin'].encode('utf-8'), keep=False)
        except L.UsageError as x:
            rc, out = 2, str(x)
        if rc != 0:
            warns.append(skipped(path, name, out.replace('error: ', '', 1)))
            if old is not None and 'source' not in old:      # one added by hand stays when the file's cannot be added
                with T.cv:
                    T.timers[name] = old
            continue
        with T.cv:
            T.timers[name]['source'] = d
            done.add(name)
    with T.cv:
        for name in [n for n, t in T.timers.items() if 'source' in t and n not in done]:
            del T.timers[name]
        T.cv.notify_all()
    T.save()
    return warns
