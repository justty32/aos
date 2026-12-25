# reset.py: the cases of harness eca-reset (reset.sh starts it): python3 reset.py <home> <work>; the agent runs in this process, its clock is NOW.
import datetime
import io
import json
import os
import sys
import threading
import time

H, W = sys.argv[1:3]
sys.path.insert(0, os.path.join(H, 'lib', 'base'))
import aos_path  # noqa: E402,F401
import agent as G  # noqa: E402
import agentreset  # noqa: E402
import ecareset as R  # noqa: E402
import maildoor  # noqa: E402

TPE = datetime.timezone(datetime.timedelta(hours=8))
NOW = [0.0]
agentreset.clock = lambda: NOW[0]
agentreset.POLL = 0.02      # the injected clock moves without a notify
agentreset.SCREEN_POLL = 0.02


def ok(name, good, got=''):
    print(('PASS ' if good else 'FAIL ') + name + ('' if good else f'\n  got: {got}'), flush=True)


def t(*a):
    return datetime.datetime(*a, tzinfo=TPE).timestamp()


def wait(f, s=15):
    end = time.monotonic() + s
    while not f() and time.monotonic() < end:
        time.sleep(0.01)
    return f()


def read(name):
    try:
        with open(os.path.join(W, name)) as f:
            return f.read()
    except FileNotFoundError:
        return ''


def says(text):
    f = os.path.join(W, 'says')
    if text is None:
        os.remove(f)
        return
    with open(f + '.new', 'w') as fh:
        fh.write(text)
    os.replace(f + '.new', f)


# ----- the texts -----
at = t(2026, 12, 25, 15, 0)
TEXTS = [
    ("You've hit your 5-hour limit · resets 5:20pm (Asia/Taipei)", t(2026, 12, 25, 17, 20)),
    ("You've hit your session limit · resets 3:45pm", t(2026, 12, 25, 15, 45)),
    ("You've hit your session limit · resets 4am (Asia/Taipei)", t(2026, 12, 26, 4)),
    ("You've hit your session limit · resets 9am (Europe/London)", t(2026, 12, 25, 17)),
    ("You've hit your weekly limit · resets Dec 26, 4pm", t(2026, 12, 26, 16)),
    ("You've hit your weekly limit · resets Jan 1, 12am (Asia/Taipei)", t(2027, 1, 1)),
    ("You've hit your weekly limit · resets Mon 12:00am", t(2026, 12, 28)),
    ("You've hit your session limit · resets 2:58pm", t(2026, 12, 25, 14, 58)),      # just passed
    ('You’ve hit your usage limit. Upgrade to Pro (https://x), or try again at 3:45 PM.', t(2026, 12, 25, 15, 45)),
    ('You’ve hit your usage limit. or try again at Dec 29th, 2026 3:45 PM.', t(2026, 12, 29, 15, 45)),
    ('You have hit your ChatGPT usage limit (plus plan). Try again in ~90 min.', at + 5400),
    ('You have exhausted your capacity on this model. Your quota will reset after 3h12m5s.', at + 11525),
    ("You've hit your session limit · resets 3:45pm (Nowhere/None)", None),
    ("You've hit your session limit · resets 25:99pm", None),
    ("You've hit your weekly limit · resets Feb 30, 4pm", None),
    ('You’ve hit your usage limit. Try again later.', None),
]
bad = [(x, R.when(x, at), w) for x, w in TEXTS if not R.limited(x) or (R.when(x, at) or (None,))[0] != w]
ok('texts', not bad, bad)
ok('no-limit', not R.limited('Server is temporarily limiting requests (not your usage limit)') and not R.limited('the connection resets'))

# ----- the agent -----
FIVE = "You've hit your 5-hour limit · resets 5:20pm (Asia/Taipei)"
X, B, C, U = (os.path.join(W, n) for n in ('x', 'b', 'c', 'u'))
for d in (X, B, C, U):
    os.makedirs(os.path.join(d, 'agent'))
    maildoor.place_door(d)
os.mkdir(U + '/attention')      # a user node


def start():
    a = G.Agent(X, os.path.join(H, 'src', 'eca-claude'))
    a.apply_source(G.load_source(a.src))
    a.cwd = X
    a.restore()
    th = threading.Thread(target=a.loop, daemon=True)
    th.start()
    a.reset_up()
    return a, th


def stop(a, th):
    a.stop()
    th.join(10)


def say(a, frm, text):
    a.handle(['agent', 'say', '--from', frm], io.BytesIO(text.encode()), io.StringIO())


