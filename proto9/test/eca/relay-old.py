"""relay-old.py: fake agents for harness eca-relay. NAME=DIR: a .sock in DIR, every request logged in <work>/log.NAME. NAME "cut": a reply that
is not whole; NAME "open": "eca tty" answered as by an older aos, "eca open" answered;
NAME "oldkey": an aos that relays but knows no leave key; any other: the usage line of an older aos, exit 2."""
import os, socket, sys, threading

work = sys.argv[1]
USAGE = b'error: usage: eca open [-a] [--wait [S]] | close | watch | peek <command>\n'


def answer(c, name):
    line = c.makefile('rb').readline().decode().strip()
    if line:
        with open(work + '/log.' + name, 'a') as fh:
            fh.write(line + '\n')
        if name == 'oldkey' and line == 'eca tty':
            c.sendall(b'x 0\n')
        elif name == 'oldkey' and line.startswith('eca open'):
            c.sendall(b'o 19\naos-eca-0000000000\nx 0\n')
        elif name == 'oldkey':
            old = b'usage: eca tty [<rows> <cols> <TERM>]\n'
            c.sendall(b'o %d\n%sx 2\n' % (len(old), old))
        elif name == 'cut':
            c.sendall(b'o 100\nhalf')
        elif name == 'open' and line.startswith('eca open'):
            c.sendall(b'o 19\naos-eca-0000000000\nx 0\n')
        else:
            c.sendall(b'o %d\n%sx 2\n' % (len(USAGE), USAGE))
    c.close()


def serve(name, s):
    while True:
        c, _ = s.accept()
        answer(c, name)


for a in sys.argv[2:]:
    name, d = a.split('=', 1)
    s = socket.socket(socket.AF_UNIX)
    os.chdir(d)      # a short name: the path may be over the limit of a unix socket
    s.bind('.sock')
    s.listen(8)
    threading.Thread(target=serve, args=(name, s), daemon=True).start()
with open(work + '/old.ready', 'w') as fh:
    fh.write('ok\n')
threading.Event().wait()
