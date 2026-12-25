# aos_limit.py: what the eca and llm kernels share of the limit table limits.json -- Broken, num, fmt, the key check of a row, the file read, checked, listed, changed.
# "limits.json", "A broken table lets nothing through", "limit" in aos-spec/impl/std/limit. A kernel subclasses LimitTable and gives row_why (its own readings and keys) and its few wordings.
import decimal, json, math, os, tempfile, threading

import aos_json

NAME = 'limits.json'
KEYS = ('cost', 'who', 'per', 'max', 'then')


class Broken(Exception):
    """limits.json cannot be used: every judged caller answers 1 with this text until it is fixed."""


def num(v):
    """A finite number: not a bool, NaN or inf (json reads Infinity and NaN too), nor an int too big for a float."""
    try:
        return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    except OverflowError:
        return False


def to_num(s):
    """A word as a finite number (limit set's <max>): a whole number or a decimal one; else None."""
    for f in (int, float):
        try:
            return f(s) if num(f(s)) else None
        except ValueError:
            pass
    return None


def fmt(v):
    """A number as a refusal line shows it: 1000213, 0.5 (never 1e+06), 0.00001 (never 1e-05)."""
    if float(v).is_integer():
        return str(int(v))
    s = repr(float(v))
    return format(decimal.Decimal(s), 'f') if 'e' in s else s


def keys_why(row, more):
    """'' when row is a JSON object with exactly the keys KEYS (and some of more), else why not (English)."""
    if not isinstance(row, dict):
        return 'not a JSON object'
    extra = [k for k in row if k not in KEYS + more]
    missing = [k for k in KEYS if k not in row]
    if extra or missing:
        return (f'needs the keys {", ".join(KEYS)} (and may have {", ".join(more)})'
                + (f'; unknown: {", ".join(extra)}' if extra else '') + (f'; missing: {", ".join(missing)}' if missing else ''))
    return ''


def write_atomic(path, text):
    """Write the real file behind path (a link is followed and kept) through a temp file in its folder."""
    real = os.path.realpath(path)
    mode = os.stat(real).st_mode & 0o777 if os.path.exists(real) else 0o644
    fd, tmp = tempfile.mkstemp(prefix='.limits.', dir=os.path.dirname(real))
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, real)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


class LimitTable:
    """The limit table in <folder>/limits.json, read again at every judging, so a change counts from the next one.
    A kernel gives row_why(row) -> '' or why not, and may change the wordings below (set_max's errors)."""
    NO_LIMIT = 'there is no limit {i} (the table has {n})'
    NOT_OBJ = None                 # a row that is no JSON object: this text, else NO_LIMIT
    RUN_ONE = 'the max of running is at least 1'
    READS_MAX = False              # True: own_max may take a <max> that is no number, so set_max reads the row before refusing one

    def __init__(self, folder):
        self.path = os.path.join(folder, NAME)
        self.lock = threading.Lock()       # limit set

    def row_why(self, row):
        raise NotImplementedError

    def own_max(self, row, value):
        """A row whose <max> (limit set's word value) is read its own way -> (the new "max", how to show it, why not or ''); None: a number."""
        return None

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
            return aos_json.loads(text, parse_constant=lambda c: float('nan'))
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
            if why := self.row_why(row):
                raise Broken(f'{self.path}: limit {i}: {why}')
        return doc

    def snapshot(self):
        """-> table(), or the Broken it raised: one pass judges everyone on the same reading."""
        try:
            return self.table()
        except Broken as e:
            return e

    def ls_text(self):
        """limit ls: number TAB one JSON line; a broken table still answers, the rows as far as the file parses, then "(broken: <why>)"."""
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
        """limit set <number> <max>: rewrite that row's "max" (a temp file renamed over the real one, one row a line).
        -> (exit code, text): 0 and one line; 2 when number or max is not a number or not allowed (running below 1);
        1 when there is no such row or the file cannot be read or written. A table broken elsewhere is rewritten too."""
        if not (number.isascii() and number.isdigit() and int(number) >= 1):
            return 2, f'limit set: <number> is a limit\'s number from limit ls (1, 2, ...), not "{number}"'
        i = int(number)
        mx = to_num(value)
        bad = (2, f'limit set: <max> is a number, 0 or more, not "{value}"') if mx is None or mx < 0 else None
        if bad and not self.READS_MAX:
            return bad
        with self.lock:
            try:
                doc = self.raw()
            except Broken as e:
                return bad or (1, f'limit set: {e}; nothing changed')
            n = len(doc) if isinstance(doc, list) else 0
            if not 1 <= i <= n or not (isinstance(doc[i - 1], dict) or self.NOT_OBJ):
                return bad or (1, 'limit set: ' + self.NO_LIMIT.format(i=i, n=n) + '; nothing changed')
            row = doc[i - 1]
            if not isinstance(row, dict):
                return bad or (1, 'limit set: ' + self.NOT_OBJ.format(i=i) + '; nothing changed')
            own = self.own_max(row, value)
            if own:
                mx, shown, why = own
                if why:
                    return 2, f'limit set: {why}; nothing changed'
            elif bad:
                return bad
            else:
                shown = fmt(mx)
                if row.get('cost') == 'running' and mx < 1:
                    return 2, f'limit set: {self.RUN_ONE}; nothing changed'
            old, row['max'] = row.get('max'), mx
            try:
                write_atomic(self.path, '[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False) for r in doc) + '\n]\n')
            except OSError as e:
                return 1, f'limit set: cannot write {self.path} ({e.strerror or e}); nothing changed'
        s = f'limit {i} max {shown} (was {json.dumps(old)})\n'
        try:
            self.table()
        except Broken as e:
            s += f'(still broken: {e})\n'
        return 0, s
