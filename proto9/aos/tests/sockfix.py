# sockfix.py: test .sock servers for aos req -- usage: sockfix.py PATH:MODE...; MODE echo (argv and stdin, exit 0), rc3 (one line, exit 3), notrailer (one line, closes with no trailer).
import os, socket, sys, threading, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), '..'))
import aoswire
import aosreq


def one(c, mode):
    f = c.makefile('rb')
    argv = aoswire.read_argv_line(f.readline().decode())
    data = f.read()
    if mode == 'echo':
        out = b'argv=' + ''.join('[%s]' % a for a in argv).encode() + b'\nstdin=' + data + b'\n' + aoswire.trailer(0)
    elif mode == 'rc3':
        out = b'three\n' + aoswire.trailer(3)
    else:
        out = b'no trailer here\n'
    c.sendall(out)
    c.close()


def serve(path, mode):
    s = socket.socket(socket.AF_UNIX)
    aosreq.unix_addr(path, s.bind)
    s.listen(16)
    while True:
        c, _ = s.accept()
        threading.Thread(target=one, args=(c, mode), daemon=True).start()


for a in sys.argv[1:]:
    p, m = a.rsplit(':', 1)
    threading.Thread(target=serve, args=(p, m), daemon=True).start()
while True:
    time.sleep(60)
