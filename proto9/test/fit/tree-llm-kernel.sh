#!/usr/bin/env bash
# tree-llm-kernel.sh: llm/kernel fixture (line decl-llm-1220): llm-kernel (src/llm, fake model) and agent-llm (fsm-text + `ext add llm`, own list: fake and one preset); each made one fake call.
LK_FAKE=$H/lib/llm/fake-llm
LK_K=$(aos req "$R" kernel exec --log llm.log "$H/src/llm") && obj llm-kernel "$R/kernel/procs/$LK_K"
LK_A=$(aos req "$R" kernel exec "$H/src/fsm-text") && obj agent-llm "$R/kernel/procs/$LK_A"
waitfor 10 aos req "$R/kernel/procs/$LK_A" agent status
aos req "$R/kernel/procs/$LK_A" agent llm set "$LK_FAKE" fake >/dev/null 2>&1
mkdir -p "$R/kernel/procs/$LK_A/llm"
cat > "$R/kernel/procs/$LK_A/llm/conf.json" <<EOS
{"models": [{"name": "fake", "about": "fake model of the llm fixture", "llm": ["$LK_FAKE"], "flags": ["temperature"]}],
 "presets": [{"name": "lk-preset", "model": "fake", "args": ["--temperature", "0.2"]}]}
EOS
aos req "$R/kernel/procs/$LK_A" ext add llm >/dev/null 2>&1
lk_call() { printf '{"history": [{"role": "user", "text": "hello"}]}' | aos req "$1" llm call --model fake --from lk-builder >/dev/null 2>&1; }
for LK_P in "$R/kernel/procs/$LK_K" "$R/kernel/procs/$LK_A"; do
  waitfor 10 aos req "$LK_P" llm status
  lk_call "$LK_P"
done
need llm-kernel aos req "$R/kernel/procs/$LK_K" llm status
need llm-kernel aos req "$R/kernel/procs/$LK_K" llm models
need llm-kernel sh -c 'ls "$1"/llm/ledger | grep -q .' x "$R/kernel/procs/$LK_K"
need agent-llm aos req "$R/kernel/procs/$LK_A" llm status
need agent-llm aos req "$R/kernel/procs/$LK_A" agent status
need agent-llm sh -c 'aos req "$1" ext ls | grep -qx llm' x "$R/kernel/procs/$LK_A"
need agent-llm sh -c 'aos req "$1" llm presets | grep -q "^lk-preset	fake	"' x "$R/kernel/procs/$LK_A"
need agent-llm sh -c 'ls "$1"/llm/ledger | grep -q .' x "$R/kernel/procs/$LK_A"
need agent-llm test -S "$R/kernel/procs/$LK_A/llm/.sock"
