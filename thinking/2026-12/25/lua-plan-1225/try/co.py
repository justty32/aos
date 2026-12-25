#!/usr/bin/env python3
# How long `get` takes while 20 `ask`s wait 5 s on a fake slow server (runs co.lua). usage: co.py DIR (sockets go there; needs `aos` on PATH for the last line)
import os, socket, subprocess, sys, threading, time, statistics as st
P = os.path.dirname(os.path.abspath(__file__)); E = sys.argv[1]; me, slow = E + '/co.sock', E + '/slow.sock'
for p in (me, slow):
    if os.path.lexists(p): os.unlink(p)
s = socket.socket(socket.AF_UNIX); s.bind(slow); s.listen(128)
def answer(c):
    c.recv(100); time.sleep(5); c.sendall(b'late\n'); c.close()
def acc():
    while True: threading.Thread(target=answer, args=(s.accept()[0],), daemon=True).start()
threading.Thread(target=acc, daemon=True).start()
p = subprocess.Popen(['luajit', P + '/co.lua', me, slow])
def conn(word):
    c = socket.socket(socket.AF_UNIX); c.connect(me); c.sendall(word + b'\n'); return c
def read(c):
    b = b''
    while True:
        d = c.recv(65536)
        if not d: c.close(); return b
        b += d
def get():
    t = time.perf_counter(); r = read(conn(b'get')); assert r.startswith(b'o '), r
    return (time.perf_counter() - t) * 1000
def cpu():
    f = open(f'/proc/{p.pid}/stat').read().rsplit(')', 1)[1].split(); return (int(f[11]) + int(f[12])) / os.sysconf('SC_CLK_TCK')
def pss():
    return next(int(l.split()[1]) for l in open(f'/proc/{p.pid}/smaps_rollup') if l.startswith('Pss:'))
def show(label, v):
    b = [st.mean(v[i*len(v)//10:(i+1)*len(v)//10]) for i in range(10)]; q = sorted(v)
    print('%-22s n=%d median %.3f p99 %.3f worst %.2f ms; lowest/median batch mean %.3f/%.3f' % (label, len(v), st.median(v), q[int(.99*len(q))], q[-1], min(b), st.median(b)))
time.sleep(0.3)
try:
    for i in range(200): get()
    show('0 pending', [get() for i in range(2000)])
    for run in (1, 2):
        print('load', open('/proc/loadavg').read().split()[0], 'Pss idle kB', pss())
        t0 = time.perf_counter(); c0 = cpu(); asks = [conn(b'ask') for i in range(20)]
        v = []
        while time.perf_counter() - t0 < 4.8: v.append(get()); time.sleep(0.001)
        print('Pss with 20 pending kB', pss())
        while time.perf_counter() - t0 < 5.3: v.append(get()); time.sleep(0.001)
        show('20 pending (run %d)' % run, v)
        r = [read(c) for c in asks]
        print('asks ok', sum(x == b'o 5\nlate\nx 0\n' for x in r), '/ 20, all back after %.2f s; server CPU %.2f s' % (time.perf_counter() - t0, cpu() - c0))
    print('aos req:', subprocess.run(['aos', 'req', me, 'get'], capture_output=True, stdin=subprocess.DEVNULL))
finally:
    p.terminate(); p.wait()
