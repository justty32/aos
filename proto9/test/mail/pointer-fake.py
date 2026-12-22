# pointer-fake.py: a fake agent on a pointer file: pointer-fake.py PTR SAVE MODE TOKEN HOME; MODE ok (answer the token "ok", then the request, a good reply), no, or mute (take the connection, say nothing).
import os, socket, sys
sys.path.insert(0, os.path.join(sys.argv[5], 'lib', 'base', 'req'))
import aos_wire
ptr, save, mode, token = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
s = socket.socket()
s.bind(('127.0.0.1', 0))
s.listen(8)
if mode == 'mute':
    conns = []
with open(ptr + '.tmp', 'w') as f:
    f.write(f'tcp 127.0.0.1:{s.getsockname()[1]} {token}\n')
os.rename(ptr + '.tmp', ptr)
while True:
    c, _ = s.accept()
    if mode == 'mute':
        conns.append(c)
        continue
    f = c.makefile('rb')
    try:      # a probe (token, then closed) must not stop us
        if f.readline().strip() == token.encode():
            c.sendall(b'ok\n' if mode == 'ok' else b'no\n')
            got = f.read() if mode == 'ok' else b''
            if got:
                with open(save, 'wb') as o:
                    o.write(got)
                c.sendall(aos_wire.trailer(0))
    except OSError:
        pass
    c.close()
    f.close()
