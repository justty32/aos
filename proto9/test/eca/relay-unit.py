"""relay-unit.py <home>: the unit block of harness eca-relay: ecatty's LeaveKeys, Records and clean() as installed; prints "ok N" or raises."""
import heapq
import random
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1] + '/lib/base')
import aos_path  # noqa: F401
from ecatty import HOLD, LeaveKeys, Records, clean, record, size_record

n = 0


def eq(got, want, what):
    global n
    n += 1
    assert got == want, (what, got, want)


def run(*chunks):
    k, out = LeaveKeys(), b''
    for c in chunks:
        o, left = k.feed(c)
        out += o
        if left:
            return out, True
    return out, False


for chunks, want in [
    ((b'\x1dd',), (b'\x1d', True)), ((b'\x1d', b'd', b'zz'), (b'\x1d', True)), ((b'ab\x1ddxx',), (b'ab\x1d', True)),
    ((b'\x1d\x1dd',), (b'\x1d\x1dd', False)), ((b'\x1dxd',), (b'\x1dxd', False)), ((b'\x1b',), (b'\x1b', False)),
    ((b'\x1b', b'\x1dd'), (b'\x1b\x1d', True)), ((b'\x1b]', b'\x1dd'), (b'\x1b]\x1d', True)), ((b'\x1b[', b'\x1dd'), (b'\x1b[\x1d', True)),
    ((b'\x1b[93;5u', b'd'), (b'\x1b[93;5u', True)), ((b'\x1b[93;5u\x1b[100u',), (b'\x1b[93;5u', True)),
    ((b'\x1b[93;5u\x1b[93;5:3u\x1b[57442;5:3u\x1b[57441u\x1b[100;1:1u',), (b'\x1b[93;5u\x1b[93;5:3u\x1b[57442;5:3u\x1b[57441u', True)),
    ((b'\x1b[27;5;93~', b'\x1b[27;1;100~'), (b'\x1b[27;5;93~', True)), ((b'\x1b[9', b'3;5', b'u\x1b[1', b'00u'), (b'\x1b[93;5u\x1b[1', True)),
    ((b'\x1b[93;5u\x1b[93;5ud',), (b'\x1b[93;5u\x1b[93;5ud', False)), ((b'\x1b[93;2ud',), (b'\x1b[93;2ud', False)),
    ((b'\x1b[93;5u\x1b[120ud',), (b'\x1b[93;5u\x1b[120ud', False)),
    ((b'\x1d\x1b[12;5R\x1b[?62c\x1b]11;rgb:dddd/dddd\x07\x1bP>|d\x1b\\\x1b[I\x1b[Md d\x1b[<0;1;1Md',),
     (b'\x1d\x1b[12;5R\x1b[?62c\x1b]11;rgb:dddd/dddd\x07\x1bP>|d\x1b\\\x1b[I\x1b[Md d\x1b[<0;1;1M', True)),
    ((b'\x1b[221;27;29;1;8;1_\x1b[221;27;29;0;8;1_\x1b[68;32;100;1;0;1_',), (b'\x1b[221;27;29;1;8;1_\x1b[221;27;29;0;8;1_', True)),
    # 8-bit introducers, as UTF-8 and bare (the screen sent S8C1T): keys in all three encodings, replies, mouse, focus
    ((b'\xc2\x9b27;5;93~', b'\xc2\x9b27;1;100~'), (b'\xc2\x9b27;5;93~', True)), ((b'\xc2\x9b93;5u\xc2\x9b100u',), (b'\xc2\x9b93;5u', True)),
    ((b'\x9b93;5ud',), (b'\x9b93;5u', True)), ((b'\xc2\x9b221;27;29;1;8;1_d',), (b'\xc2\x9b221;27;29;1;8;1_', True)),
    ((b'\x1d\xc2\x9b?62;4c\xc2\x90>|dd\xc2\x9c\xc2\x9d11;rgb:dd\x07\x9b?6c\xc2\x9bId',), (b'\x1d\xc2\x9b?62;4c\xc2\x90>|dd\xc2\x9c\xc2\x9d11;rgb:dd\x07\x9b?6c\xc2\x9bI', True)),
    ((b'\x1d\x1b[M \xc4\x90\xc4\x91d',), (b'\x1d\x1b[M \xc4\x90\xc4\x91', True)),
    ((b'\x1d', '\u4e9b\u6d9b'.encode() + b'd'), (b'\x1d' + '\u4e9b\u6d9b'.encode() + b'd', False)), (('\u6d9b\u00a9'.encode() + b'\x1dd',), ('\u6d9b\u00a9'.encode() + b'\x1d', True)),
    ((b'\x1d\xc2\xa9d',), (b'\x1d\xc2\xa9d', False)),
    # ESC x with bytes before the last one (a VT52 answers ESC / Z), also one ending in [; old mouse reports with raw bytes over 7F, or 0 (off the scale)
    ((b'\x1d\x1b/Zd',), (b'\x1d\x1b/Z', True)), ((b'\x1d\x1b( [d',), (b'\x1d\x1b( [', True)), ((b'\x1b/\x1dd',), (b'\x1b/\x1d', True)),
    ((b'\x1d\x1b[M#\x9b(d',), (b'\x1d\x1b[M#\x9b(', True)), ((b'\x1d\x1b[M#\x9d(\x1b[M#(\x9dd',), (b'\x1d\x1b[M#\x9d(\x1b[M#(\x9d', True)),
    ((b'\x1d\x1b[M#\xc4(d',), (b'\x1d\x1b[M#\xc4(', True)), ((b'\x1d\x1b[M#(\xc4d',), (b'\x1d\x1b[M#(\xc4', True)), ((b'\x1d\x1b[M#\0\xf0d',), (b'\x1d\x1b[M#\0\xf0', True)),
    # CSI M in a title with 8-bit forms: no mouse report, it takes nothing of what follows
    ((b'\x1d\xc2\x9d\xc2\x9bM\xc2\x9cd',), (b'\x1d\xc2\x9d\xc2\x9bM\xc2\x9c', True)), ((b'\x1d\x9bMd',), (b'\x1d\x9bM', True)),
    ((b'\x1b[M#\x9d\x1dd',), (b'\x1b[M#\x9d\x1d', True)), ((b'\x1d\x1b[M#((xd',), (b'\x1d\x1b[M#((xd', False)),
    # a Ctrl-] in a reported title, then the person's own: not Ctrl-] twice
    ((b'\x1b]l\xc2\x9b93;5u\x1b\\', b'\x1dd'), (b'\x1b]l\xc2\x9b93;5u\x1b\\\x1d', True)), ((b'\x1b]l\x9b93;5u\x1b\\', b'\x1b[93;5ud'), (b'\x1b]l\x9b93;5u\x1b\\\x1b[93;5u', True)),
]:
    eq(run(*chunks), want, chunks)
    whole = b''.join(chunks)
    eq(run(*[whole[i:i + 1] for i in range(len(whole))])[1], want[1], ('bytewise', chunks))
