# tests/16-round12.sh: run.sh section 16, first half (16.1-16.2; the rest is in tests/16b-round12-timer-mail.sh) (round 12 (spec-1208 + mail 0.2.1, kernel 0.3.0, agent 0.2.1): agent usage (rules 38-42), timer 0.2.0 (agent rules 51-55), mail 0.2.1 (agent rules 56-60), extension compact 0.1.0); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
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
# agent 0.11.0 (user 12-12 paragraphs 464, 465): cache_read, cache_write, fresh, turns (was calls), ctx -- kept in last, the first three added up in total, printed by tokens
xt "16.1b agent rule 38 (0.11.0): a usage with cache_read, cache_write, fresh, turns, ctx -> answered" 0 '^echo: usage 242877 1237' "$C" "$PU" agent ask 'usage 242877 1237 cache_read=240326 cache_write=2541 fresh=10 turns=5 ctx=48000'
xt "16.1b agent rule 40: tokens prints them after in and out (only those known)" 0 '' "$C" "$PU" agent tokens
c "16.1b ... last: cache read/write, fresh, turns, ctx; total: cache read/write, fresh (added up from the first call that had them)" [ "$(printf '%s\n' "$OUT" | head -2)" = "$(printf 'last\t242877\t1237\tcache read 240326 write 2541\tfresh 10\tturns 5\tctx 48000\ntotal\t8\t%s\t%s\tcache read 240326 write 2541\tfresh 10' $(( $(printf '%s\n' "$TOK" | sed -n 2p | cut -f3) + 1 + 242877)) $(( $(printf '%s\n' "$TOK" | sed -n 2p | cut -f4) + 1 + 1237)))" ]
xt "16.1b ... a call with cache_read only: last shows that, total adds it (write, fresh stay)" 0 '' "$C" "$PU" agent ask 'usage 5 1 cache_read=4'
x "$C" "$PU" agent tokens
c "16.1b ... (last 5 1 cache read 4; total cache read 240330 write 2541, fresh 10)" bash -c '[ "$(printf "%s\n" "$0" | sed -n 1p)" = "$(printf "last\t5\t1\tcache read 4")" ] && printf "%s\n" "$0" | sed -n 2p | grep -q "$(printf "\tcache read 240330 write 2541\tfresh 10\$")"' "$OUT"
xt "16.1b agent rule 40: tokens -j: last as it is, total with cache_read, cache_write, fresh" 0 '' "$C" "$PU" agent tokens -j
c "16.1b ... (the JSON)" python3 -c 'import json,sys; d=json.loads(sys.argv[1]); t=d["total"]; assert d["last"] == {"in": 5, "out": 1, "cache_read": 4} and (t["calls"], t["cache_read"], t["cache_write"], t["fresh"]) == (9, 240330, 2541, 10), d' "$OUT"
c "16.1b agent rule 41: the event llm carries the usage as it is (turns, ctx too)" waitfor "je 'any(ev == \"llm\" and e.get(\"usage\", {}).get(\"ctx\") == 48000 and e[\"usage\"].get(\"turns\") == 5 for ev, e in L)'"
"$C" "$K" kernel kill "$IU"
python3 -c 'import json,sys; f=sys.argv[1]; d=json.load(open(f)); [d["usage"].pop(k) for k in ("cache_read", "cache_write", "fresh")]; json.dump(d, open(f, "w"))' "$PU/agent/save.json"
"$C" "$K" kernel start "$IU"; waitfor '[ -S "$PU/.sock" ]'
xt "16.1b agent rule 39: a save.json from before 0.11.0 (no cache_read, cache_write, fresh in its usage) is read: tokens as before" 0 "^total${TAB}9${TAB}[0-9]+${TAB}[0-9]+\$" "$C" "$PU" agent tokens
"$C" "$PU" agent ask 'usage 3 1 fresh=3' > /dev/null
xt "16.1b ... and it adds on from there (fresh 3 only)" 0 "^total${TAB}10${TAB}[0-9]+${TAB}[0-9]+${TAB}fresh 3\$" "$C" "$PU" agent tokens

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
waitfor '"$C" "$PK2" agent status | grep -qx compacting'; pkill -f "aos req $PK2 agent compact"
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
x "$C" "$PKA" agent ask 'usage 1000 1 ctx=10 big'
c "16.2 compact_auto (agent 0.11.0, compact 0.2.2 rule 8): a usage with ctx is judged by ctx: in 1000 but ctx 10 (< 50) -> no compact" bash -c 'sleep 1; [ "$(grep -c "\"agent\": \"$1\"" "$0")" = 1 ]' "$W/hooklog16" "$PKA"
x "$C" "$PKA" agent ask 'usage 1 1 ctx=100 deep'
c "16.2 ... in 1 but ctx 100 (> 50) -> compact" waitfor "je 'sum(1 for ev, e in L if ev == \"compacted\" and e[\"agent\"] == \"$PKA\") == 2'" 100
