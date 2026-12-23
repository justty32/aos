#!/usr/bin/env bash
# p-a2a-busy.sh: checks eca-a2a's wait for a receipt does not count the time the screen's CLI is busy (a turn or a compaction).
# No kernel, no tmux, no real CLI: ecaa2arun.run with wait 1 s, a unix socket as the CLI's inbox, the real eca-a2a-hook as a subprocess.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init a2a-busy "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
cat > "$W/t.py" <<'PY'
# t.py: one case of p-a2a-busy.sh: `t.py <home> <work> <case>`; prints "ok|no<TAB>name<TAB>detail" a check.
import json
import os
import socket
import subprocess
import sys
import threading
import time

H, W, CASE = sys.argv[1:4]
sys.path.insert(0, os.path.join(H, 'lib', 'base'))
import aos_path  # noqa: E402,F401
for d in ('agent/eca', 'agent/eca/eca-a2a'):
    sys.path.insert(0, os.path.join(H, 'lib', d))
import ecaa2a as A  # noqa: E402
import ecaa2arun as R  # noqa: E402

X = os.path.join(W, CASE)
os.makedirs(os.path.join(X, 'eca'))
SOCK = os.path.join(W, CASE + '.s')
HOOK = os.path.join(H, 'lib', 'agent', 'eca', 'eca-a2a', 'eca-a2a-hook')
BUSY = os.path.join(X, 'eca', 'busy')
MARK = os.path.join(X, 'eca', 'a2a', 'compacting')
got = []                        # the prompts that arrived on the socket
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
    env = dict(os.environ, CLAUDE_CODE_MESSAGING_SOCKET=SOCK)
    return subprocess.run([sys.executable, HOOK, X], input=json.dumps(dict(hook_event_name=event, **more)), env=env,
                          capture_output=True, text=True, timeout=30)


def person():
    hook('UserPromptSubmit', prompt='a person asks', prompt_id='p0')


def take(i=0):
    hook('UserPromptSubmit', prompt=got[i], prompt_id='p%d' % (i + 1))


def stop(text):
    hook('Stop', last_assistant_message=text)


class Run:
    """ecaa2arun.run in a thread, once the words are on the socket."""

    def __init__(self, words=1):
        self.out = None
        self.began = time.monotonic()
        self.t = threading.Thread(target=self.go, args=(words,), daemon=True)
        self.t.start()
        while len(got) < words and self.t.is_alive():
            time.sleep(0.02)

    def go(self, words):
        out = R.run(X, [{'text': 'word %d' % i} for i in range(words)], 1.0, lambda: True)
        self.took = time.monotonic() - self.began
        self.out = out

    def end(self):
        self.t.join(20)
        return self.out


def answered(name, run, text):
    out = run.end()
    check(name, out == (0, text), out)


def failed(name, run, low, high):
    out = run.end()
    check(name + '-text', bool(out) and out[0] == 1 and 'did not take 1 of 1 in within 1 s of the CLI being idle' in out[1], out)
    check(name + '-time', bool(out) and low <= run.took <= high, 'took %.2f s, want %g to %g' % (getattr(run, 'took', -1), low, high))


hook('SessionStart', session_id='s1', source='startup')
if CASE == 'idle':
    failed('idle-never-taken', Run(), 0.9, 3.0)
elif CASE == 'busy':
    person()
    r = Run()
    time.sleep(3)
    check('busy-still-waiting', r.out is None, r.out)
    take()
    stop('A')
    answered('busy-then-answered', r, 'A')
elif CASE == 'compact':
    hook('PreCompact', trigger='auto')
    check('compact-no-busy-mark', not os.path.exists(BUSY))
    r = Run()
    time.sleep(3)
    check('compact-still-waiting', r.out is None, r.out)
    hook('PostCompact', trigger='auto')
    take()
    stop('B')
    answered('compact-then-answered', r, 'B')
