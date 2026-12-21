#!/usr/bin/env bash
# history-clear.sh: harness history-clear: negative ranges (ls, rm, set, summarize), history rm --all, and agent clear (what it keeps, what it refuses).
# Boots a root of its own at <work>/r with one agent from src/fsm-text on the fake llm (its "slow S" and "llmfail" lines make a running and a stalled round).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init history-clear "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq -- "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R")
aos req "$R" kernel exec --name a1 --log log.txt "$H/src/fsm-text" >/dev/null 2>&1 || die exec-a1 "kernel exec failed"
X=$R/kernel/procs/a1
for i in $(seq 100); do aos req "$X" agent status >/dev/null 2>&1 && break; sleep 0.1; done
aos req "$X" agent llm set "$H/lib/llm/fake-llm" fake >/dev/null 2>&1

A() { aos req "$X" agent "$@" </dev/null 2>&1; }          # one word, no stdin
idxs() { A history ls -a "$@" | cut -f1 | tr '\n' ' ' | sed 's/ $//'; }      # the entry numbers a listing shows
all() { A history ls -a --long; }                         # the whole history, to compare before and after
tc() {   # tc NAME WANT-RC WANT-OUT-REGEX WORD...: the exit code and the English line of one word
  local name=$1 wrc=$2 wout=$3; shift 3
  local o rc; o=$(A "$@"); rc=$?
  if [ "$rc" = "$wrc" ] && printf '%s\n' "$o" | grep -Eq -- "$wout"; then pass=$((pass+1)); echo "PASS $name"
  else fail=$((fail+1)); echo "FAIL $name"; printf '  want rc=%s /%s/\n  got rc=%s: %s\n' "$wrc" "$wout" "$rc" "$o" | sed 's/^/  | /'; fi
}
waitfor() {   # waitfor REGEX: poll agent status (no fixed sleep) until a line matches; -> the status
  local s=
  for i in $(seq 150); do s=$(A status); printf '%s\n' "$s" | grep -Eq "$1" && break; sleep 0.1; done
  printf '%s' "$s"
}
fill() {   # fill N: history made of N entries e1..eN (user)
  A history rm --all >/dev/null
  for i in $(seq "$1"); do printf 'e%d' "$i" | aos req "$X" agent history append >/dev/null 2>&1; done
}

# (a) ranges on ls, N = 10: negative numbers count from the end
fill 10
chk ls-last '^10$' "$(idxs -1)"
chk ls-minus3 '^8$' "$(idxs -3)"
chk ls-last3 '^8 9 10$' "$(idxs -3-)"
chk ls-2-to-minus2 '^2 3 4 5 6 7 8 9$' "$(idxs 2--2)"
chk ls-minus3-minus2 '^8 9$' "$(idxs -3--2)"
chk ls-a-last3 '^8 9 10$' "$(A history ls -a -3- | cut -f1 | tr '\n' ' ' | sed 's/ $//')"
chk ls-dashdash-last '^10$' "$(idxs -- -1)"
chk ls-plain '^3$' "$(idxs 3)"
chk ls-3-5 '^3 4 5$' "$(idxs 3-5)"
chk ls-3-open '^3 4 5 6 7 8 9 10$' "$(idxs 3-)"
chk ls-n2 '^9 10$' "$(A history ls -n 2 | cut -f1 | tr '\n' ' ' | sed 's/ $//')"
chk ls-range-text '^10	user	e10$' "$(A history ls -1)"
# bad ones: exit 2, an English line, the history unchanged
before=$(all)
tc ls-bad-0 2 'range "0" is outside 1-10' history ls 0
tc ls-bad-minus0 2 'range "-0" is outside 1-10' history ls -0
tc ls-bad-3-2 2 'range "3-2" ends before it starts \(3-2\)' history ls 3-2
tc ls-bad-minus1-minus3 2 'range "-1--3" ends before it starts \(10-8\)' history ls -1--3
tc ls-bad-x 2 'bad range "x"' history ls x
tc ls-bad-3dashdash 2 'bad range "3--"' history ls 3--
tc ls-bad-minus3-x 2 'bad range "-3-x"' history ls -3-x
tc ls-bad-dashdash3 2 '.' history ls --3
tc ls-bad-dashdash-dashdash3 2 'bad range "--3"' history ls -- --3
tc ls-bad-outside 2 'range "11" is outside 1-10' history ls 11
tc ls-bad-outside-neg 2 'range "-11" is outside 1-10' history ls -11
tc ls-bad-n-neg 2 '-n takes a count; for the last 3 use "-n 3" or the range "-3-"' history ls -n -3
tc ls-bad-n-neg-range 2 '-n takes a count' history ls -n -3-
tc ls-bad-two 2 'give one range' history ls 1 -2-
chk ls-bad-unchanged '^same$' "$([ "$before" = "$(all)" ] && echo same || echo changed)"

