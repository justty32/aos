# tests/39-webchat-llm-conv.sh: run-webchat.sh section 39 (line p9-wca-1210 step 7; sessions since line p9-wca-1214 step 1: webchat-llm going on in the same session, wca rules 4, 5, 8, 10, 11): a scratch folder as X, AOS_AGENT_SELF=X and a round on stdin, the transfer called directly (no agent): the record X/wca/session.json, only the new messages (send --session --from X), a new session when it does not fit (send --new --from X: system, tools, --model, an edited or added assistant entry, X/wca/new, a half-answered one, gone from the page), W taking the old one off (rm-by-hand on a W without rm), exit 6 once a round and the cut after it. Sourced by run-webchat.sh. Not a script of its own.
echo; echo "# 39. webchat-llm, going on in the same session (wca 0.2.0 draft)"
WL=$ME/webchat-llm; X39=$W/x39; mkdir -p "$X39"; H39=$W/h39.json
# h39 OP ARGS: the history kept in $H39 the way an agent would keep it -- init SYS | user TEXT | reply (the last $OUT) |
# tool ID NAME TEXT | set KEY JSON | edit I TEXT | req [ROUND-IDS-JSON] (the request on stdout: round = the users after
# the last assistant entry, or the ids given)
h39() { python3 -c '
import json, sys
p, op, a = sys.argv[1], sys.argv[2], sys.argv[3:]
d = json.load(open(p)) if op != "init" else {"system": a[0], "history": [], "tools": [], "n": 0}
h = d["history"]
if op == "user":
    d["n"] += 1; h.append({"role": "user", "text": a[0], "ids": ["u%d" % d["n"]]})
elif op == "reply":
    r = json.loads(a[0]); e = {"role": "assistant", "text": r["text"]}
    if r.get("calls"): e["calls"] = r["calls"]
    else: e["ids"] = ["x"]
    h.append(e)
elif op == "tool":
    h.append({"role": "tool", "id": a[0], "name": a[1], "ok": True, "text": a[2]})
elif op == "set":
    d[a[0]] = json.loads(a[1])
elif op == "edit":
    h[int(a[0])]["text"] = a[1]
elif op == "req":
    last = max([i for i, m in enumerate(h) if m["role"] == "assistant"] or [-1])
    ids = json.loads(a[0]) if a else [i for m in h[last + 1:] if m["role"] == "user" for i in m["ids"]]
    q = {k: d[k] for k in ("system", "history", "tools")}
    q["round"] = [{"id": i, "text": ""} for i in ids]
    print(json.dumps(q, ensure_ascii=False)); sys.exit(0)
json.dump(d, open(p, "w"), ensure_ascii=False)' "$H39" "$@"; }
# w39 [ROUND-IDS-JSON] -- ARGS: webchat-llm as a wca's llm (AOS_AGENT_SELF=X39) on the request h39 makes
w39() { local r=(); while [ "$1" != -- ]; do r+=("$1"); shift; done; shift
  OUT=$(h39 req "${r[@]}" | AOS_AGENT_SELF=$X39 timeout -k 2 60 "$WL" "$@" 2>>"$W/w39.err"); RC=$?; }
rec() { python3 -c 'import json,sys; d=json.load(open(sys.argv[1]+"/wca/session.json")); sys.exit(0 if eval(sys.argv[2]) else 1)' "$X39" "$1"; }
recv() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]+"/wca/session.json")).get(sys.argv[2]))' "$X39" "$1"; }
# lastjob NAME EXPR: e = the last send job fake-page NAME took
lastjob() { python3 -c 'import json,sys; L=[json.loads(l) for l in open(sys.argv[1]) if l.strip().endswith("}")]; e=[x for x in L if x["ev"] == "job" and x["op"] == "send"][-1]; sys.exit(0 if eval(sys.argv[2]) else 1)' "$W/$1.log" "$2"; }
rep39() { python3 -c 'import json,sys; d=json.loads(sys.argv[1]); '"$1" "$OUT"; }
rms() { python3 -c 'import json,sys; print(" ".join(json.loads(l)["conv"] for l in open(sys.argv[1]) if l.strip().endswith("}") and json.loads(l)["ev"] == "rm"))' "$W/$1.log"; }
page() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]+"/webchat/sessions.json"))["sessions"][sys.argv[2]]["page"])' "$WC" "$1"; }
wcsrc "$W/s39" '{"port": 0, "limit": 100000, "running": 1, "gap": 0, "timeout": 30, "features": ["rm", "model", "effort"], "gone": 3}'
wcup "$W/s39"; W39=$WC; fpup fp39 --human-pause 3; FP39=$FP; waitfor '[ "$(st1)" = idle ]' 100

