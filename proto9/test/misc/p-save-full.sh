#!/usr/bin/env bash
# p-save-full.sh checks that an agent whose save.json cannot be written (full disk, file size limit) goes on from memory, says so once and claims nothing false.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
ME=$(realpath "$0")
PART=all
[ "$1" = part-a ] && { PART=a; shift; }
init save-full "$1" "$2"

chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq -- "$2"; then
    pass=$((pass+1)); echo "PASS $1"
  else
    fail=$((fail+1)); echo "FAIL $1"
    printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'
  fi
}
q() { timeout 20 aos req "$@" 2>&1; }
up() {   # up PROC: wait until the agent answers
  local i
  for i in $(seq 100); do q "$1" agent status >/dev/null && return 0; sleep 0.1; done
  return 1
}
running() { q "$R" kernel ls -l | grep -E "^$1[[:space:]]"; }
start_agent() {   # start_agent NAME: exec, wait, the fake llm
  q "$R" kernel exec --name "$1" --log "$1.txt" "$H/src/fsm-text" >"$W/setup" && up "$R/kernel/procs/$1" \
    && q "$R/kernel/procs/$1" agent llm set "$H/lib/llm/fake-llm" fake >"$W/setup"
}
bad_setup() {
  fail=$((fail+1)); echo "FAIL setup-$1"
  sed 's/^/  | /' "$W/setup"
}

fill() {   # no room left on the tmpfs (both writes are bounded)
  dd if=/dev/zero of="$W/full/fill" bs=4k count=500 2>/dev/null
  dd if=/dev/zero of="$W/full/fill" bs=1 count=5000 oflag=append conv=notrunc 2>/dev/null
}

part_a() {      # a full disk; runs inside its own mount and pid namespace, so everything ends with it
  R=$W/full/r; A=$R/kernel/procs/a; B=$R/kernel/procs/b
  trap 'aos-shutdown "$R" >/dev/null 2>&1; echo "$pass $fail" >"$W/a.count"' EXIT
  printf '#!/bin/sh\nsleep 20\necho %s\n' "'{\"text\":\"late\"}'" >"$W/slow-llm"; chmod +x "$W/slow-llm"
  aos-boot "$R" >"$W/setup" 2>&1 || { bad_setup a-boot; return; }
  start_agent a && start_agent b || { bad_setup a-agent; return; }
  local before out rc pid i
  before=$(grep -c 'save\.json' "$A/a.txt")
  fill
  out=$(q "$A" agent ask -t 10 one); chk A-ask-one '^rc=0 echo: one$' "rc=$? $out"
  out=$(q "$A" agent ask -t 10 two); chk A-ask-two '^rc=0 echo: two$' "rc=$? $out"
  chk A-still-running 'running' "$(running a)"
  out=$(q "$A" agent status)
  chk A-warning-once '^1$' "$(printf '%s\n' "$out" | grep -Ec 'warning: .*save\.json cannot be written \(No space left on device\)')"
  chk A-log-once '^1$' "$(( $(grep -c 'save\.json' "$A/a.txt") - before ))"
  out=$(q "$B" agent mail send --to "$A" hello); rc=$?      # sent again it must not be there twice: refused is not in the box
  chk A-letter-refused '^1 .*not taken: .*cannot save its mailbox \(No space left on device\)' "$rc $(echo $out)"
  chk A-letter-not-in-box '^rc=0 $' "$(q "$A" agent mail ls; echo "rc=$? ")"
  out=$(q "$A" agent timer add --name odd --every 1h -- /bin/true); rc=$?
  chk A-timer-refused '^1 .*not added: .*list\.json cannot be written \(No space left on device\)' "$rc $out"
  chk A-timer-not-in-list '^rc=0 $' "$(q "$A" agent timer ls; echo "rc=$? ")"
  chk A-timer-warning 'warning: .*timer/list\.json cannot be written' "$(q "$A" agent status)"
  chk A-no-temp-left '^0$' "$(find "$A/agent" -name '.*.tmp' | wc -l)"
  rm -f "$W/full/fill"
  q "$B" agent mail send --to "$A" hello >/dev/null; q "$A" agent timer add --name odd --every 1h -- /bin/true >/dev/null
  chk A-letter-once '^1$' "$(q "$A" agent mail ls | grep -cw hello)"
  chk A-timer-once '^1$' "$(q "$A" agent timer ls | grep -c '^odd')"
  out=$(q "$A" agent status)
  chk A-warning-gone '^0 (idle|busy)' "$(printf '%s\n' "$out" | grep -c 'cannot be written') $(printf '%s\n' "$out" | head -1)"
  chk A-status-file-current '^same$' "$(diff "$A/agent/status" <(printf '%s\n' "$out") >"$W/setup" && echo same)"
  aos-shutdown "$R" >"$W/setup" 2>&1 || bad_setup a-shutdown
  aos-boot "$R" >"$W/setup" 2>&1 || { bad_setup a-boot-again; return; }
  up "$A"; chk A-running-after-boot 'running' "$(running a)"
  out=$(q "$A" agent history ls)
  chk A-history-one 'echo: one' "$out"
  chk A-history-two 'echo: two' "$out"

  fill
  q "$A" agent llm set "$W/slow-llm" >"$W/setup" || bad_setup a-slow-llm
  { q "$A" agent ask -t 15 three >"$W/ask.out"; echo "rc=$?" >"$W/ask.rc"; } &
  pid=$!
  for i in $(seq 50); do q "$A" agent status | head -1 | grep -q '^busy' && break; sleep 0.1; done
  q "$R" kernel kill a >"$W/setup" || bad_setup a-kill
  wait "$pid"
  chk A-ask-at-stop-rc '^rc=1$' "$(cat "$W/ask.rc")"
  chk A-ask-at-stop-says 'may be lost' "$(cat "$W/ask.out")"
  rm -f "$W/full/fill"
  q "$R" kernel start a >"$W/setup" || bad_setup a-start
  up "$A"; chk A-running-after-start 'running' "$(running a)"
}

