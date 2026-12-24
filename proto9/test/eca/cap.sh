#!/usr/bin/env bash
# cap.sh: harness eca-cap: a mem/cpu cap on an eca's proc holds for its CLI too, the turn's and the screen's (aos_cgcap, ecakspawn, ecascreen).
# Boots two roots of its own under <work> with a stub `claude` first on PATH (it records its cgroup; never a real CLI, no model). Needs a systemd user session and tmux.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-cap "$1" "$2"
rm -rf "$W"; mkdir -p "$W/stub" "$W/log" "$W/lock" "$W/seen" "$W/work" "$W/conf"; W=$(realpath "$W")
ok() {   # ok NAME RC [DETAIL]
  if [ "$2" = 0 ]; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "${3-}" | tail -n 12 | cut -c1-400 | sed 's/^/  | /'; fi
}
waitfor() {   # waitfor SECONDS CMD...
  local end=$(($(date +%s) + $1)); shift
  while :; do "$@" >/dev/null 2>&1 && return 0; [ "$(date +%s)" -gt "$end" ] && return 1; sleep 0.2; done
}

# ---- capped() on made-up cgroup trees ----
got=$(python3 - "$H/lib/base" "$W/fake" <<'PY' 2>&1
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
from aos_cgcap import capped
W = sys.argv[2]
SVC = 'user.slice/user-1000.slice/user@1000.service'
APP = SVC + '/app.slice/run-1.scope'
SES = 'user.slice/user-1000.slice/session-3.scope'
n = 0
def case(name, own, files, want, proc=None):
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
    got = capped(proc_file=p, root=root, uid=1000)
    exp = None if want is None else f'{root}/{want}'
    print(f'{name} {"ok" if got == exp else f"got {got!r}, want {exp!r}"}')
M, FREE = {'memory.max': '805306368'}, {'memory.max': 'max', 'cpu.max': 'max 100000'}
case('mem-self', APP, {APP: M}, APP)
case('mem-above', APP + '/x', {APP: M, APP + '/x': FREE}, APP)
case('nearest', APP + '/x', {APP: M, APP + '/x': M}, APP + '/x')
case('cpu-quota', APP, {APP: {'memory.max': 'max', 'cpu.max': '100000 100000'}}, APP)
case('cpu-max-is-none', APP, {APP: FREE}, None)
case('no-files', APP, {}, None)
case('shared-service', APP, {SVC: M}, None)
case('shared-user-slice', APP, {'user.slice/user-1000.slice': M}, None)
eca = SVC + '/aos.slice/aos-eca.slice/aos-eca-1-2.scope'
case('shared-eca-slice', eca, {SVC + '/aos.slice/aos-eca.slice': M, SVC + '/aos.slice': M}, None)
case('own-eca-scope', eca, {eca: M}, eca)
case('session-scope', SES, {SES: M}, SES)
case('session-shared', SES, {'user.slice/user-1000.slice': M}, None)
case('unreadable-proc', APP, {APP: M}, None, proc='')
case('no-unified-line', APP, {APP: M}, None, proc='1:memory:/x\n')
case('folder-not-seen', APP, {APP: M}, 'nowhere/at/all', proc='0::/nowhere/at/all\n')
print('missing-proc', 'ok' if capped(proc_file=W + '/none', root=W) is None else 'not None')
PY
)
for n in mem-self mem-above nearest cpu-quota cpu-max-is-none no-files shared-service shared-user-slice shared-eca-slice own-eca-scope \
         session-scope session-shared unreadable-proc no-unified-line folder-not-seen missing-proc; do
  printf '%s\n' "$got" | grep -qx "$n ok"; ok "capped-$n" $? "$(printf '%s\n' "$got" | grep -E "^$n |Error" || printf '%s\n' "$got")"
done

systemd-run --user --scope --quiet --collect -p MemoryMax=805306368 -- true >/dev/null 2>&1 || { echo "NOTE live part skipped: no systemd user session (no PASS counted)"; finish; exit; }
command -v tmux >/dev/null || { echo "NOTE live part skipped: no tmux (no PASS counted)"; finish; exit; }

