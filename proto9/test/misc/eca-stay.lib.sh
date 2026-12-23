# eca-stay.lib.sh: what p-eca-stay.sh and p-eca-stay2.sh share: the stub `claude` of a CLI that stays (never a real CLI), a booted root and the helpers.
# Source it after decl/lib.sh's init. The stub: a word kw-<name> in a message says what it does with it (below); the file
# ctl.<proc> makes it act between messages; log.<proc> records its starts and ends. It exits 99 when another stub of the
# same agent is alive.
rm -rf "$W"; mkdir -p "$W/stub"; W=$(realpath "$W")
R=$W/r
S=$W/stub
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
cat > "$W/stub/claude" <<'PY'
#!/usr/bin/env python3
# stub claude. kw-bg: a background task from now on. kw-late: the task is told 0.2 s after the result. kw-race: the task
# ends 0 to 50 ms after the result. kw-slow: the answer 2 s later. kw-hang: no answer. kw-loud: 100 KB on stderr first.
# kw-linger: 30 s more after stdin's end. kw-slowend: 1 s more after stdin's end. ctl: done T | own T | fail T | start | end T | exit.
import json, os, random, re, sys, threading, time

D = os.path.dirname(os.path.realpath(__file__))
N = os.path.basename(os.environ.get("AOS_AGENT_SELF", "none"))
ME = os.getpid()
C = threading.Condition(threading.RLock())
state = {"tasks": False, "turn": False, "linger": 0}


def log(*words):
    with open(os.path.join(D, "log." + N), "a") as fh:
        fh.write(" ".join(str(w) for w in words) + "\n")


def say(**ev):
    with C:
        print(json.dumps(ev), flush=True)


def tasks(on):
    state["tasks"] = on
    say(type="system", subtype="background_tasks_changed",
        tasks=[{"task_id": "t1", "task_type": "local_bash", "description": "make all"}] if on else [])


def result(text, us, error=False):
    say(type="result", subtype="success", is_error=error, result=text, num_turns=1,
        usage={"input_tokens": 5, "output_tokens": 2}, user_message_uuids=us)


def begin():
    say(type="system", subtype="init")
    say(type="assistant", parent_tool_use_id=None, message={"role": "assistant", "content": []})


def control():
    path = os.path.join(D, "ctl." + N)
    while True:
        time.sleep(0.02)
        try:
            with open(path) as fh:
                cmd, _, text = fh.read().strip().partition(" ")
            os.remove(path)
        except OSError:
            continue
        if cmd == "exit":
            os._exit(3)
        with C:
            if cmd == "done":
                tasks(False)
            if cmd in ("done", "own", "fail"):
                begin()
                result(text, [], cmd == "fail")
            elif cmd == "start":
                state["turn"] = True
                tasks(False)
                begin()
            elif cmd == "end":
                result(text, [])
                state["turn"] = False
            log("CTL", ME, cmd)
            C.notify_all()


alive = os.path.join(D, "alive." + N)
try:
    with open(alive) as fh:
        other = int(fh.read())
    with open("/proc/%d/stat" % other) as fh:
        running = fh.read().rsplit(")", 1)[1].split()[0] != "Z"
    with open("/proc/%d/cmdline" % other, "rb") as fh:
        running = running and b"stub/claude" in fh.read()
except (OSError, ValueError):
    running = False
if running:
    log("BOTH", ME, other)
    sys.exit(99)
with open(alive, "w") as fh:
    fh.write(str(ME))
log("START", ME, json.dumps(sys.argv[1:])[:3000])
if "--input-format" not in sys.argv:
    words = sys.stdin.read()
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "one-shot pid %d" % ME,
                      "num_turns": 1, "usage": {"input_tokens": 1, "output_tokens": 1}}))
    sys.exit(0)
