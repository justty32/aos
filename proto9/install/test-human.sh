# test-human.sh: install/test.sh section 7 (user 12-09 paragraphs 303, 304, 307): src/human, a human as a plain agent (no model; its llm is human-llm) -- mail in and out, ask gets the fixed line, park mode with hu, stop and start. Sourced by test.sh after section 6. Not a script of its own.
echo; echo "# 7. src/human: a human as an agent (user 12-09 paragraphs 303, 304, 307)"
S7=$H/src/human; HU=$H/lib/agent-1207/hu
c "7.1 src/human: .exec runs; agent/llm is the tree's human-llm --mode ack (relative); no new_mail hook; ext lists llm-self only" \
  bash -c '[ -x "$0/.exec" ] && read -r f r < "$0/agent/llm" && case "$f" in /*) false;; esac && [ "$(realpath -m "$0/agent/$f")" = "$1/lib/agent-1207/human-llm" ] && [ "$r" = "--mode ack" ] && [ ! -e "$0/agent/hooks" ] && [ "$(cat "$0/agent/meta.json")" = "{\"ext\": [\"llm-self\"]}" ] && [ -x "$1/lib/agent-1207/hu" ]' "$S7" "$H"
K7=$R/K7
kernel "$K7" > "$R/kernel7.out" 2>&1 & KPID=$!
waitfor '[ -S "$K7/.sock" ]' 300 || true
OUT=$(aos req "$K7" kernel exec "$S7" 2>&1); rc=$?
[ $rc = 0 ] && [ "$(printf '%s\n' "$OUT" | tail -1)" = human ] && ok "7.2 kernel exec \$AOS_HOME/src/human -> 0, id human" || no "7.2 kernel exec src/human" "rc=$rc: $OUT"
OUT=$(aos req "$K7" kernel exec "$H/src/alice" 2>&1)
X7=$K7/kernel/procs/human; A7=$K7/kernel/procs/alice
waitfor '[ -S "$X7/agent/.sock" ] && [ -S "$A7/agent/.sock" ]' 300 && ok "7.3 human and alice are up" || no "7.3 human and alice up" "$OUT"
OUT=$(echo "please check the log" | aos req "$A7" agent mail send --to "$X7" --status REQUEST "check log" 2>&1); rc=$?
[ $rc = 0 ] && ok "7.4 alice mails the human -> 0" || no "7.4 alice mails the human" "rc=$rc: $OUT"
OUT=$(aos req "$X7" agent mail ls 2>&1)
printf '%s\n' "$OUT" | grep -q "^1	in	new	REQUEST	$A7	.*	check log\$" && ok "7.5 the human's mail ls: 1 in new REQUEST from alice 'check log'" || no "7.5 mail ls" "$OUT"
OUT=$(sleep 2 | aos req "$X7" agent mail ls 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q 'check log$' && ok "7.5b mail ls with a stdin left open (a pipe) -> 0, no python abort (mail-exec exits as aos req does)" || no "7.5b mail ls, stdin open" "rc=$rc: $OUT"
OUT=$(aos req "$X7" agent mail show --keep 1 2>&1)
printf '%s\n' "$OUT" | grep -q 'please check the log' && ok "7.6 mail show --keep 1: the text" || no "7.6 mail show" "$OUT"
OUT=$(aos req "$X7" agent history ls 2>&1)
[ -z "$OUT" ] && ok "7.7 no new_mail hook: the letter did not start a round (history empty)" || no "7.7 history empty" "$OUT"
echo "nothing odd" | aos req "$X7" agent mail send --re 1 --status DONE "log looks fine" >/dev/null 2>&1
echo "lunch at 12?" | aos req "$X7" agent mail send --to "$A7" --status REQUEST "a question" >/dev/null 2>&1
OUT=$(aos req "$A7" agent mail ls 2>&1)
printf '%s\n' "$OUT" | grep -q "	in	new	DONE	$X7	.*	log looks fine\$" && printf '%s\n' "$OUT" | grep -q "	in	new	REQUEST	$X7	.*	a question\$" \
  && ok "7.8 the human replies (--re 1) and mails on its own (--to alice): alice has both, from the human" || no "7.8 reply and mail" "$OUT"
OUT=$(aos req "$X7" agent ask --from "$A7" "what is 2+2?" 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q '^This is a human, not a model\. Your message was received; the reply will come back by mail' \
  && ok "7.9 ask (default ack mode) -> 0, the fixed line" || no "7.9 ask gets the fixed line" "rc=$rc: $OUT"
OUT=$(X=$X7 "$HU" mode park 2>&1); rc=$?
[ $rc = 0 ] && aos req "$X7" agent llm 2>&1 | grep -q 'human-llm --mode park$' && ok "7.10 hu mode park -> the llm is human-llm --mode park" || no "7.10 hu mode park" "rc=$rc: $OUT"
OUT=$(aos req "$X7" agent ask --from "$A7" "can you review PR 12?" 2>&1); rc=$?
M=$(printf '%s\n' "$OUT" | tail -1)
[ $rc = 3 ] && ok "7.11 ask in park mode -> 3 (parked), its id $M" || no "7.11 ask in park mode -> 3" "rc=$rc: $OUT"
OUT=$(X=$X7 "$HU" wait 2>&1)
printf '%s\n' "$OUT" | grep -q "^talk: $M\$" && printf '%s\n' "$OUT" | grep -q 'can you review PR 12?' && ok "7.12 hu wait: the round on the desk with its text" || no "7.12 hu wait" "$OUT"
OUT=$(X=$X7 "$HU" answer "$M" "yes, after lunch" 2>&1); rc=$?
waitfor '[ "$(aos req "$X7" agent listen "$M" 2>/dev/null)" = "yes, after lunch" ]' 100 && ok "7.13 hu answer $M -> listen $M gives the answer" || no "7.13 hu answer, listen" "rc=$rc: $OUT / $(aos req "$X7" agent listen "$M" 2>&1)"
OUT=$(aos req "$X7" agent ask --from "$A7" "drop me" 2>&1); M2=$(printf '%s\n' "$OUT" | tail -1)
aos req "$X7" agent ctl cancel "$M2" >/dev/null 2>&1
OUT=$(X=$X7 "$HU" wait 2>&1)
! printf '%s\n' "$OUT" | grep -q '^talk:' && [ ! -e "$X7/human-desk/pending/$M2.json" ] \
  && ok "7.14 a round dropped by agent ctl cancel leaves the desk at the next hu wait" || no "7.14 cancel clears the desk" "$OUT"
OUT=$(aos req "$X7" agent ask --from "$A7" "later" 2>&1); M3=$(printf '%s\n' "$OUT" | tail -1)
aos req "$K7" kernel kill human >/dev/null 2>&1
waitfor '[ ! -S "$X7/agent/.sock" ]' 100 || true
OUT=$(echo "while down" | aos req "$A7" agent mail send --to "$X7" --status PROGRESS "while you were down" 2>&1); rc=$?
[ $rc = 0 ] && ok "7.15 kernel kill human; alice mails it while it is down -> 0" || no "7.15 mail while down" "rc=$rc: $OUT"
aos req "$K7" kernel start human >/dev/null 2>&1
waitfor '[ -S "$X7/agent/.sock" ]' 300 || true
OUT=$(aos req "$X7" agent mail ls 2>&1)
printf '%s\n' "$OUT" | grep -q '	check log$' && printf '%s\n' "$OUT" | grep -q '	while you were down$' && ok "7.16 kernel start human: the old letters and the one sent while down are all there" || no "7.16 letters after start" "$OUT"
OUT=$(aos req "$X7" agent status 2>&1)
printf '%s\n' "$OUT" | grep -q "^parked: $M3 " && grep -q 'human-llm --mode park' <<<"$(aos req "$X7" agent llm 2>&1)" \
  && ok "7.17 ... still in park mode, the round $M3 still parked" || no "7.17 park mode after start" "$OUT"
X=$X7 "$HU" answer "$M3" "back now" >/dev/null 2>&1
waitfor '[ "$(aos req "$X7" agent listen "$M3" 2>/dev/null)" = "back now" ]' 100 && ok "7.18 ... and hu answer $M3 after the restart reaches the asker (listen)" || no "7.18 answer after restart"
OUT=$(X=$X7 "$HU" mode ack 2>&1); OUT=$(aos req "$X7" agent ask "hi" 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q '^This is a human' && ok "7.19 hu mode ack: ask gets the fixed line again" || no "7.19 back to ack" "rc=$rc: $OUT"
OUT=$(aos req "$X7" log 2>&1)
! printf '%s' "$OUT" | grep -q Traceback && ok "7.20 no Traceback in the human's log" || no "7.20 Traceback in the log"
for p in human alice; do aos req "$K7" kernel kill "$p" >/dev/null 2>&1; done
kill "$KPID" 2>/dev/null; wait "$KPID" 2>/dev/null; KPID=
