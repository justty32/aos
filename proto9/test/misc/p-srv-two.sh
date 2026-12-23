#!/usr/bin/env bash
# p-srv-two.sh checks that two trees with the same role each reach their own service, and that a tree with its link gone says so, never using the other.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init srv-two "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
case "$W" in "$HOME/aos/scratch/"?*) ;; *) echo 'srv-two: work must be below ~/aos/scratch/' >&2; exit 1;; esac
rm -rf "$W"; mkdir -p "$W/a" "$W/b"
RA=$W/a/r
RB=$W/b/r
ROLE=api-local
roots=()      # instances this test starts processes on

on_root() {   # on_root PID DIR
  [[ $1 =~ ^[1-9][0-9]*$ ]] &&
    tr '\0' '\n' 2>/dev/null <"/proc/$1/environ" | grep -Fxq -- "AOS_PROC_SELF=$2"
}

pids_on() {
  local d line state
  for d in /proc/[0-9]*; do
    line=$(cat "$d/stat" 2>/dev/null) || continue
    state=${line##*) }
    [[ -n $state && ${state%% *} != Z ]] || continue
    if on_root "${d##*/}" "$1"; then printf '%s\n' "${d##*/}"; fi
  done
}

cleanup() {
  local root pid
  aos-shutdown "$RA" >/dev/null 2>&1
  aos-shutdown "$RB" >/dev/null 2>&1
  for root in "${roots[@]}"; do
    for pid in $(pids_on "$root"); do kill -9 "$pid" 2>/dev/null; done
  done
}
trap cleanup EXIT

chk() {   # chk NAME MATCHED GOT (MATCHED is the exit code of the condition)
  if [ "$2" -eq 0 ]; then
    pass=$((pass+1)); echo "PASS $1"
  else
    fail=$((fail+1)); echo "FAIL $1"
    printf '  got: %s\n' "$3" | sed 's/^/  | /'
  fi
}

bad_setup() {   # bad_setup LABEL TEXT
  fail=$((fail+1)); echo "FAIL setup-$1"
  printf '%s\n' "$2" | sed 's/^/  | /'
  cleanup
  trap - EXIT
  finish
  exit 1
}

must() {   # must LABEL ROOT WORDS...: a request that has to succeed
  local label=$1 out; shift
  out=$(timeout 60 aos req "$@" 2>&1) || bad_setup "$label" "$out"
}

wait_for() {
  local end=$((SECONDS + 10))
  until "$@"; do
    (( SECONDS < end )) || return 1
    sleep 0.1
  done
}

answers() { timeout 10 aos req "$1" state >/dev/null 2>&1; }
no_link() { [[ ! -e $1 && ! -L $1 ]]; }

call() {   # call ROOT: one llm call through the role's link of that tree; sets OUT and RC
  OUT=$(printf '{"history":[{"role":"user","text":"x"}]}' | timeout 60 aos req "$1/kernel/srv/$ROLE" llm call work 2>&1); RC=$?
}

count() { if [[ -e $W/$1/calls ]]; then wc -l <"$W/$1/calls"; else echo 0; fi; }

steps() {   # steps ROOT TAG: the same for both trees; only TAG differs, in the fake model behind the service
  local root=$1 tag=$2 dir=$W/$2 svc me link text
  svc=$root/kernel/procs/svc; me=$root/kernel/procs/me; link=$root/kernel/srv/$ROLE
  cat >"$dir/fake" <<SH
#!/bin/sh
cat >/dev/null
echo call >>"$dir/calls"
echo '{"text":"answer from $tag","calls":[]}'
SH
  chmod +x "$dir/fake"
  printf '{"models":[{"name":"fake","llm":["%s"],"flags":[]}],"presets":[{"name":"work","model":"fake"}]}\n' "$dir/fake" >"$dir/conf.json"
  aos-boot --log log.txt "$root" >"$dir/boot" 2>&1 || bad_setup "boot-$tag" "$(cat "$dir/boot")"
  roots+=("$root" "$svc" "$me")
  must "exec-svc-$tag" "$root" kernel exec --name svc --log log "$H/src/fsm-text"
  wait_for answers "$svc" || bad_setup "svc-up-$tag" "$svc does not answer"
  mkdir -p "$svc/llm"; ln -s "$dir/conf.json" "$svc/llm/conf.json"
  must "ext-llm-$tag" "$svc" ext add llm
  must "srv-$tag" "$root" kernel srv svc "$ROLE"

  text=$(readlink -- "$link")
  [[ -n $text && $text != /* && $(realpath -m -- "$link") = "$(realpath -m -- "$svc")" ]]
  chk "link-own-$tag" "$?" "text=$text; leads to $(realpath -m -- "$link"); want $svc"
  call "$root"
  [[ $RC = 0 && $OUT = *"answer from $tag"* ]]
  chk "call-$tag" "$?" "rc=$RC $OUT"

  must "exec-me-$tag" "$root" kernel exec --name me --log log "$H/src/fsm-text"
  wait_for answers "$me" || bad_setup "me-up-$tag" "$me does not answer"
  must "llm-set-$tag" "$me" agent llm set '$AOS_HOME/bin/aos' req "$link" llm call work
  wait_for grep -qF -- "$link" "$me/agent/save.json" || bad_setup "llm-saved-$tag" "$(cat "$me/agent/save.json")"
  OUT=$(timeout 60 aos req "$me" agent ask hi 2>&1); RC=$?
  [[ $RC = 0 && $OUT = *"answer from $tag"* ]]
  chk "ask-$tag" "$?" "rc=$RC $OUT"
}

gone_checks() {   # gone_checks WAY: b has no link: its call says so, a is not called, and a still answers for itself
  local way=$1 before after agent
  wait_for no_link "$RB/kernel/srv/$ROLE"
  chk "$way-no-link-b" "$?" "$(ls -l "$RB/kernel/srv" 2>&1)"
  before=$(count a)
  call "$RB"
  printf '%s call in b: rc=%s %s\n' "$way" "$RC" "$OUT" >>"$W/b/refusals"
  [[ $RC != 0 && $OUT = *"takes no requests now"* && $OUT = *"$RB/kernel/srv/$ROLE"* && $OUT != *"answer from"* ]]
  chk "$way-call-b-fails" "$?" "rc=$RC $OUT"
  agent=$(timeout 60 aos req "$RB/kernel/procs/me" agent ask -t 20 hi 2>&1)
  printf '%s ask in b: %s\n' "$way" "$agent" >>"$W/b/refusals"
  [[ $agent = *"llm failed"*"$RB/kernel/srv/$ROLE takes no requests now"* && $agent != *"answer from"* ]]
  chk "$way-ask-b-says-so" "$?" "$agent"
  after=$(count a)
  [[ $before -gt 0 && $after = "$before" ]]
  chk "$way-a-not-called" "$?" "calls of a: before=$before after=$after"
  call "$RA"
  [[ $RC = 0 && $OUT = *"answer from a"* && $(count a) -eq $((before + 1)) ]]
  chk "$way-a-still-answers" "$?" "rc=$RC $OUT; calls of a: before=$before now=$(count a)"
}

steps "$RA" a
steps "$RB" b

must srv-rm-b "$RB" kernel srv --rm svc
gone_checks role-removed

must srv-again-b "$RB" kernel srv svc "$ROLE"
call "$RB"
[[ $RC = 0 && $OUT = *"answer from b"* ]]
chk role-back-call-b "$?" "rc=$RC $OUT"
# drop the message the failed ask left waiting, so that the agent of b runs on and asks its model afresh
must cancel-b "$RB/kernel/procs/me" agent ctl cancel
must kill-svc-b "$RB" kernel kill svc
gone_checks service-stopped

finish
