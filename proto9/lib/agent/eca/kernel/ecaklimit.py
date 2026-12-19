# ecaklimit.py: the eca kernel's limit table K/eca-kernel/limits.json -- reading and checking it, limit ls, limit set.
# "limits.json", "A broken table lets nothing through", "limit" in aos-spec/impl/std/limit; the readings and the two
# keys more ("cli", "how") in "eca-kernel limit" and "Readings of the eca kernel" in aos-spec/agent/eca/kernel/impl. Judging one caller on it is ecakjudge.
import json, os, tempfile, threading

from ecakbase import CLI_RE, HOWS

NAME = 'limits.json'
THEN = {'running': ('wait', 'refuse', 'warn'), 'mem': ('wait', 'warn'), 'cpu': ('wait', 'warn')}   # all held readings
KEYS = ('cost', 'who', 'per', 'max', 'then')
MORE = ('cli', 'how')          # ours: count only that kind of CLI, only turns or only screens
HELP_ROWS = [('ls', 'list the limits: number TAB the limit as one JSON line'),
             ('set <number> <max>', 'change one limit\'s "max" in limits.json; counts from the next judged caller')]


class Broken(Exception):
    """limits.json cannot be used: every take answers 1 with this text until it is fixed."""


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and v not in (float('inf'), float('-inf'))


def fmt(v):
    """A number as a refusal line shows it: 1000213, 0.5."""
    return str(int(v)) if float(v).is_integer() else repr(float(v))


def row_why(row):
    """'' when one row is well formed, else why not (English)."""
    if not isinstance(row, dict):
        return 'not a JSON object'
    extra = [k for k in row if k not in KEYS + MORE]
    missing = [k for k in KEYS if k not in row]
    if extra or missing:
        return (f'needs the keys {", ".join(KEYS)} (and may have {", ".join(MORE)})'
                + (f'; unknown: {", ".join(extra)}' if extra else '') + (f'; missing: {", ".join(missing)}' if missing else ''))
    if not isinstance(row['cost'], str) or row['cost'] not in THEN:
        return f'"cost" {json.dumps(row["cost"])} is not a reading measured here ({", ".join(THEN)})'
    if not isinstance(row['who'], str) or not row['who']:
        return '"who" must be "all", "each" or one name (as given with --from)'
    if row['cost'] != 'running' and row['who'] != 'all':
        return f'"who" of {row["cost"]} must be "all" (it is measured for all slots together)'
    if row['per'] != 'now':
        return f'"per" {json.dumps(row["per"])} does not fit {row["cost"]} (a held reading takes now)'
    if not num(row['max']) or row['max'] < 0:
        return '"max" must be a number, 0 or more'
    if row['cost'] == 'running' and row['max'] < 1:
        return '"max" of running must be at least 1'
    if row['then'] not in THEN[row['cost']]:
        return f'"then" {json.dumps(row["then"])} does not fit {row["cost"]} (it takes {" or ".join(THEN[row["cost"]])})'
    if 'cli' in row and not (isinstance(row['cli'], str) and CLI_RE.match(row['cli'])):
        return '"cli" must be one kind of CLI, a lowercase word (claude, codex, pi, agy)'
    if 'how' in row and row['how'] not in HOWS:
        return '"how" must be "turn" or "screen"'
    return ''


class Limits:
    """The limit table of K/eca-kernel (folder): read again at every judging, so a change counts from the next one."""

    def __init__(self, folder):
        self.path = os.path.join(folder, NAME)
        self.lock = threading.Lock()       # limit set

    def raw(self):
        """-> the parsed file (None when there is none); Broken when it cannot be read or is not JSON."""
        try:
            with open(self.path, encoding='utf-8') as fh:
                text = fh.read()
        except FileNotFoundError:
            return None
        except OSError as e:
            raise Broken(f'{self.path}: cannot read it ({e.strerror or e})')
        try:
            return json.loads(text, parse_constant=lambda c: float('nan'))
        except (ValueError, RecursionError) as e:
            raise Broken(f'{self.path}: not JSON ({e})')

    def table(self):
        """-> the limits in force, in file order ([] with no file); Broken with the file and the reason."""
        doc = self.raw()
        if doc is None:
            return []
        if not isinstance(doc, list):
            raise Broken(f'{self.path}: not a JSON array of limits')
        for i, row in enumerate(doc, 1):
            if why := row_why(row):
                raise Broken(f'{self.path}: limit {i}: {why}')
        return doc

    def snapshot(self):
        """-> table(), or the Broken it raised: one pass over the queue judges everyone on the same reading."""
        try:
            return self.table()
        except Broken as e:
            return e

    def ls_text(self):
        """limit ls: number TAB one JSON line; a broken table still answers, with "(broken: <why>)" last."""
        try:
            doc = self.raw()
        except Broken as e:
            return f'(broken: {e})\n'
        s = ''.join(f'{i}\t{json.dumps(r, ensure_ascii=False)}\n' for i, r in enumerate(doc if isinstance(doc, list) else [], 1))
        try:
            self.table()
        except Broken as e:
            s += f'(broken: {e})\n'
        return s

    def set_max(self, number, value):
        """limit set <number> <max> -> (exit code, text): 0 changed; 2 not numbers or not allowed (running below 1);
        1 no such limit, or the file cannot be read or written. Answered on a table broken elsewhere too."""
        if not (number.isascii() and number.isdigit() and int(number) >= 1):
            return 2, f'limit set: <number> is a limit\'s number from limit ls (1, 2, ...), not "{number}"'
        i = int(number)
        mx = next((f(value) for f in (int, float) if _is(f, value)), None)
        if mx is None or not num(mx) or mx < 0:
            return 2, f'limit set: <max> is a number, 0 or more, not "{value}"'
        with self.lock:
            try:
                doc = self.raw()
            except Broken as e:
                return 1, f'limit set: {e}; nothing changed'
            if not isinstance(doc, list) or not 1 <= i <= len(doc) or not isinstance(doc[i - 1], dict):
                n = len(doc) if isinstance(doc, list) else 0
                return 1, f'limit set: there is no limit {i} as a JSON object (the table has {n}); nothing changed'
            if doc[i - 1].get('cost') == 'running' and mx < 1:
                return 2, 'limit set: the max of running is at least 1; nothing changed'
            old, doc[i - 1]['max'] = doc[i - 1].get('max'), mx
            try:
                write_atomic(self.path, '[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False) for r in doc) + '\n]\n')
            except OSError as e:
                return 1, f'limit set: cannot write {self.path} ({e.strerror or e}); nothing changed'
        s = f'limit {i} max {fmt(mx)} (was {json.dumps(old)})\n'
        try:
            self.table()
        except Broken as e:
            s += f'(still broken: {e})\n'
        return 0, s


def _is(f, s):
    try:
        f(s)
        return True
    except ValueError:
        return False


def write_atomic(path, text):
    """Write the real file behind path (a link is followed and kept) through a temp file in its folder."""
    real = os.path.realpath(path)
    mode = os.stat(real).st_mode & 0o777 if os.path.exists(real) else 0o644
    fd, tmp = tempfile.mkstemp(prefix='.limits.', dir=os.path.dirname(real))
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as fh:
            fh.write(text)
        os.chmod(tmp, mode)
        os.replace(tmp, real)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
