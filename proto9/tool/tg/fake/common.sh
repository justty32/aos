# common.sh: what test.sh and test-tree.sh share: checks that are also shown red on wrong input, the fake API, what tg sent, serve started and stopped by pid.
# Sourced; needs D (the scratch folder), TGD (proto9/tool/tg), TG (the tg to run) set first.
PASS=0; FAILS=0; FAKEPID=; SERVEPID=

ok() {        # ok NAME CMD...: CMD must succeed
  local name=$1; shift
  if "$@"; then PASS=$((PASS + 1)); echo "ok   $name"; else FAILS=$((FAILS + 1)); echo "FAIL $name"; fi
}
red() {       # red NAME CMD...: the same kind of check on wrong input must fail (else the check proves nothing)
  local name=$1; shift
  if "$@"; then FAILS=$((FAILS + 1)); echo "FAIL $name: passed on wrong input"; else PASS=$((PASS + 1)); echo "red  $name"; fi
}
waitfor() {   # waitfor SECONDS CMD...: until CMD succeeds; 1 on time out
  local end=$((SECONDS + $1)); shift
  until "$@"; do [ $SECONDS -ge $end ] && return 1; sleep 0.3; done
}

fake() { python3 -B "$TGD/fake/fakeapi.py" "$@"; }
fake_start() {
  printf 'AOSTGFAKE:%s:zzTOKzz\n' "$RANDOM$RANDOM" > "$D/token"; chmod 600 "$D/token"
  TOKEN=$(cat "$D/token"); rm -f "$D/port"
  python3 -B "$TGD/fake/fakeapi.py" serve --token-file "$D/token" --port-file "$D/port" > "$D/fake.out" 2>&1 &
  FAKEPID=$!; echo "$FAKEPID" > "$D/fake.pid"
  waitfor 10 test -s "$D/port" || { echo "fake API did not start"; exit 1; }
  PORT=$(cat "$D/port")
}
push() { fake push --port "$PORT" "$@" > /dev/null; }
sent_n() { fake sent --port "$PORT" | wc -l; }
texts() {     # texts [K]: the texts tg sent from the K-th on (0-based), one message a block ending with a line "--"
  fake sent --port "$PORT" --since "${1:-0}" | python3 -c '
import sys, json
for l in sys.stdin:
    print(json.loads(l)["text"]); print("--")'
}
has() { texts "${2:-0}" | grep -qF -- "$1"; }          # has TEXT [K]: some message from the K-th on has TEXT
hasnt() { ! has "$@"; }
count_of() { texts "${2:-0}" | grep -cF -- "$1"; }    # count_of TEXT [K]
mid_of() {    # mid_of TEXT: the message_id of the last message with TEXT
  fake sent --port "$PORT" | python3 -c '
import sys, json
m = [json.loads(l) for l in sys.stdin]
m = [x["message_id"] for x in m if sys.argv[1] in x["text"]]
print(m[-1] if m else 0)' "$1"
}
more_sent() { [ "$(sent_n)" -ge $(( $1 + $2 )) ]; }   # more_sent K N: at least N sent after the first K
eq() { [ "$1" = "$2" ]; }

serve_start() {   # serve_start ENVFILE [more env words for env(1)]
  local envf=$1; shift
  env "$@" "$TG" --env "$envf" serve --every "${EVERY:-1}" >> "$D/serve.out" 2>&1 &
  SERVEPID=$!; echo "$SERVEPID" >> "$D/pids"
  sleep 1.5
}
serve_stop() {
  [ -n "$SERVEPID" ] || return 0
  if tr '\0' ' ' < "/proc/$SERVEPID/cmdline" 2>/dev/null | grep -q " serve "; then kill "$SERVEPID"; fi
  waitfor 10 eval "! kill -0 $SERVEPID 2>/dev/null"; SERVEPID=
}
fake_stop() {
  [ -n "$FAKEPID" ] && tr '\0' ' ' < "/proc/$FAKEPID/cmdline" 2>/dev/null | grep -q fakeapi && kill "$FAKEPID"; FAKEPID=
}
no_token() {      # the made-up token in no file under the given folders, nor in what tg printed
  ! grep -rqF -- "$TOKEN" "$@" "$D/serve.out" 2>/dev/null
}
summary() {
  echo "checks: $PASS passed (red ones included), $FAILS failed"
  [ "$FAILS" -eq 0 ]
}
