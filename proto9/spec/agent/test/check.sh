# Shares the fake-fixture guard, request helpers, and restoration for the agent tests.
fail() { printf '%s: %s\n' "${0##*/}" "$*" >&2; exit 1; }
x() { timeout --foreground 6s aos req "$AOS_OBJ" "$@"; }
a() { x agent "$@"; }
status_is() { local s; s=$(a status) && [[ ${s%%$'\n'*} == "$1" ]]; }
poll() {
  local i; for ((i=0; i<150; i++)); do "$@" && return 0; sleep .04; done
  return 1
}
line_id() { local id=${1##*$'\n'}; [[ -n $id && $id != *[[:space:]]* ]] || fail "missing id: $1"; printf '%s\n' "$id"; }
equal() { [[ $1 == "$2" ]] || fail "$3: wanted [$2], got [$1]"; }
listen_is() { local reply; reply=$(a listen "$1") || fail "listen $1: $reply"; equal "$reply" "$2" "listen $1"; }
setup() {
  a status >/dev/null 2>&1 || fail 'probe: agent status failed'
  [[ -n $1 && $AOS_OBJ == "$1" ]] || exit 0
  status_is idle || fail 'fixture is not idle'
  local h llm
  h=$(a history ls -a -j) && [[ -z $h ]] || fail 'fixture history must be empty'
  llm=$(a llm) || fail 'read fixture llm'
  equal "$llm" '$AOS_HOME/lib/llm/fake-llm --model fake' 'fixture llm'
  [[ -x $AM_FAKE && -x $AM_MODEL && -x $AM_TOOL && -x $AM_HOOK ]] || fail 'fixture helpers missing'
  tmp=$(mktemp -d "$AM_WORK/decl-test-XXXXXX") || fail mktemp
  tag=decl-test-$$
  dirty=0 model_changed=0 cwd_changed=0 paused=0 ask_pid=
  hooks=() tools=()
  trap 'rc=$?; cleanup "$rc" || { echo "agent fixture cleanup failed" >&2; rc=1; }; exit "$rc"' EXIT
  trap 'exit 1' HUP INT TERM
}
cleanup() {
  local h t rc=0 failed=$1
  if ((dirty && failed)); then a ctl cancel >/dev/null 2>&1 || :; fi
  : > "$tmp/release"
  if [[ -n $ask_pid ]]; then wait "$ask_pid" 2>/dev/null || :; fi
  for h in "${hooks[@]}"; do a hook "$h" rm "$tag" >/dev/null 2>&1 || rc=1; done
  if ((model_changed)); then a llm set '$AOS_HOME/lib/llm/fake-llm' --model fake >/dev/null 2>&1 || rc=1; fi
  if ((paused)); then a ctl resume >/dev/null 2>&1 || rc=1; fi
  if ((dirty)); then poll clean_history || rc=1; fi
  for t in "${tools[@]}"; do a tools rm "$t" >/dev/null 2>&1 || rc=1; done
  if ((cwd_changed)); then x cwd set "$orig_cwd" >/dev/null 2>&1 || rc=1; fi
  if [[ -f $tmp/system ]]; then a system set < "$tmp/system" >/dev/null 2>&1 || rc=1; fi
  if ((rc || failed)); then printf 'Fixture evidence kept at %s\n' "$tmp" >&2; else rm -rf -- "$tmp" || rc=1; fi
  return "$rc"
}
clean_history() { status_is idle && a clear >/dev/null 2>&1; }
record_model() {
  model_changed=1
  a llm set -- "$AM_MODEL" "$AM_FAKE" "$tmp" "$@" >/dev/null || fail 'set recording fake'
}
add_hook() {
  local event=$1; shift
  a hook "$event" add --name "$tag" "$@" >/dev/null || fail "add $event hook"
  hooks+=("$event")
}
add_tool() {
  local name=$1; shift
  a tools add "$@" >/dev/null || fail "add tool $name"
  tools+=("$name")
}
arm() { rm -f -- "$tmp/release" "$tmp/entered"; : > "$tmp/gate"; }
entered() { [[ -e $tmp/entered ]]; }
release() { : > "$tmp/release"; }
