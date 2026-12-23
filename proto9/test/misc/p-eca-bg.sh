#!/usr/bin/env bash
# p-eca-bg.sh: checks that agent status of an eca off screen says when only background work is left of a round's call, and stops saying it.
# Boots a root of its own at <work>/r and starts src/eca-claude with a stub `claude` first on PATH (stream-json; never a real CLI).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-bg "$1" "$2"
rm -rf "$W"; mkdir -p "$W/stub"; W=$(realpath "$W")
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
cat > "$W/stub/claude" <<'PY'
#!/usr/bin/env python3
# stub claude. "bg": a task and an ambient one, a result, a subagent's event and a replay; after stdin's end 4 s, then the set
# emptied and one more turn. "flaky": exit 1 the first time, then as "bg". "many": four tasks, a result; a turn of its own 3 s later while they live, then idle again. "fg": no task.
import json, os, re, sys, time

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


mode = "fg"
for line in sys.stdin:
    m = json.loads(line)
    words = re.findall(r"\b(bg|many|fg|flaky)\b", json.dumps(m["message"]["content"]))
    mode = words[-1] if words else mode
    if mode == "flaky":
        if not os.path.exists(FLAG):
            open(FLAG, "w").close()
            sys.exit("boom")
        mode = "bg"
    if mode == "bg":
        tasks([task("t1", "local_bash", "sleep\n  45 " + "x" * 100), task("t2", "monitor", "ambient one", ambient=True)])
    elif mode == "many":
        tasks([task("t%d" % i, "local_agent", "job%d" % i) for i in range(1, 5)])
    result("stub " + mode, [m["uuid"]])
    if mode == "bg":
        say(type="assistant", parent_tool_use_id="toolu_1", message={"role": "assistant", "content": []})
        say(type="user", isReplay=True, uuid=m["uuid"], parent_tool_use_id=None, message=m["message"])
if mode == "bg":
    time.sleep(4)
    tasks([])
    main_event()
    result("stub done", [])
elif mode == "many":
    time.sleep(3)
    main_event()
    time.sleep(3)
    result("stub woke", [])
    time.sleep(3)
    tasks([])
else:
    time.sleep(2)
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
A ask -t 30 bg > "$W/ans" & ASK=$!
until_bg yes
chk bg-one-line '^1$' "$(bgs "$S" | wc -l)"
chk bg-line "^background: only background work left since $STAMP: 1 \\(local_bash $what\\)\$" "$(bgs "$S")"
chk bg-still-busy '^busy$' "$(printf '%s\n' "$S" | head -1)"
chk bg-round-line "^round: m[0-9]+ .* since $STAMP" "$(printf '%s\n' "$S" | grep '^round:')"
first=$(bgs "$S")
sleep 1.5
chk bg-since-stays '^same$' "$([ "$(bgs "$(A status)")" = "$first" ] && echo same || A status)"
wait $ASK
chk bg-answer '^stub bg\|\|stub done\|$' "$(tr '\n' '|' < "$W/ans")"
S=$(A status)
chk bg-gone-after '^idle none$' "$(printf '%s' "$S" | head -1) $(bgs "$S" || echo none)"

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

# a round stopped by a failed call, put back by ctl retry: the line shows there too, and still no sentence joins it
chk flaky-fails 'llm failed' "$(A ask -t 30 flaky)"
chk flaky-stopped '^waiting:' "$(A status | grep '^waiting:')"
A ctl retry >/dev/null; chk retry-rc '^0$' "$?"
until_bg yes
chk retry-line "^background: only background work left since $STAMP: 1 \\(local_bash " "$(bgs "$S")"
chk retry-busy '^busy$' "$(printf '%s\n' "$S" | head -1)"
A say fg >/dev/null
sleep 1
chk retry-nothing-offered '^none$' "$(ls "$P"/eca/interject/*.json 2>/dev/null || echo none)"
for i in $(seq 150); do S=$(A status); [ "$(printf '%s\n' "$S" | head -1)" = idle ] && break; sleep 0.1; done
chk retry-gone-after '^idle none$' "$(printf '%s\n' "$S" | head -1) $(bgs "$S" || echo none)"
chk retry-answer 'stub done' "$(A history ls -a)"

start eca2.log --env 'AOS_ECA_BACKGROUND_TEXT=waiting on jobs'
A ask -t 40 many > "$W/ans" & ASK=$!
until_bg yes
chk env-words "^background: waiting on jobs since $STAMP: 4 \\(local_agent job1; local_agent job2; local_agent job3; and 1 more\\)\$" "$(bgs "$S")"
first=$(bgs "$S")
until_bg no
chk turn-runs-no-line '^busy none$' "$(printf '%s\n' "$S" | head -1) $(bgs "$S" || echo none)"
until_bg yes
chk idle-again-line "^background: waiting on jobs since $STAMP: 4 " "$(bgs "$S")"
chk idle-again-new-since '^new$' "$([ "$(bgs "$S")" != "$first" ] && echo new || echo same)"
wait $ASK
chk many-answer '^stub many\|\|stub woke\|$' "$(tr '\n' '|' < "$W/ans")"
chk many-gone-after '^none$' "$(bgs "$(A status)" || echo none)"
finish
