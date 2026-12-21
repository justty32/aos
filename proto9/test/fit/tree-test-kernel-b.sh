# Builds kb-carrier, a private fake-only fsm-text agent that carries the kernel domain from its source.
export KB_PARENT=$R KB_CARRIER=$R/kernel/procs/kb-carrier
KB_SRC=$W/kb-source
need kb-carrier mkdir -p "$KB_SRC" || return 1
need kb-carrier cp -a "$H/src/fsm-text/." "$KB_SRC/" || return 1
need kb-carrier chmod u+w "$KB_SRC/meta.json" "$KB_SRC/agent/llm" "$KB_SRC/agent/tools" || return 1
need kb-carrier python3 -c '
import json, pathlib, sys
p = pathlib.Path(sys.argv[1])
d = json.loads(p.read_text()); d["ext"].append("kernel"); p.write_text(json.dumps(d) + "\n")
' "$KB_SRC/meta.json" || return 1
printf '%s\n' '$AOS_HOME/lib/llm/fake-llm' > "$KB_SRC/agent/llm" || return 1
KB_TOOL=$KB_SRC/agent/tools/decl-test-kernel-env
cat > "$KB_TOOL" <<'SH'
#!/bin/sh
# Prints only the kernel endpoint that the agent gave this fixture tool.
if [ "$1" = tooldef ]; then
  echo '{"name":"decl-test-kernel-env","description":"Report the fixture kernel endpoint.","inputSchema":{"type":"object"}}'
else
  printf '%s\n' "${AOS_KERNEL-}"
fi
SH
need kb-carrier chmod +x "$KB_TOOL" || return 1
need kb-carrier aos req "$R" kernel exec --name kb-carrier --log log "$KB_SRC" || return 1
obj kb-carrier "$KB_CARRIER"
need kb-carrier waitfor 10 aos req "$KB_CARRIER" agent status || return 1
need kb-carrier waitfor 10 aos req "$KB_CARRIER" kernel ls || return 1
need kb-carrier test -S "$KB_CARRIER/kernel/.sock"
