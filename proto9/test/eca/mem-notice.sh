#!/usr/bin/env bash
# mem-notice.sh: harness eca-mem-notice: an eca whose programs are killed for memory repeatedly is told so by the CLI's hook (ecakmemkill, eca-mem-hook).
# Units on made-up cgroup folders; then a root of its own under <work> with an eca kernel and a stub `claude` that runs its hooks (never a real CLI).
# Limits of 96 and 200 MB on real systemd scopes; each eater ends by itself at 192 MB. The live part needs a systemd user session.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-mem-notice "$1" "$2"
rm -rf "$W"; mkdir -p "$W/stub" "$W/log" "$W/lock" "$W/seen" "$W/work" "$W/conf" "$W/unit"; W=$(realpath "$W")
ok() {   # ok NAME RC [DETAIL]
  if [ "$2" = 0 ]; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "${3-}" | tail -n 12 | cut -c1-600 | sed 's/^/  | /'; fi
}
waitfor() {   # waitfor SECONDS CMD...
  local end=$(($(date +%s) + $1)); shift
  while :; do "$@" >/dev/null 2>&1 && return 0; [ "$(date +%s)" -gt "$end" ] && return 1; sleep 0.2; done
}

# ---- units ----
got=$(timeout 60 python3 - "$H" "$W/unit" <<'PY' 2>&1
import json, os, subprocess, sys, time, types
sys.dont_write_bytecode = True
H, W = sys.argv[1:]
sys.path.insert(0, H + '/lib/base')
import aos_path  # noqa: F401
import ecakmemkill as K
clock = [1_800_000_000.0]
K.time = types.SimpleNamespace(time=lambda: clock[0], strftime=time.strftime, localtime=time.localtime)      # the module's clock
def check(name, ok, got=''):
    print(name, 'ok' if ok else f'got {got!r}')
n = 0
def agent():
    global n
    n += 1
    x = f'{W}/x{n}'
    os.makedirs(x)
    open(x + '/log', 'w').close()
    return x
def data(x):
    with open(x + '/eca/mem-kills') as fh:
        return json.load(fh)
def log(x):
    with open(x + '/log') as fh:
        return fh.read()
x = agent()
check('unit-nothing', K.tell(x) is None and not os.path.exists(x + '/eca'))
K.record(x, 1, '96M', '/K')
check('unit-single-quiet', K.tell(x) is None and 'its limit is 96M (1 within an hour)' in log(x), log(x))
clock[0] += 3601
K.record(x, 1, '96M', '/K')
check('unit-second-after-an-hour-quiet', K.tell(x) is None, data(x))
clock[0] += 3599
K.record(x, 1, '96M', '/K')
t = K.tell(x)
check('unit-second-within-the-hour', t and 'killed 2 times' in t and '96M' in t and '/K/eca-kernel/limits.json' in t and x in t and len(t) < 900, t)
check('unit-told-once', K.tell(x) is None)
clock[0] += 100
K.record(x, 1, '96M', '/K')
check('unit-again-too-soon', K.tell(x) is None)
clock[0] += 499
check('unit-again-599-s', K.tell(x) is None)
clock[0] += 1
t = K.tell(x)
check('unit-again-600-s', t and 'killed 2 times' in t, t)      # the first of the three is over an hour old
clock[0] += 5000
check('unit-no-new-kill', K.tell(x) is None)
check('unit-mode', os.stat(x + '/eca/mem-kills').st_mode & 0o777 == 0o600)
x = agent()
K.record(x, 2, '8G', '')
clock[0] += 90000
t = K.tell(x)
check('unit-told-late-no-kernel', t and 'killed 2 times' in t and '"mem" in the --ns list' in t and 'limits.json' not in t, t)
x = agent()
for _ in range(300):
    K.record(x, 1, '96M', '')
    clock[0] += 20
check('unit-storm-bounded', len(data(x)['kills']) <= 61 and log(x).count('\n') < 100, data(x))
with open(x + '/eca/mem-kills', 'w') as fh:
    fh.write('spoiled' * 100)
check('unit-spoiled', K.tell(x) is None)
K.record(x, 2, '96M', '')
check('unit-spoiled-begins-anew', 'killed 2 times' in (K.tell(x) or ''))

def events(cg, oom, kill):
    with open(cg + '/memory.events', 'w') as fh:
        fh.write(f'low 0\nhigh 0\nmax 9\noom {oom}\noom_kill {kill}\noom_group_kill 0\n')
def until(fn):
    end = time.monotonic() + 5
    while not fn() and time.monotonic() < end:
        time.sleep(0.02)
    return fn()
def total(x):
    return sum(k[1] for k in data(x)['kills']) if os.path.exists(x + '/eca/mem-kills') else 0
x, cg = agent(), W + '/cg'
os.makedirs(cg)
events(cg, 5, 5)
w = K.Watch(cg, x, '96M', '', False)
events(cg, 6, 7)
check('unit-watch-from-now', until(lambda: total(x) == 2), total(x))
events(cg, 6, 9)
w.look()
check('unit-watch-whole-computer-not-counted', total(x) == 2, total(x))
events(cg, 7, 10)
check('unit-watch-goes-on', until(lambda: total(x) == 3), total(x))
os.unlink(cg + '/memory.events')
w.look()
check('unit-watch-gone', total(x) == 3)

def hook(x, ev, **more):
    r = subprocess.run([H + '/lib/agent/eca/kernel/eca-mem-hook', x], input=json.dumps(dict(more, hook_event_name=ev)), capture_output=True, text=True, timeout=20)
    return r.returncode, r.stdout, r.stderr
x = agent()
K.time = time
K.record(x, 2, '96M', '')
check('unit-hook-subagent', hook(x, 'PostToolUse', agent_id='a1') == (0, '', ''))
rc, out, err = hook(x, 'PostToolUseFailure')
o = json.loads(out or '{}').get('hookSpecificOutput', {})
check('unit-hook-says', (rc, err, o.get('hookEventName')) == (0, '', 'PostToolUseFailure') and 'killed 2 times' in o['additionalContext'], out + err)
check('unit-hook-once', hook(x, 'PostToolUse') == (0, '', ''))
check('unit-hook-bad-stdin', subprocess.run([H + '/lib/agent/eca/kernel/eca-mem-hook', x], input='x', capture_output=True, text=True, timeout=20).returncode == 0)
print('unit-end ok')
PY
)
while read -r n rest; do case $n in unit-*) [ "$rest" = ok ]; ok "$n" $? "$rest";; esac; done <<< "$got"
printf '%s\n' "$got" | grep -q '^unit-end '; ok units-ran-to-the-end $? "$got"

