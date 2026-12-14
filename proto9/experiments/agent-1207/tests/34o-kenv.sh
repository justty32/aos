# tests/34o-kenv.sh: run.sh section 34o (12-14, line kernel-env-mv-1214; kernel rule 36): kernel exec --env NAME=VALUE -- the target gets it (over the kernel's own, several, the same name twice = the last, empty, with "="; with --cwd and --name in any order), and so do start, wake and a kernel started again; names and values not taken (and the five names the kernel sets) fail and start nothing; a value is never in a log, a failure text or ls; the registry is 0600 from the start; AOS_MTPP given goes to the target only; a kernel under a kernel and an agent that is a kernel pass it on. Its own kernel KE (started with KE_OWN=kernel). Sourced by run.sh in order. Not a script of its own.
echo; echo "# 34o. kernel exec --env: env the proc keeps (kernel rule 36)"
KE=$W/ke; KEK=$KE/K; mkdir -p "$KE/cwd" "$KE/te" "$KE/tm/x"
# a bare proc: writes its env (one file per id, new at each start) and its cwd, then sleeps
printf '#!/bin/sh\nenv > "%s/env-${AOS_PROC_SELF##*/}"\npwd > "%s/cwd-${AOS_PROC_SELF##*/}"\nexec sleep 120\n' "$KE" "$KE" > "$KE/te/.exec"
cp "$KE/te/.exec" "$KE/tm/.exec"; printf '#!/bin/sh\necho via-mtpp > "%s/viax"\nexec sleep 120\n' "$KE" > "$KE/tm/x/.exec"
chmod +x "$KE/te/.exec" "$KE/tm/.exec" "$KE/tm/x/.exec"; TE=$KE/te
mkdir -p "$KEK/kernel"; printf '{}' > "$KEK/kernel/registry.json.tmp"; chmod 644 "$KEK/kernel/registry.json.tmp"   # one left behind, 0644
ke() { KE_OWN=kernel "$ME/kernel" "$KEK" > "$KE/kernel.log" 2>&1 & KEP=$!; BG+=("$KEP"); waitfor '[ -S "$KEK/.sock" ]' 200; }
ke
# kev ID LINE: the env of ID (as last started) has the line LINE; kenv0 ID NAME: it has no NAME
kev() { KV_I=$1; KV_L=$2; waitfor 'grep -qxF -- "$KV_L" "$KE/env-$KV_I" 2>/dev/null' 100; }      # (waitfor's eval has its own $1, $2)
kenv0() { [ -f "$KE/env-$1" ] && ! grep -q "^$2=" "$KE/env-$1"; }
SEC='s3cr3t-v4lue-34o'     # a value that must never be in a log, a failure text or ls

xt "34o.1 exec --env KE_A=1 --env KE_B=x=y --env KE_C= --name ke1 <target> -> 0" 0 '^ke1$' "$C" "$KEK" kernel exec --env KE_A=1 --env KE_B=x=y --env KE_C= --name ke1 "$TE"
c "34o.1 ... the target got KE_A=1, KE_B=x=y (all after the first =), KE_C= (empty)" eval 'kev ke1 KE_A=1 && kev ke1 KE_B=x=y && kev ke1 KE_C='
c "34o.1 ... and the kernel's own env as before (KE_OWN=kernel), AOS_PROC_SELF its root" eval 'kev ke1 KE_OWN=kernel && kev ke1 "AOS_PROC_SELF=$KEK/kernel/procs/ke1" && kev ke1 "AOS_KERNEL=$KEK"'
xt "34o.1 --env KE_OWN=given (a name the kernel has) -> the given one" 0 '^ke2$' "$C" "$KEK" kernel exec --env KE_OWN=given --name ke2 "$TE"
c "34o.1 ... KE_OWN=given in it" kev ke2 KE_OWN=given
xt "34o.1 the same name twice (--env KE_D=1 --env KE_D=2) -> the last one" 0 '^ke3$' "$C" "$KEK" kernel exec --env KE_D=1 --name ke3 --env KE_D=2 "$TE"
c "34o.1 ... KE_D=2, no KE_D=1" eval 'kev ke3 KE_D=2 && ! grep -qx KE_D=1 "$KE/env-ke3"'
xt "34o.2 --env, --cwd, --name in that order -> 0" 0 '^ke4$' "$C" "$KEK" kernel exec --env "KE_S=$SEC" --cwd "$KE/cwd" --name ke4 "$TE"
xt "34o.2 --name, --env, --cwd -> 0" 0 '^ke5$' "$C" "$KEK" kernel exec --name ke5 --env KE_E=5 --cwd "$KE/cwd" "$TE"
c "34o.2 ... both in the --cwd folder with their env" eval 'kev ke4 "KE_S=$SEC" && kev ke5 KE_E=5 && [ "$(cat "$KE/cwd-ke4")" = "$KE/cwd" ] && [ "$(cat "$KE/cwd-ke5")" = "$KE/cwd" ]'
xt "34o.2 no --env -> as before (the kernel's env only)" 0 '^te$' "$C" "$KEK" kernel exec "$TE"
c "34o.2 ... no KE_A, KE_OWN=kernel" eval 'kev te KE_OWN=kernel && kenv0 te KE_A'

