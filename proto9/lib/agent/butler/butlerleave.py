# butlerleave.py: the user's leave time for today (when they have set to shut down and leave), kept by the butler; the sailing of the ports is in butlersail.py.
# What the user set (me leave, or told the butler) is written by leave_set into <butler>/leave.json; the model keeps nothing (each letter
# is a new conversation). leave_set hangs one one-shot timer on the butler, leave-sail, a few minutes before that time;
# it runs leave_sail, which makes each port sail once and tells the user through the attention queue how it went. A
# port that is held is left alone: the user is told who holds it, and decides. leave_ask (a timer of the butler's)
# asks the user once a day when no time was given. Settings, all optional, in <butler>/leave-conf.json:
# {"ports": [<port node>, ...], "before": 300, "ask_after": 3600, "user": <root>}. Every sentence the user reads is in
# butler-words.json. Programs print English.
import datetime
import json
import os

import butlerio as io
import userstate
from butlerleavestate import HERE, TIME_RE, TIMER, SAIL_LIMIT, conf, keep, now, stamp, today
from butlersail import sail      # moved to butlersail; leave_sail still reaches it as butlerleave.sail


def program(name):
    """A program of this folder as a timer target: under $AOS_HOME when installed there, so a reinstall keeps it valid."""
    p, home = os.path.join(HERE, name), os.environ.get('AOS_HOME', '').rstrip('/')
    return '$AOS_HOME' + p[len(home):] if home and p.startswith(home + '/') else p


def hhmm(at):
    """The HH:MM of a kept time stamp; ? when it is missing or not a stamp."""
    return at[11:16] if isinstance(at, str) and len(at) >= 16 else '?'


def show(butler):
    """leave_set with no word: today's leave time as kept -> (0, an English line)."""
    d = today(butler)
    if d.get('time'):
        return 0, f'leave time today {d["time"]} (set at {hhmm(d.get("set_at"))}); the ports sail at ' \
                  f'{hhmm(d.get("sail_at"))} (timer {TIMER})' + ('; sailed already' if d.get('sailed') else '')
    if 'time' in d:
        return 0, 'no leave time today: cleared (nothing will sail before leaving; nobody asks again today)'
    return 0, 'no leave time set today' + ('; the user was asked' if d.get('asked') else '')


def set_leave(butler, word):
    """leave_set: word is HH:MM, or clear (none: the same) -> (exit code, an English line)."""
    if word in ('clear', 'none'):
        io.aos(butler, ['agent', 'timer', 'rm', TIMER])
        keep(butler, time=None, leave_at=None, sail_at=None, set_at=stamp(now()), sailed=None)
        return 0, 'leave time cleared: no leave time today, nothing will sail before leaving (the ports keep their own clock)'
    m = TIME_RE.fullmatch(word or '')
    if not m:
        return 2, 'leave_set: error: ArgumentsBad give the time as HH:MM (24 h, like 18:00), or clear; nothing changed'
    t, c = now(), conf(butler)
    leave = t.replace(hour=int(m.group(1)), minute=int(m.group(2)), second=0, microsecond=0)
    if leave <= t:
        return 1, f'leave_set: error: TimePassed {word} today has passed (it is {t:%H:%M}); nothing changed'
    sail = leave - datetime.timedelta(seconds=c['before'])
    when = ['--at', stamp(sail)] if sail > t + datetime.timedelta(seconds=2) else ['--after', '1']
    io.aos(butler, ['agent', 'timer', 'rm', TIMER])      # the one from an earlier time today, when there is one
    rc, out = io.aos(butler, ['agent', 'timer', 'add', '--name', TIMER, '-t', str(SAIL_LIMIT)] + when + ['--', program('leave_sail')])
    if rc != 0:
        return 1, f'leave_set: error: TimerFailed the timer could not be set ({out.strip()[:200]}); no timer now'
    keep(butler, time=f'{leave:%H:%M}', leave_at=stamp(leave), sail_at=stamp(max(sail, t)), set_at=stamp(t), sailed=None)
    return 0, (f'leave time today {leave:%H:%M}; the ports ({len(c["ports"])}) sail at {max(sail, t):%H:%M} (timer {TIMER}); '
               'the user is told how it went')


def ask(butler):
    """leave_ask: once a day, when the user has been back for a while and gave no leave time, ask through attention."""
    d, c = today(butler), conf(butler)
    if 'time' in d or d.get('asked'):
        return 0, 'nothing to ask: today is ' + ('set' if d.get('time') else 'cleared' if 'time' in d else 'asked already')
    us = userstate.read(c['user'])
    try:
        since = datetime.datetime.fromisoformat((us['since'] or '').replace('Z', '+00:00')).astimezone()
    except ValueError:
        since = None
    t = now()
    if us['state'] != 'back' or since is None or since.date() != t.date():
        return 0, 'nothing to ask: the user has not said back today'
    if (t - since).total_seconds() < c['ask_after']:
        return 0, f'nothing to ask yet: the user is back for less than {c["ask_after"]} s'
    item = json.dumps({'title': io.word(butler, 'ask_title'), 'text': io.word(butler, 'ask_text')}, ensure_ascii=False).encode()
    rc, out = io.aos(c['user'], ['attention', 'ask', '--from', butler, '--kind', 'open', '--topic', 'leave'], item)
    if rc != 3:
        return 1, f'leave_ask: error: the ask was not taken (exit {rc}): {out.strip()[:200]}'
    keep(butler, asked=stamp(t), ask_id=out.strip().split('\n')[-1])
    return 0, 'asked the user for the leave time: item ' + out.strip().split('\n')[-1]
