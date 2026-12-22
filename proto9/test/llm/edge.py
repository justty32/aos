# edge.py: the checks of harness llm-edge (oaicli.body_text and the hook seal against a lookup that stalls), run by edge.sh.
# usage: edge.py HOME [WORK]; HOME is an installed home or any folder holding lib/base/aos_path.py (the repo's proto9).
import os, sys, tempfile, threading, time

H = os.path.realpath(sys.argv[1])
W = sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp(prefix='llm-edge-')
os.makedirs(W, exist_ok=True)
sys.path.insert(0, H + '/lib/base')
import aos_path  # noqa: E402,F401
import oaicli, aos_caller, aos_lib, prochook  # noqa: E402

KEY = 'sk-test4242abcd'
ESC = ''.join('\\u%04x' % ord(c) for c in KEY)
npass = nfail = 0


def report(name, ok, want='', got=''):
    global npass, nfail
    if ok:
        npass += 1
        print('PASS ' + name)
    else:
        nfail += 1
        print('FAIL ' + name)
        print('  | want ' + want)
        print('  | got ' + got)


def body(first):
    return ('{"error": {"message": "%sbad key %s, again %s"}}' % (first, KEY, ESC)).encode('utf-16-le')


def check_flat_escaped():
    out = oaicli.body_text(body('\u0100 '), KEY)
    report('flat-escaped-key', KEY not in out and ESC not in out and 'u0073' not in out,
           'neither the key nor its escaped form in the text', repr(out[:200]))


def check_short_key():
    """A key as short as "x" is masked in what the model says, not in the names of the reply's fields."""
    import json
    reply = json.dumps({'text': 'exit x', 'calls': [{'id': 'x1', 'name': 'box', 'args': {'x': 1, 'text': 'x'}}], 'usage': {'in': 3, 'out': 4}})
    out = oaicli.mask(reply, 'x')
    want = {'text': 'e***it ***', 'calls': [{'id': '***1', 'name': 'bo***', 'args': {'***': 1, 'text': '***'}}], 'usage': {'in': 3, 'out': 4}}
    try:
        got = json.loads(out)
    except ValueError:
        got = out
    report('short-key-keeps-names', got == want, repr(want), repr(got))
    out = oaicli.mask('{"text": "t", "error": "text key"}', 'text')
    report('name-as-value-masked', out == '{"text": "t", "error": "*** key"}', 'the field name kept, the value masked', out)


def check_flat_ascii():
    out = oaicli.body_text(body(''), KEY)
    report('flat-ascii-kept', '***' in out and 'bad key' in out and KEY not in out and ESC not in out,
           'a masked text that still says "bad key"', repr(out[:200]))


class Host(prochook.HookMixin):
    def __init__(self, path):
        self.cv = threading.Condition(threading.RLock())
        self.children = set()
        self.logs = []
        self.log = self.logs.append
        self.hook_setup('t', ['ev'], path + '/hooks.json', 't')


class Stub:
    """exec_target stand-in: calls before `block_from` run the real one, the others wait on `ev` (bounded)."""
    def __init__(self, real, block_from):
        self.real, self.block_from, self.n, self.ev = real, block_from, 0, threading.Event()
        self.lock = threading.Lock()

    def __call__(self, *a, **k):
        with self.lock:
            self.n += 1
            n = self.n
        if n >= self.block_from:
            self.ev.wait(30)
        return self.real(*a, **k)


def scenario(name, block_from, want_calls):
    d = f'{W}/{name}'
    os.makedirs(d, exist_ok=True)
    marker, script = d + '/ran', d + '/hook.sh'
    with open(script, 'w') as f:
        f.write(f'#!/bin/sh\necho ran > "{marker}"\nexit 0\n')
    os.chmod(script, 0o755)
    host = Host(d)
    stub = Stub(aos_caller.exec_target, block_from)
    saved = (aos_caller.exec_target, aos_lib.exec_target, prochook.SEAL_WAIT)
    aos_caller.exec_target = aos_lib.exec_target = stub
    prochook.SEAL_WAIT = 0.2
    res = {}
    try:
        t = threading.Thread(target=lambda: res.update(r=host.call_hook('ev', 'h1', {'target': script, 'timeout': 10}, b'{}')),
                             daemon=True)
        t.start()
        end = time.time() + 1
        while stub.n < want_calls and time.time() < end:
            time.sleep(0.02)
        time.sleep(0.1)
        s = threading.Thread(target=host.hook_seal, daemon=True)
        s.start()
        s.join(3)
        sealed = not s.is_alive()
        calls_at_seal = stub.n
        stub.ev.set()
        t.join(10)
        s.join(5)
        for p in list(host.children):      # a child still running: killed by its own pid and process group, then reaped
            try:
                os.killpg(p.pid, 9)
            except OSError:
                pass
            try:
                p.wait(5)
            except Exception:
                pass
        return sealed, res.get('r', 'no result'), os.path.exists(marker), calls_at_seal
    finally:
        stub.ev.set()
        aos_caller.exec_target, aos_lib.exec_target, prochook.SEAL_WAIT = saved


def check_second():
    sealed, r, ran, calls = scenario('second', 2, 2)
    report('seal-second-lookup', sealed, 'hook_seal returned within 3 s (one lookup, so the stub is called once)',
           f'hook_seal hung; lookups at seal time: {calls}' if not sealed else 'returned')


def check_stuck():
    sealed, r, ran, calls = scenario('stuck', 1, 1)
    ok = sealed and r == prochook.SEALED and not ran
    report('seal-stuck-lookup', ok, 'hook_seal returned, call_hook gave SEALED, the hook never ran',
           f'sealed-returned={sealed} call_hook={r!r} hook-ran={ran}')


for fn in (check_flat_escaped, check_flat_ascii, check_short_key, check_second, check_stuck):
    try:
        fn()
    except Exception as e:
        report(fn.__name__, False, 'no exception', f'{type(e).__name__}: {e}')
print(f'llm-edge: {npass} pass, {nfail} fail')
sys.stdout.flush()
os._exit(1 if nfail else 0)
