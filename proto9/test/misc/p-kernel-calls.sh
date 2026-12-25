#!/usr/bin/env bash
# p-kernel-calls.sh checks kernel calls at the edges: sleep during a kill.
# One root at <work>/r.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init kernel-calls "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
rm -rf "$W"; mkdir -p "$W/t"
R=$W/r; PD=$R/kernel/procs; TAB=$(printf '\t'); NL=$'\n'
STRAY=()      # pids of the processes this part leaves behind on purpose
mine() { tr '\0' '\n' 2>/dev/null <"/proc/$1/environ" | grep -qF -- "$W"; }
endpid() { if [ -n "$1" ] && mine "$1"; then kill "$1" 2>/dev/null; fi; return 0; }
cleanup() {
  local p f
  for f in "$PD"/*/child; do [ -f "$f" ] && endpid "$(cat "$f")"; done
  for p in "${STRAY[@]}"; do endpid "$p"; done
  chmod u+w "$R/kernel" "$PD" 2>/dev/null
  timeout 60 aos-shutdown "$R" >/dev/null 2>&1
}
trap cleanup EXIT
eq() { if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  want %s\n  got  %s\n' "$2" "$3" | sed 's/^/  | /'; fi; }
die() { fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$2" | sed 's/^/  | /'; finish; exit 1; }
upto() { local end=$((SECONDS+$1)); shift; while ! "$@" >/dev/null 2>&1; do [ "$SECONDS" -lt "$end" ] || return 1; sleep 0.1; done; }
k() { timeout 30 aos req "$R" kernel "$@"; }
call() { OUT=$(k "$@" 2>&1); RC=$?; }
has() { case $OUT in *"$1"*) echo yes;; *) echo "[$OUT]";; esac; }
row() {   # row ID KEY: a value of the proc's row in ls -j ("-": no such key, nothing: no such proc)
  k ls -j | python3 -I -c 'import json, sys
for l in sys.stdin:
    d = json.loads(l)
    if d["id"] == sys.argv[1]:
        v = d.get(sys.argv[2], "-"); print(v if isinstance(v, str) else json.dumps(v))' "$1" "$2"; }
prog() { printf '#!/bin/bash\n%s\n' "$2" >"$1"; chmod +x "$1"; }
prog "$W/t/nap" 'exec sleep 600'
# stays on TERM; says in P/termed that it got one, so a kill is known to be going on
prog "$W/t/slow" 'trap ": >\"$AOS_PROC_SELF/termed\"" TERM; : >"$AOS_PROC_SELF/ready"; while :; do sleep 0.1; done'
prog "$W/t/detach" 'setsid sleep 602 & echo $! >"$AOS_PROC_SELF/child"; wait'
prog "$W/t/under" 'mkdir -p "$AOS_PROC_SELF/kernel/procs/z"; AOS_PROC_SELF=$AOS_PROC_SELF/kernel/procs/z setsid sleep 603 & echo $! >"$AOS_PROC_SELF/child"; wait'

out=$(timeout 60 aos-boot "$R" 2>&1) || die boot "$out"

# ----- sleep during a kill: the kill stands -----
for n in s rmk; do
  call exec --name "$n" --grace-wait 3 "$W/t/slow"; [ "$RC" = 0 ] || die "exec-$n" "$OUT"
  upto 10 test -f "$PD/$n/ready" || die "ready-$n" "$(k ls -j)"
done
k kill s >"$W/kill.out" 2>&1 & kp=$!
upto 10 test -f "$PD/s/termed" || die termed-s "$(k ls -j)"
call sleep s
wait "$kp"; killed=$?
eq sleep-during-kill-fails '1 yes' "$RC $(has 's was not put to sleep: a kill that was already going on stopped it')"
eq sleep-during-kill-stays-stopped '0 stopped kill' "$killed $(row s status) $(row s by)"
k rm --kill rmk >"$W/rm.out" 2>&1 & kp=$!
upto 10 test -f "$PD/rmk/termed" || die termed-rmk "$(k ls -j)"
call sleep rmk
wait "$kp"; killed=$?
eq sleep-during-rm-kill-fails '1 yes' "$RC $(has 'a kill that was already going on')"
eq sleep-during-rm-kill-removes '0 none' "$killed $([ -e "$PD/rmk" ] && echo folder || echo none)"
out=$(timeout 60 aos-shutdown "$R" 2>&1) || die down "$out"
out=$(timeout 60 aos-boot "$R" 2>&1) || die boot-again "$out"
sleep 1
eq killed-not-woken-after-boot 'stopped -' "$(row s status) $(row s pid)"
finish
