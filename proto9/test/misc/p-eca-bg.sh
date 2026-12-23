#!/usr/bin/env bash
# p-eca-bg.sh: checks that agent status of an eca off screen says when only background work is left after its answer, or a turn of the CLI's own runs.
# Boots a root of its own at <work>/r and starts src/eca-claude with a stub `claude` first on PATH (stream-json; never a real CLI).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-bg "$1" "$2"
rm -rf "$W"; mkdir -p "$W/stub"; W=$(realpath "$W")
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
cat > "$W/stub/claude" <<'PY'
#!/usr/bin/env python3
# stub claude. "bg": a task and an ambient one, a result, a subagent's event and a replay; 4 s later the set emptied and one
# more turn. "flaky": exit 1 the first time, then as "bg" with its result 2 s late. "many": four tasks, a result; a turn of
# its own 3 s later while they live, then 3 s idle, then the set emptied. "fg": no task.
import json, os, re, sys, threading, time

FLAG = os.path.join(os.path.dirname(os.path.realpath(__file__)), "failed-once")


def say(**ev):
    print(json.dumps(ev), flush=True)


def tasks(ts):
    say(type="system", subtype="background_tasks_changed", tasks=ts)


def result(text, us):
    say(type="result", subtype="success", is_error=False, result=text, num_turns=1,
        usage={"input_tokens": 5, "output_tokens": 2}, user_message_uuids=us)


def task(i, kind, what, **more):
    return dict(task_id=i, task_type=kind, description=what, **more)


def main_event():
    say(type="assistant", parent_tool_use_id=None, message={"role": "assistant", "content": []})


def later(mode):
    if mode == "bg":
        time.sleep(4)
        tasks([])
        main_event()
        result("stub done", [])
    else:
        time.sleep(3)
        main_event()
        time.sleep(3)
        result("stub woke", [])
        time.sleep(3)
        tasks([])


mode, work = "fg", []
for line in sys.stdin:
    m = json.loads(line)
    words = re.findall(r"\b(bg|many|fg|flaky)\b", json.dumps(m["message"]["content"]))
    mode = words[-1] if words else mode
    if mode == "flaky":
        if not os.path.exists(FLAG):
            open(FLAG, "w").close()
            sys.exit("boom")
        mode = "bg"
        time.sleep(2)
    if mode == "bg":
        tasks([task("t1", "local_bash", "sleep\n  45 " + "x" * 100), task("t2", "monitor", "ambient one", ambient=True)])
    elif mode == "many":
        tasks([task("t%d" % i, "local_agent", "job%d" % i) for i in range(1, 5)])
    result("stub " + mode, [m["uuid"]])
    if mode == "bg":
        say(type="assistant", parent_tool_use_id="toolu_1", message={"role": "assistant", "content": []})
        say(type="user", isReplay=True, uuid=m["uuid"], parent_tool_use_id=None, message=m["message"])
    if mode != "fg":
        work.append(threading.Thread(target=later, args=(mode,)))
        work[-1].start()
for t in work:
    t.join()
