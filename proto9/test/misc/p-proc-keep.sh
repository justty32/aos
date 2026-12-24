#!/usr/bin/env bash
# p-proc-keep.sh checks `kernel rm --keep <folder> <id>`: off the list, the instance moved there; one that was shut in stays refused to outside callers (ns/kept).
# One root at <work>/r; the probe leaves a file and a program under its instance. The shut-in part needs bwrap.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init proc-keep "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
rm -rf "$W"; mkdir -p "$W/probe" "$W/ad" "$W/kept"
R=$W/r; PD=$R/kernel/procs; KD=$W/kept
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
eq() { if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  want %s\n  got  %s\n' "$2" "$3" | sed 's/^/  | /'; fi; }
die() { fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$2" | sed 's/^/  | /'; finish; exit 1; }
upto() { local end=$((SECONDS+$1)); shift; while ! "$@" >/dev/null 2>&1; do [ "$SECONDS" -lt "$end" ] || return 1; sleep 0.1; done; }
k() { timeout 30 aos req "$R" kernel "$@"; }
call() { OUT=$(k "$@" 2>&1); RC=$?; }
line() { k ls -j | grep -F "\"id\": \"$1\","; }
listed() { k ls | grep -cx -- "$1"; }
inner() { IOUT=$(timeout 20 aos exec "$1/sub" 2>"$W/inner.err"); IRC=$?; }
refused() {   # refused NAME ID RC TEXT WORDS...: `kernel WORDS` exits RC, says TEXT, the row and the instance of ID stay
  local name=$1 id=$2 rc=$3 text=$4 b; shift 4; b=$(line "$id"); call "$@"
  local said=[$OUT] same=changed
  printf '%s' "$OUT" | grep -qF -- "$text" && said=said
  [ -n "$b" ] && [ "$(line "$id")" = "$b" ] && [ -d "$PD/$id" ] && same=same
  eq "$name" "$rc said same" "$RC $said $same"
}

cat >"$W/probe/.exec" <<'SH'
#!/bin/bash
P=$AOS_PROC_SELF
mkdir -p "$P/sub"; printf '#!/bin/sh\necho inner-ran\n' >"$P/sub/.exec"; chmod +x "$P/sub/.exec"
echo "mine $$" >"$P/wrote"
trap 'exit 0' TERM
echo y >"$P/ready"
while :; do sleep 0.1; done
SH
chmod +x "$W/probe/.exec"
new() {   # new ID [FLAGS]...: a running probe
  local i=$1; shift; call exec --name "$i" "$@" "$W/probe"; [ "$RC" = 0 ] || die "exec-$i" "$OUT"
  upto 10 test -f "$PD/$i/ready" || die "up-$i" "$(k ls -l)"
}

out=$(aos-boot "$R" 2>&1) || die boot "$out"
new k
refused running-refused k 1 'k is running: stop it first' rm --keep "$KD/k" k
call kill k
wrote=$(cat "$PD/k/wrote")
refused relative-path k 2 'relative path' rm --keep kept-rel k
refused path-is-there k 1 'is there already' rm --keep "$KD" k
refused no-parent k 1 'is not a folder' rm --keep "$W/nope/k" k
refused with-kill k 2 'not both' rm --kill --keep "$KD/k" k
refused among-procs k 1 'where a kernel keeps the instances' rm --keep "$PD/elsewhere" k
(cd "$W/ad" && python3 -I -c 'import socket; socket.socket(socket.AF_UNIX).bind(".sock")')
call add "$W/ad"; ad=$(printf '%s\n' "$OUT" | tail -n 1)
b=$(line "$ad"); call rm --keep "$KD/ad" "$ad"
said=$(printf '%s\n' "$OUT" | grep -c 'was added'); same=changed; [ -n "$b" ] && [ "$(line "$ad")" = "$b" ] && same=same
eq added-refused '1 1 same none' "$RC $said $same $([ -e "$KD/ad" ] && echo there || echo none)"
call rm "$ad"

call rm --keep "$KD/k" k
eq keep-moves '0 ' "$RC $OUT"
eq keep-off-the-list 0 "$(listed k)"
eq keep-old-path-gone gone "$([ -e "$PD/k" ] && echo there || echo gone)"
eq keep-file-moved "$wrote" "$(cat "$KD/k/wrote" 2>/dev/null)"
out=$(aos-shutdown "$R" 2>&1) || die down "$out"
out=$(aos-boot "$R" 2>&1) || die boot-again "$out"
eq not-back-after-boot '0 gone' "$(listed k) $([ -e "$PD/k" ] && echo there || echo gone)"
call exec --name k "$W/probe"; eq id-free-again '0 k' "$RC $OUT"

# never shut in: no mark, its program runs where it was moved to
new n; call kill n
call rm --keep "$KD/n" n; eq plain-kept '0 ' "$RC $OUT"
eq plain-no-mark none "$([ -e "$KD/n/ns/kept" ] && echo mark || echo none)"
inner "$KD/n"; eq plain-runs-from-there '0 inner-ran' "$IRC $IOUT"

# shut in: it stays so wherever it is moved
if ! command -v bwrap >/dev/null; then
  echo "NOTE proc-keep: no bwrap, the shut-in part is skipped"
else
  echo '{"fs":{"rest":"hidden","ro":["sys"]}}' >"$W/ns.json"
  new s --ns "$W/ns.json"
  inner "$PD/s"; eq shut-refused-before 126 "$IRC"
  call kill s
  call rm --keep "$KD/s" s; eq shut-kept '0 ' "$RC $OUT"
  eq shut-mark mark "$([ -f "$KD/s/ns/kept" ] && echo mark || echo none)"
  inner "$KD/s"; eq shut-still-refused '126 1' "$IRC $(grep -c 'shut in a namespace' "$W/inner.err")"
  # a link the agent made in there is not followed by those outside: not for a letter, not for a list path or a cwd
  mkdir -p "$W/other/agent/mail/door/spool" "$W/secret" "$KD/s/kernel/procs"
  ln -s "$W/other" "$KD/s/kernel/procs/c"; ln -s "$W/secret" "$KD/s/out"
  printf '{"id":1,"from":"/x/y","to":"%s","title":"t"}' "$KD/s/kernel/procs/c" >"$W/letter"
  python3 - "$KD/s/kernel/procs/c" "$W/letter" >"$W/put" 2>&1 <<PY
import sys
sys.path[:0] = ['$H/lib/base', '$H/lib/base/req', '$H/lib/proc/kernel', '$H/lib/agent/mail']
import mailput
r = mailput.put_to(sys.argv[1], open(sys.argv[2], 'rb').read())
print(r.rc, r.text)
PY
  eq shut-letter-refused '1 0' "$(grep -c 'leads out of' "$W/put") $(ls -A "$W/other/agent/mail/door/spool" | wc -l)"
  printf '{"fs":{"rest":"hidden","ro":["sys"],"rw":["%s"]}}' "$KD/s/out" >"$W/ns2.json"
  ids=$(k ls); call exec --name x --ns "$W/ns2.json" "$W/probe"
  eq shut-list-link-refused '1 same' "$(printf '%s\n' "$OUT" | grep -c 'is a symbolic link') $([ "$(k ls)" = "$ids" ] && echo same || echo changed)"
  new m; call kill m
  refused into-shut-instance m 1 'is in an instance shut in a namespace' rm --keep "$KD/s/inside" m
fi
finish
