# llmkwords.py: the English words of the line's notices: the notification to the worker, the letters to the window, the one-line button usages, cleaning self-reported names.
# Only envelope facts go in: which kind, since when, how many, seconds, model and hook names, call numbers. Never a
# call's content, an upstream's error text or a hook's printed reason: those are given as classes only (unreachable,
# timeout, too fast, HTTP <status>, other). Every text starts with the fixed first line "[llm line] ...".
import time

HEAD = '[llm line]'
NAME_MAX = 40          # a self-reported name (--from), a model or hook name: shown in at most this many characters (not in the log: full)
REASON_MAX = 200       # a hold's reason, in letters to the window only
KEEP = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._/-')
BUTTONS = [('llm queue', 'see the line: numbers, waits, models, names (no content)'),
           ('llm hold [<duration>] [reason]', 'stop sending; waiting calls stay; no duration = until "go"'),
           ('llm go', 'release a hold'),
           ('llm limit set <row> <max>', 'change one limit\'s "max": 0 or more; a limit on running 1 or more (to stop, hold)'),
           ('llm drop <call> [reason]', 'drop one call (waiting or sending); its caller gets 5'),
           ('llm move_to <call> [<pos>]', 'move a waiting call: 0 (default) first, -1 last'),
           ('llm quiet [<duration>|off] [reason]', 'no notices for a while (letters to the window still go)')]


def clean(s, n=NAME_MAX, head=False):
    """A self-reported name made safe to show: ASCII letters, digits and . _ / - kept, the rest '?', at most n characters.
    Of a longer one the end stays, "..." in front (the end tells siblings apart); head: the start stays, "..." behind."""
    s = '-' if s is None else str(s)
    cut = len(s) > n
    if cut:
        s = s[:n - 3] if head else s[3 - n:]
    s = ''.join(c if c in KEEP else '?' for c in s) or '-'
    return s if not cut else s + '...' if head else '...' + s


def full(s):
    """A self-reported name for the log: all of it, what cannot be printed '?'; none: '-'."""
    return ''.join(c if c.isprintable() else '?' for c in str(s or '')) or '-'


def one_line(s, n=REASON_MAX):
    s = ' '.join(''.join(c if c.isprintable() else ' ' for c in str(s or '')).split())
    return s if len(s) <= n else s[:n - 3] + '...'


def who(name, x, show=clean):
    """Who pressed, as shown: "X itself (<rest>)" for X's root or a path under it, else the name; show: clean or full."""
    if not name or name == '-':
        return 'unknown (no --from)'
    if x and (name == x or name.startswith(x.rstrip('/') + '/')):
        rest = name[len(x.rstrip('/')):].lstrip('/')
        return 'X itself' + (f' ({show(rest)})' if rest else '')
    return show(name)


def who_log(name, x):
    """who() for a log line: the name whole."""
    return who(name, x, full)


def at(t, now=None):
    """A time as shown: 14:05Z, with the UTC date when it is not today's."""
    if t is None:
        return 'none'
    g, n = time.gmtime(t), time.gmtime(now if now is not None else time.time())
    return time.strftime('%H:%MZ' if g[:3] == n[:3] else '%Y-%m-%d %H:%MZ', g)


def span(sec):
    sec = int(max(sec, 0))
    if sec < 120:
        return f'{sec} s'
    if sec < 7200:
        return f'{sec // 60} min'
    return f'{sec // 3600} h {sec % 3600 // 60} min' if sec % 3600 >= 60 else f'{sec // 3600} h'


def _calls(c):
    ns = c.get('calls') or []
    return f'; calls {", ".join(str(n) for n in ns[-5:])}' if ns else ''


def _classes(c):
    k = c.get('classes') or {}
    return ' (' + ', '.join(f'{cl} x{n}' for cl, n in sorted(k.items())) + ')' if k else ''


def _times(n):
    return '1 time' if n == 1 else f'{n} times'


def item(c, now, log=False):
    """One "- ..." line for a bad condition c (the watcher's record: kind, what, since, count, facts...). log: for the
    log, a caller's name whole."""
    k, w, f, since = c['kind'], clean(c.get('what')), c.get('facts') or {}, at(c['since'], now)
    if k == 'backlog':
        return (f'- backlog: {f.get("waiting", 0)} waiting, the first for {int(f.get("head", 0))} s; '
                f'sending {f.get("running", 0)}/{f.get("limit", "-")} (since {since})')
    if k == 'unreachable':
        return f'- upstream unreachable: model {w}, {_times(c["count"])} since {since}{_calls(c)}'
    if k == 'failed':
        return f'- upstream failing: model {w}, {c["count"]} failures since {since}{_classes(c)}{_calls(c)}'
    if k == 'timeout':
        return f'- timeouts: model {w}, {c["count"]} calls hit the time limit since {since}{_calls(c)}'
    if k == 'hook_broken':
        what = {True: 'each such call is blocked', False: 'the calls go on'}.get(f.get('blockable'))
        return (f'- hook crashed or timed out: {w}, {_times(c["count"])} since {since}{_classes(c)}'
                f'{f" ({what})" if what else ""}{_calls(c)}')
    if k == 'hook_missing':
        return f'- hook cannot be run: {w}, {c["count"]} calls let through unchecked since {since}'
    if k == 'hook_blocks':
        return f'- hook blocking unusually often: {w}, {c["count"]} calls blocked since {since}{_calls(c)}'
    if k == 'limits':
        return f'- limit table broken: every call it covers is refused (since {since})'
    if k == 'held_long':
        until = f', until {at(f["until"], now)}' if f.get('until') else ', no end set'
        return (f'- line held by {f.get("who_log" if log else "who", "-")} since {since}{until}; '
                f'{f.get("waiting", 0)} waiting')
    if k == 'skipped':
        names = ', '.join(clean(n) for n in (f.get('names') or [])[:10])
        return f'- {c["count"]} model list entries were skipped at start{": " + names if names else ""} (see the log)'
    if k == 'ledger':
        return f'- ledger cannot be written: {c["count"]} calls not recorded since {since}'
    if k == 'notify_conf':
        return f'- notify.json is wrong: all default thresholds are used (since {since}; see the log)'
    if k == 'window_conf':
        return f'- window.json is wrong: no window is known, letters are only logged (since {since}; see the log)'
    return f'- {clean(k)}: {w} since {since}'