# ---- live part ----
systemd-run --user --scope --quiet --collect -p MemoryMax=100M -p MemorySwapMax=0 -p OOMPolicy=continue -- true >/dev/null 2>&1 \
  || { echo "NOTE live part skipped: no systemd user session (no PASS counted)"; finish; exit; }
if ! python3 -c 'import sys; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1]); from aos_cgcap import capped; sys.exit(1 if capped() else 0)' \
     "$H/lib/base" 2>/dev/null; then echo "NOTE live part skipped: this harness itself runs under a cap (no PASS counted)"; finish; exit; fi

# the stub: yield-stub.py that runs its settings' hooks and keeps what they print; EAT <tag>: a tool whose program eats memory; SELF <tag>: the CLI does
cp "$HERE/yield-stub.py" "$W/stub/ystub.py"; cp "$HERE/yieldscreen.py" "$W/stub/"
cat > "$W/stub/eat.py" <<'PY'
# eat.py: takes at most 192 MB, 16 MB at a time, then ends by itself.
import resource, time
resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))
a = []
for _ in range(12):
    a.append(b'x' * (16 << 20))
    time.sleep(0.01)
PY
cat > "$W/stub/claude" <<'PY'
#!/usr/bin/env python3
# stub claude of harness eca-mem-notice (never a real CLI): yield-stub.py, its hooks' output kept in <work>/log/<name>.told.
import json, os, re, subprocess, sys
sys.dont_write_bytecode = True
import yieldscreen, ystub
EATER = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'eat.py')
def hook(ev, **d):
    f = ystub.arg('--settings')
    if not f:
        return
    with open(f) as fh:
        groups = json.load(fh).get('hooks', {}).get(ev, [])
    env = dict(os.environ)
    if screen:
        env['CLAUDE_CODE_MESSAGING_SOCKET'] = screen[0].path
    for h in [h for g in groups for h in g['hooks']]:
        r = subprocess.run(h['command'], shell=True, input=json.dumps(dict(d, hook_event_name=ev, session_id=ystub.sid)).encode(),
                           env=env, stdout=subprocess.PIPE, timeout=30)
        try:
            o = json.loads(r.stdout).get('hookSpecificOutput', {})
        except (ValueError, AttributeError):
            continue
        if o.get('additionalContext'):
            with open(f'{ystub.W}/log/{ystub.NAME}.told', 'a') as fh:
                fh.write(json.dumps([o['hookEventName'], o['additionalContext']]) + '\n')
