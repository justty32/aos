#!/bin/sh
# test.sh: tests for can-open with a fake eca-usage (POWER_USAGE_CMD) and a fake /proc tree (--proc-root); nothing real is read or typed.
HERE=$(cd "$(dirname "$0")" && pwd)
T=$(mktemp -d "${TMPDIR:-/tmp}/power-test.XXXXXX") || exit 1
trap 'rm -rf "$T"' EXIT
pass=0; fail=0
CO="python3 $HERE/can-open"

# fake eca-usage: prints $T/usage.out, exits with $T/usage.rc (stderr from $T/usage.err); gets the eca root as $1
cat > "$T/fake-usage" <<'EOF'
#!/bin/sh
echo "$1" > "$(dirname "$0")/usage.arg"
[ -f "$(dirname "$0")/usage.err" ] && cat "$(dirname "$0")/usage.err" >&2
cat "$(dirname "$0")/usage.out"
[ -f "$(dirname "$0")/usage.next" ] && mv "$(dirname "$0")/usage.next" "$(dirname "$0")/usage.out"
exit "$(cat "$(dirname "$0")/usage.rc")"
EOF
chmod +x "$T/fake-usage"
export POWER_USAGE_CMD="$T/fake-usage"

usage() {   # usage <5h pct> <week pct>
    printf '{"at": 1, "windows": [{"title": "Current session", "used_pct": %s, "resets": "12:30pm (Asia/Taipei)"}, {"title": "Current week (all models)", "used_pct": %s, "resets": "Dec 14, 4am (Asia/Taipei)"}, {"title": "Current week (Fable)", "used_pct": 99, "resets": null}]}\n' "$1" "$2" > "$T/usage.out"
    echo 0 > "$T/usage.rc"; rm -f "$T/usage.err"
}
proc() {    # proc <pid> <ppid> <pgrp> <comm> <argv...>
    d=$P/$1; mkdir -p "$d"; printf '%s (%s) S %s %s %s 0\n' "$1" "$4" "$2" "$3" "$3" > "$d/stat"
    echo "$4" > "$d/comm"; rm -f "$d/environ"
    [ -n "${NOENV:-}" ] || printf 'HOME=/h\0%s' "${CFG:+CLAUDE_CONFIG_DIR=$CFG}" > "$d/environ"
    shift 4; : > "$d/cmdline"; for w in "$@"; do printf '%s\0' "$w" >> "$d/cmdline"; done
}
newproc() { P=$T/proc; rm -rf "$P"; mkdir -p "$P"; echo "$1 2 2 1/1 1" > "$P/loadavg"; i=0; while [ $i -lt "$2" ]; do echo "processor : $i" >> "$P/cpuinfo"; i=$((i+1)); done; }
check() {   # check <name> <want exit> <want substring> <args...>
    name=$1; want=$2; sub=$3; shift 3
    out=$($CO --proc-root "$P" "$@" 2>&1); rc=$?
    case "$out" in *"$sub"*) ok=1;; *) ok=0;; esac
    if [ "$rc" = "$want" ] && [ $ok = 1 ]; then pass=$((pass+1)); echo "ok   $name"
    else fail=$((fail+1)); echo "FAIL $name: rc=$rc (want $want) out='$out' (want substring '$sub')"; fi
}

newproc 1.2 16
proc 100 1 100 claude claude -p one
proc 101 100 100 claude claude -p hi          # child of a claude: not counted again
proc 102 1 102 claude /home/x/.local/bin/claude --chrome-native-host   # not an agent
proc 103 1 103 zsh zsh -c ls

usage 31 71
check yes-agent 0 "yes: can open 3 more (5h 31%, week 71%, 1 agents, 0 screens, 0 suites, load 1.2/16)"
check yes-suite 0 "yes: can open 1 more" --what suite
check account-main 0 "yes:" --account main --run-dir /r
[ "$(cat "$T/usage.arg")" = "/r/main/kernel/procs/eca-claude" ] && { pass=$((pass+1)); echo "ok   account main maps to the eca-claude root"; } || { fail=$((fail+1)); echo "FAIL account main root: $(cat "$T/usage.arg")"; }
check account-alt 0 "yes:" --account alt --run-dir /r
[ "$(cat "$T/usage.arg")" = "/r/alt/kernel/procs/eca-claude" ] && { pass=$((pass+1)); echo "ok   account alt maps to the eca-claude root"; } || { fail=$((fail+1)); echo "FAIL account alt root"; }
check account-path 0 "yes:" --account /some/eca
[ "$(cat "$T/usage.arg")" = "/some/eca" ] && { pass=$((pass+1)); echo "ok   account path used as is"; } || { fail=$((fail+1)); echo "FAIL account path"; }