# ---- the stub: yield-stub.py with a record of where it sits (and, on the word HOG, a child that eats memory) ----
cp "$HERE/yield-stub.py" "$W/stub/ystub.py"; cp "$HERE/yieldscreen.py" "$W/stub/"
cat > "$W/stub/claude" <<'PY'
#!/usr/bin/env python3
# stub claude of harness eca-cap (never a real CLI): records its cgroup, then behaves as yield-stub.py.
import json, os, subprocess, sys
sys.dont_write_bytecode = True
import ystub
cg = open('/proc/self/cgroup').read().split('::', 1)[1].strip()
caps, d = [], cg
while d not in ('/', ''):
    try:
        caps.append(open(f'/sys/fs/cgroup{d}/memory.max').read().strip())
    except OSError:
        pass
    d = os.path.dirname(d)
def record(**kv):
    with open(f'{ystub.W}/log/{ystub.NAME}.cg', 'a') as fh:
        fh.write(json.dumps(kv) + '\n')
record(kind='off' if '-p' in sys.argv else 'screen', pid=os.getpid(), cg=cg, caps=caps, dbus=os.environ.get('DBUS_SESSION_BUS_ADDRESS'))
take = ystub.take
def hog(m):
    take(m)
    if 'HOG' in m['message']['content'] and ystub.once('hog'):
        code = 'a = []\nfor _ in range(20):\n    a.append(b"x" * (64 << 20))\n'
        record(kind='hog', rc=subprocess.run([sys.executable, '-c', code]).returncode)
ystub.take = hog
sys.exit(ystub.main())
PY
chmod +x "$W/stub/claude"
T=$(mktemp -d /tmp/ecac.XXXXXX)      # short: tmux sockets and the stub screen's socket
echo "$T" > "$W/sockdir"
export PATH="$W/stub:$PATH" TMUX_TMPDIR="$T" CLAUDE_CONFIG_DIR="$W/conf"
unset TMUX
BUS=${DBUS_SESSION_BUS_ADDRESS:-unix:path=/run/user/$(id -u)/bus}
MARK="$BUS;unix:path=/nowhere-eca-cap"      # a value of our own, still leading to the bus: the pane must see exactly this
ROOTS=()
cleanup() {
  local r s
  for r in "${ROOTS[@]}"; do aos-shutdown "$r" >/dev/null 2>&1; done
  for s in "$T"/tmux-*/aos-eca-*; do [ -S "$s" ] && tmux -S "$s" kill-server 2>/dev/null; done
  rm -rf "$T"
}
trap cleanup EXIT
die() { ok "$1" 1 "$2"; finish; exit 1; }
out=$(DBUS_SESSION_BUS_ADDRESS="$MARK" aos-boot "$W/r" 2>&1) || die boot "$out"
R=$(realpath "$W/r"); ROOTS+=("$R")
out=$(aos req "$R" kernel exec --name eca-kernel --log k.log "$H/src/eca-kernel" 2>&1) || die exec-kernel "$out"
K=$R/kernel/procs/eca-kernel
waitfor 15 aos req "$K" eca-kernel queue || die kernel-up "$(aos req "$K" eca-kernel queue 2>&1)"
queue() { aos req "$K" eca-kernel queue 2>&1; }
ledger() { grep -F "\"from\": \"$1\"" "$K/eca-kernel/ledger/$(date -u +%F)" 2>/dev/null; }

