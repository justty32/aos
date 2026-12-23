#!/usr/bin/env bash
# p-reason.sh: checks that a stopped or parked round's reason in agent status keeps its head and its tail (short_reason).
# Boots a root of its own at <work>/r; the agents' llm is a script that exits 1 or 3 with a long text (no real model).
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init reason "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq -- "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
die() { echo "FAIL $1"; echo "$2" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }

# 1. short_reason at the edges
out=$(python3 -B - "$H/lib" <<'PY' 2>&1
import sys
sys.path.insert(0, sys.argv[1] + '/agent')
from agentbasetext import short_reason as s
a = 'H' * 400 + 'x' * 100 + 'T' * 300
print('at-limit', s(a) == a and len(a) == 800)
o = a[:400] + 'y' + a[400:]
print('over-limit', len(s(o)) == 800 and s(o) == o[:495] + ' ... ' + o[-300:])
c = s('START ' + 'z ' * 5000 + 'END')
print('long', len(c) <= 800 and c.startswith('START ') and c.endswith(' END'))
print('one-line', s('a\n\n b\t c\r\n') == 'a b c')
print('not-a-str', s(7) == '7')
PY
)
for n in at-limit over-limit long one-line not-a-str; do chk "$n" "^$n True$" "$out"; done

# 2. the status lines of an agent whose llm fails (waiting:) or parks (parked:)
for rc in 1 3; do
  cat > "$W/llm$rc" <<PY
#!/usr/bin/env python3
import sys
sys.stdin.read()
print("START-OF-REASON " + "filler " * 210 + "ADVICE-AT-END")
sys.exit($rc)
PY
  chmod +x "$W/llm$rc"
done
out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R")
line() {   # line EXIT-CODE PREFIX: a new agent on llm<code>, one message said -> its status line of that prefix
  local n P i l
  n=$(aos req "$R" kernel exec --log "a$1.log" "$H/src/fsm-text" 2>&1) || die exec "$n"
  P=$R/kernel/procs/$n
  for i in $(seq 100); do aos req "$P" agent status >/dev/null 2>&1 && break; sleep 0.1; done
  aos req "$P" agent llm set "$W/llm$1" >/dev/null 2>&1 || die llm-set "$P"
  aos req "$P" agent say hi >/dev/null 2>&1
  for i in $(seq 100); do l=$(aos req "$P" agent status 2>&1 | grep "^$2:") && break; sleep 0.1; done
  printf '%s\n' "$l"
}
for kind in "1 waiting" "3 parked"; do
  set -- $kind
  l=$(line "$1" "$2")
  chk "$2-head" "^$2: .*START-OF-REASON" "$l"
  chk "$2-tail" 'ADVICE-AT-END' "$l"
  chk "$2-cut" ' \.\.\. ' "$l"
  chk "$2-short" '^short$' "$([ -n "$l" ] && [ "${#l}" -le 1000 ] && echo short)"
done
finish
