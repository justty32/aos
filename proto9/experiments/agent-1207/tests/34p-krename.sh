# tests/34p-krename.sh: run.sh section 34p (12-14, line kernel-env-mv-1214; kernel rule 37): kernel rename <id> <new> -- a stopped or sleeping exec'd proc gets the new id (its root moved whole: log, history, the procs under it; target, --cwd, --env, status kept; sleeping ones wake under it when the kernel starts again); running, a call in flight, something still alive under the old root, a bad or taken name, the same name, no such proc: refused, nothing changed; an added one: only its link; a mv cut off half-way is finished or undone when the kernel starts again; an agent that is a kernel answers mv too. Its own kernel KM. Sourced by run.sh in order. Not a script of its own.
echo; echo "# 34p. kernel rename: renaming a proc (kernel rule 37)"
KMW=$W/krename; KM=$KMW/K; mkdir -p "$KMW/cwd" "$KMW/tm"
# a bare proc: notes AOS_PROC_SELF, cwd and KM_E at each start (a line added to its root's starts), then sleeps
printf '#!/bin/sh\necho "$AOS_PROC_SELF $PWD ${KM_E:-}" >> "$AOS_PROC_SELF/starts"\necho "$AOS_PROC_SELF" > "%s/self-${AOS_PROC_SELF##*/}"\nexec sleep 120\n' "$KMW" > "$KMW/tm/.exec"
chmod +x "$KMW/tm/.exec"; TM=$KMW/tm
km() { "$ME/kernel" "$KM" > "$KMW/kernel.log" 2>&1 & KMP=$!; BG+=("$KMP"); waitfor '[ -S "$KM/.sock" ]' 200; }
km
kmls() { "$C" "$KM" kernel ls -l 2>/dev/null; }
snap() { printf '%s\n%s\n' "$(kmls)" "$(ls -A "$KM/kernel/procs")"; }      # the registry as ls -l, and the roots
selfis() { SI_I=$1; waitfor '[ "$(cat "$KMW/self-$SI_I" 2>/dev/null)" = "$KM/kernel/procs/$SI_I" ]' 100; }   # (waitfor's eval has its own $1)

x "$C" "$KM" kernel exec --name m1 --cwd "$KMW/cwd" --env KM_E=kept "$TM"; selfis m1
P1=$(procof "$KM/kernel/procs/m1"); S0=$(snap)
xt "34p.1 rename m1 m2 while m1 runs -> failed, says to stop it first" E 'kernel rename: m1 is running: stop it first' "$C" "$KM" kernel rename m1 m2
c "34p.1 ... nothing changed (ls -l, the roots; m1 still runs with the same pid)" eval '[ "$(snap)" = "$S0" ] && [ -n "$P1" ] && [ "$(procof "$KM/kernel/procs/m1")" = "$P1" ]'

"$C" "$KM" kernel kill m1 > /dev/null 2>&1
xt "34p.2 kill m1, rename m1 m2 -> 0, nothing printed" 0 '^$' "$C" "$KM" kernel rename m1 m2
c "34p.2 ... ls -l: m2 stopped, the same target; no m1" eval 'lsl "$KM" "m2${TAB}stopped${TAB}$TM" && ! kmls | grep -q "^m1${TAB}"'
c "34p.2 ... the root moved whole: K/kernel/procs/m2 has its log and starts; m1 is not there" eval '[ -d "$KM/kernel/procs/m2" ] && [ ! -e "$KM/kernel/procs/m1" ] && [ "$(wc -l < "$KM/kernel/procs/m2/starts")" = 1 ] && grep -q "kernel: starting $TM" "$KM/kernel/procs/m2/log"'
xt "34p.2 start m1 -> failed (no such proc now)" E 'no proc "m1"' "$C" "$KM" kernel start m1
xt "34p.2 start m2 -> 0" 0 '' "$C" "$KM" kernel start m2
c "34p.2 ... it runs on the new root (AOS_PROC_SELF), in its --cwd, with its --env" eval 'selfis m2 && [ "$(tail -1 "$KM/kernel/procs/m2/starts")" = "$KM/kernel/procs/m2 $KMW/cwd kept" ] && [ "$(wc -l < "$KM/kernel/procs/m2/starts")" = 2 ]'
c "34p.2 ... the kernel's log says it was renamed" grep -q "kernel: m1 renamed m2" "$KM/log"

