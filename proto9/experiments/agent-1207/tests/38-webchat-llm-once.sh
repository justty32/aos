# tests/38-webchat-llm-once.sh: run-webchat.sh section 38 (line p9-wca-1210 step 6; since line p9-wca-1214 step 1 send --throwaway, W takes it off: webchat-llm, the one-shot kind, wca rules 1-3, 9, 11, 12 against a webchat proc and tests/fake-page): the paste, W taking the session off after the answer, --keep (kept), --from X on the compact trip, the tools note and the aos-calls fence, cutting to the page limit, no session.json, exit codes, -t, UTF-16 counting. Sourced by run-webchat.sh. Not a script of its own.
echo; echo "# 38. webchat-llm, one-shot (wca 0.1.0)"
WL=$ME/webchat-llm
# wl [ENV=V...] -- ARGS: webchat-llm with $IN on stdin; OUT = its stdout, RC = its exit code, $W/wl.err = its stderr
wl() { local e=(); while [ "$1" != -- ]; do e+=("$1"); shift; done; shift
  OUT=$(printf '%s' "${IN-}" | env "${e[@]}" timeout -k 2 60 "$WL" "$@" 2>"$W/wl.err"); RC=$?; }
wlt() { local n=$1 w=$2 p=$3; shift 3; wl "$@"; t "$n" "$w" "$p"; }
# jin SYSTEM USERTEXT [TOOLS-JSON]: the request JSON, one user message
jin() { python3 -c 'import json,sys; print(json.dumps({"system": sys.argv[1], "history": [{"role": "user", "text": sys.argv[2]}], "tools": json.loads(sys.argv[3] if len(sys.argv) > 3 else "[]")}, ensure_ascii=False))' "$@"; }
# fl38 NAME EXPR: L = the events fake-page NAME logged
fl38() { python3 -c 'import json,sys; L=[json.loads(l) for l in open(sys.argv[1]) if l.strip().endswith("}")]; sys.exit(0 if eval(sys.argv[2]) else 1)' "$W/$1.log" "$2"; }
nrm38() { python3 -c 'import json,sys; print(sum(1 for l in open(sys.argv[1]) if l.strip().endswith("}") and json.loads(l).get("ev") == "rm"))' "$W/$1.log"; }
rep() { python3 -c 'import json,sys; d=json.loads(sys.argv[1]); '"$1" "$OUT"; }       # rep PY: d = the reply (stdout)
# w38 NAME LIMIT: a webchat proc with that limit and a fake page -> WC, FP
w38() { wcsrc "$W/s38$1" "{\"port\": 0, \"limit\": $2, \"running\": 1, \"gap\": 0, \"timeout\": 30, \"features\": [\"rm\"], \"gone\": 3}"; wcup "$W/s38$1"; fpup "fp38$1" --human-pause 3; waitfor '[ "$(st1)" = idle ]' 100; }
TOOLS='[{"name": "echo", "description": "echo the text back", "inputSchema": {"type": "object"}}]'

