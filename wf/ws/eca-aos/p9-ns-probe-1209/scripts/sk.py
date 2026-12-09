#!/usr/bin/env python3
# sk.py: tiny unix-socket probe: "sk.py serve PATH [N]" answers N connections with "pong from pid P"; "sk.py ask PATH" prints the answer (p9-ns-probe-1209).
import os, socket, sys
mode, path = sys.argv[1], sys.argv[2]
if mode == 'serve':
    if os.path.exists(path): os.unlink(path)
    s = socket.socket(socket.AF_UNIX); s.bind(path); s.listen(); print('listening', path, flush=True)
    for _ in range(int(sys.argv[3]) if len(sys.argv) > 3 else 1):
        c, _a = s.accept(); c.recv(100); c.sendall(f'pong from pid {os.getpid()}\n'.encode()); c.close()
    os.unlink(path)
else:
    c = socket.socket(socket.AF_UNIX)
    try:
        c.connect(path); c.sendall(b'ping'); print('ASK ok:', c.recv(100).decode().strip())
    except OSError as x:
        print('ASK fail:', x); sys.exit(1)
