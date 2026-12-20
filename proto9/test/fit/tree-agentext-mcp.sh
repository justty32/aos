#!/usr/bin/env bash
# tree-agentext-mcp.sh: agent-mcp, an fsm-text agent on the fake llm with aos-mcp added (it keeps tools-call); no say is ever sent.
MS_X=$(aos req "$R" kernel exec "$H/src/fsm-text") && MS_X=$R/kernel/procs/$MS_X && obj agent-mcp "$MS_X"
waitfor 10 aos req "$MS_X" agent status
aos req "$MS_X" agent llm set "$H/lib/llm/fake-llm" fake >/dev/null 2>&1
aos req "$MS_X" agent ext add aos-mcp >/dev/null 2>&1
ms_has() { aos req "$1" agent ext ls | grep -qx "$2"; }
need agent-mcp ms_has "$MS_X" aos-mcp
need agent-mcp ms_has "$MS_X" tools-call
need agent-mcp ms_has "$MS_X" llm-self
need agent-mcp aos req "$MS_X" agent status