# threshold 1: 5h
usage 85 10
check block-5h 1 "no: 5h window at 85% (resets 12:30pm)"
usage 79 10
check below-5h 0 "yes:"
check flag-5h 1 "5h window at 79%" --max-5h 70
# threshold 2: week
usage 10 95
check block-week 1 "no: week window at 95% (resets Dec 14, 4am)"
usage 10 94
check below-week 0 "yes:"
# threshold 3: agents
usage 10 10
proc 110 1 110 claude claude -p a; proc 111 1 111 claude claude --print b; proc 112 1 112 claude claude -p c
check block-agents 1 "no: 4 agents running (max 4)"
check flag-agents 0 "yes: can open 1 more" --max-agents 5
check agents-not-limiting-suite 0 "yes:" --what suite
# threshold 4: suites (one process group = one suite, however many processes)
newproc 1.2 16
proc 200 1 200 bash bash ./run.sh
proc 201 200 200 python3 python3 /x/test.sh-helper.py
proc 202 200 200 sh sh test.sh
check block-suites 1 "no: 1 test suite(s) running (max 1)" --what suite
proc 203 1 203 python3 python3 -m pytest tests
check two-groups 1 "no: 2 test suite(s) running (max 2)" --what suite --max-suites 2
check flag-suites 0 "yes: can open 1 more" --what suite --max-suites 3
check suites-not-limiting-agent 0 "yes:" --what agent
# threshold 5: load
newproc 16.0 16
check block-load 1 "no: load 16.0 is at or over 16 cores" --what suite
check load-ok-for-agent 0 "yes:" --what agent
newproc 15.9 16
check load-below 0 "yes:" --what suite

# unknown
newproc 1.2 16
proc 100 1 100 claude claude -p x
echo 1 > "$T/usage.rc"; : > "$T/usage.out"; echo "error: no screen open (open one with: aos req x eca open); nothing typed" > "$T/usage.err"
check unknown 3 "unknown: usage not readable (no screen open); 1 agents, 0 screens, 0 suites — decide yourself"
echo 0 > "$T/usage.rc"; echo "garbage" > "$T/usage.out"; rm -f "$T/usage.err"
check unknown-garbage 3 "unknown: usage not readable"
export POWER_USAGE_CMD="/nonexistent/eca-usage"
check unknown-missing-cmd 3 "unknown: usage not readable"
export POWER_USAGE_CMD="$T/fake-usage"
# a "no" from counts does not need usage
for i in 1 2 3 4; do proc 12$i 1 12$i claude claude -p x; done
check no-without-usage 1 "no: 5 agents running (max 4)"

# second round, point 1: a missing window is n/a, not a block and not unknown
printf '{"at": 1, "windows": [{"title": "Current week (all models)", "used_pct": 8, "resets": "Dec 14, 4am (Asia/Taipei)"}, {"title": "Current week (Fable)", "used_pct": 12, "resets": null}]}\n' > "$T/usage.out"
echo 0 > "$T/usage.rc"; rm -f "$T/usage.err"
newproc 1.2 16
check no-5h-window 0 "yes: can open 4 more (5h n/a, week 8%, 0 agents"
printf '{"at": 1, "windows": [{"title": "Current week (all models)", "used_pct": 96, "resets": null}]}\n' > "$T/usage.out"
check no-5h-week-over 1 "no: week window at 96%"
printf '{"at": 1, "windows": [{"title": "Current session", "used_pct": 90, "resets": "1pm"}]}\n' > "$T/usage.out"
check no-week-5h-over 1 "no: 5h window at 90% (resets 1pm)"
printf '{"at": 1, "windows": [{"title": "Current session", "used_pct": 20, "resets": "1pm"}]}\n' > "$T/usage.out"
check no-week-window 0 "yes: can open 4 more (5h 20%, week n/a"
printf '{"at": 1, "windows": [{"title": "Current week (Fable)", "used_pct": 12, "resets": null}]}\n' > "$T/usage.out"
check both-missing 3 "unknown: usage not readable (no 5h or weekly window in the panel)"

