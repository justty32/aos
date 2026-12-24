#!/usr/bin/env bash
# p-proc-args.sh checks `kernel exec -- <target> <argument>...` (kept with the proc, under a box and a mem cap too), "~" and line-break --env values, an absolute AOS_MTPP part.
# One root at <work>/r; the probe target writes its arguments, one a line in brackets, to P/seen, then waits and ends on TERM.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init proc-args "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
rm -rf "$W"; mkdir -p "$W/probe" "$W/mt" "$W/other"
R=$W/r; PD=$R/kernel/procs
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
eq() { if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  want %s\n  got  %s\n' "$2" "$3" | sed 's/^/  | /'; fi; }
die() { fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$2" | sed 's/^/  | /'; finish; exit 1; }
upto() { local end=$((SECONDS+$1)); shift; while ! "$@" >/dev/null 2>&1; do [ "$SECONDS" -lt "$end" ] || return 1; sleep 0.1; done; }
k() { timeout 30 aos req "$R" kernel "$@"; }
call() { OUT=$(k "$@" 2>&1); RC=$?; }
row() {   # row ID KEY: a value of the proc's row in ls -j ("-": no such key)
  k ls -j | python3 -I -c 'import json, sys
for l in sys.stdin:
    d = json.loads(l)
    if d["id"] == sys.argv[1]:
        v = d.get(sys.argv[2], "-"); print(v if isinstance(v, str) else json.dumps(v))' "$1" "$2"; }
sargs() { grep -E '^arg(c=|=)' "$PD/$1/seen" 2>/dev/null | paste -sd' ' -; }
up() { upto 10 test -f "$PD/$1/seen"; }
go() { rm -f "$PD/$1/seen"; call start "$1"; up "$1"; }

cat >"$W/probe/.exec" <<'SH'
#!/bin/bash
P=$AOS_PROC_SELF
{ echo "argc=$#"; for a in "$@"; do echo "arg=[$a]"; done
  [ -z "${PV_T+x}" ] || echo "PV_T=<$PV_T>"
  [ -z "${PV_N+x}" ] || echo "PV_N=<$PV_N>"
} >"$P/seen.tmp" && mv "$P/seen.tmp" "$P/seen"
trap 'exit 0' TERM
while :; do sleep 0.1; done
SH
chmod +x "$W/probe/.exec"
WANT='argc=6 arg=[a] arg=[b c] arg=[] arg=[--x] arg=[--] arg=[d]'
LSARGS='["a", "b c", "", "--x", "--", "d"]'

out=$(aos-boot "$R" 2>&1) || die boot "$out"
call exec --name a -- "$W/probe" a 'b c' '' --x -- d
eq exec-args '0 a' "$RC $OUT"
up a; eq args-seen "$WANT" "$(sargs a)"
eq args-in-ls "$LSARGS" "$(row a args)"
call kill a; go a; eq args-after-start "$WANT" "$(sargs a)"
out=$(aos-shutdown "$R" 2>&1) || die down "$out"
rm -f "$PD/a/seen"
out=$(aos-boot "$R" 2>&1) || die boot-again "$out"
upto 20 test -f "$PD/a/seen"; eq args-after-boot "$WANT" "$(sargs a)"

# refused forms start nothing
ids=$(k ls)
call exec "$W/probe" -- a; eq target-before-dashes '2 1' "$RC $(printf '%s\n' "$OUT" | grep -c 'the target goes after')"
call exec --; eq nothing-after-dashes '2 1' "$RC $(printf '%s\n' "$OUT" | grep -c 'no target after "--"')"
eq refused-started-nothing "$ids" "$(k ls)"

# --like copies the arguments
call exec --stopped --like a --name b; eq like-made '0 b' "$RC $OUT"
eq like-args-in-ls "$LSARGS" "$(row b args)"
go b; eq like-args-seen "$WANT" "$(sargs b)"
call kill b

# --env: "~/..." is taken as it is with a warning, then the id; a line break reaches the program
call exec --name e --env 'PV_T=~/x' --env $'PV_N=l1\nl2' "$W/probe"
eq env-tilde-rc 0 "$RC"
eq env-tilde-warning-then-id '2 1 e' "$(printf '%s\n' "$OUT" | wc -l) $(printf '%s\n' "$OUT" | head -n 1 | grep -c '^warning: kernel exec --env PV_T: ') $(printf '%s\n' "$OUT" | tail -n 1)"
up e
eq env-tilde-not-expanded 'PV_T=<~/x>' "$(grep '^PV_T=' "$PD/e/seen" 2>/dev/null)"
eq env-line-break $'PV_N=<l1\nl2>' "$(sed -n '/^PV_N=</,/>$/p' "$PD/e/seen" 2>/dev/null)"

# under a box: the arguments arrive as they are ($HOME stays a word)
BOXWANT='argc=4 arg=[b c] arg=[] arg=[a$HOME] arg=[--x]'
if ! command -v bwrap >/dev/null; then
  echo "NOTE proc-args: no bwrap, the box part is skipped"
else
  echo '{"fs":{"rest":"hidden","ro":["sys"]}}' >"$W/box.json"
  call exec --name box --ns "$W/box.json" -- "$W/probe" 'b c' '' 'a$HOME' --x
  eq box-exec '0 box' "$RC $OUT"
  up box; eq box-args "$BOXWANT" "$(sargs box)"
  eq box-is-shut-in 1 "$(row box ns | grep -c "$W/box.json")"
  call kill box
fi

# under a mem cap (systemd user session)
RUNTIME=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}
if ! { command -v systemd-run >/dev/null && XDG_RUNTIME_DIR=$RUNTIME timeout 20 systemd-run --user --scope --quiet --collect -p MemoryMax=64M -- true >/dev/null 2>&1; }; then
  echo "NOTE proc-args: no systemd user session, the mem part is skipped"
else
  echo '{"mem":"64M"}' >"$W/mem.json"
  call exec --name mem --ns "$W/mem.json" -- "$W/probe" 'b c' '' 'a$HOME' --x
  eq mem-exec '0 mem' "$RC $OUT"
  up mem; eq mem-args "$BOXWANT" "$(sargs mem)"
  eq mem-record '{"mem": "64M"}' "$(cat "$PD/mem/ns/list.json" 2>/dev/null)"
  call kill mem
fi

# AOS_MTPP: an absolute part is a place of its own; ".." is still refused
printf '#!/bin/sh\necho "mtpp-ran $AOS_OBJ"\n' >"$W/mt/ls"; chmod +x "$W/mt/ls"
t mtpp-absolute 0 "mtpp-ran $W/other" '' env AOS_MTPP="$W/mt" timeout 20 aos ls "$W/other"
t mtpp-dotdot 2 '' 'aos: AOS_MTPP: "a/../b" is refused (a prefix may not contain ..); nothing done' env AOS_MTPP=a/../b timeout 20 aos ls "$W/other"
finish
