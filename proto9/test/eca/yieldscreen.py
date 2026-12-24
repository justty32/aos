"""yieldscreen.py: the screen half of yield-stub.py: the fake CLI in the eca's tmux pane: hooks, inbox socket, a person's lines, /exit, Escape."""
import json, os, select, socket, subprocess, time, tty, uuid


class Screen:
    def __init__(self, B):
        global W, NAME, ME, ARGV, sid, log, arg, seconds, answer_to
        W, NAME, ME, ARGV, sid = B.W, B.NAME, B.ME, B.ARGV, B.sid
        log, arg, seconds, answer_to = B.log, B.arg, B.seconds, B.answer_to
        with open(f'{W}/sockdir') as fh:
            self.path = f'{fh.read().strip()}/{ME}.sock'
        self.srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.srv.bind(self.path)
        self.srv.listen(8)
        self.settings = {}
        if arg('--settings'):
            with open(arg('--settings')) as fh:
                self.settings = json.load(fh)
        self.queue, self.turn, self.buf = [], None, ''

    def hook(self, ev, **d):
        env = dict(os.environ, CLAUDE_CODE_MESSAGING_SOCKET=self.path)
        data = json.dumps(dict(d, hook_event_name=ev, session_id=sid)).encode()
        with open(f'{W}/hook.err', 'ab') as err:
            for g in self.settings.get('hooks', {}).get(ev, []):
                for h in g.get('hooks', []):
                    subprocess.run(h['command'], shell=True, input=data, env=env, stdout=subprocess.DEVNULL, stderr=err, timeout=30)

    def say(self, text):
        os.write(1, (text + '\r\n').encode())

    def put_in(self):
        """One connection's messages, each a queued turn."""
        c = self.srv.accept()[0]
        c.settimeout(5)
        data = b''
        while chunk := c.recv(65536):
            data += chunk
        c.close()
        texts = [json.loads(x)['message']['content'] for x in data.splitlines() if x.strip()]
        self.queue.append((texts, True))

    def begin(self):
        texts, put = self.queue.pop(0)
        pid = str(uuid.uuid4())
        for t in texts:
            log('PROMPT screen', ME, json.dumps(t, ensure_ascii=False))
            self.hook('UserPromptSubmit', prompt=t, prompt_id=pid)
        secs = sum(seconds(t) for t in texts)
        slow = f'{W}/slow/{NAME}'
        if put and os.path.exists(slow):
            with open(slow) as fh:
                secs = int(fh.read())
        self.turn = (time.time() + secs, pid, texts)
        self.say(f'turn begins ({secs} s)')

    def end(self):
        _, pid, texts = self.turn
        self.turn = None
        ans = answer_to(texts, 'screen')
        self.hook('Stop', last_assistant_message=ans, prompt_id=pid)
        log('STOP', ME)
        self.say(ans)

    def keys(self, data):
        """-> False when the person said /exit."""
        if data.startswith(b'\x1b'):
            if data == b'\x1b' and self.turn:
                log('ESC', ME)
                pid, self.turn = self.turn[1], None
                self.hook('Interrupt', prompt_id=pid)
                self.say('interrupted')
            return True
        for ch in data.decode('utf-8', 'replace'):
            if ch in '\r\n':
                line, self.buf = self.buf, ''
                if line == '/exit':
                    return False
                if line:
                    self.queue.append(([line], False))
            elif ch >= ' ':
                self.buf += ch
                os.write(1, ch.encode())
        return True

    def run(self):
        if os.isatty(0):
            tty.setraw(0)
        self.say('stub screen ready')
        self.hook('SessionStart', source='resume' if '--resume' in ARGV else 'startup')
        try:
            while True:
                if self.turn is None and self.queue:
                    self.begin()
                if self.turn and time.time() >= self.turn[0]:
                    self.end()
                for f in select.select([0, self.srv], [], [], 0.1)[0]:
                    if f == 0:
                        data = os.read(0, 4096)
                        if not data or not self.keys(data):
                            return 0
                    else:
                        self.put_in()
        finally:
            os.unlink(self.path)
