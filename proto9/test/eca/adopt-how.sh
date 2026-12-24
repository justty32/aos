#!/usr/bin/env bash
# adopt-how.sh: harness eca-adopt-how: "adopt --how" judges a held slot as that how (refused: nothing changes), and X/eca/slot has the key, mode 0600.
# Boots a root of its own at <work>/r with an eca-kernel and a stub `claude` first on PATH (runs until <work>/end-<TAG>; never a real CLI).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-adopt-how "$1" "$2"
rm -rf "$W"; mkdir -p "$W/stub"
R=$W/r
PIDS=
trap 'for t in a b c d; do : > "$W/end-$t"; done; [ -n "$PIDS" ] && kill $PIDS 2>/dev/null; aos-shutdown "$R" >/dev/null 2>&1' EXIT
cat > "$W/stub/claude" <<'EOS'
#!/bin/sh
echo "$$" > "$STUBDIR/cli-$TAG"
i=0
while [ ! -e "$STUBDIR/end-$TAG" ] && [ $i -lt 1200 ]; do sleep 0.1; i=$((i+1)); done
EOS
chmod +x "$W/stub/claude"
export PATH="$W/stub:$PATH" STUBDIR="$W"
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s' "$3" | grep -Eq -- "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
out=$(aos-boot "$R" 2>&1) || die boot "$out"
N=$(aos req "$R" kernel exec --name eca-kernel --log k.log "$H/src/eca-kernel" 2>&1) || die exec "$N"
K=$R/kernel/procs/eca-kernel
for i in $(seq 100); do aos req "$K" eca-kernel queue >/dev/null 2>&1 && break; sleep 0.1; done
waitfor() {   # waitfor SECONDS CMD...: poll every 0.1 s until CMD succeeds
  local n=$(($1*10)); shift; for i in $(seq "$n"); do "$@" && return 0; sleep 0.1; done; return 1
}
TAB=$(printf '\t')
k() { aos req "$K" eca-kernel "$@" 2>&1; }
limits() { echo "[$1]" > "$K/eca-kernel/limits.json"; }
L1='{"cost": "running", "cli": "claude", "who": "all", "per": "now", "max": 1, "then": "wait"}'
L5='{"cost": "running", "cli": "claude", "who": "all", "per": "now", "max": 5, "then": "wait"}'
screens() { echo '{"cost": "running", "how": "screen", "who": "all", "per": "now", "max": 1, "then": "'"$1"'"}'; }
turns() { echo '{"cost": "running", "how": "turn", "who": "all", "per": "now", "max": 1, "then": "wait"}'; }
row() { k queue | grep "^$1$TAB" | cut -f2,4,5 | tr '\t' ' '; }      # -> "<state> <cli> <how>" of slot $1
field() { python3 -I -c 'import json,sys; print(json.dumps(json.load(open(sys.argv[1])).get(sys.argv[2], "absent")).strip("\""))' "$W/x-$1/eca/slot" "$2" 2>&1; }
is() { [ "$(field "$1" "$2" 2>/dev/null)" = "$3" ]; }
run() {   # run TAG: a turn of the stub claude behind aos-eca-run, X = <work>/x-TAG -> pid in RUNPID
  mkdir -p "$W/x-$1"; rm -f "$W/end-$1" "$W/cli-$1"
  AOS_AGENT_SELF="$W/x-$1" TAG=$1 aos-eca-run --eca-kernel "$K" claude -- claude > "$W/$1.out" 2> "$W/$1.err" & RUNPID=$!; PIDS="$PIDS $RUNPID"
}
end() { : > "$W/end-$1"; wait "$2"; }
hold() {   # hold NAME WORD...: a request kept open, its reply in <work>/NAME -> pid in HOLDPID
  local f=$W/$1; shift
  aos req "$K" eca-kernel "$@" > "$f" 2>&1 & HOLDPID=$!; PIDS="$PIDS $HOLDPID"
}
drop() { kill "$1" 2>/dev/null; wait "$1" 2>/dev/null; }
empty() { k queue | head -1 | grep -q '^running 0.*waiting 0'; }

