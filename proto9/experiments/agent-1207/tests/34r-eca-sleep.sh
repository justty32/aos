# tests/34r-eca-sleep.sh: run.sh section 34r (12-14, line p9-sleep-1214, step 2): eca-sleep called by the link X/eca/bin/sleep over a hand-written X/agent/status (no agent, no kernel) -- the same as /usr/bin/sleep for --help, bad operands, 0.2 0.1 and 1m; the real sleep for the four pass-through cases and up to 30 s; 30-600 s ending early (75) when a pending: line shows up or the status is gone, a pending: line there from the start not ending at once (review must-fix 2); over 600 s and infinity not slept; the timer line (--after rounded up, the aos of the tree eca-sleep sits in). Sourced by run.sh in order. Not a script of its own.
echo; echo "# 34r. eca-sleep: the sleep of an eca agent (line p9-sleep-1214)"
SL=$W/sl; SX=$SL/X; mkdir -p "$SX/agent" "$SX/eca/bin" "$SL/other/bin" "$SL/tree/bin" "$SL/tree/lib/agent-1207"
ln -s "$ME/eca-sleep" "$SX/eca/bin/sleep"; ln -s "$ME/eca-sleep" "$SL/other/bin/sleep"
og() { printf '%s\n' "$OUT" | grep -qE -- "$1"; }; o1() { printf '%s\n' "$OUT" | head -1 | grep -qE -- "$1"; }; ev() { eval "$1"; }   # a line of OUT matches; line 1 does; all of a shell condition
SB=$SX/eca/bin/sleep; ST=$SX/agent/status; SLP=()
printf 'busy\n' > "$ST"
slr() { OUT=$( (exec -a "$1" /usr/bin/sleep "${@:2}") 2>&1 ); RC=$?; }   # the real sleep with this argv[0]
same() {   # same NAME ARGS...: X/eca/bin/sleep ARGS says and returns what /usr/bin/sleep does under the same argv
  slr "$SB" "${@:2}"; local o=$OUT r=$RC; x "$SB" "${@:2}"
  if [ "$OUT" = "$o" ] && [ "$RC" = "$r" ]; then ok "$1"; else no "$1" "exit $RC/$r; $(printf '%s' "$OUT" | head -c 200 | tr '\n' '|') vs $(printf '%s' "$o" | head -c 200 | tr '\n' '|')"; fi; }
