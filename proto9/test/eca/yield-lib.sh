#!/usr/bin/env bash
# yield-lib.sh: what harnesses eca-yield and eca-yield-more share (sourced after init): the stub CLIs, a root of their own, per-case agents, checks, cleanup.
rm -rf "$W"; mkdir -p "$W/stub" "$W/log" "$W/lock" "$W/seen" "$W/slow" "$W/fail" "$W/join" "$W/block" "$W/queue" "$W/nostatus" "$W/work" "$W/o" "$W/conf"; W=$(realpath "$W")
T=$(mktemp -d /tmp/ecay.XXXXXX)      # short: tmux sockets and the screen's inbox socket
echo "$T" > "$W/sockdir"
cp "$HERE/yield-stub.py" "$W/stub/claude"; cp "$HERE/yieldscreen.py" "$W/stub/"; cp "$W/stub/claude" "$W/stub/codex"
# a tmux that refuses new-session while <work>/no-screen is there (case 6), takes 1 s over it while <work>/slow-screen is; else the real one
printf '#!/bin/sh\ncase " $* " in *" new-session "*) [ -e "%s/no-screen" ] && { echo "stub tmux: no"; exit 1; }; [ -e "%s/slow-screen" ] && sleep 1;; esac\nexec %s "$@"\n' \
  "$W" "$W" "$(command -v tmux)" > "$W/stub/tmux"
