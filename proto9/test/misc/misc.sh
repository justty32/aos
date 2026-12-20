#!/usr/bin/env bash
# misc.sh: harness audit-misc: runs every part file misc/p-*.sh (one per fixed area) and adds up their counts.
# Each part is run as `p-<area>.sh <home> <work>/<area>`, prints PASS/FAIL lines and a last line `<area>: P pass, F fail`.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init audit-misc "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
for p in "$HERE"/p-*.sh; do
  [ -e "$p" ] || continue
  a=$(basename "$p" .sh); a=${a#p-}
  out=$(bash "$p" "$H" "$W/$a" 2>&1 < /dev/null)
  printf '%s\n' "$out" > "$W/$a.log"
  printf '%s\n' "$out" | grep -E '^(PASS|FAIL) |^  ' | sed "s/^\(PASS\|FAIL\) /\1 $a\//"
  last=$(printf '%s\n' "$out" | grep -E "^$a: [0-9]+ pass, [0-9]+ fail$" | tail -1)
  if [ -z "$last" ]; then fail=$((fail+1)); echo "FAIL $a/no-count-line"; continue; fi
  set -- $last; pass=$((pass+$2)); fail=$((fail+$4))
done
finish
