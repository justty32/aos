#!/usr/bin/env bash
# p-mail-limits.sh checks "Box and spool limits" in aos-spec/agent/mail: X/agent/mail/limits.json.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init mail-limits "$1" "$2"
rm -rf "$W"; mkdir -p "$W/work"; W=$(realpath "$W")
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
die() { fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$2" | sed 's/^/  | /'; finish; exit 1; }
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq -- "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
out=$(aos-boot "$R" 2>&1) || die boot "$out"
X=$R/kernel/procs/x
out=$(aos req "$R" kernel exec --name x --log log.txt --cwd "$W/work" "$H/src/fsm-text" 2>&1) || die exec "$out"
for i in {1..100}; do aos req "$X" agent status >/dev/null 2>&1 && break; sleep 0.1; done
L=$X/agent/mail/limits.json
put() {   # put ID: one letter through X's delivery program (running or stopped); prints the exit code and the answer
  local got
  got=$(printf '{"id":%s,"from":"/x/y","to":"%s","title":"t%s"}' "$1" "$X" "$1" | "$X/agent/mail/.exec" put 2>&1)
  echo "$? $got"
}
read_all() { for n in $(aos req "$X" agent mail ls | cut -f1); do aos req "$X" agent mail show "$n" >/dev/null 2>&1; done; }

echo '{"letters": 2}' >"$L"
chk box-first '^0 ' "$(put 1)"
chk box-second '^0 ' "$(put 2)"
chk box-full '^1 .*at most 2 unread letters.*agent/mail/limits.json' "$(put 3)"
read_all
echo '{"bytes": 10}' >"$L"
chk box-bytes '^1 .*at most 10 bytes.*does not fit' "$(put 4)"
echo '{"letters": "many"}' >"$L"
chk wrong-takes-default '^0 ' "$(put 5)"
read_all
chk wrong-said-in-log 'mail/limits.json is wrong' "$(cat "$X/log.txt")"
chk wrong-said-once '^1$' "$(grep -c 'mail/limits.json is wrong' "$X/log.txt")"
rm "$L"; echo '{"letters": 0}' >"$W/zero"; ln -s "$W/zero" "$L"
chk link-not-followed '^0 ' "$(put 6)"
read_all
rm "$L"

# Stopped: the same numbers cap the spool a sender fills.
aos req "$R" kernel kill x >/dev/null 2>&1
echo '{"letters": 1}' >"$L"
chk spool-first '^0 ' "$(put 7)"
chk spool-full '^1 .*at most 1 letters.*agent/mail/limits.json' "$(put 8)"
mput() {   # mput ID: through mail-put, into the door's own spool
  local got
  got=$(printf '{"id":%s,"from":"/x/y","to":"%s","title":"t%s"}' "$1" "$X" "$1" | "$H/lib/agent/mail/mail-put" "$X" 2>&1)
  echo "$? $got"
}
chk mail-put-spool-first '^0 ' "$(mput 9)"
chk mail-put-spool-full '^1 .*at most 1 letters' "$(mput 10)"
finish