# hold: none for a person's keys; 2, 4, 8 ... 64 s, set by a Ctrl-] from the second spoiled leave on (a d that does not leave, at most HOLD s after a Ctrl-])
clock = [1000.0]
time.monotonic = lambda: clock[0]      # ecatty's clock: nothing here sleeps


def typed(*steps, keys=None):
    """(seconds gone by, bytes) ... -> the LeaveKeys after them; none of them may leave."""
    k = keys or LeaveKeys()
    for dt, data in steps:
        clock[0] += dt
        eq(k.feed(data)[1], False, ('left', steps))
    return k


def armed(k, after=0.1):
    """-> for how long does a Ctrl-] (the first leave key of k) typed now stop the writing?"""
    typed((after, bytes([k.ctl])), keys=k)
    return max(round(k.hold - clock[0], 3), 0)


SPOILT = [(0.1, b'\x1d'), (0.05, b'PuTTY'), (0.1, b'd')]
FAKES = b'\x1b]l\xc2\x9b93;5u\x1b\\' * 3 + b'\x1b]l\x9b93;5u\x9b93;5u\x1b\\'      # reported titles holding 8-bit Ctrl-], single and in pairs
LOST = [(0.1, b'\x1d'), (0.05, b'\x9dlx\xf0\x9c'), (0.1, b'd')]      # a title cut inside a character: the end mark is taken for a part of it, and the d for the title's
USED = [(0.3, b'\x1d'), (0.1, b'c'), (0.1, b'c'), (0.1, b'd'), (0.1, b' ')]      # the tmux way to a new window, then "cd "
MOVE = [(0.016, b'\x1b[<35;40;12M')] * 5      # the mouse moves, any-motion reports on
for name, steps, want in [
    ('Ctrl-] [', [(0.1, b'\x1d'), (0.1, b'[')], 0), ('Ctrl-] x', [(0.1, b'\x1d'), (0.1, b'x')], 0),
    ('many Ctrl-] [ and arrows', [(0.1, b'\x1d['), (0.1, b'\x1d\x1b[5~'), (0.1, b'\x1d\x1b[B')] * 10, 0),
    ('Ctrl-] twice then d, twice over', [(0.1, b'\x1d'), (0.1, b'\x1d'), (0.1, b'd')] * 3, 0),
    ('one spoiled leave', SPOILT, 0), ('one Ctrl-] counts once', SPOILT + [(0.1, b'd'), (0.1, b'xd')], 0),
    ('d later than HOLD', [(0.1, b'\x1d'), (0.1, b'PuTTY'), (HOLD + 0.1, b'd')] * 3, 0),
    ('Ctrl-] c, "cd ", over and over', USED * 30, 0), ('the same read in one go', [(0.3, b'\x1dc'), (0.1, b'cd ')] * 30, 0),
    ('Ctrl-] and an arrow, "cd "', [(0.3, b'\x1d'), (0.1, b'\x1b[A'), (0.1, b'cd ')] * 30, 0),
    ('Ctrl-] c, "cd " with the mouse moving', [x for step in USED for x in [step] + MOVE] * 30, 0),
    ('the mouse moves for 4 s before the d', ([(0.1, b'\x1d'), (0.1, b'PuTTY')] + MOVE * 50 + [(0.1, b'd')]) * 3, 0),
    ('Ctrl-] put to use after spoiled leaves', SPOILT * 5 + USED, 0), ('and one more', SPOILT * 5 + USED + SPOILT, 0),
    ('two spoiled leaves', SPOILT * 2, HOLD), ('two, fakes in between', SPOILT + [(0.1, FAKES)] + SPOILT + [(0.1, FAKES)], HOLD),
    ('fake pairs between Ctrl-] and d', [(0.1, b'\x1d'), (0.05, b'\x1b]l\xc2\x9b93;5u\xc2\x9b93;5ux\x1b\\'), (0.1, b'd')] * 2, HOLD),
    ('two d lost in a title', LOST * 2, HOLD), ('other keys between the tries', (SPOILT + [(0.3, b'q'), (0.3, b'\x03')]) * 2, HOLD),
    ('an answer in two pieces is not a key', [(0.1, b'\x1d'), (0.05, b'P'), (0.001, b'uTTY'), (0.1, b'd')] * 2, HOLD),
]:
    eq(armed(typed(*steps)), want, name)
