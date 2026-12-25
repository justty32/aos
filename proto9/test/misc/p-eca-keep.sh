#!/usr/bin/env bash
# p-eca-keep.sh: checks the keeper of an eca's CLI off screen: a round, a joined sentence, how CLI and keeper end, and a CLI that cannot start.
# Boots a root of its own at <work>/r and starts src/eca-claude with a stub `claude` first on PATH (stream-json; never a real CLI).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-keep "$1" "$2"
rm -rf "$W"; mkdir -p "$W/stub" "$W/bad" "$W/fail" "$W/loud"; W=$(realpath "$W")
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
cat > "$W/stub/claude" <<'PY'
#!/usr/bin/env python3
# stub claude. "fg": a result, then ends at stdin's end. "join": waits for a second message, answers both and ends at once.
# "hang": a child in a session of its own, then nothing for 60 s. Each leaves its pid (hang: the child's too) in its folder.
import json, os, re, subprocess, sys, time

D = os.path.dirname(os.path.realpath(__file__))


def say(**ev):
    print(json.dumps(ev), flush=True)


def note(name, value):
    with open(os.path.join(D, name + ".tmp"), "w") as fh:
        fh.write(str(value))
    os.replace(os.path.join(D, name + ".tmp"), os.path.join(D, name))


def result(text, us):
    say(type="result", subtype="success", is_error=False, result=text, num_turns=1,
        usage={"input_tokens": 5, "output_tokens": 2}, user_message_uuids=us)


first = json.loads(sys.stdin.readline())
words = re.findall(r"\b(fg|join|hang)\b", json.dumps(first["message"]["content"]))
mode = words[-1] if words else "fg"
if mode == "hang":
    child = subprocess.Popen(["sleep", "60"], start_new_session=True, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    note("child", child.pid)
    note("pid", os.getpid())
    time.sleep(60)
elif mode == "join":
    note("pid", os.getpid())
    second = json.loads(sys.stdin.readline())
    say(type="user", isReplay=True, uuid=second["uuid"], parent_tool_use_id=None, message=second["message"])
    result("stub joined " + second["message"]["content"], [first["uuid"], second["uuid"]])
    sys.stdin.read()
else:
    result("stub fg", [first["uuid"]])
    sys.stdin.read()
    note("ended", time.time())
PY
printf '#!/nonexistent/interpreter\n' > "$W/bad/claude"
printf '#!/bin/sh\necho boom >&2\nexit 3\n' > "$W/fail/claude"
printf '#!/bin/sh\nseq -f line-%%.0f 1 20000 >&2\necho boom >&2\nexit 3\n' > "$W/loud/claude"
chmod +x "$W/stub/claude" "$W/bad/claude" "$W/fail/claude" "$W/loud/claude"
export PATH="$W/stub:$PATH"
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq -- "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
die() { echo "FAIL $1"; echo "$2" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R")
start() {   # start LOG: an eca -> P, its folder
  local n i
  n=$(aos req "$R" kernel exec --log "$1" "$H/src/eca-claude" 2>&1) || die exec "$n"
  P=$R/kernel/procs/$n
  for i in $(seq 100); do A status >/dev/null && break; sleep 0.1; done
}
A() { aos req "$P" agent "$@" </dev/null 2>&1; }
alive() { [ -n "$1" ] && [ -e "/proc/$1/stat" ] && ! grep -q '^State:[[:space:]]*Z' "/proc/$1/status" 2>/dev/null; }
gone_within() {   # gone_within SECONDS PID...: yes when none of them is alive by then, else the ones left
  local n=$(($1 * 10)) i p left; shift
  for i in $(seq "$n"); do
    left=; for p in "$@"; do alive "$p" && left="$left $p"; done
    [ -z "$left" ] && { echo yes; return; }
    sleep 0.1
  done
  echo "left:$left"
}
keepers() { pgrep -f "$H/lib/agent/eca/eca-llm _keep" | tr '\n' ' '; }
no_keeper() {   # none within 3 s -> yes, else their pids
  local i
  for i in $(seq 30); do [ -z "$(keepers)" ] && { echo yes; return; }; sleep 0.1; done
  keepers
}
cmd_of() { tr '\0' ' ' < "/proc/$1/cmdline" 2>/dev/null; }
up() { awk '/^PPid:/ {print $2}' "/proc/$1/status" 2>/dev/null; }
hang() {   # an ask that hangs in the CLI -> ASK; CLI, CHILD, KEEPER ('' none), AGENT (the first parent that is no eca-run and no eca-llm)
  local i p
  rm -f "$W/stub/pid" "$W/stub/child"
  aos req "$P" agent ask -t 40 hang </dev/null > "$W/ans" 2>&1 & ASK=$!
  for i in $(seq 100); do [ -e "$W/stub/pid" ] && break; sleep 0.1; done
  CLI=$(cat "$W/stub/pid" 2>/dev/null); CHILD=$(cat "$W/stub/child" 2>/dev/null)
  [ -n "$CLI" ] || die hang-started "$(A status; cat "$W/ans")"
  KEEPER=; p=$(up "$CLI")
  case "$(cmd_of "$p")" in *"/eca-run "*) p=$(up "$p");; esac      # aos-eca-run, in front of every CLI
  case "$(cmd_of "$p")" in *"eca-llm _keep "*) KEEPER=$p;; esac
  while case "$(cmd_of "$p")" in *eca-llm*) true;; *) false;; esac; do p=$(up "$p"); done
  AGENT=$p
}

