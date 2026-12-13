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
    echo "$4" > "$d/comm"; shift 4; : > "$d/cmdline"; for w in "$@"; do printf '%s\0' "$w" >> "$d/cmdline"; done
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
proc 100 1 100 claude claude --dangerously-skip-permissions
proc 101 100 100 claude claude -p hi          # child of a claude: not counted again
proc 102 1 102 claude /home/x/.local/bin/claude --chrome-native-host   # not an agent
proc 103 1 103 zsh zsh -c ls

usage 31 71
check yes-agent 0 "yes: can open 3 more (5h 31%, week 71%, 1 agents, 0 suites, load 1.2/16)"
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
proc 110 1 110 claude claude; proc 111 1 111 claude claude; proc 112 1 112 claude claude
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
proc 100 1 100 claude claude
echo 1 > "$T/usage.rc"; : > "$T/usage.out"; echo "error: no screen open (open one with: aos req x eca open); nothing typed" > "$T/usage.err"
check unknown 3 "unknown: usage not readable (no screen open); agents 1, suites 0 — decide yourself"
echo 0 > "$T/usage.rc"; echo "garbage" > "$T/usage.out"; rm -f "$T/usage.err"
check unknown-garbage 3 "unknown: usage not readable"
export POWER_USAGE_CMD="/nonexistent/eca-usage"
check unknown-missing-cmd 3 "unknown: usage not readable"
export POWER_USAGE_CMD="$T/fake-usage"
# a "no" from counts does not need usage
for i in 1 2 3 4; do proc 12$i 1 12$i claude claude; done
check no-without-usage 1 "no: 5 agents running (max 4)"

# JSON
usage 40 50
newproc 1.2 16
proc 100 1 100 claude claude
j=$($CO --proc-root "$P" --json --account alt 2>&1); rc=$?
echo "$j" | python3 -c '
import json, sys
d = json.load(sys.stdin)
need = {"verdict", "exit", "what", "can_open_more", "reason", "line", "account", "eca_root", "usage", "agents", "suites", "load1", "cpus", "limits"}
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

echo "passed $pass, failed $fail"
[ $fail = 0 ]
