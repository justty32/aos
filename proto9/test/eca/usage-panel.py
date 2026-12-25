# usage-panel.py: the cases of harness eca-usage-panel: ecaquota.measure / ready and ecausage over a fake screen whose panel changes with the time since Enter.
import time

import aos_path  # noqa: F401
import ecaquota as Q
import ecausage as U

RULE = '─' * 40
IDLE = f'{RULE}\n❯ \n{RULE}\n'
Q.TYPE_GAP = 0.05


def chk(name, got, want):
    if got == want:
        print(f'PASS {name}')
    else:
        print(f'FAIL {name}\n  want {want!r}\n  got  {got!r}')


def bar(title, pct):
    return f'  {title}\n  ████ {pct}% used\n  Resets 5pm\n\n'


ONE = 'Settings  Usage\n\n' + bar('Current session', 12)
TWO = ONE + bar('Current week', 34)


class Screen:
    """Stands for ecausage.capture / keys: the input box until Enter, then panel(seconds since Enter) until Escape."""

    def __init__(self, panel=None, still=IDLE):
        self.panel, self.still, self.keys_sent, self.entered = panel, still, [], None

    def capture(self, root, escapes):
        if self.entered is None:
            return 0, self.still
        return 0, self.panel(time.time() - self.entered)

    def keys(self, root, *k, literal=False):
        self.keys_sent += k
        if k == ('Enter',):
            self.entered = time.time()
        elif k == (U.COMMAND,):
            self.still = f'{RULE}\n❯ {U.COMMAND}\n{RULE}\n'
        elif k == ('Escape',):
            self.entered, self.still = None, IDLE
        return 0

    def use(self):
        U.capture, U.keys = self.capture, self.keys
        return self


def read(name, panel, wait, count, complete, why=None):
    """One measure: rc 0, `count` windows, complete and why, Escape the last key. -> the seconds it took."""
    s = Screen(panel).use()
    t = time.time()
    try:
        rc, got = Q.measure('/x', wait, lambda: False)
        wins = got if isinstance(got, list) else got['windows']
        more = got if isinstance(got, dict) else {}
        chk(f'{name}-windows', (rc, len(wins)), (0, count))
        chk(f'{name}-complete', (more.get('complete'), more.get('why')), (complete, why))
        chk(f'{name}-escape', s.keys_sent[-1], 'Escape')
    except Exception as e:
        chk(name, repr(e), 'no exception')
    return time.time() - t


read('refreshing', lambda t: ONE + 'Refreshing usage…\n' if t < 2 else TWO, 10, 2, True)
read('late-window', lambda t: ONE if t < 1 else TWO, 10, 2, True)
read('refreshing-forever', lambda t: ONE + 'Refreshing usage…\n', 2, 1, False, 'the panel was still refreshing after 2 s')
read('short-t', lambda t: TWO, 1, 2, False, 'the panel was still changing after 1 s')
read('redraw-last', lambda t: TWO if t < 0.8 else 'Settings  Usage\n\nLoading usage data…\n', 2, 2, False, 'the panel was still refreshing after 2 s')
took = read('partial', lambda t: TWO + 'Partial usage data\n', 10, 2, False, 'the panel says "Partial usage data"')
chk('partial-no-full-wait', took < 6, True)

s = Screen(lambda t: 'Settings  Usage\n\nLoading usage data…\n').use()
rc, got = Q.measure('/x', 2, lambda: False)
chk('loading-forever', (rc, s.keys_sent[-1]), (4, 'Escape'))

for used, left in ((37, 63), (100, 0), (37.3, 62.7), (104, 0)):
    w = U.parse_usage(bar('Current week', used))[0]
    chk(f'left-{used}', repr((w['used_pct'], w.get('left_pct'))), repr((used, left)))

ST = {'cli': 'claude', 'state': 'idle', 'screen': 'open', 'a2a': 'off'}
OLD = "cannot find Claude Code's empty input box on the screen (a dialog or a panel open?); attach to look"


def ready(name, screen):
    s = Screen(still=screen).use()
    why = Q.ready('/x', dict(ST))
    chk(f'{name}-no-keys', s.keys_sent, [])
    return why


for name, title in (('trust-folder', 'Trust this folder?'), ('trust-repo', 'Trust this \x1b[1mrepository\x1b[0m?')):
    why = ready(name, f' {title}\n\n ❯ 1. Yes, proceed\n   2. No, exit\n') or ''
    chk(f'{name}-named', [p in why for p in ('whether to trust this folder', 'aos call /x eca open -a', '"eca close"', '"eca open"')], [True] * 4)
why = ready('login', ' Select login method:\n\n ❯ 1. Claude account\n') or ''
chk('login-named', why, "the screen waits on Claude Code's login question; this tool never answers it: attach (aos call /x eca open -a) and choose there")
chk('unknown-dialog', ready('unknown', ' Something else?\n\n ❯ 1. Yes\n'), OLD)
chk('idle-mentions-trust', ready('idle', f'● I will not trust this folder yet.\n\n{IDLE}'), None)

dialog = getattr(U, 'dialog_shown', lambda text: 'no dialog_shown')
warn, yes = 'WARNING: Claude Code running in Bypass Permissions mode\n', '  2. Yes, I accept\n'
chk('bypass-both', dialog(warn + yes), 'Bypass Permissions warning')
chk('bypass-one', (dialog(warn), dialog(yes)), (None, None))
