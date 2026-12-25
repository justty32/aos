# ecakjudge.py: judging one caller of take on the limit table -- the readings running, mem and cpu, and the verdict.
# "Judging" in aos-spec/impl/std/limit (refuse first, then wait; warn only logs; a held reading counts this caller too;
# exactly max is allowed); the readings and the keys "cli", "how" in "Readings of the eca kernel" and "When the eca kernel judges" in aos-spec/agent/eca/kernel/impl.
# An entry is a dict of the queue (ecakturn): its cli, how, frm, and for a held one its last readings mem and cpu.
from ecaklimit import fmt


def label(i, row):
    more = ''.join(f' {k} {row[k]}' for k in ('cli', 'how') if k in row)
    return f'limit {i} ({row["cost"]} {row["who"]} {row["per"]}{more})'


def applies(row, e):
    """Does the row judge caller e: its kind, how, and who ("all", "each", or e's --from name)?"""
    return (row.get('cli', e['cli']) == e['cli'] and row.get('how', e['how']) == e['how']
            and row['who'] in ('all', 'each', e['frm']))


def counted(row, x, e):
    """Is the held slot x counted by the row when judging e: same kind and how as the row asks; "each" and a name
    count only the slots of e's --from name."""
    return (row.get('cli', x['cli']) == x['cli'] and row.get('how', x['how']) == x['how']
            and (row['who'] == 'all' or x['frm'] == e['frm']))


def reading(row, e, held):
    """The row's reading for e: running = the slots held (orphans too) plus e; mem = bytes now, cpu = cores over the
    last interval, of the held slots that were measured (e has none yet)."""
    xs = [x for x in held if counted(row, x, e)]
    if row['cost'] == 'running':
        return len(xs) + 1
    return sum(x[row['cost']] or 0 for x in xs)


class Verdict:
    """action 'pass' | 'wait' | 'refuse'. line: the refusal's text. waits: [(number, row)] of the wait limits over (the
    first named in wait_text). warns: {label: log line} of the warn limits over."""

    def __init__(self, action, line='', waits=(), warns=None, wait_text=''):
        self.action, self.line, self.waits, self.warns, self.wait_text = action, line, list(waits), warns or {}, wait_text


def judge(rows, e, held):
    """One caller e on the table rows (a snapshot), held = the slots held now. The first refusing limit over, in file
    order, is named; else the first waiting one; else pass."""
    hit, waits, texts, warns = None, [], [], {}
    for i, row in enumerate(rows, 1):
        if row['then'] == 'kill' or not applies(row, e):      # kill: the memory of a CLI's scope (ecakmem), no caller's matter
            continue
        used = reading(row, e, held)
        if used <= row['max']:
            continue
        over = f'{label(i, row)}: used {fmt(used)}, max {fmt(row["max"])}'
        if row['then'] == 'warn':
            warns[label(i, row)] = f'warn: {over} (take {e["n"]} from {e["frm"]}, cli {e["cli"]})'
        elif row['then'] == 'refuse' and hit is None:
            hit = over
        elif row['then'] == 'wait':
            waits.append((i, row))
            texts.append(over)
    if hit:
        return Verdict('refuse', 'over ' + hit, warns=warns)
    if waits:
        return Verdict('wait', waits=waits, warns=warns, wait_text=texts[0])
    return Verdict('pass', warns=warns)


def blocks(row, e0, e):
    """An earlier caller e0 waits on row: does that keep e waiting too (first come, first given among those the row
    counts together)? The same row judges e, and for "each" both come from the same --from name."""
    return applies(row, e) and (row['who'] != 'each' or e0['frm'] == e['frm'])