def letters(d):
    s = maildoor.door_dir(d) + '/spool'
    out = []
    for f in sorted(os.listdir(s)):
        try:
            with open(os.path.join(s, f)) as fh:
                out.append(json.load(fh))
        except (OSError, ValueError):
            pass      # being written
    return out


def calls():
    return read('calls').count('call')


def wake(a):
    with a.cv:
        return (a.stalled or {}).get('wake')


def stopped(a, n):
    """n calls were made, and the round of the last has stopped."""
    return wait(lambda: calls() == n and a.round is None and a.stalled is not None and a.limit is not None)


def quiet(a):
    """The waiting thread has looked at the clock and is gone, or waits on."""
    time.sleep(0.1)
    return calls()


NOW[0] = t(2026, 12, 25, 15, 0)
due = t(2026, 12, 25, 17, 21)
says(FIVE)
a, th = start()
say(a, B, 'one')
stopped(a, 1)
say(a, B, 'two')
stopped(a, 2)
say(a, C, 'three')
stopped(a, 3)
a.ctl('pause')
say(a, X, 'its own')
say(a, U, 'the user')
a.ctl('resume')
stopped(a, 4)
wait(lambda: wake(a) and letters(B) and letters(C))
ok('wake', wake(a) and due <= wake(a) < due + 60, wake(a))
ok('status', 'by themselves at 2026-12-25 17:21 +0800, with the next message, or agent ctl retry' in a.state_text, a.state_text)
quiet(a)
ok('one-letter-each', [len(letters(d)) for d in (B, C, X, U)] == [1, 1, 0, 0], [letters(d) for d in (B, C, X, U)])
text = letters(B)[0]['text']
ok('letter-says', all(s in text for s in (FIVE, 'm1 are kept', 'at 2026-12-25 17:21 +0800', f'aos req {a.root()} agent ctl retry')), text)

# a restart while it waits; the time passes while it is down: made up for, once, and the same time sets no new one
stop(a, th)
ok('kept', json.loads(read('x/agent/save.json'))['groups'][0].get('wake'), read('x/agent/save.json'))
NOW[0] = t(2026, 12, 25, 18, 0)
a, th = start()
ok('not-at-once', quiet(a) == 4, calls())
NOW[0] += 61
stopped(a, 5)
wait(lambda: len(letters(B)) == 2)
ok('goes-on-once', wake(a) is None and calls() == 5 and len(letters(B)) == 2 and 'does not go on by itself' in letters(B)[1]['text'], letters(B))
NOW[0] += 2 * 86400
ok('not-again', quiet(a) == 5, calls())

# a new reset time sets one; a pause, a cancel and a retry each make it void
NOW[0] = t(2026, 12, 25, 18, 5)
says("You've hit your session limit · resets 10:30pm")
a.ctl('retry')
stopped(a, 6)
wait(lambda: wake(a))
ok('new-time', wake(a) and wake(a) > t(2026, 12, 25, 22, 31) - 1, wake(a))
a.ctl('pause')
a.ctl('resume')
NOW[0] = t(2026, 12, 25, 22, 40)
ok('pause-voids', wake(a) is None and quiet(a) == 6, calls())
NOW[0] = t(2026, 12, 25, 18, 5)
a.ctl('retry')
stopped(a, 7)
wait(lambda: wake(a))
a.ctl('cancel')
NOW[0] = t(2026, 12, 25, 22, 40)
ok('cancel-voids', quiet(a) == 7, calls())

# an open screen holds it back; then it goes on, and is answered once
NOW[0] = t(2026, 12, 25, 18, 5)
say(a, B, 'four')
stopped(a, 8)
wait(lambda: wake(a))
a.screen_up = lambda: True
NOW[0] = t(2026, 12, 25, 22, 40)
ok('screen-holds', quiet(a) == 8, calls())
says(None)
del a.screen_up
wait(lambda: a.round is None and a.stalled is None and calls() == 9)
ok('answered', quiet(a) == 9 and wait(lambda: a.limit is None) and a.history[-1].get('text') == 'fine', a.history[-2:])

# switched off: the letter, no time
os.makedirs(X + '/eca', exist_ok=True)
with open(X + '/eca/conf.json', 'w') as fh:
    fh.write('{"resume_at_reset": false}')
NOW[0] = t(2026, 12, 25, 23, 0)
says("You've hit your session limit · resets 3:30am")
n = len(letters(C))
say(a, C, 'five')
stopped(a, 10)
wait(lambda: len(letters(C)) == n + 1)
ok('switched-off', wake(a) is None and len(letters(C)) == n + 1 and 'switched off' in letters(C)[-1]['text'], letters(C)[-1:])
stop(a, th)