h39 init 'SYS39 be brief'; h39 set tools '[{"name": "echo", "description": "echo it"}]'; h39 user 'FIRST39UNIQ hello'
w39 -- "$W39"; t "39.1 the first call -> 0, a new session" 0 '"text": "turn 1 on p[0-9]+'
c "39.1 ... the whole paste ([system] in it)" lastjob fp39 "e['conv'] is None and '[system]\nSYS39 be brief' in e['text']"
c "39.1 ... session.json: answered, on this W, fp = history + 1" rec "d['state'] == 'answered' and d['webchat'] == '$W39' and len(d['fp']) == 2 and d['session'].startswith('s')"
c "39.1 ... sent with --new --from X (W's ls: from X, current)" bash -c '"$0" "$1" webchat ls | grep -qE "^s[0-9]+${2}.*${2}$3${2}current\$"' "$C" "$W39" "$TAB" "$X39"
CONV1=$(recv session); P1=$(page "$CONV1")
h39 reply "$OUT"; h39 user 'SECOND39 more'
w39 -- "$W39"; t "39.2 history + the answer + a new user -> 0, turn 2 of the same page" 0 "\"text\": \"turn 2 on $P1"
c "39.2 ... only the new one went ([user] SECOND39, no [system], no FIRST39)" lastjob fp39 "e['conv'] == '$P1' and '[user]\nSECOND39 more' in e['text'] and '[system]' not in e['text'] and 'FIRST39' not in e['text']"
c "39.2 ... the same session in the record" [ "$(recv session)" = "$CONV1" ]
h39 reply "$OUT"; h39 user 'use the tool'; echo calls > "$W/fp39.mode"
w39 -- "$W39"; t "39.3 (a tool call: calls [w1 echo]) -> 0" 0 '"calls": \[\{"id": "w1", "name": "echo"'
c "39.3 ... the record counts the call ids it gave" rec "d['n'] == 1"
h39 reply "$OUT"; h39 tool w1 echo 'ECHOED39'; h39 user 'THIRD39'; echo echo > "$W/fp39.mode"
w39 -- "$W39"; t "39.3 a tool result + a user -> 0, the same page" 0 "on $P1"
c "39.3 ... both went: [tool result w1 echo] and [user] THIRD39" lastjob fp39 "'[tool result w1 echo]\nECHOED39' in e['text'] and '[user]\nTHIRD39' in e['text'] and '[system]' not in e['text']"
h39 reply "$OUT"; h39 set system '"SYS39 changed"'; h39 user 'FOURTH39'
w39 -- "$W39"; t "39.4 system changed -> 0, a new session with the whole paste" 0 '"text": "turn 1 on p'
c "39.4 ... [system] SYS39 changed and the earlier messages pasted" lastjob fp39 "e['conv'] is None and 'SYS39 changed' in e['text'] and 'FIRST39UNIQ' in e['text']"
c "39.4 ... W took the old one off the page after the answer" waitfor 'grep -qw "$P1" <<< "$(rms fp39)"' 100
c "39.4 ... and W no longer knows it" waitfor '! "$C" "$W39" webchat ls | cut -f1 | grep -qx "$CONV1"' 100
h39 reply "$OUT"; C2=$(recv session); h39 set tools '[{"name": "echo", "description": "echo it", "inputSchema": {"type": "object"}}]'; h39 user 'FIFTH39'
w39 -- "$W39"; t "39.5 tools changed -> 0" 0 '"text": "turn 1 on p'
c "39.5 ... a new session" [ "$(recv session)" != "$C2" ]
h39 reply "$OUT"; C2=$(recv session); h39 user 'SIXTH39'
w39 -- "$W39" --model m2; t "39.5 --model changed -> 0, a new session" 0 '"text": "turn 1 on p'
c "39.5 ... the job carried the model" lastjob fp39 "e['model'] == 'm2'"
c "39.5 ... the record too, and a new session" rec "d['model'] == 'm2' and d['session'] != '$C2'"
h39 reply "$OUT"; C2=$(recv session); h39 edit 0 'FIRST39 edited'; h39 user 'SEVENTH39'
w39 -- "$W39" --model m2; t "39.6 an entry in the middle changed -> 0, a new session" 0 '"text": "turn 1 on p'
h39 reply "$OUT"; C2=$(recv session); h39 reply '{"text": "ADDED39 by hand"}'; h39 user 'EIGHTH39'
w39 -- "$W39" --model m2; t "39.6 an assistant entry appended -> 0, a new session" 0 '"text": "turn 1 on p'
c "39.6 ... (a new one)" [ "$(recv session)" != "$C2" ]
h39 reply "$OUT"; C2=$(recv session); h39 user 'NINTH39'; : > "$X39/wca/new"
w39 -- "$W39" --model m2; t "39.7 X/wca/new there -> 0, a new session" 0 '"text": "turn 1 on p'
c "39.7 ... a new one, and X/wca/new taken away" rec "d['session'] != '$C2' and not __import__('os').path.exists('$X39/wca/new')"
h39 reply "$OUT"; C2=$(recv session); h39 user 'TENTH39'; echo sent > "$W/fp39.mode"
w39 -- "$W39" --model m2; t "39.8 the page says sent (no whole answer) -> 1" 1 '^webchat-llm: '
c "39.8 ... the record is pending" rec "d['state'] == 'pending'"
echo echo > "$W/fp39.mode"
w39 -- "$W39" --model m2; t "39.8 ... the next call -> 0, a new session" 0 '"text": "turn 1 on p'
c "39.8 ... answered again, another session" rec "d['state'] == 'answered' and d['session'] != '$C2'"
h39 reply "$OUT"; C2=$(recv session); h39 user 'ELEVENTH39'
kill "$FP39"; wait "$FP39" 2>/dev/null; fpup fp39 --human-pause 3; FP39=$FP; waitfor '[ "$(st1)" = idle ]' 100
w39 -- "$W39" --model m2; t "39.9 the page lost the session (gone, W's 4) -> 0 at once, a new one with the whole paste" 0 '"text": "turn 1 on p'
c "39.9 ... the whole paste went" lastjob fp39 "e['conv'] is None and '[system]' in e['text'] and 'ELEVENTH39' in e['text']"
c "39.9 ... a new id in the record" [ "$(recv session)" != "$C2" ]
c "39.9 ... no warning (the lost one is not there to take off)" rep39 'assert "warnings" not in d'