def recovered(r, now):
    """One "recovered" sentence part: what, from when to when."""
    w = f' {clean(r["what"])}' if r.get('what') else ''
    return f'{r["kind"]}{w} ({at(r["since"], now)}-{at(r["ended"], now)})'


def buttons(x=None):
    return f'Buttons (aos req {x or "<X>"} ...):\n' + ''.join(f'  {a:<38} {b}\n' for a, b in BUTTONS)


def notification(new, still, rec, now, bad_first, window, x=None):
    """The one notification to the worker: the conditions that turned bad (new), the ones told before that are still
    bad (still), the ones that recovered since the last notification (rec)."""
    s = f'{HEAD} {len(new)} new since {at(min(c["since"] for c in new), now)}\n'
    s += ''.join(item(c, now) + '\n' for c in new)
    if still:
        s += 'Still bad, told before: ' + '; '.join(f'{c["kind"]}{" " + clean(c["what"]) if c.get("what") else ""} '
                                                    f'(since {at(c["since"], now)})' for c in still) + '.\n'
    if rec:
        s += 'Recovered meanwhile: ' + '; '.join(recovered(r, now) for r in rec[-10:]) + '.\n'
    s += '"llm queue" shows the line now. ' + buttons(x)
    s += 'You may ignore this; the line keeps running. '
    s += (f'If this is not better in {span(bad_first)}, the window gets a letter.\n' if window else
          'No window is set: nobody else is told.\n')
    return s


def letter_bad(due, others, now, told, x=None):
    """A letter to the window: conditions bad for bad_first (then every bad_every). told: True, False, or None (no
    worker: X has no agent). -> (title, text)."""
    t = f'{HEAD} not better: ' + ', '.join(sorted({c['kind'] for c in due}))
    s = f'{HEAD} not better after {span(now - min(c["since"] for c in due))}\n'
    s += ''.join(item(c, now) + '\n' for c in due)
    if others:
        s += 'Also bad: ' + '; '.join(f'{c["kind"]}{" " + clean(c["what"]) if c.get("what") else ""} '
                                      f'(since {at(c["since"], now)})' for c in others) + '.\n'
    s += {True: 'The worker was told.', None: 'There is no worker to tell (no agent): only the log has it.'}.get(
        told, 'The worker was not told yet (quiet, busy, or it did not take it).') + '\n'
    s += '"llm queue" shows the line now. ' + buttons(x)
    return t, s


def _hold_lines(h, q, x, now):
    until = at(h.get('until'), now) if h.get('until') else 'none (until someone says go)'
    return (f'by: {who(h.get("who"), x)}\nsince: {at(h.get("since"), now)}\nuntil: {until}\n'
            f'reason: {one_line(h.get("reason")) or "-"}\n'
            f'waiting: {q.get("waiting", 0)}, sending: {q.get("running", 0)}/{q.get("limit", "-")}\n'
            f'Release: aos req {x or "<X>"} llm go\n')


def letter_hold(what, h, q, x, now):
    """Letters about a hold. what: 'pressed', 'still' (hold_first, then every hold_every), 'started' (L started while
    held). h: {who, since, until, reason}; q: the queue's numbers. -> (title, text)."""
    by = who(h.get('who'), x)
    if what == 'pressed':
        first, title = 'the line is held', f'{HEAD} held by {by}'
    elif what == 'started':
        first, title = 'started; the line is still held', f'{HEAD} started, still held'
    else:
        first = f'still held after {span(now - (h.get("since") or now))}'
        title = f'{HEAD} {first}'
    return title, f'{HEAD} {first}\n' + _hold_lines(h, q, x, now)


def letter_content(by, name, event, target, x, now):
    """A hook that is given the calls' content was added (--content). -> (title, text)."""
    title = f'{HEAD} a hook that reads content was added: {clean(name)}'
    return title, (f'{HEAD} a {clean(event)} hook that is given the calls\' content was added at {at(now, now)}\n'
                   f'name: {clean(name)}\nby: {who(by, x)}\ntarget: {clean(target, 120, head=True)}\n'
                   f'Remove: aos req {x or "<X>"} llm hook {clean(event)} rm {clean(name)}\n')
