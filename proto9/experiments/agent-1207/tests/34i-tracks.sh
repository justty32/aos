# tests/34i-tracks.sh: run.sh section 34i (12-12, user paragraphs 484-486, task 007 lua lib; line alt-tracks-1212): ./tracks-llm, an llm stand-in that answers from deterministic tracks in S/agent/tracks/ (draft extension tracks 0.1.0) -- on its own (priority and ties, weight 0, the pick file, when as a pattern and as a program, broken tracks, a weight written between two calls, plain text wrapped, a reply with calls as it is, a failed / slow / bad track and the next one, none left, an llm track and its exit 3, no or an empty tracks folder; random: a seed again gives the same, the proportions over seeds 1..2000, the seed in the log and --replay-seed), then in an agent of the kernel $K (two deterministic tracks and an llm track: fake-llm through a counting wrapper). Sourced by run.sh in order (uses $C, $K, $W, $ME, newagent); not a script of its own.
echo; echo "# 34i. tracks-llm: deterministic tracks with weights, an llm stand-in (user 12-12 paragraphs 484-486)"

exec < /dev/null
TR=$W/tr41; mkdir -p "$TR/X/agent"; TL=$ME/tracks-llm
# mk41 DIR NAME WEIGHT SH: a track NAME in the tracks folder DIR whose .exec is the shell line SH ("" = no weight file)
mk41() { mkdir -p "$1/$2"; [ -z "$3" ] || echo "$3" > "$1/$2/weight"; printf '#!/bin/sh\n%s\n' "$4" > "$1/$2/.exec"; chmod +x "$1/$2/.exec"; }
rq41() { printf '{"system": "s", "history": [{"role": "user", "text": "%s"}], "tools": [], "round": [{"id": "m1", "text": "%s"}]}' "$1" "$1"; }
# tl41 DIR TEXT [options]: one call of tracks-llm on the tracks folder DIR for the sentence TEXT, with X = $TR/X (its log)
tl41() { local d=$1 tx=$2; shift 2; IN=$(rq41 "$tx") x env AOS_AGENT_SELF="$TR/X" "$TL" --tracks "$d" "$@"; }
LOG41=$TR/X/agent/tracks.log
lastlog() { tail -1 "$LOG41" 2>/dev/null; }

# --- priority, ties, weight 0, the pick file ---
A=$TR/a; mk41 "$A" b 5 'echo b'; mk41 "$A" a 5 'echo a'; mk41 "$A" c 2 'echo c'
tl41 "$A" "anything"; t "34i.1 priority: the highest weight; a tie goes by name (a, b both 5) -> a; plain text wrapped as {text, calls: []}" 0 '^\{"text": "a", "calls": \[\]\}$'
c "34i.1 ... one log line in X/agent/tracks.log: pick=priority, the weights, -> a" grep -qE "^$TS tracks: call=1 pick=priority step=first round=\"anything\" tracks=a:5,b:5,c:2 usable=a,b,c -> a \(exit 0" "$LOG41"
x "$TL" --ls --tracks "$A"; c "34i.1 --ls: no pick file = priority; one line a track (name, weight, kind, when, step, problem)" \
  bash -c 'printf "%s\n" "$1" | grep -qx "pick: priority (no pick file)" && printf "%s\n" "$1" | grep -qx "c${2}2${2}exec${2}always${2}any${2}-"' _ "$OUT" "$TAB"
echo 0 > "$A/a/weight"
tl41 "$A" "anything"; t "34i.1 echo 0 > a/weight: taken at the next call (read afresh), a is off -> b" 0 '"text": "b"'
c "34i.1 ... the log says why a is out: weight 0" bash -c 'tail -1 "$1" | grep -qF "skipped=a(weight 0)"' _ "$LOG41"
echo 9 > "$A/c/weight"; tl41 "$A" "anything"; t "34i.1 echo 9 > c/weight -> c" 0 '"text": "c"'
echo priority > "$A/pick"; tl41 "$A" "anything"; t "34i.1 a pick file saying priority: the same" 0 '"text": "c"'
echo sometimes > "$A/pick"; tl41 "$A" "anything"; t "34i.1 a pick file saying something else: exit 2, says so" E2 'must be priority or random'
rm "$A/pick"

