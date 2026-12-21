#!/usr/bin/env bash
# p-decl.sh: checks the decl checker stops at its limit, judges by exit code, gives timeout_ms 0 1000 ms, rejects unresolved $ref up front, and times a `no use` line.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init decl "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
trap 'for f in "$W"/pid.*; do [ -e "$f" ] && kill "$(cat "$f")" 2>/dev/null; done; true' EXIT

# mk NAME JSON: a spec folder Y holding decl.json
mk() { mkdir -p "$W/$1"; printf '%s\n' "$2" > "$W/$1/decl.json"; }
# chk NAME: runs the checker on Y=NAME, sets OUT (stdout) and MS (wall ms)
chk() {
  local a b; a=$(date +%s%N)
  OUT=$("$DECL_CHECK" "$W" --spec "$W/$1" 2>&1)
  b=$(date +%s%N); MS=$(( (b - a) / 1000000 ))
}
# ck NAME COND-DESC TEST: pass when TEST (a shell condition string, evaluated here) is true
ck() { if eval "$3"; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  | %s (%s ms)\n' "$2" "$MS"; printf '%s\n' "$OUT" | sed 's/^/  | /'; fi; }

# F1: an inst command that ignores SIGTERM is stopped at the limit (2000 ms), not when it ends (6 s)
mk f1 '{"use_way":"stdin","requires": [["sh","-c","trap \"\" TERM; sleep 6; exit 0"]]}'
chk f1
ck f1-inst-ignores-term "timeout 2000ms, back within 4500 ms" '[ "$MS" -lt 4500 ] && printf "%s" "$OUT" | grep -q "timeout 2000ms"'

# F1: a shell require whose background child (own session) keeps the pipes open
mk f1s '{"use_way":"shell","requires":["setsid sleep 6 & echo $! > '"$W"'/pid.f1s; sleep 30"]}'
chk f1s
ck f1-shell-setsid-child "timeout 2000ms, back within 4500 ms" '[ "$MS" -lt 4500 ] && printf "%s" "$OUT" | grep -q "timeout 2000ms"'

# F2: exit 0 within the limit passes even if a background child holds stdout
mk f2 '{"use_way":"shell","requires":["sleep 5 & echo $! > '"$W"'/pid.f2; exit 0"]}'
chk f2
ck f2-exit0-with-bg-child "ok, back within 3500 ms" '[ "$MS" -lt 3500 ] && printf "%s" "$OUT" | grep -q "^ok.*exit 0"'

# F3: timeout_ms 0 is a limit of 1000 ms
mk f3 '{"use_way":"stdin","requires": [{"argv":["sh","-c","sleep 4; exit 0"],"timeout_ms":0}]}'
chk f3
ck f3-timeout-zero "timeout 1000ms, back within 3000 ms" '[ "$MS" -lt 3000 ] && printf "%s" "$OUT" | grep -q "timeout 1000ms"'

# F4: an unresolvable $ref in requires makes the file bad and nothing runs
rm -f "$W/ran"
mk f4 '{"use_way":"shell","requires":["touch '"$W"'/ran", {"$ref":"nope.json#/a"}]}'
chk f4
ck f4-bad-ref-runs-nothing "one 'bad file: bad \$ref' line, 1 bad, no require ran" \
  '[ ! -e "$W/ran" ] && [ "$(printf "%s\n" "$OUT" | grep -c "^fail")" = 1 ] \
   && printf "%s" "$OUT" | grep -q "^fail.decl.json.bad file: bad .ref" \
   && printf "%s" "$OUT" | grep -q "0 passed, 0 failed, 0 optional failed, 1 files, 1 bad"'

# F12: the `no use` line has a time field
mk f12 '{"use":"/nonexistent/aos-use","requires":[["x"]]}'
chk f12
ck f12-no-use-time "fail, where, no use: <use>, Nms" 'printf "%s" "$OUT" | grep -q "^fail.decl.json#/requires/0.no use: /nonexistent/aos-use.0ms$"'
finish