eq(armed(typed(*SPOILT * 2), 60), HOLD, 'spoiled leaves a minute ago')
eq(armed(typed(*SPOILT * 2), 65), 0, 'spoiled leaves over 64 s ago')
k = typed(*SPOILT * 2)
eq(armed(k), HOLD, 'armed')
until = k.hold
typed((0.1, b'x\x1b[B\r\x1b]lAd\x1b\\\x1b]l\xc2\x9bA\x1b\\PuTTY'), keys=k)
eq(k.hold, until, 'an answer ends no hold')
for more in (FAKES, b'\x1d', b'\x1d\x1d'):
    typed((0.1, more), keys=k)
    eq(k.hold >= until, True, ('no end of a hold', more))
k = typed(*SPOILT * 2)
typed(*USED[:2], keys=k)
eq(k.hold > clock[0], True, 'not before ALONE is over')
clock[0] += 0.04
k.settle()
eq(k.hold <= clock[0], True, 'a Ctrl-] put to use ends the hold, with nothing typed after it')
for key, want in [(x, 0) for x in (b'c', b'\x1b1', b'\x1bf', b'\x1b[1;5C', b'\x1b[5~', b'\x1bOA', '\u4e2d'.encode(), '\u00e9'.encode(), '\U0001f600'.encode())] + [
        # what a terminal answers, also in 8-bit forms, cut short, or with one character in it; and Ctrl-] twice
        (x, HOLD) for x in (b'PuTTY', b'\x1b/Z', b'\x1b[0n', b'\x1b[?6c', b'\x1b[1;1R', b'\xc2\x9b0n', b'\x9b0n', b'\xc2\x9b', b'\xc2\x90', b'\x9b', b'\x1b', b'\x1bP', b'\x1bO', b'\x1b[', b'\x1b]',
                            b'\xe4\xb8', b'\x1b]lx\x1b\\', b'\x1b]l\xe4\xb8\xad\x1b\\', b'\xc2\x9dlx\xc2\x9c', '\u4e2d\u6587'.encode(), b'\x1b[I', b'\x1d')]:
    eq(armed(typed(*SPOILT * 2 + [(0.1, b'\x1d'), (0.1, key)]), HOLD + 1), want, ('put to use?', key))
