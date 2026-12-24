#!/usr/bin/env bash
# p-srv-self.sh checks that a proc with a role has <top>/kernel/srv/<role> exactly while it runs (`kernel srv`, kernsrv.py).
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init srv-self "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
case "$W" in "$HOME/aos/scratch/"?*) ;; *) echo 'srv-self: work must be below ~/aos/scratch/' >&2; exit 1;; esac
rm -rf "$W"; mkdir -p "$W"
R=$W/r
P=$R/kernel/procs
S=$R/kernel/srv
K1=$P/k1
K2=$P/k2
K3=$P/k3
INNER=$P/host/inner
roots=()      # instances this test starts processes on

on_root() {   # on_root PID DIR
  [[ $1 =~ ^[1-9][0-9]*$ ]] &&
    tr '\0' '\n' 2>/dev/null <"/proc/$1/environ" | grep -Fxq -- "AOS_PROC_SELF=$2"
}

pids_on() {
  local d line state
  for d in /proc/[0-9]*; do
    line=$(cat "$d/stat" 2>/dev/null) || continue
    state=${line##*) }
    [[ -n $state && ${state%% *} != Z ]] || continue
    if on_root "${d##*/}" "$1"; then printf '%s\n' "${d##*/}"; fi
  done
}

cleanup() {
  local root pid
  chmod u+w "$S" 2>/dev/null
  aos-shutdown "$INNER" >/dev/null 2>&1
  aos-shutdown "$R" >/dev/null 2>&1
  pid=$(cat "$W/hidden.pid" 2>/dev/null)      # its environ cannot be read: pids_on below does not find it
  [[ $pid =~ ^[1-9][0-9]*$ ]] && tr '\0' '\n' 2>/dev/null <"/proc/$pid/cmdline" | grep -Fxq -- "$W/hidden" && kill -9 "$pid"
  for root in "${roots[@]}"; do
    for pid in $(pids_on "$root"); do kill -9 "$pid" 2>/dev/null; done
  done
}
trap cleanup EXIT

chk() {   # chk NAME MATCHED GOT (MATCHED is the exit code of the condition)
  if [ "$2" -eq 0 ]; then
    pass=$((pass+1)); echo "PASS $1"
  else
    fail=$((fail+1)); echo "FAIL $1"
    printf '  got: %s\n' "$3" | sed 's/^/  | /'
  fi
}

bad_setup() {
  fail=$((fail+1)); echo "FAIL setup-$1"
  sed 's/^/  | /' "$W/setup"
  cleanup
  trap - EXIT
  finish
  exit 1
}

wait_for() {
  local end=$((SECONDS + 5))
  until "$@"; do
    (( SECONDS < end )) || return 1
    sleep 0.1
  done
}

row_field() {   # row_field K ID [KEY]; with no key, print the whole row
  local rows
  rows=$(timeout 3 aos req "$1" kernel ls -j) || return 1
  python3 -I -c '
import json, sys
proc_id, key = sys.argv[1:]
for line in sys.stdin:
    row = json.loads(line)
    if row["id"] == proc_id and (not key or key in row):
        print(row[key] if key else json.dumps(row))
        break
else:
    sys.exit(1)
' "$2" "${3:-}" <<<"$rows"
}

leads() {   # leads ROLE [FOLDER]: where the link's text leads, "-" when nothing is there, "file" when not a link
  local f=${2:-$S}
  if [[ -L $f/$1 ]]; then
    local text; text=$(readlink -- "$f/$1")
    [[ $text = /* ]] || text=$f/$text
    realpath -m -s -- "$text"
  elif [[ -e $f/$1 ]]; then echo file
  else echo -; fi
}

# is NAME ROLE LEADS K ID SRV STATUS: the disk (where ROLE's link leads, "-": no link) and K's `ls -j` row of ID (srv "-": no key)
is() {
  local name=$1 role=$2 want=$3 k=$4 id=$5 srv=$6 status=$7 got gsrv gst
  got=$(leads "$role")
  gsrv=$(row_field "$k" "$id" srv) || gsrv=-
  gst=$(row_field "$k" "$id" status) || gst=none
  [[ $got = "$want" && $gsrv = "$srv" && $gst = "$status" ]]
  chk "$name" "$?" "link=$got (want $want); srv=$gsrv (want $srv); status=$gst (want $status)"
}

link_is() { [[ $(leads "$1") = "$2" ]]; }
status_is() { [[ $(row_field "$1" "$2" status) = "$3" ]]; }

call() {   # call K ARGS...: sets OUT and RC
  local k=$1; shift
  OUT=$(timeout 10 aos req "$k" kernel "$@" 2>&1); RC=$?
}

must() {   # must LABEL K ARGS...: a kernel call that has to succeed
  local label=$1; shift
  call "$@"
  [[ $RC = 0 ]] || { printf '%s: rc=%s %s\n' "$label" "$RC" "$OUT" >"$W/setup"; bad_setup "$label"; }
}

# refused NAME WORD K ARGS...: exit 1, the text holds WORD, and neither K's registry rows nor the links changed
refused() {
  local name=$1 word=$2 k=$3 before after disk disk2; shift 3
  before=$(aos req "$k" kernel ls -j); disk=$(find "$S" -mindepth 1 -printf '%f>%l\n' 2>/dev/null | sort)
  call "$k" "$@"
  after=$(aos req "$k" kernel ls -j); disk2=$(find "$S" -mindepth 1 -printf '%f>%l\n' 2>/dev/null | sort)
  [[ $RC = 1 && $OUT = *"$word"* && $before = "$after" && $disk = "$disk2" ]]
  chk "$name" "$?" "rc=$RC $OUT; rows before=$before after=$after; links before=$disk after=$disk2"
}

svc() {   # svc K ID [exec flags...]: a running service
  local k=$1 id=$2; shift 2
  roots+=("$k/kernel/procs/$id")
  must "exec-$id" "$k" exec --name "$id" "$@" "$W/svc"
}

pid_of() {   # pid_of K ID: the pid of its running process, checked to be on its root
  local pid
  pid=$(row_field "$1" "$2" pid 2>"$W/setup") && on_root "$pid" "$1/kernel/procs/$2" || bad_setup "pid-$2"
  echo "$pid"
}

kernel_pid() {   # kernel_pid K: the pid in K/kernel/pid, checked to be K's kernel (the top one is known by its argv)
  local pid
  pid=$(cat "$1/kernel/pid" 2>"$W/setup") || return 1
  [[ $pid =~ ^[1-9][0-9]*$ ]] || return 1
  on_root "$pid" "$1" || tr '\0' '\n' 2>/dev/null <"/proc/$pid/cmdline" | grep -Fxq -- "$1" || return 1
  echo "$pid"
}

cut() {   # cut K: kill -9 of the kernel at K
  local pid
  pid=$(kernel_pid "$1") || { echo "no kernel pid of $1" >"$W/setup"; bad_setup cut; }
  kill -9 "$pid" >"$W/setup" 2>&1 || bad_setup cut
}

gone() { local line; line=$(cat "/proc/$1/stat" 2>/dev/null) || return 0; line=${line##*) }; [[ ${line%% *} = Z ]]; }

new_kernel() {   # new_kernel K ID [exec flags...]: a kernel under K
  local k=$1 id=$2; shift 2
  roots+=("$k/kernel/procs/$id")
  must "exec-$id" "$k" exec --name "$id" --log log.txt "$@" "$H/src/kernel"
  wait_for test -S "$k/kernel/procs/$id/kernel/.sock" || bad_setup "$id-socket"
}

boot() {
  aos-boot --log log.txt "$R" >"$W/setup" 2>&1 || bad_setup boot
}

cat >"$W/svc" <<SH
#!/bin/sh
[ -e "$W/nostart" ] && exit 3
exec sleep 900
SH
printf '#!/bin/sh\nexit 3\n' >"$W/quick"
printf '#!/bin/sh\nexec sleep 2\n' >"$W/short"
chmod +x "$W/svc" "$W/quick" "$W/short"

mkdir -p "$R"
boot
roots+=("$R")

# ----- the call, start, end -----
svc "$R" a
is no-role-no-link eca-kernel - "$R" a - running
must srv-a "$R" srv a eca-kernel
is call-running eca-kernel "$P/a" "$R" a eca-kernel running
[[ -z $OUT && $(readlink -- "$S/eca-kernel") = ../procs/a ]]
chk call-silent-relative "$?" "out=$OUT; text=$(readlink -- "$S/eca-kernel")"
must same-again "$R" srv a eca-kernel
is call-same-again eca-kernel "$P/a" "$R" a eca-kernel running
rm "$S/eca-kernel"
must again-after-rm "$R" srv a eca-kernel
is call-puts-back-removed eca-kernel "$P/a" "$R" a eca-kernel running

roots+=("$P/b")
must exec-b "$R" exec --stopped --name b "$W/svc"
must srv-b "$R" srv b api-proxy
is call-stopped api-proxy - "$R" b api-proxy stopped
must start-b "$R" start b
is start api-proxy "$P/b" "$R" b api-proxy running
must kill-b "$R" kill b
is kill api-proxy - "$R" b api-proxy stopped
must start-b "$R" start b
is start-again api-proxy "$P/b" "$R" b api-proxy running
must sleep-b "$R" sleep b
is sleep api-proxy - "$R" b api-proxy sleeping
must wake-b "$R" wake b
is wake api-proxy "$P/b" "$R" b api-proxy running

new_kernel "$R" kc
must srv-kc "$R" srv kc api-local
is call-kernel-proc api-local "$P/kc" "$R" kc api-local running
aos req "$P/kc" ctl stop >"$W/setup" 2>&1 || bad_setup ctl-stop
wait_for status_is "$R" kc stopped
is ctl-stop api-local - "$R" kc api-local stopped
must rm-kc "$R" rm --kill kc

apid=$(pid_of "$R" a)
kill -9 "$apid"
wait_for link_is eca-kernel -
wait_for status_is "$R" a stopped
is kill9-service eca-kernel - "$R" a eca-kernel stopped
must start-a "$R" start a

# ----- change and take away -----
must change "$R" srv a api-local
is change-new api-local "$P/a" "$R" a api-local running
is change-old-gone eca-kernel - "$R" a api-local running
must rm-role "$R" srv --rm a
is rm-role api-local - "$R" a - running
refused rm-without-role 'has no role' "$R" srv --rm a
must own-name "$R" srv a my-proxy.v2
is own-name my-proxy.v2 "$P/a" "$R" a my-proxy.v2 running
long=$(printf 'n%.0s' {1..65})
refused name-with-slash 'kernel srv:' "$R" srv a my/proxy
refused name-leading-dot 'kernel srv:' "$R" srv a .proxy
refused name-too-long 'kernel srv:' "$R" srv a "$long"
must longest-name "$R" srv a "${long:1}"
is longest-name "${long:1}" "$P/a" "$R" a "${long:1}" running
must rm-longest-name "$R" srv --rm a
refused unknown-proc 'no proc' "$R" srv nobody eca-kernel
call "$R" srv a
[[ $RC = 2 && $OUT = *'srv [--under <kernel>] <id> <role>'* && $(leads api-local) = - ]]
chk usage "$?" "rc=$RC $OUT"
mkdir -p "$W/thing"      # something that takes requests, to be added: a bound socket is enough
(cd "$W/thing" && python3 -I -c 'import socket; socket.socket(socket.AF_UNIX).bind(".sock")') >"$W/setup" 2>&1 || bad_setup thing
must add "$R" add "$W/thing"
refused added-proc 'was added' "$R" srv thing eca-kernel
must rm-thing "$R" rm thing

must srv-a "$R" srv a eca-kernel
must kill-b "$R" kill b
refused held-by-stopped "$P/b (stopped)" "$R" srv a api-proxy
[[ $OUT = *"kernel srv --rm b"* && $(leads eca-kernel) = "$P/a" ]]
chk held-says-how "$?" "$OUT; eca-kernel=$(leads eca-kernel)"
roots+=("$P/like" "$P/stg")
must like "$R" exec --stopped --like a --name like
is like-copies-no-role eca-kernel "$P/a" "$R" like - stopped
must stg "$R" exec --stopped --staging --like a --name stg
must srv-stg "$R" srv stg eca-kernel
is staging-may-repeat eca-kernel "$P/a" "$R" stg eca-kernel stopped
must rm-stg "$R" rm --kill stg
must rm-like "$R" rm --kill like

# ----- links made by hand -----
must rm-role-a "$R" srv --rm a
ln -sfn ../procs/a "$S/api-local"
must kill-a "$R" kill a
is no-role-hand-link-stays api-local "$P/a" "$R" a - stopped
must start-a "$R" start a
is no-role-hand-link-after-start api-local "$P/a" "$R" a - running
refused hand-elsewhere-call 'take it away first' "$R" srv b api-local
must srv-a "$R" srv a eca-kernel
refused change-refused-keeps-old 'take it away first' "$R" srv b api-local
rm "$S/api-local"

ln -sfn ../procs/a "$S/api-proxy"      # b holds api-proxy, its link led elsewhere by hand
must start-b "$R" start b
is hand-elsewhere-start api-proxy "$P/a" "$R" b api-proxy running
grep -F 'no link for its role api-proxy' "$R/log.txt" | grep -Fq ' b: '
chk hand-elsewhere-logged "$?" "$(tail -n 8 "$R/log.txt")"
must kill-b "$R" kill b
is hand-elsewhere-kill api-proxy "$P/a" "$R" b api-proxy stopped
rm "$S/api-proxy"

ln -sfn "$P/b" "$S/api-proxy"
must start-b "$R" start b
is hand-same-taken-over api-proxy "$P/b" "$R" b api-proxy running
[[ $(readlink -- "$S/api-proxy") = ../procs/b ]]
chk hand-same-made-relative "$?" "$(readlink -- "$S/api-proxy")"
must kill-b "$R" kill b
is hand-same-removed api-proxy - "$R" b api-proxy stopped

ln -s ../procs/nothing-here "$S/api-proxy"
must start-b "$R" start b
is hand-dangling-replaced api-proxy "$P/b" "$R" b api-proxy running
must kill-b "$R" kill b

must rm-role-b "$R" srv --rm b
ln -s ../procs/b "$S/api-proxy"
must srv-b "$R" srv b api-proxy
is hand-same-stopped api-proxy - "$R" b api-proxy stopped

: >"$S/api-proxy"
must start-b "$R" start b
is not-a-link-start api-proxy file "$R" b api-proxy running
refused same-role-no-link 'has this role already' "$R" srv b api-proxy
must kill-b "$R" kill b
is not-a-link-kill api-proxy file "$R" b api-proxy stopped
must rm-role-b "$R" srv --rm b
refused not-a-link-call 'is not a link' "$R" srv b api-proxy
rm "$S/api-proxy"

# ----- rename, rm --kill, a proc that dies at once -----
must srv-b "$R" srv b api-proxy
must rename "$R" rename b b2
is rename-stopped api-proxy - "$R" b2 api-proxy stopped
roots+=("$P/b2")
must start-b2 "$R" start b2
is rename-start api-proxy "$P/b2" "$R" b2 api-proxy running
must rm-b2 "$R" rm --kill b2
[[ $(leads api-proxy) = - ]] && ! row_field "$R" b2 >/dev/null
chk rm-kill "$?" "link=$(leads api-proxy); row=$(row_field "$R" b2)"

roots+=("$P/q" "$P/s")
must exec-q "$R" exec --stopped --name q "$W/quick"
must srv-q "$R" srv q api-proxy
call "$R" start q
[[ $RC = 1 && $OUT = *'ended at once'* ]]
chk dies-at-once-start "$?" "rc=$RC $OUT"
is dies-at-once api-proxy - "$R" q api-proxy stopped
must rm-q "$R" rm --kill q
must exec-s "$R" exec --stopped --name s "$W/short"
must srv-s "$R" srv s api-proxy
must start-s "$R" start s
is dies-later-up api-proxy "$P/s" "$R" s api-proxy running
wait_for status_is "$R" s stopped
is dies-later-gone api-proxy - "$R" s api-proxy stopped
must rm-s "$R" rm --kill s

# ----- another kernel of the tree -----
new_kernel "$R" k1
svc "$K1" x
must srv-x "$K1" srv x api-proxy
is nested-posts-at-top api-proxy "$K1/kernel/procs/x" "$K1" x api-proxy running
[[ ! -e $K1/kernel/srv ]]
chk nested-has-no-folder "$?" "$(ls -la "$K1/kernel")"
must kill-x "$K1" kill x
refused held-by-other-kernel "$K1/kernel/procs/x (stopped)" "$R" srv a api-proxy
refused held-below-by-own-proc "$K1/kernel/procs/x (stopped)" "$R" srv k1 api-proxy
refused held-above-from-nested "$P/a (running)" "$K1" srv x eca-kernel
must start-x "$K1" start x

# kill -9 of the kernel, the service alive: the link stays (the sweep leaves it), and the kernel takes it back
xpid=$(pid_of "$K1" x)
cut "$K1"
wait_for status_is "$R" k1 stopped
sleep 3
[[ $(leads api-proxy) = "$K1/kernel/procs/x" ]] && on_root "$xpid" "$K1/kernel/procs/x" && status_is "$R" k1 stopped
chk cut-kernel-alive-link-stays "$?" "link=$(leads api-proxy); k1=$(row_field "$R" k1)"
rm "$S/api-proxy"
must start-k1 "$R" start k1
wait_for test -S "$K1/kernel/.sock" || bad_setup k1-back
is cut-kernel-taken-back api-proxy "$K1/kernel/procs/x" "$K1" x api-proxy running
[[ $(row_field "$K1" x pid) = "$xpid" ]]
chk cut-kernel-same-pid "$?" "$(row_field "$K1" x)"

# nested kernel killed, its service killed a while later, nothing restarted: the top sweeps
cut "$K1"
wait_for status_is "$R" k1 stopped
sleep 1
kill -9 "$xpid"
wait_for link_is api-proxy -
[[ $(leads api-proxy) = - && $(leads eca-kernel) = "$P/a" ]] && status_is "$R" k1 stopped && status_is "$R" a running
chk cut-kernel-then-service-swept "$?" "api-proxy=$(leads api-proxy); eca-kernel=$(leads eca-kernel); k1=$(row_field "$R" k1)"
grep -F "srv: removed $S/api-proxy" "$R/log.txt" >/dev/null
chk sweep-logged "$?" "$(tail -n 8 "$R/log.txt")"
must start-k1 "$R" start k1
wait_for test -S "$K1/kernel/.sock" || bad_setup k1-back2
wait_for link_is api-proxy "$K1/kernel/procs/x"
is cut-kernel-wakes-service api-proxy "$K1/kernel/procs/x" "$K1" x api-proxy running

# a service that made itself non-dumpable: its environ cannot be read, which does not say it is gone
if [[ $(id -u) != 0 ]]; then
  cat >"$W/hidden" <<PY
#!/usr/bin/env -S python3 -I
import ctypes, os, time
open("$W/hidden.pid", "w").write(str(os.getpid()))
ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)      # PR_SET_DUMPABLE 0
open("$W/hidden.ready", "w").close()
time.sleep(900)
PY
  chmod +x "$W/hidden"
  new_kernel "$R" k4
  roots+=("$P/k4/kernel/procs/h")
  must exec-h "$P/k4" exec --name h "$W/hidden"
  wait_for test -e "$W/hidden.ready" || bad_setup hidden-ready
  hpid=$(cat "$W/hidden.pid")
  must srv-h "$P/k4" srv h api-local
  cut "$P/k4"
  wait_for status_is "$R" k4 stopped
  sleep 5      # two sweeps
  [[ $(leads api-local) = "$P/k4/kernel/procs/h" ]] && ! gone "$hpid" && ! cat "/proc/$hpid/environ" >/dev/null 2>&1
  chk hidden-env-link-stays "$?" "link=$(leads api-local); pid=$hpid; $(tail -n 4 "$R/log.txt")"
  kill -9 "$hpid"
  wait_for link_is api-local -
  chk hidden-env-dead-swept "$?" "link=$(leads api-local)"
  rm "$W/hidden.pid"
  must rm-k4 "$R" rm --kill k4
fi

# the nested one left stopped, the top cut too, then the service dies: the dead link stays until the top is back
xpid=$(pid_of "$K1" x)
cut "$K1"
wait_for status_is "$R" k1 stopped
tpid=$(kernel_pid "$R") || bad_setup top-pid
apid=$(pid_of "$R" a)
kill -9 "$tpid"
wait_for gone "$tpid"
kill -9 "$xpid"
wait_for gone "$xpid"
sleep 3
[[ $(leads api-proxy) = "$K1/kernel/procs/x" ]]
chk no-top-link-left "$?" "link=$(leads api-proxy)"
# and the top's own service is dead too, and cannot start again: its link goes when its kernel is up
kill -9 "$apid"
wait_for gone "$apid"
: >"$W/nostart"
[[ $(leads eca-kernel) = "$P/a" ]]
chk own-link-left "$?" "link=$(leads eca-kernel)"
boot
wait_for link_is api-proxy -
is top-back-nested-stopped api-proxy - "$R" k1 - stopped
wait_for link_is eca-kernel -
is top-back-own-service-dead eca-kernel - "$R" a eca-kernel stopped
rm "$W/nostart"
must start-a "$R" start a
must start-k1 "$R" start k1
wait_for test -S "$K1/kernel/.sock" || bad_setup k1-back3
wait_for link_is api-proxy "$K1/kernel/procs/x"
is nested-back api-proxy "$K1/kernel/procs/x" "$K1" x api-proxy running

# ----- an orderly stop and start of the whole tree -----
aos-shutdown "$R" >"$W/setup" 2>&1 || bad_setup shutdown
[[ $(leads eca-kernel) = - && $(leads api-proxy) = - ]]
chk tree-down-no-links "$?" "eca-kernel=$(leads eca-kernel); api-proxy=$(leads api-proxy)"
boot
wait_for link_is eca-kernel "$P/a"
wait_for link_is api-proxy "$K1/kernel/procs/x"
is tree-up-own eca-kernel "$P/a" "$R" a eca-kernel running
is tree-up-nested api-proxy "$K1/kernel/procs/x" "$K1" x api-proxy running
must rm-role-x "$K1" srv --rm x
is nested-rm-role api-proxy - "$K1" x - running

# ----- a bad $AOS_SRV: refused by the call; a proc that has a role starts and ends as ever -----
new_kernel "$R" k2 --env AOS_SRV=/nowhere
svc "$K2" y
refused bad-srv-call 'AOS_SRV is' "$K2" srv y api-proxy
must kill-k2 "$R" kill k2
python3 -I -c '
import json, sys
with open(sys.argv[1], "r+") as f:
    d = json.load(f); d["y"]["srv"] = "api-proxy"; f.seek(0); json.dump(d, f); f.truncate()
' "$K2/kernel/registry.json" >"$W/setup" 2>&1 || bad_setup edit-k2
must start-k2 "$R" start k2
wait_for test -S "$K2/kernel/.sock" || bad_setup k2-back
wait_for status_is "$K2" y running
is bad-srv-start api-proxy - "$K2" y api-proxy running
grep -Fq 'AOS_SRV is' "$K2/log.txt"
chk bad-srv-logged "$?" "$(tail -n 8 "$K2/log.txt")"
must kill-y "$K2" kill y
is bad-srv-end api-proxy - "$K2" y api-proxy stopped
must rm-k2 "$R" kill k2
must rm-k2 "$R" rm --kill k2

# ----- another holds the lock for longer than a kernel waits: the kill answers, the link goes once the lock is free -----
flock "$R/kernel" sleep 10 &
sleep 0.3
must kill-a "$R" kill a
is lock-busy-end eca-kernel "$P/a" "$R" a eca-kernel stopped
refused lock-busy-rename 'cannot be taken away' "$R" rename a a9
refused lock-busy-rm 'was not deleted' "$R" rm --kill a
wait $!
wait_for link_is eca-kernel -
is lock-free-end eca-kernel - "$R" a eca-kernel stopped
must start-a "$R" start a
is lock-free-start eca-kernel "$P/a" "$R" a eca-kernel running

# ----- an agent that carries the kernel: its procs' links end with the domain and come back with it -----
AG=$P/ag; roots+=("$AG" "$AG/kernel/procs/w")
must exec-ag "$R" exec --name ag --log log.txt "$H/src/fsm-text"
wait_for test -S "$AG/agent/.sock" || bad_setup ag-socket
aos req "$AG" ext add kernel >"$W/setup" 2>&1 || bad_setup ag-add
svc "$AG" w
must srv-w "$AG" srv w api-proxy
is agent-kernel-posts api-proxy "$AG/kernel/procs/w" "$AG" w api-proxy running
aos req "$AG" ext rm kernel >"$W/setup" 2>&1 || bad_setup ag-rm
[[ $(leads api-proxy) = - ]]
chk agent-kernel-off "$?" "$(leads api-proxy)"
aos req "$AG" ext add kernel >"$W/setup" 2>&1 || bad_setup ag-add2
wait_for link_is api-proxy "$AG/kernel/procs/w"
is agent-kernel-on-again api-proxy "$AG/kernel/procs/w" "$AG" w api-proxy running
must rm-ag "$R" rm --kill ag

# ----- a folder that cannot be written -----
if [[ $(id -u) != 0 ]]; then
  roots+=("$P/u")
  must exec-u "$R" exec --stopped --name u "$W/svc"
  must srv-u "$R" srv u api-proxy
  chmod a-w "$S"
  must start-u "$R" start u
  is unwritable-start api-proxy - "$R" u api-proxy running
  refused unwritable-call 'cannot be written' "$R" srv k1 api-local
  must kill-a "$R" kill a
  is unwritable-end eca-kernel "$P/a" "$R" a eca-kernel stopped
  grep -Fq 'a: the link of its role eca-kernel could not be changed' "$R/log.txt"
  chk unwritable-logged "$?" "$(tail -n 8 "$R/log.txt")"
  chmod u+w "$S"      # nothing is restarted: the kernel tries again by itself
  wait_for link_is eca-kernel -
  wait_for link_is api-proxy "$P/u"
  is unwritable-end-repaired eca-kernel - "$R" a eca-kernel stopped
  is unwritable-start-repaired api-proxy "$P/u" "$R" u api-proxy running
  must start-a "$R" start a
  must rm-u "$R" rm --kill u
fi

# ----- registry off -----
roots+=("$K3")
must exec-k3 "$R" exec --stopped --name k3 --log log.txt "$H/src/kernel"
mkdir -p "$K3/kernel" && printf '{"registry": "off"}\n' >"$K3/kernel/conf.json"
must start-k3 "$R" start k3
wait_for test -S "$K3/kernel/.sock" || bad_setup k3-socket
svc "$K3" z
refused registry-off 'registry of this kernel is off' "$K3" srv z api-proxy
is registry-off-state api-proxy - "$K3" z - running
must kill-k3 "$R" kill k3
must rm-k3 "$R" rm --kill k3

# ----- a root inside an instance is its own top -----
roots+=("$P/host" "$INNER" "$INNER/kernel/procs/i")
must exec-host "$R" exec --name host "$W/svc"
mkdir -p "$INNER"
aos-boot --log log.txt "$INNER" >"$W/setup" 2>&1 || bad_setup boot-inner
must exec-i "$INNER" exec --name i "$W/svc"
must srv-i "$INNER" srv i api-proxy
[[ $(leads api-proxy "$INNER/kernel/srv") = "$INNER/kernel/procs/i" && $(leads api-proxy) = - && $(row_field "$INNER" i srv) = api-proxy ]]
chk inside-instance-own-top "$?" "inner=$(leads api-proxy "$INNER/kernel/srv"); top=$(leads api-proxy); row=$(row_field "$INNER" i)"
aos-shutdown "$INNER" >"$W/setup" 2>&1 || bad_setup shutdown-inner

cleanup
trap - EXIT
finish
