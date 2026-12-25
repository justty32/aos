#!/usr/bin/env bash
# p-mail-cut.sh: a spooled letter is saved before its file goes: kill -9 (live and in-process) loses no letter and takes none twice; an older save.json never wins.
# Boots a root of its own at <work>/r with one agent r (src/fsm-text, llm = fake-llm); the in-process checks are p-mail-cut.py's.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init mail-cut "$1" "$2"
rm -rf "$W"; mkdir -p "$W/unit"; W=$(realpath "$W")
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
chk() {   # chk NAME CMD...: CMD must exit 0
  local n=$1 o; shift
  if o=$("$@" 2>&1 </dev/null); then pass=$((pass+1)); echo "PASS $n"; else fail=$((fail+1)); echo "FAIL $n"; printf '%s\n' "$o" | tail -6 | cut -c1-200 | sed 's/^/  | /'; fi
}
waitfor() { local n=$(( $1 * 10 )) i; shift; for i in $(seq "$n"); do "$@" >/dev/null 2>&1 && return 0; sleep 0.1; done; return 1; }
PY=$HERE/p-mail-cut.py

# in-process (b, c): one PASS/FAIL line a check, "done" at the end
out=$(timeout 100 python3 "$PY" unit "$H" "$W/unit" 2>"$W/unit.err")
while IFS= read -r l; do
  case $l in PASS\ *) pass=$((pass+1)); echo "$l";; FAIL\ *) fail=$((fail+1)); echo "$l";; done) ;; *) echo "$l";; esac
done <<<"$out"
chk unit-ran-to-the-end sh -c 'printf "%s\n" "$1" | grep -qx done || { tail -5 "$2"; exit 1; }' x "$out" "$W/unit.err"

# (a) live
out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R")
X=$R/kernel/procs/r; S=$X/agent/mail/door/spool
aos req "$R" kernel exec --name r --log log.txt "$H/src/fsm-text" >/dev/null 2>&1 || die exec "kernel exec r failed"
waitfor 10 aos req "$X" agent status || die up "r does not answer agent status"
aos req "$X" agent llm set "$H/lib/llm/fake-llm" fake >/dev/null 2>&1
pid_of() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]+"/kernel/registry.json"))[sys.argv[2]]["pid"])' "$R" "$1"; }
stop() {
  local p; p=$(pid_of r); aos req "$R" kernel kill r >/dev/null 2>&1
  waitfor 10 sh -c '! kill -0 "$1"' x "$p" || die stop "r did not stop"
}
live() {   # live NAME PREFIX COUNT BYTES LEFT: COUNT letters spooled while r is stopped; r is killed -9 once at most LEFT files are there, then started again
  local n=$1 p=$2 c=$3 size=$4 left=$5 i body
  stop
  body=$(printf '%*s' "$size" '' | tr ' ' x)
  for i in $(seq "$c"); do
    printf '{"id":"%s%s","from":"/x/y","to":"%s","title":"%s%s","text":"%s"}' "$p" "$i" "$X" "$p" "$i" "$body" | "$H/lib/agent/mail/mail-put" "$X" >"$W/put" 2>&1 \
      || die "$n-put" "$(cat "$W/put")"
  done
  [ "$(ls "$S" | wc -l)" = "$c" ] || die "$n-spooled" "not $c files in the spool: $(ls "$S" | wc -l)"
  chk "$n-kill-landed" timeout 40 python3 "$PY" kill "$R" r "$S" "$left"
  aos req "$R" kernel start r >/dev/null 2>&1
  waitfor 20 aos req "$X" agent status || die "$n-up" "r does not answer after the kill"
  aos req "$X" agent mail ls -a -j >"$W/$n.ls" 2>&1
  chk "$n-every-letter-once" python3 "$PY" once "$W/$n.ls" "$p" "$c"
  chk "$n-numbers-differ" python3 "$PY" numbers "$W/$n.ls"
  chk "$n-spool-empty" sh -c '[ -z "$(ls -A "$1")" ] || { ls -A "$1" | head; exit 1; }' x "$S"
}
live live-60 L 60 15000 30
live live-3 S 3 10 0
finish