k = typed(*SPOILT * 2)
for want in 2, 4, 8, 16, 32, 64:
    eq(armed(k, max(k.hold - clock[0], 0) + 0.5), want, 'the hold grows')
    typed(*SPOILT[1:], keys=k)
    eq(armed(k) >= max(want - 1, HOLD), True, 'a Ctrl-] in a hold does not shorten it')
    typed((0.1, b'PuTTY'), keys=k)


def tries(period, answer, away=0.05, gap=0.15, junk=b'', key='C-]'):
    """key d every period s, on a screen that asks every 20 ms while _loop writes, with a terminal away s away -> the try that left (None: none of 20)."""
    k, t0 = LeaveKeys(key), clock[0] + 1.007
    todo = [(t0 + i * period + at, i + 1, b) for i in range(20) for at, b in ((0, bytes([k.ctl])), (gap, b'd'), (gap + 0.3, junk)) if b] + [(clock[0], 0, b'')]
    heapq.heapify(todo)
    while todo:
        clock[0], i, b = heapq.heappop(todo)
        if not b and clock[0] < t0 + 21 * period:
            heapq.heappush(todo, (clock[0] + 0.02, 0, b''))
            if clock[0] >= k.hold:
                heapq.heappush(todo, (clock[0] + away, 0, answer))
        elif b and k.feed(b)[1]:
            return i or -1


for name, answer in [
    ('answerback', b'PuTTY'), ('title', b'\x1b]lx\xc2\x9b1u\x1b\\'), ('8-bit title with CSI M', b'\x9dl\xc2\x9b1u\xc2\x9bM\x9c'), ('the same as UTF-8', b'\xc2\x9dl\xc2\x9b1u\xc2\x9bM\xc2\x9c'),
    ('8-bit title cut inside a character', b'\x9dlx\xf0\x9c'), ('the same in a string of its own', b'\x9dl\xc2\x9b1u\xc2\x90\xf0\x9c'),
]:
    for period, most in (0.75, 5), (1.5, 5), (3, 5), (8, 6), (15, 7), (30, 8):
        for away in 0.05, 0.3, 1:
            got = tries(period, answer, away)
            eq(got is not None and got <= most, True, ('Ctrl-] d every %s s, %s, %s s away: left at try %s' % (period, name, away, got)))


def behind(period, size, every, lasts):
    """Ctrl-] d every period s; each Ctrl-] that reaches the screen makes it ask a heap of questions, and the answers, read size bytes every so many s for lasts s,
    come before the d -> the try that left (None: none of 20)."""
    k, t = LeaveKeys(), clock[0] + 100
    for i in range(1, 21):
        clock[0] = max(t, clock[0])
        k.feed(b'\x1d')
        for _ in range(int(lasts / every) if clock[0] >= k.hold else 0):
            clock[0] += every
            k.feed((b'PuTTY' * 820)[:size])
        clock[0] += 0.15
        if k.feed(b'd')[1]:
            return i
        t += period


for period in 5, 8, 15:
    for size, every in (4095, 0.025), (1400, 0.05), (4095, 0.2), (5, 0.01):
        for lasts in 1, 2.5, 4.5:
            eq(behind(period, size, every, lasts), 3, ('Ctrl-] d every %s s, the d behind %s s of answers, %s bytes every %s s: left at another try' % (period, lasts, size, every)))
eq(tries(3, b'PuTTY', junk=b'exit\r') in range(6), True, 'other keys typed between the tries')