"$C" "$KM" kernel sleep m2 > /dev/null 2>&1
xt "34p.3 sleep m2, rename m2 m3 -> 0" 0 '^$' "$C" "$KM" kernel rename m2 m3
c "34p.3 ... m3 sleeping" lsl "$KM" "m3${TAB}sleeping${TAB}$TM"
xt "34p.3 wake m3 -> 0" 0 '' "$C" "$KM" kernel wake m3
c "34p.3 ... on the new root" selfis m3
"$C" "$KM" kernel sleep m3 > /dev/null 2>&1; "$C" "$KM" kernel rename m3 m4 > /dev/null 2>&1
kill "$KMP"; waitfor "gone $KMP" 300; km
c "34p.3 slept, renamed m4, the kernel stopped and started again: m4 woken on its root, with its --env" eval 'selfis m4 && lsl "$KM" "m4${TAB}running${TAB}$TM" && [ "$(tail -1 "$KM/kernel/procs/m4/starts")" = "$KM/kernel/procs/m4 $KMW/cwd kept" ]'

# refused: nothing changed
x "$C" "$KM" kernel exec --name mrun "$TM"; x "$C" "$KM" kernel exec --name mstop "$TM"; "$C" "$KM" kernel kill mstop > /dev/null 2>&1
x "$C" "$KM" kernel add "$W/both"; MAD=$(printf '%s\n' "$OUT" | tail -1)
"$C" "$KM" kernel kill m4 > /dev/null 2>&1; mkdir "$KM/kernel/procs/mleft"
S0=$(snap); L64=$(printf 'm%.0s' $(seq 64))
xt "34p.4 rename nobody m9 -> failed (no such proc)" E 'kernel rename: no proc "nobody"' "$C" "$KM" kernel rename nobody m9
for bad in '' '.' '..' '-m' '.m' 'm/x' '../m' 'm x' 'mé' "${L64}m"; do
  xt "34p.4 rename m4 '$bad' -> failed (not a name, kernel rule 35)" E 'kernel rename: .* is not a name this kernel takes' "$C" "$KM" kernel rename m4 "$bad"
done
xt "34p.4 rename m4 m4 (the same name) -> failed" E 'kernel rename: "m4" is its name already' "$C" "$KM" kernel rename m4 m4
xt "34p.4 rename m4 mrun (a running proc's name) -> failed" E 'there is a proc "mrun" already' "$C" "$KM" kernel rename m4 mrun
xt "34p.4 rename m4 mstop (a stopped one's) -> failed" E 'there is a proc "mstop" already' "$C" "$KM" kernel rename m4 mstop
xt "34p.4 rename m4 <an added one's id> -> failed" E "there is a proc \"$MAD\" already" "$C" "$KM" kernel rename m4 "$MAD"
xt "34p.4 rename m4 mleft (a folder left in K/kernel/procs) -> failed" E 'mleft is there already' "$C" "$KM" kernel rename m4 mleft
xt "34p.4 rename m4 (one word) -> usage error" E2 'usage: kernel rename <id> <new id>' "$C" "$KM" kernel rename m4
xt "34p.4 rename m4 a b (three words) -> usage error" E2 'usage: kernel rename' "$C" "$KM" kernel rename m4 a b
c "34p.4 ... none of them changed anything (ls -l, the roots, mleft empty); no journal left" eval '[ "$(snap)" = "$S0" ] && [ -z "$(ls -A "$KM/kernel/procs/mleft")" ] && [ ! -e "$KM/kernel/rename.json" ]'
rmdir "$KM/kernel/procs/mleft"
xt "34p.4 rename m4 <64 characters> -> 0, and back to m4" 0 '^$' "$C" "$KM" kernel rename m4 "$L64"
x "$C" "$KM" kernel rename "$L64" m4; c "34p.4 ... back as m4, stopped" lsl "$KM" "m4${TAB}stopped${TAB}$TM"
xt "34p.4 kernel mv (no such call) -> 2 like any unknown call, nothing done; the usage line names rename" E2 'unknown command "mv" \(nothing done\); .*rename <id> <new id>' "$C" "$KM" kernel mv m4 m5

# an added one: only its link is renamed, running or not
xt "34p.5 rename <added> madd -> 0" 0 '^$' "$C" "$KM" kernel rename "$MAD" madd
c "34p.5 ... the link madd leads to the same body; the old link is gone; ls -l: madd added" eval '[ "$(readlink "$KM/kernel/procs/madd")" = "$W/both" ] && [ ! -L "$KM/kernel/procs/$MAD" ] && lsl "$KM" "madd${TAB}added${TAB}$W/both" && [ -x "$W/both/.exec" ]'
"$C" "$KM" kernel rm madd > /dev/null 2>&1

