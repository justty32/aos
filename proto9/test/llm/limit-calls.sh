#!/usr/bin/env bash
# limit-calls.sh: harness llm-limit-calls: a limit on "calls" lets at most max calls be sent, this call counted in; a call never sent does not count.
# "Judging" in aos-spec/impl/std/limit; "When the llm kernel judges" in aos-spec/llm/kernel/impl.
# Boots a root of its own at <work>/r with an llm kernel L (copy of src/llm: models fake and fake2, 6 sent at once).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init llm-limit-calls "$1" "$2"
rm -rf "$W"; mkdir -p "$W/src" || exit 1
R=$W/r; L=$R/kernel/procs/L
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; fail=$((fail+1)); finish; exit 1; }
chk() {   # chk NAME WANT GOT (exact)
  if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf 'want: %s\ngot:  %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}

# The counting alone: an old line (no "sent") counts, a never-sent one does not, a call being sent counts until its line is written.
out=$(timeout 30s python3 -I - "$H" "$W/fixture" 2>&1 <<'PY'
import json, os, sys, threading
from types import SimpleNamespace
sys.dont_write_bytecode = True
H, W = sys.argv[1:3]
sys.path[:0] = [os.path.join(H, 'lib', 'llm', 'kernel'), os.path.join(H, 'lib', 'base')]
import aos_path  # noqa: F401
from llmklimit import Limits
from llmkpart import LLMPart
os.makedirs(os.path.join(W, 'ledger'))
line = {'t': '2026-01-01T00:00:00Z', 'from': 'a', 'preset': None, 'model': 'fake', 'in': None, 'out': None, 'sec': 0, 'rc': 5}
with open(os.path.join(W, 'ledger', '2026-01-01'), 'w', encoding='utf-8') as fh:
    fh.write(json.dumps(line) + '\n' + json.dumps(dict(line, sent=False)) + '\n')
rows = [{'cost': 'calls', 'who': 'all', 'per': 'total', 'max': 2, 'then': 'refuse'}]
for flying in (0, 1):
    v = Limits(W, lambda m, w: 0, unbooked=lambda m, w: flying).judge('fake', 'a', 1, rows=rows)
    print(v.action, v.line)
part = SimpleNamespace(cv=threading.Condition(), q=[{'state': s, 'model': 'fake', 'frm': 'a', 'booked': b}
                                                    for s, b in (('waiting', False), ('running', False), ('done', False), ('done', True))])
print(LLMPart.unbooked_count(part), LLMPart.unbooked_count(part, 'other'), LLMPart.unbooked_count(part, None, 'b'))
PY
)
chk 'old line counts, never-sent not, in flight does, booked not twice' 'pass 
refuse over limit 1 (calls all total): used 3, max 2
2 0 0' "$out"

cp -a "$H/src/llm/." "$W/src/"; ln -sf "$H/lib/llm/kernel/llm-kernel" "$W/src/.exec"
cat > "$W/src/llm/conf.json" <<EOS
{"limit": 6, "models": [{"name": "fake", "about": "fake", "llm": ["$H/lib/llm/fake-llm"], "flags": []},
  {"name": "fake2", "about": "fake too", "llm": ["$H/lib/llm/fake-llm"], "flags": []}], "presets": []}
EOS
out=$(timeout 30s aos-boot "$R" 2>&1) || die boot "$out"
out=$(timeout 30s aos req "$R" kernel exec --name L --log L.log "$W/src" 2>&1) || die exec-L "$out"
for i in $(seq 100); do timeout 2s aos req "$L" llm status >/dev/null 2>&1 && break; sleep 0.1; done
timeout 2s aos req "$L" llm status >/dev/null 2>&1 || die ready-L 'The llm kernel did not answer status.'

call() {   # call FROM [MODEL [TEXT]] -> the reply or the refusal line, exit code of llm call
  printf '{"history":[{"role":"user","text":"%s"}]}\n' "${3:-hello}" |
    timeout 30s aos req "$L" llm call --model "${2:-fake}" --from "$1" 2>&1
}
rcs() {    # rcs FROM[:MODEL]... -> the exit codes of those calls, in turn
  local x m s=
  for x in "$@"; do
    m=fake; case "$x" in *:*) m=${x#*:}; x=${x%%:*} ;; esac
    call "$x" "$m" >/dev/null; s="$s$? "
  done
  echo "${s% }"
}
limit() {  # limit WHO MAX [COST [THEN [MODEL]]]
  printf '[{"cost": "%s", "who": "%s", "per": "total", "max": %s, "then": "%s"%s}]\n' "${3:-calls}" "$1" "$2" "${4:-refuse}" \
    "${5:+, \"model\": \"$5\"}" > "$L/llm/limits.json"
}

limit three 3
chk 'max 3: three calls pass, the fourth is refused' '0 0 0 5' "$(rcs three three three three)"
out=$(call three)
case "$out" in *'over limit 1 (calls three total): used 4, max 3'*) got=yes ;; *) got=$out ;; esac
chk 'the refusal counts this call in' yes "$got"
out=$(timeout 30s aos req "$L" llm limit set 1 4 2>&1) || die limit-set "$out"
chk 'refused calls used nothing up: max 4 lets exactly one more' '0 5' "$(rcs three three)"
limit zero 0
chk 'max 0: the first is refused' 5 "$(rcs zero)"

limit par 3
pids=()
for i in 1 2 3 4 5 6; do call par fake 'slow 2' > "$W/par.$i" & pids+=($!); done
got=
for p in "${pids[@]}"; do wait "$p"; got="$got$?"$'\n'; done
chk 'six at once against max 3: three pass, three are refused' '0 0 0 5 5 5' "$(printf '%s' "$got" | sort | tr '\n' ' ' | sed 's/ $//')"

limit each 1
chk '"each": every caller has its own' '0 0 5 5' "$(rcs e1 e2 e1 e2)"
limit mo 1 calls refuse fake2
chk '"model": only that model'\''s calls count' '0 0 0 5 0' "$(rcs mo mo mo:fake2 mo:fake2 mo)"

warned() { grep -rhs -D skip 'warn: limit 1 (calls warn total)' "$R" | wc -l; }
limit warn 1 calls warn
chk 'warn, max 1: the first call passes' 0 "$(rcs warn)"
chk 'warn, max 1: nothing logged for the first' 0 "$(warned)"
chk 'warn, max 1: the second passes too' 0 "$(rcs warn)"
chk 'warn, max 1: the second is logged' 1 "$(warned)"

limit big 100 out
call big fake 'usage 1 5000' >/dev/null
chk 'out is judged on what was measured: a call that goes over passes' 0 "$?"
out=$(call big); rc=$?
case "$out" in *'used 5000, max 100'*) got=yes ;; *) got=$out ;; esac
chk 'out: the next is refused' '5 yes' "$rc $got"
finish