def tools(text):
    for tag in re.findall(r'EAT (\w+)', text):
        if ystub.once(tag):
            rc = subprocess.run([sys.executable, EATER], stdin=subprocess.DEVNULL, timeout=60).returncode
            ystub.log('ATE', tag, rc)
            hook('PostToolUseFailure' if rc else 'PostToolUse', tool_name='Bash', tool_use_id=tag)
    for tag in re.findall(r'SELF (\w+)', text):
        if ystub.once(tag):
            exec(open(EATER).read(), {})
            ystub.log('SELF-LIVED', tag)
screen, take, seconds = [], ystub.take, ystub.seconds
def take_off(m):
    hook('UserPromptSubmit', prompt=m['message']['content'])
    take(m)
    tools(m['message']['content'])
def seconds_screen(text):
    if screen:
        tools(text)
    return seconds(text)
class Screen(yieldscreen.Screen):
    def __init__(self, B):
        super().__init__(B)
        screen.append(self)
    def hook(self, ev, **d):
        hook(ev, **d)
yieldscreen.Screen, ystub.take, ystub.seconds = Screen, take_off, seconds_screen
sys.exit(ystub.main())
PY
chmod +x "$W/stub/claude"
T=$(mktemp -d /tmp/ecan.XXXXXX)      # short: tmux sockets and the stub screen's socket
echo "$T" > "$W/sockdir"
export PATH="$W/stub:$PATH" TMUX_TMPDIR="$T" CLAUDE_CONFIG_DIR="$W/conf"
unset TMUX
cleanup() {
  local s
  aos-shutdown "$W/r" >/dev/null 2>&1
  for s in "$T"/tmux-*/aos-eca-*; do [ -S "$s" ] && tmux -S "$s" kill-server 2>/dev/null; done
  rm -rf "$T"
}
trap cleanup EXIT
die() { ok "$1" 1 "$2"; finish; exit 1; }
out=$(timeout 60 aos-boot "$W/r" 2>&1) || die boot "$out"
R=$(realpath "$W/r")
out=$(aos req "$R" kernel exec --name eca-kernel --log k.log "$H/src/eca-kernel" 2>&1) || die exec-kernel "$out"
K=$R/kernel/procs/eca-kernel
waitfor 15 aos req "$K" eca-kernel queue || die kernel-up "$(aos req "$K" eca-kernel queue 2>&1)"
echo '[{"cost":"mem","who":"each","per":"now","max":"96M","then":"kill"}]' > "$K/eca-kernel/limits.json"
mk() {   # mk NAME [kernel exec flags]: an eca on the stub, counted by K; sets P N TOLD
  local got; N=$1; shift
  P=$R/kernel/procs/$N TOLD=$W/log/$N.told; : > "$TOLD"
  got=$(aos req "$R" kernel exec --name "$N" --log log --cwd "$W/work" "$@" "$H/src/eca-claude" 2>&1) \
    && waitfor 20 aos req "$P" agent status && got=$(aos req "$P" agent llm set '$AOS_HOME/lib/agent/eca/eca-llm' claude --eca-kernel "$K" 2>&1)
  ok "$N-start" $? "$got"
}
ask() { aos req "$P" agent ask -t 60 "$@" </dev/null 2>&1; }
told() { wc -l < "$TOLD"; }
last() { tail -1 "$TOLD"; }
kills() { python3 -c 'import json,sys; print(sum(k[1] for k in json.load(open(sys.argv[1]))["kills"]))' "$P/eca/mem-kills" 2>/dev/null || echo 0; }
why() { cat "$P/eca/mem-kills" "$TOLD" "$W/log/$N.log"; tail -8 "$P/log"; }
earlier() {   # the last message was SECONDS earlier than it was
  python3 -c 'import json,sys; p=sys.argv[1]; d=json.load(open(p)); d["told_at"]-=int(sys.argv[2]); open(p,"w").write(json.dumps(d))' "$P/eca/mem-kills" "$1"
}

