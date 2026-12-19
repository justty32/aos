#!/usr/bin/env python3
# fakeapi.py: a fake Telegram Bot API on 127.0.0.1 for tg's tests (getMe, getUpdates, sendMessage), with a small control side to push messages in and read what was sent.
"""usage: fakeapi.py serve --token-file F --port-file P       run the fake (port chosen free, written to P)
       fakeapi.py push --port P [--chat C] [--reply-to MID] [--sticker] [TEXT]   a message from chat C (default 42)
       fakeapi.py sent --port P [--since K]                    what tg sent, one JSON a line (from the K-th on)
       fakeapi.py wait --port P --since K [--count N] [--timeout S]   wait for N more sent, print them; exit 1 on time out
       fakeapi.py fail --port P N                              refuse the next N sendMessage with HTTP 400
       fakeapi.py down --port P SECONDS                        answer every bot call with HTTP 502 for SECONDS"""
import json
import sys
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LOCK = threading.Condition()
S = {'updates': [], 'next_u': 1, 'next_m': 1000, 'sent': [], 'fail': 0, 'down_until': 0, 'offsets': []}
TOKEN = None


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):          # no request lines: the path holds the token
        pass

    def reply(self, code, obj):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def body(self):
        raw = self.rfile.read(int(self.headers.get('Content-Length') or 0)).decode()
        if self.path.startswith('/ctl/'):
            return json.loads(raw or '{}')
        return {k: v[0] for k, v in urllib.parse.parse_qs(raw).items()}

    def do_GET(self):
        self.do_POST()

    def do_POST(self):
        p = self.body()
        if self.path.startswith('/ctl/'):
            return self.ctl(self.path[5:].split('?')[0], p)
        parts = self.path.split('/')
        if len(parts) != 3 or parts[1] != 'bot' + TOKEN:
            return self.reply(401, {'ok': False, 'error_code': 401, 'description': 'Unauthorized'})
        if time.time() < S['down_until']:
            return self.reply(502, {'ok': False, 'description': 'Bad Gateway'})
        m = parts[2]
        if m == 'getMe':
            return self.reply(200, {'ok': True, 'result': {'id': 1, 'is_bot': True, 'first_name': 'fake', 'username': 'fake_bot'}})
        if m == 'getUpdates':
            off, end = int(p.get('offset') or 0), time.time() + float(p.get('timeout') or 0)
            with LOCK:
                S['offsets'].append(off)
                while True:
                    got = [u for u in S['updates'] if u['update_id'] >= off]
                    if got or time.time() >= end:
                        break
                    LOCK.wait(max(0.01, end - time.time()))
            return self.reply(200, {'ok': True, 'result': got})
        if m == 'sendMessage':
            with LOCK:
                if S['fail'] > 0:
                    S['fail'] -= 1
                    return self.reply(400, {'ok': False, 'error_code': 400, 'description': 'Bad Request: fake refusal'})
                mid = S['next_m']
                S['next_m'] += 1
                S['sent'].append(dict(p, message_id=mid, at=time.time()))
                LOCK.notify_all()
            return self.reply(200, {'ok': True, 'result': {'message_id': mid, 'chat': {'id': p.get('chat_id')}, 'text': p.get('text')}})
        return self.reply(404, {'ok': False, 'description': 'Not Found: method %s' % m})

    def ctl(self, what, p):
        with LOCK:
            if what == 'push':
                u, mid = S['next_u'], S['next_m']
                S['next_u'] += 1
                S['next_m'] += 1
                chat = int(p.get('chat', 42))
                msg = {'message_id': mid, 'date': int(time.time()), 'chat': {'id': chat, 'type': 'private', 'first_name': 'Tester'},
                       'from': {'id': chat, 'is_bot': False, 'first_name': 'Tester'}}
                if p.get('sticker'):
                    msg['sticker'] = {'file_id': 'x'}
                else:
                    msg['text'] = p.get('text', '')
                if p.get('reply_to'):
                    msg['reply_to_message'] = {'message_id': int(p['reply_to']), 'chat': msg['chat']}
                S['updates'].append({'update_id': u, 'message': msg})
                LOCK.notify_all()
                return self.reply(200, {'update_id': u, 'message_id': mid})
            if what == 'sent':
                return self.reply(200, S['sent'])
            if what == 'fail':
                S['fail'] = int(p.get('n', 0))
                return self.reply(200, {'fail': S['fail']})
            if what == 'down':
                S['down_until'] = time.time() + float(p.get('s', 0))
                return self.reply(200, {})
            if what == 'offsets':
                return self.reply(200, S['offsets'])
        return self.reply(404, {})


def ctl(port, what, obj=None):
    req = urllib.request.Request('http://127.0.0.1:%s/ctl/%s' % (port, what), data=json.dumps(obj or {}).encode())
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)


def arg(argv, name, default=None):
    if name in argv:
        i = argv.index(name)
        v = argv[i + 1]
        del argv[i:i + 2]
        return v
    return default


def main():
    global TOKEN
    argv = sys.argv[1:]
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__)
        return 0 if argv else 2
    cmd, argv = argv[0], argv[1:]
    if cmd == 'serve':
        with open(arg(argv, '--token-file')) as f:
            TOKEN = f.read().strip()
        srv = ThreadingHTTPServer(('127.0.0.1', 0), H)
        srv.daemon_threads = True
        with open(arg(argv, '--port-file'), 'w') as f:
            f.write('%d\n' % srv.server_address[1])
        srv.serve_forever()
    port = arg(argv, '--port')
    if cmd == 'push':
        sticker = '--sticker' in argv
        argv = [x for x in argv if x != '--sticker']
        d = {'chat': int(arg(argv, '--chat', 42)), 'reply_to': arg(argv, '--reply-to'), 'sticker': sticker, 'text': ' '.join(argv)}
        print(json.dumps(ctl(port, 'push', d)))
    elif cmd in ('sent', 'wait'):
        since, n, t = int(arg(argv, '--since', 0)), int(arg(argv, '--count', 1)), float(arg(argv, '--timeout', 20))
        end = time.time() + t
        while True:
            got = ctl(port, 'sent')[since:]
            if cmd == 'sent' or len(got) >= n or time.time() >= end:
                break
            time.sleep(0.2)
        for m in got:
            print(json.dumps(m, ensure_ascii=False))
        return 1 if cmd == 'wait' and len(got) < n else 0
    elif cmd == 'fail':
        ctl(port, 'fail', {'n': int(argv[0])})
    elif cmd == 'down':
        ctl(port, 'down', {'s': float(argv[0])})
    elif cmd == 'offsets':
        print(json.dumps(ctl(port, 'offsets')))
    else:
        print('fakeapi.py: error: unknown command %s' % cmd, file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
