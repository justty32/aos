# tests/05-talk.sh: run.sh section 5 (running agent v0.1.0: say, ask, listen, chat); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
echo; echo "# 5. running agent v0.1.0: say, ask, listen, chat"
newagent; P5=$P; "$C" "$P5" agent tools add "$ME/tools/sleep" >/dev/null
xt "5.1 say with words in argv -> last line is the id" 0 '^m1$' "$C" "$P5" agent say 幫我看一下log
timeout 20 "$C" "$P5" agent listen m1 >/dev/null 2>&1   # the first one answered before the second is said (a loaded machine would take both into one round)
IN='from stdin' xt "5.1 say with the sentence on stdin" 0 '^m2$' "$C" "$P5" agent say
xt "5.3 listen <id>" 0 '^echo: 幫我看一下log$' "$C" "$P5" agent listen m1
xt "5.3 listen the stdin one" 0 '^echo: from stdin$' "$C" "$P5" agent listen m2
xt "5.3 listen unknown -> 1" E1 '^error: unknown id' "$C" "$P5" agent listen m999
xt "5.2 ask waits for the answer" 0 '^echo: what now$' "$C" "$P5" agent ask what now
xt "5.1 empty say -> error" E '^error: agent say: empty message' "$C" "$P5" agent say
xt "5.1 words starting with - go after -- (argparse; user-advice 12-07)" 0 '^m[0-9]+$' "$C" "$P5" agent say -- -x marks the spot; ID5=$(printf '%s\n' "$OUT" | tail -1)
xt "5.1 ... the sentence is whole" 0 '^echo: -x marks the spot$' "$C" "$P5" agent listen "$ID5"
xt "5.1 ... without --, a usage error" E '^error: agent say: unrecognized arguments: -x' "$C" "$P5" agent say -x marks
xt "5.2 ask with -- too" 0 '^echo: --not-a-flag here$' "$C" "$P5" agent ask -t 5 -- --not-a-flag here
IN=$'one\ntwo\n' xt "5.4 chat: a say/listen loop until stdin ends" 0 '^echo: two$' "$C" "$P5" agent chat
c "5.4 ... one answer per line" [ "$(printf '%s\n' "$OUT" | tr '\n' '|')" = "echo: one|echo: two|" ]
x "$C" "$P5" agent say 'use sleep {"seconds": 1}'; I1=$(printf '%s\n' "$OUT" | tail -1)
sleep 0.4
x "$C" "$P5" agent say butting in; I2=$(printf '%s\n' "$OUT" | tail -1)
x "$C" "$P5" agent listen "$I1"; L1=$OUT
x "$C" "$P5" agent listen "$I2"; L2=$OUT
c "5.5 a sentence said mid-round joins it: one shared answer ($L1)" [ "$L1" = "$L2" -a "$L1" = "echo: butting in" ]
x "$C" "$P5" agent say 'use sleep {"seconds": 1}'; I1=$(printf '%s\n' "$OUT" | tail -1)
sleep 0.4
x "$C" "$P5" agent say --queue waits its turn; I2=$(printf '%s\n' "$OUT" | tail -1)
x "$C" "$P5" agent listen "$I1"; L1=$OUT
x "$C" "$P5" agent listen "$I2"; L2=$OUT
c "5.5 --queue: one answer each ($L1 / $L2)" [ "$L1" = "tool results: slept 1" -a "$L2" = "echo: waits its turn" ]
xt "5.6 ask -t 5: answered in time -> 0" 0 '^echo: quick one$' "$C" "$P5" agent ask -t 5 quick one
s0=$(date +%s%N); x "$C" "$P5" agent ask -t 1 'slow 3 taken in'; MS=$(ms $s0); IT=$(idof)
t "5.6 ask -t 1, already in the round -> 3 (taken: do not send it again), cannot withdraw (English)" T '^ask timed out after 1s\. The message \(id m[0-9]+\) was already taken into the current round, so it could not be withdrawn: the agent may still answer it\.'
c "5.6 ... the last line is its id ($IT; agent v0.1.0 #5)" lastis "$IT"
c "5.6 ... after about 1 s ($MS ms)" [ "$MS" -lt 2500 ]
c "5.6 ... it says how to listen later" bash -c 'printf "%s\n" "$0" | grep -qF "Use \"$1 agent listen $2\" to get the answer later"' "$OUT" "$P5" "$IT"
xt "5.6 ... and it does answer: listen <id>" 0 '^echo: slow 3 taken in$' "$C" "$P5" agent listen "$IT"
x "$C" "$P5" agent say 'use sleep {"seconds": 2}'; IR=$(printf '%s\n' "$OUT" | tail -1)
sleep 0.4
x "$C" "$P5" agent ask -t 1 joiner; IW=$(idof)
t "5.6 ask -t 1, waiting for the next model call -> 124 (not 3: withdrawn)" E124 "^error: ask timed out.*had not been taken in yet \(it was waiting for the agent's next call to the model\), so it was withdrawn: the agent never saw it and will not answer it\. Say or ask again"
xt "5.6 ... the round goes on without it" 0 '^tool results: slept 2$' "$C" "$P5" agent listen "$IR"
xt "5.6 ... listen on the withdrawn id -> 1 (not 3), withdrawn: ... (user-advice 12-07)" E1 '^error: withdrawn: ask timed out' "$C" "$P5" agent listen "$IW"
x "$C" "$P5" agent history ls -a; c "5.6 ... it is not in the history" [ -z "$(printf '%s\n' "$OUT" | grep joiner)" ]
x "$C" "$P5" agent say 'slow 2 q-round'; IR=$(printf '%s\n' "$OUT" | tail -1)
sleep 0.4
xt "5.6 ask -t 1 --queue while busy -> 124, withdrawn from the queue" E124 'had not been taken in yet \(it was still waiting in the queue' "$C" "$P5" agent ask -t 1 --queue queued one
xt "5.6 ... the round's answer is its own" 0 '^echo: slow 2 q-round$' "$C" "$P5" agent listen "$IR"
sleep 0.3; x "$C" "$P5" agent history ls -a; c "5.6 ... the queued one never ran" [ -z "$(printf '%s\n' "$OUT" | grep 'queued one')" ]
xt "5.6 --timeout 0 -> 2" E 'more than 0' "$C" "$P5" agent ask --timeout 0 x
