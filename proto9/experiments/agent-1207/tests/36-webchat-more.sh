# tests/36-webchat-more.sh: run-webchat.sh section 36 (line p9-wca-1210 step 2; sessions since line p9-wca-1214 step 1: the rest of the webchat proc, webchat interface 0.2.0 draft rules 4-8 and 11 against tests/fake-page): rm, features, -t and the queue, the page's codes sent, notsent, human, a tab that vanishes, the caller hanging up, stop, running, gap, max_sends, --model and --effort, --from, and what the log leaves out. Sourced by run-webchat.sh. Not a script of its own.
echo; echo "# 36. the webchat proc, the rest (webchat interface 0.2.0 draft)"
# fl NAME EXPR: the events fake-page NAME logged are L (a list of dicts); true when EXPR holds
fl() { python3 -c 'import json,sys; L=[json.loads(l) for l in open(sys.argv[1]) if l.strip().endswith("}")]; sys.exit(0 if eval(sys.argv[2]) else 1)' "$W/$1.log" "$2"; }
# hangup SOCK ARGVLINE FLAGFILE: one call on the .sock (no stdin: its writing half shut at once), the connection closed when FLAGFILE is there (at most 40 s)
hangup() { python3 -c 'import os,socket,sys,time
c=socket.socket(socket.AF_UNIX); c.connect(sys.argv[1]); c.sendall(sys.argv[2].encode()+b"\n"); c.shutdown(socket.SHUT_WR)
t=time.time()
while not os.path.exists(sys.argv[3]) and time.time()-t<40: time.sleep(0.05)
c.close()' "$@"; }
runq() { "$C" "$WC" webchat queue | head -1; }       # line 1 of queue
lsids() { "$C" "$WC" webchat ls | cut -f1 | tr '\n' ' '; }

S36=$W/s36; wcsrc "$S36" '{"port": 0, "running": 1, "gap": 0, "timeout": 30, "features": ["rm", "model", "effort"], "gone": 3}'
wcup "$S36"; WA=$WC; fpup fp36 --vanish-for 4 --human-pause 3
waitfor '[ "$(st1)" = idle ]' 100

# ----- 1-4: rm -----
IN='one' xt "36.1 a session on the page (s1, --new) for rm" 0 'turn 1 on p[0-9]+' "$C" "$WC" webchat send --new
PG=$(pg)
xt "36.1 rm s1 -> 0" 0 '' "$C" "$WC" webchat rm s1
c "36.1 ... the page got op rm with the page's own id" fl fp36 "any(e['ev'] == 'job' and e['op'] == 'rm' and e['conv'] == '$PG' for e in L) and any(e['ev'] == 'rm' and e['conv'] == '$PG' for e in L)"
c "36.1 ... ls has no s1 any more" bash -c '! "$0" "$1" webchat ls | cut -f1 | grep -qx s1' "$C" "$WC"
xt "36.1 ... rm s1 again -> 4" 4 "^webchat $WC: no session s1" "$C" "$WC" webchat rm s1
nev() { python3 -c 'import json,sys; print(sum(1 for l in open(sys.argv[1]) if l.strip().endswith("}") and json.loads(l).get(sys.argv[2]) == sys.argv[3]))' "$W/fp36.log" "$1" "$2"; }       # nev KEY VALUE: how many events of fp36's log have KEY = VALUE
NRM=$(nev op rm); echo vanish:sent > "$W/fp36.mode"
xt "36.2 a send that went in, the page giving no id for it (the tab vanished after sent) -> 3" 3 'the tab went away' "$C" "$WC" webchat send --new hi SECRET36
echo echo > "$W/fp36.mode"; waitfor '[ "$(st1)" = idle ]' 200; S2=$(printf '%s\n' "$OUT" | tail -1)
xt "36.2 ... rm of it -> 1: W cannot take it off (the page gave no id)" 1 "the page gave no id for $S2" "$C" "$WC" webchat rm "$S2"
c "36.2 ... the page got no rm, and ls has it, stage rm-by-hand (rule 4)" bash -c '[ "$1" = "$2" ] && "$0" "$3" webchat ls | grep -qE "^$4${5}.*${5}rm-by-hand\$"' "$C" "$(nev op rm)" "$NRM" "$WC" "$S2" "$TAB"
"$C" "$WC" webchat forget "$S2" > /dev/null
S3=$(newses)
echo slow:3 > "$W/fp36.mode"
printf '%s' 'slow on s3' | "$C" "$WC" webchat send --session "$S3" > "$W/r36a.out" 2>&1 & Q1=$!
printf '%s' 'waits on s3' | "$C" "$WC" webchat send --session "$S3" > "$W/r36b.out" 2>&1 & Q2=$!
waitfor '[ "$(runq)" = "running 1/1 waiting 1" ]' 100
xt "36.3 rm $S3 while a send on it is on the page (and one waits) -> 1" 1 "^webchat $WC: $S3 is being sent to" "$C" "$WC" webchat rm "$S3"
c "36.3 ... not removed: ls still has $S3" bash -c '"$0" "$1" webchat ls | cut -f1 | grep -qx "$2"' "$C" "$WC" "$S3"
wait "$Q1" "$Q2"; echo notsent > "$W/fp36.mode"
xt "36.4 rm $S3 when the page says notsent -> 1" 1 "^webchat $WC: " "$C" "$WC" webchat rm "$S3"
c "36.4 ... W still knows $S3 (ls has it)" bash -c '"$0" "$1" webchat ls | cut -f1 | grep -qx "$2"' "$C" "$WC" "$S3"
echo echo > "$W/fp36.mode"
xt "36.4 ... and rm $S3 later works -> 0" 0 '' "$C" "$WC" webchat rm "$S3"
xt "36.5 features of this one: name TAB one sentence a line (rm, model, effort)" 0 '' "$C" "$WC" webchat features
c "36.5 ... three lines, two fields each" bash -c 'printf "%s\n" "$0" | awk -F"\t" "NF != 2 || \$2 == \"\" {bad=1} END {exit bad || NR != 3}"' "$OUT"

# ----- 6-9: -t, the page's codes, a tab that vanishes -----
S4=$(newses); echo slow:6 > "$W/fp36.mode"
xt "36.6 send -t 2 to a slow page -> 3" 3 'sent, but no whole answer' "$C" "$WC" webchat send --session "$S4" -t 2 hi SECRET36
c "36.6 ... the last line is the session's id" lastis "$S4"
c "36.6 ... the page was told to cancel" waitfor 'fl fp36 "any(e[\"ev\"] == \"beat-cancel\" for e in L)"' 100
echo slow:4 > "$W/fp36.mode"; waitfor '[ "$(runq)" = "running 0/1 waiting 0" ]' 100
printf '%s' 'slow' | "$C" "$WC" webchat send --session "$S4" -t 20 > "$W/r36c.out" 2>&1 & Q1=$!
waitfor '[ "$(runq)" = "running 1/1 waiting 0" ]' 100
xt "36.7 -t 1 while still waiting in line -> 1" 1 'still waiting in line; nothing sent' "$C" "$WC" webchat send --new -t 1 hi SECRET36
wait "$Q1"
echo sent > "$W/fp36.mode"; xt "36.8 the page says sent (it went wrong after the message) -> 3" 3 'sent, but no whole answer' "$C" "$WC" webchat send --session "$S4" hi SECRET36
echo notsent > "$W/fp36.mode"; xt "36.8 notsent -> 1" 1 '^webchat ' "$C" "$WC" webchat send --session "$S4" hi SECRET36
echo human > "$W/fp36.mode"; xt "36.8 human -> 5" 5 '^webchat ' "$C" "$WC" webchat send --session "$S4" hi SECRET36
echo echo > "$W/fp36.mode"
xt "36.8 ... status offline" 0 '^offline$' "$C" "$WC" webchat status
c "36.8 ... line 2 says why (a person is needed)" bash -c '"$0" "$1" webchat status | sed -n 2p | grep -q "a person is needed"' "$C" "$WC"
s0=$(date +%s%N); xt "36.8 ... send -> 5 at once" 5 '^webchat ' "$C" "$WC" webchat send --session "$S4" hi SECRET36
c "36.8 ... within 1 s" [ "$(ms "$s0")" -lt 1000 ]
c "36.8 ... the tab polling again: idle" waitfor '[ "$(st1)" = idle ]' 200
xt "36.8 ... and a send goes through" 0 '^turn ' "$C" "$WC" webchat send --session "$S4" hi SECRET36
echo vanish:sent > "$W/fp36.mode"; xt "36.9 the tab vanishes after sent -> 3" 3 'the tab went away' "$C" "$WC" webchat send --session "$S4" hi SECRET36
waitfor '[ "$(st1)" = idle ]' 200
echo vanish:typing > "$W/fp36.mode"; xt "36.9 ... after typing, before sent -> 1" 1 'nothing was sent' "$C" "$WC" webchat send --session "$S4" hi SECRET36
waitfor '[ "$(st1)" = idle ]' 200
echo vanish:opening > "$W/fp36.mode"; xt "36.9 ... while opening a page (-t 4: it left no quiet time to wait for) -> 1" 1 '^webchat ' "$C" "$WC" webchat send --session "$S4" -t 4 hi SECRET36
echo echo > "$W/fp36.mode"; waitfor '[ "$(st1)" = idle ]' 200

# ----- 15, 16: --model, --effort, --from -----
echo echo > "$W/fp36.mode"
IN='with model' xt "36.15 send --new --model m1 --effort e1 -> 0" 0 '^turn 1 on ' "$C" "$WC" webchat send --new --model m1 --effort e1
c "36.15 ... the job to the page carries model m1 and effort e1" fl fp36 "any(e['ev'] == 'job' and e.get('model') == 'm1' and e.get('effort') == 'e1' for e in L)"
CM=$(newses --model m2 --effort e2)
IN='again' x "$C" "$WC" webchat send --session "$CM"
c "36.15 ... a session opened with --model m2 --effort e2: its sends carry them too" fl fp36 "any(e['ev'] == 'job' and e.get('model') == 'm2' and e.get('effort') == 'e2' for e in L)"
echo slow:3 > "$W/fp36.mode"
printf '%s' 'from /a/b' | "$C" "$WC" webchat send --new --from /a/b > "$W/f36.out" 2>&1 & Q1=$!
waitfor '[ "$(runq)" = "running 1/1 waiting 0" ]' 100
waitfor '"$C" "$WC" webchat queue | sed -n 2p | cut -f3 | grep -q "^s"' 100; CF=$("$C" "$WC" webchat queue | sed -n 2p | cut -f3)
x "$C" "$WC" webchat queue
c "36.16 --from /a/b shows in queue (field 4)" bash -c 'printf "%s\n" "$0" | awk -F"\t" "NR > 1 && \$4 == \"/a/b\" {f=1} END {exit !f}"' "$OUT"
c "36.16 ... and in ls (field 5 of the session opened with it)" bash -c '"$0" "$1" webchat ls | awk -F"\t" -v id="$2" "\$1 == id && \$5 == \"/a/b\" {f=1} END {exit !f}"' "$C" "$WC" "$CF"
xt "36.16 a name with a blank (--from \"a b\") -> 2" 2 '^webchat ' "$C" "$WC" webchat send --from "a b" hi SECRET36
wait "$Q1"; echo echo > "$W/fp36.mode"
c "36.17 W/log of this W: no message, answer or page id" bash -c '! grep -q -e SECRET36 -e "with model" -e "slow on s3" -e "waits on s3" -e "turn [0-9]" -e "\bp[0-9][0-9]*\b" "$0/log"' "$WC"

# ----- 10: the caller hangs up -----
rm -f "$W/h36a" "$W/h36b"; CV=$(newses); CW=$(newses); echo slow:6 > "$W/fp36.mode"
hangup "$WC/.sock" "webchat send --session $CV on the page" "$W/h36a" & H1=$!
waitfor '[ "$(runq)" = "running 1/1 waiting 0" ]' 100
hangup "$WC/.sock" "webchat send --session $CW waiting" "$W/h36b" & H2=$!
waitfor '[ "$(runq)" = "running 1/1 waiting 1" ]' 100
touch "$W/h36b"
c "36.10 the caller of the waiting one hung up: it is gone from the queue" waitfor '[ "$(runq)" = "running 1/1 waiting 0" ]' 100
NC=$(nev ev beat-cancel)
touch "$W/h36a"
c "36.10 the caller of the one on the page hung up: the page was told to cancel" waitfor '[ "$(nev ev beat-cancel)" -gt "$NC" ]' 150
wait "$H1" "$H2"
c "36.10 ... and the queue is empty" waitfor '[ "$(runq)" = "running 0/1 waiting 0" ]' 100
echo echo > "$W/fp36.mode"; waitfor '[ "$(st1)" = idle ]' 200

# ----- 11: stop -----
CV=$(newses); CW=$(newses); echo slow:20 > "$W/fp36.mode"
( printf 'on the page' | "$C" "$WC" webchat send --session "$CV"; echo "rc=$?" ) > "$W/s36a.out" 2>&1 & Q1=$!
waitfor '[ "$(runq)" = "running 1/1 waiting 0" ]' 100
( printf 'in line' | "$C" "$WC" webchat send --session "$CW"; echo "rc=$?" ) > "$W/s36b.out" 2>&1 & Q2=$!
waitfor '[ "$(runq)" = "running 1/1 waiting 1" ]' 100
"$C" "$WC" ctl stop > /dev/null 2>&1
wait "$Q1" "$Q2"
c "36.11 stop: the send on the page ended with 3" grep -q '^rc=3$' "$W/s36a.out"
c "36.11 ... the one in line with 1, saying stopping" bash -c 'grep -q "^rc=1\$" "$0" && grep -q "^webchat .*stopping" "$0"' "$W/s36b.out"
c "36.11 ... W ended: no W/webchat/status" waitfor '[ ! -e "$WC/state" ] && [ ! -e "$WC/webchat/status" ]' 200
echo echo > "$W/fp36.mode"
c "36.17 ... and its W/log still holds none of the messages" bash -c '! grep -q -e "on the page" -e "in line" -e SECRET36 "$0/log"' "$WA"
kill "$FP" 2>/dev/null

# ----- 5, 12, 15: a W with no features, two at once -----
S36B=$W/s36b; wcsrc "$S36B" '{"port": 0, "running": 2, "gap": 0, "timeout": 30, "features": [], "gone": 3}'
wcup "$S36B"; WB=$WC; fpup fp36b --tabs 2 --slow 4
waitfor '[ "$(st1)" = idle ]' 100
CA=$(newses)
xt "36.5 no rm in features: rm -> 2, the text says there is none" 2 "^webchat $WC: this webchat proc has no rm" "$C" "$WC" webchat rm "$CA"
xt "36.5 ... features prints nothing, exit 0" 0 '' "$C" "$WC" webchat features
c "36.5 ... (empty)" [ -z "$OUT" ]
xt "36.15 no model in features: send --new --model m -> 2" 2 'has no model' "$C" "$WC" webchat send --new --model m hi SECRET36
xt "36.15 ... send --throwaway --effort e -> 2" 2 'has no effort' "$C" "$WC" webchat send --throwaway --effort e hi SECRET36
xt "36.15 models -> 2 (this version offers none)" 2 'has no models' "$C" "$WC" webchat models
CB=$(newses)
echo slow:3 > "$W/fp36b.mode"
printf '%s' a | "$C" "$WC" webchat send --session "$CA" > "$W/t36a.out" 2>&1 & Q1=$!
printf '%s' b | "$C" "$WC" webchat send --session "$CB" > "$W/t36b.out" 2>&1 & Q2=$!
c "36.12 running 2: two conversations at once, queue line 1 is running 2/2 waiting 0" waitfor '[ "$(runq)" = "running 2/2 waiting 0" ]' 100
wait "$Q1" "$Q2"
wcstop; kill "$FP" 2>/dev/null

# ----- 13, 14: gap 1, max_sends 3 -----
S36C=$W/s36c; wcsrc "$S36C" '{"port": 0, "running": 2, "gap": 1, "timeout": 30, "max_sends": 3, "features": ["rm"], "gone": 3}'
wcup "$S36C"; fpup fp36c
waitfor '[ "$(st1)" = idle ]' 100
printf '%s' a | "$C" "$WC" webchat send --from /g/a > "$W/g36a.out" 2>&1 & Q1=$!
printf '%s' b | "$C" "$WC" webchat send --from /g/b > "$W/g36b.out" 2>&1 & Q2=$!
wait "$Q1" "$Q2"; C1=$("$C" "$WC" webchat ls | awk -F'\t' '$5 == "/g/a" {print $1}')
c "36.13 gap 1: two sends at once, the page got them at least 1 s apart" fl fp36c "len([e for e in L if e['ev'] == 'job']) == 2 and [e for e in L if e['ev'] == 'job'][1]['t'] - [e for e in L if e['ev'] == 'job'][0]['t'] >= 0.98"
IN=c xt "36.14 max_sends 3: the third send -> 0" 0 '^turn ' "$C" "$WC" webchat send --session "$C1"
N36=$(nconv)
IN=d xt "36.14 ... the fourth -> 1, saying the send budget is used up" 1 'send budget used up' "$C" "$WC" webchat send --session "$C1"
xt "36.14 ... also without a flag -> 1" 1 'send budget used up' "$C" "$WC" webchat send hello
c "36.14 ... nothing left behind: ls has as many as before" [ "$(nconv)" = "$N36" ]
xt "36.14 ... ls works as before" 0 "^$C1$TAB" "$C" "$WC" webchat ls
xt "36.14 ... rm works as before" 0 '' "$C" "$WC" webchat rm "$C1"
xt "36.14 ... a bad call is still 2, not 1" 2 'empty' "$C" "$WC" webchat send --from /g/b
c "36.17 W/log of these: no message, answer or page id" bash -c '! grep -q -e "turn [0-9]" -e "\bp[0-9][0-9]*\b" "$0/log"' "$WC"
wcstop; kill "$FP" 2>/dev/null