# a normal round: the reply, and nothing left behind; the agent's read of eca-llm is not held open
start eca.log
chk round-answer '^stub fg$' "$(A ask -t 30 fg)"
now=$(date +%s.%N)
chk round-over-within-1s '^yes$' "$(awk -v a="$(cat "$W/stub/ended")" -v b="$now" 'BEGIN { print (b - a < 1) ? "yes" : "no " b - a }')"
chk round-no-keeper '^yes$' "$(no_keeper)"
chk round-no-folder '^none$' "$(ls -d "$P/eca/interject" 2>/dev/null || echo none)"

# a sentence said during the turn joins it, also when the CLI ends right after taking it in
rm -f "$W/stub/pid"
aos req "$P" agent ask -t 30 join </dev/null > "$W/ans" 2>&1 & ASK=$!
for i in $(seq 100); do [ -e "$W/stub/pid" ] && break; sleep 0.1; done
A say extra-words >/dev/null
wait $ASK
chk join-answer 'stub joined .*extra-words' "$(cat "$W/ans")"
chk join-once '^idle 0$' "$(sleep 1; echo "$(A status | head -1) $(A status | grep -c '^pending:')")"
chk join-one-entry '^1$' "$(A history ls -a | grep -c '^[^ ].*user.*extra-words')"

# cancel: the CLI, its child in a session of its own and the keeper end
hang
chk record-is-there '"keeper": \['"${KEEPER:-none}"',' "$(cat "$P/eca/interject/cli" 2>&1)"
chk keeper-own-session "^${KEEPER:-none}\$" "$(ps -o sid= -p "${KEEPER:-0}" | tr -d ' ')"
chk keeper-stdio-null '^/dev/null /dev/null /dev/null$' "$(for f in 0 1 2; do readlink "/proc/${KEEPER:-none}/fd/$f"; done | tr '\n' ' ' | sed 's/ $//')"
A ctl cancel >/dev/null
chk cancel-gone '^yes$' "$(gone_within 5 "$CLI" "$CHILD")"
chk cancel-no-keeper '^yes$' "$(no_keeper)"
wait $ASK

# the llm time limit: the same
A llm timeout 3 >/dev/null
hang
chk limit-gone '^yes$' "$(gone_within 8 "$CLI" "$CHILD")"
chk limit-no-keeper '^yes$' "$(no_keeper)"
wait $ASK
A llm timeout 600 >/dev/null

# the keeper killed -9 in a turn: the CLI ends, the call fails and says why
start eca2.log
hang
if [ -n "$KEEPER" ]; then
  kill -9 "$KEEPER"
  chk killed-keeper-cli-gone '^yes$' "$(gone_within 5 "$CLI" "$CHILD")"
  wait $ASK
  chk killed-keeper-reason 'the CLI ended before it answered: its keeper process is gone' "$(cat "$W/ans"; A status)"
