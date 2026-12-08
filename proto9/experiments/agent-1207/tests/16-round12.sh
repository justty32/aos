# tests/16-round12.sh: run.sh section 16 (round 12 (spec-1208 + mail 0.2.1, kernel 0.3.0, agent 0.2.1): agent usage (rules 38-42), timer 0.2.0 (agent rules 51-55), mail 0.2.1 (agent rules 56-60), extension compact 0.1.0); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
echo; echo "# 16. round 12 (spec-1208 + mail 0.2.1, kernel 0.3.0, agent 0.2.1): agent usage (rules 38-42), timer 0.2.0 (agent rules 51-55), mail 0.2.1 (agent rules 56-60), extension compact 0.1.0"

exec < /dev/null      # nothing in this section reads run.sh's stdin (timer add, mail send, compact read their own)
ere() { printf '%s' "$1" | sed 's/[]\\.+*?()|^$[]/\\&/g'; }      # a string as an ERE that matches just it
# hooks for this section: log16 keeps "<AOS_HOOK_EVENT> <the event JSON>" (an emitted event has no "event" key of its own)
cat > "$W/h/log16" <<EOF
#!/bin/sh
# log16: notify hook: appends "<AOS_HOOK_EVENT> <event JSON>" to $W/hooklog16
e=\$(cat); printf '%s %s\n' "\$AOS_HOOK_EVENT" "\$e" >> "$W/hooklog16"
EOF
cat > "$W/h/deny-compact" <<'EOF'
#!/bin/sh
# deny-compact: blockable before_llm hook: blocks the call compact makes ("compact": true)
if grep -q '"compact": true'; then echo "deny-compact: no summaries today"; exit 1; fi
EOF
cat > "$W/tick" <<EOF
#!/bin/sh
# tick: a timer target: appends "<AOS_TIMER> self=<AOS_AGENT_SELF> cwd=<pwd> in=<stdin> argv=<args>" to $W/ticks.<AOS_TIMER>; exit \$1 (0 if none); sleeps \$2 s first
[ -n "\$2" ] && sleep "\$2"
echo "\$AOS_TIMER self=\${AOS_AGENT_SELF:-none} cwd=\$(pwd) in=\$(cat) argv=\$*" >> "$W/ticks.\$AOS_TIMER"
echo "tick says boom"
exit \${1:-0}
EOF
cat > "$W/dumpllm" <<EOF
#!/bin/sh
# dumpllm: an llm that keeps its stdin in $W/llm16.req, then is fake-llm
tee "$W/llm16.req" | exec "$ME/fake-llm" "\$@"
EOF
chmod +x "$W/h/log16" "$W/h/deny-compact" "$W/tick" "$W/dumpllm"
: > "$W/hooklog16"
je() { python3 -c 'import json,sys
L=[]
for l in open(sys.argv[1]):
    ev, _, j = l.rstrip("\n").partition(" ")
    try: L.append((ev, json.loads(j)))
    except ValueError: pass
sys.exit(0 if eval(sys.argv[2]) else 1)' "$W/hooklog16" "$1"; }      # je PY-EXPR over L = [(event, JSON)] in hooklog16
hj() { "$C" "$1" agent history ls -a -j 2>/dev/null | python3 -c 'import json,sys; L=[json.loads(l) for l in sys.stdin]; sys.exit(0 if eval(sys.argv[1]) else 1)' "$2"; }   # hj ROOT PY-EXPR over L = the history (ls -j -a)
TSL='[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}[+-][0-9]{2}:[0-9]{2}'    # timer rule 3: local time with its zone

# --- usage (agent rules 38-42) ---
newagent; PU=$P; IU=$ID
for e in llm tool llm_failed; do "$C" "$PU" agent hook "$e" add --name "log16-$e" "$W/h/log16" >/dev/null; done
xt "16.1 agent rule 40: X agent tokens before any call: two lines, - for what is not known" 0 '' "$C" "$PU" agent tokens
c "16.1 ... last - -, total 0 - -" [ "$OUT" = "$(printf 'last\t-\t-\ntotal\t0\t-\t-')" ]
xt "16.1 agent rule 38: the reply's usage is read (fake-llm: usage 10 20)" 0 '^echo: hi usage 10 20$' "$C" "$PU" agent ask 'hi usage 10 20'
xt "16.1 ... tokens: last 10 20, total 1 call 10 20" 0 '' "$C" "$PU" agent tokens
c "16.1 ... (exactly)" [ "$OUT" = "$(printf 'last\t10\t20\ntotal\t1\t10\t20')" ]
c "16.1 agent rule 41: the event llm {\"agent\", \"sec\", \"usage\" as it is}" waitfor "je 'any(ev == \"llm\" and e.get(\"agent\") == \"$PU\" and e.get(\"usage\") == {\"in\": 10, \"out\": 20} and isinstance(e.get(\"sec\"), (int, float)) for ev, e in L)'"
xt "16.1 agent rule 38: no usage in the reply -> answered as usual" 0 '^echo: nousage here$' "$C" "$PU" agent ask nousage here
xt "16.1 ... tokens: last not known (-), total 2 calls, the in and out of the one known, (1 calls without usage)" 0 '' "$C" "$PU" agent tokens
c "16.1 ... (exactly)" [ "$OUT" = "$(printf 'last\t-\t-\ntotal\t2\t10\t20\n(1 calls without usage)')" ]
c "16.1 ... the event llm has no usage then" waitfor "je 'sum(1 for ev, e in L if ev == \"llm\" and \"usage\" not in e) == 1'"
xt "16.1 agent rule 38: a usage that is not readable (in -1, out \"many\") is taken as none: answered all the same" 0 '^echo: badusage$' "$C" "$PU" agent ask badusage      # 規範沒寫，原型取的（洞 133）
xt "16.1 ... (2 calls without usage)" 0 '^\(2 calls without usage\)$' "$C" "$PU" agent tokens
xt "16.1 agent rule 38: other keys of usage (cached) are kept as they are in last (fake-llm extrakeys)" 0 '^echo: extrakeys$' "$C" "$PU" agent ask extrakeys
xt "16.1 agent rule 40: tokens -j: {\"last\": usage as it is, \"total\": {calls, known, in, out}}" 0 '' "$C" "$PU" agent tokens -j
c "16.1 ... (exactly)" [ "$OUT" = '{"last": {"in": 1, "out": 2, "cached": 1}, "total": {"calls": 4, "known": 2, "in": 11, "out": 22}}' ]
c "16.1 agent rule 38: usage is not put into the history" hj "$PU" 'len(L) == 8 and not any("usage" in e for e in L)'
xt "16.1 agent rule 41: a tool call -> the event tool has \"sec\" too" 0 '^tool results: x1$' "$C" "$PU" agent ask 'use echo {"text": "x1"}'
c "16.1 ... (tool event with sec)" waitfor "je 'any(ev == \"tool\" and e.get(\"name\") == \"echo\" and isinstance(e.get(\"sec\"), (int, float)) for ev, e in L)'"
xt "16.1 ... and the round with a tool call is two model calls (6 now)" 0 "^total${TAB}6${TAB}" "$C" "$PU" agent tokens
xt "16.1 agent rule 41: llm_failed has \"sec\" when the llm was called (exit 1)" T '' "$C" "$PU" agent ask llmfail
c "16.1 ... (llm_failed exit 1 with sec)" waitfor "je 'any(ev == \"llm_failed\" and e.get(\"exit\") == 1 and isinstance(e.get(\"sec\"), (int, float)) for ev, e in L)'"
x "$C" "$PU" agent ctl cancel
cp "$ME/fake-llm" "$W/t/gone-llm"; "$C" "$PU" agent llm set "$W/t/gone-llm" >/dev/null; rm "$W/t/gone-llm"
xt "16.1 ... and not when it never went out (exit null)" T '' "$C" "$PU" agent ask to nobody
c "16.1 ... (llm_failed exit null, no sec)" waitfor "je 'any(ev == \"llm_failed\" and e.get(\"exit\") is None and \"sec\" not in e for ev, e in L)'"
x "$C" "$PU" agent ctl cancel; "$C" "$PU" agent llm set "$ME/fake-llm" >/dev/null
xt "16.1 ... failed calls are not counted (still 6)" 0 "^total${TAB}6${TAB}" "$C" "$PU" agent tokens
xt "16.1 agent rule 41: llm is a built-in event: emit llm -> 1" E1 'built-in events' "$C" "$PU" agent emit llm
x "$C" "$PU" agent tokens; TOK=$OUT
"$C" "$K" kernel kill "$IU"; "$C" "$K" kernel start "$IU"; waitfor '[ -S "$PU/.sock" ]'
xt "16.1 agent rule 39: kept across a restart (kernel kill, start): tokens the same" 0 '' "$C" "$PU" agent tokens
c "16.1 ... (the same)" [ "$OUT" = "$TOK" ]
xt "16.1 ... and it counts on from there" 0 '' "$C" "$PU" agent ask 'usage 1 1'
xt "16.1 ... (7 calls)" 0 "^total${TAB}7${TAB}" "$C" "$PU" agent tokens

# --- extension compact 0.1.0 ---
newagent; PK=$P; IK=$ID
"$C" "$PK" agent llm set "$W/dumpllm" >/dev/null
for e in before_llm llm llm_failed compacted compact_failed parked; do "$C" "$PK" agent hook "$e" add --name "log16-$e" "$W/h/log16" >/dev/null; done
for i in 1 2 3 4 5; do "$C" "$PK" agent ask "c$i" >/dev/null; done
x "$C" "$PK" agent tokens; CALLS=$(printf '%s\n' "$OUT" | sed -n 2p | cut -f2)
xt "16.2 compact rules 2, 4: compact -k 4 (10 entries): the first 6 become one summary" 0 '^compacted 6 entries into 1, kept 4$' "$C" "$PK" agent compact -k 4 keep the numbers
c "16.2 ... the history: 5 entries, the first one the summary: role user, '(summary of 6 earlier entries, compacted <time>)' then the text" hj "$PK" 'len(L) == 5 and L[0]["role"] == "user" and set(L[0]) == {"role", "text"} and __import__("re").fullmatch(r"\(summary of 6 earlier entries, compacted '"$TS"'\)\nsummary of 6 entries: user:c1 / assistant:echo: c1 / .*", L[0]["text"], 16) and L[1]["text"] == "c4"'
c "16.2 compact rule 3: the call: system, the 6 entries + one user line asking for a summary in English + the instructions, tools [], no round" python3 -c 'import json,sys; r=json.load(open(sys.argv[1])); h=r["history"]; assert r["tools"] == [] and "round" not in r and r["system"].startswith("You are alice") and len(h) == 7 and h[-1]["role"] == "user" and h[-1]["text"].startswith("Write a summary of the conversation above") and h[-1]["text"].endswith("\nkeep the numbers") and h[0]["text"] == "c1", r' "$W/llm16.req"
c "16.2 compact rule 7: the event compacted {\"agent\", \"replaced\": 6, \"kept\": 4} (through emit)" waitfor "je 'any(ev == \"compacted\" and e == {\"agent\": \"$PK\", \"replaced\": 6, \"kept\": 4} for ev, e in L)'"
c "16.2 compact rules 3, 12: before_llm and llm carry \"compact\": true" waitfor "je 'any(ev == \"before_llm\" and e.get(\"compact\") is True for ev, e in L) and any(ev == \"llm\" and e.get(\"compact\") is True and \"usage\" in e for ev, e in L)'"
xt "16.2 compact rule 11: last is not known after it; total counts the summary's call" 0 "^last${TAB}-${TAB}-\$" "$C" "$PK" agent tokens
c "16.2 ... (total $((CALLS + 1)) calls)" [ "$(printf '%s\n' "$OUT" | sed -n 2p | cut -f2)" = $((CALLS + 1)) ]
xt "16.2 ... the next model call makes last known again" 0 '' "$C" "$PK" agent ask 'usage 3 4'
xt "16.2 ... (last 3 4)" 0 "^last${TAB}3${TAB}4\$" "$C" "$PK" agent tokens
xt "16.2 compact rule 2: fewer than 2 entries to replace -> 0, 'nothing to compact', no event" 0 '^nothing to compact$' "$C" "$PK" agent compact -k 6
c "16.2 ... (still one compacted event)" je 'sum(1 for ev, e in L if ev == "compacted") == 1'
xt "16.2 ... and it went on (idle, not paused)" 0 '^idle$' "$C" "$PK" agent status
# status while it runs, one at a time, a pause from before stays
("$C" "$PK" agent compact -k 0 sumslow 2 > "$W/cmp1.out"; echo "rc=$?" >> "$W/cmp1.out") &
c "16.2 compact rule 1: while it runs, status line 1 paused, then a line compacting" waitfor '[ "$("$C" "$PK" agent status | head -2 | tr "\n" " ")" = "paused compacting " ]'
xt "16.2 ... one at a time: a second compact -> 1" E1 'one is running already' "$C" "$PK" agent compact
s0=$(date +%s%N); x "$C" "$PK" agent say 'said while compacting'; IDC=$OUT
c "16.2 ... a say while it runs is taken at once (it is ctl pause: new messages wait)" [ "$(ms $s0)" -lt 1500 ]
c "16.2 ... compact waits until done: 0, compacted" waitfor 'grep -qx "rc=0" "$W/cmp1.out" && grep -q "^compacted 7 entries into 1, kept 0$" "$W/cmp1.out"' 100
xt "16.2 compact rule 5: then it goes on: the message said meanwhile is answered" 0 'said while compacting$' "$C" "$PK" agent listen "$IDC"
"$C" "$PK" agent ctl pause >/dev/null
xt "16.2 compact rule 1: paused before (by someone else) -> not paused again, and stays paused after" 0 '^compacted 3 entries into 1, kept 0$' "$C" "$PK" agent compact -k 0
xt "16.2 ... (status paused)" 0 '^paused$' "$C" "$PK" agent status
"$C" "$PK" agent ctl resume >/dev/null
# not between a call and its results; not what is not answered yet
newagent; PK2=$P; IK2=$ID
"$C" "$PK2" agent ask x1 >/dev/null; "$C" "$PK2" agent ask 'use echo {"text": "a"}' >/dev/null
xt "16.2 compact rule 2: a cut between an assistant with calls and its tool result moves to before that assistant (-k 2 -> 3 entries, not 4)" 0 '^compacted 3 entries into 1, kept 3$' "$C" "$PK2" agent compact -k 2
c "16.2 ... (the assistant with the call is kept, then its tool result)" hj "$PK2" 'L[1].get("calls") and L[2]["role"] == "tool"'
xt "16.2 ... a round that stopped (llm failed): its sentence is not answered yet" T '' "$C" "$PK2" agent ask llmfail here
xt "16.2 compact rule 2: what is not answered yet stays, and all after it (-k 0: 4 entries before it)" 0 '^compacted 4 entries into 1, kept 1$' "$C" "$PK2" agent compact -k 0
c "16.2 ... (the stopped sentence is still there, last)" hj "$PK2" 'len(L) == 2 and L[1]["text"] == "llmfail here"'
x "$C" "$PK2" agent ctl cancel; "$C" "$PK2" agent history rm 1     # (the summary holds "use echo ...": fake-llm would call it)
for e in llm_failed compact_failed; do "$C" "$PK2" agent hook "$e" add --name "log16-$e" "$W/h/log16" >/dev/null; done
# failures: the history is not touched
for i in 1 2 3; do "$C" "$PK2" agent ask "f$i" >/dev/null; done
x "$C" "$PK2" agent history ls -a -j; H0=$OUT
xt "16.2 compact rule 6: the llm fails -> 1, the reason; the history as it was" E1 '^error: compact failed: llm failed: fake-llm: asked to fail the summary \(sumfail\)' "$C" "$PK2" agent compact -k 0 sumfail
c "16.2 ... (the same history)" [ "$("$C" "$PK2" agent history ls -a -j)" = "$H0" ]
c "16.2 ... the event compact_failed {\"agent\", \"reason\"}; llm_failed with \"compact\": true" waitfor "je 'any(ev == \"compact_failed\" and e.get(\"agent\") == \"$PK2\" and \"asked to fail\" in e.get(\"reason\", \"\") for ev, e in L) and any(ev == \"llm_failed\" and e.get(\"agent\") == \"$PK2\" and e.get(\"compact\") is True and e.get(\"exit\") == 1 for ev, e in L)'"
xt "16.2 ... the llm exits 3 -> 1 at once (not parked)" E1 'compact failed: the llm exited 3' "$C" "$PK2" agent compact -k 0 sumpark      # 規範沒寫，原型取的（洞 129）
c "16.2 ... no parked event, nothing waiting in status" bash -c '! grep -q "^parked " "$0" && [ "$("$1" "$2" agent status)" = idle ]' "$W/hooklog16" "$C" "$PK2"
xt "16.2 ... the reply has calls -> 1" E1 'compact failed: the reply for the summary has calls' "$C" "$PK2" agent compact -k 0 sumcalls
xt "16.2 ... an empty summary -> 1" E1 'compact failed: the summary is empty' "$C" "$PK2" agent compact -k 0 sumempty
"$C" "$PK2" agent hook before_llm add -b "$W/h/deny-compact" >/dev/null
xt "16.2 compact rule 7: no before_compact; a before_llm -b that looks at \"compact\": true blocks it -> 1" E1 'deny-compact: no summaries today' "$C" "$PK2" agent compact -k 0
xt "16.2 ... while the agent's own rounds go through" 0 '^echo: f4$' "$C" "$PK2" agent ask f4
"$C" "$PK2" agent hook before_llm rm deny-compact >/dev/null
x "$C" "$PK2" agent history ls -a -j; H0=$OUT
("$C" "$PK2" agent compact -k 0 sumslow 2 > "$W/cmp2.out"; echo "rc=$?" >> "$W/cmp2.out") &
waitfor '"$C" "$PK2" agent status | grep -qx compacting'
IN='changed meanwhile' x "$C" "$PK2" agent history set 1
c "16.2 compact rule 4: the history changed while it was asked (history set) -> 1, not replaced" waitfor 'grep -qx "rc=1" "$W/cmp2.out" && grep -q "compact failed: the history changed" "$W/cmp2.out"' 100
c "16.2 ... (only the set is in)" hj "$PK2" 'len(L) == 8 and L[0]["text"] == "changed meanwhile"'
("$C" "$PK2" agent compact -k 0 sumslow 2 > "$W/cmp3.out"; echo "rc=$?" >> "$W/cmp3.out") & CP=$!
waitfor '"$C" "$PK2" agent status | grep -qx compacting'; pkill -f "aoscall $PK2 agent compact"
c "16.2 compact rule 6: the caller went away half way -> it is done all the same" waitfor 'hj "$PK2" "len(L) == 1 and L[0][\"text\"].startswith(\"(summary of 8 earlier entries\")"' 100
wait "$CP" 2>/dev/null
for i in 1 2 3; do "$C" "$PK2" agent ask "g$i" >/dev/null; done
x "$C" "$PK2" agent history ls -a -j; H0=$OUT
("$C" "$PK2" agent compact -k 0 sumslow 3 > "$W/cmp4.out"; echo "rc=$?" >> "$W/cmp4.out") &
waitfor '"$C" "$PK2" agent status | grep -qx compacting'
xt "16.2 compact rule 6: ctl stop half way" 0 '' "$C" "$PK2" ctl stop      # 規範沒寫，原型取的（洞 130）
c "16.2 ... the caller gets 'agent stopped' (1)" waitfor 'grep -qx "rc=1" "$W/cmp4.out" && grep -q "^error: agent stopped$" "$W/cmp4.out"' 100
waitfor 'lsl "$K" "$IK2${TAB}stopped${TAB}$S"' 100; "$C" "$K" kernel start "$IK2" >/dev/null; waitfor '[ -S "$PK2/.sock" ]'
c "16.2 compact rule 9: started again, nothing of it goes on: the history as when it stopped" [ "$("$C" "$PK2" agent history ls -a -j)" = "$H0" ]
# compact rule 8: the shipped hook (not hung by default)
newagent; PKA=$P
xt "16.2 compact rule 8: builtin/compact_auto is not hung by default" 0 '' "$C" "$PKA" agent hook ls
c "16.2 ... (no llm line)" bash -c '! printf "%s\n" "$0" | grep -q "^llm"' "$OUT"
echo 50 > "$PKA/agent/compact_at"
"$C" "$PKA" agent hook llm add "$ME/builtin/compact_auto" >/dev/null; "$C" "$PKA" agent hook compacted add --name log16 "$W/h/log16" >/dev/null
for i in 1 2 3 4; do "$C" "$PKA" agent ask "usage 10 1 a$i" >/dev/null; done
c "16.2 ... hung on llm with the line 50 ($PKA/agent/compact_at): below it, nothing" bash -c '! grep -q "\"agent\": \"$1\"" "$0"' "$W/hooklog16" "$PKA"      # 規範沒寫，原型取的（洞 131）
"$C" "$PKA" agent ask 'usage 100 1 over' >/dev/null
c "16.2 ... a call with in 100 > 50: the hook calls compact (-k 6: 6 kept; 4 replaced, or 3 when it came before the round ended)" waitfor "je 'any(ev == \"compacted\" and e[\"agent\"] == \"$PKA\" and e[\"kept\"] == 6 and e[\"replaced\"] in (3, 4) for ev, e in L)'" 100
c "16.2 ... once (the summary's own llm event, \"compact\": true, is left alone)" bash -c 'sleep 1; [ "$(grep -c "\"agent\": \"$1\"" "$0")" = 1 ]' "$W/hooklog16" "$PKA"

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
xt "16.3 timer rule 4 / agent rule 36: the target X agent say (no --from) gets --from X (the agent the timer is in)" 0 '^t11$' "$C" "$PT" agent timer add --after 1 -- "$PT" agent say said by the timer
c "16.3 ... (in the history with from)" waitfor "hj '$PT' 'any(e.get(\"text\") == \"said by the timer\" and e.get(\"from\") == \"$PT\" for e in L)'" 60
"$C" "$PT" agent ctl pause >/dev/null
xt "16.3 timer rule 8: paused: the timer calls all the same (say -> waits for the next round)" 0 '^t12$' "$C" "$PT" agent timer add --after 1 -- "$PT" agent say while paused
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
"$ME/aoscall" "\$a" agent timer add --name from-started --every 1d -- /bin/true < /dev/null > "$W/tstart.out"; echo "rc=\$?" >> "$W/tstart.out"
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
newagent; MA=$P; IMA=$ID; newagent; MB=$P; IMB=$ID; newagent; MC=$P
for r in "$MA" "$MB" "$MC"; do "$C" "$r" agent hook new_mail add --name log16 "$W/h/log16" >/dev/null; done
"$C" "$MB" agent hook started add --name log16 "$W/h/log16" >/dev/null
c "16.4 agent rule 57: X/agent/mail/.exec is there (a link to ./mail-exec)" [ -L "$MB/agent/mail/.exec" -a "$(readlink "$MB/agent/mail/.exec")" = "$ME/mail-exec" ]
xt "16.4 agent rule 59: the source's default notify hook on new_mail is mail_notify" 0 "^mail_notify${TAB}notify${TAB}$S/agent/hooks/new_mail/notify/mail_notify\$" "$C" "$MB" agent hook new_mail ls
xt "16.4 mail rule 8: ls with no letter -> 0, nothing" 0 '' "$C" "$MB" agent mail ls
LET='{"id": 7, "from": "/some/sender", "to": "/elsewhere", "at": "2026-12-08T01:02:03Z", "status": "REQUEST", "title": "a put by hand", "text": "body", "extra": [1, 2]}'
IN=$LET xt "16.4 mail rule 4: put a letter (JSON on stdin) -> 0, nothing on stdout (\"to\", \"from\" not checked: rule 1, 4)" 0 '' "$C" "$MB" agent mail put
c "16.4 ... (nothing printed)" [ -z "$OUT" ]
xt "16.4 mail rule 8: ls: n TAB in TAB new TAB status TAB from TAB at TAB title" 0 "^1${TAB}in${TAB}new${TAB}REQUEST${TAB}/some/sender${TAB}2026-12-08T01:02:03Z${TAB}a put by hand\$" "$C" "$MB" agent mail ls
c "16.4 mail rule 9: the event new_mail {\"agent\", \"letters\": [{\"n\", \"from\", \"status\", \"title\"}]}" waitfor "je 'any(ev == \"new_mail\" and e == {\"agent\": \"$MB\", \"letters\": [{\"n\": 1, \"from\": \"/some/sender\", \"status\": \"REQUEST\", \"title\": \"a put by hand\"}]} for ev, e in L)'"      # 規範沒寫，原型取的（洞 127）
c "16.4 mail rule 9 / agent rule 59: mail_notify says it to the agent itself, --from itself" waitfor "hj '$MB' 'any(e.get(\"from\") == \"$MB\" and e.get(\"text\") == \"[mail] 1 new: #1 REQUEST from /some/sender: a put by hand. Read: mail show <n> (gone after reading; add --keep to keep it). Reply: mail send --re <n>.\" for e in L)'" 100
IN='not json' xt "16.4 mail rule 4: put that is not JSON -> 1, said why; not taken" E1 'not taken: not JSON' "$C" "$MB" agent mail put
IN='[1]' xt "16.4 ... not a JSON object -> 1" E1 'not a JSON object' "$C" "$MB" agent mail put
IN='{"id": 1, "from": "/a", "to": "/b", "at": "x", "status": "DONE"}' xt "16.4 ... no title -> 1" E1 'no "title"' "$C" "$MB" agent mail put      # 規範沒寫，原型取的（洞 122）
IN='{"id": 1, "from": "/a", "to": "/b", "at": "x", "status": "MAYBE", "title": "t"}' xt "16.4 ... a status not of the six -> 1" E1 'not one of the six' "$C" "$MB" agent mail put
xt "16.4 ... (still one letter)" 0 '' "$C" "$MB" agent mail ls
c "16.4 ... (one line)" [ "$(lines)" = 1 ]
IN=$LET xt "16.4 agent rule 56: put also as X/agent/mail put (the .exec hands it to the running agent)" 0 '' "$C" "$MB/agent/mail" put      # 規範沒寫，原型取的（洞 121）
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
xt "16.4 mail rule 7: to a root nothing answers at -> non-0, said why; not kept" E 'did not take the letter' "$C" "$MA" agent mail send --to "$W/nobody-here" --status DONE --keep lost
c "16.4 mail rule 11: one line in the log, the number and the receiver only (no title)" bash -c 'grep -qE "^$2 mail: letter [0-9]+ to $1 was not taken \(exit 127\)\$" "$0/log" && ! grep -q "lost" "$0/log"' "$MA" "$W/nobody-here" "$TS"
xt "16.4 mail rule 6: in and out share one row of numbers, on and never again" 0 '' "$C" "$MA" agent mail ls -a
c "16.4 ... (they only go up)" python3 -c 'import sys; ns=[int(l.split("\t")[0]) for l in sys.argv[1].splitlines()]; assert ns == sorted(ns) and len(set(ns)) == len(ns), ns' "$OUT"
xt "16.4 mail rule 8: ls --new (only received, not seen)" 0 '' "$C" "$MB" agent mail ls --new
c "16.4 ... (no seen, no out)" bash -c '! printf "%s\n" "$0" | grep -qE "${TAB}(seen|out)${TAB}"' "$OUT"
xt "16.4 ... ls --out" 0 "^[0-9]+${TAB}out${TAB}-${TAB}" "$C" "$MB" agent mail ls --out
c "16.4 ... (all out)" bash -c '! printf "%s\n" "$0" | grep -q "${TAB}in${TAB}"' "$OUT"
xt "16.4 ... ls -n 1: the last one" 0 '' "$C" "$MB" agent mail ls -n 1
c "16.4 ... (one line)" [ "$(lines)" = 1 ]
xt "16.4 ... ls -j: the letter + n, dir, seen" 0 '' "$C" "$MB" agent mail ls -j -n 1      # 規範沒寫，原型取的（洞 120）
c "16.4 ... (n, dir, seen)" python3 -c 'import json,sys; l=json.loads(sys.argv[1]); assert l["dir"] in ("in", "out") and isinstance(l["n"], int) and "seen" in l and "title" in l' "$OUT"
xt "16.4 mail rule 8: rm <n> -> gone" 0 '' "$C" "$MB" agent mail rm 1
xt "16.4 ... rm a number that is not there -> 1" E1 'no letter 1' "$C" "$MB" agent mail rm 1      # 規範沒寫，原型取的（洞 126）
xt "16.4 ... show a number that is not there -> 1" E1 'no letter 1' "$C" "$MB" agent mail show 1
# stopped: put falls to the .exec (mail rule 4, agent rules 57, 58)
x "$C" "$MB" agent mail ls -a; MBLS=$OUT
"$C" "$K" kernel kill "$IMB"
xt "16.4 mail rule 4: send to a stopped agent: 0, put's English line, then the number" 0 "^$MB is not running; the letter will be read when it starts\\.\$" "$C" "$MA" agent mail send --to "$MB" --status PROGRESS while you sleep
c "16.4 ... (the last line the number)" bash -c '[ "$(printf "%s\n" "$0" | tail -1 | grep -cE "^[0-9]+$")" = 1 ]' "$OUT"
c "16.4 ... the .exec put it in the spool (one file)" [ "$(ls "$MB/agent/mail/spool" | wc -l)" = 1 ]
xt "16.4 mail rule 4: other mail commands need it running: ls -> 1, said in English" E1 'is not running, so "mail ls" cannot be done now' "$C" "$MB" agent mail ls
IN='[2]' xt "16.4 ... a bad letter is refused by the .exec too -> 1" E1 'not a JSON object' "$C" "$MB/agent/mail" put
for i in 1 2 3 4 5; do IN="{\"id\": $i, \"from\": \"/s$i\", \"to\": \"$MB\", \"at\": \"2026-12-08T00:00:0${i}Z\", \"status\": \"REQUEST\", \"title\": \"batch $i\"}" x "$C" "$MB" agent mail put; done
echo 'not a letter' > "$MB/agent/mail/spool/00000000000000000001-junk.json"
: > "$W/hooklog16"; "$C" "$K" kernel start "$IMB"; waitfor '[ -S "$MB/.sock" ]'
c "16.4 agent rule 58: started again: the 6 letters put while it was stopped are in, numbered" waitfor '[ "$("$C" "$MB" agent mail ls -a --new | wc -l)" -ge 6 ]'
c "16.4 mail rule 5: the one it could not read is deleted; one line in the log, the reason only" bash -c 'grep -qE "^$1 mail: deleted a letter it could not read \(not JSON\)\$" "$0/log" && [ -z "$(ls "$0/agent/mail/spool")" ]' "$MB" "$TS"
c "16.4 mail rule 9 / agent rule 58: one new_mail with the 6, after started" waitfor "je 'len([1 for ev, e in L if e.get(\"agent\") == \"$MB\"]) >= 2 and [ev for ev, e in L if e.get(\"agent\") == \"$MB\"][:2] == [\"started\", \"new_mail\"] and [len(e[\"letters\"]) for ev, e in L if ev == \"new_mail\" and e.get(\"agent\") == \"$MB\"] == [6]'"      # 規範沒寫，原型取的（洞 128）
c "16.4 mail rule 9: mail_notify lists at most 5" waitfor "hj '$MB' 'any(e.get(\"text\", \"\").startswith(\"[mail] 6 new: \") and e[\"text\"].count(\"#\") == 5 and \"(and 1 more: mail ls --new)\" in e[\"text\"] for e in L)'" 100
xt "16.4 agent rule 58: the mailbox is kept across the restart (the letters from before, the same numbers)" 0 '' "$C" "$MB" agent mail ls -a
c "16.4 ... (the old lines are still there)" bash -c 'printf "%s\n" "$1" | while IFS= read -r l; do printf "%s\n" "$0" | grep -qxF -- "$l" || exit 1; done' "$OUT" "$MBLS"
xt "16.4 mail rule 9: mail_notify can be taken away (hook new_mail rm mail_notify)" 0 '' "$C" "$MB" agent hook new_mail rm mail_notify
# agent rule 60: the .sock files go first thing when it stops
"$C" "$MB" agent hook status add --name slow "$W/h/slow-notify" >/dev/null
MBP=$(procof "$MB"); "$C" "$MB" ctl stop >/dev/null
c "16.4 agent rule 60: ctl stop: X/.sock and X/agent/.sock are gone while it still ends its work" bash -c '[ ! -e "$0/.sock" -a ! -e "$0/agent/.sock" ] && kill -0 "$1" 2>/dev/null' "$MB" "$MBP"
IN='{"id": 1, "from": "/late", "to": "/x", "at": "2026-12-08T00:00:00Z", "status": "DONE", "title": "late one"}' xt "16.4 ... a put meanwhile goes to the .exec (the spool)" 0 'is not running; the letter will be read when it starts' "$C" "$MB" agent mail put
waitfor 'gone "$MBP"' 100; "$C" "$K" kernel start "$IMB" >/dev/null; waitfor '[ -S "$MB/.sock" ]'
xt "16.4 ... and is read when it starts" 0 "${TAB}late one\$" "$C" "$MB" agent mail ls -n 1
xt "16.4 layout-check: mail and timer are under X/agent/ (ok)" 0 '^ok$' "$ME/layout-check" "$MB" "$PT"
