#!/usr/bin/env bash
# mem.sh: harness eca-mem: every eca CLI scope has a memory limit (limits.json rows "then": "kill", 8G without one; ecakmem, ecakspawn, aos_cgcap.caps).
# Boots roots of its own under <work> with an eca kernel and a stub `claude` first on PATH (it records its cgroup; never a real CLI, no model).
# The live part needs a systemd user session (the screen case tmux too). The stub's memory eater stops by itself under 500 MB.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-mem "$1" "$2"
rm -rf "$W"; mkdir -p "$W/stub" "$W/log" "$W/lock" "$W/seen" "$W/work" "$W/conf" "$W/fakebin" "$W/unit"; W=$(realpath "$W")
ok() {   # ok NAME RC [DETAIL]
  if [ "$2" = 0 ]; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "${3-}" | tail -n 12 | cut -c1-400 | sed 's/^/  | /'; fi
}
waitfor() {   # waitfor SECONDS CMD...
  local end=$(($(date +%s) + $1)); shift
  while :; do "$@" >/dev/null 2>&1 && return 0; [ "$(date +%s)" -gt "$end" ] && return 1; sleep 0.2; done
}

# ---- units: the kill rows, mem_limit, limit set, caps() on made-up cgroup trees (no aos booted) ----
got=$(timeout 60 python3 - "$H/lib/base" "$W/unit" <<'PY' 2>&1
import json, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import aos_path  # noqa: F401
W = sys.argv[2]
G8, M128, M256, M64 = 8 << 30, 128 << 20, 256 << 20, 64 << 20
def check(name, fn, want):
    try:
        got = fn()
    except Exception as e:
        got = f'{type(e).__name__}: {e}'
    print(f'{name} {"ok" if got == want else f"got {got!r}, want {want!r}"}')

def row(who='each', mx='128M', then='kill', cost='mem', per='now', **more):
    return dict(cost=cost, who=who, per=per, max=mx, then=then, **more)

def why(r):
    from ecaklimit import row_why
    return row_why(r)
for n, r in [('text', row(mx='8G')), ('number', row(mx=1000000)), ('null', row(mx=None)), ('cli-how', row(cli='claude', how='screen')),
             ('name', row(who='/x/kernel/procs/a', mx='16G'))]:
    check(f'row-good-{n}', lambda: why(r), '')
for n, r in [('who-all-cli', row(who='all', cli='claude')), ('cost-running', row(cost='running', mx=1)), ('cost-cpu', row(cost='cpu', mx=1)),
             ('max-lots', row(mx='lots')), ('max-0', row(mx=0)), ('per-day', row(per='day')),
             ('wait-text', row(who='all', mx='8G', then='wait')), ('wait-null', row(who='all', mx=None, then='wait'))]:
    check(f'row-bad-{n}', lambda: bool(why(r)), True)

K = W + '/K'
os.makedirs(K + '/eca-kernel')
F = K + '/eca-kernel/limits.json'
def put(rows):
    if os.path.exists(F):
        os.unlink(F)
    if rows is not None:
        with open(F, 'w') as fh:
            fh.write(rows if isinstance(rows, str) else json.dumps(rows))
def lim(cli='claude', how='turn', frm='/a'):
    from ecakmem import mem_limit
    v = mem_limit(K, cli, how, frm)
    v = v[0] if isinstance(v, tuple) else v
    if isinstance(v, str):
        from nslist import mem_bytes
        v = mem_bytes(v)
    return v
def pick(name, rows, want, **kw):
    put(rows)
    check(f'limit-{name}', lambda: lim(**kw), want)
pick('no-file', None, G8)
pick('empty', [], G8)
pick('each-text', [row()], M128)
pick('each-number', [row(mx=1000000)], 1000000)
pick('each-null', [row(mx=None)], None)
pick('name-larger', [row(), row('/a', '256M')], M256)
pick('name-smaller', [row('/a', '64M'), row()], M64)
pick('name-null', [row(), row('/a', None)], None)
pick('name-beats-each-null', [row(mx=None), row('/a', '256M')], M256)
pick('other-name', [row(), row('/b', '256M')], M128)
pick('no-from', [row(), row('/a', '256M')], M128, frm=None)
pick('smallest-each', [row(mx='256M'), row(), row(mx=None)], M128)
pick('smallest-name', [row('/a', None), row('/a', '256M'), row('/a', '64M')], M64)
pick('only-other-name', [row('/b', '64M')], G8)
pick('cli-fits', [row(cli='claude')], M128)
pick('cli-other', [row(cli='codex')], G8)
pick('how-fits', [row(how='screen')], M128, how='screen')
pick('how-other', [row(how='screen')], G8)
pick('beside-wait-row', [row('all', 1000, then='wait'), row()], M128)
pick('broken-json', 'not json', G8)
pick('broken-row', [row(), row(per='day')], G8)
pick('beside-total-row', [row('all', '64M'), row()], M128)
pick('only-total-row', [row('all', '64M')], G8)

def setmax(n, value):
    from ecaklimit import Limits
    return Limits(K + '/eca-kernel').set_max(n, value)[0]
for n, value, want in [('text', '16G', 16 << 30), ('number', '1000000', 1000000), ('null', 'null', None)]:
    put([row()])
    check(f'set-kill-{n}', lambda: (setmax('1', value), lim()), (0, want))
for n, value in [('lots', 'lots'), ('0', '0')]:
    put([row()])
    check(f'set-kill-{n}-refused', lambda: (setmax('1', value), lim()), (2, M128))
for n, value in [('text', '8G'), ('null', 'null')]:
    put([row('all', 3, cost='running', then='wait')])
    check(f'set-running-{n}-refused', lambda: (setmax('1', value), json.load(open(F))[0]['max']), (2, 3))

SVC = 'user.slice/user-1000.slice/user@1000.service'
APP = SVC + '/app.slice/run-1.scope'
ECA = SVC + '/aos.slice/aos-eca.slice/aos-eca-1-2.scope'
n = 0
def tree(name, own, files, want, proc=None):
    global n
    n += 1
    root = f'{W}/{n}/fs'
    os.makedirs(f'{root}/{own}')
    for d, what in files.items():
        os.makedirs(f'{root}/{d}', exist_ok=True)
        for f, text in what.items():
            with open(f'{root}/{d}/{f}', 'w') as fh:
                fh.write(text + '\n')
    p = f'{W}/{n}/cgroup'
    with open(p, 'w') as fh:
        fh.write(proc if proc is not None else f'0::/{own}\n')
    def run():
        from aos_cgcap import caps
        return caps(proc_file=p, root=root, uid=1000)
    check(f'caps-{name}', run, want)
M, G = {'memory.max': '805306368', 'cpu.max': 'max 100000'}, {'memory.max': '1073741824', 'cpu.max': '50000 100000'}
tree('mem', APP, {APP: M}, (805306368, None, 1))
tree('cpu', APP, {APP: {'memory.max': 'max', 'cpu.max': '100000 100000'}}, (None, 1.0, 1))
tree('smallest-of-each', APP + '/x', {APP: G, APP + '/x': M}, (805306368, 0.5, 2))
tree('outer-mem-smaller', APP + '/x', {APP: M, APP + '/x': G}, (805306368, 0.5, 2))
tree('none', APP, {APP: {'memory.max': 'max', 'cpu.max': 'max 100000'}}, None)
tree('shared-only', APP, {SVC: M}, None)
tree('shared-eca-slice', ECA, {ECA: M, SVC + '/aos.slice/aos-eca.slice': {'memory.max': '104857600'}}, (805306368, None, 1))
tree('folder-not-seen', APP, {APP: M}, 'unseen', proc='0::/nowhere/at/all\n')
tree('unreadable-proc', APP, {APP: M}, None, proc='')
import ecakmem
own, box = f'{W}/own', f'{W}/box'
for d, doc in ((own, {'mem': '16G', 'cpu': 1}), (box, {'mem': '16G', 'fs': {'rest': 'open'}})):
    os.makedirs(f'{d}/ns')
    with open(f'{d}/ns/list.json', 'w') as fh:
        json.dump(doc, fh)
g = 1 << 30
def place(cap, x, limit=8 * g):
    return lambda: ecakmem.plan(cap, x, limit)[:2] + (bool(ecakmem.plan(cap, x, limit)[2]),)
check('caps-plan-none', place(None, own), ('free', None, False))
check('caps-plan-smaller', place((4 * g, None, 1), own), ('stay', None, False))
check('caps-plan-own', place((16 * g, 1.0, 1), own), ('move', 1.0, False))
check('caps-plan-own-cpu', place((None, 1.0, 1), own), ('move', 1.0, False))
check('caps-plan-more-around', place((16 * g, 1.0, 2), own), ('stay', None, True))
check('caps-plan-tree', place((16 * g, None, 1), f'{W}/nolist'), ('stay', None, True))
check('caps-plan-box', place((16 * g, None, 1), box), ('stay', None, True))
check('caps-plan-unseen', place('unseen', own), ('stay', None, True))
check('caps-plan-total-own-smaller', lambda: ecakmem.plan((4 * g, 1.0, 1), own, 4 * g, True)[:2], ('move', 1.0))
check('caps-plan-total-more-around', lambda: ecakmem.plan((4 * g, None, 2), own, 4 * g, True)[0], 'stay')
check('caps-plan-no-limit', place((16 * g, None, 1), own, None), ('stay', None, False))
PY
)
urc=$?
while read -r n rest; do
  case $n in row-*|limit-*|set-*|caps-*) [ "$rest" = ok ]; ok "$n" $? "$rest";; esac