part_b() {      # files of at most 8 KB: a new agent's save.json (about 4 KB) fits, one with a long message does not
  R=$W/b/r; A=$R/kernel/procs/a; B=$R/kernel/procs/b
  local out rc big
  bash -c 'ulimit -f 8; exec aos-boot --log k.txt "$0"' "$R" >"$W/setup" 2>&1 || { bad_setup b-boot; return; }
  start_agent a || { bad_setup b-agent-a; return; }
  start_agent b || { bad_setup b-agent-b; return; }
  big=$(printf 'x%.0s' $(seq 9000))
  q "$B" agent ask -t 10 "$big" >"$W/setup" || bad_setup b-big
  q "$R" kernel kill a >"$W/setup" || bad_setup b-kill-a
  out=$(printf 'hi\n' | timeout 20 aos req "$B" agent mail send --to "$A" 2>"$W/send.err"); rc=$?
  chk B-send-rc '^0$' "$rc"
  chk B-send-no-error '^0$' "$(printf '%s\n' "$out" | cat - "$W/send.err" | grep -ci 'error')"
  chk B-send-number '^[0-9]+$' "$(printf '%s\n' "$out" | tail -1)"
  out=$(q "$B" agent llm set "$H/lib/llm/fake-llm" fake); chk B-llm-set '^rc=0' "rc=$? $out"
  chk B-log-once '^1$' "$(grep -c 'save\.json cannot be written' "$B/b.txt")"
  aos-shutdown "$R" >"$W/setup" 2>&1 || bad_setup b-shutdown
  aos-boot "$R" >"$W/setup" 2>&1 || { bad_setup b-boot-again; return; }
  q "$R" kernel start a >"$W/setup" || bad_setup b-start-a
  up "$A" || bad_setup b-up-a
  out=$(q "$A" agent mail ls)
  chk B-one-letter '^1$' "$(printf '%s\n' "$out" | grep -cw 'hi')"
}

if [ "$PART" = a ]; then
  part_a
  exit 0
fi

rm -rf "$W"; mkdir -p "$W/full" || exit 1
trap 'aos-shutdown "$W/b/r" >/dev/null 2>&1; true' EXIT
box=(bwrap --dev-bind / / --unshare-pid --proc /proc --die-with-parent --size 1500000 --tmpfs "$W/full")
if "${box[@]}" true 2>/dev/null; then
  timeout 100 "${box[@]}" bash "$ME" part-a "$H" "$W"
  rc=$?
  if read -r ap af <"$W/a.count"; then
    pass=$((pass+ap)); fail=$((fail+af))
  fi 2>/dev/null
  [ "$rc" = 0 ] || { fail=$((fail+1)); echo "FAIL A-part-ran (rc=$rc)"; }
else
  echo "SKIP part A (full disk): bwrap is not there or cannot start"
fi
part_b
finish
