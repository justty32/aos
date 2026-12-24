"""tty-hops.py: run by tty.py with its names: a request a real kernel passes on (`kernel procs <id>`, several hops) shows like one asked of the proc itself."""
R, BOXED = sys.argv[3], sys.argv[4:] == ['1']
RP, A = R + '/kernel/procs/', R + '/kernel/procs/A'
HRAW, HSHOWN = b'w\x1b[2J\xc2\x9b\x9b\xff\r' + ZH + b'\n', b'w?[2J????' + ZH + b'\n'
ERAW2, ESHOWN2 = b'z\x07\x1b]0;t\x07\xc0\n', b'z??]0;t??\n'
REPLY = [o(HRAW), e(ERAW2), x(7)]
PIPES = ('pipe', 'pipe')


def add(kernel, folder):
    got = run(['aos', 'req', kernel, 'kernel', 'add', folder], *PIPES)
    ok('hops-setup-add-' + os.path.basename(folder), got[:2] == (0, (os.path.basename(folder) + '\n').encode()), 'got %r' % (got,))


# the server folders: P (shut in) and Q (not) are tty.py's; B, S shut in and C not; O2 outside every box, its .sock a link into P
B, C, SH, O2 = K + 'B', K + 'C', K + 'S', W + '/out2/O2'
for d in (B, SH):
    os.makedirs(d + '/ns')
    with open(d + '/ns/list.json', 'w') as fh:
        fh.write('{}\n')
os.makedirs(C)
os.makedirs(O2)
for d in (B, C, SH):
    S.sock(d + '/.sock')
os.symlink(P + '/.sock', O2 + '/.sock')
for d in (P, Q, SH, O2):
    add(R, d)
for d in (B, C):
    add(A, d)


def shut(name, words, x_=R, line='hi', verbs=('req',), reply=REPLY, shown=HSHOWN, eshown=ESHOWN2):
    """To a pty replaced, to pipes raw, exit code 7; the proc got LINE (None: an exec'd one, not watched)."""
    for verb in verbs:
        for tag, out, err, modes, safe in (('shut-%s-%s-pty', shown, eshown, ('pty', 'pty'), 'oe'), ('raw-%s-%s-pipe', HRAW, ERAW2, PIPES, '')):
            tag = tag % (name, verb)
            check(tag, reply, out, err, rc=7, x_=x_, verb=verb, words=words, modes=modes, safe=safe)
            if line:
                ok(tag + '-asked', S.seen == [line], 'server got %r, want %r' % (S.seen, [line]))


def raw(name, words, x_=R, line='hi', verbs=('req',)):
    """Not shut in: raw on a pty."""
    for verb in verbs:
        tag = 'raw-%s-%s-pty' % (name, verb)
        check(tag, REPLY, HRAW, ERAW2, rc=7, x_=x_, verb=verb, words=words)
        ok(tag + '-asked', S.seen == [line], 'server got %r, want %r' % (S.seen, [line]))


def via(*ids):
    return tuple(w for i in ids for w in ('kernel', 'procs', i)) + ('hi',)


BOTH = ('req', 'call')
shut('hop1', via('P'), verbs=BOTH)
raw('hop1-notshut', via('Q'), verbs=BOTH)
shut('hop2', via('A', 'B'), verbs=BOTH)
raw('hop2-notshut', via('A', 'C'), verbs=BOTH)
shut('first-level', via('S'))
shut('first-level-more', via('S', 'nosuch'), line='kernel procs nosuch hi')
shut('sock-link-out', via('O2'), verbs=BOTH)

# one stream a terminal, the other not
for name, words in (('hop1', via('P')), ('hop2', via('A', 'B'))):
    check('shut-%s-pty-out-pipe-err' % name, REPLY, HSHOWN, ERAW2, rc=7, x_=R, words=words, modes=('pty', 'pipe'), safe='o')
    check('shut-%s-pipe-out-pty-err' % name, REPLY, HRAW, ESHOWN2, rc=7, x_=R, words=words, modes=('pipe', 'pty'), safe='e')

# other spellings of the kernel
for link, to in (('klink', R + '/.sock'), ('kalias.sock', R + '/.sock'), ('kdir', R)):
    os.symlink(to, W + '/' + link)
for name, where, lead in (('aspect', R + '/kernel', ()), ('sock-named', R + '/.sock', ('kernel',)), ('link-to-sock', W + '/klink', ('kernel',)),
                          ('name-dot-sock', W + '/kalias', ('kernel',)), ('link-to-folder', W + '/kdir', ('kernel',))):
    shut(name, lead + ('procs', 'P', 'hi'), x_=where, verbs=BOTH)
    raw(name + '-notshut', lead + ('procs', 'Q', 'hi'), x_=where)
here = os.getcwd()
os.chdir(R)
shut('relative', via('P'), x_='.', verbs=BOTH)
raw('relative-notshut', via('Q'), x_='.')
shut('relative-hop2', via('A', 'B'), x_='.')
os.chdir(here)

# words that look alike and pass nothing on
raw('words-direct', ('hi', 'kernel', 'procs', 'P'), x_=Q, line='hi kernel procs P')
raw('words-after-proc', ('kernel', 'procs', 'Q', 'hi', 'kernel', 'procs', 'P'), line='hi kernel procs P')


def same(name, words, rc, text):
    """The kernel's own words: the same on a pty as piped, and readable."""
    a, b = run(['aos', 'req', R] + list(words)), run(['aos', 'req', R] + list(words), *PIPES)
    ok(name, a == b and a[0] == rc and text in a[1] + a[2] and clean(a[1]) and clean(a[2]), 'want rc=%d %r\npty  %r\npipe %r' % (rc, text, a, b))


same('kernel-ls-pty', ('kernel', 'ls'), 0, b'P\nQ\nS\n')
same('unknown-id-pty', ('kernel', 'procs', 'nosuch', 'hi'), 127, b'no proc "nosuch"')
same('unknown-id-hop2-pty', ('kernel', 'procs', 'A', 'kernel', 'procs', 'nosuch', 'hi'), 127, b'no proc "nosuch"')
same('stopped-note-pty', ('kernel', 'procs', 'zz', 'hi'), 127, b'(zz is stopped: ')

if BOXED:      # truly exec'd with a namespace: tty-kernel.sh's hb answers the same bytes
    for name, words in (('exec-hop1', via('hb')), ('exec-hop2', via('A', 'hb2'))):
        shut(name, words, line=None, verbs=BOTH, reply=[])
    shut('exec-direct', ('hi',), x_=RP + 'hb', line=None, reply=[])
    same('exec-stopped-note-pty', ('kernel', 'procs', 'zb', 'hi'), 127, b'(zb is stopped: ')
