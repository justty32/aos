"""tty.py: the cases of ns-tty (argv: home, work, kernel, boxed): bytes for splits, o and e, terminals and pipes; more in tty-ways.py and tty-hops.py (kernels)."""
import os, sys
HERE = os.path.dirname(os.path.realpath(__file__))
if sys.path and os.path.realpath(sys.path[0] or '.') == HERE:
    del sys.path[0]      # this file is named like the stdlib's tty: no import may find it
import runpy

H, W = sys.argv[1], sys.argv[2]
L = runpy.run_path(HERE + '/tty-srv.py')
S, run, WAIT = L['Server'](H), L['run'], L['WAIT']
K = W + '/k/kernel/procs/'
P, Q, F, G, M, O = K + 'P', K + 'Q', K + 'F', K + 'G', K + 'M', W + '/O'
for x in (P, Q):
    S.sock(x + '/.sock')
    S.sock(x + '/agent/.sock')
S.sock(M + '/d\x1b/.sock')
for x in (F, G):
    S.pipes(x)
count = [0, 0]


def ok(name, good, detail=''):
    count[0 if good else 1] += 1
    print(('PASS ' if good else 'FAIL ') + name)
    if not good:
        print('  | ' + detail[:900].replace('\n', '\n  | '))
    sys.stdout.flush()


def clean(b):
    """Nothing in b but newline, tab, printable ASCII and valid multi-byte characters that are not C1."""
    try:
        return all(c in '\n\t' or ' ' <= c < '\x7f' or c >= '\xa0' for c in b.decode('utf-8'))
    except UnicodeDecodeError:
        return False


def o(b):
    return b'o %d\n' % len(b) + b


def e(b):
    return b'e %d\n' % len(b) + b


def x(n=0):
    return b'x %d\n' % n


def cut(frame, *at):
    """One frame sent in pieces, cut at these offsets into its data."""
    h = frame.index(b'\n') + 1
    ps = [0] + [h + a for a in at] + [len(frame)]
    return [frame[a:b] for a, b in zip(ps, ps[1:])]


def check(name, pieces, out, err=b'', rc=0, x_=None, modes=('pty', 'pty'), words=('hi',), verb='req', safe=()):
    """aos VERB x_ WORDS answered by pieces: exit code and both streams exactly; safe: the streams ('o', 'e') that must also be clean()."""
    S.script, S.seen[:] = list(pieces), []
    got = run(['aos', verb, x_ or P] + list(words), *modes)
    good = got == (rc, out, err) and all(clean(got[1 if s == 'o' else 2]) for s in safe)
    ok(name, good, 'want rc=%r out=%r err=%r\ngot  rc=%r out=%r err=%r\nasked %r' % ((rc, out, err) + got + (S.seen,)))


ANSI = b'a\x1b[31mred\x1b]0;title\x07b\x1bcc\rd\x08e\x00f\x7fg\n'
ANSI_Q = b'a?[31mred?]0;title?b?cc?d?e?f?g\n'
C1 = b'r\x9b31m u\xc2\x9b2J \xc2\x80\xc2\x9f end\n'
C1_Q = b'r?31m u?2J ?? end\n'
BAD = b'\xff|\xc0\x80|\xed\xa0\x80|\xf4\x90\x80\x80|\xc2|\xe4\xb8|ok\n'
BAD_Q = b'?|??|???|????|?|??|ok\n'
GOOD = '中文 🎉 é\xa0\ufffd\ttab\nline\n'.encode()
ZH, EMO = '中'.encode(), '🎉'.encode()
for tag, raw, shown in (('ansi', ANSI, ANSI_Q), ('c1', C1, C1_Q), ('not-utf8', BAD, BAD_Q), ('cut-at-end', b'x\xe4\xb8', b'x??'),
                        ('lead-at-end', b'x\xf0', b'x?')):
    check('shut-pty-o-' + tag, [o(raw), x()], shown, safe='o')
    check('shut-pty-e-' + tag, [e(raw), x()], b'', shown, safe='e')
check('raw-shut-pty-o-chinese', [o(GOOD), x()], GOOD)
check('raw-shut-pty-e-chinese', [e(GOOD), x()], b'', GOOD)