# not taken: each fails, says why, never shows the value, starts nothing
N0=$("$C" "$KEK" kernel ls 2>/dev/null); R0=$(ls -A "$KEK/kernel/procs")
for bad in "1KE=$SEC" "=$SEC" "KE-X=$SEC" "KEé=$SEC" "KE X=$SEC" "$SEC"; do
  x "$C" "$KEK" kernel exec --name kebad "--env=$bad" "$TE"
  t "34o.3 --env '${bad%%$SEC*}...' -> failed (not a name, or no =)" E 'kernel exec --env: .*(is not a name this kernel takes|has no "=")'
  c "34o.3 ... the value is not in the failure text" eval '! printf "%s" "$OUT" | grep -qF -- "$SEC"'
done
x "$C" "$KEK" kernel exec --name kebad --env "KE_NL=a${SEC}
b" "$TE"
t "34o.3 --env KE_NL=<a value with a line break> -> failed" E 'the value of KE_NL has a line break'
c "34o.3 ... the value is not in the failure text" eval '! printf "%s" "$OUT" | grep -qF -- "$SEC"'
for n in AOS_PROC_SELF AOS_KERNEL AOS_MT_BUSY AOS_OBJ AOS_OP; do
  xt "34o.3 --env $n=... -> failed (the kernel sets it, or never passes it on)" E "kernel exec --env: $n cannot be given" "$C" "$KEK" kernel exec --name kebad --env "$n=$SEC" "$TE"
  c "34o.3 ... the value is not in the failure text" eval '! printf "%s" "$OUT" | grep -qF -- "$SEC"'
done
xt "34o.3 --env with no value -> usage error" E 'expected one argument' "$C" "$KEK" kernel exec "$TE" --env
c "34o.3 ... none of them started anything: ls and K/kernel/procs as before" eval '[ "$("$C" "$KEK" kernel ls 2>/dev/null)" = "$N0" ] && [ "$(ls -A "$KEK/kernel/procs")" = "$R0" ] && [ ! -e "$KE/env-kebad" ]'
xt "34o.3 the usage line names --env" E '\[--env NAME=VALUE\]' "$C" "$KEK" kernel frob

# AOS_MTPP given goes into the target's env only: the kernel finds the exec metatable with its own (none: S/.exec)
xt "34o.4 --env AOS_MTPP=x/ on a target that has .exec and x/.exec -> 0" 0 '^tm$' "$C" "$KEK" kernel exec --env AOS_MTPP=x/ "$KE/tm"
c "34o.4 ... the kernel ran S/.exec (not x/.exec), and the target has AOS_MTPP=x/" eval 'kev tm AOS_MTPP=x/ && [ ! -e "$KE/viax" ]'

# a value is never written by the kernel: its log, the proc's log, ls; the registry is 0600 (made so, not chmod'ed)
c "34o.5 registry.json is 0600 (a 0644 registry.json.tmp was left there before the kernel started)" eval '[ "$(stat -c %a "$KEK/kernel/registry.json")" = 600 ] && [ ! -e "$KEK/kernel/registry.json.tmp" ]'
c "34o.5 ... it keeps the env of each (by name and value)" python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["ke1"]["env"]=={"KE_A":"1","KE_B":"x=y","KE_C":""} and d["ke4"]["env"]=={"KE_S":sys.argv[2]} and "env" not in d["te"]' "$KEK/kernel/registry.json" "$SEC"
xt "34o.5 ls -l as before (three columns, no env)" 0 "^ke4${TAB}running${TAB}$TE\$" "$C" "$KEK" kernel ls -l
c "34o.5 ... no value anywhere in ls -l" eval '! printf "%s" "$OUT" | grep -qF -- "$SEC" && ! printf "%s" "$OUT" | grep -q KE_'
mkdir -p "$KE/quick"; printf '#!/bin/sh\necho quick-ends\nexit 3\n' > "$KE/quick/.exec"; chmod +x "$KE/quick/.exec"
xt "34o.5 an --env proc that ends at once -> failed (kernel rule 27), its log tail shown" E 'ended at once \(exit 3\)' "$C" "$KEK" kernel exec --env "KE_S=$SEC" "$KE/quick"
c "34o.5 ... the value is not in that failure text" eval '! printf "%s" "$OUT" | grep -qF -- "$SEC"'

