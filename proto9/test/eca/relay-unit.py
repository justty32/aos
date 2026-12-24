"""relay-unit.py <home>: the unit block of harness eca-relay: ecatty's LeaveKeys, Records and clean() as installed; prints "ok N" or raises."""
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
    ((b'\x1b[M#\x9d\x1dd',), (b'\x1b[M#\x9d\x1d', True)), ((b'\x1d\x1b[M#((xd',), (b'\x1d\x1b[M#((xd', False)),
    # a Ctrl-] in a reported title, then the person's own: not Ctrl-] twice
    ((b'\x1b]l\xc2\x9b93;5u\x1b\\', b'\x1dd'), (b'\x1b]l\xc2\x9b93;5u\x1b\\\x1d', True)), ((b'\x1b]l\x9b93;5u\x1b\\', b'\x1b[93;5ud'), (b'\x1b]l\x9b93;5u\x1b\\\x1b[93;5u', True)),
]:
    eq(run(*chunks), want, chunks)
    whole = b''.join(chunks)
    eq(run(*[whole[i:i + 1] for i in range(len(whole))])[1], want[1], ('bytewise', chunks))
# hold: none for a person's keys; set by a Ctrl-] after two spoiled leaves (a d with no Ctrl-] pending, at most HOLD s after one)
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
    """-> does a Ctrl-] typed now stop the writing?"""
    typed((after, b'\x1d'), keys=k)
    if k.hold > clock[0]:
        eq(k.hold, clock[0] + HOLD, 'hold ends HOLD s ahead')
        return True
    return False


SPOILT = [(0.1, b'\x1d'), (0.1, b'x'), (0.1, b'd')]
FAKES = b'\x1b]l\xc2\x9b93;5u\x1b\\' * 3 + b'\x1b]l\x9b93;5u\x9b93;5u\x1b\\'      # reported titles holding 8-bit Ctrl-], single and in pairs
for name, steps, want in [
    ('Ctrl-] [', [(0.1, b'\x1d'), (0.1, b'[')], False), ('Ctrl-] x', [(0.1, b'\x1d'), (0.1, b'x')], False),
    ('many Ctrl-] [ and arrows', [(0.1, b'\x1d['), (0.1, b'\x1d\x1b[5~'), (0.1, b'\x1d\x1b[B')] * 10, False),
    ('Ctrl-] twice then d, twice over', [(0.1, b'\x1d'), (0.1, b'\x1d'), (0.1, b'd')] * 3, False),
    ('one spoiled leave', SPOILT, False), ('one Ctrl-] counts once', SPOILT + [(0.1, b'd'), (0.1, b'xd')], False),
    ('d later than HOLD', [(0.1, b'\x1d'), (0.1, b'x'), (HOLD + 0.1, b'd')] * 3, False),
    ('two spoiled leaves', SPOILT * 2, True), ('two, fakes in between', SPOILT + [(0.1, FAKES)] + SPOILT + [(0.1, FAKES)], True),
    ('fake pairs between Ctrl-] and d', [(0.1, b'\x1d'), (0.1, b'\x1b]l\xc2\x9b93;5u\xc2\x9b93;5ux\x1b\\'), (0.1, b'd')] * 2, True),
]:
    eq(armed(typed(*steps)), want, name)
eq(armed(typed(*SPOILT * 2), 5 * HOLD - 1), True, 'spoiled leaves not yet old')
eq(armed(typed(*SPOILT * 2), 5 * HOLD), False, 'the older spoiled leave is over 5*HOLD old')
k = typed(*SPOILT * 2)
eq(armed(k), True, 'armed')
until = k.hold
typed((0.1, b'x\x1b[B\r\x1b]lAd\x1b\\\x1b]l\xc2\x9bA\x1b\\PuTTY'), keys=k)
eq(k.hold, until, 'nothing ends a hold')
for more in (FAKES, b'\x1d', b'\x1d\x1d'):
    typed((0.1, more), keys=k)
    eq(k.hold >= until, True, ('nothing ends a hold', more))
# the person's own first key (AOS_ECA_LEAVE_KEY): the byte, CSI u / modifyOtherKeys with the letter in either case or 93 / 92 and ctrl, win32
from ecatty import LEAVE_KEY, leave_key

for text, want in [('C-a', 'C-a'), ('c-A', 'C-a'), ('C-]', 'C-]'), ('C-\\', 'C-\\'), ('C-d', 'C-d'), ('C-h', None), ('C-i', None), ('C-J', None), ('C-m', None),
                   ('C-[', None), ('C-1', None), ('C-ab', None), ('a', None), ('^a', None), ('C-a\n', None), ('M-a', None)]:
    eq(leave_key(text), want, ('leave_key', text))
eq(LEAVE_KEY, 'C-]', 'default key')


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
print('ok', n)