# splits: across two frames, and across two sends inside one frame
check('shut-split-esc-sends', cut(o(b'A\x1b[2JB\n'), 2) + [x()], b'A?[2JB\n')
check('raw-split-chinese-frames', [o(b'<' + ZH[:1]), o(ZH[1:] + b'>'), x()], b'<' + ZH + b'>')
check('raw-split-chinese-sends', cut(o(b'<' + ZH + b'>'), 3) + [x()], b'<' + ZH + b'>')
check('raw-split-emoji-four-frames', [o(EMO[i:i + 1]) for i in range(4)] + [x()], EMO)
check('raw-split-every-byte', [bytes([c]) for c in o(ZH + EMO + b'\n') + e(ZH) + x()], ZH + EMO + b'\n', ZH)
check('shut-split-c1-frames', [o(b'<\xc2'), o(b'\x9b>'), x()], b'<?>')
check('shut-split-c1-sends', cut(o(b'<\xc2\x9b>'), 2) + [x()], b'<?>')
check('shut-split-e-c1-frames', [e(b'<\xc2'), e(b'\x9b>'), x()], b'', b'<?>')
check('shut-split-bad-then-ascii', [o(b'<\xe4'), o(b'A>'), x()], b'<?A>')
check('raw-split-across-other-stream', [o(ZH[:1]), e(ZH[:2]), o(ZH[1:]), e(ZH[2:]), x()], ZH, ZH)
check('shut-split-across-other-stream', [o(b'\xc2'), e(b'\x1b'), o(b'\x9b'), x()], b'?', b'?')

# terminals and pipes
both = [o(ANSI + C1 + BAD), e(C1 + ANSI + BAD), x()]
RO, RE, QO, QE = ANSI + C1 + BAD, C1 + ANSI + BAD, ANSI_Q + C1_Q + BAD_Q, C1_Q + ANSI_Q + BAD_Q
check('shut-pty-both', both, QO, QE, safe='oe')
check('raw-shut-pipes', both, RO, RE, modes=('pipe', 'pipe'))
check('shut-pty-out-pipe-err', both, QO, RE, modes=('pty', 'pipe'), safe='o')
check('shut-pipe-out-pty-err', both, RO, QE, modes=('pipe', 'pty'), safe='e')
check('raw-notshut-pty', both, RO, RE, x_=Q)
check('raw-notshut-call-pty', both, RO, RE, x_=Q, verb='call')
ALL = bytes(range(256))
ALL_Q = b'?' * 9 + b'\t\n' + b'?' * 21 + bytes(range(32, 127)) + b'?' * 129
check('shut-pty-o-all-256', [o(ALL), x()], ALL_Q, safe='o')
check('shut-pty-e-all-256', [e(ALL), x()], b'', ALL_Q, safe='e')
check('shut-pty-o-all-256-bytewise', [o(ALL[i:i + 1]) for i in range(0, 256)] + [x()], ALL_Q, safe='o')
check('raw-pipe-all-256', [o(ALL), x()], ALL, modes=('pipe', 'pipe'))
check('shut-exit-code', [o(b'\x1b\n'), x(7)], b'?\n', rc=7)
check('raw-exit-code', [o(b'hi\n'), x(7)], b'hi\n', rc=7)

# over .in/.out
check('shut-inout-pty', both, QO, QE, x_=F, safe='oe')
check('shut-inout-split', [o(b'<' + ZH[:1]), o(ZH[1:] + b'\xc2'), o(b'\x9b>'), x()], b'<' + ZH + b'?>', x_=F)
check('raw-inout-pipes', both, RO, RE, x_=F, modes=('pipe', 'pipe'))
check('raw-inout-notshut-pty', both, RO, RE, x_=G)

# streaming: the first piece is on the terminal before the second is sent
for tag, fr, at in (('o', o, 0), ('e', e, 1)):
    S.script, S.go = [fr(b'first\x1b\n'), WAIT, fr(b'second\n'), x()], type(S.go)()
    S.waited = None

    def seen(a, b, at=at):
        if b'first' in (a, b)[at] and b'\n' in (a, b)[at]:
            S.go.set()
    got = run(['aos', 'req', P, 'hi'], seen=seen)
    ok('raw-stream-%s-first-piece' % tag, got[0] == 0 and S.waited is True, 'waited=%r got %r' % (S.waited, got))
    ok('shut-stream-%s-bytes' % tag, got[1 + at] == b'first?\nsecond\n', 'got %r' % (got,))

runpy.run_path(HERE + '/tty-ways.py', init_globals=globals())
if sys.argv[3]:      # empty: tty-kernel.sh could not boot
    runpy.run_path(HERE + '/tty-hops.py', init_globals=globals())
with open(W + '/count', 'w') as fh:
    fh.write('%d %d\n' % tuple(count))