# a round off screen: one kill is only logged; the second is told right after the tool; the third waits its ten minutes
mk off
ask "say-one EAT e1" | grep -q 'stub answer'; ok off-answered $? "$(why)"
grep -q '^ATE e1 -9' "$W/log/off.log"; ok off-eater-killed $? "$(why)"
[ "$(kills)" = 1 ] && [ "$(told)" = 0 ]; ok off-single-not-told $? "$(why)"
[ "$(grep -c 'killed for memory: its limit is 96M' "$P/log")" = 1 ]; ok off-single-logged $? "$(why)"
ask "say-two EAT e2" >/dev/null
[ "$(told)" = 1 ] && last | grep -q '^\["PostToolUseFailure", .*killed 2 times since .*96M.*limits.json'; ok off-second-told $? "$(why)"
ask "say-three EAT e3" >/dev/null
[ "$(kills)" = 3 ] && [ "$(told)" = 1 ]; ok off-third-too-soon $? "$(why)"
earlier 600
ask say-four >/dev/null
[ "$(told)" = 2 ] && last | grep -q '^\["UserPromptSubmit", .*killed 3 times'; ok off-told-at-next-round $? "$(why)"
ask say-five >/dev/null
[ "$(told)" = 2 ]; ok off-no-new-kill-no-message $? "$(why)"

# the CLI itself is the one killed: its scope goes with it, the count stays; the next round is told
mk self
got=$(ask "say-one SELF s1"); grep -q 'claude exited 137: killed for memory: the limit is 96M for claude and everything it starts together' <<< "$got"; ok self-ask-says-memory $? "$got"
got=$(aos req "$P" agent status 2>&1); grep -q 'killed for memory: the limit is 96M' <<< "$got"; ok self-status-says-memory $? "$got"
ask "say-two SELF s2" >/dev/null
! grep -q SELF-LIVED "$W/log/self.log" && [ "$(told)" = 0 ]; ok self-killed $? "$(why)"
[ "$(kills)" = 2 ]; ok self-count-survives $? "$(why)"
aos req "$P" agent ctl cancel >/dev/null 2>&1; ask say-three >/dev/null
[ "$(told)" -ge 1 ] && grep -q '^\["UserPromptSubmit", .*your CLI itself.*killed 2 times' "$TOLD"; ok self-next-round-told $? "$(why)"

# the same, ten times in a row: eca-run reads the count before the scope is gone
mkdir -p "$W/fake"; P=$W/fake
for _ in 1 2 3 4 5 6 7 8 9 10; do AOS_AGENT_SELF=$P timeout 60 aos-eca-run --eca-kernel "$K" claude -- python3 "$W/stub/eat.py" >/dev/null 2>&1; done
[ "$(kills)" = 10 ]; ok self-ten-of-ten $? "$(cat "$P/eca/mem-kills")"

