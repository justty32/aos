#!/usr/bin/env bash
# p-help-words.sh: checks that a refused word, help of a several-word action, aos help of a thing that answers nothing and ext help on a level that takes no names say true things.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init help-words "$1" "$2"
rm -rf "$W"; mkdir -p "$W/work" "$W/plain"
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
timeout 60 aos-boot "$R" >"$W/boot" 2>&1 || { echo "FAIL boot"; sed 's/^/  | /' "$W/boot"; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
R=$(realpath "$R"); P=$R/kernel/procs
a() { timeout 10 aos "$@" </dev/null; }
for s in f:fsm-text dead:fsm-text llm:llm eck:eca-kernel user:human; do
  a req "$R" kernel exec --name "${s%:*}" --log log --cwd "$W/work" "$H/src/${s#*:}" >/dev/null 2>&1
done
F=$P/f; DEAD=$P/dead; LLM=$P/llm; ECK=$P/eck; USR=$P/user
wait_for() { for i in $(seq 100); do a req "$@" >/dev/null 2>&1 && return; sleep 0.1; done; echo "FAIL no answer: $*"; fail=$((fail+1)); }
wait_for "$F" agent status; wait_for "$DEAD" agent status; wait_for "$LLM" state; wait_for "$ECK" state; wait_for "$USR" agent status
a req "$USR" ext add attention >/dev/null
a req "$R" kernel kill dead >/dev/null
for i in $(seq 100); do a req "$DEAD" state >/dev/null 2>&1 || break; sleep 0.1; done

# nothing answers: exit 1, stdout empty, one line on stderr naming X
silent() {      # silent NAME X WORDS...
  local name=$1 x=$2 out rc; shift 2
  out=$(a help "$x" "$@" 2>"$W/err"); rc=$?
  check "$name" "1 0 1 1" "$rc ${#out} $(wc -l <"$W/err") $(grep -cF -- "$x takes no requests now" "$W/err")" "$W/err"
}
check() {       # check NAME WANT GOT [FILE shown on failure]
  if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; echo "  | want $2, got $3"; [ -z "$4" ] || sed 's/^/  | /' "$4"; fi
}
silent stopped-agent "$DEAD" agent
silent stopped-agent-two-words "$DEAD" agent mail
silent plain-folder "$W/plain" zz
silent toolbox-word "$H/tool" read_file
: >"$W/plain/note"
a help "$W/plain" note zz >"$W/out" 2>"$W/err"      # the first word is a file: its help is the next thing to type
check file-under-folder "1 1" "$? $(grep -cF "$W/plain/note is a file: aos help $W/plain/note" "$W/err")" "$W/err"
a help "$R" kernel >"$W/out" 2>"$W/err"
check running-help-quiet "0 0" "$? $(wc -c <"$W/err")" "$W/err"

# a word the level has, refused for what came with it
refused() {     # refused NAME TEXT X WORDS...: exit 2, TEXT said, not called an unknown word
  local name=$1 text=$2 x=$3 rc; shift 3
  a req "$x" "$@" >"$W/out" 2>&1; rc=$?
  check "$name" "2 1 0" "$rc $(grep -cF -- "$text" "$W/out") $(grep -c 'not a word' "$W/out")" "$W/out"
}
for x in root:$R llm:$LLM eck:$ECK; do
  n=${x%%:*}; x=${x#*:}
  refused "$n-log-args" 'log takes no arguments (nothing done); "help log" explains it' "$x" log -n 5
  refused "$n-state-args" 'state takes no arguments (nothing done); "help state" explains it' "$x" state junk
done
refused sweep-args 'attention sweep takes no arguments (nothing done); "attention help sweep" explains it' "$USR" attention sweep now
refused forward-words 'attention forward: not with these words (nothing done); usage: attention forward mail|talk; "attention help forward" explains it' \
  "$USR" attention forward
a req "$R" frobnicate >"$W/out" 2>&1
check unknown-word "2 1" "$? $(grep -c 'frobnicate: not a word this level takes' "$W/out")" "$W/out"

# help of an action of several words
body() { a help "$@" 2>&1 | grep -v '^# '; }
for x in root:$R llm:$LLM eck:$ECK; do
  n=${x%%:*}; x=${x#*:}
  a help "$x" ctl stop >"$W/out" 2>"$W/err"
  check "$n-help-ctl-stop" "0 $(body "$x" ctl)" "$? $(body "$x" ctl stop)" "$W/err"
  a help "$x" ctl junk >"$W/out" 2>"$W/err"
  check "$n-help-ctl-junk" 2 "$?" "$W/err"
done
a req "$LLM" ctl stop help >"$W/out" 2>&1
check ctl-stop-help "0 1" "$? $(grep -c '^ctl stop' "$W/out")" "$W/out"
a req "$LLM" state >"$W/out" 2>&1
check llm-still-runs 0 "$?" "$W/out"

# ext help
for x in root:$R llm:$LLM eck:$ECK; do
  n=${x%%:*}; x=${x#*:}
  a help "$x" ext >"$W/out" 2>"$W/err"
  check "$n-ext-rows" "0 1 1 1 2" "$? $(grep -c '^ls' "$W/out") $(grep -c '^add <name>' "$W/out") $(grep -c '^rm <name>' "$W/out") $(grep -c 'nothing can be taken on or off here' "$W/out")" "$W/out"
done
a help "$F" ext >"$W/out" 2>"$W/err"
check agent-ext-add "0 1" "$? $(grep -c 'take one on now' "$W/out")" "$W/out"
a req "$R" ext add agent >"$W/out" 2>&1
check kernel-ext-add "1 0" "$? $(grep -c 'only nothing can' "$W/out")" "$W/out"
finish
