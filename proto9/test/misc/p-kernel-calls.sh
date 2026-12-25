#!/usr/bin/env bash
# p-kernel-calls.sh checks kernel calls at the edges: sleep during a kill, ids made up, control characters in paths, bad numbers, rm --kill advice, reserved --log names, an unwritable registry.
# One root at <work>/r.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init kernel-calls "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
chmod -R u+rwX "$W" 2>/dev/null; rm -rf "$W"; mkdir -p "$W/t"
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

# ----- ids the kernel makes up -----
long=$(printf 'y%.0s' {1..255}); cut=${long:0:64}
mkdir "$W/t/$long"; mkfifo "$W/t/$long/.in" "$W/t/$long/.out"
call add "$W/t/$long"; eq add-long-name "0 $cut" "$RC $OUT"
call add "$W/t/$long"; eq add-long-name-again "0 ${cut:0:62}-2" "$RC $OUT"
eq added-each-has-its-link 'link link' "$([ -L "$PD/$cut" ] && echo link) $([ -L "$PD/${cut:0:62}-2" ] && echo link)"
mkdir "$W/t/plain"; mkfifo "$W/t/plain/.in" "$W/t/plain/.out"
before=$(k ls)
if [ "$(id -u)" != 0 ]; then
  chmod u-w "$PD"
  call add "$W/t/plain"
  chmod u+w "$PD"
  eq add-without-link-says-why '1 yes' "$RC $(has 'its link could not be made (Permission denied)')"
  eq add-without-link-registers-nothing "$before" "$(k ls)"
fi
mkdir "$W/t/x"
prog "$W/t/x/$long" 'exec sleep 600'; prog "$W/t/-x" 'exec sleep 600'; prog "$W/t/中文" 'exec sleep 600'; prog "$W/t/.hid" 'exec sleep 600'
call exec "$W/t/x/$long"; eq exec-long-name "0 ${cut:0:62}-3" "$RC $OUT"
call exec "$W/t/-x"; eq exec-dash-name '0 _x' "$RC $OUT"
call exec "$W/t/中文"; eq exec-chinese-name '0 __' "$RC $OUT"
call exec "$W/t/.hid"; eq exec-dot-name '0 _hid' "$RC $OUT"

# ----- control characters in a path -----
bad="$W/t/z${NL}evil${TAB}running${TAB}z"; shown="$W/t/z?evil?running?z"
prog "$bad" 'exec sleep 600'
call exec --name nl "$bad"; [ "$RC" = 0 ] || die exec-nl "$OUT"
eq ls-l-one-row-a-proc "$(k ls | wc -l)" "$(k ls -l | wc -l)"
eq ls-l-shows-question-marks "nl${TAB}running${TAB}$shown" "$(k ls -l | grep "^nl$TAB")"
eq ls-j-keeps-the-true-value "$bad" "$(row nl target)"
chmod -x "$bad"
call exec --name nl2 "$bad"; eq refused-target-one-line '1 1' "$RC $(printf '%s\n' "$OUT" | grep -c '')"
call exec --name nl3 --cwd "$W/no${NL}where" "$W/t/nap"; eq refused-cwd-one-line '1 1' "$RC $(printf '%s\n' "$OUT" | grep -c '')"
call add "$W/no${NL}where"; eq refused-add-one-line '1 1' "$RC $(printf '%s\n' "$OUT" | grep -c '')"

