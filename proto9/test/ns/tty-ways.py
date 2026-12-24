"""tty-ways.py: run by tty.py with its names: every way a reply reaches the caller (req, call, eca, mail put, help, links in), and replies with no end frame."""
RAW = b'w\x1b[2J\xc2\x9b\x9b\r' + ZH + b'\n'
SHOWN = b'w?[2J???' + ZH + b'\n'
ERAW, ESHOWN = b'z\x07\xff\n', b'z??\n'
# name, verb, what follows X in the first argument, the other words, the first line the server must get
WAYS = (('req', 'req', '', ['hi'], 'hi'), ('call', 'call', '', ['hi'], 'hi'),
        ('call-eca', 'call', '', ['eca', 'peek', 'status'], 'eca peek status'),
        ('exec-eca', 'exec', '', ['eca', 'peek', 'status'], 'eca peek status'),
        ('exec-mail', 'exec', '/agent', ['mail', 'put'], 'mail put'),
        ('exec-mail-folder', 'exec', '/agent/mail', ['put'], 'mail put'),
        ('call-mail', 'call', '/agent/mail', ['put'], 'mail put'))
for name, verb, tail, words, line in WAYS:
    reply = [o(RAW), e(ERAW), x(7)]
    for tag, where, out, err, modes, safe in (('shut-way-%s-pty', P, SHOWN, ESHOWN, ('pty', 'pty'), 'oe'),
                                              ('raw-way-%s-pipe', P, RAW, ERAW, ('pipe', 'pipe'), ''),
                                              ('raw-way-%s-notshut-pty', Q, RAW, ERAW, ('pty', 'pty'), '')):
        check(tag % name, reply, out, err, rc=7, x_=where + tail, verb=verb, words=words, modes=modes, safe=safe)
        ok(tag % name + '-asked', S.seen == [line], 'server got %r, want %r' % (S.seen, [line]))

# from outside the box, leading in
for name, verb, where in (('link-req', 'req', O), ('link-call', 'call', O), ('link-sock-named', 'req', O + '/.sock')):
    check('shut-%s-pty' % name, [o(RAW), e(ERAW), x()], SHOWN, ESHOWN, x_=where, verb=verb, safe='oe')
    check('raw-%s-pipe' % name, [o(RAW), e(ERAW), x()], RAW, ERAW, x_=where, verb=verb, modes=('pipe', 'pipe'))

# help: valid UTF-8 only (aos help decodes its text); what is around the answer is taken from the piped run
HRAW = b'go\x1b]0;t\x07\tdo\xc2\x9b it\r' + ZH + b'\n'
HSHOWN = b'go?]0;t?\tdo? it?' + ZH + b'\n'
for name, where, shut in (('shut-help', P, True), ('help-notshut', Q, False)):
    S.script = [o(HRAW), x()]
    piped = run(['aos', 'help', where], 'pipe', 'pipe')
    ok('raw-%s-pipe' % name, piped[0] == 0 and HRAW in piped[1], 'got %r' % (piped,))
    tty = run(['aos', 'help', where])
    want = piped[1].replace(HRAW, HSHOWN) if shut else piped[1]
    ok('%s-pty' % (name if shut else 'raw-' + name), tty == (0, want, piped[2]) and (not shut or clean(tty[1])), 'want %r\ngot %r' % (want, tty))
S.script = [o(b'no\x1b[2J help here\x07\n'), x(1)]
got = run(['aos', 'help', P])
ok('shut-help-failed-note-pty', b'help gave exit code 1' in got[2] and clean(got[1]) and clean(got[2]), 'got %r' % (got,))


def cut_reply(name, pieces, verb='req', words=('hi',), modes=('pty', 'pty'), x_=None, want=(), safe=True):
    """No closing frame: exit 125; want: (stream 1 or 2, bytes): with aos's line in it, how it starts (and it ends with a newline),
    else all of it; safe: the pty streams are clean."""
    S.script = list(pieces)
    got = run(['aos', verb, x_ or P] + list(words), *modes)
    good = got[0] == 125 and all(got[i].startswith(s) and got[i].endswith(b'\n') if b'the reply from' in s else got[i] == s
                                 for i, s in want)
    good = good and (not safe or (clean(got[1]) and clean(got[2])))
    ok(name, good, 'want rc=125 %r\ngot %r' % (want, got))


HALF = [o(b'ab' + ZH[:1])]
cut_reply('shut-noend-o', HALF, want=((1, b'ab?'), (2, b'\naos: the reply from ')))
cut_reply('shut-noend-o-one-stream', HALF, modes=('pty', 'same'), want=((1, b'ab?\naos: the reply from '),))
cut_reply('shut-noend-o-two-bytes', [o(b'ab' + ZH[:2])], want=((1, b'ab??'), (2, b'\naos: the reply from ')))
cut_reply('shut-noend-e', [e(b'ab' + ZH[:1])], want=((2, b'ab?\naos: the reply from '),))
cut_reply('shut-noend-inout', HALF, x_=F, modes=('pty', 'same'), want=((1, b'ab?\naos: the reply from '),))
cut_reply('shut-noend-exec-eca', HALF, verb='exec', words=('eca', 'peek', 'status'), want=((1, b'ab?\nerror: the reply from '),))
cut_reply('raw-noend-pipes', HALF, modes=('pipe', 'pipe'), safe=False, want=((1, b'ab' + ZH[:1]), (2, b'\naos: the reply from ')))

# M: the path aos's own line names holds an ESC (the agent chose the folder name)
for verb in ('req', 'call'):
    S.script = [o(b'hi\n')]
    got = run(['aos', verb, M, 'hi'])
    ok('shut-esc-path-%s-pty' % verb, got[:2] == (125, b'hi\n') and b'/M/d?/.sock' in got[2] and clean(got[2]), 'got %r' % (got,))
    got = run(['aos', verb, M, 'hi'], 'pipe', 'pipe')
    ok('raw-esc-path-%s-pipe' % verb, got[:2] == (125, b'hi\n') and b'/M/d\x1b/.sock' in got[2], 'got %r' % (got,))
