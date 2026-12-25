#!/usr/bin/env bash
# p-attention-hooks.sh checks "Letters are passed on" in aos-spec/agent/attention/as-attention: conf.json "hooks": "keep"; and "Spoken rounds are passed on":
# a message id in an event that is no file name of the desk is refused.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init attention-hooks "$1" "$2"
rm -rf "$W"; mkdir -p "$W/work"; W=$(realpath "$W")
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
die() { fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$2" | sed 's/^/  | /'; finish; exit 1; }
eq() {   # eq NAME WANT GOT: exactly
  if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf 'want: %s\ngot: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
out=$(aos-boot "$R" 2>&1) || die boot "$out"
X=$R/kernel/procs/x
up() { local i; for i in {1..100}; do aos req "$X" agent status >/dev/null 2>&1 && return; sleep 0.1; done; die up "x does not answer"; }
out=$(aos req "$R" kernel exec --name x --log log.txt --cwd "$W/work" "$H/src/fsm-text" 2>&1) || die exec "$out"
up
hooks() {   # "new_mail=<shipped|mine|-> parked=<...>": the hook of each of the two names
  local ev name got
  for ev in new_mail:mail_to_user parked:talk_to_user; do
    name=${ev#*:}; ev=${ev%:*}
    got=$(aos req "$X" agent hook "$ev" ls 2>&1 | grep -w -- "$name")
    case $got in '') got=-;; *"$W/mine"*) got=mine;; *) got=shipped;; esac
    printf '%s=%s ' "$ev" "$got"
  done
}
again() { aos req "$R" kernel kill x >/dev/null 2>&1; aos req "$R" kernel start x >/dev/null 2>&1; up; }
printf '#!/bin/sh\nexit 0\n' >"$W/mine"; chmod +x "$W/mine"
change() {   # replace one hook, remove the other
  aos req "$X" agent hook new_mail rm mail_to_user >/dev/null 2>&1
  aos req "$X" agent hook new_mail add --name mail_to_user -- "$W/mine" >"$W/add" 2>&1 || die add "$(cat "$W/add")"
  aos req "$X" agent hook parked rm talk_to_user >/dev/null 2>&1
}
out=$(aos req "$X" ext add attention 2>&1) || die ext "$out"
eq added 'new_mail=shipped parked=shipped ' "$(hooks)"
change
eq changed 'new_mail=mine parked=- ' "$(hooks)"
again
eq default-puts-back 'new_mail=shipped parked=shipped ' "$(hooks)"

echo '{"hooks": "keep"}' >"$X/attention/conf.json"
change; again
eq keep-stays 'new_mail=mine parked=- ' "$(hooks)"
aos req "$X" ext rm attention >/dev/null 2>&1
eq removed-with-ext 'new_mail=- parked=- ' "$(hooks)"
out=$(aos req "$X" ext add attention 2>&1) || die ext-again "$out"
eq add-puts-both 'new_mail=shipped parked=shipped ' "$(hooks)"
aos req "$X" ext rm attention >/dev/null 2>&1
aos req "$X" agent hook new_mail add --name mail_to_user -- "$W/mine" >/dev/null 2>&1
out=$(aos req "$X" ext add attention 2>&1) || die ext-third "$out"
eq add-keeps-one-there 'new_mail=mine parked=shipped ' "$(hooks)"

echo '{"hooks": "never"}' >"$X/attention/conf.json"
again
eq wrong-is-default 'new_mail=shipped parked=shipped ' "$(hooks)"
eq wrong-said-once 1 "$(grep -c 'conf.json "hooks" is not' "$X/log.txt")"

# "forward talk" takes an event from any caller: its ids name files on the desk
mkdir -p "$X/human-desk/pending" "$X/human-desk/answer"
round() { printf '{"round": [{"from": "/a", "text": "%s"}]}\n' "$1"; }
round SECRET-OUTSIDE >"$X/outside.json"; round on-the-desk >"$X/human-desk/pending/m900.json"
talk() { printf '%s' "$1" | timeout 10 aos req "$X" attention forward talk 2>&1; echo "rc=$?"; }
bad() {   # bad NAME EVENT: exit 2, one line, no item
  local got; got=$(talk "$2")
  case $got in 'error: attention forward talk: stdin must be a JSON object, its "ids" a list, each a name of 1 to 64 '*'; nothing taken'$'\n''rc=2') got=refused;; esac
  eq "$1" refused "$got"
}
items() { aos req "$X" attention ls --state all 2>&1; }
bad talk-up-id '{"ids": ["../../outside"]}'
bad talk-second-id '{"ids": ["m900", "../../outside"]}'
bad talk-plus-id '{"ids": ["m900+m901"]}'
bad talk-number-id '{"ids": [900]}'
bad talk-ids-word '{"ids": "m900"}'
bad talk-ids-number '{"ids": 5}'
bad talk-not-object '[1]'
eq talk-no-item '' "$(items)"
eq talk-good-id 'rc=0' "$(talk '{"ids": ["m900"]}')"
case $(items) in *on-the-desk*) got=yes;; *) got=$(items);; esac
eq talk-good-item yes "$got"
finish
