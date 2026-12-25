#!/usr/bin/env bash
# total.sh: harness eca-total: the limit on the memory all ecas of one eca kernel use together (aos-spec/agent/eca/kernel/impl/total; ecaktotal).
# Units on made-up cgroup folders; then a root of its own under <work> with eca kernels and CLIs that only eat memory (never a real CLI).
# Limits of 96 to 250 MB on real systemd slices and scopes; each eater ends by itself at 192 MB. The live part needs a systemd user session.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-total "$1" "$2"
rm -rf "$W"; mkdir -p "$W/unit" "$W/fakebin"; W=$(realpath "$W")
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
import json, os, sys, time, types
sys.dont_write_bytecode = True
H, W = sys.argv[1:]
sys.path.insert(0, H + '/lib/base')
import aos_path  # noqa: F401
import ecakmemkill as K
from ecaklimit import row_why, total
from ecakmem import mem_limit
def check(name, ok, got=''):
    print(name, 'ok' if ok else f'got {got!r}')
def row(who='all', mx='40G', then='kill', **more):
    return dict(cost='mem', who=who, per='now', max=mx, then=then, **more)
for n, mx in (('text', '40G'), ('bytes', 1000000), ('null', None)):
    check(f'unit-row-all-{n}', row_why(row(mx=mx)) == '', row_why(row(mx=mx)))
for k, v in (('cli', 'claude'), ('how', 'turn')):
    check(f'unit-row-all-{k}-refused', 'takes no "cli" and no "how"' in row_why(row(**{k: v})), row_why(row(**{k: v})))
got = total([row(mx=None), row(mx='1G'), row(mx='256M'), row('each', '1M'), row('/a', '2M')])
check('unit-total-smallest', got == (256 << 20, '256M'), got)
got = [total([row(mx=None)]), total([]), total([row('each', '1M'), row('/a', '2M')]), total([row(mx='1M', then='wait')])]
check('unit-total-not-set', got == [(None, None)] * 4, got)
os.makedirs(W + '/K/eca-kernel')
with open(W + '/K/eca-kernel/limits.json', 'w') as fh:
    json.dump([row(mx='100M')], fh)
got = mem_limit(W + '/K', 'claude', 'turn', '/a')
check('unit-total-row-is-no-limit-of-one-cli', got == (8 << 30, '8G'), got)

def put(path, text):
    with open(path, 'w') as fh:
        fh.write(text)
def events(cg, oom, kill):
    put(cg + '/memory.events', f'low 0\nhigh 0\nmax 9\noom {oom}\noom_kill {kill}\noom_group_kill 0\n')
def local(cg, oom):
    put(cg + '/memory.events.local', f'low 0\nhigh 0\nmax 9\noom {oom}\noom_kill 0\noom_group_kill 0\n')
n = 0
def made(limit):
    """A made-up slice with one scope and an agent folder, and the Watch of it."""
    global n
    n += 1
    s, x = f'{W}/{n}/slice', f'{W}/{n}/x'
    os.makedirs(s + '/scope')
    os.makedirs(x)
    put(x + '/log', '')
    events(s, 0, 0)
    events(s + '/scope', 0, 0)
    local(s, 0)
    return s, x, K.Watch(s + '/scope', x, '96M', '/K', False, limit)
def kills(x):
    try:
        with open(x + '/eca/mem-kills') as fh:
            return json.load(fh)['kills']
    except OSError:
        return []
def log(x):
    with open(x + '/log') as fh:
        return fh.read()
def step(w, s, oom, kill, slice_oom=None):
    if slice_oom is not None:
        local(s, slice_oom)
    events(s, oom, kill)
    events(s + '/scope', oom, kill)
    w.look()