# 1. refused: the screen limit is full -> nothing changes
limits "$L5, $(screens wait)"
hold s1 take claude --how screen; S=$HOLDPID
waitfor 10 grep -q '^slot ' "$W/s1" || die screen-not-given "$(cat "$W/s1")"
run a; A=$RUNPID
waitfor 15 test -e "$W/cli-a" || die cli-a-never-ran "$(cat "$W/a.err")"
n=$(field a number); key=$(field a key)
chk slot-key '^[0-9a-f]{16}$' "$key"
chk slot-mode '^600$' "$(stat -c %a "$W/x-a/eca/slot")"
chk slot-no-temp '^slot$' "$(ls -A "$W/x-a/eca")"
o=$(k adopt "$n" "$key" --how screen); rc=$?
chk full-rc '^1$' "$rc"
chk full-words "^eca kernel .*: adopt: no slot now \(--how screen\): limit 2 .*used 2, max 1; nothing changed$" "$o"
chk full-row '^held claude turn$' "$(row "$n")"
chk full-still-holds '^held$' "$(field a state)"
limits "$L5, $(screens refuse)"
o=$(k adopt "$n" "$key" --how=screen); rc=$?
chk refuse-rc '^1$' "$rc"
chk refuse-words ": adopt: over limit 2 .*used 2, max 1; nothing changed$" "$o"
echo 'not json' > "$K/eca-kernel/limits.json"
o=$(k adopt "$n" "$key" --how screen); rc=$?
chk broken-rc '^1$' "$rc"
chk broken-words 'limit table broken.*nothing changed' "$o"
chk refused-row '^held claude turn$' "$(row "$n")"
o=$(k adopt "$n" 0000000000000000 --how screen); rc=$?
chk wrong-key-rc '^1$' "$rc"
chk wrong-key-words 'not the key' "$o"
k adopt "$n" "$key" --how window >/dev/null; chk bad-how-rc '^2$' "$?"
k adopt "$n" "$key" --how >/dev/null; chk no-value-rc '^2$' "$?"
chk bad-row '^held claude turn$' "$(row "$n")"
# the same how: the table is not asked (broken here), as without --how
hold p1 adopt "$n" "$key" --how turn; P=$HOLDPID
waitfor 10 grep -q "^slot $n $key$" "$W/p1"; chk same-how "^slot $n $key$" "$(cat "$W/p1")"
chk same-how-row '^held claude turn$' "$(row "$n")"
hold p2 adopt "$n" "$key"; P2=$HOLDPID
waitfor 10 grep -q "^slot $n $key$" "$W/p2"; chk plain-adopt "^slot $n $key$" "$(cat "$W/p2")"
chk plain-row '^held claude turn$' "$(row "$n")"
wait "$P"; chk adopted-away-rc '^0$' "$?"
end a "$A"; chk a-rc '^0$' "$?"
drop "$P2"; drop "$S"
waitfor 15 empty || die not-empty-1 "$(k queue)"

# 2. passes: the slot itself is not counted; another waits in line and goes on waiting
limits "$L1"
run a; A=$RUNPID
waitfor 15 test -e "$W/cli-a" || die cli-a2 "$(cat "$W/a.err")"
run b; B=$RUNPID
waitfor 10 is b state waiting || die b-not-waiting "$(cat "$W/b.err")"
chk waiting-key '^null$' "$(field b key)"
chk waiting-mode '^600$' "$(stat -c %a "$W/x-b/eca/slot")"
n=$(field a number); key=$(field a key)
hold p3 adopt "$n" "$key" --how screen; P=$HOLDPID
waitfor 10 grep -q "^slot " "$W/p3"; chk pass-line "^slot $n $key$" "$(cat "$W/p3")"
chk pass-row '^held claude screen$' "$(row "$n")"
chk pass-waiting '^1$' "$(k queue | grep -c "${TAB}waiting${TAB}")"
chk pass-cli-on '^alive$' "$(kill -0 "$(cat "$W/cli-a")" 2>/dev/null && echo alive)"
chk pass-run-on '^alive$' "$(kill -0 "$A" 2>/dev/null && echo alive)"
chk pass-no-key-out '^0$' "$(cat "$W/a.out" "$W/a.err" | grep -c "$key")"
end a "$A"; chk pass-a-rc '^0$' "$?"
chk still-waiting '^waiting$' "$(field b state)"
drop "$P"
waitfor 15 test -e "$W/cli-b" || die cli-b-never-ran "$(k queue)"
chk b-new-key '^[0-9a-f]{16}$' "$(field b key)"
chk b-mode '^600$' "$(stat -c %a "$W/x-b/eca/slot")"
end b "$B"; chk b-rc '^0$' "$?"
waitfor 15 empty || die not-empty-2 "$(k queue)"

# 3. a caller waiting on a limit for turns goes as soon as the turn became a screen
limits "$(turns)"
run c; C=$RUNPID
waitfor 15 test -e "$W/cli-c" || die cli-c "$(cat "$W/c.err")"
run d; D=$RUNPID
waitfor 10 is d state waiting || die d-not-waiting "$(cat "$W/d.err")"
chk d-waits '^waiting$' "$(field d state)"
n=$(field c number); key=$(field c key)
hold p4 adopt "$n" "$key" --how screen; P=$HOLDPID
waitfor 15 test -e "$W/cli-d"; chk d-goes '^held$' "$(field d state)"
chk c-screen '^held claude screen$' "$(row "$n")"
end c "$C"; end d "$D"; drop "$P"
waitfor 15 empty; chk all-back '^running 0.*waiting 0' "$(k queue | head -1)"
finish
