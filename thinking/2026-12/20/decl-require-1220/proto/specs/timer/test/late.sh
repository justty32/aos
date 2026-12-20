#!/bin/sh
# Adds a timer that touches a file after 1 s, checks its listing, and fails if it fires more than 2 s after add.
tmp=$(mktemp -d) || { echo "late: mktemp failed" >&2; exit 1; }
name="dp$$"
last=""
cleanup() {
  for n in "$name" "$last"; do
    [ -n "$n" ] && aos req "$AOS_OBJ" agent timer rm "$n" >/dev/null 2>&1
  done
  rm -rf "$tmp"
}
trap cleanup EXIT
trap 'exit 1' INT TERM
fail() { echo "late: $1" >&2; exit 1; }

touch_bin=$(command -v touch) || fail "no touch on PATH"
case $touch_bin in /*) ;; *) fail "touch is not an absolute path: $touch_bin" ;; esac

t0=$(date +%s.%N)
out=$(aos req "$AOS_OBJ" agent timer add --name "$name" --after 1 -- "$touch_bin" "$tmp/hit") \
  || fail "timer add failed"
last=$(printf '%s\n' "$out" | tail -n 1)
[ "$last" = "$name" ] || fail "rule 24: last stdout line is '$last', expected '$name'"

ls_out=$(aos req "$AOS_OBJ" agent timer ls) || fail "timer ls failed"
line=$(printf '%s\n' "$ls_out" | awk -F'\t' -v n="$name" '$1 == n { print; exit }')
[ -n "$line" ] || fail "rule 64: no ls line starting with $name"
printf '%s\n' "$line" | awk -F'\t' '{ exit !(NF == 6) }' \
  || fail "rule 64: ls line does not have 6 TAB-separated fields"
printf '%s\n' "$line" | awk -F'\t' '{ exit !($4 == "once" || $4 == "skip") }' \
  || fail "rule 65: missed field is not once or skip"

aos req "$AOS_OBJ" agent timer ls -j | grep -F -- "$name" | python3 -c '
import sys, json
ok = False
for l in sys.stdin:
    if isinstance(json.loads(l), dict):
        ok = True
sys.exit(0 if ok else 1)
' || fail "rule 35: ls -j has no JSON object line for $name"

i=0
while [ ! -e "$tmp/hit" ] && [ "$i" -lt 40 ]; do
  sleep 0.1
  i=$((i + 1))
done
t1=$(date +%s.%N)
[ -e "$tmp/hit" ] || fail "timer did not fire within 4 s"
awk -v a="$t0" -v b="$t1" 'BEGIN { exit !(b - a <= 2.0) }' \
  || fail "timer fired too late: $(awk -v a="$t0" -v b="$t1" 'BEGIN { printf "%.2f", b - a }') s after add (limit 2.0)"
exit 0