# ----- 10: another W; the old one cannot be taken off (W without rm) -----
wcsrc "$W/s39n" '{"port": 0, "limit": 100000, "running": 1, "gap": 0, "timeout": 30, "features": [], "gone": 3}'
wcup "$W/s39n"; W39N=$WC; fpup fp39n; waitfor '[ "$(st1)" = idle ]' 100
h39 reply "$OUT"; C3=$(recv session); h39 user 'TWELFTH39'
w39 -- "$W39N"; t "39.10 (another W: a new session there) -> 0" 0 '"text": "turn 1 on p'
c "39.10 ... the old one stays on the first W, its current one (the transfer never calls rm)" bash -c '"$0" "$1" webchat ls | grep -qE "^$2${3}.*${3}current\$"' "$C" "$W39" "$C3" "$TAB"
h39 reply "$OUT"; C4=$(recv session); h39 set system '"SYS39 again"'; h39 user 'THIRTEENTH39'
w39 -- "$W39N"; t "39.10 a new one on a W without rm -> 0, no warning" 0 '"text": "turn 1 on p'
c "39.10 ... (no warnings in the reply)" rep39 'assert "warnings" not in d'
c "39.10 ... W still knows the old one: stage rm-by-hand" bash -c '[ "$("$0" "$1" webchat ls | grep -c .)" = 2 ] && "$0" "$1" webchat ls | grep -qE "^$2${3}.*${3}rm-by-hand\$"' "$C" "$W39N" "$C4" "$TAB"
c "39.10 ... status says so" waitfor '"$C" "$W39N" webchat status | grep -q "^rm-by-hand: 1 session"' 100
WC=$W39N; wcstop

