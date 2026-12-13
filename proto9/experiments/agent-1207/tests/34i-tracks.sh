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
echo 0 > "$TR/when.rc"; touch "$TR/sleep"; T34I=$(date +%s%N)
tl41 "$B" "x" --when-timeout 1; t "34i.2 ... over --when-timeout 1 -> killed, not usable, logged" 0 '"text": "low"'
c "34i.2 ... the log: prog(when error: timed out after 1 s); took under 4 s" bash -c 'tail -1 "$1" | grep -qF "prog(when error: timed out after 1 s)" && [ "$2" -lt 4000 ]' _ "$LOG41" "$(ms "$T34I")"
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
echo '{"meta": "meta.json"}' > "$S41/agent/.aosm"; echo '{"ext": ["llm-self", "compact"]}' > "$S41/agent/meta.json"
ln -s "$ME/tracks-llm" "$S41/agent/tracks-llm"; echo 'tracks-llm --max-steps 5' > "$S41/agent/llm"; ln -s "$ME/tools/echo" "$S41/agent/tools/echo"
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
c "34i.8 ... two log lines: step=first -> tooler, step=later -> tooler; fake-llm still not called" bash -c 'tail -2 "$1" | head -1 | grep -q "step=first round=\"tool please\".* -> tooler" && tail -1 "$1" | grep -q "step=later steps=1 round=\"tool please\".* -> tooler" && [ ! -s "$2" ]' _ "$XL" "$TR/agent-llm-calls"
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

# --- a track that calls a tool every time: --max-steps (deterministic tracks only) ---
mkdir -p "$T41/loop"; echo 7 > "$T41/loop/weight"; echo '^loop\b' > "$T41/loop/when"
printf '#!/bin/sh\ncat > /dev/null; echo '"'"'{"text": "again", "calls": [{"id": "l1", "name": "echo", "args": {"text": "from loop"}}]}'"'"'\n' > "$T41/loop/.exec"; chmod +x "$T41/loop/.exec"
: > "$TR/agent-llm-calls"; T34I=$(date +%s%N)
xt "34i.9 a track that calls echo at every step (agent/llm: tracks-llm --max-steps 5): it stops being usable after 5 steps, the llm track ends the round" 0 '^tool results: from loop$' "$C" "$X41" agent ask 'loop now'
c "34i.9 ... in a few seconds ($(ms "$T34I") ms), not a loop" [ "$(ms "$T34I")" -lt 10000 ]
c "34i.9 ... the log: 5 calls -> loop, then loop(max steps: this round already made 5 tool-call steps (--max-steps 5)) -> llm" bash -c '[ "$(tail -6 "$1" | head -5 | grep -c " -> loop (exit 0")" = 5 ] && tail -1 "$1" | grep -q "step=later steps=5 .*loop(max steps: this round already made 5 tool-call steps (--max-steps 5)).* -> llm (exit 0"' _ "$XL"
S42=$TR/S42; mkdir -p "$S42/agent/tools" "$S42/agent/tracks"
ln -s "$ME/agent-src" "$S42/.exec"; cp "$S41/.aosm" "$S41/meta.json" "$S42/"; cp "$S41/agent/.aosm" "$S41/agent/meta.json" "$S42/agent/"
ln -s "$ME/tracks-llm" "$S42/agent/tracks-llm"; echo 'tracks-llm --max-steps 3' > "$S42/agent/llm"; ln -s "$ME/tools/echo" "$S42/agent/tools/echo"
cp -r "$T41/loop" "$S42/agent/tracks/"; mk41 "$S42/agent/tracks" plain 1 'cat > /dev/null; echo plain answer'; echo '^plain\b' > "$S42/agent/tracks/plain/when"
newagent "$S42"; X42=$P
c "34i.9 an agent with no llm track is up" waitfor '[ -S "$X42/.sock" ]'
xt "34i.9 ... ask 'plain one': the plain track" 0 '^plain answer$' "$C" "$X42" agent ask 'plain one'
xt "34i.9 ... ask 'plain two'" 0 '^plain answer$' "$C" "$X42" agent ask 'plain two'

