# llmkused.py: the used readings of the llm kernel's limits (calls, in, out, sec), summed from the ledger files D/ledger/<UTC date> (llmksend.ledger).
# "Judging" in aos-spec/impl/std/limit; "Readings of the llm kernel" in aos-spec/llm/kernel/impl. Each file is read on from where it was read last.
import json, os, time

from aos_limit import num
from llmkbase import DAY_RE


class UsedMixin:
    """Limits' ledger readings; wants self.ledger_dir, self.run_t, self.lock, self.cache."""

    def used(self, row, who, now):
        d = self.ledger_dir
        names = [time.strftime('%Y-%m-%d', time.gmtime(now))] if row['per'] == 'day' else \
            [n for n in (os.listdir(d) if os.path.isdir(d) else ()) if DAY_RE.match(n) and (row['per'] == 'total' or n >= self.run_t[:10])]
        k = {'calls': 0, 'in': 1, 'out': 2, 'sec': 3}[row['cost']]
        part = 'run' if row['per'] == 'run' else 'all'
        total = 0
        with self.lock:
            for n in names:
                for (m, f), v in self.sums(n)[part].items():
                    if ('model' not in row or m == row['model']) and (who is None or f == who):
                        total += v[k]
        return total

    def sums(self, name):
        """cv: self.lock. One ledger file's sums by (model, from), read on from where it was read last."""
        p = os.path.join(self.ledger_dir, name)
        try:
            st = os.stat(p)
        except OSError:
            self.cache.pop(name, None)
            return {'all': {}, 'run': {}}
        c = self.cache.get(name)
        if c is None or c['ino'] != st.st_ino or st.st_size < c['off']:
            c = self.cache[name] = {'ino': st.st_ino, 'off': 0, 'all': {}, 'run': {}}
        if st.st_size > c['off']:
            with open(p, 'rb') as fh:
                fh.seek(c['off'])
                data = fh.read(st.st_size - c['off'])
            end = data.rfind(b'\n') + 1          # a line still being written is read next time
            c['off'] += end
            for x in data[:end].splitlines():
                self.add_line(c, x)
        return c

    def add_line(self, c, x):
        try:
            d = json.loads(x)
        except (ValueError, RecursionError):
            return
        ok = lambda v: v is None or (isinstance(v, int) and not isinstance(v, bool) and v >= 0)
        if not (isinstance(d, dict) and isinstance(d.get('model'), str) and isinstance(d.get('from'), str)
                and ok(d.get('in')) and ok(d.get('out'))):
            return                               # the lines llm tokens skips are skipped here too
        v = (0 if d.get('sent') is False else 1, d['in'] or 0,      # calls: the ones sent (a line that does not say counts)
             d['out'] or 0, d['sec'] if num(d.get('sec')) else 0)
        parts = ['all'] + (['run'] if isinstance(d.get('t'), str) and d['t'] >= self.run_t else [])
        for part in parts:
            k = (d['model'], d['from'])
            c[part][k] = [a + b for a, b in zip(c[part].get(k, (0, 0, 0, 0)), v)]