# --- when: a pattern, a program ---
B=$TR/b; mk41 "$B" low 1 'echo low'; mk41 "$B" go 5 'echo go'; echo '^go\b' > "$B/go/when"
tl41 "$B" "go now"; t "34i.2 when as a pattern: it matches this round's sentence -> go" 0 '"text": "go"'
tl41 "$B" "do not go"; t "34i.2 ... it does not match (re.search from the start: ^go) -> low" 0 '"text": "low"'
c "34i.2 ... the log: go(when: no match)" bash -c 'tail -1 "$1" | grep -qF "skipped=go(when: no match)"' _ "$LOG41"
mk41 "$B" prog 9 'echo prog'
printf '#!/bin/sh\ncat > /dev/null; [ -f %s/sleep ] && sleep 5; exit $(cat %s/when.rc)\n' "$TR" "$TR" > "$B/prog/when"; chmod +x "$B/prog/when"
echo 0 > "$TR/when.rc"; tl41 "$B" "x"; t "34i.2 when as a program: exit 0 -> usable (prog, weight 9)" 0 '"text": "prog"'
echo 1 > "$TR/when.rc"; tl41 "$B" "x"; t "34i.2 ... exit 1 -> not usable (low)" 0 '"text": "low"'
c "34i.2 ... the log: prog(when: exit 1)" bash -c 'tail -1 "$1" | grep -qF "prog(when: exit 1)"' _ "$LOG41"
echo 7 > "$TR/when.rc"; tl41 "$B" "x"; t "34i.2 ... exit 7 (an error) -> not usable, logged" 0 '"text": "low"'
c "34i.2 ... the log: prog(when error: exit 7)" bash -c 'tail -1 "$1" | grep -qF "prog(when error: exit 7)"' _ "$LOG41"
echo 0 > "$TR/when.rc"; touch "$TR/sleep"; T0=$(date +%s%N)
tl41 "$B" "x" --when-timeout 1; t "34i.2 ... over --when-timeout 1 -> killed, not usable, logged" 0 '"text": "low"'
c "34i.2 ... the log: prog(when error: timed out after 1 s); took under 4 s" bash -c 'tail -1 "$1" | grep -qF "prog(when error: timed out after 1 s)" && [ "$2" -lt 4000 ]' _ "$LOG41" "$(ms "$T0")"
rm "$TR/sleep"
mk41 "$B" second 50 'echo second'; echo first > "$B/second/when-step"
IN='{"system": "", "history": [{"role": "user", "text": "x"}, {"role": "assistant", "text": "", "calls": [{"id": "c1", "name": "echo", "args": {}}]}, {"role": "tool", "id": "c1", "text": "r"}], "tools": [], "round": [{"id": "m1", "text": "x"}]}' \
  x env AOS_AGENT_SELF="$TR/X" "$TL" --tracks "$B"
t "34i.2 when-step first: not usable at a later step (after tool results) -> prog" 0 '"text": "prog"'
c "34i.2 ... the log: step=later, second(when-step first, this is a later step)" bash -c 'tail -1 "$1" | grep -q "step=later.*second(when-step first, this is a later step)"' _ "$LOG41"
tl41 "$B" "x"; t "34i.2 ... usable at the first step -> second" 0 '"text": "second"'
rm -r "$B/second"