# killed with -9 by a person, not for memory: said as that, by eca-llm too, for each CLI
for c in claude codex pi; do
  mkdir -p "$W/nine"; printf '#!/bin/sh\nkill -9 $$\n' > "$W/nine/$c"; chmod +x "$W/nine/$c"
  got=$(echo '{"round":[{"text":"hi"}]}' | PATH="$W/nine:$PATH" timeout 60 "$H/lib/agent/eca/eca-llm" $c --eca-kernel "$K" 2>&1)
  [ "$got" = "error: eca-llm: $c exited 137: killed by signal 9 (SIGKILL)" ]; ok "nine-$c" $? "$got"
  printf '#!/bin/sh\nexec python3 "%s/stub/eat.py"\n' "$W" > "$W/nine/$c"
  got=$(echo '{"round":[{"text":"hi"}]}' | PATH="$W/nine:$PATH" AOS_AGENT_SELF=$W/fake timeout 60 "$H/lib/agent/eca/eca-llm" $c --eca-kernel "$K" 2>&1)
  [ "$got" = "error: eca-llm: $c exited 137: killed for memory: the limit is 96M for $c and everything it starts together" ]; ok "memory-$c" $? "$got"
  printf '#!/bin/sh\nexit 4\n' > "$W/nine/$c"
  got=$(echo '{"round":[{"text":"hi"}]}' | PATH="$W/nine:$PATH" timeout 60 "$H/lib/agent/eca/eca-llm" $c --eca-kernel "$K" 2>&1)
  [ "$got" = "error: eca-llm: $c exited 4: it said nothing" ]; ok "silent-$c" $? "$got"
done
printf '#!/bin/sh\nexec python3 "%s/stub/eat.py"\n' "$W" > "$W/nine/agy"; chmod +x "$W/nine/agy"
got=$(echo '{"round":[{"text":"hi"}]}' | AOS_AGENT_SELF=$W/fake timeout 60 "$H/lib/agent/eca/eca-llm" agy --bin "$W/nine/agy" --eca-kernel "$K" 2>&1)
grep -q '^error: eca-llm: agy: .*killed for memory: the limit is 96M for agy' <<< "$got"; ok memory-agy $? "$got"

# in the screen
if command -v tmux >/dev/null; then
  mk scr
  s=aos-eca-$(python3 -c 'import hashlib,sys; print(hashlib.sha1(sys.argv[1].encode()).hexdigest()[:10])' "$P")
  pane() { tmux -L "$s" capture-pane -p -S - -t "$s" 2>&1; }
  ready() { pane | grep -q 'stub screen ready'; }
  typed() { tmux -L "$s" send-keys -t "$s" -l -- "$1"; tmux -L "$s" send-keys -t "$s" Enter; }
  stops() { [ "$(grep -c '^STOP ' "$W/log/$N.log")" -ge "$1" ]; }
  got=$(aos req "$P" eca open </dev/null 2>&1); waitfor 20 ready; ok screen-ready $? "$got $(pane)"
  typed "say-one EAT c1"; waitfor 40 stops 1
  [ "$(kills)" = 1 ] && [ "$(told)" = 0 ]; ok screen-single-not-told $? "$(why)"
  typed "say-two EAT c2"; waitfor 40 stops 2
  [ "$(told)" = 1 ] && last | grep -q '^\["PostToolUseFailure", .*killed 2 times'; ok screen-second-told $? "$(why)"
  aos req "$P" eca close </dev/null >/dev/null 2>&1
else echo "NOTE screen case skipped: no tmux (no PASS counted)"; fi

# under the agent's own "mem": the count of that cgroup, also from a box that shows /sys
echo '[]' > "$K/eca-kernel/limits.json"
echo '{"mem":"200M"}' > "$W/own.json"; echo '{"mem":"200M","fs":{"rest":"open"}}' > "$W/box.json"
own() {   # own NAME LIST: now and then the system kills one more process with the eater, here the agent itself: then another agent, three at most
  local try
  for try in 1 2 3; do
    mk "$1$try" --ns "$2"
    ask "say-one EAT $1a" >/dev/null; ask "say-two EAT $1b" >/dev/null
    [ "$(told)" = 1 ] && break
  done
  last | grep -q 'killed [2-4] times.*200M.*--ns list'; ok "$1-told" $? "$(why)"
}
own own "$W/own.json"
if command -v bwrap >/dev/null; then own box "$W/box.json"; else echo "NOTE box case skipped: no bwrap (no PASS counted)"; fi
finish
