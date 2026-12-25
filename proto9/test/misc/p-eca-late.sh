#!/usr/bin/env bash
# p-eca-late.sh: a round that gave up waiting goes on by itself, once, when the eca screen's CLI (a fake one) takes its words late and answers.
# Boots <work>/r. The fake CLI is eca/yield-stub.py with eca/yieldscreen.py: the menu /model keeps it from reading its inbox.
HERE=$(dirname "$(realpath "$0")")/../eca
. "$HERE/../decl/lib.sh"
init eca-late "$1" "$2"
. "$HERE/yield-lib.sh"
boot "$W/r"

line() { A llm set "$H/bin/aos-eca-llm" claude --a2a-wait "$1" --dangerously-skip-permissions >/dev/null; }
menu() { screen_type /model; waitfor 10 has '^MENU-OPEN' || ok menu 1 "$(cat "$LG")"; }
key() { S send-keys -t "$SN" -l -- "$1"; }
times() { count "^PROMPT .*$1"; }
once_each() {      # once_each TAG WORD...: each word reached a CLI exactly once
  local t=$1 w bad=; shift
  for w in "$@"; do [ "$(times "$w")" = 1 ] || bad="$bad $w:$(times "$w")"; done
  [ -z "$bad" ]; ok "$t" $? "$bad $(prompts)"
}
agent_pid() { python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]]["pid"])' "$R/kernel/registry.json" "$CUR"; }
stalled() { [[ $(A status) == *waiting:* ]]; }
settled() { idle && ! stalled; }      # a stopped round's first line is "idle" too
hist() { A history ls; }
hist_has() { hist | grep -q -- "$1"; }
hist_lacks() { ! hist_has "$1"; }
start_again() { aos req "$R" kernel start "$CUR" </dev/null >/dev/null 2>&1 && A status >/dev/null; }
kill_agent() {
  local ag; ag=$(agent_pid); tr '\0' ' ' < "/proc/$ag/cmdline" 2>/dev/null | grep -qF -- "$H/" && kill -9 "$ag"; ok agent-killed $? "$ag"
  waitfor 10 gone "$ag"; sleep 1
}
held_up() {      # held_up NAME: screen open, its menu up, say-one's round given up on
  mk "$1"; line 2; E open >/dev/null; menu
  A say say-one >/dev/null; waitfor 15 stalled; ok stalls $? "$(A status)"
}
left() { key 1; waitfor 10 has '^STOP' || ok cli-answers 1 "$(cat "$LG")"; }
gets() {      # gets NAME HOW WORD: the answer comes into the history, nobody asking for it
  waitfor 15 hist_has "stub answer ($2) to: $3"; ok "$1" $? "$(A status; hist; tail -5 "$P/log")"
}
no_off() { ! has '^PROMPT off'; ok no-off $? "$(prompts)"; }
rounds_on() { grep -c 'the round goes on' "$P/log"; }
own_next() {      # own_next HOW: a new ask gets its own answer only
  local got; got=$(A ask -t 20 say-two); grep -q "stub answer ($1) to: say-two$" <<<"$got"; ok next-is-its-own $? "$got $(hist)"
}
late_checks() {
  gets goes-on screen say-one
  waitfor 10 settled; ok ends-idle $? "$(A status)"
}

# --- the menu left: the CLI takes the words and answers, the round goes on
held_up late; key 1
late_checks
once_each once say-one; no_off
[ "$(rounds_on)" = 1 ]; ok one-log-line $? "$(tail -5 "$P/log")"
own_next screen
done_case

# --- ... and the person types own words right after
held_up person; key 1; waitfor 10 has '^MENU-LEFT'; screen_type "my-own words"
gets goes-on screen say-one
waitfor 10 has '^PROMPT screen .*my-own'; waitfor 10 settled; ok ends-idle $? "$(A status)"
once_each once say-one my-own
done_case

# --- two sentences in the stopped round
held_up several; A say say-two >/dev/null; sleep 1; waitfor 15 stalled
key 1
waitfor 15 hist_has 'stub answer .*say-one'; ok first-answer $? "$(A status; hist)"
waitfor 15 hist_has 'stub answer .*say-two'; ok second-answer $? "$(A status; hist)"
waitfor 10 settled; ok ends-idle $? "$(A status)"
once_each once say-one say-two
done_case

