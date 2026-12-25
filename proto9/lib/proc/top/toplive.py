# toplive.py: the full-screen view of aos-top --live: a tree that refreshes itself, with the CPU and memory of what runs below each proc.
"""It only reads. The tree is drawn here; topview.py draws the views of records, topmenu.py the menus, topdata.py and topuse.py
ask and read, the first on a thread: a slow kernel holds up no key."""
import curses
import locale
import os
import threading
import time

import topuse
from topdata import OLD, TREE_EVERY as EVERY, Machine, Tree
from topfmt import age, fit, load, size
from topmenu import COLUMNS, KEYS, KINDS, SORTS, VIEWS, Menus, load_settings
from topview import Records

SCREEN = 2.0      # seconds between two looks at what needs no kernel: the tools in use, the machine, the ages


class View(Records, Menus):
    def __init__(self, scr, a, kernel, top):
        self.scr, self.kernel, self.saved = scr, kernel, load_settings()
        self.kinds = set(self.saved.get('kinds') or KINDS)
        self.columns = self.saved.get('columns') or [c for c in COLUMNS if COLUMNS[c][3]]
        self.sort = self.saved.get('sort') or 'tree'
        self.hidden, self.folded = set(self.saved.get('hidden', ())), set(self.saved.get('folded', ()))
        self.under = a.under
        self.uses = set(self.saved.get('uses', topuse.SOURCES))
        self.by = self.saved.get('by', 'tree')
        self.lost = ''
        if a.view:
            self.apply(self.saved.get('views', {}).get(a.view, {}))
            self.lost = '' if a.view in self.saved.get('views', {}) else f'no saved view {a.view!r}'
        self.kinds, self.columns, self.sort = set(a.only or self.kinds), a.columns or self.columns, a.sort or self.sort
        self.uses, self.by = set(a.uses or self.uses), a.by or ('tree' if a.only or a.columns or a.sort else self.by)      # those three are the tree's
        self.records, self.names, self.index = [], {}, 0
        self.busy_only, self.text, self.at, self.first, self.say = False, '', None, 0, self.lost
        self.wake, self.machine, self.doing = threading.Event(), Machine(), topuse.Doing()
        self.tree = Tree(kernel, top, a.delay, self.wake)
        self.rows, self.shown, self.got = [], [], None
        self.tree.day_too = self.by != 'tree'
        curses.use_default_colors()
        for n, colour in enumerate((curses.COLOR_GREEN, curses.COLOR_CYAN, curses.COLOR_RED, curses.COLOR_YELLOW, curses.COLOR_BLUE), 1):
            curses.init_pair(n, colour, -1)
        curses.init_pair(6, curses.COLOR_BLACK, curses.COLOR_GREEN)
        curses.init_pair(7, curses.COLOR_BLACK, curses.COLOR_CYAN)
        curses.curs_set(0)

    def rel(self, row):
        return os.path.relpath(row['path'], self.kernel).replace('kernel/procs/', '')

    def put(self, y, x, text, attr=0, width=None):
        rows, cols = self.scr.getmaxyx()
        room = cols - x - (y == rows - 1)      # the last cell of the last line cannot be written
        if 0 <= y < rows and room > 0:
            try:
                self.scr.addstr(y, x, fit(text, min(width or room, room)), attr)
            except curses.error:
                pass

    def look(self):
        got = self.tree.got
        self.machine.look()
        if got:
            self.got, self.rows = got, got['rows']
            seen = self.doing.records(self.rows)
            for row in self.rows:
                row['now'] = None
            by_path = {r['path']: r for r in self.rows}
            for r in seen:      # the tree has room for one: the last begun
                old = by_path[r['who']]['now']
                by_path[r['who']]['now'] = r if old is None or (r['since'] or 0) >= (old['since'] or 0) else old
            self.records = seen + got['records']

    def value(self, row, col):
        """What a column shows and sorts by: a kernel's total when kernels are to be seen, else its own."""
        if col in ('cpu', 'mem', 'in', 'out', 'rate'):
            return row['all'][col] if self.total(row) else row.get(col)
        if col == 'for':
            return time.time() - row['since_at'] if row.get('since_at') and row.get('agent') else None
        return {'name': row['id'], 'agent': (row['busy'], row.get('agent') or '')}.get(col, str(row.get(col, '-')))

    def total(self, row):
        return 'kernel' in row['kinds'] and 'kernel' in self.kinds

    def part(self, row, col):
        """'+' where some of what the column shows was not told: it is at least this."""
        return '+' if col in (row['all'] if self.total(row) or not row['kernel'] else row)['short'] else ''

    def cell(self, row, col):
        v = self.value(row, col)
        if col == 'agent':
            word = ('busy' if row['busy'] else row['agent']) if row.get('agent') else ''
            some = f"{row['all']['busy']}/{row['all']['agents']}{self.part(row, 'agents')}".replace('0/0+', '')      # nothing told is no zero
            return (f'{word} {some}'.strip() if self.total(row) else word) or '-'
        if col == 'cpu':
            return '-' if v is None else (f'{v:.1f}' if v < 1000 else f'{v:.0f}') + self.part(row, col)
        if col == 'mem':
            return '-' if v is None else size(v, 1024) + self.part(row, col)
        if col == 'waits':
            return ','.join(w['on'] for w in row['waits']) or '-'
        if col == 'goal':
            return ' '.join(str(x) for x in ((row.get('goal') or {}).get('status'), (row.get('goal') or {}).get('text')) if x) or '-'
        if col == 'now':
            r = row['now']
            if not r or not r['since']:
                return r['what'] if r else '-'
            took = age(time.time() - r['since'])
            return r['what'][:COLUMNS[col][1] - 1 - len(took)].strip() + ' ' + took
        if col == 'cli':
            return row.get('eca_cli') or '-'
        if col == 'for':
            return '-' if v is None else age(v)
        return size(v) if col in ('in', 'out', 'rate') else '-' if v is None else str(v)

    def choose(self):
        """The rows to show, each with its indent below the nearest shown row above it."""
        out, above, skip, inside, folded = [], [], None, None, False
        flat = self.sort != 'tree'
        for row in self.rows:
            depth, rel = row['depth'], self.rel(row)
            skip = None if skip is not None and depth <= skip else skip
            if skip is not None and not (folded and row.get('hole')):      # a fold does not hide that something is not told
                continue
            if rel in self.hidden and not self.under:
                skip, folded = depth, False
                continue
            if inside is not None and depth <= inside:
                inside = None
            if self.under and inside is None and (row['id'] in self.under or rel in self.under):
                inside = depth
            if not flat and rel in self.folded and not self.text:
                skip, folded = depth, True
            if self.under and inside is None or not row.get('hole') and (not self.kinds.intersection(row['kinds']) or self.busy_only and not row['busy']) \
                    or self.text.lower() not in rel.lower():
                continue
            while above and above[-1] >= depth:
                above.pop()
            row['indent'] = 0 if flat else len(above)
            above.append(depth)
            out.append(row)
        if flat:
            key = (lambda r: r['id']) if self.sort in ('name', 'status') else lambda r: (self.value(r, self.sort) is not None, self.value(r, self.sort) or 0)
            if self.sort == 'agent':
                key = lambda r: (r['busy'], bool(r.get('agent')), r['all']['busy'])      # noqa: E731
            out.sort(key=key, reverse=self.sort not in ('name', 'status'))
            if self.sort == 'status':
                out.sort(key=lambda r: str(r.get('status')))
        self.shown = out

    def bar(self, y, name, part, text, width):
        full = max(0, width - 7 - len(text))
        self.put(y, 0, f' {name}[', curses.color_pair(2), 5)
        n = round(max(0, min(1, part)) * full)
        self.put(y, 5, '|' * n, curses.color_pair(3 if part > .9 else 4 if part > .7 else 1), n or 1)
        self.put(y, 5 + full, text + ']', curses.A_BOLD, len(text) + 1)

    def draw(self):
        self.scr.erase()
        rows, cols = self.scr.getmaxyx()
        m, wide, y = self.machine.got, cols >= 84, 0
        half = min(cols // 2 - 1, 48) if wide else max(24, cols - 1)
        if m and rows > 9:
            top = self.rows[0]['all'] if self.rows else {}
            self.bar(0, 'CPU', m.get('cpu', 0), f"{m.get('cpu', 0) * 100:.0f}%", half)
            self.bar(1, 'Mem', m['used'] / m['total'], f"{size(m['used'], 1024)}/{size(m['total'], 1024)}", half)
            y = 3 if wide else 4
            if top:
                kernels = sum('kernel' in r['kinds'] for r in self.rows)
                agents, slots = f"Agents: {top['busy']} busy of {top['agents']}{self.part(self.rows[0], 'agents')}", f"Slots: {self.got['slots'] or '-'}"
                tree = 'Tree: CPU {}  Mem {}'.format(*load(top))
                texts = [(0, half + 1, f"{tree}  {sum('hole' not in r for r in self.rows)} rows, {kernels} kernels", 0), (2, 1, agents, curses.A_BOLD | curses.color_pair(1)), (2, half + 1, slots, 0),
                         (1, half + 1, f"Load: {' '.join(f'{x:.2f}' for x in m['load'])}  {os.cpu_count()} cores", 0)]
                for row, x, text, attr in texts if wide else [(2, 1, agents, texts[1][3]), (2, 27, tree, 0), (3, 1, slots, 0)]:
                    self.put(row, x, text, attr)
        seeing = [f'only {"+".join(sorted(self.kinds))}' if len(self.kinds) < len(KINDS) else '', 'busy' if self.busy_only else '', f'/{self.text}' if self.text else '',
                  f'under {",".join(self.under)}' if self.under else f'{len(self.hidden)} subtrees hidden' if self.hidden else '',
                  f'sort {self.sort}' if self.sort != 'tree' and self.by == 'tree' else '']
        if self.by != 'tree':
            some = '' if len(self.uses) == len(topuse.SOURCES) else ', '.join(u for u in topuse.SOURCES if u in self.uses)
            seeing[0] = f'by {self.by}' + (f', only {some}' if some else '')
        error = self.got and self.got['error']
        old = time.time() - self.got['at'] if self.got else 0
        line = self.say or ('Seeing: ' + ', '.join(x for x in seeing if x) if any(seeing) else '')
        late = old > 2 * self.tree.delay + 5
        if (error or late) and not self.say:
            line = f'! {error or "no news of the tree"}' + (f' (tree as of {age(old)} ago)' if late or error != OLD else '')
        self.put(y, 1, line or ('' if self.got else 'Reading the tree...'), curses.color_pair(3 if line.startswith('!') else 4))
        y += 1
        about = self.draw_records(y, rows, cols) if self.by != 'tree' else self.draw_tree(y, rows, cols)
        if about and rows > 6:
            self.put(rows - 2, 0, ' ' + about, curses.A_DIM)
        self.put(rows - 1, 0, KEYS if cols >= 100 else 'h Help  v View  s Setup  / Filter  a Busy  q Quit', curses.color_pair(7))
        self.scr.refresh()

    def draw_tree(self, y, rows, cols):
        """The table of procs from line y on; -> the path of the cursor's row."""
        self.choose()
        columns = [c for c in COLUMNS if c in self.columns]
        need = max([4] + [2 * r['indent'] + 2 + len(r['id']) for r in self.shown])
        while columns and min(need, 16) + sum(COLUMNS[c][1] + 1 for c in columns) > cols:
            columns.pop()      # a small window loses the columns at the right
        name = max(4, min(need, cols - sum(COLUMNS[c][1] + 1 for c in columns)))
        self.put(y, 0, 'NAME', curses.color_pair(6))
        x = name + 1
        for c in columns:
            title, width, right, *_ = COLUMNS[c]
            self.put(y, x, fit(title, width, right), curses.color_pair(7 if c == self.sort else 6), width)
            x += width + 1
        body = max(1, rows - y - 3)
        paths = [r['path'] for r in self.shown]
        at = paths.index(self.at) if self.at in paths else min(self.index, max(0, len(paths) - 1))
        self.index, self.at, self.body = at, paths[at] if paths else None, body
        self.first = max(0, min(max(min(self.first, at), at - body + 1), len(paths) - body))
        for n, row in enumerate(self.shown[self.first:self.first + body], self.first):
            self.line(y + 1 + n - self.first, row, columns, name, n == at)
        return self.at

    def line(self, y, row, columns, name, here):
        kernel, stopped = 'kernel' in row['kinds'], row.get('status') != 'running'
        attr = curses.color_pair(7) if here else 0
        if row.get('hole'):
            return self.put(y, 0, '  ' * row['indent'] + '  ! ' + row['hole'], attr or curses.color_pair(3))
        mark = '+ ' if self.sort == 'tree' and self.rel(row) in self.folded else '  '
        if here:
            self.put(y, 0, '', attr)
        self.put(y, 0, '  ' * row['indent'] + (mark if kernel else '  ') + row['id'], attr or (curses.color_pair(5) | curses.A_BOLD if kernel else 0), name)
        x = name + 1
        for c in columns:
            _, width, right, *_ = COLUMNS[c]
            text = self.cell(row, c)
            tint = curses.color_pair(3) if c == 'status' and stopped else curses.color_pair(1) | curses.A_BOLD if c == 'agent' and row['busy'] else \
                curses.A_DIM if text in ('-', '0', '0.0') else 0
            self.put(y, x, fit(text, width, right), attr or tint, width)
            x += width + 1

    def key(self, key):
        """False to leave."""
        n = len(self.shown)
        moves = {curses.KEY_UP: -1, curses.KEY_DOWN: 1, curses.KEY_PPAGE: -self.body, curses.KEY_NPAGE: self.body, curses.KEY_HOME: -n, curses.KEY_END: n}
        char = chr(key) if 0 < key < 256 else ''
        row = self.shown[self.index] if self.shown and self.by == 'tree' else None
        self.say = ''
        if char == 'q' or key == curses.KEY_F10:
            return False
        if key in moves and n:
            there = self.shown[max(0, min(n - 1, self.index + moves[key]))]
            self.at = there['path'] if self.by == 'tree' else str(there['key'])
        elif char in ('v', '\t'):
            self.by = list(VIEWS)[(list(VIEWS).index(self.by) + 1) % len(VIEWS)]
            self.keep(by=self.by)
            self.turned()
        elif char == 'V':
            self.pick_view()
        elif char == 'w':
            self.save_view()
        elif char in ('s', 'S') or key == curses.KEY_F2:
            self.setup()
        elif char in ('h', '?') or key == curses.KEY_F1:
            self.help()
        elif char == '/' or key == curses.KEY_F4:
            self.ask('Filter: ', self.text, lambda text: setattr(self, 'text', text))
        elif key == 27:
            self.text = ''
        elif char == 'k' and self.by != 'tree':
            self.by, self.kinds = 'tree', {'kernel'}
            self.turned()
        elif char == 'k':
            self.kinds = set(KINDS) if self.kinds == {'kernel'} else {'kernel'}
        elif char == 'a':
            self.busy_only = not self.busy_only
        elif char in ('-', '+'):
            self.folded = {self.rel(r) for r in self.rows[1:] if r.get('is_kernel')} if char == '-' else set()
            self.keep(folded=sorted(self.folded))
        elif row and row.get('is_kernel') and (char == ' ' or key in (curses.KEY_LEFT, curses.KEY_RIGHT)):
            rel = self.rel(row)
            fold = key == curses.KEY_LEFT or char == ' ' and rel not in self.folded
            self.folded = self.folded | {rel} if fold else self.folded - {rel}
            self.keep(folded=sorted(self.folded))
        elif char in ('<', '>') or key == curses.KEY_F6 or char == 't' or key == curses.KEY_F5:
            can = [s for s in SORTS if s in ('tree', 'name') or s in self.columns]
            now = can.index(self.sort) if self.sort in can else 0
            self.sort = 'tree' if char == 't' or key == curses.KEY_F5 else can[(now + (-1 if char == '<' else 1)) % len(can)]
            self.keep(sort=self.sort)
        elif char == 'r':
            self.tree.now.set()
        return True

    def run(self):
        self.tree.start()
        due = 0
        while True:
            if time.monotonic() >= due or self.wake.is_set():
                self.wake.clear()
                self.look()
                due = time.monotonic() + (SCREEN if self.rows else .1)
            self.draw()
            self.scr.timeout(max(1, int((due - time.monotonic()) * 1000)))
            key = self.scr.getch()
            if key != -1 and key != curses.KEY_RESIZE and not self.key(key):
                return


def main(a, kernel, top):
    locale.setlocale(locale.LC_ALL, '')
    os.environ.setdefault('ESCDELAY', '25')
    try:
        curses.wrapper(lambda scr: View(scr, a, kernel, top).run())
    except KeyboardInterrupt:
        pass
    except curses.error as e:
        print(f'error: aos-top: --live needs a terminal: {e}', file=top.sys.stderr)
        return top.NO_ANSWER
    return top.OK
