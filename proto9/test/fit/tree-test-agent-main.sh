# Builds three private fsm-text agents and local recording helpers that never call a real model.
AM_WORK=$(realpath "$W")/am
AM_MAIN=$R/kernel/procs/am-main
AM_BRANCH=$R/kernel/procs/am-branch
AM_LLM=$R/kernel/procs/am-llm
AM_MODEL=$AM_WORK/model
AM_TOOL=$AM_WORK/tool
AM_HOOK=$AM_WORK/hook
AM_FAKE=$(realpath "$H")/lib/llm/fake-llm
export AM_WORK AM_MAIN AM_BRANCH AM_LLM AM_MODEL AM_TOOL AM_HOOK AM_FAKE
need am-main mkdir -p "$AM_WORK/src/agent" || return 1
need am-main test -x "$AM_FAKE" || return 1
need am-main cp -a "$H/src/fsm-text/.exec" "$H/src/fsm-text/meta.json" "$AM_WORK/src/" || return 1
need am-main cp -a "$H/src/fsm-text/agent/meta.json" "$AM_WORK/src/agent/" || return 1
printf '%s\n' '$AOS_HOME/lib/llm/fake-llm --model fake' > "$AM_WORK/src/agent/llm" || return 1
cat > "$AM_MODEL" <<'PY' || return 1
#!/usr/bin/env python3
# Records calls, can hold or fail the next call, and runs only fake-llm.
import json, os, sys, tempfile, time
from pathlib import Path

fake, root, *args = sys.argv[1:]
d = Path(root)
body = sys.stdin.buffer.read()
with tempfile.NamedTemporaryFile(dir=d, prefix='.call-', delete=False) as f:
    f.write(json.dumps(dict(request=json.loads(body), cwd=os.getcwd(), args=args)).encode())
    f.flush()
    os.replace(f.name, d / (Path(f.name).name[1:] + '.json'))
if (d / 'gate').exists():
    (d / 'gate').unlink()
    (d / 'entered').touch()
    end = time.monotonic() + 8
    while not (d / 'release').exists():
        if time.monotonic() >= end:
            sys.exit('fixture: model gate was not released')
        time.sleep(.02)
if (d / 'fail').exists():
    (d / 'fail').unlink()
    args.append('--fail')
with tempfile.TemporaryFile() as f:
    f.write(body)
    f.seek(0)
    os.dup2(f.fileno(), 0)
    os.execv(fake, [fake, *args])
PY
cat > "$AM_TOOL" <<'SH' || return 1
#!/bin/sh
# Defines a local tool whose runtime output shows its cwd and agent endpoint.
[ "$#" -ge 1 ] && [ "${1#/}" != "$1" ] || exit 2
seen=$1; shift
if [ "$1" = tooldef ]; then
  printf '%s\n' '{"name":"decl-test-tool","description":"Local fixture tool.","inputSchema":{"type":"object","additionalProperties":false}}'
else
  cat >/dev/null || exit 1
  printf 'ran\n' >> "$seen" || exit 1
  printf 'cwd=%s self=%s\n' "$PWD" "$AOS_AGENT_SELF"
fi
SH
cat > "$AM_HOOK" <<'SH' || return 1
#!/bin/sh
# Records hook JSON atomically, or refuses a message selected by its fixture text.
d=$1
if [ "${2:-}" = refuse ]; then
  if grep -qF 'decl-test-refused'; then echo 'fixture refused this message'; exit 1; fi
  exit 0
fi
f=$(mktemp "$d/.event-XXXXXX") || exit 1
cat > "$f" && mv "$f" "$d/$AOS_HOOK_EVENT-${f##*-}.json"
SH
need am-main chmod +x "$AM_MODEL" "$AM_TOOL" "$AM_HOOK" || return 1
for AM_NAME in am-main am-branch am-llm; do
  AM_PATH=$R/kernel/procs/$AM_NAME
  need "$AM_NAME" aos req "$R" kernel exec --name "$AM_NAME" --log log "$AM_WORK/src" || return 1
  obj "$AM_NAME" "$AM_PATH" || return 1
  need "$AM_NAME" waitfor 10 aos req "$AM_PATH" agent status || return 1
  need "$AM_NAME" sh -c '[ "$(aos req "$1" agent llm)" = "$2" ]' x "$AM_PATH" '$AOS_HOME/lib/llm/fake-llm --model fake' || return 1
done
