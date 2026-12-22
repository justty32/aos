#!/usr/bin/env bash
# Checks the phases of an agent round and the acceptance time of a queued message.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init round "$1" "$2"
mkdir -p "$W/work" || exit 1
R=$W/r
A=$R/kernel/procs/a1
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT

bad_setup() {
  fail=$((fail+1)); echo "FAIL $1"
  sed 's/^/  | /' "$W/setup"
  finish
  exit 1
}

ready() {
  local until=$((SECONDS + 10))
  while (( SECONDS < until )); do
    timeout 1 aos req "$A" agent status >"$W/setup" 2>&1 && return 0
    sleep 0.1
  done
  return 1
}

cat >"$W/round-model" <<'PY' || bad_setup write-model
#!/usr/bin/env python3
# Makes one call to the fixture tool before answering the first ask.
import json
import sys
import time

req = json.load(sys.stdin)
first = req['round'][0]['text'] == 'first ask'
if first:
    time.sleep(3)
if first and req['history'][-1]['role'] == 'user':
    reply = {'text': '', 'calls': [{'id': 'c1', 'name': 'round_tool', 'args': {}}]}
elif first and req['history'][-1].get('text', '').strip() == 'tool done':
    reply = {'text': 'first answer'}
else:
    reply = {'text': 'second answer' if not first else 'tool failed'}
print(json.dumps(reply))
PY
cat >"$W/round-tool" <<'SH' || bad_setup write-tool
#!/bin/sh
# Holds the tool phase open until the observer has read it.
if [ "${1:-}" = tooldef ]; then
  printf '%s\n' '{"name":"round_tool","description":"Wait for the round test observer.","inputSchema":{"type":"object"}}'
  exit 0
fi
n=0
while [ ! -f release-tool ] && [ "$n" -lt 200 ]; do
  sleep 0.05
  n=$((n+1))
done
[ -f release-tool ] || exit 1
printf '%s\n' 'tool done'
SH
chmod +x "$W/round-model" "$W/round-tool" >"$W/setup" 2>&1 || bad_setup chmod
aos-boot "$R" >"$W/setup" 2>&1 || bad_setup boot
aos req "$R" kernel exec --name a1 --cwd "$W/work" "$H/src/fsm-text" >"$W/setup" 2>&1 || bad_setup exec-a1
ready || bad_setup agent-status
aos req "$A" agent tools add "$W/round-tool" >"$W/setup" 2>&1 || bad_setup tool-add
aos req "$A" agent llm set "$W/round-model" >"$W/setup" 2>&1 || bad_setup llm-set
printf '#!/bin/sh\nexit 0\n' >"$W/gate" && chmod +x "$W/gate" || bad_setup write-gate
LLM_LIMIT=20
TOOL_LIMIT=300
aos req "$A" agent llm timeout "$LLM_LIMIT" >"$W/setup" 2>&1 || bad_setup llm-timeout

phase() {
  python3 -I - "$A" "$@" <<'PY'
from datetime import datetime
import re
import subprocess
import sys
import time

agent, budget, ids, phase, step, limit = sys.argv[1:]
stamp = r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z'
pattern = rf'round: ({ids}) {re.escape(phase)} since ({stamp}) step {step} deadline ({stamp})'
until = time.monotonic() + float(budget)
last = ''
while time.monotonic() < until:
    try:
        out = subprocess.run(['aos', 'req', agent, 'agent', 'status'], capture_output=True, text=True,
                             timeout=min(1, max(0.001, until - time.monotonic())))
    except subprocess.TimeoutExpired:
        continue
    last = out.stdout or out.stderr
    if out.returncode == 0:
        lines = last.splitlines()
        match = re.fullmatch(pattern, lines[1]) if len(lines) > 1 else None
        if match and lines[0] == 'busy' and sum(x.startswith('round:') for x in lines) == 1:
            delta = datetime.fromisoformat(match[3]) - datetime.fromisoformat(match[2])
            if delta.total_seconds() != int(limit):
                sys.exit(f'{phase}: expected a {limit} s deadline, got {match[0]}')
            print(match[1])
            sys.exit(0)
    time.sleep(0.05)
sys.exit(f'expected {phase} step {step}; last status: {last!r}')
PY
}

