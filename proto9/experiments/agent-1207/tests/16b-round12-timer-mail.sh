# tests/16b-round12-timer-mail.sh: run.sh section 16, second half (from 16.3; split off tests/16-round12.sh 12-09, the 300-line limit): timer 0.2.0 (agent rules 51-55), mail 0.2.1 (agent rules 56-60); sourced by run.sh right after 16-round12.sh, it goes on from the state that one left (the hooks and the tick target made there). Not a script of its own.
# --- timer 0.2.0 (agent rules 51-55) ---
newagent; PT=$P; IT=$ID
"$C" "$PT" agent hook timer_failed add --name log16 "$W/h/log16" >/dev/null
xt "16.3 timer rule 3: ls with no timer -> 0, nothing" 0 '' "$C" "$PT" agent timer ls
c "16.3 ... (empty)" [ -z "$OUT" ]
IN='stdin kept' xt "16.3 timer rule 2: add --every 1 -- <target> argv -> 0, the last line the name (t1)" 0 '^t1$' "$C" "$PT" agent timer add --every 1 -- "$W/tick" 0
xt "16.3 timer rule 3: ls: name TAB next (local, with zone) TAB schedule TAB missed TAB last exit (- not called yet) TAB target" 0 "^t1${TAB}${TSL}${TAB}every 1${TAB}once${TAB}-${TAB}$W/tick 0\$" "$C" "$PT" agent timer ls
c "16.3 timer rule 4: it calls the target: AOS_TIMER=t1, AOS_AGENT_SELF=the agent, cwd = the agent's, the stdin given at add, the argv" waitfor "grep -qx 't1 self=$PT cwd=$PT in=stdin kept argv=0' '$W/ticks.t1'" 60
c "16.3 ... every 1 s" waitfor '[ "$(wc -l < "$W/ticks.t1")" -ge 3 ]' 80
xt "16.3 ... the last exit is 0 now" 0 "^t1${TAB}${TSL}${TAB}every 1${TAB}once${TAB}0${TAB}" "$C" "$PT" agent timer ls
mkdir -p "$W/tcwd"; "$C" "$PT" cwd set "$W/tcwd"
c "16.3 timer rule 4: cwd = the agent's cwd now (after cwd set)" waitfor "grep -q 'cwd=$W/tcwd ' '$W/ticks.t1'" 60
xt "16.3 timer rule 1: the timer proc is not in a kernel: X kernel ls is empty" 0 '' "$C" "$PT" kernel ls
c "16.3 ... (empty), and K kernel ls has no timer either" bash -c '[ -z "$0" ] && ! "$1" "$2" kernel ls | grep -qi timer' "$OUT" "$C" "$K"
c "16.3 ... it is a process of its own (./timerproc $PT)" [ -n "$(pgrep -f "timerproc $PT\$")" ]
xt "16.3 timer rule 3: rm t1 -> 0" 0 '' "$C" "$PT" agent timer rm t1
N1=$(wc -l < "$W/ticks.t1"); sleep 1.5
c "16.3 ... no more calls; ls empty" bash -c '[ "$(wc -l < "$0")" -le $(($1 + 1)) ] && [ -z "$("$2" "$3" agent timer ls)" ]' "$W/ticks.t1" "$N1" "$C" "$PT"
xt "16.3 ... rm a name that is not there -> 1" E1 'no timer named "t1"' "$C" "$PT" agent timer rm t1
xt "16.3 timer rule 2: names go on, never used again (t2, not t1)" 0 '^t2$' "$C" "$PT" agent timer add --every 1h -- "$W/tick"
xt "16.3 ... --name N" 0 '^my-timer$' "$C" "$PT" agent timer add --name my-timer --every 10m -- "$W/tick"
xt "16.3 ... the name taken -> 1" E1 'is taken' "$C" "$PT" agent timer add --name my-timer --every 10m -- "$W/tick"
xt "16.3 ... a name that is not an event id (hook rule 3) -> 2" E2 'bad name' "$C" "$PT" agent timer add --name 'a.b' --every 10m -- "$W/tick"
xt "16.3 ... D: 10m (ls shows the schedule)" 0 "^my-timer${TAB}${TSL}${TAB}every 10m${TAB}once${TAB}-${TAB}$W/tick\$" "$C" "$PT" agent timer ls
xt "16.3 ... D 0 -> 2" E2 'bad D "0"' "$C" "$PT" agent timer add --every 0 -- "$W/tick"
xt "16.3 ... D 1.5 -> 2 (whole seconds)" E2 'bad D' "$C" "$PT" agent timer add --every 1.5 -- "$W/tick"
xt "16.3 ... D 10x -> 2" E2 'bad D' "$C" "$PT" agent timer add --after 10x -- "$W/tick"
xt "16.3 ... both --every and --after -> 2" E2 'give one of' "$C" "$PT" agent timer add --every 1 --after 1 -- "$W/tick"
xt "16.3 ... none of them -> 2" E2 'give one of' "$C" "$PT" agent timer add -- "$W/tick"
xt "16.3 ... no '--' before the target -> 2 (our reading: '--' is a must)" E2 '"--" before the target is a must' "$C" "$PT" agent timer add --every 1 "$W/tick"      # 規範沒寫，原型取的（洞 115）
xt "16.3 ... a relative target -> 2 (absolute paths only, kernel rule 9)" E2 'relative path' "$C" "$PT" agent timer add --every 1 -- tick
xt "16.3 ... a one-time --at that is past -> 1" E1 'is past already' "$C" "$PT" agent timer add --at 2020-01-01T00:00 -- "$W/tick"
xt "16.3 ... --at past with --every 1d: on that grid, the next one to come" 0 '^t3$' "$C" "$PT" agent timer add --at 2020-01-01T09:00 --every 1d -- "$W/tick"
WANT=$(python3 -c 'import datetime,time; t=datetime.datetime(2020,1,1,9,0).timestamp(); n=time.time(); k=int((n-t)//86400)+1; print(datetime.datetime.fromtimestamp(t+k*86400).astimezone().isoformat(timespec="seconds"))')
xt "16.3 ... (next $WANT)" 0 "^t3${TAB}$(ere "$WANT")${TAB}at " "$C" "$PT" agent timer ls
xt "16.3 ... --at with a zone (ISO 8601): next in local time" 0 '^t4$' "$C" "$PT" agent timer add --at 2099-01-01T00:00:00+00:00 -- "$W/tick"
WANT=$(python3 -c 'import datetime; print(datetime.datetime.fromisoformat("2099-01-01T00:00:00+00:00").astimezone().isoformat(timespec="seconds"))')
xt "16.3 ... ($WANT)" 0 "^t4${TAB}$(ere "$WANT")${TAB}at $(ere "$WANT")${TAB}once${TAB}-${TAB}" "$C" "$PT" agent timer ls
xt "16.3 ... --at 09:00 (the next 09:00)" 0 '^t5$' "$C" "$PT" agent timer add --at 09:00 -- "$W/tick"
WANT=$(python3 -c 'import datetime; n=datetime.datetime.now().astimezone(); t=n.replace(hour=9, minute=0, second=0, microsecond=0); t = t if t > n else (n + datetime.timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0); print(t.isoformat(timespec="seconds"))')
xt "16.3 ... ($WANT)" 0 "^t5${TAB}$(ere "$WANT")${TAB}" "$C" "$PT" agent timer ls
xt "16.3 timer rule 3: ls -j: one JSON a line" 0 '' "$C" "$PT" agent timer ls -j      # 規範沒寫，原型取的（洞 120）
c "16.3 ... (5 lines, names t2 my-timer t3 t4 t5)" python3 -c 'import json,sys; L=[json.loads(l) for l in sys.argv[1].splitlines()]; assert [x["name"] for x in L] == ["t2", "my-timer", "t3", "t4", "t5"] and L[1]["schedule"] == "every 10m" and L[1]["last"] is None' "$OUT"
for n in t2 my-timer t3 t4 t5; do "$C" "$PT" agent timer rm "$n"; done
xt "16.3 timer rule 2: --after 1 is called once, then off the list" 0 '^t6$' "$C" "$PT" agent timer add --after 1 -- "$W/tick" 0      # 規範沒寫，原型取的（洞 117）
c "16.3 ... called once" waitfor '[ "$(wc -l < "$W/ticks.t6" 2>/dev/null)" = 1 ]' 60
c "16.3 ... and gone from ls (still once after 1.5 s)" bash -c 'sleep 1.5; [ -z "$("$0" "$1" agent timer ls)" ] && [ "$(wc -l < "$2")" = 1 ]' "$C" "$PT" "$W/ticks.t6"
xt "16.3 timer rule 2: the target is not checked at add" 0 '^t7$' "$C" "$PT" agent timer add --after 1 -- "$W/nosuch-target"
c "16.3 timer rule 6: a target that cannot be called fails: timer_failed {\"agent\", \"name\", \"target\", \"exit\", \"output\"}" waitfor "je 'any(ev == \"timer_failed\" and e.get(\"agent\") == \"$PT\" and e.get(\"name\") == \"t7\" and e.get(\"target\") == \"$W/nosuch-target\" and e.get(\"exit\") == 127 for ev, e in L)'" 60
IN='secret-stdin' xt "16.3 timer rule 6: exit non-0 -> failed, not tried again" 0 '^t8$' "$C" "$PT" agent timer add --after 1 -- "$W/tick" 3
c "16.3 ... timer_failed exit 3, output = its last lines" waitfor "je 'any(ev == \"timer_failed\" and e.get(\"name\") == \"t8\" and e.get(\"exit\") == 3 and e.get(\"output\") == \"tick says boom\" for ev, e in L)'" 60
xt "16.3 timer rule 2: -t 1 and a target that takes 3 s: timed out = failed" 0 '^t9$' "$C" "$PT" agent timer add --after 1 -t 1 -- "$W/tick" 0 3
c "16.3 ... timer_failed exit 124" waitfor "je 'any(ev == \"timer_failed\" and e.get(\"name\") == \"t9\" and e.get(\"exit\") == 124 for ev, e in L)'" 80
c "16.3 timer rule 7: the log: '<time> timer: t8 failed (exit 3): ...' (and t7, t9); the stdin given at add is not in it" bash -c 'grep -qE "^$1 timer: t8 failed \(exit 3\): $2/tick 3\$" "$0/log" && grep -qE "^$1 timer: t7 failed \(exit 127\)" "$0/log" && grep -qE "^$1 timer: t9 failed \(timed out after 1 s\)" "$0/log" && ! grep -q "secret-stdin\|stdin kept\|tick says boom" "$0/log"' "$PT" "$TS" "$W"
c "16.3 ... a call that went well is not logged (t1, t6: no line)" bash -c '! grep -qE "timer: (t1|t6) " "$0/log"' "$PT"
c "16.3 ... its own start: '<time> timer: started (0 timer(s))'" grep -qE "^$TS timer: started \(0 timer\(s\)\)\$" "$PT/log"
xt "16.3 timer rule 4: a call that has not ended when the next time comes: that time is skipped" 0 '^t10$' "$C" "$PT" agent timer add --every 1 -- "$W/tick" 0 2.5      # 規範沒寫，原型取的（洞 116）
c "16.3 ... ('t10 skipped' in the log)" waitfor 'grep -qE "^$TS timer: t10 skipped: its last call has not ended\$" "$PT/log"' 100
"$C" "$PT" agent timer rm t10
xt "16.3 timer rule 4: no --from is added (the target is aos req X agent say)" 0 '^t11$' "$C" "$PT" agent timer add --after 1 -- "$AOSD/aos" req "$PT" agent say said by the timer
c "16.3 ... (in the history, with no from)" waitfor "hj '$PT' 'any(e.get(\"text\") == \"said by the timer\" and e.get(\"from\") is None for e in L)'" 60
"$C" "$PT" agent ctl pause >/dev/null
xt "16.3 timer rule 8: paused: the timer calls all the same (say -> waits for the next round)" 0 '^t12$' "$C" "$PT" agent timer add --after 1 -- "$AOSD/aos" req "$PT" agent say while paused
c "16.3 ... (t12 called: off the list; the agent still paused)" waitfor '[ -z "$("$C" "$PT" agent timer ls)" ] && [ "$(ast "$PT")" = paused ]' 60
"$C" "$PT" agent ctl resume >/dev/null
c "16.3 ... answered after resume" waitfor "hj '$PT' 'any(e.get(\"text\") == \"echo: while paused\" for e in L)'" 60
# missed (timer rule 5), kept (agent rule 52)
"$C" "$PT" agent timer add --name mo --every 2 --missed once -- "$W/tick" >/dev/null
"$C" "$PT" agent timer add --name ms --every 5 --missed skip -- "$W/tick" >/dev/null
"$C" "$PT" agent timer add --name os --after 2 -- "$W/tick" >/dev/null
"$C" "$PT" agent timer add --name keepme --every 1d -- "$W/tick" 5 >/dev/null
x "$C" "$PT" agent timer ls; LS0=$(printf '%s\n' "$OUT" | grep '^keepme' | cut -f1,3-)
"$C" "$K" kernel kill "$IT"; rm -f "$W/ticks.mo" "$W/ticks.ms" "$W/ticks.os"
c "16.3 agent rules 9, 53: the agent stopped: its timer proc too" waitfor '[ -z "$(pgrep -f "timerproc $PT\$")" ]'
sleep 5.5
c "16.3 ... nothing called while it is stopped" bash -c '[ ! -e "$0/ticks.mo" -a ! -e "$0/ticks.ms" -a ! -e "$0/ticks.os" ]' "$W"
"$C" "$K" kernel start "$IT"; waitfor '[ -S "$PT/.sock" ]'
c "16.3 timer rule 5: missed while stopped, --missed once: called once when it is back" waitfor '[ "$(wc -l < "$W/ticks.mo" 2>/dev/null)" = 1 ]' 60      # 規範沒寫，原型取的（洞 116）
c "16.3 ... the one called once (--after) is called however late, and gone" waitfor '[ "$(wc -l < "$W/ticks.os" 2>/dev/null)" = 1 ] && ! "$C" "$PT" agent timer ls | grep -q "^os"' 60
c "16.3 ... --missed skip: not called now" [ ! -e "$W/ticks.ms" ]
c "16.3 timer rule 7: the log says so (missed, called once / not called / called now)" bash -c 'grep -qE "^$1 timer: mo missed [0-9]+ time\(s\); calling it once now \(--missed once\)\$" "$0/log" && grep -qE "^$1 timer: ms missed [0-9]+ time\(s\); not calling it \(--missed skip\)\$" "$0/log" && grep -qE "^$1 timer: os missed its time" "$0/log"' "$PT" "$TS"
c "16.3 ... then back on the grid: ms is called at its next time" waitfor '[ -e "$W/ticks.ms" ]' 120
xt "16.3 agent rule 52: the list is kept (name, schedule, missed, last exit, target)" 0 '' "$C" "$PT" agent timer ls
c "16.3 ... (keepme the same)" [ "$(printf '%s\n' "$OUT" | grep '^keepme' | cut -f1,3-)" = "$LS0" ]
xt "16.3 ... the names go on after a restart (t13)" 0 '^t13$' "$C" "$PT" agent timer add --every 1d -- "$W/tick"
for n in mo ms keepme t13; do "$C" "$PT" agent timer rm "$n"; done
# agent rule 53: a running call is ended when the agent stops; the order at start
"$C" "$PT" agent timer add --name long --after 1 -t 60 -- "$W/tick" 0 30 >/dev/null
waitfor '[ -n "$(pgrep -f "$W/tick 0 30")" ]' 60
"$C" "$K" kernel kill "$IT"
c "16.3 agent rule 53: stopped while the timer calls a target: the call is ended" waitfor '[ -z "$(pgrep -f "$W/tick 0 30")" ]' 60
"$C" "$K" kernel start "$IT"; waitfor '[ -S "$PT/.sock" ]'
SSTT=$W/src-tstart; mkdir -p "$SSTT/agent/hooks/started/notify"; ln -s "$ME/agent-src" "$SSTT/.exec"; echo "$ME/fake-llm" > "$SSTT/agent/llm"
cat > "$SSTT/agent/hooks/started/notify/add-timer" <<EOF
#!/bin/sh
# add-timer: started hook: adds a timer right away (agent rule 53: the timer is opened after started; the call waits for it)
a=\$(python3 -c 'import json,sys; print(json.load(sys.stdin)["agent"])')
"$AOSD/aos" req "\$a" agent timer add --name from-started --every 1d -- /bin/true < /dev/null > "$W/tstart.out"; echo "rc=\$?" >> "$W/tstart.out"
EOF
chmod +x "$SSTT/agent/hooks/started/notify/add-timer"
newagent "$SSTT"; PTS=$P
c "16.3 agent rule 53: a timer call from the started hook (before the timer proc is up) waits for it: 0" waitfor 'grep -qx "rc=0" "$W/tstart.out" && grep -qx from-started "$W/tstart.out"' 100      # 規範沒寫，原型取的（洞 119）
xt "16.3 ... (it is in the list)" 0 "^from-started${TAB}" "$C" "$PTS" agent timer ls
# agent rules 54, 55
TP=$(pgrep -f "timerproc $PT\$"); kill -9 $TP
c "16.3 agent rule 54: the timer proc dies: the agent starts it again" waitfor '[ -n "$(pgrep -f "timerproc $PT\$")" ] && [ "$(pgrep -f "timerproc $PT\$")" != "$TP" ]' 100
xt "16.3 ... (timer ls works)" 0 '' "$C" "$PT" agent timer ls
"$C" "$K" kernel kill "$IT"; mv "$PT/agent/timer" "$PT/agent/timer.away"; echo 'not a folder' > "$PT/agent/timer"
"$C" "$K" kernel start "$IT"; waitfor '[ -S "$PT/.sock" ]'
c "16.3 agent rule 54: it does not come up 3 times in a row: not started again, a warning in status" waitfor '"$C" "$PT" agent status | grep -q "^warning: timer: the timer proc did not come up 3 times in a row"' 100      # 規範沒寫，原型取的（洞 118）
xt "16.3 ... X agent timer ... -> 1, said in English" E1 'did not come up 3 times in a row' "$C" "$PT" agent timer ls
c "16.3 ... the log says so" grep -qE "^$TS agent: the timer proc did not come up 3 times in a row; not starting it again\$" "$PT/log"
"$C" "$K" kernel kill "$IT"; rm "$PT/agent/timer"; mv "$PT/agent/timer.away" "$PT/agent/timer"; "$C" "$K" kernel start "$IT"; waitfor '[ -S "$PT/.sock" ]'
xt "16.3 ... started again (kernel start): it is back" 0 '' "$C" "$PT" agent timer ls
waitfor '[ -n "$(pgrep -f "timerproc $PT\$")" ]'; TP=$(pgrep -f "timerproc $PT\$"); APID=$(procof "$PT")
kill -9 $APID
c "16.3 agent rule 55: the agent is gone (kill -9): its timer proc ends by itself" waitfor '! kill -0 '"$TP"' 2>/dev/null' 100
waitfor 'lsl "$K" "$IT${TAB}stopped${TAB}$S"'; "$C" "$K" kernel start "$IT" >/dev/null; waitfor '[ -S "$PT/.sock" ]'

