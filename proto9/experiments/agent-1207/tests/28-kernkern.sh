# tests/28-kernkern.sh: run.sh section 28 (12-09, user paragraph 297, line p9-kernlib-split-1209): a plain kernel hung under another kernel -- kernel exec of defs/kernel (its .exec links to ./kernel; no argv, AOS_PROC_SELF = its root), two and three levels (kernel -> kernel -> kernel -> agent); ls -l, procs, the root called directly; put to sleep / killed / its kernel stopping: the tree under it sleeps and comes back with it; a cut-off (kill -9 of the whole tree) starts what it was running. Sourced by run.sh in order. Not a script of its own.
echo; echo "# 28. a kernel under a kernel (user 12-09 paragraph 297)"

K28=$W/K28; SK=$ME/defs/kernel
k28() { "$ME/kernel" "$K28" > "$W/kernel28.log" 2>&1 & K28P=$!; BG+=("$K28P"); waitfor '[ -S "$K28/.sock" ]' 200; }
k28
# every process of the tree under root $1 (its own and all below: same AOS_PROC_SELF prefix)
tree28() { procof "$1(/kernel/procs/.*)?"; }
up28() { waitfor '[ "$("$C" "$K2/kernel/procs/alice" state 2>/dev/null)" = running ] && [ "$("$C" "$K3" state 2>/dev/null)" = running ] && [ "$("$C" "$A3" state 2>/dev/null)" = running ]' 300; }

xt "28.1 kernel exec defs/kernel (a source folder whose .exec is ./kernel) -> 0, its id" 0 '^kernel$' "$C" "$K28" kernel exec "$SK"
K2=$K28/kernel/procs/kernel
c "28.1 ... it serves its root (no argv: AOS_PROC_SELF is its K): K2 state -> running" waitfor '[ "$("$C" "$K2" state 2>/dev/null)" = running ]' 200
c "28.1 ... its log is the one the kernel above opened: K2/log has its 'kernel: up' line" waitfor 'grep -qE "^$TS kernel: up: $K2\$" "$K2/log"' 100
xt "28.1 ... kernel ls -l above: kernel running" 0 "^kernel${TAB}running${TAB}$SK\$" "$C" "$K28" kernel ls -l
xt "28.2 K2 kernel exec alice -> 0 (two levels: kernel -> kernel -> agent)" 0 '^alice$' "$C" "$K2" kernel exec "$S"
xt "28.2 K2 kernel exec defs/kernel -> 0 (a third kernel)" 0 '^kernel$' "$C" "$K2" kernel exec "$SK"
K3=$K2/kernel/procs/kernel
waitfor '[ -S "$K3/.sock" ]' 200
xt "28.2 K3 kernel exec alice -> 0 (three levels: kernel -> kernel -> kernel -> agent)" 0 '^alice$' "$C" "$K3" kernel exec "$S"
A3=$K3/kernel/procs/alice
c "28.2 ... the agent at the bottom runs and answers" eval 'up28 && "$C" "$A3" agent ask hi > /dev/null'
c "28.2 ... it got AOS_KERNEL = K3 (the kernel that started it)" bash -c 'for p in $0; do tr "\0" "\n" < /proc/$p/environ | grep -qx "AOS_KERNEL=$1" && exit 0; done; exit 1' "$(procof "$A3")" "$K3"
xt "28.3 K2 kernel ls -l (its root called directly)" 0 "^alice${TAB}running${TAB}$S\$" "$C" "$K2" kernel ls -l
c "28.3 ... (and the third kernel)" has "kernel${TAB}running${TAB}$SK"
xt "28.3 K28 kernel procs kernel kernel ls -l (through procs)" 0 "^alice${TAB}running${TAB}$S\$" "$C" "$K28" kernel procs kernel kernel ls -l
xt "28.3 K28 kernel procs kernel kernel procs kernel kernel ls -l (two procs deep)" 0 "^alice${TAB}running${TAB}$S\$" "$C" "$K28" kernel procs kernel kernel procs kernel kernel ls -l
xt "28.3 K3/kernel/procs/alice as a root directly: agent status" 0 '^(idle|busy)$' "$C" "$A3" agent status
xt "28.3 defs/kernel by hand with an argv -> 2 (S/.exec takes only what kernel exec does)" E2 'S/.exec takes only this' "$SK/.exec" "$W/k28x"
c "28.3 ... (no kernel started there)" [ ! -e "$W/k28x" ]