# --- broken tracks are left out ---
C4=$TR/c; mk41 "$C4" ok 1 'echo ok'; mkdir -p "$C4/badw" "$C4/none" "$C4/noexec" "$C4/.hidden"; echo many > "$C4/badw/weight"
printf '#!/bin/sh\necho noexec\n' > "$C4/noexec/.exec"; echo -1 > "$C4/none/weight"; echo stray > "$C4/afile"
mk41 "$C4" badre 9 'echo badre'; echo '(' > "$C4/badre/when"
tl41 "$C4" "x"; t "34i.3 broken tracks (a weight not a number, -1, .exec not executable, a bad pattern) are left out; the rest works" 0 '"text": "ok"'
c "34i.3 ... each is logged with why" bash -c 'l=$(tail -1 "$1"); for w in "badw(broken: weight is not" "none(broken: weight is not" "noexec(broken: .exec is not an executable file)" "badre(broken: when is not a valid regular expression"; do printf "%s" "$l" | grep -qF "$w" || exit 1; done' _ "$LOG41"
x "$TL" --ls --tracks "$C4"; c "34i.3 --ls shows them with the problem; .hidden and a plain file are not tracks" \
  bash -c 'printf "%s\n" "$1" | grep -q "^noexec.*\.exec is not an executable file" && ! printf "%s\n" "$1" | grep -qE "^(\.hidden|afile)"' _ "$OUT"
mkdir -p "$C4/neither"; echo 3 > "$C4/neither/weight"
x "$TL" --ls --tracks "$C4"; c "34i.3 ... a folder with neither .exec nor llm: no .exec and no llm" bash -c 'printf "%s\n" "$1" | grep -q "^neither.*no .exec and no llm"' _ "$OUT"

# --- replies: a JSON reply as it is; failures and the next one; none left ---
D=$TR/d; mk41 "$D" calls 9 'cat > /dev/null; echo '"'"'{"text": "", "calls": [{"id": "c1", "name": "echo", "args": {"text": "x"}}]}'"'"
tl41 "$D" "x"; t "34i.4 a {text, calls} JSON reply is given as it is" 0 '^\{"text": "", "calls": \[\{"id": "c1", "name": "echo", "args": \{"text": "x"\}\}\]\}$'
mk41 "$D" e1fail 30 'echo oops; exit 1'; mk41 "$D" e2slow 20 'sleep 5; echo slow'; mk41 "$D" e3bad 10 'echo "{not json"'
mk41 "$D" e4obj 9.5 'echo "{\"answer\": 1}"'
tl41 "$D" "x" --run-timeout 1; t "34i.4 failed (exit 1), too slow (--run-timeout 1), bad output ({ not JSON; an object without text/calls): each taken out, the next one -> calls" 0 '"name": "echo"'
c "34i.4 ... the log lists the failed ones in order with why, then -> calls" bash -c 'tail -1 "$1" | grep -qE "failed=e1fail\(exit 1, [0-9.]+ s: oops\) failed=e2slow\(timed out after 1 s\) failed=e3bad\(exit 0, [0-9.]+ s, output starts with \"\{\" but is not JSON: \{not json\) failed=e4obj\(exit 0, [0-9.]+ s, output is not a \{\"text\", \"calls\"\} reply: .*\) -> calls \(exit 0"' _ "$LOG41"
mk41 "$D" calls 9 'exit 4'; mkdir -p "$D/off"; echo 0 > "$D/off/weight"; echo 'echo x' > "$D/off/llm"
tl41 "$D" "x" --run-timeout 1; t "34i.4 none can answer: exit 1 (not 3), one line: every track and why" E1 '^error: tracks-llm: no track could answer \(pick=priority; tracks in .*\): off: not usable \(weight 0\); e1fail: failed \(exit 1.*\); e2slow: failed \(timed out after 1 s\); e3bad: failed .*; calls: failed \(exit 4, [0-9.]+ s\)$'
c "34i.4 ... the log: -> none (exit 1)" bash -c 'tail -1 "$1" | grep -q " -> none (exit 1)$"' _ "$LOG41"
c "34i.4 ... no empty reply on stdout" [ "$(printf '%s\n' "$OUT" | grep -c .)" = 1 ]

