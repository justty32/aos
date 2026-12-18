# butlerleave.py: the user's leave time for today (when they have set to shut down and leave), kept by the butler, and the sailing of the ports shortly before it.
# What the user set (me leave, or told the butler) is written by leave_set into <butler>/leave.json; the model keeps nothing (each letter
# is a new conversation). leave_set hangs one one-shot timer on the butler, leave-sail, a few minutes before that time;
# it runs leave_sail, which makes each port sail once and tells the user through the attention queue how it went. A
# port that is held is left alone: the user is told who holds it, and decides. leave_ask (a timer of the butler's)
# asks the user once a day when no time was given. Settings, all optional, in <butler>/leave-conf.json:
# {"ports": [<port node>, ...], "before": 300, "ask_after": 3600, "user": <root>}. Every sentence the user reads is in
# butler-words.json. Programs print English.
import datetime
import glob
import json
import os
import re
import subprocess

import aospath
import butlerio as io
import userstate

HERE = os.path.dirname(os.path.realpath(__file__))
TIME_RE = re.compile(r'([01]?\d|2[0-3]):([0-5]\d)')
TIMER, SAIL_LIMIT, PORT_LIMIT = 'leave-sail', 1500, 700      # seconds: the whole timer run; one port's sync
BEFORE, ASK_AFTER = 300, 3600
HELD, BUSY = 'sending held by', 'already running'      # in a sync's result line ("sync" in aos-spec/other/peer)


def now():
    return datetime.datetime.now().astimezone()


def stamp(t):
    return t.isoformat(timespec='seconds')


def read_json(path, default):
    try:
        with open(path, encoding='utf-8') as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else default
    except (OSError, ValueError):
        return default


def write_json(path, d):
    with open(path + '.tmp', 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(d, ensure_ascii=False) + '\n')
    os.replace(path + '.tmp', path)


def words(key, **kw):
    return read_json(os.path.join(HERE, 'butler-words.json'), {}).get(key, key).format(**kw)


def conf(butler):
    c = read_json(os.path.join(butler, 'leave-conf.json'), {})
    ports = c.get('ports')
    if not isinstance(ports, list):      # not named: every port node under ~/aos/peer (where a port is set up)
        ports = sorted(os.path.dirname(os.path.dirname(p)) for p in glob.glob(os.path.expanduser('~/aos/peer/*/peer/.exec')))
    return {'ports': [p for p in ports if isinstance(p, str) and p.startswith('/')], 'before': c.get('before', BEFORE),
            'ask_after': c.get('ask_after', ASK_AFTER), 'user': c.get('user') or io.kernel_over(butler)}


def today(butler):
    """Today's entry of <butler>/leave.json, {} when it holds another day's."""
    d = read_json(os.path.join(butler, 'leave.json'), {})
    return d if d.get('date') == now().date().isoformat() else {}


def keep(butler, **kw):
    d = dict(today(butler), date=now().date().isoformat(), **kw)
    write_json(os.path.join(butler, 'leave.json'), d)
    return d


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


def sail_port(port, env):
    """Make one port sail now -> (held | busy | sailed | failed, its result line). The one place that knows how a port is
    told to sail: `aos exec <port>/peer sync` ("sync" in aos-spec/other/peer). Run by the butler's timer, AOS_TIMER is
    in env, so the port tells its own agent first and waits its set time: that agent may still hold the ship."""
    try:
        p = subprocess.run([aospath.AOS_BIN, 'exec', os.path.join(port, 'peer'), 'sync'], stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=PORT_LIMIT, env=env)
    except subprocess.TimeoutExpired:
        return 'failed', f'no result in {PORT_LIMIT} s'
    except OSError as e:
        return 'failed', f'cannot run aos: {e.strerror or e}'
    lines = p.stdout.decode('utf-8', 'replace').strip().split('\n')
    line = lines[-1].strip() or f'exit {p.returncode}, nothing printed'
    return ('failed' if p.returncode else 'held' if HELD in line else 'busy' if BUSY in line else 'sailed'), line


def tell(butler, user, level, title, text):
    """One note to the user: through the attention queue; a node without attention gets a letter marked as a note."""
    item = json.dumps({'title': title, 'text': text}, ensure_ascii=False).encode()
    rc, out = io.aos(user, ['attention', 'notify', '--from', butler, '--level', level, '--topic', 'leave'], item)
    if rc == 0:
        return 'attention ' + out.strip().split('\n')[-1]
    mark = words('mark_high' if level == 'high' else 'mark_note')
    body = json.dumps({'title': f'{mark} {title}', 'text': text, 'topic': 'butler'}, ensure_ascii=False).encode()
    rc2, out2 = io.aos(butler, ['agent', 'mail', 'send', '--to', user, '--status', 'PROGRESS', '-j'], body)
    return f'letter {out2.strip().split(chr(10))[-1]}' if rc2 == 0 else f'not told (attention: {out.strip()[:120]}; mail: {out2.strip()[:120]})'


def sail(butler, env=None):
    """leave_sail: every port sails once; the user is told. -> (exit code, English lines)."""
    d, c = today(butler), conf(butler)
    if not d.get('time'):
        return 0, 'no leave time is set for today: nothing sails (a timer left from another day)'
    env = dict(env if env is not None else os.environ)
    env.setdefault('AOS_HOME', os.path.dirname(os.path.dirname(aospath.AOS_BIN)))
    got = [(p, *sail_port(p, env)) for p in c['ports']]
    rows = '\n'.join(words('sail_row', port=os.path.basename(p.rstrip('/')), line=line) for p, _, line in got)
    kinds = {k for _, k, _ in got}
    if not got:
        told = tell(butler, c['user'], 'high', words('sail_none_title', time=d['time']), words('sail_none_text'))
    elif kinds <= {'sailed', 'busy'}:      # busy: a trip of that port was under way already, none was added
        told = tell(butler, c['user'], 'low', words('sail_busy_title' if 'busy' in kinds else 'sail_ok_title', time=d['time'], n=len(got)), rows)
    else:
        held = [os.path.basename(p.rstrip('/')) for p, k, _ in got if k == 'held']
        key = 'sail_held' if held and 'failed' not in kinds else 'sail_bad'
        how = '\n'.join(words('sail_how', port=os.path.basename(p.rstrip('/')), path=p) for p, k, _ in got if k == 'held')
        told = tell(butler, c['user'], 'high', words(key + '_title', time=d['time'], ports='、'.join(held)),
                    rows + ('\n' + how if how else ''))
    keep(butler, sailed={'at': stamp(now()), 'ports': [{'port': p, 'result': k, 'line': line} for p, k, line in got]})
    io.append_jsonl(os.path.join(butler, 'leave-log.jsonl'), {'at': stamp(now()), 'leave': d['time'], 'told': told,
                                                              'ports': [{'port': p, 'result': k, 'line': line} for p, k, line in got]})
    return (0 if 'failed' not in kinds else 1), '\n'.join([f'{p}: {k}: {line}' for p, k, line in got] + [f'user told: {told}'])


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
    item = json.dumps({'title': words('ask_title'), 'text': words('ask_text')}, ensure_ascii=False).encode()
    rc, out = io.aos(c['user'], ['attention', 'ask', '--from', butler, '--kind', 'open', '--topic', 'leave'], item)
    if rc != 3:
        return 1, f'leave_ask: error: the ask was not taken (exit {rc}): {out.strip()[:200]}'
    keep(butler, asked=stamp(t), ask_id=out.strip().split('\n')[-1])
    return 0, 'asked the user for the leave time: item ' + out.strip().split('\n')[-1]