s, x, w = made(lambda: ('40G', '/K'))
step(w, s, 1, 1)
check('unit-watch-own-limit', [k[1:] for k in kills(x)] == [[1]] and not w.by_total, kills(x))
step(w, s, 1, 2, slice_oom=1)
check('unit-watch-of-total', [k[1:] for k in kills(x)] == [[1], [1, '40G']] and w.by_total == '40G', (kills(x), w.by_total))
check('unit-watch-of-total-logged', 'all ecas together reached their limit of 40G' in log(x), log(x))
w.hit_at = time.time() - K.JUST - 5
step(w, s, 1, 3)
check('unit-watch-slice-hit-long-ago-not-counted', sum(k[1] for k in kills(x)) == 2, kills(x))
s, x, w = made(None)
step(w, s, 0, 1, slice_oom=1)
check('unit-watch-no-total-slice-hit-ignored', kills(x) == [], kills(x))
step(w, s, 1, 2)
check('unit-watch-no-total-own-counted', [k[1:] for k in kills(x)] == [[1]], kills(x))

def told(*records):
    global n
    n += 1
    x = f'{W}/{n}/x'
    os.makedirs(x)
    put(x + '/log', '')
    for r in records:
        K.record(x, r[0], '96M', '/K', *r[1:])
    return K.tell(x) or ''
t = told((2, '40G', '/K'))
check('unit-told-only-total', all(w in t for w in ('killed 2 times', '40G', '"who": "all"', '/K/eca-kernel/limits.json', 'not your own limit'))
      and '<size>' not in t, t)
t = told((1,), (1, '40G', '/K'))
check('unit-told-mixed', 'killed 2 times' in t and '<size>' in t and t.endswith(' 1 of these kills were not for your own limit: all ecas together had '
      'reached theirs of 40G.'), t)
K.time, real = types.SimpleNamespace(time=lambda: next(at), strftime=time.strftime, localtime=time.localtime), K.time
at = iter((1000.0006, 1000.0007, 1000.0008))      # kept rounded, the first is later than the second
check('unit-kills-of-one-millisecond-all-kept', 'killed 2 times' in told((1,), (1, '40G', '/K')))
K.time = real
t = told((2,))
check('unit-told-only-own', 'killed 2 times' in t and '<size>' in t and 'all ecas' not in t, t)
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

cat > "$W/eat.py" <<'PY'
# eat.py <mark> <n> <seconds>: takes n (at most 12) times 16 MB, writes its cgroup into <mark>, waits for <mark>.go or <seconds>, ends.
import os, resource, sys, time
resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))
mark, n, secs = sys.argv[1], min(int(sys.argv[2]), 12), min(float(sys.argv[3]), 40)
a = []
for _ in range(n):
    a.append(b'x' * (16 << 20))
    time.sleep(0.05)
with open('/proc/self/cgroup') as fh:
    cg = fh.read().split('::', 1)[1].strip()
with open(mark + '.tmp', 'w') as fh:
    fh.write('/sys/fs/cgroup' + cg + '\n')
os.rename(mark + '.tmp', mark)
end = time.time() + secs
while time.time() < end and not os.path.exists(mark + '.go'):
    time.sleep(0.1)
