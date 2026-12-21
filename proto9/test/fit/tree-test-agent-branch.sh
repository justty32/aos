# Builds two private fake-only agents (ab-agent, ab-agent2) with a source-start recorder and local test programs.
# Two objects keep each cell short: ab-agent runs hook, hook-tool, park; ab-agent2 runs timeout, ext.
AB_FAKE=$(realpath "$H")/lib/llm/fake-llm
AB_MODEL='$AOS_HOME/lib/llm/fake-llm --model fake'
ab_build() {   # ab_build NAME PREFIX: object NAME, variables PREFIX_ROOT, PREFIX_WORK, PREFIX_SRC, PREFIX_HELP
  local name=$1 pre=$2 root=$R/kernel/procs/$1 work=$W/$1-work started
  local src=$work/src help=$work/helper
  started=$src/agent/hooks/started/notify/ab-started
  need "$name" mkdir -p "${started%/*}" || return 1
  need "$name" test -x "$AB_FAKE" || return 1
  need "$name" cp -a "$H/src/fsm-text/.exec" "$H/src/fsm-text/meta.json" "$src/" || return 1
  # No mail hook or installed tools. Keep compact so top-level changes need no adapter or warning.
  printf '%s\n' '{"ext":["compact"]}' > "$src/agent/meta.json" || return 1
  printf '%s\n' "$AB_MODEL" > "$src/agent/llm" || return 1
  printf '4\n' > "$src/agent/llm-timeout" || return 1
cat > "$help" <<'PY' || return 1
#!/usr/bin/env python3
# Recorder and deterministic stand-ins for hooks, a tool and two fake model failures.
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time


def save(key, value):
    with tempfile.NamedTemporaryFile(dir=root, prefix='.event-', delete=False) as f:
        f.write(value)
    suffix = Path(f.name).name.removeprefix('.event-')
    os.replace(f.name, root / f'{key}.{suffix}')


def wait_file(name):
    end = time.monotonic() + 2
    while not (root / name).exists():
        if time.monotonic() >= end:
            sys.exit(f'fixture: no {name}')
        time.sleep(.02)


mode, folder, *args = sys.argv[1:]
root = Path(folder)
if mode == 'tool' and args == ['tooldef']:
    schema = dict(type='object', properties={'text': {'type': 'string'}}, required=['text'], additionalProperties=False)
    print(json.dumps(dict(name='ab_tool', description='Local fixture tool.', inputSchema=schema)))
    sys.exit(0)

body = sys.stdin.buffer.read()
if mode == 'start':
    event = json.loads(body)
    owner, = args
    assert event['agent'] == owner
    status = subprocess.check_output(['aos', 'req', owner, 'agent', 'status'], timeout=1, text=True)
    save('started', json.dumps(dict(env=os.environ['AOS_HOOK_EVENT'], event=event, status=status)).encode())
elif mode == 'hook':
    label, event, action = args
    assert os.environ['AOS_HOOK_EVENT'] == event, 'wrong hook environment'
    save(label, body)
    if action == 'wait':
        wait_file('emit-release')
        (root / 'emit-done').touch()
    elif action == 'block':
        print('fixture blocked this action')
        sys.exit(1)
    elif action == 'replace':
        print('{"args":{"text":"ignored"}}')
    elif action == 'empty':
        print('   ')
    elif action == 'first':
        print('{"args":{"text":"first"}}')
    elif action == 'second':
        print('{"args":{"number":7}}')
    elif action == 'noisy':
        print('{"args":{"text":"must not count"}}', flush=True)
        print('fixture stderr', file=sys.stderr)
elif mode == 'tool':
    if json.loads(body) == {'text': 'hold'}:
        (root / 'tool-ready').touch()
        wait_file('tool-release')
    save('tool-input', body)
    assert 'agent' not in json.loads(body)
    print(json.dumps(json.loads(body), sort_keys=True, separators=(',', ':')))
elif mode == 'model':
    fake, = args
    req = json.loads(body)
    save('model', body)
    text = req['round'][0]['text']
    if text == 'decl-timeout' and not (root / 'child').exists():
        with subprocess.Popen(['/bin/sleep', '4']) as child:
            stat = Path(f'/proc/{child.pid}/stat').read_text().rsplit(')', 1)[1].split()
            (root / 'child').write_text(f'{child.pid} {stat[19]}\n')
            child.wait()
    if text == 'decl-return-124' and not (root / 'returned-124').exists():
        (root / 'returned-124').touch()
        print('fixture returned 124')
        sys.exit(124)
    result = subprocess.run([fake, '--model', 'fake'], input=body, check=False)
    sys.exit(result.returncode)
else:
    sys.exit(f'fixture: unknown mode {mode}')
PY
  {
    printf '%s\n' '#!/bin/bash' '# Records the fixture first start after checking that it can answer a request.'
    printf 'exec %q start %q %q\n' "$help" "$work" "$root"
  } > "$started" || return 1
  need "$name" chmod +x "$help" "$started" || return 1
  need "$name" aos req "$R" kernel exec --name "$name" --log log "$src" || return 1
  obj "$name" "$root" || return 1
  need "$name" waitfor 10 aos req "$root" agent status || return 1
  need "$name" bash -c '[ "$(aos req "$1" agent llm)" = "$2" ]' x "$root" "$AB_MODEL" || return 1
  # Seed the inert ext records/aspect so the round trips can restore the same metadata without editing it behind the agent.
  need "$name" aos req "$root" ext add eca || return 1
  need "$name" aos req "$root" ext rm eca || return 1
  need "$name" aos req "$root" agent ext add tools-call || return 1
  need "$name" aos req "$root" agent ext rm tools-call || return 1
  printf -v "${pre}_ROOT" %s "$root"; printf -v "${pre}_WORK" %s "$work"
  printf -v "${pre}_SRC" %s "$src"; printf -v "${pre}_HELP" %s "$help"
  export "${pre}_ROOT" "${pre}_WORK" "${pre}_SRC" "${pre}_HELP"
}
ab_build ab-agent AB || return 1
ab_build ab-agent2 AB2 || return 1
export AB_FAKE AB_MODEL
