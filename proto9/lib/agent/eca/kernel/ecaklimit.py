# ecaklimit.py: the eca kernel's limit table K/eca-kernel/limits.json -- reading and checking it, limit ls, limit set.
# "limits.json", "A broken table lets nothing through", "limit" in aos-spec/impl/std/limit; the readings and the two
# keys more ("cli", "how") in "eca-kernel limit" and "Readings of the eca kernel" in aos-spec/agent/eca/kernel/impl. Judging one caller on it is ecakjudge.
# A row with "then": "kill" judges no caller: it is the memory limit of a CLI's scope, which eca-run reads itself (ecakmem),
# or with "who": "all" the limit on all of them together, which K gives its slice (ecaktotal).
import json, math

from aos_limit import NAME, Broken, LimitTable, fmt, keys_why, num      # the table itself: aos-spec/impl/std/limit
from ecakbase import CLI_RE, HOWS
from nslist import mem_bytes

THEN = {'running': ('wait', 'refuse', 'warn'), 'mem': ('wait', 'warn'), 'cpu': ('wait', 'warn')}   # all held readings
MORE = ('cli', 'how')          # ours: count only that kind of CLI, only turns or only screens
HELP_ROWS = [('ls', 'list the limits: number TAB the limit as one JSON line'),
             ('set <number> <max>', 'change one limit\'s "max" in limits.json; counts from the next judged caller; of a "kill" limit '
                                    '(memory of one CLI) a size like 16G, bytes, or null, from the next CLI started; with "who" "all" (memory of '
                                    'all together) at once: set below what is used now, the biggest programs are killed')]


def size(v):
    """A "max" of a kill row (positive bytes, or "<number>K|M|G") -> bytes, or None when it is not one."""
    try:
        return mem_bytes(v)
    except OverflowError:
        return None


def total(rows):
    """The limit on all ecas together: the smallest of the kill rows with "who": "all" -> (bytes, "max" as written), or
    (None, None): not set."""
    mx = min((r['max'] for r in rows if r['then'] == 'kill' and r['who'] == 'all'), key=lambda m: math.inf if m is None else size(m), default=None)
    return (None, None) if mx is None else (size(mx), mx)


def row_why(row):
    """'' when one row is well formed, else why not (English)."""
    if why := keys_why(row, MORE):
        return why
    if not isinstance(row['cost'], str) or row['cost'] not in THEN:
        return f'"cost" {json.dumps(row["cost"])} is not a reading measured here ({", ".join(THEN)})'
    if not isinstance(row['who'], str) or not row['who']:
        return '"who" must be "all", "each" or one name (as given with --from)'
    kill = row['cost'] == 'mem' and row['then'] == 'kill'
    if kill and row['who'] == 'all' and any(k in row for k in MORE):
        return 'a kill limit on all together counts every CLI: it takes no "cli" and no "how"'
    if not kill and row['cost'] != 'running' and row['who'] != 'all':
        return f'"who" of {row["cost"]} must be "all" (it is measured for all slots together)'
    if row['per'] != 'now':
        return f'"per" {json.dumps(row["per"])} does not fit {row["cost"]} (a held reading takes now)'
    if kill:
        if row['max'] is not None and size(row['max']) is None:
            return '"max" of a kill limit must be a size (bytes, 1 or more, or "8G", "512M", "1.5G") or null (no limit)'
    else:
        if not num(row['max']) or row['max'] < 0:
            return '"max" must be a number, 0 or more'
        if row['cost'] == 'running' and row['max'] < 1:
            return '"max" of running must be at least 1'
        if row['then'] not in THEN[row['cost']]:
            takes = THEN[row['cost']] + (('kill',) if row['cost'] == 'mem' else ())
            return f'"then" {json.dumps(row["then"])} does not fit {row["cost"]} (it takes {" or ".join(takes)})'
    if 'cli' in row and not (isinstance(row['cli'], str) and CLI_RE.match(row['cli'])):
        return '"cli" must be one kind of CLI, a lowercase word (claude, codex, pi, agy)'
    if 'how' in row and row['how'] not in HOWS:
        return '"how" must be "turn" or "screen"'
    return ''


class Limits(LimitTable):
    """The limit table of K/eca-kernel (folder): read again at every judging, so a change counts from the next one."""
    NO_LIMIT = 'there is no limit {i} as a JSON object (the table has {n})'

    READS_MAX = True

    def row_why(self, row):
        return row_why(row)

    def own_max(self, row, value):
        if row.get('cost') != 'mem' or row.get('then') != 'kill':
            return None
        if value == 'null':
            return None, value, ''
        try:
            mx = int(value) if value.isascii() and value.isdigit() else value
        except ValueError:      # more digits than int takes
            mx = None
        why = '' if size(mx) else f'<max> of a kill limit is a size like 16G or 512M, a number of bytes (1 or more) or null, not "{value}"'
        return mx, value, why