PY
chmod +x "$W/stub/claude"
export PATH="$W/stub:$PATH"
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq -- "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
die() { echo "FAIL $1"; echo "$2" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R")
start() {   # start LOG [kernel exec flags]: an eca -> P, its folder
  local log=$1 n i; shift
  n=$(aos req "$R" kernel exec "$@" --log "$log" "$H/src/eca-claude" 2>&1) || die exec "$n"
  P=$R/kernel/procs/$n
  for i in $(seq 100); do aos req "$P" agent status >/dev/null 2>&1 && break; sleep 0.1; done
}
A() { aos req "$P" agent "$@" </dev/null 2>&1; }
bgs() { printf '%s\n' "$1" | grep '^background:'; }
until_bg() {   # until_bg yes|no: the first status that has (has not) a background: line -> S; 10 s at most
  local i
  for i in $(seq 100); do
    S=$(A status)
    if [ -n "$(bgs "$S")" ]; then [ "$1" = yes ] && return; else [ "$1" = no ] && return; fi
    sleep 0.1
  done
}
STAMP='[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z'
what="sleep 45 $(printf 'x%.0s' $(seq 71))"       # one line, 80 characters

start eca.log
chk bg-answer '^stub bg$' "$(A ask -t 30 bg)"
until_bg yes
chk bg-one-line '^1$' "$(bgs "$S" | wc -l)"
chk bg-line "^background: only background work left since $STAMP: 1 \\(local_bash $what\\)\$" "$(bgs "$S")"
chk bg-idle '^idle$' "$(printf '%s\n' "$S" | head -1)"
chk bg-no-round-line '^none$' "$(printf '%s\n' "$S" | grep '^round:' || echo none)"
first=$(bgs "$S")
sleep 1.5
chk bg-since-stays '^same$' "$([ "$(bgs "$(A status)")" = "$first" ] && echo same || A status)"
until_bg no
S=$(A status)
chk bg-gone-after '^idle none$' "$(printf '%s' "$S" | head -1) $(bgs "$S" || echo none)"
for i in $(seq 50); do A history ls -a | grep -q 'stub done' && break; sleep 0.1; done
chk bg-own-turn-kept 'assistant.*stub done' "$(A history ls -a)"

A ask -t 30 fg > "$W/ans" & ASK=$!
seen=none
for i in $(seq 100); do
  S=$(A status); [ -n "$(bgs "$S")" ] && seen=$S
  [ "$(printf '%s\n' "$S" | head -1)" = busy ] && : > "$W/fg-busy"
  kill -0 $ASK 2>/dev/null || break
  sleep 0.1
done
wait $ASK
chk fg-was-watched '^yes$' "$([ -e "$W/fg-busy" ] && echo yes || echo no)"
chk fg-never '^none$' "$seen"
chk fg-answer '^stub fg$' "$(cat "$W/ans")"

# a round stopped by a failed call, put back by ctl retry: no sentence joins it; the line shows once it is answered
chk flaky-fails 'llm failed' "$(A ask -t 30 flaky)"
chk flaky-stopped '^waiting:' "$(A status | grep '^waiting:')"
A ctl retry >/dev/null; chk retry-rc '^0$' "$?"
sleep 0.8
chk retry-busy '^busy$' "$(A status | head -1)"
A say fg >/dev/null
sleep 0.5
chk retry-nothing-offered '^none$' "$(ls "$P"/eca/interject/*.json 2>/dev/null || echo none)"
for i in $(seq 100); do A history ls -a | grep -q 'stub fg.*' && [ "$(A history ls -a | grep -c 'assistant.*stub fg')" -ge 2 ] && break; sleep 0.1; done
chk retry-answer 'assistant.*stub bg' "$(A history ls -a)"
for i in $(seq 150); do S=$(A status); [ "$(printf '%s\n' "$S" | head -1)" = idle ] && [ -z "$(bgs "$S")" ] && break; sleep 0.1; done
chk retry-gone-after '^idle none$' "$(printf '%s\n' "$S" | head -1) $(bgs "$S" || echo none)"

start eca2.log --env 'AOS_ECA_BACKGROUND_TEXT=waiting on jobs'
chk many-answer '^stub many$' "$(A ask -t 40 many)"
until_bg yes
chk env-words "^background: waiting on jobs since $STAMP: 4 \\(local_agent job1; local_agent job2; local_agent job3; and 1 more\\)\$" "$(bgs "$S")"
first=$(bgs "$S")
for i in $(seq 100); do S=$(A status); case "$(bgs "$S")" in *'own since'*) break;; esac; sleep 0.1; done
chk turn-runs-own-line "^idle background: a turn of the CLI's own since $STAMP: 4 " "$(printf '%s\n' "$S" | head -1) $(bgs "$S")"
for i in $(seq 100); do S=$(A status); case "$(bgs "$S")" in *'waiting on jobs'*) break;; esac; sleep 0.1; done
chk idle-again-line "^background: waiting on jobs since $STAMP: 4 " "$(bgs "$S")"
chk idle-again-new-since '^new$' "$([ "$(bgs "$S")" != "$first" ] && echo new || echo same)"
chk many-woke-kept 'assistant.*stub woke' "$(A history ls -a)"
until_bg no
chk many-gone-after '^none$' "$(bgs "$(A status)" || echo none)"
finish
