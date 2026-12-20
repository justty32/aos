#!/usr/bin/env bash
# p-webchat.sh: webchat send/reload-page refuse -t inf, nan, too large with exit 2 before a job is taken; "sent, no complete answer" is exit 7, not 3.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init webchat "$1" "$2"
rm -rf "$W"; mkdir -p "$W/r"
trap 'rm -rf "$W/r"' EXIT
LIBS=$(find "$H/lib" -type d -not -name __pycache__ | tr '\n' ':')
# One in-process W (no browser, no kernel): the calls go to its dom() with a string for stdout; the tab is played by t_next and t_answer.
cat > "$W/t.py" <<'EOS'
import sys, io, threading, importlib.machinery, importlib.util
lib, root = sys.argv[1], sys.argv[2]
l = importlib.machinery.SourceFileLoader('webchat_main', lib + '/webchat/webchat')
m = importlib.util.module_from_spec(importlib.util.spec_from_loader('webchat_main', l)); l.exec_module(m)
import wcconf
conf, _ = wcconf.load(root)
w = m.WebchatProc(root, root, conf)
w.sessions_load()
w.jobs, w.q, w.jn = {}, [], 0       # what page_init sets, without its HTTP server
w.polling, w.last_seen, w.last_give, w.human = 0, 0.0, 0.0, None

def call(*argv):
    o = io.StringIO(); rc = w.dom(list(argv), b'', o); return rc, o.getvalue()

for bad in ('inf', 'nan', '1e999', '1e12', '0', '-3'):
    for words in (('send', '-t', bad, '--from', 't', 'hi'), ('reload-page', '-t', bad)):
        rc, txt = call(*words)
        print(f'{words[0]} -t {bad}: rc={rc} one-line={txt.count(chr(10)) == 1} q={len(w.q)}')

# a send that does go to the tab after those refusals, answered with an error once the message is in (phase sent)
res = {}
import time; w.last_seen = time.time()    # the tab was just there
th = threading.Thread(target=lambda: res.update(r=call('send', '-t', '20', '--from', 't', 'hello')))
th.start()
st, d = w.t_next(5, lambda: False)
print('tab got a job:', st, d is not None and d.get('op'))
j = w.jobs[d['id']]; j.phase = 'sent'
w.t_answer({'id': d['id'], 'error': 'the page stopped'})
th.join(10)
rc, txt = res['r']
print(f'sent, no answer: rc={rc} last-line={txt.splitlines()[-1]!r}')

# a job with an endless deadline that got into the queue anyway must not stay given
import wcpage; j2 = wcpage.Job(99, 'send', None, None, 'x', 5, 't')
j2.deadline = float('inf'); w.q.append(j2); w.jobs[99] = j2
try:
    w.t_next(0, lambda: False)
except Exception:
    pass
print('endless job state:', j2.state)
EOS
export PYTHONPATH="$LIBS"
OUT=$(python3 "$W/t.py" "$H/lib" "$W/r" 2>&1)
echo "$OUT" | sed 's/^/  | /'
for bad in inf nan 1e999 1e12 0 -3; do
  for c in send reload-page; do
    t "$c -t $bad is 2, nothing queued" 0 "" "" bash -c 'grep -qx "'"$c"' -t '"$bad"': rc=2 one-line=True q=0" <<<"$1"' _ "$OUT"
  done
done
t "a later send reaches the tab" 0 "" "" bash -c 'grep -qx "tab got a job: 200 send" <<<"$1"' _ "$OUT"
t "sent but no complete answer is 7" 0 "" "" bash -c 'grep -q "^sent, no answer: rc=7 " <<<"$1"' _ "$OUT"
t "an endless job is not left given" 0 "" "" bash -c 'grep -qx "endless job state: waiting" <<<"$1"' _ "$OUT"
finish