def person(rnd, link):
    """A person who only types, Ctrl-] being the tmux prefix: -> (time, what one read gives) ... of 100 uses of it. link: how the keys come (see below)."""
    pace, t, out = rnd.choice((0.09, 0.12, 0.16)), 0, []

    def key(b, wait=0.0):
        nonlocal t
        t += wait + max(pace * rnd.lognormvariate(0, 0.4), 0.04)
        out.append((t, b))
    for _ in range(100):
        key(b'\x1d', rnd.choice((0.1, 0.5, 2, 5, 20)))
        use = rnd.choice(('c', 'c', 'n', 'p', '[', '%', 'o', ',', '\x1b[A', '\x1b[5~'))
        key(use.encode(), 0.03)
        for _ in range(rnd.randrange(12) if use == '[' else 0):      # scrolls, then q
            key(rnd.choice((b'\x1b[5~', b'\x1b[A', b'\x1b[<64;10;5M')))
        if use == '[':
            key(b'q')
        for _ in range(rnd.randrange(4)):
            words = rnd.choice(('cd ', 'cd ..\r', 'add d\r', 'sed -n 3p d\r', 'ls\r', '\u4e2d\u6587\u8f38\u5165', '\u6d9b d', '\x1b[200~cd d; dd\r\x1b[201~'))
            for x in [words] if words[0] == '\x1b' else words:
                key(x.encode())
    if link != 'direct':      # ssh: sent every 20 ms at most, up to 30 ms more on the way, and now and then the line stands still, then all comes at once
        still, late = 0, []
        for t, b in out:
            if rnd.random() < 0.002:
                still = t + rnd.uniform(0.1, 0.5)
            late.append((max(int(t / 0.02 + 1) * 0.02 + rnd.expovariate(100) % 0.03, still, late[-1][0] if late else 0), b))
        out = late
    reads = []
    for t, b in out:
        if reads and t - reads[-1][0] < 0.001:
            b = reads.pop()[1] + b
        reads.append((t, b))
    return reads


rnd, holds, uses = random.Random(1224), [], 0
for i in range(600):
    k, t0 = LeaveKeys(), clock[0] + 100
    for t, b in person(rnd, ('direct', 'ssh')[i % 2]):
        clock[0], was = t0 + t, k.hold
        eq(k.feed(b)[1], False, 'left by typing')
        if k.hold > was:
            holds.append(round(k.hold - clock[0], 3))
    uses += 100
eq([x for x in holds if x > HOLD], [], 'a person who only types waits for a long hold')
eq(len(holds) <= uses / 5000, True, ('holds of 2 s for a person who only types', len(holds), uses))
# the person's own first key (AOS_ECA_LEAVE_KEY): the byte, CSI u / modifyOtherKeys with the letter in either case or 93 / 92 and ctrl, win32
from ecatty import LEAVE_KEY, leave_key

for text, want in [('C-a', 'C-a'), ('c-A', 'C-a'), ('C-]', 'C-]'), ('C-\\', 'C-\\'), ('C-d', 'C-d'), ('C-h', None), ('C-i', None), ('C-J', None), ('C-m', None),
                   ('C-g', None), ('c-g', None), ('C-G', None), ('c-G', None),      # C-g is also BEL, which ends a string: a screen could keep the person in
                   ('C-[', None), ('C-1', None), ('C-ab', None), ('a', None), ('^a', None), ('C-a\n', None), ('M-a', None)]:
    eq(leave_key(text), want, ('leave_key', text))
eq(LEAVE_KEY, 'C-]', 'default key')
# the line "eca open -a" prints for a refused key: C-g says why (BEL), another refused key gets the generic line
from ecatty import leave_why
for named in ('C-g', 'c-g', 'C-G', 'c-G'):
    eq('BEL' in leave_why(named) and 'is not a leave key' in leave_why(named), True, ('C-g refused with the BEL line', named))
eq('BEL' in leave_why('C-h'), False, 'another refused key: the generic line, no BEL')


def keyed(key, *chunks):
    k, out = LeaveKeys(key), b''
    for c in chunks:
        o, left = k.feed(c)
        out += o
        if left:
            return out, True
    return out, False