done <<< "$got"
[ "$urc" = 0 ] && printf '%s\n' "$got" | grep -q '^caps-plan-no-limit '; ok units-ran-to-the-end $? "$got"

# ---- live part ----
systemd-run --user --scope --quiet --collect -p MemoryMax=805306368 -p MemorySwapMax=0 -p OOMPolicy=continue -- true >/dev/null 2>&1 \
  || { echo "NOTE live part skipped: no systemd user session (no PASS counted)"; finish; exit; }
if ! python3 -c 'import sys; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1]); from aos_cgcap import capped; sys.exit(1 if capped() else 0)' \
     "$H/lib/base" 2>/dev/null; then echo "NOTE live part skipped: this harness itself runs under a cap (no PASS counted)"; finish; exit; fi

# the stub: yield-stub.py with a record of its cgroup; on HOG (off screen) or GORGE (screen) a child that eats memory beside a sleeping one
cp "$HERE/yield-stub.py" "$W/stub/ystub.py"; cp "$HERE/yieldscreen.py" "$W/stub/"
cat > "$W/stub/claude" <<'PY'
#!/usr/bin/env python3
# stub claude of harness eca-mem (never a real CLI): records its cgroup, then behaves as yield-stub.py.
import json, os, subprocess, sys
sys.dont_write_bytecode = True
import ystub
CG = open('/proc/self/cgroup').read().split('::', 1)[1].strip()
def read(d, f):
    try:
        with open(f'/sys/fs/cgroup{d}/{f}') as fh:
            return fh.read().strip()
    except OSError:
        return None
