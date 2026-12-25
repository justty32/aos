#!/usr/bin/env bash
# p-wake-ends.sh checks that a proc which cannot start and ends at once while its kernel wakes it stays sleeping, says why, and wakes at a later start.
# One root at <work>/r: a kernel under it with a broken registry, agents with a broken save.json or timer list, small scripts; last an unwritable registry.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init wake-ends "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
rm -rf "$W"; mkdir -p "$W"
R=$W/r
trap 'chmod u+w "$R/kernel" 2>/dev/null; aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
eq() { if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  want %s\n  got  %s\n' "$2" "$3" | sed 's/^/  | /'; fi; }
die() { fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$2" | sed 's/^/  | /'; finish; exit 1; }
k() { timeout 40 aos req "$R" kernel "$@"; }
call() { OUT=$(k "$@" 2>&1); RC=$?; }
row() {   # row ID KEY: a value of the proc's row in ls -j ("-": no such key)
  k ls -j | python3 -I -c 'import json, sys
for l in sys.stdin:
    d = json.loads(l)
    if d["id"] == sys.argv[1]: print(d.get(sys.argv[2], "-"))' "$1" "$2"; }
st() { local s= i; for i in "$@"; do s="$s$(row "$i" status) "; done; echo "${s% }"; }
says() { case "$2" in *"$1"*) echo yes;; *) echo "no: $2";; esac; }
down() { OUT=$(timeout 60 aos-shutdown "$R" 2>&1) || die "down-$1" "$OUT"; }
boot() { OUT=$(timeout 60 aos-boot "$R" 2>&1) || die "boot-$1" "$OUT"; BOOT=$OUT
  local i; for i in $(seq 80); do [ -n "$(row z-last status)" ] && [ "$(row z-last status)" = running ] && break; sleep 0.25; done; }      # they are woken in order, the last one last
ex() { local n=$1; shift; call exec --name "$n" "$@"; [ "$RC" = 0 ] || die "exec-$n" "$OUT"; }

printf '#!/bin/sh\nexec sleep 300\n' >"$W/t-stay"
# what each of these does at its next start is in a file beside it
printf '#!/bin/sh\n. "%s/do-${AOS_PROC_SELF##*/}"\n' "$W" >"$W/t-do"
chmod +x "$W/t-stay" "$W/t-do"
does() { echo "$2" >"$W/do-$1"; }
for n in fail0 zero late again sock odd told; do does $n 'exec sleep 300'; done
boot 0
ex kern "$H/src/kernel"
ex ag "$H/src/fsm-text"; ex agt "$H/src/fsm-text"; ex agk "$H/src/fsm-text"
for n in fail0 zero late sock odd told; do ex $n "$W/t-do"; done
ex again --end-behavior on-failure "$W/t-do"
ex z-last "$W/t-stay"
P=$R/kernel/procs; KR=$P/kern/kernel/registry.json; AS=$P/ag/agent/save.json; AT=$P/agt/agent/timer/list.json; AK=$P/agk/kernel/registry.json
OUT=$(timeout 40 aos req "$P/kern" kernel exec --name in "$W/t-stay" 2>&1) || die exec-in "$OUT"
OUT=$(timeout 40 aos req "$P/agt" agent timer add --name keep --every 1h -- /bin/true 2>&1) || die timer-add "$OUT"
OUT=$(timeout 40 aos req "$P/agk" ext add kernel 2>&1 && timeout 40 aos req "$P/agk" kernel exec --name in "$W/t-stay" 2>&1) || die agent-kernel "$OUT"
down 1
[ -s "$KR" ] && [ -s "$AS" ] && [ -s "$AT" ] && [ -s "$AK" ] || die files "$(ls -l "$KR" "$AS" "$AT" "$AK" 2>&1)"
for f in "$KR" "$AS" "$AT" "$AK"; do cp -p "$f" "$f.good"; : >"$f"; done
does fail0 'exit 1'; does zero 'exit 0'; does late 'sleep 5; exit 1'; does again 'exit 1'; does told 'kill -TERM $$; exec sleep 300'
does sock 'exec python3 -I -c "import os, socket, time
p = os.environ[\"AOS_PROC_SELF\"] + \"/.sock\"
s = socket.socket(socket.AF_UNIX); s.bind(p); s.listen(); time.sleep(1.5); os._exit(1)"'
does odd 'printf "stopping\nerror: a\033[31mb\tc\n" >"$AOS_PROC_SELF/state"; exit 1'
boot 1
eq broken-stay-sleeping 'sleeping sleeping sleeping sleeping' "$(st kern ag agt agk)"
eq by-self-exit-1 'self 1' "$(row kern by) $(row kern exit)"
eq kernel-says-which-file yes "$(says "$KR" "$(row kern unwoken)")"
eq agent-says-which-file yes "$(says "$AS" "$(row ag unwoken)")"
eq agent-says-which-timer-list yes "$(says "$AT" "$(row agt unwoken)")"
eq agent-says-its-kernel-part yes "$(says "its kernel part: its registry $AK" "$(row agk unwoken)")"
eq boot-names-the-kernel yes "$(says "did not wake: $P/kern: it ended at once (exit 1): kernel $P/kern: its registry $KR" "$BOOT")"
eq boot-names-the-agent yes "$(says "did not wake: $P/ag: it ended at once (exit 1): agent $P/ag not started: $AS" "$BOOT")"
eq no-state-left no "$([ -e "$P/kern/state" ] || [ -e "$P/ag/state" ] || [ -e "$P/agt/state" ] && echo yes || echo no)"
eq exit-1-at-once 'sleeping it ended at once (exit 1)' "$(st fail0) $(row fail0 unwoken)"
eq exit-0-at-once 'stopped -' "$(st zero) $(row zero unwoken)"
eq told-to-stop-at-once 'stopped SIGTERM -' "$(st told) $(row told exit) $(row told unwoken)"
eq what-it-said-is-one-plain-line 'it ended at once (exit 1): a [31mb c' "$(row odd unwoken)"
for i in $(seq 40); do [ "$(st late)" = running ] || break; sleep 0.25; done
eq ran-5-s 'stopped -' "$(st late) $(row late unwoken)"
eq took-requests 'stopped -' "$(st sock) $(row sock unwoken)"
eq end-behavior-goes-on yes "$([ "$(row again restarting)" = True ] || [ "$(row again gave_up)" != - ] && echo yes || echo no)"
call start kern
eq start-says-which-file '1 yes' "$RC $(says "kern ended at once (exit 1): kernel $P/kern: its registry $KR" "$OUT")"
eq a-start-that-was-asked-for-is-stopped 'stopped' "$(st kern)"
call wake ag
eq wake-says-which-file '1 yes' "$RC $(says "$AS" "$OUT")"
down 2
does fail0 'exec sleep 300'
boot 2      # agt is still broken; the ones someone asked for in vain are stopped, as before
eq next-start-tries-again running "$(st fail0)"
eq still-broken-still-sleeping sleeping "$(st agt)"
down 3
cp -p "$AT.good" "$AT"; cp -p "$AK.good" "$AK"
boot 3
eq mended-wakes 'running - running -' "$(st agt) $(row agt unwoken) $(st agk) $(row agk unwoken)"
eq its-proc-wakes running "$(timeout 40 aos req "$P/agk" kernel ls -l | cut -f2)"
eq its-timer-is-there keep "$(timeout 40 aos req "$P/agt" agent timer ls | cut -f1)"
cp -p "$KR.good" "$KR"; cp -p "$AS.good" "$AS"
call start kern; call start ag
eq mended-start 'running running' "$(st kern ag)"
down 4; : >"$KR"; boot 4; eq kernel-broken-again sleeping "$(st kern)"
down 5; cp -p "$KR.good" "$KR"; boot 5
eq kernel-mended-wakes 'running running' "$(st kern) $(timeout 40 aos req "$P/kern" kernel ls -l | cut -f2)"

# all cut off at once: the sock left behind is not taken for the proc's own
cut() { local pid; for pid in "$@"; do grep -qsaF "$W" "/proc/$pid/cmdline" "/proc/$pid/environ" && kill -9 "$pid"; done; }
inner=$(timeout 40 aos req "$P/kern" kernel ls -j | python3 -I -c 'import json, sys; print(json.loads(sys.stdin.readline())["pid"])')
cut "$(cat "$R/kernel/pid")" "$(row kern pid)" "$inner"; sleep 0.5
eq sock-left-behind yes "$([ -S "$P/kern/.sock" ] && echo yes || echo no)"
: >"$KR"; boot 6
eq cut-off-and-broken 'sleeping yes' "$(st kern) $(says "$KR" "$(row kern unwoken)")"

# the registry cannot be written: exec runs it and says so before the id
if [ "$(id -u)" != 0 ]; then
  chmod a-w "$R/kernel"
  OUT=$(k exec --name unsaved "$W/t-stay" 2>&1); RC=$?
  eq unwritable-registry-said '0 yes unsaved' "$RC $(says 'warning: kernel exec: the registry cannot be written (' "$OUT") $(printf '%s\n' "$OUT" | tail -1)"
  chmod u+w "$R/kernel"
  call exec --name saved "$W/t-stay"
  eq writable-says-nothing saved "$OUT"
fi
finish
