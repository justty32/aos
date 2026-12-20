#!/usr/bin/env bash
# tree-llm-kernel-hook.sh: llm/kernel hook fixture (line decl-llm-1220): llm-kernel-hook (two before_call hooks) and llm-kernel-hook-dom, its aspect X/llm for proc/hook.
LH_K=$(aos req "$R" kernel exec "$H/src/llm") && obj llm-kernel-hook "$R/kernel/procs/$LH_K"
waitfor 10 aos req "$R/kernel/procs/$LH_K" llm status
aos req "$R/kernel/procs/$LH_K" llm hook before_call add -- /bin/true >/dev/null 2>&1
aos req "$R/kernel/procs/$LH_K" llm hook before_call add -b --content --name lh-gate -- /bin/true >/dev/null 2>&1
obj llm-kernel-hook-dom "$R/kernel/procs/$LH_K/llm"
need llm-kernel-hook sh -c 'aos req "$1" llm hook ls | grep -q "^before_call	2$"' x "$R/kernel/procs/$LH_K"
need llm-kernel-hook sh -c 'aos req "$1" llm hook before_call ls | grep -q "^true	notify	/bin/true$"' x "$R/kernel/procs/$LH_K"
need llm-kernel-hook sh -c 'aos req "$1" llm hook before_call ls | grep -q "^lh-gate	blockable	/bin/true	content$"' x "$R/kernel/procs/$LH_K"
need llm-kernel-hook sh -c 'aos req "$1" llm hook ls -a | grep -q "^before_call	lh-gate	blockable	/bin/true	content$"' x "$R/kernel/procs/$LH_K"
need llm-kernel-hook-dom sh -c 'aos req "$1" hook before_call ls | grep -q "^lh-gate	"' x "$R/kernel/procs/$LH_K/llm"
