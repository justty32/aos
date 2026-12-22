#!/usr/bin/env bash
# webchat-http.sh: harness webchat-http: webchat's HTTP port refuses a foreign Host and a negative Content-Length, caps connections, ends idle ones.
# No kernel, no browser: python3 runs wcpage's Server and handler on 127.0.0.1 with a stub W (token "x") and talks to it over sockets.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init webchat-http "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
cat > "$W/t.py" <<'EOS'
import socket, sys, threading, time
sys.path[:0] = [sys.argv[1] + '/lib/base', sys.argv[1] + '/lib/webchat']
import aos_path  # noqa: F401
import wcpage
wcpage.CONN_IDLE = 1          # read when the handler class is made
class W:
    token = 'x'
    def t_status(self): return 200, {'ok': True}
    def log(self, s): pass
srv = wcpage.Server(('127.0.0.1', 0), wcpage.make_handler(W()))
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
def req(raw, wait=3):
    s = socket.create_connection(('127.0.0.1', port), timeout=wait)
    s.sendall(raw.encode())
    try: data = s.recv(200)
    except socket.timeout: data = b'TIMEOUT'
    s.close(); return data.split(b'\r\n', 1)[0].decode(errors='replace')
get = 'GET /status HTTP/1.1\r\nHost: %s\r\nX-Aos-Bridge: x\r\nConnection: close\r\n\r\n'
print('own-host', req(get % f'127.0.0.1:{port}'))
print('localhost', req(get % f'localhost:{port}'))
print('foreign-host', req(get % f'evil.example:{port}'))
print('no-port', req(get % 'localhost'))
print('negative-length', req(f'POST /script/log HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nX-Aos-Bridge: x\r\nContent-Length: -1\r\n\r\n{{}}'))
idle = [socket.create_connection(('127.0.0.1', port)) for _ in range(wcpage.CONN_MAX)]
time.sleep(0.2)
s = socket.create_connection(('127.0.0.1', port), timeout=3)
try: print('over-cap-closed', s.recv(10) == b'')
except socket.timeout: print('over-cap-closed', False)
t0 = time.time()
idle[0].settimeout(5)
try: print('idle-ended', idle[0].recv(10) == b'' and time.time() - t0 < 4)
except socket.timeout: print('idle-ended', False)
for c in idle: c.close()
time.sleep(1.5)
print('after', req(get % f'127.0.0.1:{port}'))
EOS
out=$(timeout 60 python3 "$W/t.py" "$H" 2>&1)
chk() { if [ "$(printf '%s\n' "$out" | grep "^$1 ")" = "$1 $2" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1: want $2"; printf '%s\n' "$out" | sed 's/^/  | /'; fi; }
chk own-host 'HTTP/1.1 200 OK'
chk localhost 'HTTP/1.1 200 OK'
chk foreign-host 'HTTP/1.1 403 Forbidden'
chk no-port 'HTTP/1.1 403 Forbidden'
chk negative-length 'HTTP/1.1 400 Bad Request'
chk over-cap-closed True
chk idle-ended True
chk after 'HTTP/1.1 200 OK'
finish