# second round, point 2: agents counted per account (CLAUDE_CONFIG_DIR last segment; unset = default account)
usage 10 10
newproc 1.2 16
CFG=; proc 300 1 300 claude claude -p a                   # unset: default account
CFG=/home/x/.claude; proc 301 1 301 claude claude -p b
CFG=/home/x/.claude-alt; proc 302 1 302 claude claude -p c
CFG=/home/x/.claude-alt/; proc 303 1 303 claude claude -p d
CFG=/elsewhere/acct3; proc 304 1 304 claude claude -p e
CFG=; NOENV=1; proc 305 1 305 claude claude -p f; NOENV=         # environ unreadable
check acct-main 0 "yes: can open 2 more (5h 10%, week 10%, 2 agents, 0 screens, 1 unknown-owner, 0 suites" --account main
check acct-alt 0 "yes: can open 2 more (5h 10%, week 10%, 2 agents, 0 screens, 1 unknown-owner" --account alt
check acct-limit-own-only 1 "no: 2 agents running (max 2)" --account alt --max-agents 2
check acct-main-config-dir 0 "yes: can open 3 more (5h 10%, week 10%, 1 agents" --account main --config-dir /q/acct3
check acct-unknown-owner-not-blocking 0 "yes:" --account main --max-agents 3

# second round, point 3: sitting screens are shown, never counted against the limit
newproc 1.2 16
proc 310 1 310 claude claude --dangerously-skip-permissions
proc 311 1 311 claude claude --resume abc
proc 312 1 312 claude claude -p --resume abc        # one-shot with --resume: a non-screen
proc 313 1 313 claude claude --output-format stream-json --resume abc   # print-mode only flag: a non-screen
check screens-listed 0 "yes: can open 2 more (5h 10%, week 10%, 2 agents, 2 screens, 0 suites" --max-agents 4
check screens-do-not-block 0 "2 screens" --max-agents 3
check agents-block-not-screens 1 "no: 2 agents running (max 2)" --max-agents 2

# second round, --watch: two readings S seconds apart -> points per minute
printf '{"at": 1, "windows": [{"title": "Current session", "used_pct": 10, "resets": null}, {"title": "Current week (all models)", "used_pct": 20, "resets": null}]}\n' > "$T/usage.out"
printf '{"at": 2, "windows": [{"title": "Current session", "used_pct": 12, "resets": null}, {"title": "Current week (all models)", "used_pct": 20, "resets": null}]}\n' > "$T/usage.next"
check watch 0 "watch: 5h +" --watch 0.5
rm -f "$T/usage.next"
printf '{"at": 1, "windows": [{"title": "Current session", "used_pct": 10, "resets": null}]}\n' > "$T/usage.out"
printf '{"at": 2, "windows": [{"title": "Current session", "used_pct": 12, "resets": null}]}\n' > "$T/usage.next"
j=$($CO --proc-root "$P" --json --watch 0.5 2>&1)
echo "$j" | python3 -c '
import json, sys
d = json.load(sys.stdin)["watch"]
assert d["five_hour"]["delta_pt"] == 2 and d["five_hour"]["per_min"] > 0 and d["week"] is None, d
' && { pass=$((pass+1)); echo "ok   watch json"; } || { fail=$((fail+1)); echo "FAIL watch json: $j"; }
echo 1 > "$T/usage.rc"; echo "error: no screen open; x" > "$T/usage.err"
check watch-unreadable 3 "watch: not readable (no screen open)" --watch 0.2
echo 0 > "$T/usage.rc"; rm -f "$T/usage.err"

# JSON
usage 40 50
newproc 1.2 16
proc 100 1 100 claude claude -p x
j=$($CO --proc-root "$P" --json --account main 2>&1); rc=$?
echo "$j" | python3 -c '
import json, sys
d = json.load(sys.stdin)
need = {"verdict", "exit", "what", "can_open_more", "reason", "line", "account", "eca_root", "usage", "agents", "screens", "unknown_owner", "other_accounts", "config_dir_base", "watch", "suites", "load1", "cpus", "limits"}
assert need <= set(d), need - set(d)
assert d["verdict"] == "yes" and d["usage"]["five_hour"]["used_pct"] == 40 and d["usage"]["week"]["used_pct"] == 50
assert d["agents"] == 1 and d["cpus"] == 16 and d["limits"]["max_agents"] == 4 and d["can_open_more"] == 3
' && [ $rc = 0 ] && { pass=$((pass+1)); echo "ok   json fields"; } || { fail=$((fail+1)); echo "FAIL json fields: rc=$rc $j"; }
echo 1 > "$T/usage.rc"; echo "error: no screen open; x" > "$T/usage.err"
j=$($CO --proc-root "$P" --json 2>&1); rc=$?
echo "$j" | python3 -c '
import json, sys
d = json.load(sys.stdin)
assert d["verdict"] == "unknown" and d["exit"] == 3 and d["usage"]["readable"] is False and d["usage"]["error"] == "no screen open"
' && [ $rc = 3 ] && { pass=$((pass+1)); echo "ok   json unknown"; } || { fail=$((fail+1)); echo "FAIL json unknown: rc=$rc $j"; }

