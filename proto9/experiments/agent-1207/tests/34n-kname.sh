# tests/34n-kname.sh: run.sh section 34n (12-14, line wsl-kname-1214; kernel rule 35): kernel exec --name <name> -- the proc id is the name given (ls, its root K/kernel/procs/<name>, AOS_PROC_SELF), with --cwd in either order; a name that is not taken (empty, starting with - or ., /, a blank, non-ASCII, over 64) or one already there (running, stopped, added, a folder left in procs) fails and starts nothing (no root, not in ls, no number added); without --name the id is as before (basename, -2 on a clash). Sourced by run.sh in order. Not a script of its own.
echo; echo "# 34n. kernel exec --name: the proc id given by the caller (kernel rule 35)"
KN=$W/kn; mkdir -p "$KN/cwd"
for n in knt knbare; do mkdir -p "$KN/$n"; printf '#!/bin/sh\n# a bare proc: notes its root and cwd, then sleeps\necho "$AOS_PROC_SELF $PWD" > "%s/out-${AOS_PROC_SELF##*/}"\nexec sleep 120\n' "$KN" > "$KN/$n/.exec"; chmod +x "$KN/$n/.exec"; done
TG=$KN/knt
knls() { "$C" "$K" kernel ls 2>/dev/null; }
inls() { knls | grep -qxF -- "$1"; }                # the id is a line of kernel ls
none() { ! inls "$1" && [ ! -e "$K/kernel/procs/$1" ] && [ ! -L "$K/kernel/procs/$1" ]; }   # nothing left under this id

xt "34n.1 exec --name kn-one <target> -> 0, the last line is kn-one" 0 '^kn-one$' "$C" "$K" kernel exec --name kn-one "$TG"
c "34n.1 ... kernel ls has kn-one (and ls -l: running, the target)" lsl "$K" "kn-one${TAB}running${TAB}$TG"
c "34n.1 ... its root is K/kernel/procs/kn-one, a folder; AOS_PROC_SELF and the cwd are that root" waitfor '[ -d "$K/kernel/procs/kn-one" ] && [ "$(cat "$KN/out-kn-one" 2>/dev/null)" = "$K/kernel/procs/kn-one $K/kernel/procs/kn-one" ]'
c "34n.1 ... no knt (the basename) was made beside it" none knt
xt "34n.2 --name then --cwd -> 0" 0 '^kn.two$' "$C" "$K" kernel exec --name kn.two --cwd "$KN/cwd" "$TG"
xt "34n.2 --cwd then --name -> 0" 0 '^Kn_3$' "$C" "$K" kernel exec --cwd "$KN/cwd" --name Kn_3 "$TG"
c "34n.2 ... both run in the --cwd folder, each on its own root" waitfor '[ "$(cat "$KN/out-kn.two" "$KN/out-Kn_3" 2>/dev/null)" = "$K/kernel/procs/kn.two $KN/cwd
$K/kernel/procs/Kn_3 $KN/cwd" ]'
L64=$(printf 'k%.0s' $(seq 64)); L65=${L64}k
xt "34n.3 a name of 64 characters is taken" 0 "^$L64\$" "$C" "$K" kernel exec --name "$L64" "$TG"
"$C" "$K" kernel rm --kill "$L64" > /dev/null 2>&1

# names that are not taken: each fails (not 0, one English line), nothing started
N0=$(knls); R0=$(ls -A "$K/kernel/procs")
for bad in '' '.' '..' '.kn' 'kn/x' '../kn' 'kn x' 'kné' 'kn:x' "kn$TAB" "$L65"; do
  x "$C" "$K" kernel exec "--name=$bad" "$TG"
  t "34n.4 --name '$(printf '%s' "$bad" | tr '\t' '>')' -> failed, says the name is not taken" E 'kernel exec --name: .* is not a name this kernel takes'
