# attention_store.py: what one attention folder keeps on disk: the items (one file each), the ledger (one file a UTC day), its small state.
# "Where its things are" in aos-spec/agent/attention: FOLDER/items/<id>.json, FOLDER/ledger/<date>.jsonl,
# FOLDER/state.json (the next number, which letters and rounds were turned into items, which letters it sent, the
# totals of the readings). One process writes (the agent carrying attention); every write is a temp file and a rename,
# so a stop at any point leaves whole files and a start goes on from them.
import calendar
import json
import os
import time

OPEN = ('queued', 'shown')      # an item still waiting for the user
TOTALS = ('asks', 'notes', 'high', 'do', 'chars', 'chars_used', 'lines', 'terms', 'figures', 'options', 'answer_sec',
          'bad', 'tr_chars')


def now():
    return time.time()


def ts(t=None):
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(now() if t is None else t))


def parse_ts(s):
    """A UTC time as written by ts (or with a date only) -> seconds, None when it is not one."""

    for f in ('%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%dT%H:%MZ', '%Y-%m-%d'):
        try:
            return calendar.timegm(time.strptime(s, f))
        except (ValueError, TypeError):
            pass
    return None


def write_json(path, doc):
    tmp = os.path.join(os.path.dirname(path), '.' + os.path.basename(path) + '.tmp')
    with open(tmp, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False) + '\n')
    os.replace(tmp, path)


def read_json(path, default=None):
    try:
        with open(path, encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


class Store:
    """The files of one attention folder; items are kept in memory too, written through."""

    def __init__(self, folder):
        self.folder = folder
        self.idir, self.ldir = os.path.join(folder, 'items'), os.path.join(folder, 'ledger')
        os.makedirs(self.idir, exist_ok=True)
        os.makedirs(self.ldir, exist_ok=True)
        self.state = read_json(os.path.join(folder, 'state.json')) or {}
        for k, v in (('next', 1), ('mail', {}), ('talk', {}), ('sent', {}), ('held', {}), ('totals', {}),
                     ('copies', [])):
            self.state.setdefault(k, v)
        self.items = {}
        for f in sorted(os.listdir(self.idir)):
            if f.endswith('.json') and not f.startswith('.'):
                it = read_json(os.path.join(self.idir, f))
                if isinstance(it, dict) and it.get('id'):
                    self.items[it['id']] = it
        nums = [int(i[1:]) for i in self.items if i[1:].isdigit()]
        self.state['next'] = max([self.state['next']] + [n + 1 for n in nums])      # never a number twice, even with a lost state
        self.day_cache = (None, 0, [])

    def save_state(self):
        write_json(os.path.join(self.folder, 'state.json'), self.state)

    def new_id(self):
        n = self.state['next']
        self.state['next'] = n + 1
        self.save_state()
        return f'u{n}'

    def put(self, it):
        self.items[it['id']] = it
        write_json(os.path.join(self.idir, it['id'] + '.json'), it)

    def drop(self, iid):
        self.items.pop(iid, None)
        try:
            os.unlink(os.path.join(self.idir, iid + '.json'))
        except OSError:
            pass

    def get(self, iid):
        return self.items.get(iid)

    def all(self):
        return sorted(self.items.values(), key=lambda it: int(it['id'][1:]) if it['id'][1:].isdigit() else 0)

    def open_items(self, typ=None):
        return [it for it in self.all() if it['state'] in OPEN and (typ is None or it['type'] == typ)]

    # ----- the ledger: numbers and names only, never an item's words -----
    def ledger(self, ev, **kw):
        line = json.dumps(dict({'at': ts(), 'ev': ev}, **kw), ensure_ascii=False)
        with open(os.path.join(self.ldir, ts()[:10] + '.jsonl'), 'a', encoding='utf-8') as fh:
            fh.write(line + '\n')

    def day(self, date=None):
        """The ledger lines of one UTC day (today), read again only when the file grew."""
        date = date or ts()[:10]
        p = os.path.join(self.ldir, date + '.jsonl')
        try:
            size = os.path.getsize(p)
        except OSError:
            return []
        if self.day_cache[:2] != (date, size):
            rows = []
            with open(p, encoding='utf-8') as fh:
                for line in fh:
                    try:
                        rows.append(json.loads(line))
                    except ValueError:
                        pass
            self.day_cache = (date, size, rows)
        return self.day_cache[2]

    def days(self, n):
        """The ledger lines of the last n UTC days, oldest first."""
        out = []
        for k in range(n - 1, -1, -1):
            out += self.day(ts(now() - 86400 * k)[:10])
        return out

    def add_totals(self, **kw):
        t = self.state['totals']
        for k, v in kw.items():
            t[k] = t.get(k, 0) + v
        self.save_state()

    def totals(self):
        return {k: self.state['totals'].get(k, 0) for k in TOTALS}

    def prune(self, keep_items, keep_ledger):
        """Ended items older than keep_items days and ledger files older than keep_ledger days go."""
        t = now()
        for it in list(self.items.values()):
            end = parse_ts(it.get('ended') or '') if it['state'] not in OPEN else None
            if end is not None and t - end > keep_items * 86400:
                self.drop(it['id'])
        for f in os.listdir(self.ldir):
            d = parse_ts(f[:-6]) if f.endswith('.jsonl') else None
            if d is not None and t - d > (keep_ledger + 1) * 86400:
                os.unlink(os.path.join(self.ldir, f))
