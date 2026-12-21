#!/usr/bin/env bash
# from.sh: harness llm-from: an agent's llm line needs no --from: the llm kernel takes the caller from "agent" in stdin (--from wins; a bad "agent" is 2).
# Boots a root of its own at <work>/r with an llm kernel L (copy of src/llm: models fake and rec, rec = fake that also keeps its stdin) and an agent a.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init llm-from "$1" "$2"
rm -rf "$W"; mkdir -p "$W/src"
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s' "$3" | grep -Eq "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
printf '#!/bin/sh\ntee "%s/rec-in" | exec "%s/lib/llm/fake-llm" "$@"\n' "$W" "$H" > "$W/rec-llm"; chmod +x "$W/rec-llm"
cp -a "$H/src/llm/." "$W/src/"; ln -sf "$H/lib/llm/kernel/llm-kernel" "$W/src/.exec"
cat > "$W/src/llm/conf.json" <<EOS
{"models": [{"name": "fake", "about": "fake", "llm": ["$H/lib/llm/fake-llm"]}, {"name": "rec", "about": "fake, keeps stdin", "llm": ["$W/rec-llm"]}], "presets": [
  {"name": "chore", "model": "fake", "args": [], "about": "for small chores"},
  {"name": "two", "model": ["fake", "rec"], "args": [], "about": "a\tb\nc"},
  {"name": "bare", "model": "rec", "args": []}
]}
EOS
out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R")
out=$(aos req "$R" kernel exec --name L --log L.log "$W/src" 2>&1) || die exec-L "$out"
L=$R/kernel/procs/L
for i in $(seq 100); do aos req "$L" llm status >/dev/null 2>&1 && break; sleep 0.1; done
out=$(aos req "$R" kernel exec --name a --log a.log "$H/src/fsm-text" 2>&1) || die exec-a "$out"
A=$R/kernel/procs/a
for i in $(seq 100); do aos req "$A" agent status >/dev/null 2>&1 && break; sleep 0.1; done
LEDGER=$L/llm/ledger/$(date -u +%F)
froms() { cat "$LEDGER" 2>/dev/null | python3 -c 'import json,sys; print(" ".join(str(json.loads(l)["from"]) for l in sys.stdin if l.strip()))'; }
call() {   # call STDIN ARGS...: one llm call by hand
  local s=$1; shift; printf '%s' "$s" | aos req "$L" llm call "$@" 2>&1; }
H1='"history": [{"role": "user", "text": "hello"}]'

# 1. an agent's line without --from: the ledger "from" is its endpoint, and the model behind did not get "agent" on to the upstream body
aos req "$A" agent llm set "$H/bin/aos" req "$L" llm call --model rec >/dev/null 2>&1 || die llm-set "$(aos req "$A" agent llm 2>&1)"
out=$(aos req "$A" agent ask hello 2>&1)
chk agent-answered 'echo: hello' "$out"
chk agent-ledger-from "^$A\$" "$(froms)"
chk agent-key-reaches-model '"agent": ?"'"$A"'"' "$(cat "$W/rec-in" 2>/dev/null)"
# 2. an old line with --from: still works; --from wins over "agent"
aos req "$A" agent llm set "$H/bin/aos" req "$L" llm call --model fake --from oldname >/dev/null 2>&1
out=$(aos req "$A" agent ask again 2>&1)
chk oldline-answered 'echo: again' "$out"
chk oldline-ledger-from "^$A oldname\$" "$(froms)"
# 3. no "agent", no --from: "-"
out=$(call "{$H1}" --model fake); rc=$?
chk plain-call 'echo: hello' "$out"
chk plain-ledger-from "^$A oldname -\$" "$(froms)"
out=$(call "{$H1, \"agent\": \"viaagent\"}" --model fake)
chk stdin-agent-ledger "^$A oldname - viaagent\$" "$(froms)"
out=$(call "{$H1, \"agent\": \"viaagent\"}" --model fake --from shell)
chk from-wins "^$A oldname - viaagent shell\$" "$(froms)"
# 4. a bad "agent" is a wrong call: 2, nothing in the ledger
n=$(wc -l < "$LEDGER")
LONG=$(python3 -c 'print("x" * 257)')
for v in 123 '"a b"' '""' "\"$LONG\"" null '["x"]'; do
  out=$(call "{$H1, \"agent\": $v}" --model fake)
  chk "bad-agent-${v:0:6}" '"agent" in stdin is a name' "$out"