caps, d = [], CG
while d not in ('/', ''):
    caps.append(read(d, 'memory.max'))
    d = os.path.dirname(d)
def record(**kv):
    with open(f'{ystub.W}/log/{ystub.NAME}.cg', 'a') as fh:
        fh.write(json.dumps(kv) + '\n')
record(kind='off' if '-p' in sys.argv else 'screen', pid=os.getpid(), cg=CG, caps=caps,
       mem=read(CG, 'memory.max'), swap=read(CG, 'memory.swap.max'), cpu=read(CG, 'cpu.max'))
# at most 29 * 16 MB, and never more than 1 GB of address space
EAT = '''import resource, time
resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))
a = []
for _ in range(29):
    a.append(b"x" * (16 << 20))
    time.sleep(0.02)
'''
def eat(kind):
    null = subprocess.DEVNULL
    s = subprocess.Popen(['sleep', '120'], stdin=null, stdout=null, stderr=null, start_new_session=True)
    rc = subprocess.run([sys.executable, '-c', EAT], stdin=null, stdout=null, stderr=null, timeout=60).returncode
    record(kind=kind, rc=rc, sleeper=s.pid, alive=s.poll() is None)
take, seconds = ystub.take, ystub.seconds
def take_hog(m):
    take(m)
    if 'HOG' in m['message']['content'] and ystub.once('hog'):
        eat('hog')
def seconds_gorge(text):
    if 'GORGE' in text and ystub.once('gorge'):
        eat('gorge')
    return seconds(text)