mk() {   # mk ROOT NAME KERNEL|'' [kernel exec flags]: an eca on eca-llm claude; sets P CG
  local r=$1 n=$2 k=$3 got; shift 3
  P=$r/kernel/procs/$n CG=$W/log/$n.cg; : > "$CG"
  got=$(aos req "$r" kernel exec --name "$n" --log log --cwd "$W/work" "$@" "$H/src/eca-claude" 2>&1) || { echo "$got"; return 1; }
  waitfor 20 aos req "$P" agent status || { echo "$got"; return 1; }
  aos req "$P" agent llm set '$AOS_HOME/lib/agent/eca/eca-llm' claude ${k:+--eca-kernel "$k"}
}
rec() { grep -F "\"kind\": \"$1\"" "$CG" | tail -1; }
has_rec() { [ -n "$(rec "$1")" ]; }
# where KIND capped|own [BYTES]: capped = a cap of BYTES (768 MiB) at or above it, outside aos-eca.slice and tmux's scopes; own = its own scope under aos-eca.slice
where() {
  python3 -c 'import json,os,re,sys
r = json.loads(sys.argv[1]); cg = r["cg"]
d = cg if not r["caps"] else "/"      # a box with rest hidden has no /sys inside: looked at from here, while the box is there
while d != "/":
    try:
        r["caps"].append(open("/sys/fs/cgroup" + d + "/memory.max").read().strip())
    except OSError:
        pass
    d = os.path.dirname(d)
own = bool(re.search(r"/aos\.slice/aos-eca\.slice/aos-eca-\d+-\d+\.scope$", cg))
want = sys.argv[3]
capped = want in r["caps"] and "/aos-eca.slice/" not in cg and "tmux-spawn" not in cg
sys.exit(0 if (capped if sys.argv[2] == "capped" else own and want not in r["caps"]) else 1)' "$(rec "$1")" "$2" "${3:-805306368}" 2>/dev/null
}
dbus_is() {   # dbus_is KIND VALUE|UNSET
  python3 -c 'import json,sys; v = json.loads(sys.argv[1])["dbus"]; sys.exit(0 if v == (None if sys.argv[2] == "UNSET" else sys.argv[2]) else 1)' "$(rec "$1")" "$2" 2>/dev/null
}
off_dbus() { python3 -c 'import json,sys; v = json.loads(sys.argv[1])["dbus"]; print("UNSET" if v is None else v)' "$(rec off)" 2>/dev/null; }
ask() { local got; got=$(aos req "$P" agent ask -t 60 "$@" </dev/null 2>&1); printf '%s\n' "$got" | grep -q 'stub answer'; }
turn() {   # turn TAG WANT
  ask say-one; ok "$1-turn-answered" $? "$(cat "$P/log" "$P/kernel/log" 2>/dev/null | tail -8)"
  has_rec off && where off "$2" "${3-}"; ok "$1-turn-$2" $? "$(rec off)"
  [ -z "$K" ] || { sleep 2; ! grep -i orphan "$K/k.log" | grep -qF "/procs/$1)" && ! queue | grep -q orphan; ok "$1-turn-no-orphan" $? "$(queue; grep -i orphan "$K/k.log")"; }
}
screen() {   # screen TAG WANT DBUS
  local got; got=$(aos req "$P" eca open </dev/null 2>&1)
  waitfor 20 has_rec screen; ok "$1-screen-open" $? "$got"
  has_rec screen && where screen "$2" "${4-}"; ok "$1-screen-$2" $? "$(rec screen)"
  dbus_is screen "$3"; ok "$1-screen-dbus" $? "want $3; $(rec screen)"
}
closed() { aos req "$P" eca close </dev/null >/dev/null 2>&1; }
no_slot() { queue | head -1 | grep -q '^running 0 '; }
ended() {   # ended TAG NAME: the agent stopped, its slots back
  aos req "$R" kernel kill "$2" </dev/null >/dev/null 2>&1
  waitfor 20 no_slot; ok "$1-slot-back" $? "$(queue)"
}
not_measured() { local l; l=$(ledger "$P"); [ -n "$l" ] && ! printf '%s\n' "$l" | grep -qv '"measured": false'; ok "$1-ledger-unmeasured" $? "$l"; }

printf '{"mem":"768M","cpu":1}\n' > "$W/mem.json"
printf '{"fs":{"rest":"open"},"mem":"768M"}\n' > "$W/open.json"
for c in mem open; do
  mk "$R" "$c" "$K" --ns "$W/$c.json" > "$W/mk.out" 2>&1 || { ok "$c-start" 1 "$(cat "$W/mk.out")"; continue; }
  turn "$c" capped
  got=$(queue); [ -n "$(ledger "$P" | grep '"how": "turn"')" ]; ok "$c-turn-slot-given-back" $? "$got
$(ledger "$P")"
  if [ "$c" = mem ]; then
    ask "say-two HOG"; ok mem-hog-answered $? "$(cat "$P/log" 2>/dev/null | tail -8)"
    rec hog | grep -q '"rc": -9'; ok mem-hog-child-killed $? "$(rec hog)"
    ask say-three; ok mem-next-answered $? "$(cat "$P/log" 2>/dev/null | tail -8)"
  fi
  screen "$c" capped "$(off_dbus)"
  got=$(queue); printf '%s\n' "$got" | grep "procs/$c" | grep -q screen && ! printf '%s\n' "$got" | grep -q orphan; ok "$c-screen-slot-held" $? "$got"
  closed
  ended "$c" "$c"
  not_measured "$c"