done
out=$(printf '%s' "{$H1, \"agent\": 123}" | aos req "$L" llm call --model fake >/dev/null 2>&1; echo $?)
chk bad-agent-exit '^2$' "$out"
chk bad-agent-not-booked "^$n\$" "$(wc -l < "$LEDGER")"
# 5. a limit on "who" = the agent applies to its no-from call, not to others
echo '[{"cost": "calls", "who": "'"$A"'", "per": "run", "max": 0, "then": "refuse"}]' > "$L/llm/limits.json"
out=$(printf '%s' "{$H1, \"agent\": \"$A\"}" | aos req "$L" llm call --model fake >/dev/null 2>&1; echo $?)
chk limit-agent-refused '^5$' "$out"
out=$(printf '%s' "{$H1, \"agent\": \"someone\"}" | aos req "$L" llm call --model fake >/dev/null 2>&1; echo $?)
chk limit-other-passes '^0$' "$out"
out=$(printf '%s' "{$H1}" | aos req "$L" llm call --model fake --from "$A" >/dev/null 2>&1; echo $?)
chk limit-from-refused '^5$' "$out"
rm -f "$L/llm/limits.json"
# 6. compact's call carries "agent" too
aos req "$A" agent llm set "$H/bin/aos" req "$L" llm call --model rec >/dev/null 2>&1
aos req "$A" agent ext add compact >/dev/null 2>&1
aos req "$A" agent ask more >/dev/null 2>&1; aos req "$A" agent ask and more >/dev/null 2>&1
rm -f "$W/rec-in"
out=$(timeout 60 aos req "$A" agent compact -k 1 2>&1); rc=$?
chk compact-done '^0$' "$rc"
[ "$rc" = 0 ] || { aos req "$A" agent status; tail -5 "$R/kernel/procs/a/a.log"; tail -5 "$L/L.log"; } 2>&1 | sed 's/^/  | /'
chk compact-agent-key '"agent": ?"'"$A"'"' "$(cat "$W/rec-in" 2>/dev/null)"
chk compact-ledger-from "$A\$" "$(froms)"
# 7. --from with a blank is a wrong call (2, nothing booked, the hold buttons too); a button without --from records "-"; stdin nested too deep is 2
n=$(wc -l < "$LEDGER")
out=$(call "{$H1}" --model fake --from "a b"); chk from-blank-text 'no blanks' "$out"
out=$(printf '%s' "{$H1}" | aos req "$L" llm call --model fake --from "a b" >/dev/null 2>&1; echo $?); chk from-blank-exit '^2$' "$out"
chk from-blank-not-booked "^$n\$" "$(wc -l < "$LEDGER")"
out=$(aos req "$L" llm hold --from "a b" 2>&1; echo "rc=$?"); chk hold-blank-from 'no blanks.*rc=2' "$(echo $out)"
aos req "$L" llm hold nothing >/dev/null 2>&1
chk hold-who-dash '"who": ?"-"' "$(cat "$L/llm/hold.json" 2>/dev/null)"
out=$(aos req "$L" llm go 2>&1); chk go-who-dash 'by (-|unknown)' "$out"
deep=$(python3 -c 'print("[" * 1000000 + "]" * 1000000)')
out=$(printf '%s' "$deep" | aos req "$L" llm call --model fake 2>&1; echo "rc=${PIPESTATUS[1]}")
chk deep-stdin-2 'rc=2' "$out"
chk deep-stdin-text 'not JSON' "$out"
chk deep-stdin-not-booked "^$n\$" "$(wc -l < "$LEDGER")"
chk deep-stdin-still-up 'echo: hello' "$(call "{$H1}" --model fake)"

# 3. llm presets: a fourth column, the preset's about (TAB and newline become a space; none = empty)
want=$(printf 'chore\tfake\t\tfor small chores\ntwo\tfake,rec\t\ta b c\nbare\trec\t\t')
out=$(aos req "$L" llm presets)
chk presets-about '^ok$' "$( [ "$out" = "$want" ] && echo ok || printf '%s' "$out" )"
out=$(cat "$L/llm/presets")
chk presets-file-about '^ok$' "$( [ "$out" = "$want" ] && echo ok || printf '%s' "$out" )"
finish
