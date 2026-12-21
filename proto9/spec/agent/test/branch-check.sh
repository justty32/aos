# Guards the private fake agent and restores the state changed by the branch declaration tests.
fail() { printf '%s: %s%s\n' "${0##*/}" "$*" "${tmp:+ (fixture evidence: $tmp)}" >&2; exit 1; }
x() { timeout --foreground 2.5s aos req "$AOS_OBJ" "$@"; }
a() { x agent "$@"; }
eq() { [[ $1 == "$2" ]] || fail "$3: expected [$2], got [$1]"; }
status_idle() { local s; s=$(a status) && [[ ${s%%$'\n'*} == idle ]]; }
mid() { local id=${1##*$'\n'}; [[ $id =~ ^m[0-9]+$ ]] || fail "missing message id: $1"; printf '%s\n' "$id"; }
wait_file() {
  local i; for ((i=0; i<60; i++)); do [[ -e $1 ]] && return 0; sleep .025; done
  fail "did not see $1"
}
one_event() {
  local files=() i folder=${2:-$tmp}
  for ((i=0; i<60; i++)); do
    files=("$folder/$1".*)
    if ((${#files[@]} == 1)); then printf '%s\n' "${files[0]}"; return; fi
    ((${#files[@]} < 2)) || fail "more than one $1 record"
    sleep .025
  done
  fail "did not see $1"
}
add_hook() {
  local event=$1 label=$2 action=$3 name=$tag-$2; shift 3
  hooks+=("$event:$name")
  a hook "$event" add --name "$name" "$@" -- "$AB_HELP" hook "$tmp" "$label" "$event" "$action" >/dev/null || fail "add $event/$label"
}
rm_hook() { a hook "$1" rm "$tag-$2" >/dev/null || fail "rm $1/$2"; }
add_tool() {
  tool=$tag-tool
  a tools add --name "$tool" -- "$AB_HELP" tool "$tmp" >/dev/null || fail 'add fixture tool'
}
set_recording_model() {
  model_changed=1
  a llm set -- "$AB_HELP" model "$tmp" "$AB_FAKE" >/dev/null || fail 'set recording fake model'
}
clear_rounds() {
  local i; for ((i=0; i<24; i++)); do
    if status_idle && a clear >/dev/null 2>&1; then return 0; fi
    a ctl cancel >/dev/null 2>&1 || :
    sleep .025
  done
  return 1
}
cleanup() {
  local failed=$1 h rc=0 list
  : > "$tmp/emit-release"
  : > "$tmp/tool-release"
  if [[ -n $bg ]]; then wait "$bg" 2>/dev/null || :; fi
  for h in "${hooks[@]}"; do a hook "${h%%:*}" rm "${h#*:}" >/dev/null 2>&1 || :; done
  if [[ -n $tool ]]; then a tools rm "$tool" >/dev/null 2>&1 || :; fi
  if ((dirty)); then clear_rounds || rc=1; fi
  if ((model_changed)); then a llm set -- '$AOS_HOME/lib/llm/fake-llm' --model fake >/dev/null || rc=1; fi
  if [[ -n $time_restore ]]; then a llm timeout "$time_restore" >/dev/null || rc=1; fi
  if ((ext_agent)); then a ext rm tools-call >/dev/null || rc=1; fi
  if ((ext_top)); then x ext rm eca >/dev/null || rc=1; fi
  list=$(a hook ls -a) && [[ $list == "$hooks_before" ]] || rc=1
  list=$(a tools ls) && [[ $list == "$tools_before" ]] || rc=1
  if ((!failed && !rc)); then rm -rf -- "$tmp" || rc=1; fi
  return "$rc"
}
setup_branch() {   # setup_branch [AB|AB2]: the prefix names the fixture agent this file works on; any other agent exits 0 after the probe
  a status >/dev/null 2>&1 || fail 'probe: agent status failed'
  local pre=${1:-AB} r w s h
  r=${pre}_ROOT w=${pre}_WORK s=${pre}_SRC h=${pre}_HELP
  [[ -n ${!r:-} && $AOS_OBJ == "${!r}" ]] || exit 0
  AB_WORK=${!w} AB_SRC=${!s} AB_HELP=${!h}
  [[ $(realpath -e -- "$AB_WORK") == "$HOME"/aos/scratch/* ]] || fail 'branch work is not in scratch'
  [[ $(realpath -e -- "$AOS_OBJ") == "$HOME"/aos/scratch/*/kernel/procs/ab-agent* ]] || fail 'branch agent is not in scratch'
  [[ -x $AB_FAKE && -x $AB_HELP ]] || fail 'missing fake fixture programs'
  status_idle || fail 'fixture is not idle'
  local s
  s=$(a history ls -a -j) && [[ -z $s ]] || fail 'fixture history is not empty'
  s=$(a llm) && [[ $s == '$AOS_HOME/lib/llm/fake-llm --model fake' ]] || fail 'unexpected fixture model'
  hooks_before=$(a hook ls -a) || fail 'read old hooks'
  tools_before=$(a tools ls) || fail 'read old tools'
  tmp=$(mktemp -d "$AB_WORK/decl-test-XXXXXX") || fail mktemp
  tag=decl-test-$$
  dirty=0 model_changed=0 ext_top=0 ext_agent=0 tool= time_restore= bg=
  hooks=()
  shopt -s nullglob
  trap 'rc=$?; cleanup "$rc" || { echo "branch fixture cleanup failed: $tmp" >&2; rc=1; }; exit "$rc"' EXIT
  trap 'exit 1' HUP INT TERM
}