w38 a 100000; WA38=$WC
IN=$(jin 'SYS38 be brief' 'HELLO38UNIQ question'); N0=$(nconv); R0=$(nrm38 fp38a)
wlt "38.1 no AOS_AGENT_SELF, one user message -> 0" 0 '^\{"text": "turn 1 on p[0-9]+: ' -- "$WA38"
c "38.1 ... the reply is {text, calls: []}" rep 'assert d["calls"] == [] and d["text"].startswith("turn 1")'
c "38.1 ... the page got [system] and [user]" fl38 fp38a "any(e['ev'] == 'job' and '[system]\nSYS38 be brief' in e['text'] and '[user]\nHELLO38UNIQ question' in e['text'] for e in L)"
c "38.2 W took it off the page after the answer (send --throwaway)" waitfor '[ "$(nrm38 fp38a)" = "$(( R0 + 1 ))" ]' 100
c "38.2 ... W's list has the same number of sessions as before" waitfor '[ "$(nconv)" = "$N0" ]' 100
c "38.2 ... W's log: that send was from - (no AOS_AGENT_SELF: no --from)" grep -qE "webchat: send s[0-9]+ from - [0-9]+ chars -> 0" "$WA38/log"
wlt "38.2 --keep -> 0" 0 '"text"' -- "$WA38" --keep
c "38.2 ... --keep: not taken off (one more on W, stage kept; no more rm on the page)" bash -c '[ "$("$0" "$1" webchat ls | grep -c "${4}kept\$")" = 1 ] && [ "$("$0" "$1" webchat ls | grep -c .)" = "$(( $2 + 1 ))" ] && [ "$5" = "$(( $3 + 1 ))" ]' "$C" "$WA38" "$N0" "$R0" "$TAB" "$(nrm38 fp38a)"
IN=$(jin 'SYS38' 'use the tool' "$TOOLS"); wlt "38.3 tools non-empty -> 0" 0 '"text"' -- "$WA38"
c "38.3 ... the pasted text has a tools note with the tool" fl38 fp38a "any(e['ev'] == 'job' and '[tools]' in e['text'] and '\`\`\`aos-calls' in e['text'] and '- echo: echo the text back' in e['text'] for e in L)"
echo calls > "$W/fp38a.mode"
wlt "38.3 fake-page calls mode -> 0" 0 '"calls"' -- "$WA38"
c "38.3 ... calls is [{id w1, name echo, args}], text is what is outside the fence" rep 'assert d["calls"] == [{"id": "w1", "name": "echo", "args": {"text": "hi"}} ] and d["text"] == "calling a tool", d'
printf '%s' '[{"name": "echo", "args": {"text": "a"}}, {"name": "echo", "args": {}}]' > "$W/fp38a.mode.calls"
wl -- "$WA38"; c "38.3 ... two calls get ids w1 and w2" rep 'assert [c["id"] for c in d["calls"]] == ["w1", "w2"]'
printf '%s' '[{"name": "echo", "args": {"text": "a"}' > "$W/fp38a.mode.calls"
wlt "38.4 a broken JSON in the fence -> 0" 0 '"calls": \[\]' -- "$WA38"
c "38.4 ... the whole answer is the text" rep 'assert "calling a tool" in d["text"] and "aos-calls" in d["text"] and d["calls"] == []'
printf '%s' '[{"name": "nope", "args": {}}]' > "$W/fp38a.mode.calls"
wlt "38.4 a name that is not in tools -> 0" 0 '"calls": \[\]' -- "$WA38"
c "38.4 ... the whole answer is the text" rep 'assert "nope" in d["text"] and d["calls"] == []'
echo echo > "$W/fp38a.mode"
c "38.1 W/log: no message or answer in it" bash -c '! grep -q -e HELLO38UNIQ -e SYS38 -e "turn [0-9]" -e "\bp[0-9][0-9]*\b" "$0/log"' "$WA38"
c "38.1 ... nor in webchat-llm's stderr" bash -c '! grep -q -e HELLO38UNIQ -e SYS38 "$0"' "$W/wl.err"

# ----- 5: cutting to the page limit -----
w38 b 700; WB38=$WC
BIG=$(python3 -c 'import json; print(json.dumps({"system": "SYSB38", "history": [{"role": "user" if i % 2 == 0 else "assistant", "text": f"MSG{i} " + "x" * 120} for i in range(8)]}))')
IN=$BIG; wlt "38.5 limit 700, eight messages of ~125 chars -> 0" 0 '"warnings"' -- "$WB38"
c "38.5 ... one warning in the reply, English with only counts; nothing on stderr (an agent joins it to stdout)" bash -c 'python3 -c "import json,re,sys; d=json.loads(sys.argv[1]); assert len(d[\"warnings\"]) == 1 and re.fullmatch(r\"cut [0-9]+ of 8 messages \([0-9]+ chars over a page limit of 700\)\", d[\"warnings\"][0]), d" "$0" && [ ! -s "$1" ]' "$OUT" "$W/wl.err"
c "38.5 ... the page got the marker line, the newest message, not the oldest, and at most 700 chars" fl38 fp38b "any(e['ev'] == 'job' and '[aos: ' in e['text'] and ' earlier messages cut to fit the page limit]' in e['text'] and 'MSG7 ' in e['text'] and 'MSG0 ' not in e['text'] and len(e['text'].encode('utf-16-le')) // 2 <= 700 for e in L)"
c "38.5 ... [system] is still there" fl38 fp38b "any('[system]\nSYSB38' in e['text'] for e in L)"
IN=$(python3 -c 'import json; print(json.dumps({"system": "", "history": [{"role": "user", "text": "BEGMARK38 " + "y" * 1500 + " ENDMARK38"}]}))')
wlt "38.5 the last message alone does not fit -> 0" 0 '"warnings"' -- "$WB38"
c "38.5 ... its start is cut, its end is kept (ENDMARK38 in, BEGMARK38 out), at most 700 chars" fl38 fp38b "any(e['ev'] == 'job' and e['text'].count('ENDMARK38') == 1 and 'BEGMARK38' not in e['text'] and len(e['text'].encode('utf-16-le')) // 2 <= 700 for e in [x for x in L if x['ev'] == 'job' and x['op'] == 'send'][-1:])"
IN=$(jin "$(python3 -c 'print("z" * 900)')" 'hi'); n=$(grep -c '"op": "send"' "$W/fp38b.log")
wlt "38.5 the system text alone is over the limit -> 5" 5 '^webchat-llm: ' -- "$WB38"
c "38.5 ... nothing was sent (no new job on the page)" [ "$(grep -c '"op": "send"' "$W/fp38b.log")" = "$n" ]
IN=$(jin 'SYS' 'hi' "$(python3 -c 'import json; print(json.dumps([{"name": "t", "description": "d" * 800}]))')")
wlt "38.5 ... the tools note alone is over the limit -> 5" 5 'tools note' -- "$WB38"