threading.Thread(target=control, daemon=True).start()
for line in sys.stdin:
    m = json.loads(line)
    kw = re.findall(r"kw-([a-z]+)", json.dumps(m["message"]["content"]))
    log("IN", ME, " ".join(kw))
    with C:
        if state["turn"]:      # queued: taken in once the turn of its own is over
            while state["turn"]:
                C.wait()
            begin()
    say(type="user", isReplay=True, uuid=m["uuid"], parent_tool_use_id=None, message=m["message"])
    if "hang" in kw:
        continue
    if "slow" in kw:
        time.sleep(2)
    if "loud" in kw:
        sys.stderr.write("noise " * 17000 + "\n")
        sys.stderr.flush()
    if "bg" in kw or "race" in kw:
        tasks(True)
    state["linger"] = 30 if "linger" in kw else 1 if "slowend" in kw else 0
    result(" ".join(["ans"] + kw + ["pid", str(ME)]), [m["uuid"]])
    if "late" in kw:
        time.sleep(0.2)
        tasks(True)
    if "race" in kw:
        threading.Timer(random.random() * 0.05, tasks, (False,)).start()
log("EOF", ME)
time.sleep(state["linger"])
while state["tasks"] or state["turn"]:
    time.sleep(0.02)
time.sleep(0.05)
log("END", ME)
PY
chmod +x "$W/stub/claude"
printf '#!/bin/sh\ncat >> "%s/events"\necho >> "%s/events"\n' "$W" "$W" > "$W/rec"; chmod +x "$W/rec"
export PATH="$W/stub:$PATH"
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq -- "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
die() { echo "FAIL $1"; echo "$2" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R")
start() {   # start LOG [kernel exec flags]: an eca -> P, its folder; N, its name
  local log=$1 i; shift
  N=$(aos req "$R" kernel exec "$@" --log "$log" "$H/src/eca-claude" 2>&1) || die exec "$N"
  P=$R/kernel/procs/$N
  for i in $(seq 100); do A status >/dev/null && break; sleep 0.1; done
  for i in $(seq 100); do [ -e "$P/eca/agent-proc.json" ] && break; sleep 0.1; done
}
stop() { aos req "$P" ctl stop </dev/null >/dev/null 2>&1; local i; for i in $(seq 100); do A status >/dev/null || break; sleep 0.1; done; }
A() { aos req "$P" agent "$@" </dev/null 2>&1; }
E() { aos req "$P" eca "$@" </dev/null 2>&1; echo "rc=$?"; }
AR() { A "$@"; echo "rc=$?"; }
ask() { A ask -t 40 "$@"; }
one() { tr '\n' ' '; }
ms() { echo $(($(date +%s%N) / 1000000)); }
line1() { A status | head -1; }
bgl() { A status | grep '^background:' || echo none; }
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
upto() {   # upto SECONDS CMD...: poll until CMD succeeds -> yes | no
  local n=$(($1 * 10)) i; shift
  for i in $(seq "$n"); do "$@" >/dev/null 2>&1 && { echo yes; return; }; sleep 0.1; done
  echo no
}
folder() { [ -d "$P/eca/interject" ] && echo there || echo none; }
nofolder() { [ ! -e "$P/eca/interject" ]; }
starts() { grep -c '^START' "$S/log.$N" 2>/dev/null || true; }
clipid() { awk '/^START/ {p = $2} END {print p}' "$S/log.$N" 2>/dev/null; }
keeper() { sed -n 's/.*"keeper": \[\([0-9]*\),.*/\1/p' "$P/eca/interject/cli" 2>/dev/null; }
ctl() { printf '%s' "$*" > "$S/ctl.$N.tmp" && mv "$S/ctl.$N.tmp" "$S/ctl.$N"; }
logged() { grep -h -- "$1" "$P/log" 2>/dev/null | tail -1; }      # every eca here is started with --log log: X/log
hist() { A history ls -a; }
entries() { hist | grep -c -- "$1" || true; }
usage_of() { grep -c "\"kind\": \"$1\"" "$P/eca/usage.jsonl" 2>/dev/null || true; }
events() { cat "$W/events" 2>/dev/null | grep -c -- "$1" || true; }
STAMP='[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z'
