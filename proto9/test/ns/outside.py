#!/usr/bin/env python3
# outside.py: for ns-outside: `world` runs a command in a user and mount namespace with keys of its own; `keys` tries those keys.
# world DIR CMD...: CMD runs as an ordinary program; while it runs, a file DIR/ask-N holding "mount PATH" or "umount PATH"
# (a tmpfs, below DIR's parent only) is done and answered by DIR/did-N ("0" or the errno). DIR/userns names the user
# namespace, DIR/keys.json the serials of the marker keys (no file on a machine whose syscall numbers are not known here).
# keys FILE: tries the keys of FILE and prints "name=reached" or "name=errno N", and "own=ok" for a key in its own @s.
# The only keyrings touched are the new ones of the test's own user namespace; no other key is listed or read.
import ctypes, json, os, platform, subprocess, sys, time

LIBC = ctypes.CDLL(None, use_errno=True)
NUMBERS = {'x86_64': (248, 250), 'aarch64': (217, 219), 'riscv64': (217, 219)}      # add_key, keyctl
GET_ID, JOIN, UPDATE, LINK, UNLINK, READ = 0, 1, 2, 8, 9, 11
SESSION, USER, USER_SESSION = -3, -4, -5      # @s, @u, @us
MS_REC, MS_SHARED = 16384, 1 << 20
LIFE = 300      # seconds CMD may take: a stop for a harness that hangs


def syscall(*a):
    """-> the result, or minus the errno."""
    r = LIBC.syscall(*[ctypes.c_long(x) if isinstance(x, int) else x for x in a])
    return r if r >= 0 else -ctypes.get_errno()


def keyctl(op, *a):
    return syscall(NUMBERS[platform.machine()][1], op, *a)


def add_key(desc, data, ring):
    return syscall(NUMBERS[platform.machine()][0], b'user', desc, data, len(data), ring)


def put(path, text):
    with open(path + '.new', 'w') as f:
        f.write(text)
    os.rename(path + '.new', path)


def made(n, what):
    if n <= 0:
        sys.exit(f'outside.py: {what}: errno {-n}')
    return n


def make_keys(d):
    made(keyctl(JOIN, None), 'a new session keyring')
    k = {name: made(add_key(b'aos-test-' + name.encode(), b'MARK', ring), f'add_key {name}')
         for name, ring in (('s', SESSION), ('u', USER), ('us', USER_SESSION))}
    k['ur'] = made(keyctl(GET_ID, USER, 1), '@u')
    k['usr'] = made(keyctl(GET_ID, USER_SESSION, 1), '@us')
    put(d + '/keys.json', json.dumps(k))


def serve(d, n):
    """Do the request DIR/ask-n when it is there -> the number of the next one."""
    try:
        with open(f'{d}/ask-{n}') as f:
            op, path = f.read().rstrip('\n').split(' ', 1)
    except FileNotFoundError:
        return n
    if not os.path.realpath(path).startswith(os.path.dirname(d) + '/'):
        sys.exit(f'outside.py: {path} is not in the work folder')
    if op == 'mount':
        r = LIBC.mount(b'tmpfs', path.encode(), b'tmpfs', 0, None)
    else:
        r = LIBC.umount2(path.encode(), 0)
    put(f'{d}/did-{n}', str(ctypes.get_errno() if r else 0))
    return n + 1


def world(d, cmd):
    d = os.path.realpath(d)
    uid, gid = os.getuid(), os.getgid()      # before the unshare: afterwards they read as nobody
    os.unshare(os.CLONE_NEWUSER | os.CLONE_NEWNS)
    for name, text in (('setgroups', 'deny'), ('uid_map', f'{uid} {uid} 1'), ('gid_map', f'{gid} {gid} 1')):
        with open('/proc/self/' + name, 'w') as f:
            f.write(text)
    if LIBC.mount(None, b'/', None, MS_REC | MS_SHARED, None):
        sys.exit(f'outside.py: / cannot be made shared: errno {ctypes.get_errno()}')
    if platform.machine() in NUMBERS:
        make_keys(d)
    put(d + '/userns', os.readlink('/proc/self/ns/user'))
    p = subprocess.Popen(cmd, env=dict(os.environ, NSOUT_WORLD=d))      # not uid 0: the exec drops the rights
    n, end = 1, time.monotonic() + LIFE
    while p.poll() is None:
        n = serve(d, n)
        if time.monotonic() > end:
            print(f'FAIL the harness took more than {LIFE} s', flush=True)
            p.terminate()
            try:
                p.wait(10)
            except subprocess.TimeoutExpired:
                p.kill()
            return 1
        time.sleep(0.02)
    return p.returncode


def read(key):
    buf = ctypes.create_string_buffer(16)
    return keyctl(READ, key, buf, len(buf))


def say(name, n):
    print(f'{name}=reached' if n >= 0 else f'{name}=errno {-n}', flush=True)


def keys(path):
    with open(path) as f:
        k = json.load(f)
    say('session-read', read(k['s']))
    say('session-update', keyctl(UPDATE, k['s'], b'CHGD', 4))
    say('user-read', read(k['u']))
    say('usersession-read', read(k['us']))
    for name, ring, key in (('user-linked', k['ur'], k['u']), ('usersession-linked', k['usr'], k['us'])):
        linked = keyctl(LINK, ring, SESSION)
        say(name, linked if linked < 0 else read(key))
        if linked >= 0:
            keyctl(UNLINK, ring, SESSION)      # the next to try finds @s as this one did
    own = add_key(b'aos-test-own', b'OWN', SESSION)
    n = own if own < 0 else read(own)
    print('own=ok' if n == 3 else f'own=errno {-n}', flush=True)


def main(argv):
    if len(argv) >= 3 and argv[0] == 'world':
        return world(argv[1], argv[2:])
    if len(argv) == 2 and argv[0] == 'keys':
        if platform.machine() in NUMBERS:
            keys(argv[1])
        return 0
    print('usage: outside.py world DIR CMD... | outside.py keys FILE', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
