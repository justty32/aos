# topmenu.py: aos-top --live's words and menus: the kinds, columns and views there are, the settings file, and the screens that tick and save them.
"""Menus is a mixin of toplive.View. What is ticked is kept in $XDG_CONFIG_HOME/aos/top.json (~/.config)."""
import curses
import json
import os

import topuse
from topdata import RATE_SPAN

VIEWS = {'tree': 'the procs, below each its own', 'resource': 'each limited thing, and who uses it', 'agent': 'each agent, and what it uses', 'kernel': 'each kernel, and what its procs use together'}
SAVED = ('by', 'kinds', 'columns', 'uses', 'hidden', 'sort')      # what a saved view is
KINDS = {'kernel': 'kernels, each with the total of all below it', 'agent': 'agents', 'proc': 'other procs'}
#          name: (title, width, right-aligned, shown by default, what it is)
COLUMNS = {
    'pid': ('PID', 8, True, False, 'pid of the proc on this machine'),
    'status': ('STATUS', 8, False, True, 'what its kernel says: running, stopped, ...'),
    'agent': ('AGENT', 10, False, True, 'busy or idle; on a kernel: busy/all agents below'),
    'for': ('FOR', 5, True, True, 'how long it has been busy or idle'),
    'cpu': ('CPU%', 6, True, True, 'CPU now, 100 = one core'),
    'mem': ('MEM', 6, True, True, 'memory of its processes, without files and shared pages'),
    'in': ('IN', 6, True, True, 'tokens in, as aos-top counts them'),
    'out': ('OUT', 6, True, True, 'tokens out'),
    'rate': ('TOK/m', 6, True, True, f'tokens a minute booked in the last {RATE_SPAN // 60} minutes, from when this view began'),
    'nproc': ('NPROC', 5, True, False, 'number of processes'),
    'cli': ('CLI', 7, False, False, "the CLI of an eca"),
    'now': ('NOW', 12, False, True, 'the tool or model call going on, and for how long'),
    'waits': ('WAITS', 7, False, False, 'what it waits for: llm, slot, screen, ...'),
    'goal': ('GOAL', 30, False, False, 'its goal'),
}
SORTS = ('tree', 'name', *(c for c in COLUMNS if c not in ('waits', 'goal', 'cli', 'now')))
KEYS = 'h Help  v View  s Setup  / Filter  k Kernels only  a Busy only  < > Sort  t Tree  w V Save  q Quit'
HELP = ['v or Tab                    next view: the tree, by resource, by agent, by kernel', 'w and V                     save what you see under a name, and open or delete a saved one',
        'Up Down PgUp PgDn Home End   move', 'Space, Left, Right          fold or open what is below a kernel', '- and +                     fold or open every kernel',
        'F2 or s                     tick kinds, uses, columns and subtrees to see (remembered)', 'k                           kernels only, and back',
        'a                           busy agents only, and back', '/ or F4                     show only names holding this text (Esc clears)',
        '< and >, F6                 sort by the column before or after',
        't or F5                     back to the tree order', 'r                           read the tree again now',
        'q or F10                    leave', '',
        'A kernel row is itself and all below it, so nested kernels overlap.',
        'Who holds a call or a slot is the name the caller gave itself. A saved view keeps the ticks.',
        'If kernels are not ticked, a proc that is both shows only its own use.', 'CPU% 100 is one core. A process is counted for one proc only.']