done
xt "34n.4 --name=-kn (starts with -) -> failed" E 'is not a name this kernel takes' "$C" "$K" kernel exec --name=-kn "$TG"
xt "34n.4 --name -kn (taken by argparse for a flag) -> failed too (a usage error)" E 'expected one argument' "$C" "$K" kernel exec --name -kn "$TG"
c "34n.4 ... none of them left anything: kernel ls and K/kernel/procs as before, no proc started" [ "$(knls)" = "$N0" ] && [ "$(ls -A "$K/kernel/procs")" = "$R0" ] && [ -z "$(ls "$KN" | grep -vxF -e cwd -e knt -e knbare -e out-kn-one -e out-kn.two -e out-Kn_3 -e "out-$L64")" ]
c "34n.4 ... and no stray root with a '/' or '..' in it (K/kernel/kn, K/kernel/procs/kn/x)" [ ! -e "$K/kernel/kn" ] && [ ! -e "$K/kernel/procs/kn" ]

# a name already there: fails, no number added, the one there untouched
P1=$(procof "$K/kernel/procs/kn-one")
xt "34n.5 --name kn-one again (running) -> failed, says it is there already" E 'kernel exec --name: there is a proc "kn-one" already' "$C" "$K" kernel exec --name kn-one "$TG"
c "34n.5 ... no kn-one-2, kn-one still running with the same pid" none kn-one-2 && lsl "$K" "kn-one${TAB}running${TAB}$TG" && [ -n "$P1" ] && [ "$(procof "$K/kernel/procs/kn-one")" = "$P1" ]
"$C" "$K" kernel kill kn.two > /dev/null 2>&1; waitfor 'lsl "$K" "kn.two${TAB}stopped${TAB}$TG"'
xt "34n.5 --name kn.two (stopped) -> failed" E 'there is a proc "kn.two" already' "$C" "$K" kernel exec --name kn.two "$TG"
c "34n.5 ... kn.two still there, stopped, not started again" lsl "$K" "kn.two${TAB}stopped${TAB}$TG" && [ -z "$(procof "$K/kernel/procs/kn\.two")" ]
x "$C" "$K" kernel add "$W/both"; AID=$(printf '%s\n' "$OUT" | tail -1)
xt "34n.5 --name <an added proc's id> ($AID) -> failed" E "there is a proc \"$AID\" already" "$C" "$K" kernel exec --name "$AID" "$TG"
c "34n.5 ... the added one is still a link to its body" [ "$(readlink "$K/kernel/procs/$AID")" = "$W/both" ]
"$C" "$K" kernel rm "$AID" > /dev/null 2>&1
mkdir "$K/kernel/procs/knleft"
xt "34n.5 --name knleft (a folder left in K/kernel/procs, not a proc) -> failed" E 'knleft is there already' "$C" "$K" kernel exec --name knleft "$TG"
c "34n.5 ... the folder untouched (empty), not in ls" [ -d "$K/kernel/procs/knleft" ] && [ -z "$(ls -A "$K/kernel/procs/knleft")" ] && ! inls knleft
rmdir "$K/kernel/procs/knleft"
xt "34n.6 a good name with a relative target -> failed (kernel rule 9), nothing left" E 'relative path' "$C" "$K" kernel exec --name knrel kn/knt
c "34n.6 ... no knrel" none knrel

# without --name: as before
xt "34n.7 exec <target> with no --name -> the basename" 0 '^knbare$' "$C" "$K" kernel exec "$KN/knbare"
xt "34n.7 ... again -> knbare-2 (a number added, as before)" 0 '^knbare-2$' "$C" "$K" kernel exec "$KN/knbare"
xt "34n.7 ... --name knbare-3 is taken as given" 0 '^knbare-3$' "$C" "$K" kernel exec --name knbare-3 "$KN/knbare"
xt "34n.8 kernel exec with --name but no value -> usage error" E 'expected one argument' "$C" "$K" kernel exec "$TG" --name
xt "34n.8 the usage line names --name" E '\[--name <id>\]' "$C" "$K" kernel frob

for i in kn-one kn.two Kn_3 knbare knbare-2 knbare-3; do "$C" "$K" kernel rm --kill "$i" > /dev/null 2>&1; done
c "34n.9 rm --kill: all of them gone (ls, roots, processes)" none kn-one && none kn.two && none Kn_3 && none knbare-3 && [ -z "$(procof "$K/kernel/procs/(kn|Kn).*")" ]
