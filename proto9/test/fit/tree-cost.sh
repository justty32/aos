#!/usr/bin/env bash
# tree-cost.sh: the cost fixture builder (line test-reg-1222) registers the installed cost type folders.
obj cost-money "$H/spec/cost/money"
need cost-money test -f "$H/spec/cost/money/type.json"
obj cost-time "$H/spec/cost/time"
need cost-time test -f "$H/spec/cost/time/type.json"
obj cost-tokens "$H/spec/llm/costs/tokens"
need cost-tokens test -f "$H/spec/llm/costs/tokens/type.json"