same "34r.1 --help: as /usr/bin/sleep" --help
same "34r.1 --version: as /usr/bin/sleep" --version
same "34r.1 no operand: as /usr/bin/sleep"
same "34r.1 a bad operand (5x): as /usr/bin/sleep" 5x
same "34r.1 a bad operand (-3): as /usr/bin/sleep" -3
T=$(date +%s%N); x "$SB" 0.2 0.1; E=$(ms "$T")
c "34r.2 0.2 0.1 -> 0 after about 0.3 s ($E ms)" ev '[ "$RC" = 0 ] && [ -z "$OUT" ] && [ "$E" -ge 280 ] && [ "$E" -lt 2000 ]'
spy() { python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import ecasleep as S; print(S.parse(sys.argv[2:]))' "$ME" "$@"; }
c "34r.2 the parsing: 1m = 60, 0.2 0.1 = 0.3 (summed), 1h 1d .5s, -- 31, infinity, bad ones None" \
  [ "$(spy 1m; spy 0.2 0.1; spy 1h 1d .5s; spy -- 31; spy infinity; spy 5x; spy --help; spy)" = "$(printf '60.0\n0.30000000000000004\n90000.5\n31.0\ninf\nNone\nNone\nNone')" ]
started() { local i; for i in $(seq 40); do [ "$(readlink "/proc/$1/exe" 2>/dev/null)" = /usr/bin/sleep ] && return 0; /usr/bin/sleep 0.05; done; return 1; }
bgs() { "$@" 2> "$SL/err" & SLP+=($!); LP=$!; }   # one in the background, its stderr in SL/err; LP = its pid
endit() { kill "$1" 2>/dev/null; wait "$1" 2>/dev/null; }
bgs "$SB" 20; c "34r.3 20 s (up to 30): the real sleep, the same pid, argv as called" started "$LP" && [ "$(tr '\0' ' ' < "/proc/$LP/cmdline")" = "$SB 20 " ]; endit "$LP"
bgs "$SL/other/bin/sleep" 40; c "34r.4 not called as .../eca/bin/sleep -> the real sleep" started "$LP"; endit "$LP"
mv "$ST" "$ST.x"; bgs "$SB" 40; c "34r.4 no X/agent/status -> the real sleep" started "$LP"; endit "$LP"; mv "$ST.x" "$ST"
bgs env AOS_AGENT_SELF="$SL/other" "$SB" 40; c "34r.4 AOS_AGENT_SELF another agent -> the real sleep" started "$LP"; endit "$LP"
bgs env AOS_PROC_SELF="$SL/other" "$SB" 40; c "34r.4 AOS_PROC_SELF another proc -> the real sleep" started "$LP"; endit "$LP"
bgs env AOS_AGENT_SELF="$SX" "$SB" 40; /usr/bin/sleep 1.5
c "34r.5 AOS_AGENT_SELF this X, 40 s: slept here (python, not /usr/bin/sleep), still going" ev 'kill -0 "$LP" && [ "$(readlink "/proc/$LP/exe")" != /usr/bin/sleep ]'
printf 'busy\npending: m41 m42; eca open asked 15:20:01; ctl pause (held until the model call running since 15:10:00 returns)\n' > "$ST.new"; mv "$ST.new" "$ST"
T=$(date +%s%N); wait "$LP"; RC=$?; E=$(ms "$T")
c "34r.5 a pending: line shows up -> 75 within 2 s ($E ms)" ev '[ "$RC" = 75 ] && [ "$E" -lt 2000 ]'
OUT=$(cat "$SL/err")
c "34r.5 ... every line starts 'sleep: aos: '" [ -z "$(printf '%s\n' "$OUT" | grep -v '^sleep: aos: ')" ]
c "34r.5 ... line 1: ended after 1 or 2 of 40 s, 2 messages (m41 m42), the other parts as they are" \
  o1 '^sleep: aos: ended after [12] of 40 s \(exit 75\): something waits for this agent: 2 messages \(m41 m42\); eca open asked 15:20:01; ctl pause \(held until the model call running since 15:10:00 returns\)\.$'
c "34r.5 ... says what follows runs now, early, and a subagent puts it in its report" \
  ev "has 'sleep: aos: it reaches the agent when this turn ends. What follows this sleep on the same command line runs now, early.' && has 'sleep: aos: a subagent: put this in your report instead.'"
c "34r.5 ... the timer line: --after 38 or 39 (rounded up), aos as a word (no bin/aos over this eca-sleep)" \
  og "^sleep: aos:   aos req $SX agent timer add --after 3[89] -- aos req $SX agent say --from $SX 'timer: the 40 s wait from [0-9:]{8} is over'\$"
bgs "$SB" 40; /usr/bin/sleep 2
c "34r.6 pending: there from the start: not over at once (sleeps 30 s before 75; review must-fix 2)" kill -0 "$LP"; endit "$LP"
c "34r.6 ... in python, short=1: 75 after about 1 s, with the line" python3 -c '
import sys, time; sys.path.insert(0, sys.argv[1]); import ecasleep as S
t = time.monotonic(); c, s, p = S.wait(sys.argv[2], 300, short=1)
sys.exit(0 if c == 75 and 0.9 < time.monotonic() - t < 1.6 and p.startswith("m41 m42;") else 1)' "$ME" "$SX"
printf 'idle\n' > "$ST"
c "34r.7 in python, no pending: 1.5 s slept whole -> 0" python3 -c '
import sys, time; sys.path.insert(0, sys.argv[1]); import ecasleep as S
t = time.monotonic(); c, s, p = S.wait(sys.argv[2], 1.5, tick=0.2)
sys.exit(0 if (c, p) == (0, None) and 1.4 < time.monotonic() - t < 2.0 else 1)' "$ME" "$SX"
bgs "$SB" 45.5; /usr/bin/sleep 1.2; rm -f "$ST"
T=$(date +%s%N); wait "$LP"; RC=$?; E=$(ms "$T"); OUT=$(cat "$SL/err")
c "34r.8 the status removed while sleeping -> 75 within 4 s ($E ms), one line, no timer" ev '[ "$RC" = 75 ] && [ "$E" -lt 4000 ] && [ "$(lines)" = 1 ] && o1 "^sleep: aos: ended after [0-9]+ of 45.5 s \(exit 75\): .*can no longer be read"'
printf 'busy\n' > "$ST"
T=$(date +%s%N); x "$SB" 6000; E=$(ms "$T")
c "34r.9 6000 -> 75 at once ($E ms), did not sleep, over the 600 s" ev '[ "$RC" = 75 ] && [ "$E" -lt 1500 ] && has "sleep: aos: did not sleep (exit 75): 6000 s is over the 600 s one sleep may take under an aos agent."'
c "34r.9 ... the timer line --after 6000" og "agent timer add --after 6000 -- aos req $SX agent say"
xt "34r.9 10m 1s (601 s) -> 75" 75 'did not sleep .*601 s is over' "$SB" 10m 1s
xt "34r.9 infinity -> 75, the tail -f line, no timer" 75 'infinity is over the 600 s' "$SB" infinity
c "34r.9 ... the tail -f line, no timer line" ev "has 'sleep: aos: a process that only has to stay alive: tail -f /dev/null' && ! og 'timer add'"
# the installed layout: home/lib/agent-1207/eca-sleep, home/bin/aos -> ../lib/aos/aos
cp "$ME/eca-sleep" "$ME/ecasleep.py" "$SL/tree/lib/agent-1207/"; mkdir -p "$SL/tree/lib/aos"; printf '#!/bin/sh\n' > "$SL/tree/lib/aos/aos"; chmod +x "$SL/tree/lib/aos/aos"
ln -s ../lib/aos/aos "$SL/tree/bin/aos"; ln -sf "$SL/tree/lib/agent-1207/eca-sleep" "$SX/eca/bin/sleep"
xt "34r.10 installed: 700.2 -> the timer line has <home>/bin/aos and --after 701" 75 "^sleep: aos:   $SL/tree/bin/aos req $SX agent timer add --after 701 -- $SL/tree/bin/aos req $SX" "$SB" 700.2
ln -sf "$ME/eca-sleep" "$SX/eca/bin/sleep"
for p in "${SLP[@]}"; do kill "$p" 2>/dev/null; wait "$p" 2>/dev/null; done
c "34r.11 no sleep of this section left running" [ -z "$(for p in "${SLP[@]}"; do kill -0 "$p" 2>/dev/null && echo "$p"; done)" ]