# ----- 11, 12: over the page limit -----
wcsrc "$W/s39s" '{"port": 0, "limit": 900, "running": 1, "gap": 0, "timeout": 30, "features": ["rm"], "gone": 3}'
wcup "$W/s39s"; W39S=$WC; fpup fp39s; waitfor '[ "$(st1)" = idle ]' 100
h39 init 'SYS39S'; h39 user 'short one'
w39 -- "$W39S"; t "39.11 (a short first call under limit 900) -> 0" 0 '"text"'
h39 reply "$OUT"; CS=$(recv session); LONG=$(python3 -c 'print("L" * 1000)'); h39 user "OVER1 $LONG"; n=$(grep -c '"op": "send"' "$W/fp39s.log")
w39 -- "$W39S"; t "39.11 a turn over the page limit -> 6" 6 'over the page limit'
c "39.11 ... nothing sent" [ "$(grep -c '"op": "send"' "$W/fp39s.log")" = "$n" ]
c "39.11 ... over = this round's ids" rec "d['over'] == ['u2']"
w39 -- "$W39S"; t "39.11 the same ids again -> cut, 0" 0 '"warnings": \['
c "39.11 ... at most 900 chars went, in a new session" lastjob fp39s "e['conv'] is None and len(e['text'].encode('utf-16-le')) // 2 <= 900"
c "39.11 ... over cleared, answered" rec "d['over'] is None and d['state'] == 'answered'"
h39 reply "$OUT"; CUT=$(recv session); PC=$(WC=$W39S page "$CUT"); h39 user 'after the cut'
w39 -- "$W39S"; t "39.12 after the cut, one more message -> 0, the same page" 0 "on $PC"
c "39.12 ... only the new one went" lastjob fp39s "e['conv'] == '$PC' and '[system]' not in e['text'] and 'after the cut' in e['text']"
h39 reply "$OUT"; h39 user "OVER2 $LONG"
w39 -- "$W39S"; t "39.11 another over-long turn -> 6" 6 ''
h39 user 'one more'
w39 -- "$W39S"; t "39.11 ... its ids and one more (merged in) -> cut, 0" 0 '"warnings": \['
h39 reply "$OUT"; h39 user "OVER3 $LONG"
w39 -- "$W39S"; t "39.11 over again -> 6" 6 ''
w39 '["zz"]' -- "$W39S"; t "39.11 ... other ids altogether -> 6 again" 6 ''
c "39.11 ... over is now those ids" rec "d['over'] == ['zz']"
WC=$W39S; wcstop
c "39.12 W/log and webchat-llm's stderr: none of the test sentences" bash -c '! grep -q -e FIRST39UNIQ -e SECOND39 -e ECHOED39 "$0/log" "$1/log" "$2"' "$W39" "$W39S" "$W/w39.err"
WC=$W39; wcstop