done

# rest hidden: as before, the CLI stays in the box's cgroup
printf '{"mem":"768M","fs":{"rest":"hidden","ro":["sys","%s"],"rw":["%s","%s","%s","%s","%s","%s"]},"env":["PATH","LANG","AOS_HOME"]}\n' \
  "$W/stub" "$W/work" "$W/log" "$W/lock" "$W/seen" "$W/conf" "$K" > "$W/hidden.json"
if mk "$R" hidden "$K" --ns "$W/hidden.json" > "$W/mk.out" 2>&1; then
  turn hidden capped
  screen hidden capped "$(off_dbus)"
  closed
  ended hidden hidden
else ok hidden-start 1 "$(cat "$W/mk.out")"; fi

# /sys hidden: the cgroup's folder cannot be seen from inside, which counts as capped (the CLI stays put)
printf '{"mem":"512M","fs":{"rest":"open","hide":["/sys"]}}\n' > "$W/nosys.json"
if mk "$R" nosys "$K" --ns "$W/nosys.json" > "$W/mk.out" 2>&1; then
  turn nosys capped 536870912
  screen nosys capped "$(off_dbus)" 536870912
  closed
  ended nosys nosys
  not_measured nosys
else ok nosys-start 1 "$(cat "$W/mk.out")"; fi

# no cap anywhere: its own scope under aos-eca.slice, measured, as before
if python3 -c 'import sys; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1]); from aos_cgcap import capped; sys.exit(1 if capped() else 0)' "$H/lib/base" 2>/dev/null \
   || [ ! -e "$H/lib/base/aos_cgcap.py" ]; then
  if mk "$R" free "$K" > "$W/mk.out" 2>&1; then
    turn free own
    screen free own "$MARK"
    closed
    ended free free
    l=$(ledger "$P"); printf '%s\n' "$l" | grep -q '"mem_peak": [0-9]' && ! printf '%s\n' "$l" | grep -q '"measured": false'; ok free-measured $? "$l"
  else ok free-start 1 "$(cat "$W/mk.out")"; fi
else echo "NOTE no-cap case skipped: this harness itself runs under a cap (no PASS counted)"; fi

# the whole tree under a cap (the kernel in a capped scope, no --ns, no eca kernel in the llm line): DBUS_SESSION_BUS_ADDRESS unset, then set.
# This is where tmux can ask systemd for a scope of its own for the pane (the agent has its bus or XDG_RUNTIME_DIR).
under() {   # under NAME VALUE|UNSET
  local n=$1 v=$2 got U s
  local e=(env -u DBUS_SESSION_BUS_ADDRESS); [ "$v" = UNSET ] || e=(env "DBUS_SESSION_BUS_ADDRESS=$v")
  e+=("XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}")
  out=$(systemd-run --user --scope --quiet --collect -p MemoryMax=805306368 -- "${e[@]}" aos-boot "$W/$n" 2>&1) || { ok "$n-boot" 1 "$out"; return; }
  U=$(realpath "$W/$n"); ROOTS+=("$U")
  mk "$U" "$n" '' > "$W/mk.out" 2>&1 || { ok "$n-start" 1 "$(cat "$W/mk.out")"; return; }
  turn "$n" capped
  screen "$n" capped "$v"
  s=aos-eca-$(python3 -c 'import hashlib,sys; print(hashlib.sha1(sys.argv[1].encode()).hexdigest()[:10])' "$P")
  got=$(tmux -L "$s" new-window -d -P -F '#{pane_pid}' 'sleep 30' 2>&1); sleep 0.5
  [ "$(cat "/proc/$got/cgroup" 2>/dev/null)" = "0::$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["cg"])' "$(rec screen)")" ]
  ok "$n-later-window-capped" $? "$got $(cat "/proc/$got/cgroup" 2>&1)"
  got=$(tmux -L "$s" show-environment -g DBUS_SESSION_BUS_ADDRESS 2>&1)
  if [ "$v" = UNSET ]; then ! printf '%s\n' "$got" | grep -q '^DBUS_SESSION_BUS_ADDRESS='; else [ "$got" = "DBUS_SESSION_BUS_ADDRESS=$v" ]; fi
  ok "$n-later-window-dbus" $? "$got"
  closed
}
under unset UNSET
under set "$MARK"
finish
