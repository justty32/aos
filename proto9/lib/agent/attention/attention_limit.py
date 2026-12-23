# attention_limit.py: the limit table of one attention folder (limits.json): reading it, checking its form, judging one call against it.
# "limits.json", "Judging", "A broken table lets nothing through" in aos-spec/impl/std/limit; the readings are named in
# aos-spec/agent/attention. The shipped limits.json is used until FOLDER/limits.json is there, which replaces it whole.
# A reading is over when its value with this call counted is over max; exactly max is allowed. The used readings here grow
# by an amount known beforehand, except tr_chars, whose call adds 0 (measured only). Only refuse blocks; warn is told to
# the caller's ledger; wait is taken as refuse here (a place in the user's queue does not come back by itself soon).
import json
import os

from aos_limit import fmt  # a number as a refusal line shows it: aos-spec/impl/std/limit
from attention_std import Broken, HERE, read_json

NAME = 'limits.json'
KIND = {'chars': 'call', 'lines': 'call', 'waiting': 'held', 'asks': 'used', 'notes': 'used', 'high': 'used',
        'do': 'used', 'chars_used': 'used', 'tr_chars': 'used'}
PER = {'call': ('call',), 'held': ('now',), 'used': ('day', 'run', 'total')}
THEN = {'call': ('refuse', 'warn'), 'held': ('wait', 'refuse', 'warn'), 'used': ('refuse', 'warn')}
KEYS = ('cost', 'who', 'per', 'max', 'then')


def path_of(folder):
    own = os.path.join(folder, NAME) if folder else None
    return own if own and os.path.exists(own) else os.path.join(HERE, NAME)


def load(folder):
    """-> the limits in force, a list of dicts in file order; Broken when the table has the wrong form."""
    p = path_of(folder)
    doc = read_json(p, 'the limit table')
    if not isinstance(doc, list):
        raise Broken(f'{p}: the limit table is not a JSON array; nothing it governs is taken until it is fixed')
    for i, row in enumerate(doc, 1):
        why = row_why(row)
        if why:
            raise Broken(f'{p}: limit {i}: {why}; nothing it governs is taken until it is fixed')
    return doc


def row_why(row):
    if not isinstance(row, dict):
        return 'not a JSON object'
    extra = [k for k in row if k not in KEYS]
    if extra or any(k not in row for k in KEYS):
        return f'needs exactly the keys {", ".join(KEYS)}' + (f' (unknown: {", ".join(extra)})' if extra else '')
    kind = KIND.get(row['cost']) if isinstance(row['cost'], str) else None
    if kind is None:
        return f'"cost" {row["cost"]!r} is not a reading measured here ({", ".join(KIND)})'
    if not isinstance(row['who'], str) or not (row['who'] in ('all', 'each') or row['who'].startswith('/')):
        return '"who" must be "all", "each" or one absolute root'
    if row['per'] not in PER[kind]:
        return f'"per" {row["per"]!r} does not fit {row["cost"]} (a {kind} reading takes {" or ".join(PER[kind])})'
    if isinstance(row['max'], bool) or not isinstance(row['max'], (int, float)):
        return '"max" must be a number'
    if row['then'] not in THEN[kind]:
        return f'"then" {row["then"]!r} does not fit {row["cost"]} (a {kind} reading takes {" or ".join(THEN[kind])})'
    return ''


def lines(limits):
    """limit ls: one limit a line, its number, TAB, its JSON on one line."""
    return ''.join(f'{i}\t{json.dumps(r, ensure_ascii=False)}\n' for i, r in enumerate(limits, 1))


def name_of(i, row):
    return f'limit {i} ({row["cost"]} {row["who"] if row["who"] in ("all", "each") else "one"} {row["per"]})'


def judge(limits, who, value):
    """One call by `who` against every limit. value(row, who) -> (used, counted): what is measured already for that row
    and what this call adds (0 for tr_chars). -> (blocked, warned): blocked = the first refusing limit over, as
    (number, row, used, max) or None; warned = every warn limit over, the same tuples."""
    blocked, warned = None, []
    for i, row in enumerate(limits, 1):
        if row['who'].startswith('/') and row['who'] != who:
            continue
        used, add = value(row, who)
        total = used + add
        if total <= row['max']:
            continue
        if row['then'] == 'warn':
            warned.append((i, row, total, row['max']))
        elif blocked is None:
            blocked = (i, row, total, row['max'])
    return blocked, warned


def over_text(hit, resets=None):
    """The first line a blocked caller gets ("Blocked by a limit" in aos-spec/impl/std/limit)."""
    i, row, used, mx = hit
    who = row['who'] if row['who'] in ('all', 'each') else 'one'
    s = f'over limit {i} ({row["cost"]} {who} {row["per"]}): used {fmt(used)}, max {fmt(mx)}'
    return s + (f', resets {resets}' if resets and row['per'] == 'day' else '')
