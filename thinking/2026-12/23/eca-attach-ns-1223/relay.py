# relay.py: the tmux client runs in an empty box on a pty of its own; only bytes cross. usage: relay.py SOCKET SESSION
import fcntl, os, pty, select, signal, socket, struct, subprocess, sys, termios, tty

def inner(sk, name, fd):                     # in the box
    s = socket.socket(fileno=fd)
    pid, m = pty.fork()
    if pid == 0:
        s.close()
        os.execv('/usr/bin/tmux', ['tmux', '-S', sk, 'attach', '-t', '=' + name])
    buf = b''
    while True:
        r = select.select([m, s], [], [])[0]
        if m in r:
            try: d = os.read(m, 4096)
            except OSError: break
            if not d: break
            s.sendall(d)
        if s in r:
            d = s.recv(4096)
            if not d: break
            buf += d
            while len(buf) >= 3 and len(buf) >= 3 + struct.unpack('>H', buf[1:3])[0]:
                n = struct.unpack('>H', buf[1:3])[0]
                k, p, buf = buf[:1], buf[3:3 + n], buf[3 + n:]
                if k == b'd': os.write(m, p)
                else: fcntl.ioctl(m, termios.TIOCSWINSZ, p)
    sys.exit(os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]))

def outer(sk, name):                         # on the person's terminal
    a, b = socket.socketpair()
    me, d = os.path.realpath(__file__), os.path.dirname(sk)
    box = ['bwrap', '--die-with-parent', '--new-session', '--unshare-user', '--unshare-pid', '--unshare-net', '--unshare-ipc',
           '--ro-bind', '/usr', '/usr', '--symlink', 'usr/bin', '/bin', '--symlink', 'usr/lib', '/lib', '--symlink', 'usr/lib64', '/lib64',
           '--ro-bind-try', '/etc/ld.so.cache', '/etc/ld.so.cache', '--proc', '/proc', '--dev', '/dev', '--tmpfs', '/tmp',
           '--ro-bind', d, d, '--ro-bind', me, '/relay.py', '--remount-ro', '/', '--clearenv', '--setenv', 'TERM', os.environ['TERM'],
           '--setenv', 'LANG', os.environ.get('LANG', 'C.UTF-8'), '--', '/usr/bin/python3', '-I', '/relay.py', '--inner', sk, name, str(b.fileno())]
    send = lambda k, p: a.sendall(k + struct.pack('>H', len(p)) + p)
    size = lambda *_: send(b'w', fcntl.ioctl(0, termios.TIOCGWINSZ, b'\0' * 8))
    old = termios.tcgetattr(0)
    size()
    q = subprocess.Popen(box, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, pass_fds=[b.fileno()])
    b.close()
    signal.signal(signal.SIGWINCH, size)
    try:
        tty.setraw(0)
        while True:
            r = select.select([0, a], [], [])[0]
            if 0 in r: send(b'd', os.read(0, 4096))
            if a in r:
                d = a.recv(4096)
                if not d: break
                os.write(1, d)
    finally:
        termios.tcsetattr(0, termios.TCSADRAIN, old)
    return q.wait()

if sys.argv[1] == '--inner':
    inner(sys.argv[2], sys.argv[3], int(sys.argv[4]))
else:
    sys.exit(outer(sys.argv[1], sys.argv[2]))
