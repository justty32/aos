# tests/40-wca.sh: run-webchat.sh section 40 (line p9-wca-1210 step 8; sessions since line p9-wca-1214 step 1: the wca, wca rules 4, 7, 10, 11, 15, 17, agentwca.py): agents from defs/wca-fake (its llm line, webchat-llm <W>, written here) asking through a webchat proc and tests/fake-page -- what makes one a wca, X wca session | new, only the new messages, a new session when system changes (W takes the old one off), a tool round trip, the forced compact (exit 6, compact, ctl retry), without compact (retry, cut), ctl stop while asking, X/log, X wca ext ls, the one-shot S agent ask. Sourced by run-webchat.sh. Not a script of its own.
echo; echo "# 40. the wca: an agent whose llm is webchat-llm, with llm-self (wca 0.2.0 draft)"
# mk40 DIR LLM-LINE [AGENT-EXT-JSON [TOP-EXT-JSON]]: a copy of defs/wca-fake (its links made again), the llm line written
mk40() { cp -r "$ME/defs/wca-fake" "$1"; ln -sfn "$ME/agent-src" "$1/.exec"; ln -sfn "$ME/tools/echo" "$1/agent/tools/echo"
  printf '%s\n' "$2" > "$1/agent/llm"; [ -z "${3-}" ] || printf '%s\n' "$3" > "$1/agent/meta.json"; [ -z "${4-}" ] || printf '%s\n' "$4" > "$1/meta.json"; }
# up40 DIR: kernel exec DIR -> X40 (its root), I40 (its id), waits until it is idle
up40() { x "$C" "$K" kernel exec "$1"; I40=$(printf '%s\n' "$OUT" | tail -1); X40=$K/kernel/procs/$I40; waitfor '[ -S "$X40/.sock" ] && [ "$(ast "$X40")" = idle ]' 200; }
jobs40() { python3 -c 'import json,sys; L=[json.loads(l) for l in open(sys.argv[1]) if l.strip().endswith("}")]; J=[x for x in L if x["ev"] == "job" and x["op"] == "send"]; R=[x["conv"] for x in L if x["ev"] == "rm"]; sys.exit(0 if eval(sys.argv[2]) else 1)' "$W/$1.log" "$2"; }
wcsrc "$W/s40w" '{"port": 0, "limit": 100000, "running": 1, "gap": 0, "timeout": 30, "features": ["rm", "model", "effort"], "gone": 3}'
wcup "$W/s40w"; W40=$WC; fpup fp40; FP40=$FP; waitfor '[ "$(st1)" = idle ]' 100
WLL="$ME/webchat-llm $W40"

# ----- 1-4: what makes an agent a wca -----
mk40 "$W/s40a" "$WLL"; up40 "$W/s40a"; XA=$X40; IA=$I40
xt "40.1 the source lists wca, llm webchat-llm, llm-self: X ext ls has wca" 0 '^wca$' "$C" "$XA" ext ls
c "40.1 ... X/meta.json registers it, X/wca/meta.json is there" bash -c 'grep -q "\"wca\"" "$0/meta.json" && [ -f "$0/wca/meta.json" ]' "$XA"
xt "40.13 X wca ext ls -> 0, nothing printed (no extensions of its own yet)" 0 '' "$C" "$XA" wca ext ls
c "40.13 ... (no line)" [ -z "$OUT" ]
mk40 "$W/s40b" "$ME/fake-llm"; up40 "$W/s40b"
xt "40.2 llm not webchat-llm: status warns (wca listed, not there)" 0 '"wca" is in the top-level ext list but it is not there' "$C" "$X40" agent status
x "$C" "$X40" ext ls; c "40.2 ... X ext ls has no wca" bash -c '! printf "%s\n" "$0" | grep -qx wca' "$OUT"
xt "40.2 ... X wca session -> 2" 2 'no wca' "$C" "$X40" wca session
"$C" "$K" kernel rm --kill "$I40" > /dev/null
mk40 "$W/s40c" "$WLL" '{"ext": ["compact"]}'; up40 "$W/s40c"
xt "40.3 no llm-self: status warns, not a wca" 0 'not webchat-llm with llm-self' "$C" "$X40" agent status
xt "40.3 ... X wca new -> 2" 2 'no wca' "$C" "$X40" wca new
"$C" "$K" kernel rm --kill "$I40" > /dev/null
mk40 "$W/s40d" "$WLL" '' '{"ext": ["agent"]}'; up40 "$W/s40d"
xt "40.4 the list does not name wca, the llm is one: X ext ls has wca" 0 '^wca$' "$C" "$X40" ext ls
c "40.4 ... registered in X/meta.json once up" grep -q '"wca"' "$X40/meta.json"
"$C" "$K" kernel rm --kill "$I40" > /dev/null

