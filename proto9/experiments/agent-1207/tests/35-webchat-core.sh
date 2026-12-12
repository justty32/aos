# tests/35-webchat-core.sh: run-webchat.sh section 35 (line p9-wca-1210 step 1: the webchat proc's core, webchat interface 0.1.0 rules 1-10 against tests/fake-page): offline, new, send, the same conversation again, ls, forget, limit, queue, a start again, the log, exit codes 0, 1, 2, 4. Sourced by run-webchat.sh. Not a script of its own.
echo; echo "# 35. the webchat proc's core (webchat interface 0.1.0)"
S35=$W/s35; wcsrc "$S35" '{"port": 0, "limit": 50, "running": 1, "gap": 0, "timeout": 30, "features": ["rm"], "gone": 3}'
wcup "$S35"; W35=$WC
xt "35.1 started with no tab: webchat status, line 1 offline (rule 10)" 0 '^offline$' "$C" "$WC" webchat status
c "35.1 ... the same as the file W/webchat/status (its second line says why)" bash -c '[ "$("$0" "$1" webchat status)" = "$(cat "$1/webchat/status")" ] && [ "$(sed -n 2p "$1/webchat/status")" != "" ]' "$C" "$WC"
s0=$(date +%s%N); xt "35.2 offline: send -> 1 at once, not queued (rule 8)" 1 "^webchat $WC: offline" "$C" "$WC" webchat send hello
c "35.2 ... within 1 s" [ "$(ms "$s0")" -lt 1000 ]
fpup fp35
c "35.3 a fake page polling: status idle" waitfor '[ "$(st1)" = idle ]' 100
xt "35.4 new -> c1 (rule 2: the last line is the id)" 0 '^c1$' "$C" "$WC" webchat new
xt "35.4 ... new again -> c2 (numbered on)" 0 '^c2$' "$C" "$WC" webchat new
IN='你好，這是第一句' xt "35.5 send --conv c1, Chinese on stdin -> 0, the answer is turn 1" 0 '^turn 1 on p[0-9]+: you said 8 chars, ends 你好，這是第一句$' "$C" "$WC" webchat send --conv c1
PG1=$(printf '%s' "$OUT" | grep -o 'on p[0-9]*' | cut -d' ' -f2)
IN='second line' xt "35.6 the same conversation again -> turn 2" 0 '^turn 2 on ' "$C" "$WC" webchat send --conv c1
c "35.6 ... on the same page conversation (the page remembers what came before)" [ "$(printf '%s' "$OUT" | grep -o 'on p[0-9]*' | cut -d' ' -f2)" = "$PG1" ]
IN='new one' xt "35.7 no --conv -> 0, a new conversation" 0 '^turn 1 on ' "$C" "$WC" webchat send
IN='json please' xt "35.7 ... -j: one JSON line {\"conv\", \"text\"}" 0 '' "$C" "$WC" webchat send -j
c "35.7 ... conv is c4 (c3 was the one before), text the answer" python3 -c 'import json,sys; d=json.loads(sys.argv[1]); assert d["conv"] == "c4" and d["text"].startswith("turn 1 on "), d' "$OUT"
xt "35.8 words on argv: send --conv c1 你好 世界 sends \"你好 世界\"" 0 'turn 3 on .*: you said 5 chars, ends 你好 世界$' "$C" "$WC" webchat send --conv c1 你好 世界
xt "35.8 ... -- -x sends -x" 0 'you said 2 chars, ends -x$' "$C" "$WC" webchat send --conv c1 -- -x
N35=$(nconv)
xt "35.9 2: a flag it does not know" 2 "^webchat $WC: unknown flag \"--nope\"" "$C" "$WC" webchat send --nope hi
IN='   ' xt "35.9 2: an empty message" 2 'the message is empty' "$C" "$WC" webchat send --conv c1
IN=$(printf 'a%.0s' $(seq 51)) xt "35.9 2: 51 units over the limit of 50" 2 'is 51 characters, over the limit of 50' "$C" "$WC" webchat send --conv c1
IN="$(printf 'a%.0s' $(seq 49))😀" xt "35.9 ... 49 + one emoji (2 UTF-16 units) = 51 -> 2" 2 'is 51 characters' "$C" "$WC" webchat send --conv c1
IN="$(printf 'a%.0s' $(seq 48))😀" xt "35.9 ... 48 + one emoji = 50 -> sent" 0 'you said 50 chars' "$C" "$WC" webchat send --conv c1
xt "35.9 2: --conv c1 --model x (a conversation keeps its model)" 2 '--conv takes no --model' "$C" "$WC" webchat send --conv c1 --model x hi
xt "35.10 4: --conv c99 (W does not know it)" 4 "^webchat $WC: no conversation c99" "$C" "$WC" webchat send --conv c99 hi
echo gone > "$W/fp35.mode"
xt "35.10 ... the page says gone -> 4" 4 'not on the page' "$C" "$WC" webchat send --conv c2 hi
c "35.10 ... after which ls has no c2" bash -c '! "$0" "$1" webchat ls | cut -f1 | grep -qx c2' "$C" "$WC"
echo echo > "$W/fp35.mode"
xt "35.11 ls -> 0" 0 '' "$C" "$WC" webchat ls
c "35.11 ... five fields a line, TAB between (id, idle, opened, last, from)" bash -c 'printf "%s\n" "$0" | awk -F"\t" "NF != 5 {bad=1} END {exit bad}"' "$OUT"
c "35.11 ... c1: idle, times in proc rule 14's form" bash -c 'printf "%s\n" "$0" | grep -qE "^c1${1}idle${1}$2${1}$2${1}-\$"' "$OUT" "$TAB" "$TS"
"$C" "$WC" webchat new > /dev/null; x "$C" "$WC" webchat ls
c "35.11 ... a new one never sent to: field 4 is -" bash -c 'printf "%s\n" "$0" | tail -1 | cut -f4 | grep -qx -- -' "$OUT"
c "35.11 ... no page id (p<n>) anywhere in ls" bash -c '! printf "%s" "$0" | grep -q "p[0-9]"' "$OUT"
xt "35.11 ... ls -j: one JSON object a line" 0 '' "$C" "$WC" webchat ls -j
c "35.11 ... with id, state, opened, last, from; no page id" python3 -c 'import json,sys; L=[json.loads(l) for l in sys.argv[1].splitlines()]; assert L and all({"id","state","opened","last","from"} <= set(d) and "page" not in d for d in L); assert "p1" not in sys.argv[1]' "$OUT"
NEWID=$("$C" "$WC" webchat new)
xt "35.12 forget <a new one> -> 0" 0 '' "$C" "$WC" webchat forget "$NEWID"
c "35.12 ... ls has it no more" bash -c '! "$0" "$1" webchat ls | cut -f1 | grep -qx "$2"' "$C" "$WC" "$NEWID"
xt "35.12 ... forget c99 -> 4" 4 'no conversation c99' "$C" "$WC" webchat forget c99
xt "35.13 limit: the number set (50)" 0 '^50$' "$C" "$WC" webchat limit
c "35.13 ... the same as W/webchat/limit" [ "$(cat "$WC/webchat/limit")" = 50 ]
echo slow:3 > "$W/fp35.mode"
printf 'slow one' | "$C" "$WC" webchat send --conv c1 > "$W/q35a.out" 2>&1 & Q1=$!
waitfor '[ "$("$C" "$WC" webchat queue | head -1)" = "running 1/1 waiting 0" ]' 100
printf 'second waits' | "$C" "$WC" webchat send --from /q/two > "$W/q35b.out" 2>&1 & Q2=$!
waitfor '[ "$("$C" "$WC" webchat queue | head -1)" = "running 1/1 waiting 1" ]' 100
x "$C" "$WC" webchat queue
t "35.14 queue while the page is slow: running 1/1 waiting 1 (rule 8)" 0 '^running 1/1 waiting 1$'
c "35.14 ... then one line each, four fields: running TAB s TAB c1 TAB -, waiting TAB s TAB - TAB /q/two" bash -c 'printf "%s\n" "$0" | sed -n 2p | grep -qE "^running${1}[0-9]+${1}c1${1}-\$" && printf "%s\n" "$0" | sed -n 3p | grep -qE "^waiting${1}[0-9]+${1}-${1}/q/two\$"' "$OUT" "$TAB"
xt "35.14 ... status busy" 0 '^busy$' "$C" "$WC" webchat status
c "35.14 ... ls shows c1 busy" bash -c '"$0" "$1" webchat ls | grep -qE "^c1${2}busy${2}"' "$C" "$WC" "$TAB"
wait "$Q1" "$Q2"; echo echo > "$W/fp35.mode"
N35B=$(nconv); NEXT35=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["next"])' "$WC/webchat/convs.json")
ID35=$(basename "$WC"); wcstop
c "35.15 stopped: W/webchat/status is gone (rule 10)" [ ! -e "$WC/webchat/status" ]
wcstart "$ID35"
c "35.15 started again: ls has the same conversations" waitfor '[ "$(nconv)" = "$N35B" ]' 100
waitfor '[ "$(st1)" = idle ]' 200
IN='after restart' xt "35.15 ... c1 goes on in the same page conversation" 0 "^turn [0-9]+ on $PG1:" "$C" "$WC" webchat send --conv c1
xt "35.15 ... a new id is numbered on" 0 "^c$NEXT35\$" "$C" "$WC" webchat new
c "35.16 W/log: one line a send (<time> webchat: send <id> from <name> <n> chars -> <rc> in <s> s)" grep -qE "^$TS webchat: send c1 from - 13 chars -> 0 in [0-9.]+ s\$" "$WC/log"
# the scratch folder's path is taken out of W/log before it is looked at: mktemp's random suffix (wc-...-XXXX) can hold
# "p<digits>" (e.g. xRp5) and look like a page id of fake-page (p1, p2, ...) where the log names a path (12-12)
c "35.16 ... no message, answer or page id in W/log" bash -c '! sed "s#$1##g" "$0/log" | grep -q -e 第一句 -e "after restart" -e "turn [0-9]" -e "p[0-9][0-9]*\\b"' "$WC" "$W"
xt "35.17 a webchat call it does not know -> 2, nothing done" 2 "^webchat $WC: unknown call \"webchat nosuch\"" "$C" "$WC" webchat nosuch
c "35.17 ... the stderr of webchat calls is empty" bash -c '[ -z "$("$0" "$1" webchat ls 2>&1 >/dev/null)" ] && [ -z "$(printf x | "$0" "$1" webchat send --nope 2>&1 >/dev/null)" ]' "$C" "$WC"
N35=$(nconv)
echo notsent > "$W/fp35.mode"
IN='not kept' xt "35.18 no --conv and 1 (the page took nothing) -> no id left" 1 '' "$C" "$WC" webchat send
IN='' xt "35.18 ... and 2 -> no id left" 2 '' "$C" "$WC" webchat send
c "35.18 ... ls has as many as before" [ "$(nconv)" = "$N35" ]
echo echo > "$W/fp35.mode"
