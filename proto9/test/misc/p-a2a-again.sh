#!/usr/bin/env bash
# p-a2a-again.sh: a round whose messages the screen's CLI has already (put in by an earlier try) does not put them in again, whatever happened to them meanwhile.
# No kernel, no tmux, no real CLI: ecaa2arun.run with wait 0.5 s, a unix socket as the CLI's inbox, the real eca-a2a-hook as a subprocess.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init a2a-again "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
cat > "$W/t.py" <<'PY'
# t.py: the cases of p-a2a-again.sh: `t.py <home> <work> <case>`; prints "ok|no<TAB>name<TAB>detail" a check.
import json, os, re, socket, subprocess, sys, threading, time
H, W, CASE = sys.argv[1:4]
sys.path.insert(0, os.path.join(H, 'lib', 'base'))
import aos_path  # noqa: E402,F401
for d in ('agent/eca', 'agent/eca/eca-a2a'):
    sys.path.insert(0, os.path.join(H, 'lib', d))
import ecaa2arun as R  # noqa: E402

X, SOCK = os.path.join(W, CASE), os.path.join(W, CASE + '.s')
os.makedirs(os.path.join(X, 'eca'))
HOOK = os.path.join(H, 'lib', 'agent', 'eca', 'eca-a2a', 'eca-a2a-hook')
got = []
srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
srv.bind(SOCK)
srv.listen(4)


def serve():
    while True:
        c, _ = srv.accept()
        with c, c.makefile('rb') as fh:
            got.extend(json.loads(line)['message']['content'] for line in fh)


threading.Thread(target=serve, daemon=True).start()


def check(name, good, detail=''):
    print('%s\t%s\t%s' % ('ok' if good else 'no', name, str(detail).replace('\n', ' ').replace('\t', ' ')), flush=True)


def hook(event, **more):
    subprocess.run([sys.executable, HOOK, X], input=json.dumps(dict(hook_event_name=event, **more)), text=True, timeout=30,
                   env=dict(os.environ, CLAUDE_CODE_MESSAGING_SOCKET=SOCK), stdout=subprocess.DEVNULL)


def run(*said):      # said: (id, text)
    items = [{'text': t, 'id': i, 'sha': getattr(R, 'last_sha', len)(t)} for i, t in said]
    t0 = time.time()
    rc, text = R.run(X, items, 0.5, lambda: True, [i for i, _ in said])
    return rc, text, time.time() - t0


def later(n, f):
    """f, once n messages have arrived."""
    def wait():
        while len(got) < n:
            time.sleep(0.02)
        f()
    threading.Thread(target=wait, daemon=True).start()


def turn(n, pid, end='Stop', **more):
    hook('UserPromptSubmit', prompt=got[n], prompt_id=pid)
    if end:
        hook(end, prompt_id=pid, **more)


hook('SessionStart', source='startup', session_id='s')
rc, text, _ = run(('m1', 'one'))
check('first-gives-up', rc == 1 and 'did not take 1 of 1' in text and len(got) == 1, (rc, text, got))
if CASE == 'answered':      # taken in and answered while no round waited, then the file started anew
    turn(0, 'p1', last_assistant_message='ans one')
    hook('Stop', prompt_id='p9', last_assistant_message='a person asked this')
    hook('SessionStart', source='clear', session_id='s2')
    rc, text, sec = run(('m1', 'one'))
    check('its-answer', (rc, text) == (0, 'ans one') and len(got) == 1 and sec < 0.9, (rc, text, sec, got))
elif CASE == 'joined':      # with a new message: only that goes in, both are answered
    turn(0, 'p1', last_assistant_message='ans one')
    later(2, lambda: turn(1, 'p2', last_assistant_message='ans two'))
    rc, text, _ = run(('m1', 'a reminder in front\none'), ('m2', 'two'))
    check('both', (rc, text) == (0, 'ans one\n\nans two') and len(got) == 2 and 'two' in got[1], (rc, text, got))
elif CASE == 'stopped':      # a person stopped its turn while no round waited: the round ends as stopped, nothing goes in
    turn(0, 'p1', 'Interrupt')
    rc, text, _ = run(('m1', 'one'))
    mark = os.path.join(X, 'eca', 'a2a', 'stopped')
    check('stopped', rc == 1 and 'a person stopped' in text and len(got) == 1 and os.path.exists(mark), (rc, text, got))
elif CASE == 'stopped-new':      # ... and with a new message: that one is answered, not dropped with it
    turn(0, 'p1', 'Interrupt')
    later(2, lambda: turn(1, 'p2', last_assistant_message='ans two'))
    rc, text, _ = run(('m1', 'one'), ('m2', 'two'))
    check('new-answered', (rc, text) == (0, 'ans two') and len(got) == 2, (rc, text, got))
