#!/usr/bin/env bash
# Builds a private stand-alone llm kernel and a carrier whose only model programs are fake-llm.
export TL_KERNEL="$R/kernel/procs/tl-kernel" TL_CARRIER="$R/kernel/procs/tl-carrier"
export TL_FAKE="$H/lib/llm/fake-llm" TL_SENT="$W/tl-sent"
TL_SRC=$W/tl-src
TL_AGENT_SRC=$W/tl-agent-src
need tl-kernel mkdir -p "$TL_SRC" "$TL_SENT" || return 1
need tl-kernel cp -a "$H/src/llm/." "$TL_SRC/" || return 1
cat > "$TL_SRC/tl-model" <<'SH'
#!/bin/sh
# Records each request reaching the fixture model, then runs fake-llm.
d=$1; fake=$2; model=$3; shift 3
in=$(mktemp "$d/$model.XXXXXX") || exit 1
cat > "$in" || exit 1
if grep -qF '"tl_rc2":true' "$in"; then
  exec "$fake" --model tl-not-a-fake-model < "$in"
fi
exec "$fake" "$@" < "$in"
SH
need tl-kernel chmod +x "$TL_SRC/tl-model" || return 1
need tl-kernel python3 -c '
import json, pathlib, sys
src, fake, sent = sys.argv[1:]
models = [dict(name=n, about="Local fake model for the fit-test fixture.",
               llm=[str(pathlib.Path(src, "tl-model")), sent, fake, n], flags=["temperature", "top_p"], timeout=4)
          for n in ("tl-first", "tl-other")]
presets = [dict(name="tl-preset", model=models[0]["name"], args=["--temperature", "0.2", "--top-p", "0.9"])]
pathlib.Path(src, "llm", "conf.json").write_text(json.dumps(dict(limit=1, models=models, presets=presets)))
' "$TL_SRC" "$TL_FAKE" "$TL_SENT" || return 1
need tl-kernel test -x "$TL_FAKE" || return 1
need tl-kernel aos req "$R" kernel exec --name tl-kernel --log log "$TL_SRC" || return 1
obj tl-kernel "$TL_KERNEL"
need tl-kernel waitfor 10 aos req "$TL_KERNEL" llm status
need tl-kernel bash -c 'diff <(aos req "$1" llm models | cut -f1) <(printf "tl-first\ntl-other\n")' x "$TL_KERNEL"
need tl-kernel bash -c 'aos req "$1" llm presets | cut -f1,2 | grep -qx "$(printf "tl-preset\ttl-first")"' x "$TL_KERNEL"

need tl-carrier mkdir -p "$TL_AGENT_SRC" || return 1
need tl-carrier cp -a "$H/src/fsm-text/." "$TL_AGENT_SRC/" || return 1
printf '%s\n' '$AOS_HOME/lib/llm/fake-llm' > "$TL_AGENT_SRC/agent/llm" || return 1
need tl-carrier aos req "$R" kernel exec --name tl-carrier --log log "$TL_AGENT_SRC" || return 1
obj tl-carrier "$TL_CARRIER"
need tl-carrier waitfor 10 aos req "$TL_CARRIER" agent status || return 1
need tl-carrier mkdir -p "$TL_CARRIER/llm" || return 1
need tl-carrier python3 -c '
import json, pathlib, sys
pathlib.Path(sys.argv[1]).write_text(json.dumps({"models": [
    {"name": "tl-carried", "about": "Local fake model for the carrier fixture.", "llm": [sys.argv[2]], "timeout": 4}]}))
' "$TL_CARRIER/llm/conf.json" "$TL_FAKE" || return 1
need tl-carrier aos req "$TL_CARRIER" ext add llm || return 1
need tl-carrier waitfor 10 aos req "$TL_CARRIER" llm status
need tl-carrier sh -c 'aos req "$1" llm models | cut -f1 | grep -qx tl-carried' x "$TL_CARRIER"
need tl-carrier test -S "$TL_CARRIER/llm/.sock"
