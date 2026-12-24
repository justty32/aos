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
put() {   # put ID [FROM]: one letter through X's delivery program (running or stopped); prints the exit code and the answer
  local got
  got=$(printf '{"id":%s,"from":"%s","to":"%s","title":"t%s"}' "$1" "${2:-/x/y}" "$X" "$1" | "$X/agent/mail/.exec" put 2>&1)
  echo "$? $got"
}
mput() {   # mput ID [FROM]: through mail-put, into the running door, or the door's own spool
  local got
  got=$(printf '{"id":%s,"from":"%s","to":"%s","title":"t%s"}' "$1" "${2:-/x/y}" "$X" "$1" | "$H/lib/agent/mail/mail-put" "$X" 2>&1)
  echo "$? $got"
}
read_all() { for n in $(aos req "$X" agent mail ls | cut -f1); do aos req "$X" agent mail show "$n" >/dev/null 2>&1; done; }

echo '{"bytes": 10}' >"$L"
chk box-bytes '^1 .*at most 10 bytes.*does not fit' "$(put 4)"
chk box-bytes-log 'refused a letter: .*does not fit' "$(cat "$X/log.txt")"      # the first door note of this run (NOTE_EVERY: one 'full' note a minute)
b=$(printf '{"id": 4, "from": "/x/y", "to": "%s", "title": "t4"}' "$X" | wc -c)      # one such letter fits, a second waits for a read
echo "{\"bytes\": $((b + 20))}" >"$L"
chk box-bytes-one '^0 ' "$(put 4)"
chk box-bytes-full '^1 .*is full .*once some are read' "$(put 5)"
read_all
echo '{"letters": 2}' >"$L"
chk box-first '^0 ' "$(put 1)"
chk box-second '^0 ' "$(put 2 /x/z)"
chk box-full '^1 .*at most 2 unread letters.*agent/mail/limits.json' "$(put 3 /x/w)"
read_all
echo '{"letters": "many"}' >"$L"
chk wrong-takes-default '^0 ' "$(put 5)"
read_all
chk wrong-said-in-log 'mail/limits.json is wrong' "$(cat "$X/log.txt")"
chk wrong-said-once '^1$' "$(grep -c 'mail/limits.json is wrong' "$X/log.txt")"
rm "$L"; echo '{"letters": 0}' >"$W/zero"; ln -s "$W/zero" "$L"
chk link-not-followed '^0 ' "$(put 6)"
read_all
rm "$L"

# Running: one sender's share of the mailbox (sender_letters, else a quarter of letters).
SHARE_FULL="^1 .*one sender's share of the mailbox is full"
echo '{"letters": 8}' >"$L"
chk share-first '^0 ' "$(put 11 /x/a)"
chk share-second '^0 ' "$(put 12 /x/a)"
chk share-full "$SHARE_FULL.*agent/mail/limits.json" "$(put 13 /x/a)"
chk share-other-sender '^0 ' "$(put 14 /x/b)"
read_all
chk share-again-once-read '^0 ' "$(put 15 /x/a)"
read_all
echo '{"letters": 8, "sender_letters": 3}' >"$L"
put 16 /x/a >/dev/null; put 17 /x/a >/dev/null
chk share-set-third '^0 ' "$(put 18 /x/a)"
chk share-set-full "$SHARE_FULL.*at most 3 letters" "$(put 19 /x/a)"
read_all
echo '{"sender_letters": -1}' >"$L"
chk share-wrong-takes-default '^0 ' "$(put 20 /x/a)"
chk share-wrong-said-in-log 'mail/limits.json is wrong \("sender_letters"' "$(cat "$X/log.txt")"
read_all

# The door: a caller that sends nothing is cut off after idle_seconds.
echo '{"idle_seconds": 1}' >"$L"
out=$(timeout 40 python3 -I - "$X/agent/mail/door" 2>&1 <<'PY'
import os, socket, sys, time
os.chdir(sys.argv[1])      # a socket path has a length limit
s = socket.socket(socket.AF_UNIX); s.settimeout(30); t = time.monotonic(); s.connect('.sock')
got = b''
while True:
    b = s.recv(4096)
    if not b: break
    got += b
print('closed after %.1f s' % (time.monotonic() - t))
print(got.decode('utf-8', 'replace'))
PY
)
chk idle-cut-says-why 'did not come whole: nothing came for 1 s' "$out"
chk idle-cut-in-time '^closed after (0\.9|[1-3]\.[0-9]) s$' "$out"

# All 32 places of the door held by callers that send nothing: a letter still gets in.
echo '{"idle_seconds": 10}' >"$L"
python3 -I - "$X/agent/mail/door" "$W/full.up" >"$W/full.out" 2>&1 <<'PY' &
import os, socket, sys, time
os.chdir(sys.argv[1]); ss = []
for i in range(32):
    s = socket.socket(socket.AF_UNIX); s.connect('.sock'); ss.append(s)
time.sleep(1.5); open(sys.argv[2], 'w').close(); time.sleep(20)
PY
FP=$!
for i in {1..100}; do [ -e "$W/full.up" ] && break; sleep 0.1; done
[ -e "$W/full.up" ] || die idle-callers "$(cat "$W/full.out")"
chk full-of-idle-takes-letter '^0 $' "$(mput 21 /x/a)"
kill $FP 2>/dev/null; wait $FP 2>/dev/null
read_all
rm "$L"

# Stopped: the same numbers cap the spool a sender fills.
aos req "$R" kernel kill x >/dev/null 2>&1
echo '{"letters": 1}' >"$L"
chk spool-first '^0 ' "$(put 7)"
chk spool-full '^1 .*at most 1 letters.*agent/mail/limits.json' "$(put 8)"
chk mail-put-spool-first '^0 ' "$(mput 9)"
chk mail-put-spool-full '^1 .*at most 1 letters' "$(mput 10)"

# Stopped: one sender's share of a spool (each of the two spools is counted by itself).
empty_spools() { rm -f "$X"/agent/mail/spool/* "$X"/agent/mail/door/spool/*; }
empty_spools
echo '{"letters": 8}' >"$L"
for way in put mput; do
  chk "$way-share-first" '^0 ' "$($way 22 /x/a)"
  chk "$way-share-second" '^0 ' "$($way 23 /x/a)"
  chk "$way-share-full" '^1 .*of this sender waiting.*agent/mail/limits.json' "$($way 24 /x/a)"
  chk "$way-share-other-sender" '^0 ' "$($way 25 /x/b)"
done

# Taken in at start: what is over a sender's share waits in the spool.
empty_spools
echo '{"letters": 8, "sender_letters": 3}' >"$L"
for id in 31 32 33; do out=$(put $id /x/a); chk "start-put-$id" '^0 ' "$out"; done
echo '{"letters": 8, "sender_letters": 2}' >"$L"
out=$(aos req "$R" kernel start x 2>&1) || die start "$out"
for i in {1..100}; do aos req "$X" agent status >/dev/null 2>&1 && break; sleep 0.1; done
out=$(aos req "$X" agent mail ls 2>&1)
chk start-takes-the-share '^2$' "$(printf '%s\n' "$out" | grep -c $'\t/x/a\t')"
chk start-leaves-one '^1$' "$(ls "$X/agent/mail/spool" | wc -l)"
read_all
chk start-third-once-read $'\t/x/a\t.*\tt33$' "$(aos req "$X" agent mail ls 2>&1)"
chk start-spool-empty '^0$' "$(ls "$X/agent/mail/spool" | wc -l)"
finish
