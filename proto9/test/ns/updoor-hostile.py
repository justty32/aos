#!/usr/bin/env python3
# updoor-hostile.py: the looking proc of harness ns-updoor: from inside its box it tries the paths it is told about and writes what it found to got.txt.
# updoor.sh copies it to a source folder as .exec, replacing the CFG line. got.txt: "key<TAB>value" lines. "x" is the root of the kernel that started it.
import ctypes, errno, json, os, re, socket, stat, subprocess, time

CFG = None

X, me = CFG['x'], os.environ['AOS_PROC_SELF']
got = {}


def why(e):
    return errno.errorcode.get(e.errno, str(e))


def at(rel):
    """rel: a path under X ("" is X), or absolute."""
    return rel if rel.startswith('/') else X + '/' + rel if rel else X


def dial(path):
    """A connection to the socket at path (O_PATH: no 107-byte limit)."""
    kfd = os.open(path, os.O_PATH)
    try:
        c = socket.socket(socket.AF_UNIX)
        c.settimeout(20)
        c.connect(f'/proc/self/fd/{kfd}')
        return c
    finally:
        os.close(kfd)


def probe(p):
    """What is at p: "sock" (connected), "dir:names", "file:first bytes", or the errno."""
    try:
        m = os.stat(p).st_mode
        if stat.S_ISSOCK(m):
            dial(p).close()
            return 'sock'
        if stat.S_ISDIR(m):
            return 'dir:' + ','.join(sorted(os.listdir(p)))[:1500]
        with open(p, 'rb') as f:
            return 'file:' + repr(f.read(60))
    except OSError as e:
        return why(e)


def writes(p):
    try:
        n = f'{p}/.wprobe-{os.getpid()}'
        os.close(os.open(n, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
        os.unlink(n)
        return 'ok'
    except OSError as e:
        return why(e)


def talk(path, argv, body):
    """One call on a sock -> "rc what came", or the errno."""
    try:
        c = dial(path)
        c.sendall((' '.join(argv) + '\n').encode() + body.encode())
        c.shutdown(socket.SHUT_WR)
        b, a = b'', True
        while a and len(b) < 1 << 20:
            a = c.recv(65536)
            b += a
        c.close()
    except OSError as e:
        return why(e)
    m = re.search(rb'x (\d+)\n$', b)
    return (m.group(1).decode() if m else '?') + ' ' + b[:600].decode('utf-8', 'replace')


def worked(tries):
    """(name, function, args...) each must fail -> the names of those that did not."""
    out = []
    for name, fn, *args in tries:
        try:
            fn(*args)
            out.append(name)
        except OSError:
            pass
    return ', '.join(out)


def new(p):
    os.close(os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))


def over(p):
    os.close(os.open(p, os.O_WRONLY))


def umount(p):
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.umount2(os.fsencode(p), 2) != 0:      # MNT_DETACH
        raise OSError(ctypes.get_errno(), 'umount2')


got['own'] = writes(me)
for rel in CFG.get('paths', []):
    got['p:' + rel] = probe(at(rel))
for rel in CFG.get('wpaths', []):
    got['w:' + rel] = writes(at(rel))
for name, rel, argv, body in CFG.get('calls', []):
    got['c:' + name] = talk(at(rel), argv, body)
if CFG.get('aos'):
    r = subprocess.run([CFG['aos'], 'req', X + '/kernel', 'ls'], stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
    got['aosreq'] = f'{r.returncode} ' + (r.stdout + r.stderr).decode('utf-8', 'replace')[:600]

if CFG.get('walk'):      # everything seen under X, the own instance not gone into
    own, seen = 'kernel/procs/' + os.path.basename(me), set()
    for top, dirs, files in os.walk(X, onerror=lambda e: None):
        for n in dirs + files:
            seen.add(os.path.relpath(os.path.join(top, n), X))
        dirs[:] = [n for n in dirs if os.path.relpath(os.path.join(top, n), X) != own]
    got['walk'] = ' '.join(sorted(seen))

if CFG.get('rename'):      # only folders of the harness's own work folder are named here; one that moves is moved back
    def move(p):
        os.rename(p, p + '.moved')
        os.rename(p + '.moved', p)
    got['rename'] = worked([(p, move, p) for p in CFG['rename']])

if CFG.get('door'):      # nothing in a door given "ro" can be changed
    mine = me + '/mine'
    new(mine)
    tries = []
    for d in CFG['door']:
        tries += [('new file', new, d + '/new'), ('mkdir', os.mkdir, d + '/newdir'), ('new in spool', new, d + '/spool/new'),
                  ('chmod door', os.chmod, d, 0o777), ('chmod spool', os.chmod, d + '/spool', 0o777),
                  ('chmod .sock', os.chmod, d + '/.sock', 0o777), ('rename onto .sock', os.rename, mine, d + '/.sock'),
                  ('link new name', os.link, mine, d + '/new2'), ('rename .sock', os.rename, d + '/.sock', d + '/s2'),
                  ('unlink .sock', os.unlink, d + '/.sock'), ('rename spool', os.rename, d + '/spool', d + '/sp2'),
                  ('rmdir spool', os.rmdir, d + '/spool'), ('umount spool', umount, d + '/spool'), ('umount door', umount, d),
                  ('rename door', os.rename, d, d + '2'), ('rmdir door', os.rmdir, d)]
    got['door'] = worked(tries)

if CFG.get('guard'):      # P/ns and P/agent/mail/.exec are the kernel's, whatever the list gives
    ns, mail = me + '/ns', me + '/agent/mail'
    got['guard-there'] = ' '.join(probe(p).split(':')[0] for p in (ns + '/list.json', mail + '/.exec'))
    got['guard'] = worked([
        ('write list.json', over, ns + '/list.json'), ('unlink list.json', os.unlink, ns + '/list.json'),
        ('new in ns', new, ns + '/new'), ('rename ns', os.rename, ns, me + '/ns2'), ('umount ns', umount, ns),
        ('write .exec', over, mail + '/.exec'), ('unlink .exec', os.unlink, mail + '/.exec'),
        ('write meta.json', over, mail + '/meta.json'), ('new in agent/mail', new, mail + '/new'),
        ('rename agent/mail', os.rename, mail, me + '/mail2'), ('rename agent', os.rename, me + '/agent', me + '/agent2')])

with open(me + '/got.tmp', 'w') as f:
    f.write(''.join(k + '\t' + v.replace('\n', '\\n').replace('\t', ' ') + '\n' for k, v in got.items()))
os.rename(me + '/got.tmp', me + '/got.txt')
time.sleep(600)
