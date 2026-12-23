"""relay-unit.py <home>: the unit block of harness eca-relay: ecatty's LeaveKeys, Records and clean() as installed; prints "ok N" or raises."""
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1] + '/lib/base')
import aos_path  # noqa: F401
from ecatty import LeaveKeys, Records, clean, record, size_record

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
]:
    eq(run(*chunks), want, chunks)
    whole = b''.join(chunks)
    eq(run(*[whole[i:i + 1] for i in range(len(whole))])[1], want[1], ('bytewise', chunks))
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