# --- cancelled before the CLI took the words: nothing comes back
held_up cancel; A ctl cancel >/dev/null; left; sleep 3
hist_lacks 'say-one'; ok dropped $? "$(hist)"
[ "$(rounds_on)" = 0 ]; ok no-go-on $? "$(tail -5 "$P/log")"
own_next screen
done_case

# --- paused: nothing until resumed, the screen closed or left or opened again meanwhile
for way in paused reopened exited; do
  held_up "$way"; A ctl pause >/dev/null; left; sleep 3
  hist_lacks 'stub answer'; ok waits-while-paused $? "$(hist)"
  if [ $way = exited ]; then screen_exit
  else E close >/dev/null; ok closes $?; fi
  [ $way != reopened ] || { E open >/dev/null; ok opens-again $?; }
  A ctl resume >/dev/null
  gets takes-answer screen say-one
  waitfor 10 settled; ok ends-idle $? "$(A status)"
  once_each once say-one; no_off
  done_case
done

# --- the agent killed (kill -9) while the words wait; the CLI answers while it is dead
held_up killed; kill_agent; left
waitfor 20 start_again
gets goes-on screen say-one
waitfor 10 settled; ok ends-idle $? "$(A status)"
once_each once say-one; no_off
done_case

# --- ... and killed while the round waits for the answer
mk killed-waiting; line 2; echo 6 > "$W/slow/killed-waiting"
E open >/dev/null; waitfor 15 screen_ready
A say say-one >/dev/null; waitfor 10 has '^PROMPT screen .*say-one'; ok taken-in $? "$(A status; cat "$LG")"
kill_agent; waitfor 20 start_again
gets goes-on screen say-one
waitfor 10 settled; ok ends-idle $? "$(A status)"
once_each once say-one; no_off
done_case

# --- a slash message joins the round: never put into a screen, answered without it
held_up slash; A say "/nothing" >/dev/null; sleep 1; waitfor 15 stalled
left; sleep 4
E close >/dev/null; ok closes $?
gets takes-answer screen say-one
waitfor 20 has '^PROMPT off .*/nothing'; ok slash-off $? "$(A status; prompts)"
waitfor 15 hist_has 'stub answer (off) to: *$'; ok slash-answered $? "$(A status; hist)"
waitfor 10 settled; ok ends-idle $? "$(A status)"
! has '^PROMPT screen .*/nothing' && ! has '^PROMPT off .*say-one'; ok each-its-way $? "$(prompts)"
once_each once say-one /nothing
done_case

# --- a person's Escape on the late turn, the agent paused: the round is dropped as by ctl cancel
mk stopped; line 2; echo 30 > "$W/slow/stopped"; E open >/dev/null; menu
A say say-one >/dev/null; waitfor 15 stalled; ok stalls $? "$(A status)"
A ctl pause >/dev/null; key 1; waitfor 10 has '^PROMPT screen .*say-one'; sleep 0.5
S send-keys -t "$SN" Escape; waitfor 10 has '^ESC'; ok escaped $? "$(cat "$LG")"
A ctl resume >/dev/null
waitfor 15 hist_lacks 'say-one'; ok dropped $? "$(A status; hist; tail -5 "$P/log")"
waitfor 10 settled; ok ends-idle $? "$(A status)"
once_each once say-one
done_case

# --- a round that gave way to a person, put in at ctl retry, not taken and held again: its hold ends by itself
again() { grep -q 'could not go into the screen: held again' "$P/log"; }
mk yielded; line 2; held; menu
A ctl retry >/dev/null; waitfor 20 again; ok held-again $? "$(A status; tail -5 "$P/log")"
yline; ok holds $? "$(A status)"
key 1; waitfor 20 hist_has 'stub answer (screen) to: .*say-first'; ok goes-on $? "$(A status; hist; tail -5 "$P/log")"
waitfor 10 settled; ok ends-idle $? "$(A status)"
[ "$(count '^PROMPT screen .*say-first')" = 1 ]; ok once $? "$(prompts)"
done_case
finish
