#!/usr/bin/env bash
# pointer.sh: harness mail-pointer: a letter to an agent whose .sock is a pointer file goes over TCP; a dead, wrong or no pointer spools it. No kernel.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init mail-pointer "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
pids=()
trap 'for p in "${pids[@]}"; do kill "$p" 2>/dev/null; done' EXIT
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s' "$3" | grep -Eq "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
LET='{"id":1,"from":"/x/y","to":"/z","title":"ptr"}'
fake() {   # fake NAME MODE: starts a listener, its pointer file at $W/NAME.ptr, what it got in $W/NAME.got
  python3 "$HERE/pointer-fake.py" "$W/$1.ptr" "$W/$1.got" "$2" tok123 "$H" >"$W/$1.log" 2>&1 & pids+=($!)
  for i in $(seq 100); do [ -f "$W/$1.ptr" ] && return 0; sleep 0.05; done; echo "fake $1 did not start"; cat "$W/$1.log"; return 1
}
mkroot() { mkdir -p "$1/agent/mail/door/spool" "$1/agent/mail/spool"; }
put() {   # put ROOT: mailput.put_to of the installed lib -> "rc kind"
  PYTHONPATH="$H/lib/agent/mail:$H/lib/base:$H/lib/proc/kernel" python3 -c '
import sys, mailput
r = mailput.put_to(sys.argv[1], sys.argv[2].encode()); print(r.rc, r.kind)' "$1" "$LET"
}
ls_n() { ls -A "$1" | wc -l | tr -d ' '; }
fake live ok || exit 1
fake no no || exit 1
fake mute mute || exit 1
printf 'tcp 127.0.0.1:1 tok123\n' > "$W/dead.ptr"      # port 1: nobody listens

mkroot "$W/r1"; cp "$W/live.ptr" "$W/r1/agent/mail/door/.sock"
chk put-pointer-rc '^0 ok$' "$(put "$W/r1")"
chk put-pointer-got "^put\$" "$(head -1 "$W/live.got" 2>/dev/null)"
chk put-pointer-letter "ptr" "$(tail -n +2 "$W/live.got" 2>/dev/null)"
chk put-pointer-no-spool '^0$' "$(ls_n "$W/r1/agent/mail/door/spool")"

mkroot "$W/r2"; cp "$W/dead.ptr" "$W/r2/agent/mail/door/.sock"
chk put-pointer-dead-rc '^0 ' "$(put "$W/r2")"
chk put-pointer-dead '^1$' "$(ls_n "$W/r2/agent/mail/door/spool")"

mkroot "$W/r3"; cp "$W/no.ptr" "$W/r3/agent/mail/door/.sock"
chk put-pointer-not-ok-rc '^0 ' "$(put "$W/r3")"
chk put-pointer-not-ok '^1$' "$(ls_n "$W/r3/agent/mail/door/spool")"

mkroot "$W/r5"; cp "$W/mute.ptr" "$W/r5/agent/mail/door/.sock"
chk put-pointer-busy-rc '^126 not$' "$(put "$W/r5")"
chk put-pointer-busy '^0$' "$(ls_n "$W/r5/agent/mail/door/spool")"

mkroot "$W/r4"; echo 'just some text' > "$W/r4/agent/mail/door/.sock"
chk put-plain-file-rc '^0 ' "$(put "$W/r4")"
chk put-plain-file '^1$' "$(ls_n "$W/r4/agent/mail/door/spool")"

# mail-exec as <root>/agent/mail/.exec
rm -f "$W/live.got"
mkroot "$W/x1"; cp "$W/live.ptr" "$W/x1/agent/.sock"; ln -s "$H/lib/agent/mail/mail-exec" "$W/x1/agent/mail/.exec"
out=$(printf '%s' "$LET" | "$W/x1/agent/mail/.exec" put 2>&1); rc=$?
chk exec-pointer-rc '^0$' "$rc"
chk exec-pointer-got '^mail put$' "$(head -1 "$W/live.got" 2>/dev/null)"
chk exec-pointer-letter "ptr" "$(tail -n +2 "$W/live.got" 2>/dev/null)"
chk exec-pointer-no-spool '^0$' "$(ls_n "$W/x1/agent/mail/spool")"

mkroot "$W/x2"; cp "$W/dead.ptr" "$W/x2/agent/.sock"; ln -s "$H/lib/agent/mail/mail-exec" "$W/x2/agent/mail/.exec"
out=$(printf '%s' "$LET" | "$W/x2/agent/mail/.exec" put 2>&1); rc=$?
chk exec-pointer-dead-rc '^0$' "$rc"
chk exec-pointer-dead '^1$' "$(ls_n "$W/x2/agent/mail/spool")"
finish