elif CASE == 'failed':      # its turn ended by the CLI's own error, no answer: it goes in again
    turn(0, 'p1', 'StopFailure')
    later(2, lambda: turn(1, 'p2', last_assistant_message='ans again'))
    rc, text, _ = run(('m1', 'one'))
    check('goes-again', (rc, text) == (0, 'ans again') and len(got) == 2, (rc, text, got))
elif CASE == 'failed-person':      # ... also when a person's turn ended after that: its answer is not theirs
    turn(0, 'p1', 'StopFailure')
    hook('UserPromptSubmit', prompt='my own', prompt_id='p5')
    hook('Stop', prompt_id='p5', last_assistant_message='a person asked this')
    later(2, lambda: turn(1, 'p2', last_assistant_message='ans again'))
    rc, text, _ = run(('m1', 'one'))
    check('goes-again', (rc, text) == (0, 'ans again') and len(got) == 2, (rc, text, got))
elif CASE == 'failed-why':      # the round that waits ends at once with the CLI's reason; what stays queued behind does not bring it back
    later(3, lambda: turn(1, 'p2', 'StopFailure', error='rate_limit', error_details='429', last_assistant_message="You've hit your weekly limit · resets Mon 12:00am"))
    rc, text, _ = run(('m2', 'two'), ('m3', 'three'))
    check('reason', rc == 1 and "at a usage limit: You've hit your weekly limit · resets Mon 12:00am" in text, (rc, text))
    turn(2, 'p3', last_assistant_message='ans three')
    items = [{'text': t, 'id': i, 'sha': R.last_sha(t)} for i, t in (('m2', 'two'), ('m3', 'three'))]
    check('stays', R.came(X, items, True) is None, R.came(X, items, True))
    later(4, lambda: turn(3, 'p4', last_assistant_message='ans two'))
    rc, text, _ = run(('m2', 'two'), ('m3', 'three'))
    check('retry', (rc, text) == (0, 'ans three\n\nans two') and len(got) == 4, (rc, text, got))
    later(5, lambda: turn(4, 'p5', 'StopFailure', error='rate_limit', last_assistant_message='API Error: Server is temporarily limiting requests (not your usage limit)'))
    rc, text, _ = run(('m5', 'five'))
    check('no-limit', rc == 1 and 'with an error (rate_limit): API Error: Server' in text and 'at a usage' not in text, (rc, text))
elif CASE == 'reopened':      # its answer outlives eca open, a message without one does not; no old inbox is kept
    turn(0, 'p1', last_assistant_message='ans one')
    run(('m2', 'two'))
    R.A.reset(X)
    d = os.path.join(X, 'eca', 'a2a')
    left = [e['id'] for e in R.A.put_list(X)]
    check('kept', left == ['m1'] and not R.inbox_of(R.A.rows(os.path.join(d, 'events.jsonl'))), left)
    hook('SessionStart', source='resume', session_id='s2')
    rc, text, _ = run(('m1', 'one'))
    check('its-answer', (rc, text) == (0, 'ans one') and len(got) == 2, (rc, text, got))
elif CASE == 'other':      # the same id with other words (an agent whose saved state was lost) is another message
    later(2, lambda: turn(1, 'p2', last_assistant_message='ans other'))
    rc, text, _ = run(('m1', 'other words'))
    check('put-in', (rc, text) == (0, 'ans other') and len(got) == 2, (rc, text, got))
elif CASE == 'refused':      # the inbox does not take it: nothing is remembered as put in
    srv.close()
    os.rename(SOCK, SOCK + 'x')
    dead = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    dead.bind(SOCK)
    rc, text, _ = run(('m1', 'one'), ('m2', 'two'))
    left = open(os.path.join(X, 'eca', 'a2a', 'put')).read()
    check('forgotten', rc == 1 and 'cannot write' in text and '"m2"' not in left and '"m1"' in left, (rc, text, left))
PY
for c in answered joined stopped stopped-new failed failed-person failed-why reopened other refused; do
  timeout 40 python3 -I "$W/t.py" "$H" "$W" "$c" > "$W/$c.out" 2> "$W/$c.err" || { fail=$((fail+1)); echo "FAIL $c-ran"; tail -3 "$W/$c.err" | sed 's/^/  | /'; }
  while IFS=$'\t' read -r r n d; do
    if [ "$r" = ok ]; then pass=$((pass+1)); echo "PASS $c-$n"; else fail=$((fail+1)); echo "FAIL $c-$n"; echo "  | $d" | cut -c1-600; fi
  done < "$W/$c.out"
done
finish