# --- a call with no round (compact): llm tracks only ---
x "$C" "$X42" agent history ls -a -j; H42=$OUT
xt "34i.10 compact in an agent with no llm track: fails (1), says the call has no round and needs an llm track" E1 'no round \(e\.g\. a compact summary\): only an llm track can answer it.*plain: not usable \(no round\)' "$C" "$X42" agent compact -k 0
x "$C" "$X42" agent history ls -a -j; c "34i.10 ... the history as it was" [ "$OUT" = "$H42" ]
c "34i.10 ... the log: round=none, loop(no round), plain(no round) -> none (exit 1)" bash -c 'tail -1 "$1" | grep -q "round=none .*skipped=loop(no round),plain(no round) -> none (exit 1)$"' _ "$X42/agent/tracks.log"
T34I=$(date +%s%N)
xt "34i.10 ... ask 'loop again' there (--max-steps 3, no llm track): the round stops after 3 steps, ask ends (3) with why" T 'max steps: this round already made 3 tool-call steps' "$C" "$X42" agent ask 'loop again'
c "34i.10 ... at once ($(ms "$T34I") ms); the log says why" bash -c '[ "$2" -lt 10000 ] && tail -1 "$1" | grep -q "steps=3 .*loop(max steps: .* -> none (exit 1)$"' _ "$X42/agent/tracks.log" "$(ms "$T34I")"
: > "$TR/agent-llm-calls"
xt "34i.10 compact in the agent with an llm track (and greet, tooler, loop: no round): the llm track writes the summary" 0 '^compacted [0-9]+ entries into 1, kept [0-9]+$' "$C" "$X41" agent compact -k 2
c "34i.10 ... fake-llm wrote it (called once, AOS_TRACK=llm); the log: round=none, the deterministic ones (no round) -> llm" bash -c '[ "$(cat "$2")" = llm ] && tail -1 "$1" | grep -q "round=none .*loop(no round).*tooler(no round) -> llm (exit 0"' _ "$XL" "$TR/agent-llm-calls"
x "$C" "$X41" agent history ls -a -j; c "34i.10 ... the history starts with fake-llm's summary" bash -c 'printf "%s\n" "$1" | head -1 | grep -q "\"text\": \"(summary of [0-9]* earlier entries, .*)\\\\nsummary of [0-9]* entries: user:hi there / assistant:greetings from the greet track"' _ "$OUT"

