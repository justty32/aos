#!/usr/bin/env bash
# p-wake-late.sh checks that a shut-in agent whose list names a service's sock wakes by itself after a boot, though the service comes up later than its kernel tries it.
# Tree: r / par (agent, ext kernel, no log) / box (agent shut in by a list of its own, ext kernel) and open (no list);
# r / llms (kernel) / svc (the service, slow to be up). Real bwrap, fake llm.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init wake-late "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
rm -rf "$W"; mkdir -p "$W/work"
R=$W/r; PAR=$R/kernel/procs/par; LLMS=$R/kernel/procs/llms; BOX=$PAR/kernel/procs/box
SVC=$LLMS/kernel/procs/svc/.sock
trap 'rm -f "$W/hold"; chmod u+w "$PAR/kernel" 2>/dev/null; aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
ok() { if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  want %s\n  got  %s\n' "$2" "$3" | sed 's/^/  | /'; fi; }
die() { fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$2" | sed 's/^/  | /'; finish; exit 1; }
upto() { local end=$((SECONDS+$1)); shift; while ! "$@" >/dev/null 2>&1; do [ "$SECONDS" -lt "$end" ] || return 1; sleep 0.1; done; }
status() { aos req "$1" agent status; }
row() {   # row KERNEL ID KEY: a value of the proc's row in ls -j ("-": no such key)
  aos req "$1" kernel ls -j | python3 -I -c 'import json, sys
for l in sys.stdin:
    d = json.loads(l)
    if d["id"] == sys.argv[1]: print(d.get(sys.argv[2], "-"))' "$2" "$3"; }
is() { [ "$(row "$1" "$2" status)" = "$3" ]; }

# llms is a kernel that comes up only when the file hold is gone: the parent agent tries its procs before the sock is there, every time.
mkdir "$W/late"
printf '#!/bin/sh\nwhile [ -e "%s/hold" ]; do sleep 0.1; done\nexec "%s/src/kernel/.exec" "$@"\n' "$W" "$H" >"$W/late/.exec"; chmod +x "$W/late/.exec"
out=$(aos-boot "$R" 2>&1) || die boot "$out"
out=$(aos req "$R" kernel exec --name par --cwd "$W/work" "$H/src/fsm-text" 2>&1) || die par "$out"
upto 20 status "$PAR" || die par-up "$(aos req "$R" kernel ls -j)"
out=$(aos req "$PAR" ext add kernel 2>&1) || die par-kernel "$out"
out=$(aos req "$R" kernel exec --name llms --cwd "$W/work" "$W/late" 2>&1) || die llms "$out"
upto 20 test -S "$LLMS/kernel/.sock" || die llms-up "$(ls -la "$LLMS")"
out=$(aos req "$LLMS" kernel exec --name svc "$H/src/fsm-text" 2>&1) || die svc "$out"
upto 10 test -S "$SVC" || die svc-up "$(aos req "$LLMS" kernel ls -j)"
printf '{"fs": {"rest": "hidden", "ro": ["sys", "%s"]}, "ps": "own"}\n' "$SVC" >"$W/ns.json"
mkdir "$W/boxwork"
for n in box gone slept killed; do
  out=$(aos req "$PAR" kernel exec --name $n --cwd "$W/boxwork" --ns "$W/ns.json" "$H/src/fsm-text" 2>&1) || die "$n" "$out"
done
out=$(aos req "$PAR" kernel exec --name open --cwd "$W/work" "$H/src/fsm-text" 2>&1) || die open "$out"
upto 20 status "$BOX" || die box-up "$(row "$PAR" box status)"
out=$(aos req "$BOX" ext add kernel 2>&1) || die box-kernel "$out"

for round in 1 2; do
  out=$(aos-shutdown "$R" 2>&1) || die "down-$round" "$out"
  touch "$W/hold"
  out=$(aos-boot "$R" 2>&1) || die "boot-$round" "$out"
  upto 20 is "$PAR" open running || die "open-$round" "$(aos req "$PAR" kernel ls -l)"
  ok "asleep-while-no-service-$round" sleeping "$(row "$PAR" box status)"
  ok "says-why-$round" 1 "$(row "$PAR" box unwoken | grep -c "$SVC does not exist")"
  if [ $round = 2 ]; then      # what is changed by hand meanwhile is left to the hand
    aos req "$PAR" kernel kill killed; aos req "$PAR" kernel rename gone moved; aos req "$PAR" kernel rm --kill slept
  fi
  rm -f "$W/hold"
  upto 30 is "$PAR" box running
  ok "woken-by-itself-$round" running "$(row "$PAR" box status)"
  ok "no-reason-left-$round" - "$(row "$PAR" box unwoken)"
  upto 20 status "$BOX"; ok "box-answers-$round" 0 $?
  upto 30 is "$PAR" $([ $round = 1 ] && echo gone || echo moved) running; ok "other-woken-$round" 0 $?
done
ok killed-stays stopped "$(row "$PAR" killed status)"
ok removed-stays '' "$(row "$PAR" slept status)"
ok shut-in-again 1 "$(row "$PAR" box ns | grep -c "$W/ns.json")"

# Stopped while it is still trying: the stop is not held up, and it still wakes at the boot after.
aos-shutdown "$R" >/dev/null 2>&1; touch "$W/hold"
out=$(aos-boot "$R" 2>&1) || die boot-3 "$out"
upto 20 is "$PAR" open running
rm -f "$W/hold"; out=$(aos-shutdown "$R" 2>&1); ok stop-while-trying 0 $?
out=$(aos-boot "$R" 2>&1) || die boot-4 "$out"
upto 40 is "$PAR" box running; ok woken-after-that 0 $?

# The registry cannot be written when the first is started: the next one is still tried.
aos-shutdown "$R" >/dev/null 2>&1; touch "$W/hold"
out=$(aos-boot "$R" 2>&1) || die boot-5 "$out"
upto 20 is "$PAR" open running
ok both-asleep 'sleeping sleeping' "$(row "$PAR" box status) $(row "$PAR" moved status)"
chmod a-w "$PAR/kernel"; rm -f "$W/hold"
upto 40 is "$PAR" box running; upto 40 is "$PAR" moved running
ok no-registry-both-woken 'running running' "$(row "$PAR" box status) $(row "$PAR" moved status)"
chmod u+w "$PAR/kernel"
finish