# ----- 5-8: asking -----
xt "40.5 ask -> 0, a new session on the page" 0 '^turn 1 on p[0-9]+' "$C" "$XA" agent ask ASK40ONE hello
PA=$(printf '%s\n' "$OUT" | grep -o 'on p[0-9]*' | cut -c4-)
xt "40.5 ask again -> 0, turn 2 of the same page" 0 "^turn 2 on $PA:" "$C" "$XA" agent ask ASK40TWO more
c "40.5 ... only the new sentence went (no [system], no ASK40ONE)" jobs40 fp40 "J[-1]['conv'] == '$PA' and 'ASK40TWO' in J[-1]['text'] and '[system]' not in J[-1]['text'] and 'ASK40ONE' not in J[-1]['text']"
xt "40.5 X wca session -> W TAB s1" 0 "^$W40${TAB}s1\$" "$C" "$XA" wca session
xt "40.5 ... -j -> JSON" 0 "^\\{\"webchat\": \"$W40\", \"session\": \"s1\"\\}\$" "$C" "$XA" wca session -j
xt "40.5 ... X wca conv (the old name) -> 2" 2 '' "$C" "$XA" wca conv
xt "40.6 X wca new -> 0" 0 '' "$C" "$XA" wca new
xt "40.6 ... the next ask: turn 1 of a new page" 0 '^turn 1 on p' "$C" "$XA" agent ask ASK40THREE
c "40.6 ... W took the old one off the page" waitfor 'jobs40 fp40 "\"$PA\" in R"' 100
PB=$(printf '%s\n' "$OUT" | grep -o 'on p[0-9]*' | cut -c4-)
IN='You are a wca test agent, changed.' xt "40.7 agent system set -> 0" 0 '' "$C" "$XA" agent system set
xt "40.7 ... the next ask: a new page, the whole paste" 0 '^turn 1 on p' "$C" "$XA" agent ask ASK40FOUR
c "40.7 ... the new system went" jobs40 fp40 "'changed.' in J[-1]['text']"
c "40.7 ... W took the old page off" waitfor 'jobs40 fp40 "\"$PB\" in R"' 100
PC=$(printf '%s\n' "$OUT" | grep -o 'on p[0-9]*' | cut -c4-)
echo calls1 > "$W/fp40.mode"
xt "40.8 a tool call (fake-page calls once): the agent runs echo, asks again -> 0, turn 3 of the same page" 0 "^turn 3 on $PC:" "$C" "$XA" agent ask ASK40TOOL use it
c "40.8 ... the second job carried [tool result w1 echo] and its text, on the same page" jobs40 fp40 "J[-1]['conv'] == '$PC' and '[tool result w1 echo]\nhi' in J[-1]['text'] and '[system]' not in J[-1]['text']"

# ----- 11: ctl stop while asking -----
echo slow:20 > "$W/fp40.mode"; n40=$(grep -c '"op": "send"' "$W/fp40.log")
( "$C" "$XA" agent ask ASK40SLOW > "$W/ask40s.out" 2>&1 ) & BG+=($!)
c "40.11 (the page took the slow one)" waitfor '[ "$(grep -c "\"op\": \"send\"" "$W/fp40.log")" -gt "$n40" ]' 200
x "$C" "$XA" ctl stop; waitfor '[ ! -e "$XA/state" ]' 200
c "40.11 ctl stop while asking: the page got the cancel" waitfor 'grep -q "\"ev\": \"beat-cancel\"" "$W/fp40.log"' 200
echo echo > "$W/fp40.mode"; WC=$W40; waitfor '[ "$(st1)" = idle ]' 200
x "$C" "$K" kernel start "$IA"; waitfor '[ -S "$XA/.sock" ] && [ "$(ast "$XA")" = idle ]' 200
xt "40.11 ... started again, the next sentence: a new page (that one was left half done)" 0 '^turn 1 on p' "$C" "$XA" agent ask ASK40AFTER
c "40.12 X/log has none of the test sentences" bash -c '! grep -q -e ASK40ONE -e ASK40TWO -e ASK40TOOL -e "use it" "$0/log"' "$XA"

