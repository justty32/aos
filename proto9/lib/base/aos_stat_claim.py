"""Select cost assessment values, match interfaces, and locate claim paths."""

import os


def part(assessment, when, fmt, event=None):
    """Return matching values at timing key when and optional event, or [] if absent; assume a valid assessment."""
    cost = assessment.get('cost', {})
    if when == 'event':
        events = cost.get('event', {})
        names = sorted(events) if event is None else (event,)
        return [events[n][fmt] for n in names if n in events and fmt in events[n]]
    values = cost.get(when, {}) if when in ('start', 'rate', 'run', 'overall') else {}
    return [values[fmt]] if fmt in values else []


def match(offered, managed):
    """Return shared format/via interfaces in offered order without repeats; assume valid interfaces."""
    remaining = {(item['format'], item['via']) for item in managed}
    result = []
    for item in offered:
        key = item['format'], item['via']
        if key in remaining:
            result.append(item)
            remaining.remove(key)
    return result


def limit_reading(row, used, cand=None):
    """Return the number for row's cost in used, plus cand's if supplied, or None for an absent or null reading."""
    key = row['cost']
    value = used.get(key)
    if value is None or cand is None:
        return value
    extra = cand.get(key)
    return None if extra is None else value + extra


def claim_path(path, is_dir):
    """Return the claim path for a directory or file path, without checking the filesystem."""
    if is_dir:
        return os.path.join(path, 'cost.json')
    folder, name = os.path.split(path)
    return os.path.join(folder, f'.{name}.cost.json')
