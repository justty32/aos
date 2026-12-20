#!/usr/bin/env bash
# tree-proc-kernel.sh: the proc/kernel fixture builder: agent-kernel, an fsm-text agent (llm on the fake) that carries the kernel domain through `ext add kernel`; no model is called.
PK_FAKE=$H/lib/llm/fake-llm
PK_A=$(aos req "$R" kernel exec "$H/src/fsm-text") && obj agent-kernel "$R/kernel/procs/$PK_A"
waitfor 10 aos req "$R/kernel/procs/$PK_A" agent status
aos req "$R/kernel/procs/$PK_A" agent llm set "$PK_FAKE" fake >/dev/null 2>&1
aos req "$R/kernel/procs/$PK_A" ext add kernel >/dev/null 2>&1
waitfor 10 aos req "$R/kernel/procs/$PK_A" kernel ls
need agent-kernel aos req "$R/kernel/procs/$PK_A" kernel ls
need agent-kernel aos req "$R/kernel/procs/$PK_A" agent status
need agent-kernel sh -c 'aos req "$1" ext ls | grep -qx kernel' x "$R/kernel/procs/$PK_A"
need agent-kernel test -S "$R/kernel/procs/$PK_A/kernel/.sock"
need agent-kernel aos req "$R/kernel/procs/$PK_A" agent timer help add
# positive controls on root: a running proc to pass requests to, a proc with a log, a stopped proc
need root sh -c 'aos req "$1" kernel ls -l | grep -q "	running	"' x "$R"
need root sh -c 'aos req "$1" kernel ls -j | grep -q "\"log\""' x "$R"
need root sh -c 'aos req "$1" kernel ls -l | grep -q "	stopped	"' x "$R"