# something alive under the old root: refused until it is gone
env AOS_PROC_SELF="$KM/kernel/procs/m4" sleep 60 & MLP=$!; BG+=("$MLP")
xt "34p.6 m4 stopped but a process with AOS_PROC_SELF=its root is alive -> failed" E 'kernel rename: something under .* is still alive' "$C" "$KM" kernel rename m4 m5
c "34p.6 ... nothing changed" eval 'lsl "$KM" "m4${TAB}stopped${TAB}$TM" && [ -d "$KM/kernel/procs/m4" ]'
kill "$MLP"; waitfor "gone $MLP" 100
env AOS_AGENT_SELF="$KM/kernel/procs/m4/kernel/procs/sub" sleep 60 & MLP=$!; BG+=("$MLP")
xt "34p.6 ... one deeper (AOS_AGENT_SELF under its root, e.g. a CLI in a screen left behind) -> failed" E 'is still alive \(pid [0-9]+ is alive with AOS_AGENT_SELF=' "$C" "$KM" kernel rename m4 m5
kill "$MLP"; waitfor "gone $MLP" 100
xt "34p.6 ... gone: rename m4 m5 -> 0" 0 '^$' "$C" "$KM" kernel rename m4 m5
# a kernel at the old root was cut off (kill -9) and what it started still runs (kernel rule 32)
xt "34p.7 exec --name mk defs/kernel, mk kernel exec --name sub <target> -> 0" 0 '^mk$' "$C" "$KM" kernel exec --name mk "$ME/defs/kernel"
MK=$KM/kernel/procs/mk; waitfor '[ -S "$MK/.sock" ]' 200; x "$C" "$MK" kernel exec --name sub "$TM"
c "34p.7 ... sub runs under mk" waitfor '[ "$(cat "$KMW/self-sub" 2>/dev/null)" = "$MK/kernel/procs/sub" ]' 100
PMK=$(procof "$MK"); PSUB=$(procof "$MK/kernel/procs/sub"); kill -9 $PMK
c "34p.7 kill -9 mk only: the kernel above marks it stopped, sub still runs" eval 'waitfor "lsl \"$KM\" \"mk${TAB}stopped${TAB}$ME/defs/kernel\"" 200 && [ -n "$PSUB" ] && ! gone $PSUB'
xt "34p.7 rename mk mk2 -> failed (sub is alive under mk)" E "kernel rename: something under $MK is still alive" "$C" "$KM" kernel rename mk mk2
c "34p.7 ... nothing changed" eval 'lsl "$KM" "mk${TAB}stopped${TAB}$ME/defs/kernel" && [ -d "$MK/kernel/procs/sub" ]'
kill $PSUB; waitfor "gone $PSUB" 100
xt "34p.7 sub gone: rename mk mk2 -> 0" 0 '^$' "$C" "$KM" kernel rename mk mk2
c "34p.7 ... the procs under it came along (mk2/kernel/procs/sub, its registry, its starts)" eval '[ -s "$KM/kernel/procs/mk2/kernel/procs/sub/starts" ] && grep -q "\"sub\"" "$KM/kernel/procs/mk2/kernel/registry.json"'
xt "34p.7 start mk2 -> 0" 0 '' "$C" "$KM" kernel start mk2
c "34p.7 ... sub (running when mk was cut off) starts again under mk2, on its new root" waitfor '[ "$(cat "$KMW/self-sub" 2>/dev/null)" = "$KM/kernel/procs/mk2/kernel/procs/sub" ]' 200
xt "34p.7 ... mk2 kernel ls -l: sub running" 0 "^sub${TAB}running${TAB}$TM\$" "$C" "$KM/kernel/procs/mk2" kernel ls -l

# an agent that is a kernel (alice carries kernel): its history comes along; it answers rename for what it started
xt "34p.8 exec --name mag alice -> 0" 0 '^mag$' "$C" "$KM" kernel exec --name mag "$S"
MAG=$KM/kernel/procs/mag; waitfor '[ "$("$C" "$MAG" state 2>/dev/null)" = running ]' 200
x "$C" "$MAG" agent ask "krename-hello-34p"; x "$C" "$MAG" kernel exec --name msub "$TM"
xt "34p.8 mag kernel rename msub msub2 while it runs -> failed" E 'kernel rename: msub is running' "$C" "$MAG" kernel rename msub msub2
x "$C" "$MAG" kernel kill msub
xt "34p.8 mag kernel kill msub, mag kernel rename msub msub2 -> 0" 0 '^$' "$C" "$MAG" kernel rename msub msub2
c "34p.8 ... mag kernel ls -l: msub2 stopped" lsl "$MAG" "msub2${TAB}stopped${TAB}$TM"
"$C" "$KM" kernel kill mag > /dev/null 2>&1
xt "34p.8 kill mag, rename mag mag2 -> 0" 0 '^$' "$C" "$KM" kernel rename mag mag2
xt "34p.8 start mag2 -> 0" 0 '' "$C" "$KM" kernel start mag2
waitfor '[ "$("$C" "$KM/kernel/procs/mag2" state 2>/dev/null)" = running ]' 200
xt "34p.8 ... its history is there (agent history ls -a has the message)" 0 'krename-hello-34p' "$C" "$KM/kernel/procs/mag2" agent history ls -a
xt "34p.8 ... and what it started, under it: msub2 stopped" 0 "^msub2${TAB}stopped${TAB}$TM\$" "$C" "$KM/kernel/procs/mag2" kernel ls -l

