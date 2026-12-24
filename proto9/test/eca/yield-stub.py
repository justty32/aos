#!/usr/bin/env python3
"""yield-stub.py: the fake `claude` (and, called as codex, a fake `codex`) of harnesses eca-yield*; never a real CLI, no model."""
# Its folder is <work>/stub. Per agent (name = basename of $AOS_AGENT_SELF) it logs to <work>/log/<name>.log:
# START off|screen pid sid, PROMPT off|screen pid <json text>, TERM pid how, END pid rc, ESC pid, CONFLICT pid sid.
# Words in a prompt (each tag works once): "SLEEP n tag" works n s; "BG tag" leaves a background task; "NOTERM" ignores
# SIGTERM; "CHILD" leaves a child in a session of its own that outlives it; "ANSWERTERM" answers completely on SIGTERM and exits 0. One flock per session id: two live CLIs of a
# conversation log CONFLICT. Screen turns: <work>/slow/<name> = seconds a put-in turn takes; <work>/linger/<name> = seconds
# the screen's CLI lives on after its terminal is gone.
import fcntl, json, os, re, select, signal, subprocess, sys, time

D = os.path.dirname(os.path.realpath(__file__))
W = os.path.dirname(D)
NAME = os.path.basename(os.environ.get('AOS_AGENT_SELF') or 'none')
ARGV = sys.argv[1:]
ME = os.getpid()
taken = []      # [(uuid, text)] of the turn running off screen
mode = {'noterm': False, 'answer': False}
sid, held = '', []


def log(*words):
    with open(f'{W}/log/{NAME}.log', 'a') as fh:
        fh.write(' '.join(str(x) for x in words) + '\n')


def arg(flag):
    return ARGV[ARGV.index(flag) + 1] if flag in ARGV[:-1] else ''


def lock(kind):
    """One flock per conversation, held for this process's life."""
    fh = open(f'{W}/lock/{sid or "none-" + str(ME)}', 'a+')
    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.seek(0)
        log('CONFLICT', ME, sid, kind, 'holder', fh.read().strip())
    else:
        fh.truncate(0)
        fh.write(f'{ME} {kind}')
        fh.flush()
    held.append(fh)


def once(tag):
    """True the first time this agent sees tag."""
    try:
        os.close(os.open(f'{W}/seen/{NAME}-{tag}', os.O_CREAT | os.O_EXCL))
    except FileExistsError:
        return False
    return True


def seconds(text):
    return sum(int(n) for n, tag in re.findall(r'SLEEP (\d+) (\w+)', text) if once(tag))


def answer_to(texts, how):
    said = sorted(set(re.findall(r'say-\w+', ' '.join(texts))))
    return f'stub answer ({how}) to: {" ".join(said)}'


def out(ev):
    os.write(1, (json.dumps(ev) + '\n').encode())


def result():
    out({'type': 'result', 'subtype': 'success', 'is_error': False, 'num_turns': 1, 'session_id': sid,
         'result': answer_to([t for _, t in taken], 'off'), 'usage': {'input_tokens': 5, 'output_tokens': 2},
         'user_message_uuids': [u for u, _ in taken]})


def on_term(*_):
    if mode['noterm']:
        log('TERM', ME, 'ignored')
        return
    if mode['answer']:
        log('TERM', ME, 'answered')
        result()
        os._exit(0)
    log('TERM', ME, 'ended')
    os._exit(143)


class Lines:
    """stdin of the off-screen CLI, read without blocking."""
    buf, eof = b'', False

    def read(self, wait):
        got = []
        if not self.eof and select.select([0], [], [], wait)[0]:
            data = os.read(0, 65536)
            self.eof = not data
            self.buf += data
            while b'\n' in self.buf:
                line, self.buf = self.buf.split(b'\n', 1)
                got.append(json.loads(line))
        elif self.eof:
            time.sleep(wait)
        return got


def take(m):
    u, text = m.get('uuid'), m['message']['content']
    taken.append((u, text))
    log('PROMPT off', ME, json.dumps(text, ensure_ascii=False))
    mode['noterm'] |= 'NOTERM' in text
    mode['answer'] |= 'ANSWERTERM' in text
    if 'CHILD' in text and once('child'):
        c = subprocess.Popen(['sleep', '600'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
        log('BGPID', c.pid)
    out({'type': 'user', 'isReplay': True, 'uuid': u, 'message': m['message'], 'parent_tool_use_id': None})


def stream():
    inp, queue = Lines(), []
    while True:
        queue += inp.read(0.1)
        if not queue:
            if inp.eof:
                return 0
            continue
        del taken[:]
        take(queue.pop(0))
        while queue:
            take(queue.pop(0))
        done, total = 0, seconds(taken[0][1]) * 10
        while done < total:
            time.sleep(0.1)
            done += 1
            for m in inp.read(0):
                take(m)
                total += seconds(m['message']['content']) * 10
            if done % 10 == 0:
                log('STEP', ME, done // 10)
        for tag in re.findall(r'BG (\w+)', ' '.join(t for _, t in taken)):
            if once('bg' + tag):
                c = subprocess.Popen(['sleep', '600'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                log('BGPID', c.pid)
                out({'type': 'system', 'subtype': 'background_tasks_changed',
                     'tasks': [{'task_type': 'local_bash', 'description': 'job-' + tag}]})
        result()


def codex():
    text = sys.stdin.read()
    log('PROMPT off', ME, json.dumps(text, ensure_ascii=False))
    time.sleep(seconds(text))
    with open(arg('-o'), 'w') as fh:
        fh.write(answer_to([text], 'codex'))
    out({'type': 'thread.started', 'thread_id': 'stub-thread'})
    return 0


def main():
    global sid
    signal.signal(signal.SIGTERM, on_term)
    if os.path.basename(sys.argv[0]) == 'codex':
        log('START codex', ME)
        return codex()
    sid = arg('--session-id') or arg('--resume')
    kind = 'off' if '-p' in ARGV else 'screen'
    lock(kind)
    log('START', kind, ME, sid)
    conf = os.environ.get('CLAUDE_CONFIG_DIR')
    if conf and sid:      # as Claude Code: a saved conversation under this id (eca open then resumes it)
        os.makedirs(f'{conf}/projects/stub', exist_ok=True)
        open(f'{conf}/projects/stub/{sid}.jsonl', 'a').close()
    if kind == 'screen':
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        sys.dont_write_bytecode = True
        import yieldscreen
        path = f'{W}/linger/{NAME}'
        linger = float(open(path).read()) if os.path.exists(path) else 0
        if linger:
            signal.signal(signal.SIGHUP, signal.SIG_IGN)
        try:
            rc = yieldscreen.Screen(sys.modules[__name__]).run()
        except OSError:      # the terminal is gone
            rc = 1
        time.sleep(linger)
    elif arg('--input-format') == 'stream-json':
        rc = stream()
    else:
        text = sys.stdin.read()
        log('PROMPT off', ME, json.dumps(text, ensure_ascii=False))
        out({'type': 'result', 'subtype': 'success', 'is_error': False, 'num_turns': 1, 'result': answer_to([text], 'off'),
             'usage': {'input_tokens': 5, 'output_tokens': 2}})
        rc = 0
    log('END', ME, rc)
    return rc


if __name__ == '__main__':
    sys.exit(main())
