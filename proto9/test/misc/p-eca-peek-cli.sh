#!/usr/bin/env bash
# p-eca-peek-cli.sh: "eca peek status" shows the llm line the open screen was started with, and the set one once it is closed (fake CLI, never a real one).
# Boots <work>/r. The fake CLI is eca/yield-stub.py, as in p-eca-round.sh.
HERE=$(dirname "$(realpath "$0")")/../eca
. "$HERE/../decl/lib.sh"
init eca-peek-cli "$1" "$2"
. "$HERE/yield-lib.sh"
boot "$W/r"

SEEN=$W/o/all      # every answer about the line, looked through for the --env value at the end
# --env after --model is among the CLI's flags, so it is on the cli: line, its value masked
line() { local k=$1 m=$2 v=$3; shift 3; A llm set "$H/bin/aos-eca-llm" "$k" "$m" "$v" --env T_K=sekret --dangerously-skip-permissions "$@" | tee -a "$SEEN"; }
peek() { OUT=$(E peek status); printf '%s\n' "$OUT" >> "$SEEN"; }
has_line() { grep -qxF -- "$1" <<< "$OUT"; }
cli() {   # cli NAME WANT: the cli: line of a fresh peek is exactly WANT
  peek; has_line "cli: $2"; ok "$1" $? "$OUT"
}
TAIL='--env T_K=*** --dangerously-skip-permissions'
ONE="claude --model one $TAIL" TWO="claude --model two $TAIL"
agent_pid() { python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]]["pid"])' "$R/kernel/registry.json" "$CUR"; }

mk peek
line claude --model one >/dev/null
A llm | grep -q T_K; ok line-set $? "$(A llm)"
E open >/dev/null; ok opens $? "$(E open)"
waitfor 15 screen_ready
# a first round through the screen, so there is a conversation id to show
A ask -t 20 say-one >/dev/null
cli open-one "$ONE"
SID=$(grep '^session: ' <<< "$OUT"); [ -n "$SID" ] && [ "$SID" != 'session: none yet' ]; ok has-session $? "$OUT"
line claude --model two >/dev/null
cli still-one-after-set "$ONE"
line codex --model three >/dev/null
cli still-claude-after-codex "$ONE"
has_line "$SID"; ok claude-session $? "want $SID, got $OUT"

# the agent killed (kill -9), the screen left open: what it was opened with stays with it
AG=$(agent_pid); tr '\0' ' ' < "/proc/$AG/cmdline" 2>/dev/null | grep -qF -- "$H/" && kill -9 "$AG"; ok agent-killed $? "$AG"
waitfor 10 gone "$AG"; sleep 1
start_again() { aos req "$R" kernel start "$CUR" </dev/null >/dev/null 2>&1 && A status >/dev/null; }
waitfor 20 start_again
screen_up; ok screen-stayed $? "$(A status)"
cli one-after-restart "$ONE"

line claude --model two >/dev/null
E close >/dev/null; ok closes $?
waitfor 10 screen_gone
cli closed-shows-set "$TWO"
E open >/dev/null; ok opens-again $?
cli open-two "$TWO"
# a ";" and non-ASCII words come back as they were set
E close >/dev/null; waitfor 10 screen_gone
line claude --append-system-prompt '中文 "q" #{pid} \n;' >/dev/null
E open >/dev/null
line claude --model one >/dev/null
cli odd-words "claude --append-system-prompt 中文 \"q\" #{pid} \\n; $TAIL"
# nothing kept (a screen opened by an older version): the set line
S set-option -g -u @aos-cli
cli nothing-kept "$ONE"
! grep -q sekret "$SEEN"; ok value-hidden $? "$(grep sekret "$SEEN")"
done_case
finish
