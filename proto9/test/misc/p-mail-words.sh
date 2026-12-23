#!/usr/bin/env bash
# p-mail-words.sh: the [mail] line tells an agent that has the tools mail_show and mail_send to call them, any other the commands; mail_notify and mail_gate alike.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init mail-words "$1" "$2"
rm -rf "$W"; mkdir -p "$W/work"
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
aos-boot "$R" >"$W/boot" 2>&1 || { echo "FAIL boot"; sed 's/^/  | /' "$W/boot"; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
R=$(realpath "$R")
for n in tools plain gate; do
  aos req "$R" kernel exec --name $n --cwd "$W/work" "$H/src/fsm-text" >/dev/null 2>&1; X=$R/kernel/procs/$n
  for i in $(seq 100); do aos req "$X" agent status >/dev/null 2>&1 && break; sleep 0.1; done
  aos req "$X" agent llm set "$H/lib/llm/fake-llm" >/dev/null
done
aos req "$R/kernel/procs/plain" agent tools rm mail_send
aos req "$R/kernel/procs/gate" agent hook new_mail rm mail_notify
aos req "$R/kernel/procs/gate" agent hook new_mail add --name gate -- "$H/lib/agent/mail/mail_gate" >/dev/null
put() { printf '{"id":1,"from":"/x/y","to":"%s","title":"%s"}' "$R/kernel/procs/$1" "$2" | aos req "$R/kernel/procs/$1" agent mail put >/dev/null; }
said() {   # said AGENT TITLE: how the line about that letter tells it to read and reply
  local got
  for i in $(seq 100); do
    got=$(aos req "$R/kernel/procs/$1" agent history ls -a -j | sed -n "s/^.*\"text\": \"\[mail\][^\"]*: $2\. \(Read: [^\"]*\)\".*$/\1/p" | head -1)
    [ -n "$got" ] && { echo "$got"; return; }; sleep 0.1
  done
  return 1
}
TOOL='Read: call mail_show with n = 1 and keep = true (without keep it is gone after reading). Reply: call mail_send with re = 1.'
for n in tools plain gate; do put $n first; done
t tools-told 0 "$TOOL" '' said tools first
t commands-told 0 'Read: mail show <n> (gone after reading; add --keep to keep it). Reply: mail send --re <n>.' '' said plain first
t gate-the-same 0 "$TOOL" '' said gate first
# several letters in one line (they came while it was stopped): <n>, and the tools as well
aos req "$R" kernel kill tools >/dev/null; put_stopped() {
  printf '{"id":%s,"from":"/x/y","to":"%s","title":"%s"}' "$1" "$R/kernel/procs/tools" "$2" | "$R/kernel/procs/tools/agent/mail/.exec" put >/dev/null 2>&1
}
put_stopped 2 second; put_stopped 3 third
aos req "$R" kernel start tools >/dev/null
t several-letters 0 "${TOOL//= 1/= <n>}" '' said tools '.*third.*first'
finish
