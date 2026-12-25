#!/bin/sh
# two.sh: the same as two.lua, as a shell script.
question=${1:-一個人維護的小專案，要不要寫測試？}

a=$(printf %s "$question" | aos req "$PROCS/bold" agent ask -t 600) || { echo "bold: exit $?: $a" >&2; exit 1; }
b=$(printf %s "$question" | aos req "$PROCS/careful" agent ask -t 600) || { echo "careful: exit $?: $b" >&2; exit 1; }

ask="$question

A: $a

B: $b

Which answer helps more? Reply with one line, in Traditional Chinese: the letter, a colon, why."
why= n=0
while :; do
  [ $n -lt 3 ] || { echo "no good answer in 3 tries; the last one: $verdict" >&2; exit 1; }
  n=$((n + 1))
  reply=$(jq -n --arg t "$ask$why" '{history: [{role: "user", text: $t}]}' |
    timeout 600 aos req "$AOS_LLM_KERNEL" llm call --model haiku --from sh) || { echo "llm: exit $?: $reply" >&2; exit 1; }
  verdict=$(printf %s "$reply" | jq -er .text) || { echo "llm: no text in: $reply" >&2; exit 1; }
  case $verdict in "A: "?*|"B: "?*) break;; esac
  why="

(The last answer was not accepted: start with 'A: ' or 'B: ')"
done

printf 'A（bold）：%s\n\nB（careful）：%s\n\n比較：%s\n' "$a" "$b" "$verdict"