ystub.take, ystub.seconds = take_hog, seconds_gorge
sys.exit(ystub.main())
PY
chmod +x "$W/stub/claude"
printf '#!/bin/sh\necho "$*" >> "%s/fake-sd.calls"\nexit 1\n' "$W" > "$W/fakebin/systemd-run"
chmod +x "$W/fakebin/systemd-run"
T=$(mktemp -d /tmp/ecam.XXXXXX)      # short: tmux sockets and the stub screen's socket
echo "$T" > "$W/sockdir"
export PATH="$W/stub:$PATH" TMUX_TMPDIR="$T" CLAUDE_CONFIG_DIR="$W/conf"
unset TMUX
ROOTS=()
alive() {   # alive PID: a sleeping child of this run's stub (its command, and our folder in its env), so never a stranger's pid
  tr '\0' ' ' 2>/dev/null < "/proc/$1/cmdline" | grep -qx 'sleep 120 ' && tr '\0' '\n' 2>/dev/null < "/proc/$1/environ" | grep -qF "$W/stub"
}
cleanup() {
  local r s p
  for r in "${ROOTS[@]}"; do aos-shutdown "$r" >/dev/null 2>&1; done
  for s in "$T"/tmux-*/aos-eca-*; do [ -S "$s" ] && tmux -S "$s" kill-server 2>/dev/null; done
  for p in $(cat "$W"/log/*.cg 2>/dev/null | sed -n 's/.*"sleeper": \([0-9]*\).*/\1/p'); do
    alive "$p" && kill "$p" 2>/dev/null
  done
  rm -rf "$T"
}
trap cleanup EXIT
die() { ok "$1" 1 "$2"; finish; exit 1; }
out=$(aos-boot "$W/r" 2>&1) || die boot "$out"
R=$(realpath "$W/r"); ROOTS+=("$R")
out=$(aos req "$R" kernel exec --name eca-kernel --log k.log "$H/src/eca-kernel" 2>&1) || die exec-kernel "$out"
K=$R/kernel/procs/eca-kernel
waitfor 15 aos req "$K" eca-kernel queue || die kernel-up "$(aos req "$K" eca-kernel queue 2>&1)"
queue() { aos req "$K" eca-kernel queue 2>&1; }
head1() { queue | head -1; }
no_slot() { head1 | grep -q '^running 0 '; }

kill_row() { printf '{"cost":"mem","who":"%s","per":"now","max":%s,"then":"kill"}' "$1" "$2"; }      # WHO MAX (as JSON)
limits() { local IFS=,; printf '[%s]\n' "$*" > "$K/eca-kernel/limits.json"; }
nolimits() { rm -f "$K/eca-kernel/limits.json"; }
ASK=(--eca-kernel "$K")      # the llm line's own flags; empty: an eca whose line names no eca kernel
mk() {   # mk ROOT NAME [kernel exec flags]: an eca on eca-llm claude, counted by K (ASK); sets P N CG
  local r=$1 got; N=$2; shift 2
  P=$r/kernel/procs/$N CG=$W/log/$N.cg; : > "$CG"
  got=$(aos req "$r" kernel exec --name "$N" --log log --cwd "$W/work" "$@" "$H/src/eca-claude" 2>&1) || { echo "$got"; return 1; }
  waitfor 20 aos req "$P" agent status || { echo "$got"; return 1; }
  aos req "$P" agent llm set '$AOS_HOME/lib/agent/eca/eca-llm' claude "${ASK[@]}"
}
mk_ok() { local tag=$2; mk "$@" > "$W/mk.out" 2>&1 && return 0; ok "$tag-start" 1 "$(cat "$W/mk.out")"; return 1; }
rec() { grep -F "\"kind\": \"$1\"" "$CG" | tail -1; }
has_rec() { [ -n "$(rec "$1")" ]; }
# is_rec KIND EXPR: a python expression on the last record r of that kind; own = in a scope of its own under aos-eca.slice
is_rec() {
  python3 -c 'import json,re,sys
r = json.loads(sys.argv[1])
own = bool(re.search(r"/aos\.slice/aos-eca\.slice/aos-eca-\d+-\d+\.scope$", r.get("cg", "")))
sys.exit(0 if eval(sys.argv[2]) else 1)' "$(rec "$1")" "$2" 2>/dev/null
}
ask() { local got; got=$(aos req "$P" agent ask -t 60 "$@" </dev/null 2>&1); printf '%s\n' "$got" | grep -q 'stub answer'; }
why_not() { tail -8 "$P/log" 2>/dev/null; tail -5 "$K/k.log" 2>/dev/null; }
turn() {   # turn TAG: one more turn, by a CLI started for it
  : > "$CG"
  ask say-one; ok "$1-answered" $? "$(why_not)"
  waitfor 5 no_slot; has_rec off; ok "$1-new-cli" $? "$(queue; why_not)"
}
notes() { grep -c 'eca-run: .*memory limit' "$P/log" 2>/dev/null; }
no_note() { [ "$(notes)" = 0 ]; ok "$1-no-note" $? "$(grep 'eca-run:' "$P/log")"; }
limited() {   # limited TAG KIND BYTES: a scope of its own with that memory.max and no swap
  is_rec "$2" "own and r['mem'] == '$3' and r['swap'] == '0'"; ok "$1" $? "want $3; $(rec "$2")"
}
stop() { aos req "$R" kernel kill "$1" </dev/null >/dev/null 2>&1; waitfor 20 no_slot; }
hogged() {   # hogged TAG KIND: the eater was killed, the sleeping one beside it lives
  is_rec "$2" "r['rc'] == -9"; ok "$1-eater-killed" $? "$(rec "$2")"
  is_rec "$2" "r['alive']"; ok "$1-sleeper-alive-after-kill" $? "$(rec "$2")"
  local p; p=$(rec "$2" | sed -n 's/.*"sleeper": \([0-9]*\).*/\1/p'); [ -n "$p" ] && alive "$p"; ok "$1-sleeper-alive-after-turn" $? "$(rec "$2")"
  [ -n "$p" ] && alive "$p" && kill "$p" 2>/dev/null      # else the slot stays, an orphan
}

mk_ok "$R" a || die agent-a "$(cat "$W/mk.out")"
A=$P

# e. kill rows judge no caller of take and are not in the queue's first line
nolimits; waitfor 10 no_slot; before=$(head1)
limits "$(kill_row each '"128M"')" "$(kill_row "$A" '"128M"')"
[ "$(head1)" = "$before" ]; ok kill-rows-queue-head $? "before: $before; now: $(head1)"
got=$(timeout 30 aos-eca-run --eca-kernel "$K" --nowait claude -- true 2>&1); ok kill-rows-no-wait $? "$got"
waitfor 10 no_slot; [ "$(head1)" = "$before" ]; ok kill-rows-queue-head-after $? "before: $before; now: $(head1)"

# a. no limits.json: 8G, no swap
nolimits
turn default
limited default-8g off 8589934592
no_note default

# b. each 128M: the eater dies, the CLI goes on
limits "$(kill_row each '"128M"')"
turn each
limited each-128m off 134217728
: > "$CG"
ask "say-two HOG"; ok hog-turn-answered $? "$(why_not)"
limited hog-scope off 134217728
hogged hog hog
ask say-three; ok hog-next-answered $? "$(why_not)"
no_note hog

# b, in the screen
if command -v tmux >/dev/null; then
  s=aos-eca-$(python3 -c 'import hashlib,sys; print(hashlib.sha1(sys.argv[1].encode()).hexdigest()[:10])' "$P")
  ready() { tmux -L "$s" capture-pane -p -S - -t "$s" | grep -q 'stub screen ready'; }
  typed() { tmux -L "$s" send-keys -t "$s" -l -- "$1"; tmux -L "$s" send-keys -t "$s" Enter; }
  stops() { [ "$(grep -c '^STOP ' "$W/log/$N.log")" -ge "$1" ]; }
  : > "$CG"
  got=$(aos req "$P" eca open </dev/null 2>&1)
  waitfor 20 has_rec screen; ok screen-open $? "$got"
  limited screen-128m screen 134217728
  if waitfor 15 ready; then
    typed "say-gorge GORGE"
    waitfor 40 stops 1; ok screen-hog-turn-ends $? "$(tmux -L "$s" capture-pane -p -t "$s" 2>&1)"
    hogged screen-hog gorge
    typed say-after
    waitfor 20 stops 2; ok screen-next-turn $? "$(tmux -L "$s" capture-pane -p -t "$s" 2>&1)"
  else ok screen-ready 1 "$(tmux -L "$s" capture-pane -p -t "$s" 2>&1)"; fi
  aos req "$P" eca close </dev/null >/dev/null 2>&1
  waitfor 20 no_slot; ok screen-slot-back $? "$(queue)"
else echo "NOTE screen case skipped: no tmux (no PASS counted)"; fi

# d. limit set over the wire
limits "$(kill_row each '"128M"')"
got=$(aos req "$K" eca-kernel limit set 1 192M 2>&1); rc=$?
[ "$rc" = 0 ]; ok set-192m-exit-0 $? "rc=$rc $got"
turn set
limited set-next-turn-192m off 201326592
got=$(aos req "$K" eca-kernel limit set 1 lots 2>&1); rc=$?
[ "$rc" = 2 ]; ok set-lots-exit-2 $? "rc=$rc $got"
got=$(aos req "$K" eca-kernel limit ls 2>&1)
printf '%s\n' "$got" | grep '^1' | grep -F '"then": "kill"' | grep -Eq '"max": ("192M"|201326592)'; ok set-ls-row $? "$got"
stop a

# c. a row by name beats each; null = no limit
limits "$(kill_row each '"128M"')" "$(kill_row "$R/kernel/procs/big" '"256M"')" "$(kill_row "$R/kernel/procs/free" null)"
if mk_ok "$R" big; then turn big; limited big-256m off 268435456; no_note big; stop big; fi
if mk_ok "$R" other; then turn other; limited other-128m off 134217728; stop other; fi
if mk_ok "$R" free; then
  turn free
  is_rec off "own and r['mem'] == 'max'"; ok free-max $? "$(rec off)"
  no_note free; stop free
fi

# f. agents under a cap of their own list
printf '{"cpu":1}\n' > "$W/cpu.json"; printf '{"mem":"200M"}\n' > "$W/m200.json"; printf '{"mem":"512M"}\n' > "$W/m512.json"
limits "$(kill_row each '"128M"')"
if mk_ok "$R" cpucap --ns "$W/cpu.json"; then
  turn cpucap
  limited cpucap-128m off 134217728
  is_rec off "r['cpu'].split()[0] == r['cpu'].split()[1]"; ok cpucap-one-cpu $? "$(rec off)"
  no_note cpucap; stop cpucap
fi
limits "$(kill_row each '"256M"')"
if mk_ok "$R" cap200 --ns "$W/m200.json"; then
  turn cap200
  is_rec off "not own and '/aos-eca.slice/' not in r['cg'] and '209715200' in r['caps']"; ok cap200-stays-under-own-cap $? "$(rec off)"
  no_note cap200; stop cap200
fi
limits "$(kill_row each '"128M"')"
if mk_ok "$R" cap512 --ns "$W/m512.json"; then
  turn cap512
  limited cap512-128m off 134217728
  no_note cap512; stop cap512
fi

# h. no eca kernel in the llm line: no table and no slot, the limit all the same (each=128M in K's table is not theirs)
ASK=()
if mk_ok "$R" nok; then
  turn nok
  limited nok-turn-8g off 8589934592
  [ ! -e "$P/eca/slot" ]; ok nok-no-slot-file $? "$(ls "$P/eca")"
  if command -v tmux >/dev/null; then
    : > "$CG"
    got=$(aos req "$P" eca open </dev/null 2>&1)
    waitfor 20 has_rec screen; ok nok-screen-open $? "$got"
    limited nok-screen-8g screen 8589934592
    aos req "$P" eca close </dev/null >/dev/null 2>&1
  fi
  no_note nok; stop nok
fi
if mk_ok "$R" nokcpu --ns "$W/cpu.json"; then
  turn nokcpu
  limited nokcpu-8g off 8589934592
  is_rec off "r['cpu'].split()[0] == r['cpu'].split()[1]"; ok nokcpu-one-cpu $? "$(rec off)"
  stop nokcpu
fi
printf '{"mem":"9G"}\n' > "$W/m9g.json"      # its own mem is the limit then, also a larger one
if mk_ok "$R" nok9g --ns "$W/m9g.json"; then
  turn nok9g
  is_rec off "not own and '9663676416' in r['caps']"; ok nok9g-own-list-holds $? "$(rec off)"
  no_note nok9g; stop nok9g
fi
ASK=(--eca-kernel "$K")

# g. systemd-run fails: the CLI runs anyway, one line in X's log
nolimits
out=$(PATH="$W/fakebin:$PATH" aos-boot "$W/g" 2>&1) || die boot-g "$out"
U=$(realpath "$W/g"); ROOTS+=("$U")
if mk_ok "$U" nosd; then
  turn nosd-first
  turn nosd-second
  [ -s "$W/fake-sd.calls" ]; ok nosd-fake-was-asked $? "$(rec off)"
  is_rec off "not own"; ok nosd-no-scope $? "$(rec off)"
  [ "$(notes)" = 1 ]; ok nosd-one-note $? "$(notes) lines: $(grep 'eca-run:' "$P/log")"
  [ -s "$P/eca/mem-note" ]; ok nosd-mem-note-kept $? "$(ls "$P/eca" 2>&1)"
  aos req "$U" kernel kill nosd </dev/null >/dev/null 2>&1
fi
finish