# put to sleep by the kernel above: the tree under it sleeps (kept), and wakes with it
xt "28.4 K28 kernel sleep kernel -> 0" 0 '' "$C" "$K28" kernel sleep kernel
c "28.4 ... every process of the tree is gone" waitfor '[ -z "$(tree28 "$K2")" ]' 200
c "28.4 ... K2 kept its procs, sleeping; K3 kept its agent, sleeping" python3 -c 'import json,sys; a=json.load(open(sys.argv[1]+"/kernel/registry.json")); b=json.load(open(sys.argv[2]+"/kernel/registry.json")); assert a["alice"]["status"]==a["kernel"]["status"]=="sleeping" and b["alice"]["status"]=="sleeping", (a, b)' "$K2" "$K3"
xt "28.4 ... K2 state: not answered now (127: it ended, its state file went with it)" 127 '' "$C" "$K2" state
xt "28.5 K28 kernel wake kernel -> 0" 0 '' "$C" "$K28" kernel wake kernel
c "28.5 ... the whole tree is back (K2's agent, K3, K3's agent running)" up28
c "28.5 ... K2's log: alice and kernel woken" eval 'grep -q "kernel: alice woken" "$K2/log" && grep -q "kernel: kernel woken" "$K2/log"'
xt "28.6 K28 kernel kill kernel -> 0 (stopped, kept)" 0 '' "$C" "$K28" kernel kill kernel
c "28.6 ... every process of the tree is gone" waitfor '[ -z "$(tree28 "$K2")" ]' 200
xt "28.6 ... kernel ls -l above: stopped" 0 "^kernel${TAB}stopped${TAB}$SK\$" "$C" "$K28" kernel ls -l
xt "28.6 K28 kernel start kernel -> 0" 0 '' "$C" "$K28" kernel start kernel
c "28.6 ... the whole tree is back" up28

# the kernel above stopping (SIGTERM): it puts K2 to sleep, K2 its own; started again, all come back
kill "$K28P"; waitfor "gone $K28P" 300
c "28.7 the top kernel stopped: every process of the tree is gone" waitfor '[ -z "$(tree28 "$K28")" ]' 200
xt "28.7 ... K28 state: not answered (127)" 127 '' "$C" "$K28" state
k28
c "28.7 started again: the whole tree is back" up28

# a cut-off: kill -9 of everything under K28 (the top one stays): K2 started again starts what it was running
P28=$(tree28 "$K2"); kill -9 $P28 2>/dev/null
c "28.8 kill -9 K2 and everything under it" waitfor '[ -z "$(tree28 "$K2")" ]' 200
c "28.8 ... the kernel above marks it stopped" waitfor 'lsl "$K28" "kernel${TAB}stopped${TAB}$SK"' 200
xt "28.8 K28 kernel start kernel -> 0" 0 '' "$C" "$K28" kernel start kernel
c "28.8 ... the tree is back: what K2 and K3 were running starts again (kernel rule 24, user paragraph 295)" up28
c "28.8 ... K3's log says its agent was cut off and starts again" grep -q "alice was running when this kernel was cut off: it starts again" "$K3/log"
kill "$K28P"; waitfor "gone $K28P" 300
c "28.9 (the end of section 28: nothing of K28 left)" waitfor '[ -z "$(tree28 "$K28")" ]' 200