# a call in flight on a stopped proc counts as running (in-process: the window is too short to hit from outside)
c "34p.9 kernel rename while an exec/start/wake/kill/sleep on it has not answered -> refused; after it has -> 0" python3 -I - "$ME" "$KMW/K9" 2>/dev/null <<'EOF'
import io, os, sys
sys.path.insert(0, sys.argv[1]); sys.path.insert(0, os.path.join(sys.argv[1], '..', '..', 'aos'))
import kernlib
k = kernlib.Kernel(sys.argv[2]); os.makedirs(os.path.join(k.pdir, 'a'))
k.procs['a'] = {'kind': 'exec', 'target': '/bin/true', 'cwd': None, 'status': 'stopped', 'popen': None, 'done': None}
e = k.hold('a'); o = io.StringIO()
assert k.cmd(['rename', 'a', 'b'], b'', o) == 1 and 'has not answered yet' in o.getvalue() and 'a' in k.procs, o.getvalue()
k.release(e); o = io.StringIO()
assert k.cmd(['rename', 'a', 'b'], b'', o) == 0 and o.getvalue() == '' and 'b' in k.procs and os.path.isdir(os.path.join(k.pdir, 'b'))
EOF

# cut off half-way (the kernel died between the steps): finished or undone when it starts again, never both, never neither
for i in mrun mstop m5 mk2 mag2; do "$C" "$KM" kernel rm --kill "$i" > /dev/null 2>&1; done
x "$C" "$KM" kernel exec --name mh1 "$TM"; x "$C" "$KM" kernel exec --name mh2 "$TM"; x "$C" "$KM" kernel exec --name mh3 "$TM"
kill "$KMP"; waitfor "gone $KMP" 300      # all three sleeping
mv "$KM/kernel/procs/mh1" "$KM/kernel/procs/mh1b"; printf '{"from": "mh1", "to": "mh1b"}' > "$KM/kernel/rename.json"
km
c "34p.10 a journal mh1 -> mh1b and the root already moved: finished (mh1b woken on its root, no mh1)" eval 'selfis mh1b && lsl "$KM" "mh1b${TAB}running${TAB}$TM" && ! kmls | grep -q "^mh1${TAB}" && [ ! -e "$KM/kernel/procs/mh1" ]'
c "34p.10 ... the journal is gone; the log says it was finished" eval '[ ! -e "$KM/kernel/rename.json" ] && grep -q "rename mh1 mh1b was cut off after its root was moved: finished" "$KM/log"'
kill "$KMP"; waitfor "gone $KMP" 300
printf '{"from": "mh2", "to": "mh2b"}' > "$KM/kernel/rename.json"
km
c "34p.10 a journal mh2 -> mh2b, the root not moved: undone (mh2 woken, no mh2b)" eval 'selfis mh2 && lsl "$KM" "mh2${TAB}running${TAB}$TM" && ! kmls | grep -q "^mh2b" && [ ! -e "$KM/kernel/procs/mh2b" ]'
c "34p.10 ... the journal is gone; the log says it was undone" eval '[ ! -e "$KM/kernel/rename.json" ] && grep -q "rename mh2 mh2b was cut off before its root was moved: undone" "$KM/log"'
"$C" "$KM" kernel kill mh3 > /dev/null 2>&1; "$C" "$KM" kernel rename mh3 mh3b > /dev/null 2>&1
kill "$KMP"; waitfor "gone $KMP" 300
printf '{"from": "mh3", "to": "mh3b"}' > "$KM/kernel/rename.json"      # left after the registry was written: nothing to do
km
c "34p.10 a journal left after a rename that was done (the registry says mh3b): just taken away" eval 'lsl "$KM" "mh3b${TAB}stopped${TAB}$TM" && [ ! -e "$KM/kernel/rename.json" ] && [ -d "$KM/kernel/procs/mh3b" ]'
for i in mh1b mh2 mh3b; do "$C" "$KM" kernel rm --kill "$i" > /dev/null 2>&1; done
kill "$KMP"; waitfor "gone $KMP" 300
c "34p.11 (the end of section 34p: nothing of KM left running)" waitfor '[ -z "$(procof "$KM(/.*)?")" ]' 200