# third round, point 1: a proc root that is missing or unlistable is unknown, not "0 agents, 0 suites, yes"
usage 10 10
newproc 1.2 16
check proc-root-missing 3 "unknown: process table not readable (cannot read $T/no-such-proc: No such file or directory)" --proc-root "$T/no-such-proc"
: > "$T/a-file"
check proc-root-not-a-dir 3 "unknown: process table not readable (cannot read $T/a-file" --proc-root "$T/a-file" --what suite
j=$($CO --proc-root "$T/no-such-proc" --json 2>&1); rc=$?
echo "$j" | python3 -c '
import json, sys
d = json.load(sys.stdin)
assert d["verdict"] == "unknown" and d["exit"] == 3 and "no-such-proc" in d["proc_error"], d
' && [ $rc = 3 ] && { pass=$((pass+1)); echo "ok   proc-root json"; } || { fail=$((fail+1)); echo "FAIL proc-root json: rc=$rc $j"; }
usage 90 10
check proc-root-missing-but-usage-no 1 "no: 5h window at 90%" --proc-root "$T/no-such-proc"
usage 10 10

# third round, point 2: only a process really running a suite counts (not an editor, pager or grep that names one)
newproc 1.2 16
proc 400 1 400 vim vim test.sh
proc 401 1 401 less less test-x.sh
proc 402 1 402 grep grep -n foo run.sh
proc 403 1 403 sh sh -c "cd /x && ./test.sh"
proc 404 1 404 cat cat run-all.sh
check names-only-not-suites 0 "yes: can open 1 more (5h 10%, week 10%, 0 agents, 0 screens, 0 suites" --what suite
proc 410 1 410 bash bash -x ./run.sh
check bash-option-then-script 1 "no: 1 test suite(s) running (max 1)" --what suite
newproc 1.2 16
proc 411 1 411 test-x.sh ./test-x.sh --all
check argv0-is-the-script 1 "no: 1 test suite(s) running (max 1)" --what suite
newproc 1.2 16
proc 412 1 412 python3 /usr/bin/python3 /usr/bin/pytest -q tests
check python-pytest-script 1 "no: 1 test suite(s) running (max 1)" --what suite
newproc 1.2 16
proc 413 1 413 pytest /usr/bin/pytest tests
check pytest-itself 1 "no: 1 test suite(s) running (max 1)" --what suite
newproc 1.2 16
proc 414 1 414 python3 /usr/bin/python3 -m pytest tests
check python-m-pytest 1 "no: 1 test suite(s) running (max 1)" --what suite
newproc 1.2 16
proc 415 1 415 python3 /usr/bin/python3 -m http.server
proc 416 1 416 python3 /usr/bin/python3 /x/test.sh-helper.py
check python-other-not-suite 0 "0 suites" --what suite

# third round, point 3: on a usage timeout the whole process group of the usage command goes (no grandchild left)
cat > "$T/slow-usage" <<'EOF'
#!/bin/sh
sleep 300 &
echo $! > "$(dirname "$0")/grandchild.pid"
sleep 300
EOF
chmod +x "$T/slow-usage"
newproc 1.2 16
export POWER_USAGE_CMD="$T/slow-usage"
check timeout-reported 3 "unknown: usage not readable (timed out after 1s)" --usage-timeout 1
export POWER_USAGE_CMD="$T/fake-usage"
gp=$(cat "$T/grandchild.pid" 2>/dev/null)
sleep 0.3
if [ -n "$gp" ] && ! kill -0 "$gp" 2>/dev/null; then pass=$((pass+1)); echo "ok   timeout kills the grandchild too"
else fail=$((fail+1)); echo "FAIL timeout left grandchild $gp alive"; [ -n "$gp" ] && kill "$gp" 2>/dev/null; fi

echo "passed $pass, failed $fail"
[ $fail = 0 ]
