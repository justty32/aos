# llmkledger.py: the llm kernel's ledger -- one line a call in D/ledger/<UTC date>, and `llm tokens` that adds a day up.
# "tokens" in aos-spec/llm/kernel/tokens. A mixin of llmksend.SendMixin (self.dir, self.ledger_lock).
import json, os, time

import llmkstat
from aos_time import utc_iso
from llmkbase import utc_day


class LedgerMixin:
    # ----- the ledger (aos-spec/llm/kernel/tokens) -----
    def ledger(self, row, t0, usage, rc, sent=True):
        ok = isinstance(usage, dict) and all(isinstance(usage.get(k), int) and not isinstance(usage.get(k), bool)
                                             and usage[k] >= 0 for k in ('in', 'out'))
        now = time.time()
        d = {'t': utc_iso(now), 'from': row['from'], 'preset': row['preset'],
             'model': row['model'], 'in': usage['in'] if ok else None, 'out': usage['out'] if ok else None,
             'sec': round(now - t0, 3), 'rc': rc}
        for k in ('cache_read', 'cache_write') if ok else ():      # recorded only: nothing here reads them
            if type(usage.get(k)) is int and usage[k] >= 0:
                d[k] = usage[k]
        if not sent:
            d['sent'] = False      # never sent to a model: nothing was spent (no key: sent, or a line that does not say)
        ld = os.path.join(self.dir, 'ledger')
        with self.ledger_lock:
            fresh = not os.path.isdir(ld)
            os.makedirs(ld, exist_ok=True)
            if fresh:
                try:
                    os.unlink(os.path.join(self.dir, llmkstat.EPOCH_FILE))
                except OSError:
                    pass
                try:
                    llmkstat.renew(self.dir, '')
                except OSError:
                    pass  # readings makes the token when it next reads (aos-spec/llm/kernel/tokens "llm readings")
            elif not os.path.exists(os.path.join(ld, utc_day(now))):
                llmkstat.day_begins(self.dir, utc_day(now))
            fd = os.open(os.path.join(ld, utc_day(now)), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            try:
                os.write(fd, (json.dumps(d, ensure_ascii=False) + '\n').encode())
            finally:
                os.close(fd)

    def tokens(self, day):
        rows, bad = {}, 0
        try:
            with open(os.path.join(self.dir, 'ledger', day), encoding='utf-8', errors='replace') as fh:
                lines = fh.read().splitlines()
        except OSError:
            lines = []
        num = lambda v: v is None or (isinstance(v, int) and not isinstance(v, bool) and v >= 0)
        for x in lines:
            if not x.strip():
                continue
            try:
                d = json.loads(x)
            except (ValueError, RecursionError):
                d = None
            if not (isinstance(d, dict) and isinstance(d.get('model'), str) and isinstance(d.get('from'), str)
                    and num(d.get('in')) and num(d.get('out'))):
                bad += 1
                continue
            r = rows.setdefault((d['model'], d['from']), [0, 0, 0])
            r[0] += 1
            r[1] += d['in'] or 0
            r[2] += d['out'] or 0
        s = ''.join(f'{m}\t{f}\t{n}\t{i}\t{o}\n' for (m, f), (n, i, o) in sorted(rows.items()))
        if bad:
            s += f'({bad} bad lines skipped)\n'      # "llm tokens" in aos-spec/llm/kernel/tokens, word for word (1 too)
        tot = [sum(r[k] for r in rows.values()) for k in range(3)]
        return s + f'total\t-\t{tot[0]}\t{tot[1]}\t{tot[2]}\n'
