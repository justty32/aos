#!/usr/bin/env bash
# p-webchat.sh: webchat -t that is inf, nan or too large is exit 2; sent but no whole answer is 7; a send the page refused (notsent) is 1 and leaves no session; gap counts from a send's end;
# --from takes a long path and a space, not over 3840 bytes or a TAB.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init webchat "$1" "$2"
rm -rf "$W"; mkdir -p "$W/r"
trap 'rm -rf "$W/r"' EXIT
LIBS=$(find "$H/lib" -type d -not -name __pycache__ | tr '\n' ':')
# One in-process W (no browser, no kernel): the calls go to its dom() with a string for stdout; the tab is played by t_next and t_answer.
cat > "$W/t.py" <<'EOS'
import sys, io, socket, threading, importlib.machinery, importlib.util
lib, root = sys.argv[1], sys.argv[2]
l = importlib.machinery.SourceFileLoader('webchat_main', lib + '/webchat/webchat')
m = importlib.util.module_from_spec(importlib.util.spec_from_loader('webchat_main', l)); l.exec_module(m)
import wcconf
conf, _ = wcconf.load(root)
w = m.WebchatProc(root, root, conf)
w.sessions_load()
w.jobs, w.q, w.jn = {}, [], 0       # what page_init sets, without its HTTP server
w.polling, w.last_seen, w.last_give, w.last_end, w.human = 0, 0.0, 0.0, 0.0, None

class Out(io.StringIO):
    """A call's output; .c is a socket whose peer stays open, so hung_up() (the caller left) says no."""
    def __init__(self):
        super().__init__(); self.c, self.peer = socket.socketpair()

def call(*argv):
    o = Out(); rc = w.dom(list(argv), b'', o); r = o.getvalue(); o.c.close(); o.peer.close(); return rc, r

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

# a send the page refuses: the tab says "sent" in its heartbeat, then answers notsent ("send's exit codes": 1, the conversation is unchanged)
def drive(argv, answer, beat=True):
    """Give a send to the tab, heartbeat phase sent (beat) or set it directly, answer it; returns (rc, stdout)."""
    res = {}
    w.last_seen = time.time()
    th = threading.Thread(target=lambda: res.update(r=call(*argv)))
    th.start()
    st, d = w.t_next(5, lambda: False)
    if beat:
        w.t_beat({'id': d['id'], 'phase': 'sent'}, 0)
    else:
        w.jobs[d['id']].phase = 'sent'
    w.t_answer(dict(answer, id=d['id']))
    th.join(10)
    return res['r']

def rows():
    return [(sid, s['from'], s['stage'], s.get('used', 0)) for sid, s in w.sess['sessions'].items()]

w.sess['sessions'].clear()       # the ones the cases above left
N = 'the page refused the message: MaiGPT said: X'
for beat in (True, False):
    rc, txt = drive(('send', '--new', '--from', 't', 'hi'), {'error': N, 'code': 'notsent'}, beat)
    print(f'refused new (beat={beat}): rc={rc} text={N in txt} rows={rows()} named={w.named_count()} byhand={sum(1 for s in w.sess["sessions"].values() if s.get("stage") == "rm-by-hand")}')
# a normal send makes t's current session; a refused send to it changes nothing
rc, txt = drive(('send', '--new', '--from', 't', 'first'), {'text': 'ok', 'conv': 'c-1'})
print(f'first: rc={rc} rows={rows()}')
before = rows()
rc, txt = drive(('send', '--from', 't', 'again'), {'error': N, 'code': 'notsent'})
print(f'refused follow-up: rc={rc} text={N in txt} same={rows() == before}')
rc, txt = drive(('send', '--new', '--from', 't', 'again'), {'error': N, 'code': 'notsent'})
print(f'refused new over current: rc={rc} same={rows() == before}')
rc, txt = drive(('send', '--from', 't', 'again'), {'error': 'odd', 'code': 'strange'})
print(f'unknown code after sent: rc={rc}')

# gap counts from the END of the previous send: A is given, takes 1.5 s (more than the gap) and ends; B must not be handed over
# before 1 s after that end, and is handed over then, well before the end of the 5 s poll
w.conf['gap'] = 1
w.last_give = w.last_end = 0.0
def bg(*argv):
    res = {}; th = threading.Thread(target=lambda: res.update(r=call(*argv))); th.start(); return th, res