for key, chunks, want in [
    ('C-a', (b'\x01d',), (b'\x01', True)), ('C-a', (b'\x1ddzz',), (b'\x1ddzz', False)), ('C-a', (b'\x01\x01d',), (b'\x01\x01d', False)),
    ('C-a', (b'\x1b[97;5u', b'd'), (b'\x1b[97;5u', True)), ('C-a', (b'\x1b[65;6u', b'd'), (b'\x1b[65;6u', True)),
    ('C-a', (b'\x1b[27;5;97~d',), (b'\x1b[27;5;97~', True)), ('C-a', (b'\x1b[65;30;1;1;8;1_d',), (b'\x1b[65;30;1;1;8;1_', True)),
    ('C-a', (b'\x1b[93;5ud',), (b'\x1b[93;5ud', False)), ('C-a', (b'\x1b[97;1ud',), (b'\x1b[97;1ud', False)),
    ('C-\\', (b'\x1cd',), (b'\x1c', True)), ('C-\\', (b'\x1b[92;5ud',), (b'\x1b[92;5u', True)), ('C-\\', (b'\x1dd',), (b'\x1dd', False)),
    ('C-d', (b'\x04\x1b[100;1u',), (b'\x04', True)), ('C-d', (b'\x1b[100;5u', b'd'), (b'\x1b[100;5u', True)),
    ('C-g', (b'\x1b]0;t\x07d',), (b'\x1b]0;t\x07d', False)), ('C-g', (b'\x07d',), (b'\x07', True)),
]:
    eq(keyed(key, *chunks), want, (key, chunks))
    whole = b''.join(chunks)
    eq(keyed(key, *[whole[i:i + 1] for i in range(len(whole))])[1], want[1], (key, 'bytewise', chunks))
# hold with such a key: each form of it is spoiled, sets a hold and is put to use as Ctrl-] is; Ctrl-] itself is a key like any other then
for key, lead in ('C-a', b'\x01'), ('C-a', b'\x1b[97;5u'), ('C-a', b'\x1b[27;5;97~'), ('C-a', b'\x1b[65;30;1;1;8;1_'), ('C-d', b'\x04'), ('C-g', b'\x07'), ('C-\\', b'\x1c'):
    first, spoilt = [(0.1, lead)], [(0.1, lead), (0.05, b'PuTTY'), (0.1, b'd')]
    for steps, want in [(spoilt, 0), (spoilt * 2, HOLD), ((first * 2 + [(0.1, b'd')]) * 3, 0), (([(0.1, b'\x1d')] + spoilt[1:]) * 3, 0)]:
        eq(armed(typed(*steps, keys=LeaveKeys(key))), want, (key, steps))
    for after, want in (b'c', 0), (b'\x1d', 0), (b'\x1b[A', 0), (lead, HOLD), (b'PuTTY', HOLD):
        eq(armed(typed(*spoilt * 2 + first + [(0.1, after)], keys=LeaveKeys(key)), HOLD + 1), want, (key, lead, 'put to use?', after))
for name, answer in ('answerback', b'PuTTY'), ('title with two of the key', b'\x1b]l\xc2\x9b97;5u\xc2\x9b97;5ux\x1b\\'), ('8-bit title cut inside a character', b'\x9dlx\xf0\x9c'):
    for period, most in (0.75, 5), (3, 5), (30, 8):
        got = tries(period, answer, key='C-a')
        eq(got is not None and got <= most, True, ('Ctrl-A d every %s s, %s: left at try %s' % (period, name, got)))
eq(clean(b'a\x1b[31mb\x1b]0;t\x07c\x00\r\xc2\x9b\x07\td\n\x1bPxx\x1b\\e'), 'abc\td\ne', 'clean')
eq(clean('\u4e2d\x1b]unterminated'), '\u4e2dunterminated', 'clean2')
r, s = Records(), record(b'd', b'hi') + size_record(3, 4)
eq([x for i in range(len(s)) for x in r.feed(s[i:i + 1])], [(b'd', b'hi'), (b'w', b'\0\x03\0\x04')], 'records')
for bad in (b'q\0\0', b'w\0\x03abc'):
    try:
        list(Records().feed(bad))
    except ValueError:
        n += 1
    else:
        raise AssertionError(('no ValueError', bad))
print('ok', n, '(%d uses of Ctrl-] as a prefix: %d holds of %d s, none longer)' % (uses, len(holds), HOLD))