# --- mail 0.2.1 (agent rules 56-60) ---
newagent; MA=$P; IMA=$ID; newagent; MB=$P; IMB=$ID; newagent; MC=$P; IMC=$ID
for r in "$MA" "$MB" "$MC"; do "$C" "$r" agent hook new_mail add --name log16 "$W/h/log16" >/dev/null; done
"$C" "$MB" agent hook started add --name log16 "$W/h/log16" >/dev/null
c "16.4 agent rule 57: X/agent/mail/.exec is there (a link to ./mail-exec)" [ -L "$MB/agent/mail/.exec" -a "$(readlink "$MB/agent/mail/.exec")" = "$ME/mail-exec" ]
xt "16.4 agent rule 59: the source's default notify hook on new_mail is mail_notify" 0 "^mail_notify${TAB}notify${TAB}$S/agent/hooks/new_mail/notify/mail_notify\$" "$C" "$MB" agent hook new_mail ls
xt "16.4 mail rule 8: ls with no letter -> 0, nothing" 0 '' "$C" "$MB" agent mail ls
LET='{"id": 7, "from": "/some/sender", "to": "/elsewhere", "at": "2026-12-08T01:02:03Z", "status": "REQUEST", "title": "a put by hand", "text": "body", "extra": [1, 2]}'
IN=$LET xt "16.4 mail rule 4: put a letter (JSON on stdin; mail-put, the caller's own tool: line alt-mailb-1213) -> 0, nothing on stdout (\"to\", \"from\" not checked: rule 1, 4)" 0 '' "$ME/mail-put" "$MB"
c "16.4 ... (nothing printed)" [ -z "$OUT" ]
xt "16.4 mail rule 8: ls: n TAB in TAB new TAB status TAB from TAB at TAB title" 0 "^1${TAB}in${TAB}new${TAB}REQUEST${TAB}/some/sender${TAB}2026-12-08T01:02:03Z${TAB}a put by hand\$" "$C" "$MB" agent mail ls
c "16.4 mail rule 9: the event new_mail {\"agent\", \"letters\": [{\"n\", \"from\", \"status\", \"title\"}]}" waitfor "je 'any(ev == \"new_mail\" and e == {\"agent\": \"$MB\", \"letters\": [{\"n\": 1, \"from\": \"/some/sender\", \"status\": \"REQUEST\", \"title\": \"a put by hand\"}]} for ev, e in L)'"      # 規範沒寫，原型取的（洞 127）
c "16.4 mail rule 9 / agent rule 59: mail_notify says it to the agent itself, --from the sender (mail 0.5.0: one sender), the sender's short name and whole root" waitfor "hj '$MB' 'any(e.get(\"from\") == \"/some/sender\" and e.get(\"text\") == \"[mail] 1 new: #1 REQUEST from some/sender (/some/sender): a put by hand. Read: mail show <n> (gone after reading; add --keep to keep it). Reply: mail send --re <n>.\" for e in L)'" 100
IN='not json' xt "16.4 mail rule 4: put that is not JSON -> 1, said why; not taken" E1 'not taken: not JSON' "$ME/mail-put" "$MB"
IN='[1]' xt "16.4 ... not a JSON object -> 1" E1 'not a JSON object' "$ME/mail-put" "$MB"
IN='{"id": 1, "from": "/a", "to": "/b", "at": "x", "status": "DONE"}' xt "16.4 ... no title -> 1" E1 'no "title"' "$ME/mail-put" "$MB"      # 規範沒寫，原型取的（洞 122）
IN='{"id": 1, "from": "/a", "to": "/b", "at": "x", "status": "MAYBE", "title": "t"}' xt "16.4 ... a status not of the six -> 1" E1 'not one of the six' "$ME/mail-put" "$MB"
xt "16.4 ... (still one letter)" 0 '' "$C" "$MB" agent mail ls
c "16.4 ... (one line)" [ "$(lines)" = 1 ]
IN=$LET xt "16.4 agent rule 56: put also as X/agent/mail put (the .exec, still there for older senders, hands it to the running agent)" 0 '' "$CX" "$MB/agent/mail" put      # 規範沒寫，原型取的（洞 121）
xt "16.4 ... (letter 2)" 0 "^2${TAB}in${TAB}new${TAB}" "$C" "$MB" agent mail ls
IN=$'Please look\nfirst line\nsecond line' xt "16.4 mail rule 7: send --to (stdin: the title line, then the text) --keep -> 0, the last line its number" 0 '^1$' "$C" "$MA" agent mail send --to "$MB" --status REQUEST --keep
xt "16.4 mail rules 1, 2: the receiver has it: from = the sender's root, id = its number there, at UTC" 0 "^3${TAB}in${TAB}new${TAB}REQUEST${TAB}$MA${TAB}$TS${TAB}Please look\$" "$C" "$MB" agent mail ls -n 1
x "$C" "$MB" agent mail show --keep -j 3
c "16.4 mail rule 8: show -j: the letter as it is (id 1, to, text)" python3 -c 'import json,sys; l=json.loads(sys.argv[1]); assert l["id"] == 1 and l["from"] == sys.argv[2] and l["to"] == sys.argv[3] and l["text"] == "first line\nsecond line" and set(l) == {"id", "from", "to", "at", "status", "title", "text"}, l' "$OUT" "$MA" "$MB"
xt "16.4 ... show --keep makes a received one seen" 0 "^3${TAB}in${TAB}seen${TAB}" "$C" "$MB" agent mail ls
xt "16.4 mail rule 8: the sender kept it (out, -)" 0 "^1${TAB}out${TAB}-${TAB}REQUEST${TAB}$MB${TAB}$TS${TAB}Please look\$" "$C" "$MA" agent mail ls
IN='the body only' xt "16.4 mail rule 7: the title in argv, then stdin is all text; no --keep" 0 '^2$' "$C" "$MA" agent mail send --to "$MB" --status PROGRESS half way there
xt "16.4 ... not kept here (the number is taken all the same: 3 is next)" 0 '' "$C" "$MA" agent mail ls -a
c "16.4 ... (only letter 1 here)" [ "$(lines)" = 1 ]
IN='{"title": "with keys", "text": "t", "outputs": ["/x/report.md"], "decide": "a or b", "anything": {"k": 1}}' xt "16.4 mail rule 7: -j: a JSON object with title, text and other keys" 0 '^3$' "$C" "$MA" agent mail send -j --to "$MB" --status NEEDS-USER --keep
x "$C" "$MB" agent mail show --keep -j 5
c "16.4 mail rule 2: the other keys are kept as they are" python3 -c 'import json,sys; l=json.loads(sys.argv[1]); assert l["outputs"] == ["/x/report.md"] and l["decide"] == "a or b" and l["anything"] == {"k": 1} and l["status"] == "NEEDS-USER", l' "$OUT"
IN='{"title": "t", "id": 9}' xt "16.4 mail rule 7: -j with id -> 1 (filled in by the mailbox)" E1 'cannot be given in the JSON' "$C" "$MA" agent mail send -j --to "$MB" --status DONE
IN='{"title": "t", "from": "/me"}' xt "16.4 mail rule 1: -j with from -> 1 (the sender is always the owner)" E1 '"from" cannot be given' "$C" "$MA" agent mail send -j --to "$MB" --status DONE
xt "16.4 mail rule 1: send takes no --from -> 2" E2 'unrecognized arguments: --from' "$C" "$MA" agent mail send --to "$MB" --status DONE --from /me t
xt "16.4 mail rule 3: a status not of the six -> 2" E2 'must be one of' "$C" "$MA" agent mail send --to "$MB" --status MAYBE t
xt "16.4 mail rule 7: neither --to nor --re -> 2" E2 'give --to' "$C" "$MA" agent mail send --status DONE t
xt "16.4 ... --to relative -> 2" E2 'relative path' "$C" "$MA" agent mail send --to x/y --status DONE t
xt "16.4 ... no title -> 1" E1 'no title' "$C" "$MA" agent mail send --to "$MB" --status DONE
xt "16.4 mail rule 7: --re <n>: back to its from, re = that letter's id" 0 '^6$' "$C" "$MB" agent mail send --re 3 --status DONE --keep done it
xt "16.4 ... the sender got it (its letter 4 here, re 1)" 0 "^4${TAB}in${TAB}new${TAB}DONE${TAB}$MB${TAB}" "$C" "$MA" agent mail ls -n 1
xt "16.4 mail rule 8: show (a key: value a line, the text last; re: the letter still here, its number and title)" 0 '' "$C" "$MA" agent mail show 4      # 規範沒寫，原型取的（洞 120）
c "16.4 ... (n, dir, the keys; re 1 -> 're letter: #1 Please look')" bash -c 'printf "%s\n" "$0" | head -2 | tr "\n" " " | grep -qx "n: 4 dir: in " && printf "%s\n" "$0" | grep -qx "re: 1" && printf "%s\n" "$0" | grep -qx "re letter: #1 Please look" && printf "%s\n" "$0" | grep -qx "status: DONE" && printf "%s\n" "$0" | grep -qx "title: done it"' "$OUT"
xt "16.4 mail rule 8: show without --keep: then it is gone" E1 'no letter 4' "$C" "$MA" agent mail show 4
c "16.4 mail rule 9: new_mail carries re" waitfor "je 'any(ev == \"new_mail\" and e[\"agent\"] == \"$MA\" and e[\"letters\"][0].get(\"re\") == 1 for ev, e in L)'"
IN='{"title": "answer elsewhere", "reply_to": "'"$MC"'"}' x "$C" "$MA" agent mail send -j --to "$MB" --status REQUEST
NRT=$("$C" "$MB" agent mail ls -n 1 | cut -f1)
xt "16.4 mail rule 7: --re to a letter with reply_to goes there" 0 '' "$C" "$MB" agent mail send --re "$NRT" --status DONE ok
xt "16.4 ... (MC has it)" 0 "^1${TAB}in${TAB}new${TAB}DONE${TAB}$MB${TAB}" "$C" "$MC" agent mail ls
xt "16.4 mail rule 7: --re a number that is not here -> 1" E1 'no received letter 99' "$C" "$MB" agent mail send --re 99 --status DONE x
xt "16.4 ... --re a letter it sent (out) -> 1" E1 'it is one you sent' "$C" "$MB" agent mail send --re 6 --status DONE x      # 規範沒寫，原型取的（洞 123）
xt "16.4 mail rule 7: to a root that is not there -> 127, said why; not kept" E127 "not sent, nothing kept here: nothing is at $W/nobody-here" "$C" "$MA" agent mail send --to "$W/nobody-here" --status DONE --keep lost
c "16.4 mail rule 11: one line in the log, the number and the receiver only (no title)" bash -c 'grep -qE "^$2 mail: letter [0-9]+ to $1 was not taken \(exit 127\)\$" "$0/log" && ! grep -q "lost" "$0/log"' "$MA" "$W/nobody-here" "$TS"
xt "16.4 mail rule 6: in and out share one row of numbers, on and never again" 0 '' "$C" "$MA" agent mail ls -a
c "16.4 ... (they only go up)" python3 -c 'import sys; ns=[int(l.split("\t")[0]) for l in sys.argv[1].splitlines()]; assert ns == sorted(ns) and len(set(ns)) == len(ns), ns' "$OUT"
xt "16.4 mail rule 8: ls --new (only received, not seen)" 0 '' "$C" "$MB" agent mail ls --new
c "16.4 ... (no seen, no out)" bash -c '! printf "%s\n" "$0" | grep -qE "$1(seen|out)$1"' "$OUT" "$TAB"
xt "16.4 ... ls --out" 0 "^[0-9]+${TAB}out${TAB}-${TAB}" "$C" "$MB" agent mail ls --out
c "16.4 ... (all out)" bash -c '! printf "%s\n" "$0" | grep -q "$1in$1"' "$OUT" "$TAB"
xt "16.4 ... ls -n 1: the last one" 0 '' "$C" "$MB" agent mail ls -n 1
c "16.4 ... (one line)" [ "$(lines)" = 1 ]
xt "16.4 ... ls -j: the letter + n, dir, seen" 0 '' "$C" "$MB" agent mail ls -j -n 1      # 規範沒寫，原型取的（洞 120）
c "16.4 ... (n, dir, seen)" python3 -c 'import json,sys; l=json.loads(sys.argv[1]); assert l["dir"] in ("in", "out") and isinstance(l["n"], int) and "seen" in l and "title" in l' "$OUT"
xt "16.4 mail rule 8: rm <n> -> gone" 0 '' "$C" "$MB" agent mail rm 1
xt "16.4 ... rm a number that is not there -> 1" E1 'no letter 1' "$C" "$MB" agent mail rm 1      # 規範沒寫，原型取的（洞 126）
xt "16.4 ... show a number that is not there -> 1" E1 'no letter 1' "$C" "$MB" agent mail show 1
# mail 0.5.0 (user 12-12 paragraph 451): "topic", which matter a letter is about
xt "16.4 mail rule 7: send --topic T --keep -> 0, the number" 0 '^[0-9]+$' "$C" "$MA" agent mail send --to "$MB" --status REQUEST --topic dept-1212 --keep about the matter
xt "16.4 mail rule 8: ls: the topic one column more, after the title" 0 "^[0-9]+${TAB}in${TAB}new${TAB}REQUEST${TAB}$MA${TAB}$TS${TAB}about the matter${TAB}dept-1212\$" "$C" "$MB" agent mail ls -n 1
NT=$(printf '%s\n' "$OUT" | cut -f1)
xt "16.4 ... (the sender's kept copy has it too)" 0 "^[0-9]+${TAB}out${TAB}-${TAB}REQUEST${TAB}$MB${TAB}$TS${TAB}about the matter${TAB}dept-1212\$" "$C" "$MA" agent mail ls -n 1
xt "16.4 mail rule 8: show: a topic: line after the title" 0 '^topic: dept-1212$' "$C" "$MB" agent mail show --keep "$NT"
c "16.4 mail rule 9: new_mail carries the topic" waitfor "je 'any(ev == \"new_mail\" and e[\"agent\"] == \"$MB\" and e[\"letters\"][0].get(\"topic\") == \"dept-1212\" for ev, e in L)'"
c "16.4 mail rule 9: mail_notify: --from the sender, its short name, the whole root, [topic]" waitfor "hj '$MB' 'any(e.get(\"from\") == \"$MA\" and e.get(\"text\", \"\").startswith(\"[mail] 1 new: #$NT REQUEST from K/$IMA ($MA) [dept-1212]: about the matter. \") for e in L)'" 100
xt "16.4 mail rule 7: --re without --topic: the reply keeps the topic" 0 '^[0-9]+$' "$C" "$MB" agent mail send --re "$NT" --status DONE --keep on it
xt "16.4 ... (the sender got it with the topic)" 0 "${TAB}DONE${TAB}$MB${TAB}$TS${TAB}on it${TAB}dept-1212\$" "$C" "$MA" agent mail ls -n 1
IN='{"title": "j topic", "topic": "other one"}' xt "16.4 mail rule 7: -j with \"topic\" in the JSON -> 0" 0 '^[0-9]+$' "$C" "$MA" agent mail send -j --to "$MB" --status PROGRESS
xt "16.4 mail rule 8: ls --topic T: only that topic (in and out)" 0 '' "$C" "$MB" agent mail ls -a --topic dept-1212
c "16.4 ... (two lines, both dept-1212: the one got and the reply kept)" bash -c '[ "$(printf "%s\n" "$0" | grep -c .)" = 2 ] && [ "$(printf "%s\n" "$0" | grep -c "$1dept-1212\$")" = 2 ] && printf "%s\n" "$0" | grep -q "$1in$1" && printf "%s\n" "$0" | grep -q "$1out$1"' "$OUT" "$TAB"
xt "16.4 ... ls --topic with a blank in it" 0 "${TAB}j topic${TAB}other one\$" "$C" "$MB" agent mail ls --topic 'other one'
xt "16.4 ... ls --topic nobody uses -> 0, nothing" 0 '' "$C" "$MB" agent mail ls -a --topic no-such
c "16.4 ... (nothing)" [ -z "$OUT" ]
xt "16.4 mail rule 8: a letter without topic: still 7 columns" 0 "^1${TAB}in${TAB}[a-z]+${TAB}DONE${TAB}$MB${TAB}$TS${TAB}ok\$" "$C" "$MC" agent mail ls
IN='{"title": "t", "topic": "x"}' xt "16.4 mail rule 7: --topic and \"topic\" in the JSON both -> 1, nothing sent" E1 '"topic" twice' "$C" "$MA" agent mail send -j --to "$MB" --status DONE --topic y
xt "16.4 ... --topic longer than 80 characters -> 1" E1 'longer than 80' "$C" "$MA" agent mail send --to "$MB" --status DONE --topic "$(printf 'x%.0s' $(seq 81))" t
IN='{"title": "t", "topic": "a\nb"}' xt "16.4 ... a topic of two lines in the JSON -> 1" E1 'topic is not one line' "$C" "$MA" agent mail send -j --to "$MB" --status DONE
IN='{"id": 1, "from": "/a", "to": "/b", "at": "x", "status": "DONE", "title": "t", "topic": ""}' xt "16.4 mail rule 4: put checks the topic too (empty -> 1)" E1 'topic is not one line' "$ME/mail-put" "$MB"
# mail 0.6.0 (user 12-12 paragraph 453): no TAB or other control character in a topic (ls is TAB-separated)
xt "16.4 mail rule 7: --topic with a TAB -> 1, nothing sent" E1 'topic has a TAB or another control character.*nothing sent' "$C" "$MA" agent mail send --to "$MB" --status DONE --topic "$(printf 'a\tb')" t
IN='{"title": "t", "topic": "a\u001bb"}' xt "16.4 ... another control character (ESC) in the -j JSON -> 1" E1 'topic has a TAB or another control character' "$C" "$MA" agent mail send -j --to "$MB" --status DONE
IN='{"id": 1, "from": "/a", "to": "/b", "at": "x", "status": "DONE", "title": "t", "topic": "a\tb"}' xt "16.4 mail rule 4: put refuses a topic with a TAB -> 1" E1 'not taken: the topic has a TAB or another control character' "$ME/mail-put" "$MB"
IN='{"id": 1, "from": "/a", "to": "/b", "at": "x", "status": "DONE", "title": "t", "topic": "a\u007fb"}' xt "16.4 ... another control character (DEL) -> 1" E1 'topic has a TAB or another control character' "$ME/mail-put" "$MB"
# mail 0.7.0 (user 12-12 paragraph 453): the title the same: no TAB or other control character
xt "16.4 mail 0.7.0 rule 7: a title with a TAB (the words) -> 1, nothing sent" E1 'title has a TAB or another control character.*nothing sent' "$C" "$MA" agent mail send --to "$MB" --status DONE "$(printf 'a\tb')"
IN='{"title": "a\u001bb"}' xt "16.4 ... a title with ESC in the -j JSON -> 1" E1 'title has a TAB or another control character' "$C" "$MA" agent mail send -j --to "$MB" --status DONE
IN="$(printf 'a\tb\ntext')" xt "16.4 ... a title with a TAB (the first line of stdin) -> 1" E1 'title has a TAB or another control character' "$C" "$MA" agent mail send --to "$MB" --status DONE
IN='{"id": 1, "from": "/a", "to": "/b", "at": "x", "status": "DONE", "title": "a\tb"}' xt "16.4 mail 0.7.0 rule 4: put refuses a title with a TAB -> 1" E1 'not taken: the title has a TAB or another control character' "$ME/mail-put" "$MB"
# stopped: put falls to the .exec (mail rule 4, agent rules 57, 58)
x "$C" "$MB" agent mail ls -a; MBLS=$OUT
"$C" "$K" kernel kill "$IMB"
xt "16.4 mail rule 4: send to a stopped agent: 0, put's English line, then the number" 0 "^$MB is not running; the letter will be read when it starts\\.\$" "$C" "$MA" agent mail send --to "$MB" --status PROGRESS while you sleep
c "16.4 ... (the last line the number)" bash -c '[ "$(printf "%s\n" "$0" | tail -1 | grep -cE "^[0-9]+$")" = 1 ]' "$OUT"
c "16.4 ... the sender put it in the door's spool (one file; line alt-mailb-1213)" bash -c '[ "$(ls "$0/agent/mail/door/spool" | wc -l)" = 1 ] && [ -z "$(ls -A "$0/agent/mail/spool")" ]' "$MB"
xt "16.4 mail rule 4: the delivery program takes only put: ls -> 2, usage" 2 'usage:' "$CX" "$MB/agent/mail" ls
xt "16.4 ... aos req MB agent mail ls to a stopped agent -> 127" E127 'takes no requests now' "$C" "$MB" agent mail ls
IN='[2]' xt "16.4 ... a bad letter is refused by the .exec too -> 1" E1 'not a JSON object' "$CX" "$MB/agent/mail" put
IN='{"id": 1, "from": "/a", "to": "/b", "at": "x", "status": "DONE", "title": "a\tb"}' xt "16.4 mail 0.7.0 rule 4: stopped: the .exec refuses a title with a TAB -> 1" E1 'not taken: the title has a TAB' "$CX" "$MB/agent/mail" put
c "16.4 ... (not put in the spool: still none there)" [ -z "$(ls -A "$MB/agent/mail/spool")" ]
for i in 1 2 3 4 5; do IN="{\"id\": $i, \"from\": \"/s$i\", \"to\": \"$MB\", \"at\": \"2026-12-08T00:00:0${i}Z\", \"status\": \"REQUEST\", \"title\": \"batch $i\"}" x "$CX" "$MB/agent/mail" put; done
echo 'not a letter' > "$MB/agent/mail/spool/00000000000000000001-junk.json"
: > "$W/hooklog16"; "$C" "$K" kernel start "$IMB"; waitfor '[ -S "$MB/.sock" ]'
c "16.4 agent rule 58: started again: the 6 letters put while it was stopped are in, numbered" waitfor '[ "$("$C" "$MB" agent mail ls -a --new | wc -l)" -ge 6 ]'
c "16.4 mail rule 5: the one it could not read is deleted; one line in the log, the reason only" bash -c 'grep -qE "^$1 mail: deleted a letter it could not read \(not JSON\)\$" "$0/log" && [ -z "$(ls "$0/agent/mail/spool")" ] && [ -z "$(ls "$0/agent/mail/door/spool")" ]' "$MB" "$TS"
c "16.4 mail rule 9 / agent rule 58: one new_mail with the 6, after started" waitfor "je 'len([1 for ev, e in L if e.get(\"agent\") == \"$MB\"]) >= 2 and [ev for ev, e in L if e.get(\"agent\") == \"$MB\"][:2] == [\"started\", \"new_mail\"] and [len(e[\"letters\"]) for ev, e in L if ev == \"new_mail\" and e.get(\"agent\") == \"$MB\"] == [6]'"      # 規範沒寫，原型取的（洞 128）
c "16.4 mail rule 9: mail_notify lists at most 5" waitfor "hj '$MB' 'any(e.get(\"text\", \"\").startswith(\"[mail] 6 new: \") and e[\"text\"].split(\"; and \")[0].count(\"#\") == 5 and \"(and 1 more: mail ls --new)\" in e[\"text\"] for e in L)'" 100
UNR=$(printf '%s\n' "$MBLS" | awk -F'\t' '$2 == "in" && $3 == "new" {printf "%s%s", s, $1; s = ", "}')
c "16.4 mail rule 9: the new_mail at start also has \"unread\": the letters not seen before it stopped" je "[[u[\"n\"] for u in e.get(\"unread\", [])] for ev, e in L if ev == \"new_mail\" and e.get(\"agent\") == \"$MB\"] == [[$UNR]] and \"$UNR\" != \"\""
c "16.4 ... mail_notify tells them too (N unread from before), from the agent itself (more than one sender)" waitfor "hj '$MB' 'any(e.get(\"text\", \"\").startswith(\"[mail] 6 new: \") and \"; and $(printf '%s' "$UNR" | awk -F, '{print NF}') unread from before: \" in e[\"text\"] and e.get(\"from\") == \"$MB\" for e in L)'" 100
xt "16.4 agent rule 58: the mailbox is kept across the restart (the letters from before, the same numbers)" 0 '' "$C" "$MB" agent mail ls -a
c "16.4 ... (the old lines are still there)" bash -c 'printf "%s\n" "$1" | while IFS= read -r l; do printf "%s\n" "$0" | grep -qxF -- "$l" || exit 1; done' "$OUT" "$MBLS"
xt "16.4 mail rule 9: mail_notify can be taken away (hook new_mail rm mail_notify)" 0 '' "$C" "$MB" agent hook new_mail rm mail_notify
# agent rule 60: the .sock files go first thing when it stops
"$C" "$MB" agent hook status add --name slow "$W/h/slow-notify" >/dev/null
MBP=$(procof "$MB"); "$C" "$MB" ctl stop >/dev/null
c "16.4 agent rule 60: ctl stop: X/.sock and X/agent/.sock are gone while it still ends its work" bash -c '[ ! -e "$0/.sock" -a ! -e "$0/agent/.sock" ] && kill -0 "$1" 2>/dev/null' "$MB" "$MBP"
IN='{"id": 1, "from": "/late", "to": "/x", "at": "2026-12-08T00:00:00Z", "status": "DONE", "title": "late one"}' xt "16.4 ... a put meanwhile (mail-put) goes into the door's spool" 0 'is not running; the letter will be read when it starts' "$ME/mail-put" "$MB"
waitfor 'gone "$MBP"' 100; "$C" "$K" kernel start "$IMB" >/dev/null; waitfor '[ -S "$MB/.sock" ]'
xt "16.4 ... and is read when it starts" 0 "${TAB}late one\$" "$C" "$MB" agent mail ls -n 1
xt "16.4 layout-check: mail and timer are under X/agent/ (ok)" 0 '^ok$' "$ME/layout-check" "$MB" "$PT"
# mail rule 9: started again with no new letter but one left unread: told again (user 12-12 paragraph 451)
"$C" "$MC" agent hook started add --name log16 "$W/h/log16" >/dev/null
"$C" "$K" kernel kill "$IMC" >/dev/null; waitfor 'lsl "$K" "$IMC${TAB}stopped${TAB}$S"' 100; "$C" "$K" kernel start "$IMC" >/dev/null; waitfor '[ -S "$MC/.sock" ]'
c "16.4 mail rule 9: up again, nothing new: one new_mail, \"letters\" empty, \"unread\" the one not seen" waitfor "je 'any(ev == \"new_mail\" and e.get(\"agent\") == \"$MC\" and e[\"letters\"] == [] and [u[\"n\"] for u in e.get(\"unread\", [])] == [1] for ev, e in L)'"
c "16.4 ... mail_notify: [mail] 1 unread from before: ..., --from its sender" waitfor "hj '$MC' 'any(e.get(\"from\") == \"$MB\" and e.get(\"text\") == \"[mail] 1 unread from before: #1 DONE from K/$IMB ($MB): ok. Read: mail show <n> (gone after reading; add --keep to keep it). Reply: mail send --re <n>.\" for e in L)'" 100
x "$C" "$MC" agent mail show --keep 1
NMC=$(grep -c "^new_mail .*\"agent\": \"$MC\"" "$W/hooklog16"); NSC=$(grep -c "^started .*\"agent\": \"$MC\"" "$W/hooklog16")
"$C" "$K" kernel kill "$IMC" >/dev/null; waitfor 'lsl "$K" "$IMC${TAB}stopped${TAB}$S"' 100; "$C" "$K" kernel start "$IMC" >/dev/null; waitfor '[ -S "$MC/.sock" ]'
waitfor '[ "$(grep -c "^started .*\"agent\": \"$MC\"" "$W/hooklog16")" -gt "$NSC" ]' 100; x "$C" "$MC" agent mail ls
c "16.4 ... all seen: up again, no new_mail" [ "$(grep -c "^new_mail .*\"agent\": \"$MC\"" "$W/hooklog16")" = "$NMC" ]
# mail 0.6.0, 0.7.0: a letter put before with a TAB in its title and topic (made by hand in the spool while stopped) is not
# checked again: taken in, ls keeps its 8 columns (the TABs printed as blanks), mail_notify has no TAB, show works
"$C" "$K" kernel kill "$IMC" >/dev/null; waitfor 'lsl "$K" "$IMC${TAB}stopped${TAB}$S"' 100
mkdir -p "$MC/agent/mail/spool"; printf '%s\n' '{"id": 9, "from": "/old/sender", "to": "'"$MC"'", "at": "2026-12-01T00:00:00Z", "status": "DONE", "title": "old\tone", "topic": "x\ty"}' > "$MC/agent/mail/spool/00000000000000000002-old.json"
"$C" "$K" kernel start "$IMC" >/dev/null; waitfor '[ -S "$MC/.sock" ]'
xt "16.4 mail 0.6.0, 0.7.0 rules 4, 8: an old letter with a TAB in its title and topic is taken; ls prints the TABs as blanks" 0 "^[0-9]+${TAB}in${TAB}new${TAB}DONE${TAB}/old/sender${TAB}2026-12-01T00:00:00Z${TAB}old one${TAB}x y\$" "$C" "$MC" agent mail ls -n 1
c "16.4 ... (8 columns, as any letter with a topic)" [ "$(printf '%s\n' "$OUT" | awk -F'\t' '{print NF}')" = 8 ]
NO=$(printf '%s\n' "$OUT" | cut -f1)
c "16.4 mail 0.7.0 rule 9: mail_notify says it with blanks, no TAB" waitfor "hj '$MC' 'any(\"[x y]: old one. Read:\" in e.get(\"text\", \"\") and \"\\t\" not in e[\"text\"] for e in L)'" 100
xt "16.4 ... show works (the topic as it was got)" 0 "^topic: x${TAB}y\$" "$C" "$MC" agent mail show --keep "$NO"
c "16.4 ... (the title as it was got)" bash -c 'printf "%s\n" "$0" | grep -qx "title: old${1}one"' "$OUT" "$TAB"
xt "16.4 ... a reply to it (--re, --to): sent, its topic not taken over" 0 '^[0-9]+$' "$C" "$MC" agent mail send --re "$NO" --to "$MB" --status DONE old reply
xt "16.4 ... (got without a topic: 7 columns)" 0 "${TAB}DONE${TAB}$MC${TAB}$TS${TAB}old reply\$" "$C" "$MB" agent mail ls -n 1
