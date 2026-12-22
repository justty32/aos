#!/usr/bin/env bash
# Runs the eca readings and cost-type checks on a disposable kernel.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-stat "$1" "$2"
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT

bad() {
  echo "FAIL $1"
  shift
  printf '%s\n' "$*" | sed 's/^/  | /'
  fail=$((fail+1))
  finish
  exit 1
}

mkdir -p "$W" || bad setup 'Cannot make the work folder.'
out=$(aos-boot "$R" 2>&1) || bad boot "$out"
out=$(aos req "$R" kernel exec --name eca-kernel --log k.log "$H/src/eca-kernel" 2>&1) || bad exec "$out"
K=$R/kernel/procs/eca-kernel
out=$(timeout --kill-after=10s 90s python3 -I "$HERE/stat.py" "$H" "$W" "$R" "$K" 2>&1)
rc=$?
while IFS= read -r line; do
  case $line in
    'PASS '*) pass=$((pass+1)); echo "$line" ;;
    'FAIL '*) fail=$((fail+1)); echo "$line" ;;
    'SKIP '*|'  '*) echo "$line" ;;
    ?*) printf '  | %s\n' "$line" ;;
  esac
done <<< "$out"
[ "$rc" = 0 ] || bad driver "Python exited $rc."
finish