# --- an llm track ---
E=$TR/e; mkdir -p "$E/sub/tracks/model"; E=$E/sub/tracks
printf '#!/bin/sh\necho "$AOS_TRACK $*" >> %s/llm-calls\nexec "%s/fake-llm" "$@"\n' "$TR" "$ME" > "$TR/e/countllm"; chmod +x "$TR/e/countllm"
echo '../countllm --model m41' > "$E/model/llm"; echo 1 > "$E/model/weight"
mk41 "$E" never 5 'echo never'; echo '^never$' > "$E/never/when"
tl41 "$E" "how are you"; t "34i.5 an llm track: its line is run (relative: from the folder the tracks folder is in, S/agent/), stdin as it is -> fake-llm's answer" 0 '^\{"text": "echo: how are you"'
c "34i.5 ... it was called once with its arguments and AOS_TRACK" [ "$(cat "$TR/llm-calls")" = "model --model m41" ]
tl41 "$E" "park this"; t "34i.5 ... its exit 3 (taken, no answer yet) is passed on as it is, with its stdout" T '^fake-llm: taken, no answer yet \(park\)$'
c "34i.5 ... the log: -> model (exit 3, ..., passed on)" bash -c 'tail -1 "$1" | grep -q " -> model (exit 3, .* passed on)$"' _ "$LOG41"
tl41 "$E" "llmfail please"; t "34i.5 ... its exit 1 is a failure like any other: nothing else usable -> exit 1" E1 'model: failed \(exit 1, .*asked to fail'
x "$TL" --ls --tracks "$E"; c "34i.5 --ls: kind llm" bash -c 'printf "%s\n" "$1" | grep -qx "model${2}1${2}llm${2}always${2}any${2}-"' _ "$OUT" "$TAB"

# --- no tracks folder, an empty one ---
tl41 "$TR/nothere" "x"; t "34i.6 --tracks to no folder: exit 2, says so" E2 'tracks folder .*/nothere is not there'
IN=$(rq41 x) x "$TL"; t "34i.6 no --tracks and no tracks/ next to the path it was called by: exit 2, says what to do" E2 'no tracks folder: .* give --tracks DIR, or call tracks-llm through a link S/agent/tracks-llm'
mkdir -p "$TR/empty"; tl41 "$TR/empty" "x"; t "34i.6 an empty tracks folder: exit 2, says so" E2 'has no track in it'
c "34i.6 ... logged too (exit 2)" bash -c 'tail -1 "$1" | grep -q " -> none (exit 2: the tracks folder .* has no track in it)$"' _ "$LOG41"
mkdir -p "$TR/allbad/x"; tl41 "$TR/allbad" "x"; t "34i.6 only broken tracks: exit 2, each with why" E2 'no track in .* is well-formed: x: broken: no .exec and no llm'