# --- small files, weights, patterns, programs that linger, the log ---
F=$TR/f; mk41 "$F" ok 1 'cat > /dev/null; echo ok'
for n in fifo und neg big arab; do mk41 "$F" "$n" '' 'echo no'; done
mkfifo "$F/fifo/weight"; echo 1_0 > "$F/und/weight"; echo -0 > "$F/neg/weight"; echo 1e400 > "$F/big/weight"; printf '\331\243\n' > "$F/arab/weight"
mk41 "$F" half .5 'echo half'; mk41 "$F" sci 2e0 'echo sci'
T34I=$(date +%s%N); x "$TL" --ls --tracks "$F"
c "34i.11 a FIFO for a weight does not block (--ls in $(ms "$T34I") ms): weight is not a regular file" bash -c '[ "$2" -lt 3000 ] && printf "%s\n" "$1" | grep -q "^fifo.*weight is not a regular file"' _ "$OUT" "$(ms "$T34I")"
c "34i.11 weights: 1_0, -0, the Arabic-Indic 3 are not plain decimals; 1e400 is over 2^53; .5 and 2e0 are fine" bash -c 'for n in und neg arab; do printf "%s\n" "$1" | grep -q "^$n.*weight is not a plain decimal number" || exit 1; done; printf "%s\n" "$1" | grep -q "^big.*weight is over 2^53" && printf "%s\n" "$1" | grep -qx "half${2}0.5${2}exec${2}always${2}any${2}-" && printf "%s\n" "$1" | grep -qx "sci${2}2${2}exec${2}always${2}any${2}-"' _ "$OUT" "$TAB"
G=$TR/g; mk41 "$G" low 1 'cat > /dev/null; echo low'; mk41 "$G" evil 9 'echo evil'; echo '(a+)+$' > "$G/evil/when"
T34I=$(date +%s%N); tl41 "$G" "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaab" --when-timeout 1
t "34i.11 a pattern that runs away ((a+)+\$ on 40 a and a b) is stopped at --when-timeout 1: not usable -> low" 0 '"text": "low"'
c "34i.11 ... in $(ms "$T34I") ms; the log: evil(when error: the pattern ran over 1 s)" bash -c '[ "$2" -lt 4000 ] && tail -1 "$1" | grep -qF "evil(when error: the pattern ran over 1 s)"' _ "$LOG41" "$(ms "$T34I")"
SL1=7.1$$; SL2=8.2$$; SL3=8.3$$      # sleeps no other process on the machine has in its command line
H=$TR/h; mk41 "$H" bg 1 "cat > /dev/null; sleep $SL1 & echo hi"
T34I=$(date +%s%N); tl41 "$H" "x"
t "34i.11 a track that leaves 'sleep N &' on its stdout: done when it ends -> hi" 0 '"text": "hi"'
c "34i.11 ... at once ($(ms "$T34I") ms)" [ "$(ms "$T34I")" -lt 3000 ]
c "34i.11 ... and what it left is killed with its group" waitfor '! pgrep -f "sleep $SL1" > /dev/null' 20
mk41 "$H" bg 1 "cat > /dev/null; sleep $SL2; echo late"
printf '%s' "$(rq41 x)" | "$TL" --tracks "$H" > /dev/null 2>&1 & TP=$!; BG+=("$TP")
waitfor 'pgrep -f "sleep $SL2" > /dev/null'; kill -TERM "$TP"; wait "$TP" 2>/dev/null
c "34i.11 tracks-llm told to stop (SIGTERM) while a track runs: the track's group goes too" waitfor '! pgrep -f "sleep $SL2" > /dev/null' 40
mk41 "$H" bg 1 "cat > /dev/null; exec sleep $SL3"
printf '%s' "$(rq41 x)" | "$TL" --tracks "$H" > /dev/null 2>&1 & TP=$!; BG+=("$TP")
waitfor 'pgrep -f "sleep $SL3" > /dev/null'; kill -KILL "$TP"; wait "$TP" 2>/dev/null
c "34i.11 ... killed (SIGKILL): the track program itself dies with it (PR_SET_PDEATHSIG)" waitfor '! pgrep -f "sleep $SL3" > /dev/null' 40
I=$TR/i; mk41 "$I" "$(printf 'e\033x')" 1 'cat > /dev/null; echo fine'
IN='{"system": "", "history": [{"role": "user", "text": "a\u001b[31mred\u0000\nb"}], "tools": [], "round": [{"id": "m1", "text": "a\u001b[31mred\u0000\nb"}]}' x env AOS_AGENT_SELF="$TR/X" "$TL" --tracks "$I"
t "34i.11 control characters in the sentence and in a track name" 0 '"text": "fine"'
c "34i.11 ... the log line has none (each is ?): round=\"a?[31mred? b\", -> e?x" bash -c 'l=$(tail -1 "$1"); ! printf "%s" "$l" | LC_ALL=C grep -q "[[:cntrl:]]" && printf "%s" "$l" | grep -qF "round=\"a?[31mred? b\"" && printf "%s" "$l" | grep -qF " -> e?x (exit 0"' _ "$LOG41"
J=$TR/j; mkdir -p "$J/model" "$J/empty"; echo 2 > "$J/empty/weight"; echo "$TR/j/empty.llm" > "$J/empty/llm"
printf '#!/bin/sh\ncat > /dev/null; echo "{}"\n' > "$TR/j/empty.llm"; chmod +x "$TR/j/empty.llm"
printf '#!/bin/sh\ncat > /dev/null; printf "x%%.0s" $(seq 600); exit 2\n' > "$TR/j/fail.llm"; chmod +x "$TR/j/fail.llm"; echo "$TR/j/fail.llm" > "$J/model/llm"
tl41 "$J" "x"; t "34i.11 an llm track printing {} is a failure (no text, llm rule 4), the next one; an llm track's exit 2 is a failure too -> exit 1" E1 'empty: failed \(exit 0, .*not a \{"text", "calls"\} reply: \{\}\); model: failed \(exit 2, '
c "34i.11 ... the failure keeps up to 500 characters of its stdout" bash -c 'n=$(printf "%s" "$1" | grep -o "x\{100,\}" | head -1 | wc -c); [ "$n" -ge 490 ] && [ "$n" -le 501 ]' _ "$OUT"
echo -5 > "$TR/X/agent/tracks.count"; tl41 "$A" "x"
c "34i.11 a tracks.count that says -5 is taken as 0: call=1" bash -c 'tail -1 "$1" | grep -q " call=1 " && [ "$(cat "$2")" = 1 ]' _ "$LOG41" "$TR/X/agent/tracks.count"
tl41 "$TR/nothere2" "x"; t "34i.11 no tracks folder with X known: exit 2" E2 'is not there'
c "34i.11 ... and a log line for it (exit 2)" bash -c 'tail -1 "$1" | grep -q " -> none (exit 2: the tracks folder .*nothere2 is not there (--tracks))$"' _ "$LOG41"
