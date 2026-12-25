#!/usr/bin/env bash
# from.sh: harness llm-from: the caller of the llm kernel: "agent" in stdin when no --from (--from wins); a bad name is 2; 1 to 3840 bytes, a space allowed, whole in the log.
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
LONG=$(python3 -c 'print("x" * 3841)')
for v in 123 '"a\tb"' '""' "\"$LONG\"" null '["x"]'; do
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
# 7. --from with a TAB is a wrong call (2, nothing booked, the hold buttons too); a button without --from records "-"; stdin nested too deep is 2
n=$(wc -l < "$LEDGER")
TAB=$(printf 'a\tb')
out=$(call "{$H1}" --model fake --from "$TAB"); chk from-tab-text 'no TAB, newline.*has a TAB' "$out"
out=$(printf '%s' "{$H1}" | aos req "$L" llm call --model fake --from "$TAB" >/dev/null 2>&1; echo $?); chk from-tab-exit '^2$' "$out"
chk from-tab-not-booked "^$n\$" "$(wc -l < "$LEDGER")"
out=$(aos req "$L" llm hold --from "$TAB" 2>&1; echo "rc=$?"); chk hold-tab-from 'no TAB, newline.*rc=2' "$(echo $out)"
aos req "$L" llm hold nothing >/dev/null 2>&1
chk hold-who-dash '"who": ?"-"' "$(cat "$L/llm/hold.json" 2>/dev/null)"
out=$(aos req "$L" llm go 2>&1); chk go-who-dash 'by (-|unknown)' "$out"
deep=$(python3 -c 'print("[" * 1000000 + "]" * 1000000)')
out=$(printf '%s' "$deep" | aos req "$L" llm call --model fake 2>&1; echo "rc=${PIPESTATUS[1]}")
chk deep-stdin-2 'rc=2' "$out"
chk deep-stdin-text 'not JSON' "$out"
chk deep-stdin-not-booked "^$n\$" "$(wc -l < "$LEDGER")"
chk deep-stdin-still-up 'echo: hello' "$(call "{$H1}" --model fake)"

# 8. the name: 1 to 3840 bytes, a space may be in it, shown whole where a caller is told apart
last() { tail -1 "$LEDGER" | python3 -I -c 'import json,sys; print(json.loads(sys.stdin.read())["from"])'; }
rep() { python3 -I -c 'import sys; print(sys.argv[1] * int(sys.argv[2]), end="")' "$1" "$2"; }
same() { [ "$2" = "$3" ] && chk "$1" '^ok$' ok || chk "$1" '^ok$' "want ${2:0:120}... (${#2}) got ${3:0:300}"; }
N300=/$(rep d 299)
call "{$H1}" --model fake --from "$N300" >/dev/null; same long-ledger "$N300" "$(last)"
call "{$H1, \"agent\": \"$N300/agent\"}" --model fake >/dev/null; same long-agent-ledger "$N300/agent" "$(last)"
same long-tokens "$N300" "$(aos req "$L" llm tokens 2>&1 | awk -F'\t' -v n="$N300" '$2 == n {print $2}')"
aos req "$L" llm hold >/dev/null 2>&1
printf '%s' "{$H1}" | timeout 30 aos req "$L" llm call --model fake --from "$N300" >/dev/null 2>&1 & BG=$!
for i in $(seq 100); do aos req "$L" llm queue 2>/dev/null | grep -q 'waiting 1' && break; sleep 0.1; done
same long-queue-row "$N300" "$(aos req "$L" llm queue 2>&1 | awk -F'\t' 'NR == 2 {print $5}')"
aos req "$L" llm go >/dev/null 2>&1; wait $BG
SP='/home/u/My Agents/a b'
out=$(call "{$H1}" --model fake --from "$SP"); chk space-passes 'echo: hello' "$out"
same space-ledger "$SP" "$(last)"
same space-tokens-fields "5 $SP" "$(aos req "$L" llm tokens 2>&1 | awk -F'\t' -v n="$SP" '$2 == n {print NF " " $2}')"
printf '[{"cost": "calls", "who": "%s", "per": "run", "max": 0, "then": "refuse"}]\n' "$SP" > "$L/llm/limits.json"
out=$(printf '%s' "{$H1, \"agent\": \"$SP\"}" | aos req "$L" llm call --model fake >/dev/null 2>&1; echo $?); chk space-limit-refused '^5$' "$out"
rm -f "$L/llm/limits.json"
MAX=$(rep x 3840); OVER=${MAX}x; WIDE=$(rep あ 1281)
call "{$H1}" --model fake --from "$MAX" >/dev/null; same max-passes "$MAX" "$(last)"
n=$(wc -l < "$LEDGER")
out=$(call "{$H1}" --model fake --from "$OVER"); chk over-call '3840 bytes.*3841 bytes' "$out"
out=$(call "{$H1, \"agent\": \"$OVER\"}" --model fake); chk over-agent '"agent" in stdin.*3840 bytes.*3841 bytes' "$out"
out=$(aos req "$L" llm hold --from "$OVER" 2>&1; echo "rc=$?"); chk over-hold '3840 bytes.*3841 bytes.*rc=2' "$(echo $out)"
out=$(call "{$H1}" --model fake --from "$WIDE"); chk wide-call '3840 bytes.*3843 bytes' "$out"
out=$(aos req "$L" llm hold --from "$WIDE" 2>&1; echo "rc=$?"); chk wide-hold '3840 bytes.*3843 bytes.*rc=2' "$(echo $out)"
NL=$(printf 'a\nb')
out=$(call "{$H1}" --model fake --from "$NL"); chk newline-call 'has a newline' "$out"
out=$(call "{$H1, \"agent\": \"a\\nb\"}" --model fake); chk newline-agent 'has a newline' "$out"
out=$(aos req "$L" llm hold --from "$NL" 2>&1; echo "rc=$?"); chk newline-hold 'has a newline.*rc=2' "$(echo $out)"
chk wrong-names-not-booked "^$n\$" "$(wc -l < "$LEDGER")"
# 9. siblings that differ only in the last word: whole in the log, the end in llm queue's first line
BASE=/srv/$(rep deep/ 24)agents
for w in alpha omega; do
  aos req "$L" llm hold --from "$BASE/$w" >/dev/null 2>&1
  chk "queue-first-line-$w" "held by \.\.\.[A-Za-z0-9/]*/agents/$w since" "$(aos req "$L" llm queue 2>&1 | head -1)"
  aos req "$L" llm go --from "$BASE/$w" >/dev/null 2>&1
  chk "log-hold-$w" 1 "$(grep -cF "hold by $BASE/$w until" "$L/L.log")"
  chk "log-go-$w" 1 "$(grep -cF "go by $BASE/$w (held by $BASE/$w since" "$L/L.log")"
done

# 3. llm presets: a fourth column, the preset's about (TAB and newline become a space; none = empty)
want=$(printf 'chore\tfake\t\tfor small chores\ntwo\tfake,rec\t\ta b c\nbare\trec\t\t')
out=$(aos req "$L" llm presets)
chk presets-about '^ok$' "$( [ "$out" = "$want" ] && echo ok || printf '%s' "$out" )"
out=$(cat "$L/llm/presets")
chk presets-file-about '^ok$' "$( [ "$out" = "$want" ] && echo ok || printf '%s' "$out" )"
finish