def settings_path():
    return os.path.join(os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config'), 'aos', 'top.json')


def load_settings():
    try:
        with open(settings_path(), encoding='utf-8') as fh:
            got = json.load(fh)
    except (OSError, ValueError, RecursionError):
        got = {}
    return checked(got if isinstance(got, dict) else {})


def checked(got, inside=False):
    """What can be used of settings, or (inside) of one saved view: a file from another version, or edited by hand, does no harm."""
    out = {}
    for key, allowed in (('kinds', KINDS), ('columns', COLUMNS), ('uses', topuse.SOURCES), ('hidden', None), ('folded', None)):
        if isinstance(got.get(key), list):
            out[key] = [x for x in got[key] if isinstance(x, str) and (allowed is None or x in allowed)]
    if got.get('sort') in SORTS:
        out['sort'] = got['sort']
    if got.get('by') in VIEWS:
        out['by'] = got['by']
    if isinstance(got.get('views'), dict) and not inside:
        out['views'] = {str(n): checked(v, True) for n, v in got['views'].items() if isinstance(v, dict)}
    return out


def save_settings(saved):
    path = settings_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(f'{path}.{os.getpid()}', 'w', encoding='utf-8') as fh:
            json.dump(saved, fh, indent=1)
        os.replace(f'{path}.{os.getpid()}', path)
        return None
    except OSError as e:
        return f'settings not kept: {e.strerror}'


class Menus:
    def keep(self, **what):
        self.saved.update(what)
        self.say = save_settings(self.saved) or ''

    def turned(self):
        """Another view: what it needs is asked at once."""
        self.tree.records_too = self.by != 'tree'
        self.at, self.index, self.first = None, 0, 0
        self.tree.now.set()

    def setup(self):
        """The menu with ticks: kinds, uses, columns, subtrees. Each tick holds at once and is remembered."""
        items = [('Kinds', k, KINDS[k]) for k in KINDS] + [('Uses', k, f'{k}: {v}') for k, v in topuse.SOURCES.items()] + [('Columns', c, f'{COLUMNS[c][0]}: {COLUMNS[c][4]}') for c in COLUMNS]
        items += [('Subtrees', self.rel(r), '  ' * (r['depth'] - 1) + r['id']) for r in self.rows[1:] if r.get('is_kernel')]
        at = 0
        while True:
            self.scr.erase()
            rows, _ = self.scr.getmaxyx()
            lines, spot = [], 0
            for n, (group, key, text) in enumerate(items):
                if not n or items[n - 1][0] != group:
                    lines.append((None, group))
                on = key in self.kinds if group == 'Kinds' else key in self.uses if group == 'Uses' else key in self.columns if group == 'Columns' else key not in self.hidden
                spot = len(lines) if n == at else spot
                lines.append((n, f"  [{'x' if on else ' '}] {text}"))
            body = max(1, rows - 2)
            first = max(0, min(spot - body // 2, len(lines) - body))
            self.put(0, 0, ' What to see', curses.color_pair(6))
            for y, (n, text) in enumerate(lines[first:first + body], 1):
                self.put(y, 0, text, curses.color_pair(7) if n == at else curses.A_BOLD | curses.color_pair(2) if n is None else 0)
            self.put(rows - 1, 0, 'Space tick  o only this one of its group  a all of the group  q Back', curses.color_pair(7))
            self.scr.refresh()
            key = self.scr.getch()
            if key in (27, ord('q'), curses.KEY_F10, curses.KEY_F2, 10, 13):
                return
            at = (at + (key == curses.KEY_DOWN) - (key == curses.KEY_UP)) % len(items)
            if key not in (ord(' '), ord('o'), ord('a')):
                continue
            group, name, _ = items[at]
            every = [k for g, k, _ in items if g == group]
            seen = self.kinds if group == 'Kinds' else self.uses if group == 'Uses' else set(self.columns) if group == 'Columns' else set(every) - self.hidden
            seen = set(every) if key == ord('a') else {name} if key == ord('o') else seen ^ {name}
            if group == 'Subtrees':
                ups = {'/'.join(name.split('/')[:n]) for n in range(1, name.count('/') + 1)}
                if name in seen:      # a subtree is seen only when those above it are
                    seen |= ups
                self.hidden = set(every) - seen
                self.under = None
                self.keep(hidden=sorted(self.hidden))
            elif group == 'Kinds':
                self.kinds = seen or set(KINDS)
                self.keep(kinds=sorted(self.kinds))
            elif group == 'Uses':
                self.uses = seen or set(topuse.SOURCES)
                self.keep(uses=sorted(self.uses))
            else:
                self.columns = [c for c in COLUMNS if c in seen]
                self.keep(columns=self.columns or ['status'])

    def help(self):
        self.scr.erase()
        for y, text in enumerate(['aos-top --live', '', *HELP, '', f'Settings: {settings_path()}', 'Any key goes back.']):
            self.put(y, 1, text)
        self.scr.refresh()
        self.scr.timeout(-1)
        self.scr.getch()

    def ask(self, prompt, text, each=None):
        """A line typed at the bottom; '' when Esc is pressed. each: called with the text after every key."""
        while True:
            self.draw()
            self.put(self.scr.getmaxyx()[0] - 1, 0, f'{prompt}{text}_   Enter keep  Esc clear', curses.color_pair(6))
            self.scr.timeout(1000)
            try:
                key = self.scr.get_wch()
            except curses.error:
                continue
            if key in ('\n', '\r', '\x1b'):
                text = '' if key == '\x1b' else text
            elif key in (curses.KEY_BACKSPACE, '\x7f', '\b'):
                text = text[:-1]
            elif isinstance(key, str) and key.isprintable():
                text += key
            if each:
                each(text)
            if key in ('\n', '\r', '\x1b'):
                return text.strip()

    # ----- views saved under a name -----
    def apply(self, view):
        """Take what a saved view says; what it does not say stays."""
        for key in SAVED:
            if key in view:
                setattr(self, key, set(view[key]) if key in ('kinds', 'uses', 'hidden') else view[key])

    def save_view(self):
        name = self.ask('Save this view as: ', '')
        if name:
            now = {k: sorted(v) if isinstance(v := getattr(self, k), set) else v for k in SAVED}
            self.keep(views={**self.saved.get('views', {}), name: now})
            self.say = self.say or f'Saved as {name}: V opens it, or aos-top --live --view {name}'

    def pick_view(self):
        views = self.saved.get('views', {})
        items = [(v, f'{v}: {w}', None) for v, w in VIEWS.items()] + [(None, f'{n} (saved)', n) for n in sorted(views)]
        at = 0
        while True:
            self.scr.erase()
            self.put(0, 0, ' Views', curses.color_pair(6))
            for y, (_, text, _) in enumerate(items, 1):
                self.put(y, 2, text, curses.color_pair(7) if y - 1 == at else 0)
            self.put(self.scr.getmaxyx()[0] - 1, 0, 'Enter open  d Delete a saved one  q Back', curses.color_pair(7))
            self.scr.refresh()
            self.scr.timeout(-1)
            key = self.scr.getch()
            by, _, saved = items[at]
            if key in (10, 13):
                self.apply(views[saved] if saved else {'by': by})
                return self.turned()
            if key == ord('d') and saved:
                views = {k: v for k, v in views.items() if k != saved}
                self.keep(views=views)
                del items[at]
            elif key in (27, ord('q')):
                return
            at = (at + (key == curses.KEY_DOWN) - (key == curses.KEY_UP)) % len(items)
