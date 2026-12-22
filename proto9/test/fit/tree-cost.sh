#!/usr/bin/env bash
# tree-cost.sh: the cost fixture builder (line test-reg-1222) registers the installed cost type folders.
obj cost-money "$H/spec/cost/money"
need cost-money test -f "$H/spec/cost/money/type.json"
obj cost-time "$H/spec/cost/time"
need cost-time test -f "$H/spec/cost/time/type.json"
obj cost-tokens "$H/spec/llm/costs/tokens"
need cost-tokens test -f "$H/spec/llm/costs/tokens/type.json"
obj cost-eca-scope "$H/spec/agent/eca/kernel/costs/scope"
need cost-eca-scope test -f "$H/spec/agent/eca/kernel/costs/scope/type.json"
obj cost-eca-load "$H/spec/agent/eca/kernel/costs/load"
need cost-eca-load test -f "$H/spec/agent/eca/kernel/costs/load/type.json"
# cost/type/value takes the type folder from the caller: every cell gets AOS_COST_TYPE = the money folder; only that spec reads it.
export AOS_COST_TYPE="$H/spec/cost/money"
printf '%s\n' '{"format": "cost.money/v1", "value": {"amount": 0.3, "currency": "USD"}}' > "$W/cost-money-stat.json"
obj cost-money-stat "$W/cost-money-stat.json"
need cost-money-stat test -f "$W/cost-money-stat.json"