w.last_seen = time.time()
thA, resA = bg('send', '--new', '--from', 'g', 'A')
st, dA = w.t_next(5, lambda: False)
time.sleep(1.5)
w.t_answer({'id': dA['id'], 'text': 'ok', 'conv': 'c-g1'}); thA.join(10)
tend = time.time()
thB, resB = bg('send', '--new', '--from', 'g', 'B')
st, dB = w.t_next(0.4, lambda: False)
print(f'gap: B within 0.4 s of A ending: {"handed" if dB else "held"}')
st, dB = w.t_next(5, lambda: False)
late = time.time() - tend
print(f'gap: B handed over {"in time" if dB and 0.9 <= late < 1.6 else "OUT OF TIME"} ({late:.1f} s after A ended)')
if dB:
    w.t_answer({'id': dB['id'], 'text': 'ok', 'conv': 'c-g2'})
thB.join(10)
w.conf['gap'] = 0

# a job with an endless deadline that got into the queue anyway must not stay given
import wcpage; j2 = wcpage.Job(99, 'send', None, None, 'x', 5, 't')
j2.deadline = float('inf'); w.q.append(j2); w.jobs[99] = j2
try:
    w.t_next(0, lambda: False)
except Exception:
    pass
print('endless job state:', j2.state)
w.q.remove(j2); del w.jobs[99]
# --from: an agent's full root path fits (long, a space in it); over 3840 bytes or with a TAB is 2
for tag, name in (('long', '/r/' + 'a' * 297), ('space', '/home/a b/agent'), ('over', 'n' * 3841), ('tab', 'a\tb')):
    if tag in ('long', 'space'):
        rc, txt = drive(('send', '--new', '--from', name, 'hi'), {'text': 'ok', 'conv': 'c-' + tag})
        kept = any(s['from'] == name for s in w.sess['sessions'].values()) and f'\t{name}\t' in call('ls')[1]
        print(f'from {tag}: rc={rc} kept={kept}')
    else:
        rc, txt = call('send', '--new', '--from', name, 'hi')
        print(f'from {tag}: rc={rc} said={txt.strip().partition("--from is ")[2]}')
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
t "a refused new send is 1, its text kept, no session left (beat)" 0 "" "" bash -c 'grep -qx "refused new (beat=True): rc=1 text=True rows=\[\] named=0 byhand=0" <<<"$1"' _ "$OUT"
t "a refused new send is 1, no session left (phase set)" 0 "" "" bash -c 'grep -qx "refused new (beat=False): rc=1 text=True rows=\[\] named=0 byhand=0" <<<"$1"' _ "$OUT"
t "a refused follow-up is 1 and changes nothing" 0 "" "" bash -c 'grep -qx "refused follow-up: rc=1 text=True same=True" <<<"$1"' _ "$OUT"
t "a refused new send leaves the current one as it was" 0 "" "" bash -c 'grep -qx "refused new over current: rc=1 same=True" <<<"$1"' _ "$OUT"
t "an unknown code after sent is 7" 0 "" "" bash -c 'grep -qx "unknown code after sent: rc=7" <<<"$1"' _ "$OUT"
t "an endless job is not left given" 0 "" "" bash -c 'grep -qx "endless job state: waiting" <<<"$1"' _ "$OUT"
t "gap counts from the previous send's end: held, then handed over" 0 "" "" bash -c 'grep -qx "gap: B within 0.4 s of A ending: held" <<<"$1" && grep -q "^gap: B handed over in time" <<<"$1"' _ "$OUT"
t "--from of 300 characters passes and is kept whole" 0 "" "" bash -c 'grep -qx "from long: rc=0 kept=True" <<<"$1"' _ "$OUT"
t "--from with a space passes and is kept whole" 0 "" "" bash -c 'grep -qx "from space: rc=0 kept=True" <<<"$1"' _ "$OUT"
t "--from of 3841 bytes is 2, limit and length named" 0 "" "" bash -c 'grep -q "^from over: rc=2 said=a name of 1 to 3840 bytes .*: this one is 3841 bytes$" <<<"$1"' _ "$OUT"
t "--from with a TAB is 2" 0 "" "" bash -c 'grep -q "^from tab: rc=2 said=.*this one has a TAB" <<<"$1"' _ "$OUT"
finish
