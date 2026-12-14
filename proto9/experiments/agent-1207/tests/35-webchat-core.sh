# tests/35-webchat-core.sh: run-webchat.sh section 35 (line p9-wca-1210 step 1; sessions since line p9-wca-1214 step 1: the webchat proc's core, webchat interface 0.2.0 draft rules 1-10 against tests/fake-page): offline, send (no flag: the sender's current session; --session; --new), -j, ls with the stage, forget, limit, queue, a start again, the log, exit codes 0, 1, 2, 4; and newses, pg (helpers the later sections use). Sourced by run-webchat.sh. Not a script of its own.
echo; echo "# 35. the webchat proc's core (webchat interface 0.2.0 draft)"
# newses [FLAGS...]: send --new -j one short line to $WC (FLAGS as given) -> prints the new session's id
newses() { printf 'open' | "$C" "$WC" webchat send --new -j "$@" 2>/dev/null | python3 -c 'import json,sys; print(json.loads(sys.stdin.readline())["session"])' 2>/dev/null; }
pg() { printf '%s' "$OUT" | grep -o 'on p[0-9]*' | head -1 | cut -d' ' -f2; }      # the fake page's id in OUT
S35=$W/s35; wcsrc "$S35" '{"port": 0, "limit": 50, "running": 1, "gap": 0, "timeout": 30, "features": ["rm"], "gone": 3}'
wcup "$S35"; W35=$WC
xt "35.1 started with no tab: webchat status, line 1 offline (rule 10)" 0 '^offline$' "$C" "$WC" webchat status
c "35.1 ... the same as the file W/webchat/status (its second line says why)" bash -c '[ "$("$0" "$1" webchat status)" = "$(cat "$1/webchat/status")" ] && [ "$(sed -n 2p "$1/webchat/status")" != "" ]' "$C" "$WC"
s0=$(date +%s%N); xt "35.2 offline: send -> 1 at once, not queued (rule 8)" 1 "^webchat $WC: offline" "$C" "$WC" webchat send hello
c "35.2 ... within 1 s" [ "$(ms "$s0")" -lt 1000 ]
fpup fp35
c "35.3 a fake page polling: status idle" waitfor '[ "$(st1)" = idle ]' 100
IN='你好，這是第一句' xt "35.4 send, no flag, no --from: a new session, Chinese on stdin -> 0, turn 1" 0 '^turn 1 on p[0-9]+: you said 8 chars, ends 你好，這是第一句$' "$C" "$WC" webchat send
PG1=$(pg)
IN='second line' xt "35.4 ... no flag again: the sender's current session, turn 2 (rule 5)" 0 '^turn 2 on ' "$C" "$WC" webchat send
c "35.4 ... on the same page conversation (the page remembers what came before)" [ "$(pg)" = "$PG1" ]
IN='json please' xt "35.5 -j: one JSON line {\"session\", \"text\"}" 0 '' "$C" "$WC" webchat send -j
c "35.5 ... session is s1, text turn 3 of the same page" python3 -c 'import json,sys; d=json.loads(sys.argv[1]); assert d["session"] == "s1" and d["text"].startswith("turn 3 on " + sys.argv[2] + ":"), d' "$OUT" "$PG1"
IN='new one' xt "35.6 --new -> 0, turn 1 of a new session" 0 '^turn 1 on ' "$C" "$WC" webchat send --new
c "35.6 ... on another page conversation" [ "$(pg)" != "$PG1" ]
IN='back' xt "35.6 --session s1 -> turn 4 of the first one" 0 "^turn 4 on $PG1:" "$C" "$WC" webchat send --session s1
xt "35.8 words on argv: send --session s1 你好 世界 sends \"你好 世界\"" 0 'turn 5 on .*: you said 5 chars, ends 你好 世界$' "$C" "$WC" webchat send --session s1 你好 世界
xt "35.8 ... -- -x sends -x" 0 'you said 2 chars, ends -x$' "$C" "$WC" webchat send --session s1 -- -x
xt "35.9 2: a flag it does not know" 2 "^webchat $WC: unknown flag \"--nope\"" "$C" "$WC" webchat send --nope hi
xt "35.9 2: --conv (the old name) is not a flag any more" 2 'unknown flag "--conv"' "$C" "$WC" webchat send --conv s1 hi
IN='   ' xt "35.9 2: an empty message" 2 'the message is empty' "$C" "$WC" webchat send --session s1
IN=$(printf 'a%.0s' $(seq 51)) xt "35.9 2: 51 units over the limit of 50" 2 'is 51 characters, over the limit of 50' "$C" "$WC" webchat send --session s1
IN="$(printf 'a%.0s' $(seq 49))😀" xt "35.9 ... 49 + one emoji (2 UTF-16 units) = 51 -> 2" 2 'is 51 characters' "$C" "$WC" webchat send --session s1
IN="$(printf 'a%.0s' $(seq 48))😀" xt "35.9 ... 48 + one emoji = 50 -> sent" 0 'you said 50 chars' "$C" "$WC" webchat send --session s1
xt "35.9 2: --new and --throwaway together (at most one of the three)" 2 'at most one of --session, --new and --throwaway' "$C" "$WC" webchat send --new --throwaway hi
xt "35.10 4: --session s99 (W does not know it)" 4 "^webchat $WC: no session s99" "$C" "$WC" webchat send --session s99 hi
echo gone > "$W/fp35.mode"
xt "35.10 ... the page says gone -> 4" 4 'not on the page' "$C" "$WC" webchat send --session s2 hi
c "35.10 ... after which ls has no s2" bash -c '! "$0" "$1" webchat ls | cut -f1 | grep -qx s2' "$C" "$WC"
echo echo > "$W/fp35.mode"
xt "35.11 ls -> 0" 0 '' "$C" "$WC" webchat ls
c "35.11 ... six fields a line, TAB between (id, idle, opened, last, from, stage)" bash -c 'printf "%s\n" "$0" | awk -F"\t" "NF != 6 {bad=1} END {exit bad || NR == 0}"' "$OUT"
c "35.11 ... s1: idle, times in proc rule 14's form, from -, kept (the --new took its place, rule 13)" bash -c 'printf "%s\n" "$0" | grep -qE "^s1${1}idle${1}$2${1}$2${1}-${1}kept\$"' "$OUT" "$TAB" "$TS"
c "35.11 ... no page id (p<n>) anywhere in ls" bash -c '! printf "%s" "$0" | grep -q "p[0-9]"' "$OUT"
xt "35.11 ... ls -j: one JSON object a line" 0 '' "$C" "$WC" webchat ls -j
c "35.11 ... with id, state, opened, last, from, stage; no page id" python3 -c 'import json,sys; L=[json.loads(l) for l in sys.argv[1].splitlines()]; assert L and all({"id","state","opened","last","from","stage"} <= set(d) and "page" not in d for d in L); assert "p1" not in sys.argv[1]' "$OUT"
NEWID=$(newses)
c "35.12 (--new -j gave a new id: s3)" [ "$NEWID" = s3 ]
xt "35.12 forget s1 -> 0" 0 '' "$C" "$WC" webchat forget s1
c "35.12 ... ls has it no more" bash -c '! "$0" "$1" webchat ls | cut -f1 | grep -qx s1' "$C" "$WC"
xt "35.12 ... forget s99 -> 4" 4 'no session s99' "$C" "$WC" webchat forget s99
xt "35.13 limit: the number set (50)" 0 '^50$' "$C" "$WC" webchat limit
c "35.13 ... the same as W/webchat/limit" [ "$(cat "$WC/webchat/limit")" = 50 ]
echo slow:3 > "$W/fp35.mode"
printf 'slow one' | "$C" "$WC" webchat send --session s3 > "$W/q35a.out" 2>&1 & Q1=$!
waitfor '[ "$("$C" "$WC" webchat queue | head -1)" = "running 1/1 waiting 0" ]' 100
printf 'second waits' | "$C" "$WC" webchat send --from /q/two > "$W/q35b.out" 2>&1 & Q2=$!
waitfor '[ "$("$C" "$WC" webchat queue | head -1)" = "running 1/1 waiting 1" ]' 100
x "$C" "$WC" webchat queue
t "35.14 queue while the page is slow: running 1/1 waiting 1 (rule 8)" 0 '^running 1/1 waiting 1$'
c "35.14 ... then one line each, four fields: running TAB s TAB s3 TAB -, waiting TAB s TAB - TAB /q/two" bash -c 'printf "%s\n" "$0" | sed -n 2p | grep -qE "^running${1}[0-9]+${1}s3${1}-\$" && printf "%s\n" "$0" | sed -n 3p | grep -qE "^waiting${1}[0-9]+${1}-${1}/q/two\$"' "$OUT" "$TAB"
xt "35.14 ... status busy" 0 '^busy$' "$C" "$WC" webchat status
c "35.14 ... ls shows s3 busy" bash -c '"$0" "$1" webchat ls | grep -qE "^s3${2}busy${2}"' "$C" "$WC" "$TAB"
wait "$Q1" "$Q2"; echo echo > "$W/fp35.mode"
PG3=$(grep -o 'on p[0-9]*' "$W/q35a.out" | cut -d' ' -f2)
N35B=$(nconv); NEXT35=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["next"])' "$WC/webchat/sessions.json")
LS35=$("$C" "$WC" webchat ls | cut -f1,5,6)
ID35=$(basename "$WC"); wcstop
c "35.15 stopped: W/webchat/status is gone (rule 10)" [ ! -e "$WC/webchat/status" ]
wcstart "$ID35"
c "35.15 started again: ls has the same sessions" waitfor '[ "$(nconv)" = "$N35B" ]' 100
c "35.15 ... the same ids, names and stages" [ "$("$C" "$WC" webchat ls | cut -f1,5,6)" = "$LS35" ]
waitfor '[ "$(st1)" = idle ]' 200
IN='after restart' xt "35.15 ... s3 goes on in the same page conversation" 0 "^turn [0-9]+ on $PG3:" "$C" "$WC" webchat send --session s3
c "35.15 ... a new id is numbered on" [ "$(newses)" = "s$NEXT35" ]
c "35.16 W/log: one line a send (<time> webchat: send <id> from <name> <n> chars -> <rc> in <s> s)" grep -qE "^$TS webchat: send s3 from - 13 chars -> 0 in [0-9.]+ s\$" "$WC/log"
# the scratch folder's path is taken out of W/log before it is looked at: mktemp's random suffix (wc-...-XXXX) can hold
# "p<digits>" (e.g. xRp5) and look like a page id of fake-page (p1, p2, ...) where the log names a path (12-12)
c "35.16 ... no message, answer or page id in W/log" bash -c '! sed "s#$1##g" "$0/log" | grep -q -e 第一句 -e "after restart" -e "turn [0-9]" -e "p[0-9][0-9]*\\b"' "$WC" "$W"
xt "35.17 a webchat call it does not know -> 2, nothing done" 2 "^webchat $WC: unknown call \"webchat nosuch\"" "$C" "$WC" webchat nosuch
xt "35.17 ... webchat new is gone (send --new took its place) -> 2" 2 'unknown call "webchat new"' "$C" "$WC" webchat new
c "35.17 ... the stderr of webchat calls is empty" bash -c '[ -z "$("$0" "$1" webchat ls 2>&1 >/dev/null)" ] && [ -z "$(printf x | "$0" "$1" webchat send --nope 2>&1 >/dev/null)" ]' "$C" "$WC"
N35=$(nconv)
echo notsent > "$W/fp35.mode"
IN='not kept' xt "35.18 --new and 1 (the page took nothing) -> no id left" 1 '' "$C" "$WC" webchat send --new
IN='' xt "35.18 ... and 2 -> no id left" 2 '' "$C" "$WC" webchat send --new
c "35.18 ... ls has as many as before" [ "$(nconv)" = "$N35" ]
echo echo > "$W/fp35.mode"
