#!/usr/bin/env bash
# p-proc-setenv.sh checks `kernel setenv <id>`: it changes what a stopped or sleeping proc keeps, all or nothing; same id and instance.
# One root at <work>/r; the probe writes what it was started with to P/seen, then waits. The shut-in part needs bwrap.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init proc-setenv "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
rm -rf "$W"; mkdir -p "$W/cwd" "$W/ad"
R=$W/r; P=$R/kernel/procs/p; S=$R/kernel/procs/s
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
eq() { if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  want %s\n  got  %s\n' "$2" "$3" | sed 's/^/  | /'; fi; }
die() { fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$2" | sed 's/^/  | /'; finish; exit 1; }
upto() { local end=$((SECONDS+$1)); shift; while ! "$@" >/dev/null 2>&1; do [ "$SECONDS" -lt "$end" ] || return 1; sleep 0.1; done; }
k() { timeout 30 aos req "$R" kernel "$@"; }
call() { OUT=$(k "$@" 2>&1); RC=$?; }
line() { k ls -j | grep -F "\"id\": \"$1\","; }
row() {   # row ID KEY: a value of the proc's row in ls -j ("-": no such key)
  k ls -j | python3 -I -c 'import json, sys
for l in sys.stdin:
    d = json.loads(l)
    if d["id"] == sys.argv[1]:
        v = d.get(sys.argv[2], "-"); print(v if isinstance(v, str) else json.dumps(v))' "$1" "$2"; }
sv() { sed -n "s/^$2=//p" "$R/kernel/procs/$1/seen" 2>/dev/null; }      # sv ID NAME: what the probe saw
sargs() { grep -E '^arg(c=|=)' "$R/kernel/procs/$1/seen" 2>/dev/null | paste -sd' ' -; }
go() { rm -f "$R/kernel/procs/$1/seen"; call start "$1"; upto 10 test -f "$R/kernel/procs/$1/seen"; }
stop() { call kill "$1"; }
setok() { local name=$1; shift; call setenv "$@"; eq "$name" "0 " "$RC $OUT"; }
refused() {   # refused NAME ID RC TEXT WORDS...: `kernel WORDS` exits RC, says TEXT, and the row of ID stays as it was
  local name=$1 id=$2 rc=$3 text=$4 b; shift 4; b=$(line "$id"); call "$@"
  eq "$name" "$rc said same" "$RC $(printf '%s' "$OUT" | grep -qF -- "$text" && echo said || echo "[$OUT]") $([ -n "$b" ] && [ "$(line "$id")" = "$b" ] && echo same || echo changed)"
}
mkprobe() {   # mkprobe DIR TAG
  mkdir -p "$1"
  cat >"$1/.exec" <<SH
#!/bin/bash
P=\$AOS_PROC_SELF
tag=$2
[ -e "\$P/wrote" ] || echo "by \$tag \$\$" >"\$P/wrote"
mkdir -p "\$P/sub"; printf '#!/bin/sh\necho inner-ran\n' >"\$P/sub/.exec"; chmod +x "\$P/sub/.exec"
names=\$(compgen -e | grep '^PV_' | sort)
{ echo "who=\$tag"; echo "cwd=\$(pwd -P)"; echo "names=\$(echo \$names | tr ' ' ,)"
  for n in \$names; do echo "\$n=<\${!n}>"; done
  echo "argc=\$#"; for a in "\$@"; do echo "arg=[\$a]"; done
} >"\$P/seen.tmp" && mv "\$P/seen.tmp" "\$P/seen"
echo "probe-line \$tag"
trap 'exit 0' TERM
while :; do sleep 0.1; done
SH
  chmod +x "$1/.exec"
}
mkprobe "$W/probe" one; mkprobe "$W/probe2" two

out=$(aos-boot "$R" 2>&1) || die boot "$out"
call exec --name p --env PV_A=a1 --env PV_B=b1 "$W/probe"; [ "$RC" = 0 ] || die exec "$OUT"
upto 10 test -f "$P/seen" || die probe-up "$(k ls -l)"
wrote=$(cat "$P/wrote")

refused running-refused p 1 'p is running: stop it first' setenv p --env PV_A=x
stop p; since=$(row p since)

# --env
call setenv p --env PV_A=a2; eq set-env-one "0  $since" "$RC $OUT $(row p since)"
go p; eq set-env-seen '<a2> <b1>' "$(sv p PV_A) $(sv p PV_B)"
stop p; setok set-env-clear p --env ''
eq set-env-clear-row - "$(row p env)"
go p; eq set-env-clear-seen 'one []' "$(sv p who) [$(sv p names)]"
stop p; setok set-env-again p --env PV_A=a3 --env PV_B=b3
setok set-env-afresh p --env '' --env PV_C=c3
go p; eq set-env-afresh-seen PV_C "$(sv p names)"
eq same-id-and-file "$wrote" "$(cat "$P/wrote" 2>/dev/null)"

# a sleeping one too
call sleep p; setok set-sleeping p --env PV_D=d
eq set-sleeping-stays sleeping "$(row p status)"
go p; eq set-sleeping-seen PV_C,PV_D "$(sv p names)"
stop p

# --log
setok set-log p --log a.log
go p; upto 5 grep -q '^probe-line' "$P/a.log"; eq set-log-written 'a.log 1' "$(row p log) $(grep -c '^probe-line' "$P/a.log" 2>/dev/null)"
stop p; setok set-log-off p --log ''
go p; sleep 0.3; eq set-log-off-nothing-more '- one 1' "$(row p log) $(sv p who) $(grep -c '^probe-line' "$P/a.log" 2>/dev/null)"
stop p

# --cwd
setok set-cwd p --cwd "$W/cwd"
go p; eq set-cwd-seen "$W/cwd" "$(sv p cwd)"
stop p; setok set-cwd-off p --cwd ''
go p; eq set-cwd-off-seen "- $P" "$(row p cwd) $(sv p cwd)"
stop p

# -- <target> args: replaces the target and all its arguments; without it both stay
setok set-target p -- "$W/probe2" x 'y z'
eq set-target-row "$W/probe2 [\"x\", \"y z\"]" "$(row p target) $(row p args)"
go p; eq set-target-seen 'two argc=2 arg=[x] arg=[y z]' "$(sv p who) $(sargs p)"
stop p; setok set-env-keeps-args p --env PV_E=e
go p; eq set-not-given-stays 'two argc=2 arg=[x] arg=[y z]' "$(sv p who) $(sargs p)"
stop p; setok set-target-no-args p -- "$W/probe2"
go p; eq set-args-gone '- argc=0' "$(row p args) $(sargs p)"
stop p
eq id-file-after-all "$wrote" "$(cat "$P/wrote" 2>/dev/null)"

# a "~" value: taken, one warning line
call setenv p --env 'PV_H=~/x'
eq set-tilde-warns '0 1 1' "$RC $(printf '%s\n' "$OUT" | wc -l) $(printf '%s\n' "$OUT" | grep -c '^warning: kernel setenv --env PV_H: ')"

# secrets
sec=s3cr3t-v4lue-$$
call setenv p --env PV_S="$sec"; eq set-secret-silent "0 " "$RC $OUT"
eq set-secret-name-listed 1 "$(row p env | grep -c '"PV_S"')"
eq set-secret-not-listed 0 "$( { k ls -j; k ls -l; } | grep -c -- "$sec")"
call setenv p --env PV_S="$sec" --ns "$W/none.json"
eq set-secret-not-in-refusal '1 0' "$RC $(printf '%s\n' "$OUT" | grep -c -- "$sec")"

# refused (PV_NEW would show in the row)
refused unknown-id p 1 'no proc "nosuch"' setenv nosuch --env PV_NEW=1
(cd "$W/ad" && python3 -I -c 'import socket; socket.socket(socket.AF_UNIX).bind(".sock")')
call add "$W/ad"; ad=$(printf '%s\n' "$OUT" | tail -n 1)
refused added-refused "$ad" 1 'was added' setenv "$ad" --env PV_NEW=1
call rm "$ad"
refused nothing-given p 2 'nothing to set' setenv p
refused bad-boot p 2 '--boot-behavior bad' setenv p --env PV_NEW=1 --boot-behavior bad
refused missing-list p 1 'is not a regular file' setenv p --env PV_NEW=1 --ns "$W/none.json"
refused bad-target p 1 'cannot be run' setenv p --env PV_NEW=1 -- "$W/nothing"

# the settings survive a kernel stop and boot
setok set-all p --env '' --env PV_K=kept --log k.log --cwd "$W/cwd" -- "$W/probe2" q
before=$(line p)
out=$(aos-shutdown "$R" 2>&1) || die down "$out"
out=$(aos-boot "$R" 2>&1) || die boot-again "$out"
eq row-kept-over-boot "$before" "$(line p)"
go p
eq settings-after-boot "two <kept> $W/cwd argc=1 arg=[q] 1" "$(sv p who) $(sv p PV_K) $(sv p cwd) $(sargs p) $(grep -c '^probe-line' "$P/k.log" 2>/dev/null)"
stop p

# shut in: only a successful start without a box ends the record
if ! command -v bwrap >/dev/null; then
  echo "NOTE proc-setenv: no bwrap, the shut-in part is skipped"
else
  echo '{"fs":{"rest":"hidden","ro":["sys"]}}' >"$W/ns.json"
  inner() { IOUT=$(timeout 20 aos exec "$S/sub" 2>&1); IRC=$?; }
  call exec --name s --ns "$W/ns.json" "$W/probe"; [ "$RC" = 0 ] || die shut-exec "$OUT"
  upto 10 test -f "$S/seen" || die shut-up "$(k ls -j)"
  inner; eq shut-refused-outside 126 "$IRC"
  stop s
  call setenv s --ns ''
  eq shut-set-note '0 1 1' "$RC $(printf '%s\n' "$OUT" | wc -l) $(printf '%s\n' "$OUT" | grep -c '^note: s last ran shut in\. Nothing shuts it in from its next start')"
  inner; eq shut-still-refused-after-set '126 record' "$IRC $([ -f "$S/ns/list.json" ] && echo record || echo none)"
  setok shut-set-log-no-note s --log blocked
  mkdir "$S/blocked"
  call start s
  eq shut-start-fails 'failed stopped' "$([ "$RC" != 0 ] && printf '%s' "$OUT" | grep -q 'cannot start' && echo failed || echo "$RC [$OUT]") $(row s status)"
  inner; eq shut-failed-start-keeps-record '126 record' "$IRC $([ -f "$S/ns/list.json" ] && echo record || echo none)"
  rmdir "$S/blocked"; setok shut-set-log-off s --log ''
  go s; eq shut-start-unboxed '0 one' "$RC $(sv s who)"
  inner; eq shut-record-gone-runs-outside '0 inner-ran none' "$IRC $IOUT $([ -f "$S/ns/list.json" ] && echo record || echo none)"
  stop s
fi
finish
