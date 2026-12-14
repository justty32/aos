# tests/41-webchat-sessions.sh: run-webchat.sh section 41 (line p9-wca-1214 step 1, 03m "在假頁面驗什麼": what a send leaves behind, webchat interface 0.2.0 draft rules 4, 5, 8, 13, against tests/fake-page): no flag twice -> one session, a named sender's --new (answered: the old one goes; 3: the new one goes), the person's (-) --new (the old one kept; 3: the new one stays), --throwaway, --keep, a caller hanging up mid-send, an rm the page refuses (removing, tried again), no page id (rm-by-hand in status), two names, one name twice at once, max_sessions, --model on a session, and the transfer's paste not going into the person's session. Sourced by run-webchat.sh. Not a script of its own.
echo; echo "# 41. the webchat proc's sessions: what a send leaves behind (webchat interface 0.2.0 draft)"
# sj ARGS...: send -j ARGS (words on argv) -> OUT, RC, SID (the session of the answer, or the last line of a 3)
sj() { x "$C" "$WC" webchat send "$@"; SID=$(python3 -c 'import json,sys; print(json.loads(sys.argv[1].splitlines()[0])["session"])' "$OUT" 2>/dev/null || printf '%s\n' "$OUT" | tail -1); }
stg() { "$C" "$WC" webchat ls | awk -F'\t' -v i="$1" '$1 == i {print $6}'; }               # stg ID: its stage ('' if W knows it not)
cur() { "$C" "$WC" webchat ls | awk -F'\t' -v f="$1" '$5 == f && $6 == "current" {print $1}'; }   # cur NAME: its current session
pof() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]+"/webchat/sessions.json"))["sessions"][sys.argv[2]]["page"])' "$WC" "$1"; }
rmd() { grep -q "\"ev\": \"rm\", \"conv\": \"$1\"" "$W/fp41.log"; }                     # rmd PAGE: the page took it off
md41() { echo "$1" > "$W/fp41.mode"; }
wcsrc "$W/s41" '{"port": 0, "limit": 100000, "running": 1, "gap": 0, "timeout": 30, "features": ["rm", "model", "effort"], "gone": 3, "max_sessions": 50}'
wcup "$W/s41"; W41=$WC; fpup fp41 --vanish-for 4; waitfor '[ "$(st1)" = idle ]' 100

# ----- a named sender: no flag, --new -----
sj -j --from /a one; A1=$SID
sj -j --from /a two
c "41.1 no flag, from /a, twice: one session (turn 2 of the same, its current one)" bash -c '[ "$1" = "$2" ] && [ "$3" = "$1" ] && printf %s "$0" | grep -q "turn 2 on "' "$OUT" "$A1" "$SID" "$(cur /a)"
PA1=$(pof "$A1")
sj -j --new --from /a three; A2=$SID
c "41.2 --new from /a answered: the new one is its current one" [ "$(cur /a)" = "$A2" ]
c "41.2 ... W took the old one off the page and forgot it" waitfor 'rmd "$PA1" && [ -z "$(stg "$A1")" ]' 100
NR=$(grep -c '"ev": "rm"' "$W/fp41.log"); md41 sent; sj --new --from /a four; A3=$SID; md41 echo
c "41.2 --new from /a, 3 (no whole answer): the new id on the last line" bash -c '[ "$0" = 3 ] && [[ $1 == s* ]] && [ "$1" != "$2" ]' "$RC" "$A3" "$A2"
c "41.2 ... W took the new one off; the old one is still its current one" waitfor '[ "$(grep -c "\"ev\": \"rm\"" "$W/fp41.log")" -gt "$NR" ] && [ -z "$(stg "$A3")" ] && [ "$(cur /a)" = "$A2" ]' 100

# ----- the person (-): no flag, --new -----
sj -j hello; H1=$SID
sj -j --new again; H2=$SID
c "41.3 --new from - answered: the old one kept, the new one current" bash -c '[ "$0" = kept ] && [ "$1" = current ]' "$(stg "$H1")" "$(stg "$H2")"
md41 sent; sj --new and; H3=$SID; md41 echo
c "41.3 --new from -, 3: the new one stays, current; the one before kept" bash -c '[ "$3" = 3 ] && [ "$0" = current ] && [ "$1" = kept ] && [ "$2" = kept ]' "$(stg "$H3")" "$(stg "$H2")" "$(stg "$H1")" "$RC"
sj -j no flag now
c "41.3 ... a send with no flag goes on in it" [ "$SID" = "$H3" ]