# ----- 6: SELF, no round -----
X38=$W/x38; mkdir -p "$X38"; IN=$(jin 'SYS38' 'COMPACT38UNIQ'); R1=$(nrm38 fp38a)
wlt "38.6 AOS_AGENT_SELF set, no round (the compact trip) -> 0" 0 '"text"' "AOS_AGENT_SELF=$X38" -- "$WA38"
c "38.6 ... a throwaway session, taken off by W after the answer" waitfor '[ "$(nrm38 fp38a)" = "$(( R1 + 1 ))" ]' 100
c "38.6 ... sent with --from X (W's log: from X)" grep -qE "webchat: send s[0-9]+ from $X38 [0-9]+ chars -> 0" "$WA38/log"
c "38.6 ... X/wca/session.json was not made (nor X/wca)" bash -c '[ ! -e "$0/wca/session.json" ] && [ ! -e "$0/wca" ]' "$X38"
c "38.6 ... and nothing else was written in X" bash -c '[ -z "$(ls -A "$0")" ]' "$X38"

# ----- 7: exit codes -----
IN=$(jin 'SYS38' 'q38'); echo notsent > "$W/fp38a.mode"
wlt "38.7 the page says notsent -> 1" 1 '^webchat-llm: ' -- "$WA38"
echo sent > "$W/fp38a.mode"
wlt "38.7 the page says sent (W's 3) -> 1" 1 '^webchat-llm: ' -- "$WA38"
echo human > "$W/fp38a.mode"
wlt "38.7 the page says human -> 5" 5 '^webchat-llm: ' -- "$WA38"
echo echo > "$W/fp38a.mode"; WC=$WA38; waitfor '[ "$(st1)" = idle ]' 200
wlt "38.7 W is not there -> 1" 1 '^webchat-llm: ' -- "$W/no-such-w"
wlt "38.7 a stopped W (no .sock) -> 1" 1 '^webchat-llm: ' -- "$W/s38a"
wlt "38.7 argv: no W -> 2" 2 '^webchat-llm: bad argv' --
wlt "38.7 argv: an unknown flag -> 2" 2 '^webchat-llm: bad argv' -- "$WA38" --nope
wlt "38.7 argv: -t 0 -> 2" 2 '^webchat-llm: bad argv' -- "$WA38" -t 0
IN='this is not json' wlt "38.7 stdin is not JSON -> 2" 2 '^webchat-llm: bad stdin' -- "$WA38"
IN='{"system": "s", "history": []}' wlt "38.7 stdin has an empty history -> 2" 2 '^webchat-llm: bad stdin' -- "$WA38"
IN='{"system": "s", "history": [{"role": "bot", "text": "x"}]}' wlt "38.7 stdin has a role that is not one -> 2" 2 '^webchat-llm: bad stdin' -- "$WA38"

# ----- 8: -t -----
IN=$(jin 'SYS38' 'slow38'); echo slow:6 > "$W/fp38a.mode"; s0=$(date +%s%N)
wlt "38.8 -t 3 against a slow page -> 1" 1 '^webchat-llm: ' -- "$WA38" -t 3
c "38.8 ... in about 3 s (under 7)" bash -c '[ "$(( ( $(date +%s%N) - $0 ) / 1000000 ))" -lt 7000 ]' "$s0"
echo echo > "$W/fp38a.mode"; WC=$WA38; waitfor '[ "$(st1)" = idle ]' 300

# ----- 9: UTF-16 -----
EMO=$(python3 -c 'print("\U0001F600" * 40 + " end")')
IN=$(jin 'S9' "$EMO"); wl -- "$WA38"; N9=$(printf '%s' "$OUT" | grep -o 'you said [0-9]* chars' | grep -o '[0-9]*')
c "38.9 the whole paste counted by the page (emoji are 2 units): a number" [ "${N9:-0}" -gt 20 ]
w38 c "$N9"; WC38=$WC; w38 d "$((N9 - 1))"; WD38=$WC
IN=$(jin 'S9' "$EMO"); wlt "38.9 limit = exactly the paste -> 0, no warnings" 0 '^\{"text": "turn 1 on p[0-9]+: you said '"$N9"' chars' -- "$WC38"
c "38.9 ... sent whole (no warnings, no marker)" bash -c '! printf "%s" "$0" | grep -q warnings && ! grep -q "aos: " "$1/log"' "$OUT" "$WC38"
wlt "38.9 limit one less -> 0 with a warning" 0 '"warnings"' -- "$WD38"
c "38.9 ... what the page got is within the limit, with the end of the message and a cut marker" fl38 fp38d "any(e['ev'] == 'job' and len(e['text'].encode('utf-16-le')) // 2 <= $((N9 - 1)) and 'end' in e['text'] and 'cut to fit' in e['text'] for e in L)"
c "38.9 ... and the cut never leaves half an emoji" fl38 fp38d "all(e['text'].encode('utf-16-le', 'strict') for e in L if e['ev'] == 'job' and e['op'] == 'send')"