# ----- 14: the one-shot S agent ask -----
n40=$(grep -c '"ev": "rm"' "$W/fp40.log")
xt "40.14 S agent ask (one-shot) -> 0, a new page" 0 '^turn 1 on p' "$CX" "$W/s40a" agent ask ONCE40A
xt "40.14 ... again -> 0, another new page" 0 '^turn 1 on p' "$CX" "$W/s40a" agent ask ONCE40B
c "40.14 ... both taken off by W after the answer (send --throwaway)" waitfor '[ "$(grep -c "\"ev\": \"rm\"" "$W/fp40.log")" -ge "$(( n40 + 2 ))" ]' 100
c "40.14 ... the source has no wca/session.json" [ ! -e "$W/s40a/wca/session.json" ]
# ----- 15: pictures (step 5 of p9-media-impl-1211, wca rule 1: a webchat page takes none) -----
printf '\x89PNG\r\n\x1a\nnot really a picture' > "$W/pic40.png"; J40=$(grep -c '"op": "send"' "$W/fp40.log")
IN='{"system": "", "history": [{"role": "user", "text": "a"}, {"role": "assistant", "text": "b"}, {"role": "user", "text": "look", "media": [{"type": "image", "mime": "image/png", "path": "/x/p.png", "name": "p.png", "bytes": 3}]}], "tools": []}' xt "40.15 webchat-llm: a history entry with a picture -> 5, says entry 3" 5 '^webchat-llm: webchat does not accept images \(history entry 3\)$' "$ME/webchat-llm" "$W40"
c "40.15 ... nothing went to the page" [ "$(grep -c '"op": "send"' "$W/fp40.log")" = "$J40" ]
x "$C" "$XA" agent ask --image "$W/pic40.png" see this; t "40.15 a wca ask --image -> 3 (the llm failed), the first line says why" T '^llm failed: webchat-llm: webchat does not accept images \(history entry [0-9]+\)$'; I15=$(printf '%s\n' "$OUT" | tail -1)
N15=$(printf '%s\n' "$OUT" | head -1 | grep -o 'entry [0-9]*' | cut -c7-)
x "$C" "$XA" agent history ls -a
c "40.15 ... the entry number is the line of history ls with the picture (so history rm N takes it)" bash -c 'printf "%s\n" "$0" | grep -qE "^$1$2user$2\[image png [0-9]+B pic40.png\] see this$"' "$OUT" "$N15" "$TAB"
c "40.15 ... no job went to the page, no forced compact" bash -c '[ "$(grep -c "\"op\": \"send\"" "$0")" = "$1" ] && ! grep -q "forced compact" "$2/log"' "$W/fp40.log" "$J40" "$XA"
xt "40.15 ... ctl cancel <id> -> 0" 0 '' "$C" "$XA" agent ctl cancel "$I15"
"$C" "$K" kernel rm --kill "$IA" > /dev/null

# ----- 9, 10: over the page limit -----
wcsrc "$W/s40v" '{"port": 0, "limit": 1500, "running": 1, "gap": 0, "timeout": 30, "features": ["rm"], "gone": 3}'
wcup "$W/s40v"; W40V=$WC; fpup fp40v; waitfor '[ "$(st1)" = idle ]' 100
LONG40=$(python3 -c 'print("L" * 1600)')
mk40 "$W/s40s" "$ME/webchat-llm $W40V"; up40 "$W/s40s"; XS=$X40
for i in 1 2 3 4; do x "$C" "$XS" agent ask "short $i"; done
c "40.9 (four short turns answered)" [ "$RC" = 0 ]
x "$C" "$XS" agent ask "OVER40 $LONG40"; t "40.9 a turn over the limit: ask (no -k) -> 3, taken" 3 ''; ID9=$(printf '%s\n' "$OUT" | tail -1)
c "40.9 ... X/log: a forced compact" waitfor 'grep -q "forced compact" "$XS/log"' 200
xt "40.9 ... listen <id> gets the answer (after compact and retry, cut)" 0 '^turn 1 on p' "$C" "$XS" agent listen "$ID9"
x "$C" "$XS" agent status
c "40.9 ... status: the forced compact and the cut" bash -c 'printf "%s\n" "$0" | grep -q "compacted (forced)" && printf "%s\n" "$0" | grep -q "cut"' "$OUT"
c "40.9 ... the compact trip had a page of its own (the summary request, a new one)" jobs40 fp40v "any(j['conv'] is None and 'Write a summary of the conversation above' in j['text'] for j in J)"
c "40.9 ... W took it (and the session before the cut) off after" waitfor 'jobs40 fp40v "len(R) >= 2"' 100
"$C" "$K" kernel rm --kill "$I40" > /dev/null
mk40 "$W/s40n" "$ME/webchat-llm $W40V" '{"ext": ["tools-call", "llm-self"]}'; up40 "$W/s40n"; XN=$X40
xt "40.10 no compact: status warns once up" 0 'carries no compact' "$C" "$XN" agent status
x "$C" "$XN" agent ask "OVER40N $LONG40"; t "40.10 a turn over the limit -> 3 (exit 6, then retried as it is)" 3 ''; ID10=$(printf '%s\n' "$OUT" | tail -1)
xt "40.10 ... listen <id>: answered, cut" 0 '^turn 1 on p' "$C" "$XN" agent listen "$ID10"
c "40.10 ... X/log: retried without compact" grep -q 'no compact carried' "$XN/log"
c "40.12 ... nor the over-long ones (X/log, both)" bash -c '! grep -q -e LLLLLLLLLL -e OVER40 "$0/log" "$1/log"' "$XS" "$XN"
"$C" "$K" kernel rm --kill "$I40" > /dev/null
WC=$W40V; wcstop; WC=$W40; wcstop