inbox_at() {
  python3 -I - "$A" <<'PY'
import json
import re
import subprocess
import sys
import time

agent = sys.argv[1]
for _ in range(30):
    # The status request saves the inbox even while an ask is waiting for its answer.
    try:
        subprocess.run(['aos', 'req', agent, 'agent', 'status'], capture_output=True, timeout=0.5, check=True)
        with open(agent + '/agent/save.json', encoding='utf-8') as f:
            saved = json.load(f)
    except (OSError, ValueError, subprocess.SubprocessError):
        time.sleep(0.05)
        continue
    for entry in saved['inbox']:
        if entry.get('text') == 'second ask' and entry.get('queue') is True:
            stamp = entry.get('at')
            assert isinstance(stamp, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', stamp), entry
            print('ok')
            sys.exit(0)
    time.sleep(0.05)
sys.exit('second ask was not saved in the inbox')
PY
}

status_after_answers() {
  local output
  output=$(timeout 2 aos req "$A" agent status) || return 1
  if [[ ${output%%$'\n'*} != idle ]] || grep -q '^round:' <<<"$output"; then
    printf '%s\n' "$output"
    return 1
  fi
}

timeout 25 aos req "$A" agent ask --queue -t 23 'first ask' >"$W/first" 2>"$W/first.err" &
first=$!
ids=$(phase 2 'm[0-9]+' llm 1 "$LLM_LIMIT" 2>"$W/setup") || bad_setup first-llm-phase
pass=$((pass+1)); echo 'PASS first-llm-phase'

timeout 25 aos req "$A" agent ask --queue -t 23 'second ask' >"$W/second" 2>"$W/second.err" &
second=$!
t tool-phase 0 "$ids" '' phase 5 "$ids" 'tool round_tool' 2 "$TOOL_LIMIT"
t queued-at 0 ok '' inbox_at
: >"$W/work/release-tool" || bad_setup release-tool
t second-llm-phase 0 "$ids" '' phase 2 "$ids" llm 3 "$LLM_LIMIT"

wait "$first"; first_rc=$?
wait "$second"; second_rc=$?
for which in first second; do
  rc_var=${which}_rc
  if [[ ${!rc_var} == 0 && $(cat "$W/$which") == "$which answer" && ! -s $W/$which.err ]]; then
    pass=$((pass+1)); echo "PASS $which-answer"
  else
    fail=$((fail+1)); echo "FAIL $which-answer"
    printf '  exit %s\n' "${!rc_var}"
    sed 's/^/  | /' "$W/$which" "$W/$which.err"
  fi
done
t no-round-after-answers 0 '' '' status_after_answers

# A gate before the tool has a phase of its own; once it lets the tool through, the round is in the tool again.
rm -f "$W/work/release-tool"
aos req "$A" agent hook before_tool add -b --name gate "$W/gate" >"$W/setup" 2>&1 || bad_setup hook-add
timeout 25 aos req "$A" agent ask --queue -t 23 'first ask' >"$W/gated" 2>&1 &
gated=$!
t gated-tool-phase 0 ok '' eval 'phase 6 "m[0-9]+" "tool round_tool" 4 "$TOOL_LIMIT" >/dev/null && echo ok'
: >"$W/work/release-tool" || bad_setup release-gated-tool
wait "$gated"

# A reply with none of the fields of a reply is not an empty answer.
cat >"$W/no-text" <<'SH' && chmod +x "$W/no-text" || bad_setup write-no-text
#!/bin/sh
cat >/dev/null
echo '{"te***t": "hello"}'
SH
aos req "$A" agent llm set "$W/no-text" >"$W/setup" 2>&1 || bad_setup llm-no-text
no_text() {
  local out rc
  out=$(timeout 10 aos req "$A" agent ask --queue -t 5 'third ask' 2>&1); rc=$?
  [[ $rc != 0 && $out = *'llm reply is not'* ]] || { printf 'exit %s: %s\n' "$rc" "$out"; return 1; }
}
t reply-without-text-fails 0 '' '' no_text
cut_shorter() {   # history ls: a line over 200 characters is cut to 200 and "...", unless that is no shorter: then it is whole
  local n
  for n in 200 202 203 204; do
    printf "%0${n}d" 0 | aos req "$A" agent history append >/dev/null || { echo "append: exit $?"; return 1; }
  done
  [[ $(aos req "$A" agent history ls -n 4 | awk -F'\t' '{print length($3), ($3 ~ /\.\.\.$/)}' | xargs) = '200 0 202 0 203 0 203 1' ]] ||
    { aos req "$A" agent history ls -n 4; return 1; }
}
t history-cut-is-shorter 0 '' '' cut_shorter
finish