# ----- --throwaway, --keep -----
NR=$(grep -c '"ev": "rm"' "$W/fp41.log"); sj -j --throwaway --from /t once; T1=$SID
t "41.4 --throwaway -> 0 (answered)" 0 '"session": "s[0-9]+"'
c "41.4 ... gone after its answer: W took it off the page, ls has it no more" waitfor '[ -z "$(stg "$T1")" ] && [ "$(grep -c "\"ev\": \"rm\"" "$W/fp41.log")" -gt "$NR" ]' 100
c "41.4 ... (and it was nobody's current one)" [ -z "$(cur /t)" ]
sj -j --throwaway --keep --from /t kept; T2=$SID
c "41.5 --throwaway --keep: still there, kept" [ "$(stg "$T2")" = kept ]
sj -j --new --keep --from /a five; A4=$SID
c "41.5 --new --keep from /a: the old one kept (not taken off), the new one current" bash -c '[ "$0" = kept ] && [ "$1" = current ]' "$(stg "$A2")" "$(stg "$A4")"

# ----- the caller hangs up mid-send -----
NR=$(grep -c '"ev": "rm"' "$W/fp41.log"); rm -f "$W/h41"; md41 slow:20
hangup "$WC/.sock" "webchat send --new --from /h hang up on me" "$W/h41" & H41=$!
c "41.6 (a --new from /h on the page, its new id given)" waitfor '"$C" "$WC" webchat queue | sed -n 2p | cut -f3 | grep -q "^s"' 100
HS=$("$C" "$WC" webchat queue | sed -n 2p | cut -f3)
touch "$W/h41"; wait "$H41"
c "41.6 the caller hung up mid-send: W took the new one off" waitfor '[ -z "$(stg "$HS")" ] && [ "$(grep -c "\"ev\": \"rm\"" "$W/fp41.log")" -gt "$NR" ]' 200
md41 echo; waitfor '[ "$(st1)" = idle ]' 200

# ----- an rm the page refuses: removing, tried again -----
sj -j --from /r one; R1=$SID; PR1=$(pof "$R1"); NJ=$(grep -c '"op": "rm"' "$W/fp41.log")
md41 rmfail; sj -j --new --from /r two
c "41.7 the old one of /r: the page refuses W's rm, stage removing" waitfor '[ "$(grep -c "\"op\": \"rm\"" "$W/fp41.log")" -gt "$NJ" ] && [ "$(stg "$R1")" = removing ]' 100
xt "41.7 ... a send to it -> 4 (W is taking it off)" 4 'W is taking it off' "$C" "$WC" webchat send --session "$R1" hi
md41 echo
c "41.7 ... W tries again by itself and it is off: ls has it no more" waitfor 'rmd "$PR1" && [ -z "$(stg "$R1")" ]' 200
c "41.7 ... (W/log: off the page, after a failed try)" grep -q "rm $R1: off the page" "$WC/log"

# ----- names -----
sj -j --from /n1 a; S1=$SID; sj -j --from /n2 b; S2=$SID
c "41.9 two names, no flag: one session each, each its current one" bash -c '[ "$0" != "$1" ] && [ "$2" = "$0" ] && [ "$3" = "$1" ]' "$S1" "$S2" "$(cur /n1)" "$(cur /n2)"
md41 slow:1
printf 'first' | "$C" "$WC" webchat send --from /same > "$W/same41a.out" 2>&1 & Q1=$!
printf 'second' | "$C" "$WC" webchat send --from /same > "$W/same41b.out" 2>&1 & Q2=$!
wait "$Q1" "$Q2"; md41 echo
c "41.10 one name, two sends at once (no flag): both in one session, turns 1 and 2 of one page" bash -c '[ "$("$0" "$1" webchat ls | awk -F"\t" "\$5 == \"/same\"" | grep -c .)" = 1 ] && [ "$(cat "$2" "$3" | grep -o "on p[0-9]*" | sort -u | grep -c .)" = 1 ] && cat "$2" "$3" | grep -q "^turn 2 on"' "$C" "$WC" "$W/same41a.out" "$W/same41b.out"

# ----- --model on a session -----
xt "41.12 send --session with --model -> 2" 2 'go with --new or --throwaway only' "$C" "$WC" webchat send --session "$S1" --model m1 hi
xt "41.12 ... no flag (the sender's current one) with --effort -> 2" 2 'go with --new or --throwaway only' "$C" "$WC" webchat send --from /n1 --effort e1 hi