# --- random ---
R=$TR/r; mk41 "$R" three 3 'echo three'; mk41 "$R" one 1 'echo one'; echo random > "$R/pick"
seq41() { local i s=; rm -f "$TR/X/agent/tracks.count"; for i in 1 2 3 4 5 6 7 8; do tl41 "$R" "x" --seed "$1"; s="$s$(printf '%s' "$OUT" | grep -o '"text": "[a-z]*"' | cut -d'"' -f4) "; done; echo "$s"; }
S1=$(seq41 1); S2=$(seq41 1)
c "34i.7 random, --seed 1: the same 8 picks again from call 1 ($S1)" [ "$S1" = "$S2" ]
c "34i.7 ... and they are the ones the seed gives (sha256 of \"1:<call>\", random.Random): three one three three three three one one" [ "$S1" = "three one three three three three one one " ]
c "34i.7 ... X/agent/tracks.count says 8" [ "$(cat "$TR/X/agent/tracks.count")" = 8 ]
c "34i.7 ... each log line has pick=random seed=<n>" bash -c 'tail -8 "$1" | grep -c "pick=random seed=[0-9]* " | grep -qx 8' _ "$LOG41"
SD=$(tail -1 "$LOG41" | grep -o 'seed=[0-9]*' | cut -d= -f2); GOT=$(tail -1 "$LOG41" | grep -o ' -> [a-z]*' | cut -c5-)
IN=$(rq41 x) x "$TL" --tracks "$R" --dry-run --replay-seed "$SD"
t "34i.7 --dry-run --replay-seed <the logged seed $SD>: the same track ($GOT), nothing run" 0 "^would pick: $GOT\$"
c "34i.7 ... it printed the seed and why" bash -c 'printf "%s\n" "$1" | grep -qx "pick: random seed=$2" && printf "%s\n" "$1" | grep -qx "three: usable (weight 3)"' _ "$OUT" "$SD"
rm -f "$TR/X/agent/tracks.count"; tl41 "$R" "x" --seed 5; N1=$(lastlog | grep -o 'seed=[0-9]*')
IN=$(rq41 x) x env AOS_AGENT_SELF="$TR/X" "$TL" --tracks "$R" --seed 5 --dry-run
c "34i.7 ... --seed 5 --dry-run: the seed of the next call (call 2), the count not moved" bash -c '[ "$(cat "$1")" = 1 ] && ! printf "%s\n" "$2" | grep -q "pick: random $3\$"' _ "$TR/X/agent/tracks.count" "$OUT" "$N1"
IN=$(rq41 x) x "$TL" --tracks "$R" --dry-run --replay-seed 1..2000
t "34i.7 weights 3:1 over the seeds 1..2000 (fixed, so always the same count): three about 1500" 0 '^seeds 1\.\.2000: one [0-9]+, three [0-9]+$'
N3=$(printf '%s' "$OUT" | sed 's/.*three //'); N1C=$(printf '%s' "$OUT" | sed 's/.*one \([0-9]*\),.*/\1/')
c "34i.7 ... three $N3, one $N1C: 1400..1600 and 400..600, adding up to 2000" bash -c '[ "$1" -ge 1400 ] && [ "$1" -le 1600 ] && [ "$2" -ge 400 ] && [ "$2" -le 600 ] && [ $(( $1 + $2 )) = 2000 ]' _ "$N3" "$N1C"
mk41 "$R" zz 2 'exit 1'
rm -f "$TR/X/agent/tracks.count"; SEEDN=
for n in $(seq 0 40); do IN=$(rq41 x) x env AOS_AGENT_SELF="$TR/X" "$TL" --tracks "$R" --seed "$n" --dry-run; [ "$(printf '%s\n' "$OUT" | sed -n 's/^would pick: //p')" = zz ] && { SEEDN=$n; break; }; done
O=$(printf '%s\n' "$OUT" | sed -n 's/^order: //p'); WANT=$(printf '%s\n' $O | grep -vx zz | head -1)
tl41 "$R" "x" --seed "${SEEDN:-0}"; t "34i.7 ... --seed $SEEDN, call 1 draws zz first: it fails, the next draw of the same seed ($WANT, order: $O) answers" 0 "\"text\": \"$WANT\""
c "34i.7 ... the log: failed=zz(exit 1 ...) -> $WANT" bash -c 'tail -1 "$1" | grep -q "failed=zz(exit 1, .*) -> $2 "' _ "$LOG41" "$WANT"
rm -r "$R/zz"

# --- in an agent ---
S41=$TR/S; mkdir -p "$S41/agent/tools" "$S41/agent/tracks"
ln -s "$ME/agent-src" "$S41/.exec"; echo '{"meta": "meta.json"}' > "$S41/.aosm"; echo '{"ext": ["agent"]}' > "$S41/meta.json"
echo '{"meta": "meta.json"}' > "$S41/agent/.aosm"; echo '{"ext": ["llm-self"]}' > "$S41/agent/meta.json"
ln -s "$ME/tracks-llm" "$S41/agent/tracks-llm"; echo tracks-llm > "$S41/agent/llm"; ln -s "$ME/tools/echo" "$S41/agent/tools/echo"
T41=$S41/agent/tracks
mk41 "$T41" greet 9 'cat > /dev/null; echo "greetings from the greet track"'; echo '^hi\b' > "$T41/greet/when"
mkdir -p "$T41/tooler"; echo 5 > "$T41/tooler/weight"; echo '^tool\b' > "$T41/tooler/when"
cat > "$T41/tooler/.exec" <<'EOF'
#!/bin/sh
# tooler: the first step calls the tool echo; after its result, answers with it (AOS_TRACK_STEP)
if [ "$AOS_TRACK_STEP" = first ]; then cat > /dev/null; echo '{"text": "", "calls": [{"id": "t1", "name": "echo", "args": {"text": "from the track"}}]}'; exit 0; fi
python3 -c 'import json, sys; h = json.load(sys.stdin)["history"]; print("the tool said: " + [e["text"] for e in h if e["role"] == "tool"][-1])'
EOF
chmod +x "$T41/tooler/.exec"
mkdir -p "$T41/llm"; echo 1 > "$T41/llm/weight"; echo '../countllm' > "$T41/llm/llm"      # from S/agent/: S/countllm
printf '#!/bin/sh\necho "$AOS_TRACK" >> %s/agent-llm-calls\nexec "%s/fake-llm" "$@"\n' "$TR" "$ME" > "$S41/countllm"; chmod +x "$S41/countllm"
: > "$TR/agent-llm-calls"
newagent "$S41"; X41=$P; XL=$X41/agent/tracks.log
c "34i.8 an agent whose agent/llm is tracks-llm (a link S/agent/tracks-llm, llm-self) is up" waitfor '[ -S "$X41/.sock" ]'
xt "34i.8 ask 'hi there': the greet track answers" 0 '^greetings from the greet track$' "$C" "$X41" agent ask 'hi there'
c "34i.8 ... X/agent/tracks.log: -> greet; fake-llm not called" bash -c 'tail -1 "$1" | grep -q "pick=priority step=first round=\"hi there\".* -> greet (exit 0" && [ ! -s "$2" ]' _ "$XL" "$TR/agent-llm-calls"
xt "34i.8 ask 'tool please': the tooler track calls echo, then answers with its result (the whole round)" 0 '^the tool said: from the track$' "$C" "$X41" agent ask 'tool please'
c "34i.8 ... two log lines: step=first -> tooler, step=later -> tooler; fake-llm still not called" bash -c 'tail -2 "$1" | head -1 | grep -q "step=first round=\"tool please\".* -> tooler" && tail -1 "$1" | grep -q "step=later round=\"tool please\".* -> tooler" && [ ! -s "$2" ]' _ "$XL" "$TR/agent-llm-calls"
xt "34i.8 ask 'what is up': no when matches but the llm track (always) -> fake-llm" 0 '^echo: what is up$' "$C" "$X41" agent ask 'what is up'
c "34i.8 ... fake-llm called once (AOS_TRACK=llm); the log: greet(when: no match),tooler(when: no match) -> llm" bash -c '[ "$(cat "$2")" = llm ] && tail -1 "$1" | grep -q "usable=llm skipped=greet(when: no match),tooler(when: no match) -> llm (exit 0"' _ "$XL" "$TR/agent-llm-calls"
x "$C" "$X41" agent history ls -a -j
c "34i.8 the history's assistant entries are the tracks' outputs (and the tooler's call)" python3 -c 'import json, sys
L = [json.loads(l) for l in sys.argv[1].splitlines() if l.strip()]
a = [e.get("text") for e in L if e.get("role") == "assistant"]
c = [x.get("name") for e in L for x in e.get("calls") or []]
sys.exit(0 if a == ["greetings from the greet track", "", "the tool said: from the track", "echo: what is up"] and c == ["echo"] else print(a, c) or 1)' "$OUT"
echo 0 > "$T41/greet/weight"
xt "34i.8 echo 0 > S/agent/tracks/greet/weight: the running agent's next call goes by it -> llm" 0 '^echo: hi again$' "$C" "$X41" agent ask 'hi again'
c "34i.8 ... X/agent/tracks.count is 5 (one a call)" [ "$(cat "$X41/agent/tracks.count")" = 5 ]
x "$S41/agent/tracks-llm" --ls; c "34i.8 S/agent/tracks-llm --ls finds S/agent/tracks/ by itself" bash -c 'printf "%s\n" "$1" | grep -qx "tracks: $2" && printf "%s\n" "$1" | grep -qx "greet${3}0${3}exec${3}re ^hi\\\\b${3}any${3}-"' _ "$OUT" "$T41" "$TAB"