PY
SLICES=()
cleanup() {
  local s d
  touch "$W"/mark.*.go 2>/dev/null
  timeout 60 aos-shutdown "$W/r" >/dev/null 2>&1
  for s in "${SLICES[@]}"; do
    d=$ECA/$s
    if [ -d "$d" ]; then
      waitfor 10 grep -q '^populated 0' "$d/cgroup.events" || continue
      timeout 10 systemctl --user set-property --runtime "$s" MemoryMax=infinity MemorySwapMax=infinity >/dev/null 2>&1
      timeout 10 systemctl --user stop "$s" >/dev/null 2>&1
    fi
    rm -rf "/run/user/$(id -u)/systemd/user.control/$s.d"
  done
}
trap cleanup EXIT
die() { ok "$1" 1 "$2"; finish; exit 1; }
out=$(timeout 60 aos-boot "$W/r" 2>&1) || die boot "$out"
R=$(realpath "$W/r")
kern() {   # kern NAME [kernel exec flags]: an eca kernel; prints its endpoint
  local name=$1; shift
  timeout 30 aos req "$R" kernel exec --name "$name" --log k.log "$@" "$H/src/eca-kernel" >/dev/null || return 1
  waitfor 15 aos req "$R/kernel/procs/$name" eca-kernel queue || return 1
  echo "$R/kernel/procs/$name"
}
K=$(kern eca-kernel) || die kernel-up "$(cat "$R/kernel/procs/eca-kernel/k.log" 2>&1)"
slice_dir() { python3 -c 'import sys; sys.dont_write_bytecode = True; sys.path[:0] = [sys.argv[1] + "/lib/base"]
import aos_path, ecaktotal; print(ecaktotal.folder(sys.argv[2]))' "$H" "$1"; }
D=$(slice_dir "$K") || die slice-name "$D"
ECA=$(dirname "$D"); SLICE=$(basename "$D"); SLICES+=("$SLICE")

PRE=()      # words in front of aos-eca-run
go() {   # go NAME KERNEL|- N SECONDS: a "claude" that eats, in the background; its agent is the plain folder $W/NAME
  local name=$1 k=$2; shift 2
  mkdir -p "$W/$name"; : >> "$W/$name/log"; rm -f "$W/mark.$name" "$W/mark.$name.go"
  local a=(); [ "$k" = - ] || a=(--eca-kernel "$k")
  AOS_AGENT_SELF=$W/$name "${PRE[@]}" timeout 60 aos-eca-run "${a[@]}" claude -- python3 "$W/eat.py" "$W/mark.$name" "$@" >"$W/$name.out" 2>"$W/$name.err" &
  eval "PID_$name=\$!"
}
ate() { waitfor 20 test -e "$W/mark.$1"; }
cg() { cat "$W/mark.$1" 2>/dev/null; }
parent() { basename "$(dirname "$(cg "$1")")"; }
end() { touch "$W/mark.$1.go"; eval "wait \$PID_$1"; }      # -> its exit code
q() { timeout 20 aos req "${1:-$K}" eca-kernel queue 2>&1; }
head1() { q "${1:-$K}" | head -1; }
max() { cat "$D/memory.max" 2>/dev/null; }
maxis() { [ "$(max)" = "$1" ]; }
limits() { echo "$1" > "${2:-$K}/eca-kernel/limits.json"; }
all() { echo "[{\"cost\":\"mem\",\"who\":\"all\",\"per\":\"now\",\"max\":$1,\"then\":\"kill\"}]"; }
lset() { timeout 30 aos req "$K" eca-kernel limit set "$1" "$2" 2>&1; }
why() { q; echo "D max=$(max)"; tail -5 "$K/k.log"; cat "$W"/*.err 2>/dev/null; }

# off
go a "$K" 1 30; ate a
! head1 | grep -q 'all ecas'; ok off-queue-head-silent $? "$(why)"
[ "$(parent a)" = aos-eca.slice ]; ok off-scope-directly-under-aos-eca $? "$(cg a) $(why)"
[ ! -e "$D" ]; ok off-no-slice $? "$(ls "$D" 2>&1)"

# on by writing the file: a new CLI is inside, the one from before is outside
limits "$(all '"250M"')"
go b "$K" 1 30; ate b
[ "$(dirname "$(cg b)")" = "$D" ]; ok on-scope-in-own-slice $? "$(cg b) $D"
[ "$(max)" = $((250 << 20)) ] && [ "$(cat "$D/memory.swap.max")" = 0 ]; ok on-slice-has-limit-no-swap $? "$(why)"
head1 | grep -q "all ecas mem [0-9]*/$((250 << 20))"; ok on-queue-head $? "$(head1)"
[ "$(cat "$ECA/memory.max")" = max ]; ok on-shared-slice-has-no-limit $? "$(cat "$ECA/memory.max")"
head1 | grep -q ', 1 outside'; ok on-earlier-cli-counted-outside $? "$(head1)"
end a; ok on-earlier-cli-ends-normally $? "$(why)"
waitfor 10 sh -c '! aos req "$1" eca-kernel queue | head -1 | grep -q outside' sh "$K"; ok on-outside-gone $? "$(head1)"

# an eca without this kernel, and another kernel without a row
go c - 1 30; ate c
[ "$(parent c)" = aos-eca.slice ]; ok other-no-kernel-directly-under-aos-eca $? "$(cg c)"
K2=$(kern k2) || die k2-up "$(cat "$R/kernel/procs/k2/k.log" 2>&1)"
SLICES+=("$(basename "$(slice_dir "$K2")")")
go d "$K2" 1 30; ate d
[ "$(parent d)" = aos-eca.slice ] && ! head1 "$K2" | grep -q 'all ecas'; ok other-kernel-untouched $? "$(cg d) $(head1 "$K2")"
for n in b c d; do end $n; ok "end-$n" $? "$(why)"; done

# two CLIs within their own limit pass it together: the bigger is killed
limits "$(all '"200M"')"
go big "$K" 10 30; ate big
go small "$K" 6 30
wait "$PID_big"; rc=$?
[ "$rc" = 137 ]; ok together-bigger-killed $? "rc=$rc $(why)"
grep -q "^eca-run: killed for memory: all ecas together reached their limit of 200M (not claude's own limit); claude was the biggest program$" "$W/big.err"
ok together-says-the-total $? "$(cat "$W/big.err")"
grep -q 'all ecas together reached their limit of 200M' "$W/big/log"; ok together-logged-for-the-killed $? "$(cat "$W/big/log")"
ate small; end small; ok together-smaller-lives $? "$(why)"
! grep -q 'killed for memory' "$W/small/log" "$W/small.err"; ok together-smaller-log-silent $? "$(cat "$W/small/log" "$W/small.err")"

# under a cap already: one of the agent's own list goes along into the slice; another keeps its CLI, which is then outside, said once
PRE=(systemd-run --user --scope -q --collect -p MemoryMax=300M -p MemorySwapMax=0 -p OOMPolicy=continue --)
mkdir -p "$W/m/ns"; echo '{"mem":"300M"}' > "$W/m/ns/list.json"
go m "$K" 1 30; ate m
[ "$(dirname "$(cg m)")" = "$D" ] && [ "$(cat "$(cg m)/memory.max")" = $((300 << 20)) ]; ok cap-of-own-list-goes-along $? "$(cg m)"
go n "$K" 1 30; ate n
[ "$(dirname "$(cg n)")" != "$D" ] && head1 | grep -q ', 1 outside'; ok cap-around-more-stays-outside $? "$(cg n) $(head1)"
end m; end n; go n "$K" 1 1; wait "$PID_n"; PRE=()
[ "$(grep -c 'outside the memory limit of 200M for all ecas together: it stays under a cap' "$W/n/log")" = 1 ]; ok cap-said-once $? "$(cat "$W/n/log")"

# the own limit, smaller than the total, is still the one named
limits '[{"cost":"mem","who":"all","per":"now","max":"250M","then":"kill"},{"cost":"mem","who":"each","per":"now","max":"96M","then":"kill"}]'
go own "$K" 12 5; wait "$PID_own"; rc=$?
[ "$rc" = 137 ] && grep -q 'killed for memory: the limit is 96M for claude' "$W/own.err" && ! grep -q 'all ecas' "$W/own.err" "$W/own/log"
ok own-limit-still-named $? "rc=$rc $(cat "$W/own.err" "$W/own/log")"

# limit set
limits "$(all '"200M"')"
go e "$K" 8 30; ate e
out=$(lset 1 250M); [ "$(max)" = $((250 << 20)) ]; ok set-bigger-at-once $? "$out $(why)"
out=$(lset 1 96M); wait "$PID_e"; rc=$?
[ "$rc" = 137 ] && maxis $((96 << 20)); ok set-below-use-kills-at-once $? "rc=$rc $out $(why)"
grep -q 'killed for memory: all ecas together reached their limit of 96M' "$W/e.err"; ok set-below-use-says-the-total $? "$(cat "$W/e.err")"
out=$(lset 1 200M); go f "$K" 1 30; ate f
out=$(lset 1 null); maxis max; ok set-null-at-once $? "$out $(why)"
! head1 | grep -q 'all ecas'; ok set-null-queue-head-silent $? "$(head1)"
go g "$K" 1 30; ate g
[ "$(parent g)" = aos-eca.slice ]; ok set-null-next-cli-directly-under-aos-eca $? "$(cg g)"
end f; end g

# the file changed by hand while a CLI runs, no take after it
limits "$(all '"200M"')"
go h "$K" 1 40; ate h
limits "$(all '"160M"')"
waitfor 12 maxis $((160 << 20)); ok hand-change-in-force-within-12-s $? "$(why)"
end h; ok hand-change-cli-lives $? "$(why)"

# stopped with nothing running; killed and started again while a CLI runs
maxis $((160 << 20)) && timeout 30 aos req "$R" kernel sleep eca-kernel >"$W/sleep.out" 2>&1
waitfor 10 maxis max; ok stop-nothing-running-limit-off $? "max=$(max) $(cat "$W/sleep.out")"
timeout 30 aos req "$R" kernel wake eca-kernel >"$W/wake.out" 2>&1
waitfor 15 aos req "$K" eca-kernel queue; waitfor 15 maxis $((160 << 20)); ok start-again-limit-on $? "$(cat "$W/wake.out") $(why)"
go i "$K" 1 40; ate i
pid=$(timeout 20 aos req "$R" kernel ls -j 2>/dev/null | python3 -c 'import json,sys      # one JSON object a line
print(next((d["pid"] for d in map(json.loads, sys.stdin) if d.get("id") == "eca-kernel" and d.get("pid")), ""))')
if [ -n "$pid" ] && { tr '\0' '\n' < "/proc/$pid/environ"; tr '\0' '\n' < "/proc/$pid/cmdline"; } 2>/dev/null | grep -qF "$W"; then
  kill -9 "$pid"; waitfor 10 sh -c '! kill -0 "$1" 2>/dev/null' sh "$pid"
  maxis $((160 << 20)); ok killed-kernel-limit-stays $? "max=$(max)"
  limits "$(all '"224M"')"
  timeout 30 aos req "$R" kernel wake eca-kernel >"$W/wake.out" 2>&1 || timeout 30 aos req "$R" kernel start eca-kernel >>"$W/wake.out" 2>&1
  waitfor 15 maxis $((224 << 20)); ok killed-kernel-started-again-agrees-with-file $? "$(cat "$W/wake.out") $(why)"
else ok killed-kernel-pid-found 1 "$(aos req "$R" kernel ls -j 2>&1)"; fi
end i; ok killed-kernel-cli-lives $? "$(why)"

# systemd will not do it: the CLI runs, with its own limit
printf '#!/bin/sh\necho "no, says the fake" >&2\nexit 1\n' > "$W/fakebin/systemctl"; chmod +x "$W/fakebin/systemctl"
K3=$(kern k3 --env "PATH=$W/fakebin:$PATH") || die k3-up "$(cat "$R/kernel/procs/k3/k.log" 2>&1)"
SLICES+=("$(basename "$(slice_dir "$K3")")")
limits '[{"cost":"mem","who":"all","per":"now","max":"200M","then":"kill"},{"cost":"mem","who":"each","per":"now","max":"150M","then":"kill"}]' "$K3"
go j "$K3" 1 30; ate j
[ "$(parent j)" = aos-eca.slice ] && [ "$(cat "$(cg j)/memory.max")" = $((150 << 20)) ]; ok refused-cli-runs-with-own-limit $? "$(cg j) $(cat "$W/j.err")"
head1 "$K3" | grep -q 'all ecas mem .*not in force'; ok refused-queue-head $? "$(head1 "$K3")"
end j; ok refused-cli-ends-normally $? "$(cat "$W/j.err")"
go l "$K3" 1 30; ate l; end l
[ "$(grep -c 'is not in force' "$K3/k.log")" = 1 ]; ok refused-logged-once $? "$(cat "$K3/k.log")"
finish