# (b) rm: ranges, --all
tc rm-last 0 '^$' history rm -1
chk rm-last-took '^1 2 3 4 5 6 7 8 9$' "$(idxs)"
tc rm-last3 0 '^$' history rm -3-
chk rm-last3-took '^1 2 3 4 5 6$' "$(idxs)"
tc rm-dashdash-last 0 '^$' history rm -- -1
chk rm-dashdash-took '^1 2 3 4 5$' "$(idxs)"
chk rm-kept-text '^e1 e2 e3 e4 e5$' "$(A history ls -a | cut -f3 | tr '\n' ' ' | sed 's/ $//')"
before=$(all)
tc rm-bad-0 2 'range "0" is outside 1-5' history rm 0
tc rm-bad-3-2 2 'ends before it starts' history rm 3-2
tc rm-bad-outside 2 'range "9" is outside 1-5' history rm 9
tc rm-dashdash-all 2 'bad range "--all"' history rm -- --all
tc rm-all-extra 2 'usage: agent history rm' history rm --all 1
tc rm-bare 2 'usage: agent history rm' history rm
chk rm-bad-unchanged '^same$' "$([ "$before" = "$(all)" ] && echo same || echo changed)"
tc rm-all 0 '^$' history rm --all
chk rm-all-took '^$' "$(idxs)"
tc rm-all-empty 0 '^$' history rm --all
tc ls-empty 2 'range "-1": the history is empty' history ls -1
tc rm-empty 2 'the history is empty' history rm 1
tc rm-empty-neg 2 'the history is empty' history rm -- -1
# N = 2: outside comes before ends-before-start
fill 2
tc ls-5-3-n2 2 'range "5-3" is outside 1-2' history ls 5-3

# (c) set and summarize read stdin; a bad range ends before it
fill 4
chk set-last-rc '^0$' "$(printf 'NEW' | aos req "$X" agent history set -1 >/dev/null 2>&1; echo $?)"
chk set-last-took '^e1 e2 e3 NEW$' "$(A history ls -a | cut -f3 | tr '\n' ' ' | sed 's/ $//')"
chk set-dashdash-rc '^0$' "$(printf 'TWO' | aos req "$X" agent history set -- -3 >/dev/null 2>&1; echo $?)"
chk set-dashdash-took '^e1 TWO e3 NEW$' "$(A history ls -a | cut -f3 | tr '\n' ' ' | sed 's/ $//')"
before=$(all)
tc set-range-2-3 2 'bad entry number "2-3"' history set 2-3
tc set-open 2 'bad entry number "3-"' history set 3-
tc set-bad-0 2 'range "0" is outside 1-4' history set 0
tc set-outside 2 'is outside 1-4' history set 9
tc set-none 2 'usage: agent history set' history set
chk set-bad-unchanged '^same$' "$([ "$before" = "$(all)" ] && echo same || echo changed)"
chk sum-rc '^0$' "$(printf 'SUM' | aos req "$X" agent history summarize -2- >/dev/null 2>&1; echo $?)"
chk sum-took '^1	user	e1
2	user	SUM$' "$(A history ls -a)"
fill 4
chk sum-assistant-rc '^0$' "$(printf 'SUMA' | aos req "$X" agent history summarize -2- --role assistant >/dev/null 2>&1; echo $?)"
chk sum-assistant-took '^1	user	e1
2	user	e2
3	assistant	SUMA$' "$(A history ls -a)"
before=$(all)
tc sum-bad 2 'bad range "x"' history summarize x
tc sum-none 2 'usage: agent history summarize' history summarize
tc sum-outside 2 'range "-9-" is outside 1-3' history summarize -9-
tc sum-two 2 'give one range' history summarize 1 -2-
chk sum-bad-unchanged '^same$' "$([ "$before" = "$(all)" ] && echo same || echo changed)"