# kept: start, wake, a kernel started again
"$C" "$KEK" kernel kill ke4 > /dev/null 2>&1; rm -f "$KE/env-ke4"
xt "34o.6 kill ke4, start ke4 -> 0" 0 '' "$C" "$KEK" kernel start ke4
c "34o.6 ... the same env again (KE_S), the same --cwd" eval 'kev ke4 "KE_S=$SEC" && [ "$(cat "$KE/cwd-ke4")" = "$KE/cwd" ]'
"$C" "$KEK" kernel sleep ke1 > /dev/null 2>&1; rm -f "$KE/env-ke1"
xt "34o.6 sleep ke1, wake ke1 -> 0" 0 '' "$C" "$KEK" kernel wake ke1
c "34o.6 ... KE_A=1, KE_B=x=y, KE_C= again" eval 'kev ke1 KE_A=1 && kev ke1 KE_B=x=y && kev ke1 KE_C='
rm -f "$KE/env-ke1" "$KE/env-ke3" "$KE/env-te"
kill "$KEP"; waitfor "gone $KEP" 300; ke
c "34o.6 the kernel stopped and started again: ke1, ke3 woken with their env; te without" eval 'kev ke1 KE_A=1 && kev ke3 KE_D=2 && kev te KE_OWN=kernel && kenv0 te KE_A'
c "34o.6 ... no value in the kernel's log, nor in any proc's log" eval '! grep -rqF -- "$SEC" "$KEK/log" "$KEK"/kernel/procs/*/log'

# a kernel under a kernel: what it starts gets the same env from its env, level by level
xt "34o.7 exec --env KE_DOWN=deep --name kk defs/kernel -> 0" 0 '^kk$' "$C" "$KEK" kernel exec --env KE_DOWN=deep --name kk "$ME/defs/kernel"
KK2=$KEK/kernel/procs/kk; waitfor '[ -S "$KK2/.sock" ]' 200
xt "34o.7 kk kernel exec --name ked <target> (no --env) -> 0" 0 '^ked$' "$C" "$KK2" kernel exec --name ked "$TE"
c "34o.7 ... it got KE_DOWN=deep from kk (and AOS_KERNEL=kk)" eval 'kev ked KE_DOWN=deep && kev ked "AOS_KERNEL=$KK2"'
xt "34o.7 kk kernel exec --name kk3 defs/kernel, kk3 kernel exec --name ked3 <target> -> 0" 0 '^kk3$' "$C" "$KK2" kernel exec --name kk3 "$ME/defs/kernel"
waitfor '[ -S "$KK2/kernel/procs/kk3/.sock" ]' 200; x "$C" "$KK2/kernel/procs/kk3" kernel exec --env KE_MORE=3 --name ked3 "$TE"
c "34o.7 ... three levels down: KE_DOWN=deep and its own KE_MORE=3" eval 'kev ked3 KE_DOWN=deep && kev ked3 KE_MORE=3'
rm -f "$KE/env-ked" "$KE/env-ked3"; "$C" "$KEK" kernel sleep kk > /dev/null 2>&1
xt "34o.7 sleep kk, wake kk -> 0" 0 '' "$C" "$KEK" kernel wake kk
c "34o.7 ... the tree under it woke with KE_DOWN=deep again" eval 'kev ked KE_DOWN=deep && kev ked3 KE_DOWN=deep && kev ked3 KE_MORE=3'

# an agent that is a kernel (as-kernel: alice carries kernel) passes it on the same way
xt "34o.8 exec --env KE_AG=agent --name kea alice -> 0" 0 '^kea$' "$C" "$KEK" kernel exec --env KE_AG=agent --name kea "$S"
KEA=$KEK/kernel/procs/kea; waitfor '[ "$("$C" "$KEA" state 2>/dev/null)" = running ]' 200
xt "34o.8 kea kernel exec --env KE_SUB=sub --name kes <target> -> 0" 0 '^kes$' "$C" "$KEA" kernel exec --env KE_SUB=sub --name kes "$TE"
c "34o.8 ... it got KE_AG=agent (from the agent's env) and KE_SUB=sub" eval 'kev kes KE_AG=agent && kev kes KE_SUB=sub && kev kes "AOS_KERNEL=$KEA"'
c "34o.8 ... the agent's registry is 0600 too and keeps KE_SUB" eval '[ "$(stat -c %a "$KEA/kernel/registry.json")" = 600 ] && grep -q KE_SUB "$KEA/kernel/registry.json"'
rm -f "$KE/env-kes"; "$C" "$KEA" kernel kill kes > /dev/null 2>&1
xt "34o.8 kea kernel start kes -> 0, KE_SUB again" 0 '' "$C" "$KEA" kernel start kes
c "34o.8 ... KE_SUB=sub, KE_AG=agent" eval 'kev kes KE_SUB=sub && kev kes KE_AG=agent'

kill "$KEP"; waitfor "gone $KEP" 300
c "34o.9 (the end of section 34o: nothing of KE left running)" waitfor '[ -z "$(procof "$KEK(/.*)?")" ]' 200