# ----- numbers that are not numbers -----
huge=$(printf '1%.0s' {1..5000})
for pair in "-c ²" "-c ②" "-c $huge" "-c 1 -p ②" "-c 1 -p $huge"; do
  # shellcheck disable=SC2086
  call ls $pair
  eq "ls ${pair:0:12}" '2 yes short' "$RC $(has 'not a whole number 1 or more') $([ "${#OUT}" -lt 400 ] && echo short || echo "${#OUT}")"
done
for n in ² "$huge"; do
  out=$(timeout 20 "$H/lib/agent/butler/mail_translate" "$n" 2>&1); eq "mail-translate ${n:0:4}" '2 yes' "$? $(case $out in *ArgumentsBad*) echo yes;; *) echo "$out";; esac)"
  out=$(timeout 20 "$H/lib/agent/butler/mail_copy" "$W/b" topic "$n" </dev/null 2>&1); eq "mail-copy ${n:0:4}" '2 yes' "$? $(case $out in *'is a count'*) echo yes;; *) echo "$out";; esac)"
done

# ----- rm --kill refused: what to do about what is left -----
left() {   # left ID TARGET: exec, wait for its detached child (its pid in CH), kill the proc, try rm --kill
  call exec --name "$1" "$2"; [ "$RC" = 0 ] || die "exec-$1" "$OUT"
  upto 10 test -s "$PD/$1/child" || die "child-$1" "$(k ls -j)"
  CH=$(cat "$PD/$1/child"); STRAY+=("$CH")
  call kill "$1"; [ "$RC" = 0 ] || die "kill-$1" "$OUT"
  call rm --kill "$1"
}
gone() { ! mine "$1"; }
left det "$W/t/detach"
eq detached-child-advice '1 yes no' "$RC $(has "end these processes yourself (kill $CH), then \"kernel rm --kill det\" again") $(case $OUT in *'kernel start'*) echo start;; *) echo no;; esac)"
endpid "$CH"; upto 10 gone "$CH" || die child-det "$CH"
call rm --kill det; eq detached-child-ended-then-rm '0 none' "$RC $([ -e "$PD/det" ] && echo folder || echo none)"
left und "$W/t/under"
eq kernel-below-keeps-its-advice '1 yes' "$RC $(has 'To end them: "kernel start und", then "kernel kill und"')"
endpid "$CH"; upto 10 gone "$CH" || die child-und "$CH"
call rm --kill und; [ "$RC" = 0 ] || die rm-und "$OUT"
# the proc's own process of an earlier run, known only by a .sock someone listens on
call exec --stopped --name old "$W/t/nap"; [ "$RC" = 0 ] || die exec-old "$OUT"
( cd "$PD/old" && AOS_TEST_WORK=$W exec python3 -I -c 'import socket, time
s = socket.socket(socket.AF_UNIX); s.bind(".sock"); s.listen(); time.sleep(120)' ) >/dev/null 2>&1 & lp=$!
STRAY+=("$lp")
upto 10 test -S "$PD/old/.sock" || die sock-old "$(ls -a "$PD/old")"
call rm --kill old
eq earlier-run-advice '1 yes' "$RC $(has 'To delete it: end these processes yourself')"
endpid "$lp"; wait "$lp" 2>/dev/null

# ----- an instance that holds a read-only folder goes too -----
prog "$W/t/ro" 'mkdir "$AOS_PROC_SELF/c"; touch "$AOS_PROC_SELF/c/f"; chmod 555 "$AOS_PROC_SELF/c"; [ -z "$1" ] || exit 3; exec sleep 600'
call exec --name ro "$W/t/ro"; [ "$RC" = 0 ] || die exec-ro "$OUT"
upto 10 test -e "$PD/ro/c/f" || die ready-ro "$(k ls -j)"
call rm --kill ro; eq read-only-folder-rm-kill '0 [] none' "$RC [$OUT] $([ -e "$PD/ro" ] && echo folder || echo none)"
call exec --name ro2 -- "$W/t/ro" end; eq read-only-folder-failed-exec '1 none' "$RC $([ -e "$PD/ro2" ] && echo folder || echo none)"
if command -v bwrap >/dev/null; then      # the same in the /tmp of a proc shut in
  prog "$W/t/rotmp" 'mkdir /tmp/c; touch /tmp/c/f; chmod 555 /tmp/c; : >"$AOS_PROC_SELF/ready"; exec sleep 600'
  echo '{"fs":{"rest":"hidden","ro":["sys"]}}' >"$W/t/ns.json"
  call exec --name rob --ns "$W/t/ns.json" "$W/t/rotmp"; [ "$RC" = 0 ] || die exec-rob "$OUT"
  upto 10 test -e "$PD/rob/ready" || die ready-rob "$(k ls -j)"
  call rm --kill rob; eq read-only-folder-in-box-tmp '0 [] none' "$RC [$OUT] $([ -e "$PD/rob" ] && echo folder || echo none)"
fi

# ----- --log names aos keeps itself -----
for name in state kernel ns .in .out .sock x.sock; do
  call exec --stopped --name lg --log "$name" "$W/t/nap"
  eq "log-$name-refused" '2 yes' "$RC $(has 'aos keeps this name')"
  [ "$RC" != 0 ] || k rm --kill lg >/dev/null 2>&1
done
call exec --stopped --name lgok --log log.out "$W/t/nap"; eq log-out-suffix-taken '0 lgok' "$RC $OUT"
call set lgok --log state; eq set-log-state-refused '2 log.out' "$RC $(row lgok log)"
# ----- the registry cannot be written (its folder takes no new file, as on a full disk): done is done, a change of the list alone is refused -----
if [ "$(id -u)" != 0 ]; then
  why='cannot write the registry'
  for n in fk fs fr; do call exec --name "$n" "$W/t/nap"; [ "$RC" = 0 ] || die "exec-$n" "$OUT"; done
  call exec --name fz "$W/t/nap"; call sleep fz; [ "$RC" = 0 ] || die sleep-fz "$OUT"
  call add "$W/t/plain"; [ "$RC $OUT" = '0 plain' ] || die add-plain "$OUT"
  mkdir "$W/t/more"; mkfifo "$W/t/more/.in" "$W/t/more/.out"
  since=$(row fz since)
  chmod u-w "$R/kernel"
  call kill fk; eq full-kill '0 [] stopped' "$RC [$OUT] $(row fk status)"
  call sleep fs; eq full-sleep '0 [] sleeping' "$RC [$OUT] $(row fs status)"
  call rm --kill fr; eq full-rm-kill '0 [] none' "$RC [$OUT] $([ -e "$PD/fr" ] && echo folder || echo none)"
  call kill fz; eq full-kill-sleeping-refused "1 yes sleeping $since" "$RC $(has "$why") $(row fz status) $(row fz since)"
  call add "$W/t/more"; eq full-add-refused '1 yes none' "$RC $(has "$why") $([ -L "$PD/more" ] || [ -n "$(row more id)" ] && echo there || echo none)"
  call rm plain; eq full-rm-added-refused '1 yes link plain' "$RC $(has "$why") $([ -L "$PD/plain" ] && echo link) $(row plain id)"
  call exec --stopped --name fx "$W/t/nap"; eq full-exec-stopped-refused '1 yes none' "$RC $(has "$why") $([ -e "$PD/fx" ] && echo folder || echo none)"
  chmod u-w "$PD"
  call exec --name fy "$W/t/nap"; eq full-exec-refused '1 yes' "$RC $(has 'cannot make the instance')"
  chmod u+w "$PD" "$R/kernel"
  call rm plain; eq rm-added-again '0 none' "$RC $([ -L "$PD/plain" ] && echo link || echo none)"
  call exec --name last "$W/t/nap"; [ "$RC" = 0 ] || die exec-last "$OUT"
  STRAY+=("$(row last pid)")
  chmod u-w "$R/kernel"
  timeout 60 aos-shutdown "$R" >"$W/down.out" 2>&1; eq full-shutdown-leaves-nothing '0 0' "$? $(grep -c 'left:' "$W/down.out")"
  chmod u+w "$R/kernel"
fi
finish