# (d) clear: empties, keeps goal, tools, totals and the answers already given; last becomes unknown
fill 0
chk say-answers '^echo: hello' "$(A ask -t 20 hello)"
A goal set -n 1 -m 1 "keep this goal" >/dev/null      # one reminder round, then no more: the agent goes idle with the goal still set
for i in $(seq 100); do [ "$(A history ls -a | wc -l)" -ge 4 ] && [ "$(A status | head -1)" = idle ] && break; sleep 0.1; done
tools_before=$(A tools ls | cut -f1 | tr '\n' ' ')      # goal_done comes with the goal
chk said-known '^echo: hello' "$(A listen m1)"
chk said-has-entries '^[1-9]' "$(A history ls -a | wc -l)"
chk tokens-last-known '^last	[0-9]' "$(A tokens | grep '^last')"
total_before=$(A tokens | grep '^total')
goal_before=$(A goal | grep '^goal:')
tc clear-arg 2 'usage: agent clear$' clear x
chk clear-arg-unchanged '^[1-9]' "$(A history ls -a | wc -l)"
tc clear 0 '^$' clear
chk clear-emptied '^$' "$(A history ls -a)"
chk clear-last-unknown '^last	-	-$' "$(A tokens | grep '^last')"
chk clear-total-kept "^$total_before\$" "$(A tokens | grep '^total')"
chk clear-goal-kept "^$goal_before\$" "$(A goal | grep '^goal:')"
chk clear-goal-text '^goal: keep this goal$' "$(A goal | grep '^goal:')"
chk clear-tools-kept "^$tools_before\$" "$(A tools ls | cut -f1 | tr '\n' ' ')"
chk clear-listen-old-id '^echo: hello' "$(A listen m1)"
tc clear-empty 0 '^$' clear
tc clear-empty-again 0 '^$' clear
# a new round after clear starts a new conversation: its history is the new sentence and the answer
chk clear-next-round '^echo: again$' "$(A ask -t 20 again)"
chk clear-next-history '^user	again$' "$(A history ls -a | cut -f2,3 | sed -n 1p | tr -s '\t' '\t')"
id2=$(A say again too); chk clear-next-id-new '^m[0-9]+$' "$id2"      # ids are never reused
chk clear-next-id-not-m1 '^1$' "$([ "$id2" != m1 ] && echo 1)"
chk idle-before-e '^idle' "$(waitfor '^idle$')"

# (e) clear is refused while a round is unfinished: stalled by a failed llm call, running; ctl cancel, then clear is 0
fill 0
id=$(A say llmfail); chk say-failing-id '^m[0-9]+$' "$id"
chk stalled "^waiting: $id \(their round stopped: llm failed" "$(waitfor "^waiting: $id .*stopped")"
before=$(all)
tc clear-stalled 1 "cannot clear: $id is not answered yet.*agent ctl cancel" clear
chk clear-stalled-unchanged '^same$' "$([ "$before" = "$(all)" ] && echo same || echo changed)"
tc cancel-stalled 0 '^$' ctl cancel
tc clear-after-cancel 0 '^$' clear
chk clear-after-cancel-empty '^$' "$(A history ls -a)"
id=$(A say slow 5); chk say-slow-id '^m[0-9]+$' "$id"
chk running '^busy$' "$(waitfor '^busy$')"
before=$(all)
tc clear-running 1 "cannot clear: $id is not answered yet" clear
chk clear-running-unchanged '^same$' "$([ "$before" = "$(all)" ] && echo same || echo changed)"
tc cancel-running 0 '^$' ctl cancel
chk idle-after-cancel '^idle$' "$(waitfor '^idle$')"
tc clear-after-cancel2 0 '^$' clear
# an inbox message not taken in yet (paused) survives clear and goes into the new conversation
tc pause 0 '^$' ctl pause
id=$(A say kept in inbox); chk say-paused-id '^m[0-9]+$' "$id"
tc clear-paused 0 '^$' clear
tc resume 0 '^$' ctl resume
chk inbox-survived "^echo: kept in inbox$" "$(A listen "$id")"
chk inbox-history '^user	kept in inbox$' "$(A history ls -a | sed -n 1p | cut -f2,3)"
finish
