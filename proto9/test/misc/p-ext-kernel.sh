#!/usr/bin/env bash
# p-ext-kernel.sh checks `X ext add|rm kernel` on an agent: an add or rm waits for the one under way, and a start planned by --end-behavior is off after rm.
# One root at <work>/r with one agent X that carries kernel, and procs under it.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init ext-kernel "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
rm -rf "$W"; mkdir -p "$W/src"
R=$W/r; X=$R/kernel/procs/ag
trap 'timeout 60 aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
eq() { if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  want %s\n  got  %s\n' "$2" "$3" | sed 's/^/  | /'; fi; }
die() { fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$2" | sed 's/^/  | /'; finish; exit 1; }
upto() { local end=$((SECONDS+$1)); shift; while ! "$@" >/dev/null 2>&1; do [ "$SECONDS" -lt "$end" ] || return 1; sleep 0.1; done; }
x() { timeout 30 aos req "$X" "$@" 2>&1; }
call() { OUT=$(x "$@"); RC=$?; }
row() {   # row ID KEY: a value of X's proc in ls -j ("-": no such key)
  x kernel ls -j | python3 -I -c 'import json, sys
for l in sys.stdin:
    if not l.startswith("{"): continue
    d = json.loads(l)
    if d["id"] == sys.argv[1]:
        v = d.get(sys.argv[2], "-"); print(v if isinstance(v, str) else json.dumps(v))' "$1" "$2"; }
rows() { local i=$1 key out=; shift; for key in "$@"; do out="$out${out:+ }$(row "$i" "$key")"; done; printf '%s' "$out"; }   # rows ID KEY...
runs() { grep -c '' "$W/$1.runs" 2>/dev/null; }
waiting() { [ "$(rows "$1" status restarting)" = "sleeping true" ]; }
again() { [ "$(row "$1" status)" = running ] && [ "$(runs "$1")" = "$2" ]; }
has() { x ext ls | grep -qx kernel; }
conf() { printf '{"restart_waits": [%s]}\n' "$1" >"$X/kernel/conf.json"; }

cp -r "$H/src/fsm-text/." "$W/src/"
echo '{"ext":["agent","kernel"],"mapping":{".exec":"$AOS_HOME/lib/agent/agent-src"}}' >"$W/src/meta.json"
# die NAME: every run ends with 1 after 1.5 s, or stays from the run its argument names
cat >"$W/die" <<SH
#!/bin/sh
echo x >>"$W/\$1.runs"
[ "\$(grep -c '' "$W/\$1.runs")" -ge "\$2" ] && exec sleep 300
[ "\$(grep -c '' "$W/\$1.runs")" = 1 ] && sleep 1.5
exit 1
SH
printf '#!/bin/sh\ntrap "" TERM\necho $$ >"%s/ig.pid"\nexec sleep 300\n' "$W" >"$W/ign"
chmod +x "$W/die" "$W/ign"

out=$(timeout 60 aos-boot "$R" 2>&1) || die boot "$out"
out=$(timeout 30 aos req "$R" kernel exec --name ag "$W/src" 2>&1) || die exec-agent "$out"
upto 15 test -S "$X/kernel/.sock" || die agent-up "$out"

# a stay proc waiting for its next start: rm, add, and it does not come
conf 3
call kernel exec --name s --boot-behavior stay --end-behavior on-failure -- "$W/die" s 9; [ "$RC" = 0 ] || die exec-s "$OUT"
upto 15 waiting s || die wait-s "$(x kernel ls -j)"
call ext rm kernel; said="$RC $OUT"; call ext add kernel; said="$said $RC $OUT"
sleep 4
eq stay-not-started-again '0 took off kernel 0 carries kernel now sleeping - 0 1' "$said $(rows s status restarting restarts) $(runs s)"

# a wake proc waiting after one restart: woken by the add, and the count begins again
conf '0.2, 30'
call kernel exec --name v --end-behavior on-failure -- "$W/die" v 3; [ "$RC" = 0 ] || die exec-v "$OUT"
upto 15 again v 2; upto 15 waiting v || die wait-v "$(x kernel ls -j)"
[ "$(row v restarts) $(runs v)" = '1 2' ] || die count-v "$(x kernel ls -j)"
call ext rm kernel; call ext add kernel
upto 10 again v 3
eq wake-woken-count-anew 'running 0 - 3' "$(rows v status restarts restarting) $(runs v)"

# a child that ignores TERM: rm takes its grace-wait, long enough to call again while it is under way
call kernel exec --name ig --grace-wait 3 -- "$W/ign"; [ "$RC" = 0 ] || die exec-ig "$OUT"
under() {   # under NAME: an ext rm kernel in the background, returning once it is under way; PID: the child it has to end
  has || x ext add kernel >/dev/null      # a case before this one failed: carried again
  upto 10 test -s "$W/ig.pid" || die "ig-$1" "$(x kernel ls -j)"
  PID=$(cat "$W/ig.pid"); rm -f "$W/ig.pid" "$W/$1.rm"
  (x ext rm kernel >"$W/$1.out"; echo "$?" >"$W/$1.rm") &
  upto 10 test ! -e "$X/kernel/.sock" || die "under-$1" "$(cat "$W/$1.out")"
}
alive() { kill -0 "$PID" 2>/dev/null && echo alive || echo gone; }
first() { upto 20 test -s "$W/$1.rm"; printf '%s %s' "$(cat "$W/$1.rm")" "$(cat "$W/$1.out")"; }

under add
call ext add kernel
eq add-waits-for-rm '0 carries kernel now gone, first: 0 took off kernel' "$RC $OUT $(alive), first: $(first add)"
eq add-after-rm-is-carried 'yes 0 running' "$(has && echo yes || echo no) $(x kernel ls >/dev/null; echo $?) $(row ig status)"

under rm
call ext rm kernel; second="$RC $OUT $(alive)"
call ext add kernel; added="$RC $OUT"      # at once: before anything waits for the first one
eq rm-waits-for-rm-then-add '0 it does not carry kernel gone, add: 0 carries kernel now, first: 0 took off kernel' "$second, add: $added, first: $(first rm)"

# another name of the level does not wait (a guard: it held before there was any waiting)
call ext add attention; [ "$RC" = 0 ] || die add-attention "$OUT"
under other
call ext rm attention
eq other-name-does-not-wait '0 took off attention alive' "$RC ${OUT%%$'\n'*} $(alive)"
first other >/dev/null
finish
