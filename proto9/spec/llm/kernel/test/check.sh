#!/usr/bin/env bash
# Shares fixture guards, requests, bounded polls, and cleanup for llm/kernel tests.
fail() { printf '%s: %s\n' "${0##*/}" "$*" >&2; exit 1; }
x() { aos req "$AOS_OBJ" "$@"; }
l() { x llm "$@"; }
call() { printf '%s' "$body" | l call "$@"; }
poll() {
  local i n=$1; shift
  for ((i=0; i<n; i++)); do
    "$@" && return 0
    sleep .04
  done
  return 1
}
status_is() { local s; s=$(l status) && [[ ${s%%$'\n'*} = "$1" ]]; }
queue_get() { queue=$(l queue) && head=${queue%%$'\n'*}; }
empty_queue() { queue_get && [[ $head =~ ^running\ 0/[0-9]+\ waiting\ 0($|\;\ ) ]] && [[ $queue = "$head" ]]; }
ledger_dir=$AOS_OBJ/llm/ledger
hook_names=() undo_hold=0
declare -A clients=()
cleanup() {
  local n p rc=0
  for p in "${clients[@]}"; do kill "$p" 2>/dev/null; wait "$p" 2>/dev/null; done
  for n in "${hook_names[@]}"; do l hook before_call rm "$n" >/dev/null 2>&1 || rc=1; done
  if ((undo_hold)); then l go --from "$tag" >/dev/null 2>&1 || rc=1; fi
  if [[ -n ${ledger_backup:-} ]]; then
    if poll 20 empty_queue; then
      rm -rf -- "$ledger_dir" || rc=1
      if [[ -d $ledger_backup/ledger ]]; then cp -a -- "$ledger_backup/ledger" "$ledger_dir" || return 1; fi
    else
      printf 'Queue did not drain; ledger backup kept at %s\n' "$ledger_backup" >&2
      return 1
    fi
  fi
  rm -rf -- "$tmp" || rc=1
  return "$rc"
}
begin() {
  l status >/dev/null 2>&1 || fail 'probe: X does not answer llm status'
  # Only the private fit-test objects opt into model calls or changes.
  [[ $AOS_OBJ == "$1" ]] || exit 0
  tmp=$(mktemp -d) || fail mktemp
  tag=decl-test-$$
  trap 'rc=$?; cleanup || { echo "llm test cleanup failed" >&2; rc=1; }; exit "$rc"' EXIT
  trap 'exit 1' HUP INT TERM
}
save_ledger() {
  empty_queue && [[ $head != *'; held by '* ]] || fail 'fixture must start idle and unheld'
  mkdir "$tmp/saved" || fail 'make ledger backup folder'
  if [[ -e $ledger_dir ]]; then cp -a -- "$ledger_dir" "$tmp/saved/ledger" || fail 'back up ledger'; fi
  ledger_backup=$tmp/saved
}
get_model() {
  local models
  models=$(l models) || fail 'list models'
  model=${models%%$'\t'*}
  [[ -n $model ]] || fail 'fixture has no model'
}
get_preset() {
  local presets line
  presets=$(l presets) || fail 'list presets'
  line=${presets%%$'\n'*}
  IFS=$'\t' read -r preset preset_model preset_flags <<< "$line"
  [[ -n $preset && -n $preset_model ]] || fail 'fixture has no preset'
}
add_hook() {
  local n=$1; shift
  l hook before_call add --name "$n" "$@" >/dev/null || fail "add hook $n"
  hook_names+=("$n")
}
spawn() {
  local key=$1; shift
  printf '%s' "$body" > "$tmp/$key.in" || fail 'save call input'
  aos req "$AOS_OBJ" llm call "$@" < "$tmp/$key.in" > "$tmp/$key.out" 2> "$tmp/$key.err" &
  clients[$key]=$!
}
reap() {
  local key=$1
  wait "${clients[$key]}"; got_rc=$?
  unset 'clients[$key]'
}
