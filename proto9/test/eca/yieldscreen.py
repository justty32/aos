"""yieldscreen.py: the screen half of yield-stub.py: the fake CLI in the eca's tmux pane, with its hooks, inbox socket and a person's keys."""
# A person's lines, /exit, Escape, the menu /model; with <work>/trust/<name> the trust-this-folder question comes first;
# each line of <work>/fail/<name>, the JSON fields of a StopFailure (null: none), ends one turn by an error;
# with <work>/join/<name> what is typed or put in while a turn runs joins that turn (one prompt_id), as Claude Code does at its next step.
# <work>/block/<name>: each line {"say", "secs", "slow"?} blocks one Stop as another Stop hook would (after slow s): the turn goes
# on secs s and ends with say. <work>/queue/<name>: words that come while a turn runs get a turn of their own after it, with
# their UserPromptSubmit at once and the running turn's prompt_id. It says its status as Claude Code does, in
# <work>/conf/sessions/<pid>.json, and its turns' ends in <work>/conf/<pid>.jsonl; not with <work>/nostatus/<name>.
import datetime, json, os, select, socket, subprocess, time, tty, uuid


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
        self.state = 'idle'
        self.last, self.told = None, []      # what a turn that went on after a Stop ends with; the queue's entries whose hook ran
        self.conv = f'{W}/conf/{ME}.jsonl'
        os.makedirs(f'{W}/conf/sessions', exist_ok=True)
        self.status('idle')

    def switch(self, what):
        return os.path.exists(f'{W}/{what}/{NAME}')

    def status(self, word):
        if not self.switch('nostatus'):
            with open(f'{W}/conf/sessions/{ME}.tmp', 'w') as fh:
                json.dump({'pid': ME, 'status': word}, fh)
            os.replace(f'{W}/conf/sessions/{ME}.tmp', f'{W}/conf/sessions/{ME}.json')

    def write(self, **d):
        if not self.switch('nostatus'):
            with open(self.conv, 'a') as fh:
                fh.write(json.dumps(dict(d, timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat())) + '\n')

    def hook(self, ev, **d):
        env = dict(os.environ, CLAUDE_CODE_MESSAGING_SOCKET=self.path, CLAUDE_PID=str(ME), CLAUDE_CONFIG_DIR=f'{W}/conf')
        data = json.dumps(dict(d, hook_event_name=ev, session_id=sid, transcript_path=self.conv)).encode()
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
        self.status('busy')
        if texts in self.told:
            self.told.remove(texts)
        else:
            self.submit(texts, pid)
        self.write(type='user', promptId=pid)
        secs = sum(seconds(t) for t in texts)
        slow = f'{W}/slow/{NAME}'
        if put and os.path.exists(slow):
            with open(slow) as fh:
                secs = int(fh.read())
        self.turn = (time.time() + secs, pid, texts)
        self.say(f'turn begins ({secs} s)')

    def submit(self, texts, pid):
        for t in texts:
            log('PROMPT screen', ME, json.dumps(t, ensure_ascii=False))
            self.hook('UserPromptSubmit', prompt=t, prompt_id=pid)

    def join(self):
        """The queued messages go into the running turn."""
        texts, _ = self.queue.pop(0)
        self.submit(texts, self.turn[1])
        self.turn[2].extend(texts)

    def failing(self, what='fail'):
        """The hook fields of this turn's error, when the next line of <work>/fail/<name> has some (each line is used once); so too block."""
        path = f'{W}/{what}/{NAME}'
        if not os.path.exists(path):
            return None
        with open(path) as fh:
            lines = fh.read().splitlines()
        with open(path, 'w') as fh:
            fh.write(''.join(x + '\n' for x in lines[1:]))
        return json.loads(lines[0]) if lines else None

    def end(self):
        _, pid, texts = self.turn
        self.turn = None
        bad = self.failing()
        if bad:
            self.last = None
            self.status('idle')
            self.hook('StopFailure', prompt_id=pid, **bad)
            log('STOPFAILURE', ME)
            self.say(bad.get('last_assistant_message', 'error'))
            return
        ans, active = self.last or answer_to(texts, 'screen'), self.last is not None
        self.hook('Stop', last_assistant_message=ans, prompt_id=pid, stop_hook_active=active)
        block = self.failing('block')
        if block:
            time.sleep(block.get('slow', 0))
            log('BLOCKED', ME)
            self.last, self.turn = block['say'], (time.time() + block['secs'], pid, texts)
            self.say(ans + '\r\ngoes on')
            return
        self.last = None
        if not (self.queue and self.switch('queue')):
            self.status('idle')
        self.write(type='system', subtype='turn_duration')
        log('STOP', ME)
        self.say(ans)

    def keys(self, data):
        """-> False when the person said /exit."""
        if self.state == 'menu':
            if data[:1] in (b'1', b'\r', b'\x1b'):
                self.state = 'idle'
                log('MENU-LEFT', ME)
                self.say('menu left\r\n> ' + self.buf)
            return True
        if data.startswith(b'\x1b'):
            if data == b'\x1b' and self.turn:
                log('ESC', ME)
                pid, self.turn, self.last = self.turn[1], None, None
                self.status('idle')
                self.hook('Interrupt', prompt_id=pid)
                self.say('interrupted')
            return True
        for ch in data.decode('utf-8', 'replace'):
            if ch in '\r\n':
                line, self.buf = self.buf, ''
                if line == '/model':
                    self.state = 'menu'
                    log('MENU-OPEN', ME)
                    self.say('\r\nSelect model\r\n> 1. A\r\n  2. B')
                    return True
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
        if os.path.exists(f'{W}/trust/{NAME}'):
            self.srv.close()
            os.unlink(self.path)
            if os.path.exists(f'{W}/conf/sessions/{ME}.json'):
                os.unlink(f'{W}/conf/sessions/{ME}.json')
            self.say('Trust this folder?\r\n> 1. Yes, proceed\r\n  2. No, exit')
            log('TRUST-SHOWN', ME)
            while True:
                data = os.read(0, 4096)
                if data[:1] in (b'1', b'\r'):
                    break
                if not data or data[:1] in (b'2', b'\x1b'):
                    log('TRUST-NO', ME)
                    return 0
            log('TRUST-YES', ME)
            self.srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            self.srv.bind(self.path)
            self.srv.listen(8)
        self.say('stub screen ready')
        self.hook('SessionStart', source='resume' if '--resume' in ARGV else 'startup')
        try:
            while True:
                if self.turn is None and self.queue and self.state == 'idle':
                    self.begin()
                if self.turn and self.queue and os.path.exists(f'{W}/join/{NAME}'):
                    self.join()
                if self.turn and self.switch('queue'):
                    for texts, _ in self.queue:
                        if texts not in self.told:
                            self.submit(texts, self.turn[1])
                            self.told.append(texts)
                if self.turn and self.state == 'idle' and time.time() >= self.turn[0]:
                    self.end()
                for f in select.select([0] if self.state == 'menu' else [0, self.srv], [], [], 0.1)[0]:
                    if f == 0:
                        data = os.read(0, 4096)
                        if not data or not self.keys(data):
                            return 0
                    else:
                        self.put_in()
        finally:
            os.unlink(self.path)
            if os.path.exists(f'{W}/conf/sessions/{ME}.json'):
                os.unlink(f'{W}/conf/sessions/{ME}.json')