# ----- the transfer's paste does not go into the person's (-) session -----
HC=$(cur -); PH=$(pof "$HC"); mkdir -p "$W/x41"
printf '%s' '{"system": "SYS41", "history": [{"role": "user", "text": "PASTE41 hello"}], "round": [{"id": "u1", "text": ""}], "tools": []}' | AOS_AGENT_SELF=$W/x41 timeout -k 2 30 "$ME/webchat-llm" "$WC" > "$W/x41.out" 2>&1
c "41.15 webchat-llm as a wca's llm: its paste opened a session of its own (from X), not the person's" bash -c 'python3 -c "import json,sys; L=[json.loads(l) for l in open(sys.argv[1]) if l.strip().endswith(\"}\")]; j=[e for e in L if e[\"ev\"] == \"job\" and \"PASTE41\" in (e[\"text\"] or \"\")]; assert len(j) == 1 and j[0][\"conv\"] is None, j" "$0" && [ -n "$("$1" "$2" webchat ls | awk -F"\t" -v x="$3" "\$5 == x && \$6 == \"current\"")" ]' "$W/fp41.log" "$C" "$WC" "$W/x41"
c "41.15 ... the person's session is still current, and nothing of the paste went to its page" bash -c '[ "$("$0" "$1" webchat ls | awk -F"\t" -v i="$2" "\$1 == i {print \$6}")" = current ] && python3 -c "import json,sys; L=[json.loads(l) for l in open(sys.argv[1]) if l.strip().endswith(\"}\")]; assert not [e for e in L if e[\"ev\"] == \"job\" and e[\"conv\"] == sys.argv[2] and \"PASTE41\" in (e[\"text\"] or \"\")]" "$3" "$4"' "$C" "$WC" "$HC" "$W/fp41.log" "$PH"
# ----- no page id: rm-by-hand -----
md41 vanish:sent; x "$C" "$WC" webchat send --new --from /n vanish; N1=$(printf '%s\n' "$OUT" | tail -1)
t "41.8 --new from /n, the tab went away after sent, no id from the page -> 3" 3 'the tab went away'
md41 echo
c "41.8 ... stage rm-by-hand (W cannot take it off)" [ "$(stg "$N1")" = rm-by-hand ]
c "41.8 (status looked at again)" waitfor '"$C" "$WC" webchat status | grep -q "^rm-by-hand"' 100
xt "41.8 ... status lists it" 0 '^rm-by-hand: 1 session W cannot take off the page' "$C" "$WC" webchat status
"$C" "$WC" webchat forget "$N1" > /dev/null
c "41.8 ... forgotten: the line goes" waitfor '! "$C" "$WC" webchat status | grep -q "^rm-by-hand"' 100

c "41.16 W/log: no message or page id" bash -c '! sed "s#$1##g" "$0/log" | grep -q -e PASTE41 -e "hang up on me" -e "turn [0-9]" -e "p[0-9][0-9]*\\b"' "$WC" "$W"
wcstop

# ----- max_sessions -----
wcsrc "$W/s41m" '{"port": 0, "limit": 100000, "running": 1, "gap": 0, "timeout": 30, "features": ["rm"], "gone": 3, "max_sessions": 2}'
wcup "$W/s41m"; fpup fp41m; FP41M=$FP; waitfor '[ "$(st1)" = idle ]' 100
sj -j --from /m1 a; M1=$SID; sj -j --from /m2 b
xt "41.11 max_sessions 2, two named senders' sessions: a third name -> 5" 5 'max_sessions 2 reached' "$C" "$WC" webchat send --from /m3 c
c "41.11 (status looked at again)" waitfor '"$C" "$WC" webchat status | grep -q "^max_sessions"' 100
xt "41.11 ... status: one more line" 0 '^max_sessions: 2 reached' "$C" "$WC" webchat status
xt "41.11 ... /m1 goes on in its own (no new session) -> 0" 0 '^turn 2 on ' "$C" "$WC" webchat send --from /m1 d
for i in 1 2 3; do x "$C" "$WC" webchat send --new "person $i"; done
c "41.11 ... the person (-) opens as many as it likes: three --new -> 0, five sessions in ls" bash -c '[ "$0" = 0 ] && [ "$("$1" "$2" webchat ls | grep -c .)" = 5 ]' "$RC" "$C" "$WC"
"$C" "$WC" webchat forget "$M1" > /dev/null
c "41.11 ... one forgotten: the status line goes" waitfor '! "$C" "$WC" webchat status | grep -q "^max_sessions"' 100
xt "41.11 ... and /m3 gets one -> 0" 0 '^turn 1 on ' "$C" "$WC" webchat send --from /m3 c
wcstop; kill "$FP41M" 2>/dev/null; WC=$W41
