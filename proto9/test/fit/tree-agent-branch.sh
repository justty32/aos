#!/usr/bin/env bash
# tree-agent-branch.sh: fixture builder of the agent branch pages: object source (the fsm-text source, fits no spec) and positive controls.
# source is a negative control; the needs show the optional items the branch requires skip when absent are there on the core agent.
S2_S=$H/src/fsm-text
obj source "$S2_S"
need source python3 -I -c 'import json,sys; json.load(open(sys.argv[1]))' "$S2_S/meta.json"
need source python3 -I -c 'import json,sys; json.load(open(sys.argv[1]))' "$S2_S/agent/meta.json"
need source test -f "$S2_S/agent/system.md"
need source test -f "$S2_S/agent/llm"
S2_X=${OBJ[agent]}
need agent sh -c 'test "$(aos req "$1" src | tail -n 1)" = "$2"' x "$S2_X" "$S2_S"
need agent sh -c 'aos exec "$1" agent tools ls | grep -q .' x "$S2_S"
need agent sh -c 'aos exec "$1" agent hook ls | grep -q .' x "$S2_S"
