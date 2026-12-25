# timerlist.py: reads the timer list an agent keeps, X/agent/timer/list.json, and says why one that is there cannot be used.
# Read twice at a start: by the agent before it comes up (agenttimer), which does not start with a list it cannot read, and by
# the timer proc (timerproc), which also reads it when it alone is started again. The agent also asks here if there is anything to
# time (holds, from_source): without it no timer proc is started. Nothing here writes a file.
import json, os


def path(X):
    """The list of the agent X."""
    return os.path.join(X, 'agent', 'timer', 'list.json')


def source(S):
    """The timers of the source folder S ("Timers from the source" in aos-spec/agent/timer)."""
    return os.path.join(S, 'agent', 'timer', 'timers.json')


def holds(X):
    """The kept list of X holds a timer, or cannot be read (the timer proc says why)."""
    try:
        d = read(path(X))
    except ValueError:
        return True
    return bool(d and d['timers'])


def from_source(S):
    """S has a file of timers, one that cannot be read included (the timer proc says why)."""
    try:
        os.stat(source(S))
    except FileNotFoundError:
        return False
    except (OSError, ValueError):
        pass
    return True


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


# what the clock and ls read of every timer; the other keys may be missing (last, cannot_call, source)
SHAPE = {'name': lambda v: isinstance(v, str) and v != '', 'next': _num, 'anchor': _num, 'timeout': _num,
         'period': lambda v: v is None or _num(v) and v > 0, 'sched': lambda v: isinstance(v, str),
         'missed': lambda v: v in ('once', 'skip'), 'target': lambda v: isinstance(v, str), 'stdin': lambda v: isinstance(v, str),
         'argv': lambda v: isinstance(v, list) and all(isinstance(w, str) for w in v)}


def read(p):
    """The list at p as a dict ("timers" is there, each with the keys of SHAPE), None when there is no file: nothing kept.
    ValueError (p and why, one line) for one that is there and cannot be read ("Carrying on after a new install" in aos-spec/proc/updatable)."""
    try:
        with open(p, encoding='utf-8') as fh:
            d = json.load(fh)
    except FileNotFoundError:
        return None
    except (OSError, ValueError, RecursionError) as e:
        raise ValueError(f'{p}: cannot be read ({e}); fix or remove it and start again') from None
    why = None
    if not isinstance(d, dict):
        why = 'not a JSON object'
    elif not isinstance(d.get('timers'), list):
        why = 'no array "timers"'
    elif not isinstance(d.get('n', 0), int):
        why = '"n" is not a whole number'
    elif not isinstance(d.get('removed', []), list) or not all(isinstance(x, str) for x in d.get('removed', [])):
        why = '"removed" is not an array of names'
    else:
        for i, t in enumerate(d['timers']):
            bad = next((k for k, ok in SHAPE.items() if k not in t or not ok(t[k])), None) if isinstance(t, dict) else 'object'
            if bad is not None:
                why = f'timer {i + 1} is not an object' if bad == 'object' else f'timer {i + 1} has no usable "{bad}"'
                break
    if why:
        raise ValueError(f'{p}: {why}; fix or remove it and start again')
    return d
