#!/usr/bin/env bash
# log.sh: log of proc (log.md) on X = $AOS_OBJ. X with a log file: a line the proc writes lands in it and in `X log`; truncated to 0 it is appended to again (needs a word that makes X
# write a line: `aos req X holder say TEXT`; X without it skips this part). X without one: `X log` fails with a reason; the lookup order (log, log.json, log.md, log.txt, others by
# character code; out.txt is not one); the cut to 20 lines and 1 KiB at a whole line; a last line over 1 KiB. Files made in X are removed. Exit 0 passes; 1 a rule broke.
fail() { echo "log: $1" >&2; exit 1; }
x() { aos req "$AOS_OBJ" "$@"; }
x state >/dev/null 2>&1 || fail "probe: state does not exit 0"
export LC_ALL=C
set -- "$AOS_OBJ"/log "$AOS_OBJ"/log.*; f=; for c in "$@"; do [ -f "$c" ] && { f=$c; break; }; done
mk=()   # what we made
trap 'rm -f "${mk[@]}"' EXIT
trap 'exit 1' INT TERM
if [ -n "$f" ]; then
  tag=lg$$a
  x holder say "$tag" >/dev/null 2>&1 || exit 0
  sleep 0.2; grep -q "$tag" "$f" || fail "a line the proc wrote is not in $f"
  x log | tail -n 1 | grep -q "$tag" || fail "the last line of X log is not the last line of the file"
  : > "$f"
  x log >/dev/null || fail "X log exits non-zero on an empty log"
  tag=lg$$b; x holder say "$tag" >/dev/null || fail "say after truncation"
  sleep 0.2; [ -s "$f" ] && grep -q "$tag" "$f" || fail "after truncating to 0 the proc writes no more"
  grep -q "lg$$a" "$f" && fail "the old line came back after truncating"
  exit 0
fi
o=$(x log); rc=$?
{ [ $rc -ne 0 ] && [ -n "$o" ]; } || fail "no log file: X log exits $rc, stdout '$o'"
put() { mk+=("$AOS_OBJ/$1"); printf '%s\n' "$2" > "$AOS_OBJ/$1"; }
put out.txt other
x log >/dev/null 2>&1 && fail "out.txt was found as the log"
put log.2 two; put log.10 ten
[ "$(x log)" = ten ] || fail "log.10 does not come before log.2"
put log.txt txt;  [ "$(x log)" = txt ] || fail "log.txt does not come before log.10"
put log.md md;    [ "$(x log)" = md ] || fail "log.md does not come before log.txt"
put log.json json; [ "$(x log)" = json ] || fail "log.json does not come before log.md"
put log plain;    [ "$(x log)" = plain ] || fail "log does not come before log.json"
rm -f "${mk[@]}"; mk=()
put log.txt ""; for i in $(seq 30); do echo "line $i" >> "$AOS_OBJ/log.txt"; done
o=$(x log); [ "$(printf '%s\n' "$o" | wc -l)" -eq 20 ] || fail "X log is not 20 lines"
[ "$(printf '%s\n' "$o" | head -n 1)" = "line 11" ] && [ "$(printf '%s\n' "$o" | tail -n 1)" = "line 30" ] || fail "X log is not the last 20 lines"
: > "$AOS_OBJ/log.txt"; for i in $(seq 30); do printf 'row %02d %s\n' "$i" "$(printf 'x%.0s' $(seq 90))" >> "$AOS_OBJ/log.txt"; done
o=$(x log); n=$(printf '%s\n' "$o" | wc -c)
[ "$n" -le 1025 ] && [ "$n" -gt 400 ] || fail "X log is $n bytes, over 1 KiB"
printf '%s\n' "$o" | head -n 1 | grep -q '^row [0-9][0-9] x*$' || fail "the cut at 1 KiB does not start at a whole line"
[ "$(printf '%s\n' "$o" | tail -n 1 | cut -c1-6)" = "row 30" ] || fail "the 1 KiB cut is not the end of the file"
{ printf 'start '; printf 'y%.0s' $(seq 3000); printf 'END\n'; } > "$AOS_OBJ/log.txt"
o=$(x log); [ "${#o}" -le 1024 ] && [ "${o: -3}" = END ] && [ "${o:0:6}" != start ] || fail "a last line over 1 KiB: not its last 1 KiB (${#o} bytes)"
exit 0