else
  chk killed-keeper-cli-gone '^yes$' 'no keeper'
  A ctl cancel >/dev/null; wait $ASK
fi

# the calling eca-llm alone killed -9: the keeper ends the CLI and itself
start eca4.log
hang
if [ -n "$KEEPER" ]; then
  kill -9 "$(up "$KEEPER")"
  chk killed-llm-gone '^yes$' "$(gone_within 3 "$CLI" "$CHILD")"
else
  chk killed-llm-gone '^yes$' 'no keeper'
  A ctl cancel >/dev/null
fi
chk killed-llm-no-keeper '^yes$' "$(no_keeper)"
wait $ASK

# the agent killed -9: the CLI, its child and the keeper end by themselves
start eca3.log
hang
kill -9 "$AGENT"
chk killed-agent-gone '^yes$' "$(gone_within 3 "$CLI" "$CHILD")"
chk killed-agent-no-keeper '^yes$' "$(no_keeper)"
for p in "$CLI" "$CHILD"; do alive "$p" && kill -9 "$p"; done
kill "$ASK" 2>/dev/null; wait $ASK

# eca-llm by hand: a CLI that cannot be started or fails at its start is told as ever
ROUND='{"round":[{"id":"m1","text":"fg"}]}'
X=$W/x; mkdir -p "$X/eca"
llm() { printf '%s' "$ROUND" | AOS_AGENT_SELF="$X" "$H/lib/agent/eca/eca-llm" claude "$@" 2>&1; echo "rc=$?"; }
PY=$(command -v python3)      # PATH is the bad folder alone: the search for claude must not go on to another one
got=$(printf '%s' "$ROUND" | PATH="$W/bad" AOS_AGENT_SELF="$X" "$PY" "$H/lib/agent/eca/eca-llm" claude 2>&1; echo "rc=$?")
got=$(printf '%s' "$got" | tr '\n' ' '; echo ' ')
chk cannot-start "^error: eca-llm: claude exited 127: .*No such file or directory rc=1 \$" "$got"      # by aos-eca-run in front of it
got=$(PATH="$W/fail:$PATH" llm | tr '\n' ' ')
chk fails-at-start '^error: eca-llm: claude exited 3: boom rc=1 $' "$got"
got=$(PATH="$W/loud:$PATH" llm | tr '\n' ' ')
chk fails-loudly '^error: eca-llm: claude exited 3: line-19994 \| .* \| line-20000 \| boom rc=1 $' "$got"

# a record whose keeper is gone and whose CLI still runs: ended before the next call's CLI, with a line in X/log
rm -rf "$X"; mkdir -p "$X/eca/interject"; : > "$X/log"
sleep 60 & OLD=$!
printf '{"keeper": [999999999, "1"], "cli": [%s, "%s"], "agent": null}' "$OLD" "$(awk '{print $22}' "/proc/$OLD/stat")" > "$X/eca/interject/cli"
chk stale-answer '"text": "stub fg".*rc=0' "$(llm | tr '\n' ' ')"
chk stale-cli-ended '^yes$' "$(gone_within 3 "$OLD")"
chk stale-logged 'a CLI of an earlier call was still there' "$(cat "$X/log" 2>&1)"
kill "$OLD" 2>/dev/null

# the eca kernel's refusal of a slot comes through the keeper
n=$(aos req "$R" kernel exec --name eca-kernel --log k.log "$H/src/eca-kernel" 2>&1) || die exec-kernel "$n"
K=$R/kernel/procs/eca-kernel
for i in $(seq 100); do aos req "$K" eca-kernel queue >/dev/null 2>&1 && break; sleep 0.1; done
echo '[{"cost": "running", "cli": "claude", "who": "all", "per": "now", "max": 0, "then": "refuse"}]' > "$K/eca-kernel/limits.json"
chk no-slot '^error: eca-llm: no eca slot: .* rc=1 $' "$(llm --eca-kernel "$K" | tr '\n' ' ')"
finish