chmod +x "$W/stub/claude" "$W/stub/codex" "$W/stub/tmux"
export PATH="$W/stub:$PATH" TMUX_TMPDIR="$T" CLAUDE_CONFIG_DIR="$W/conf"
unset TMUX
ROOTS=() HELPERS=()
TM=yieldterm
cleanup() {
  local p s r
  for p in "${HELPERS[@]}"; do kill "$p" 2>/dev/null; done
  tmux -L $TM kill-server 2>/dev/null
  for r in "${ROOTS[@]}"; do aos-shutdown "$r" >/dev/null 2>&1; done
  for s in "$T"/tmux-*/aos-eca-*; do [ -S "$s" ] && tmux -S "$s" kill-server 2>/dev/null; done
  for p in $(cat "$W"/log/*.log 2>/dev/null | awk '$1=="START"{print $3}'); do
    tr '\0' ' ' 2>/dev/null < "/proc/$p/cmdline" | grep -qF -- "$W/stub/" && kill -9 "$p" 2>/dev/null
  done
  for p in $(cat "$W"/log/*.log 2>/dev/null | awk '$1=="BGPID"{print $2}'); do
    tr '\0' ' ' 2>/dev/null < "/proc/$p/cmdline" | grep -q '^sleep 600 ' && kill -9 "$p" 2>/dev/null
  done
  rm -rf "$T"
}
trap cleanup EXIT

ok() {   # ok NAME RC [DETAIL]
  if [ "$2" = 0 ]; then pass=$((pass+1)); echo "PASS $CUR-$1"
  else fail=$((fail+1)); echo "FAIL $CUR-$1"; printf '%s\n' "${3-}" | tail -n 15 | cut -c1-300 | sed 's/^/  | /'; fi
}
waitfor() {   # waitfor SECONDS CMD...: poll every 0.1 s until CMD succeeds
  local end=$(($(date +%s%N) + $1 * 1000000000)); shift
  while :; do "$@" >/dev/null 2>&1 && return 0; [ "$(date +%s%N)" -gt "$end" ] && return 1; sleep 0.1; done
}
boot() {   # boot ROOT: a root of our own; sets R
  local got
  got=$(aos-boot "$1" 2>&1) || { echo "FAIL boot"; echo "$got" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
  R=$(realpath "$1"); ROOTS+=("$R")
}
A() { aos req "$P" agent "$@" </dev/null 2>&1; }
E() { aos req "$P" eca "$@" </dev/null 2>&1; }
mk() {   # mk NAME: a fresh eca for one case; sets CUR P LG SN
  CUR=$1 P=$R/kernel/procs/$1 LG=$W/log/$1.log
  local got; got=$(aos req "$R" kernel exec --name "$1" --log log --cwd "$W/work" "$H/src/eca-claude" </dev/null 2>&1)
  SN=aos-eca-$(python3 -c 'import hashlib,sys; print(hashlib.sha1(sys.argv[1].encode()).hexdigest()[:10])' "$P")
  : > "$LG"
  waitfor 15 A status || ok start 1 "$got"
}
done_case() {      # no two CLIs of one conversation at once; the agent (and its screen) stopped
  ! grep -q CONFLICT "$LG"; ok no-conflict $? "$(grep -E 'CONFLICT|^START|^END|^TERM' "$LG")"
  aos req "$R" kernel kill "$CUR" </dev/null >/dev/null 2>&1
}
has() { grep -qE -- "$1" "$LG"; }
count() { grep -cE -- "$1" "$LG"; }
pid_of() { awk -v k="$1" '$1=="START" && $2==k {p=$3} END {print p}' "$LG"; }      # the last CLI of kind off|screen
gone() { ! kill -0 "$1" 2>/dev/null; }
# the prompts (both sides) in the order the stubs got them
prompts() { grep -E '^PROMPT ' "$LG"; }
say() { A say "$@" >/dev/null; }
ask_bg() {   # ask_bg TAG ask-words...: in the background; <work>/o/<case>-TAG and .rc when it ends
  local f=$W/o/$CUR-$1; shift
  ( aos req "$P" agent ask -t 90 "$@" </dev/null > "$f" 2>&1; echo $? > "$f.rc" ) &
  HELPERS+=($!)
}
o() { cat "$W/o/$CUR-$1" 2>/dev/null; }
rc_of() { cat "$W/o/$CUR-$1.rc" 2>/dev/null; }
ended() { [ -s "$W/o/$CUR-$1.rc" ]; }
answered() { waitfor "${2:-30}" ended "$1"; [ "$(rc_of "$1")" = 0 ] && o "$1" | grep -q 'stub answer'; }
open_y() {   # open_y: eca open --yield; OUT RC MS
  local t0; t0=$(date +%s%N)
  OUT=$(timeout 40 aos req "$P" eca open --yield </dev/null 2>&1); RC=$?
  MS=$(( ($(date +%s%N) - t0) / 1000000 ))
}
S() { tmux -L "$SN" "$@" 2>>"$W/tmux.err"; }
screen_up() { S has-session -t "=$SN"; }
screen_gone() { ! screen_up; }
screen_ready() { S capture-pane -p -S - -t "$SN" | grep -q 'stub screen ready'; }
# the stub drops what was typed before it set its terminal raw (as a real program does): "ready" is written after that. Moves no session activity
screen_type() { waitfor 15 screen_ready; S send-keys -t "$SN" -l -- "$1"; S send-keys -t "$SN" Enter; }
screen_exit() { screen_type /exit; waitfor 15 screen_gone || ok screen-exits 1 "$(S capture-pane -p -t "$SN" 2>&1)"; }
line1() { A status | head -1; }
yline() { A status | grep -q '^yielded:'; }
no_yline() { ! yline; }
idle() { [ "$(line1)" = idle ]; }
# the usual start of a case: a round that runs 30 s with the one sentence "say-first ... SLEEP 30 t1 [words]"
running() {   # running [more words] -> waits until the CLI has the prompt
  ask_bg first -k "say-first SLEEP 30 t1 $*"
  waitfor 20 has '^PROMPT off .*say-first' || ok running 1 "$(A status; cat "$LG")"
  sleep 0.3
}
# held: a running round cut by open --yield, the screen open
held() {
  running "$@"
  open_y
  [ $RC = 0 ] && yline; ok held $? "rc=$RC $OUT $(A status)"
}
saved_groups() {   # one line a group of save.json: where kind ids yielded
  python3 -I -c 'import json,sys
for g in json.load(open(sys.argv[1])).get("groups", []):
    print(g.get("where"), g.get("kind"), ",".join(g["ids"]), "yielded=" + json.dumps(g.get("yielded")))' "$P/agent/save.json" 2>&1
}
