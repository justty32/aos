# ecakledger.py: the eca kernel's ledger K/eca-kernel/ledger/<UTC date> -- one JSON line a slot returned or a caller gone without one.
# "The ledger" in aos-spec/agent/eca/kernel/impl: keys t, from, cli, how, wait, sec, mem_peak, cpu_sec, rc, and "measured": false
# for a slot that was never measured; values not measured are null; append only, no content. A slot returned has rc
# null (K never learns how its CLI ended); a caller that left the line has sec and rc null; one refused has its exit
# code. A mixin of ecakpart.EcaPart (self.dir, self.ledger_lock, self.log).
import json, os, time

from ecakbase import iso, utc_day


class LedgerMixin:
    """The ledger (a mixin of ecakpart.EcaPart)."""

    def book(self, e, rc, now=None):
        """One line for entry e (outside self.cv: it is out of the queue, nobody else changes it now). A line that
        cannot be written is said in the log; the caller's answer goes on as before."""
        now = time.time() if now is None else now
        got = e['got']
        d = {'t': iso(now), 'from': e['frm'], 'cli': e['cli'], 'how': e['how'],
             'wait': round((got if got is not None else now) - e['t'], 3),
             'sec': round(now - got, 3) if got is not None else None,
             'mem_peak': e['peak'] if e['measured'] else None,
             'cpu_sec': round(e['usage'] / 1e6, 3) if e['measured'] and e['usage'] is not None else None, 'rc': rc}
        if got is not None and not e['measured']:
            d['measured'] = False
        ld = os.path.join(self.dir, 'ledger')
        try:
            with self.ledger_lock:
                os.makedirs(ld, exist_ok=True)
                fd = os.open(os.path.join(ld, utc_day(now)), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
                try:
                    os.write(fd, (json.dumps(d, ensure_ascii=False) + '\n').encode())
                finally:
                    os.close(fd)
        except OSError as x:
            self.log(f'warning: cannot write the ledger in {ld} ({x.strerror or x}); slot {e["n"]} is not booked')