elif CASE == 'stale':       # AOS_A2A_COMPACT_MAX=1: the mark counts for 1 s, then T (1 s) of idle
    hook('PreCompact', trigger='auto')
    failed('compact-mark-too-old', Run(), 1.5, 4.0)
elif CASE == 'then-idle':
    person()
    r = Run()
    time.sleep(2)
    stop('the person answered')
    failed('busy-then-idle', r, 2.8, 5.0)
elif CASE == 'auto':        # an auto compaction inside a turn: its SessionStart leaves the busy mark
    person()
    r = Run()
    hook('PreCompact', trigger='auto')
    hook('PostCompact', trigger='auto')
    hook('SessionStart', session_id='s1', source='compact')
    check('auto-compact-busy-mark-kept', os.path.exists(BUSY))
    time.sleep(2)
    check('auto-compact-still-waiting', r.out is None, r.out)
    take()
    stop('D')
    answered('auto-compact-then-answered', r, 'D')
elif CASE == 'two':
    r = Run(2)
    take(0)
    time.sleep(3)
    check('two-still-waiting', r.out is None, r.out)
    take(1)
    stop('C')
    answered('two-both-answered', r, 'C')
else:                       # the hook and the settings
    for had in (False, True):
        if had:
            person()
        before = open(BUSY, 'rb').read() if os.path.exists(BUSY) else None
        for ev in ('PreCompact', 'PostCompact'):
            p = hook(ev, trigger='manual', custom_instructions='')
            check('%s-silent-%d' % (ev, had), (p.returncode, p.stdout, p.stderr) == (0, '', ''), (p.returncode, p.stdout, p.stderr))
            check('%s-mark-%d' % (ev, had), os.path.exists(MARK) == (ev == 'PreCompact'), os.path.exists(MARK))
            after = open(BUSY, 'rb').read() if os.path.exists(BUSY) else None
            check('%s-busy-unchanged-%d' % (ev, had), after == before and (before is not None) == had, (before, after))
    for ev in ('SessionStart', 'UserPromptSubmit', 'Stop', 'StopFailure', 'Interrupt'):
        hook('PreCompact', trigger='auto')
        there = os.path.exists(MARK)
        hook(ev, prompt='a person asks', session_id='s1')
        check('%s-takes-mark-off' % ev, there and not os.path.exists(MARK), (there, os.path.exists(MARK)))
    for src in ('startup', 'clear'):
        person()
        there = os.path.exists(BUSY)
        hook('SessionStart', session_id='s1', source=src)
        check('SessionStart-%s-takes-busy-off' % src, there and not os.path.exists(BUSY), (there, os.path.exists(BUSY)))
    hook('PreCompact', trigger='auto')
    there = os.path.exists(MARK)
    A.reset(X)
    check('reset-takes-mark-off', there and not os.path.exists(MARK), there)
    with open(A.write_settings(X)) as fh:
        hooks = json.load(fh)['hooks']
    for ev in ('PreCompact', 'PostCompact'):
        cmds = [h['command'] for g in hooks.get(ev, []) for h in g['hooks']]
        check('settings-%s' % ev, any('eca-a2a-hook' in c for c in cmds), cmds)
PY
for c in idle busy compact stale then-idle auto two hook; do
  max=; [ "$c" = stale ] && max=1
  out=$(AOS_A2A_COMPACT_MAX=$max timeout 60 python3 "$W/t.py" "$H" "$W" "$c" 2>&1); rc=$?
  while IFS=$'\t' read -r st name detail; do
    case "$st" in
      ok) pass=$((pass+1)); echo "PASS $name" ;;
      no) fail=$((fail+1)); echo "FAIL $name"; printf '  | %s\n' "$detail" ;;
      *) printf '  | %s\n' "$st $name $detail" ;;
    esac
  done <<<"$out"
  [ "$rc" = 0 ] || { fail=$((fail+1)); echo "FAIL $c-crashed (rc=$rc)"; }
done
finish
