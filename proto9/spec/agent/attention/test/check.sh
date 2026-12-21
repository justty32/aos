# Guards attention tests and restores the disposable node's queue and fixture mailboxes on exit.
set -uo pipefail
shopt -s dotglob nullglob
fail() { printf '%s: %s\n' "${0##*/}" "$*" >&2; exit 1; }
probe() {
  aos req "$AOS_OBJ" ext ls | grep -x attention >/dev/null && aos req "$AOS_OBJ" attention status >/dev/null
}
x() { "$AT2_HOME/bin/aos" req "$AOS_OBJ" "$@"; }
a() { x attention "$@"; }
m() { "$AT2_HOME/bin/aos" req "$1" agent mail "${@:2}"; }
expect() {
  local code=$1 got; shift
  out=$("$@"); got=$?
  [[ $got == "$code" ]] || fail "$*: expected exit $code, got $got: $out"
}
put() { local doc=$1; shift; a "$@" --from "$AT2_PEER" <<< "$doc"; }
item() { expect "$@"; id=${out##*$'\n'}; [[ -n $id && $id != *[[:space:]]* ]] || fail "missing last-line item id: $out"; }
# These expressions are fixed test assertions; received data is parsed as JSON, not executed.
jtest() { python3 -c 'import json,sys; d=json.load(sys.stdin); assert eval(sys.argv[1]), d' "$@"; }
rows_test() { python3 -c 'import json,sys; d=[json.loads(l) for l in sys.stdin if l.strip()]; assert eval(sys.argv[1]), d' "$@"; }
state_is() { a get -j "$1" | jtest 'd["state"] == sys.argv[2]' "$2" || fail "$1 is not $2"; }
start_listen() {
  "$AT2_HOME/bin/aos" req "$AOS_OBJ" attention listen -t "$1" "$2" </dev/null > "$tmp/listen" & client=$!
}
# Waits until the listener holds its socket to X (the request is then on its way), so withdraw, answer and detach hit a waiting listen.
wait_listen() {
  local i
  for ((i=0; i<200; i++)); do
    kill -0 "$client" 2>/dev/null || return 1
    ls -l "/proc/$client/fd" 2>/dev/null | grep -q 'socket:' && { sleep .1; return 0; }
    sleep .05
  done
  return 1
}
clean_mail() {
  local box=$1 list ids
  list=$(m "$box" ls -a) || return 1
  [[ -n $list ]] || return 0
  mapfile -t ids < <(cut -f1 <<< "$list")
  m "$box" rm "${ids[@]}" >/dev/null
}
restore() {
  local rc=0 f
  if [[ -n ${client:-} ]]; then kill "$client" 2>/dev/null; wait "$client" 2>/dev/null; fi
  if [[ ${restore_userstate:-0} == 1 ]]; then rm -f -- "$AT2_U/user-state.json" || rc=1; fi
  x ext rm attention >/dev/null || return 1
  [[ ! -e $dir/.sock && ! -L $dir/.sock ]] || return 1
  for f in "$dir"/*; do rm -rf -- "$f" || return 1; done
  cp -a -- "$tmp/saved/." "$dir/" || return 1
  if (( mail )); then clean_mail "$AT2_U" || rc=1; clean_mail "$AT2_PEER" || rc=1; fi
  x ext add attention >/dev/null || rc=1
  return "$rc"
}
begin() {
  probe || fail 'probe: X does not carry running attention'
  # No mutations or fixture mail unless both endpoints belong to this builder's private cell.
  [[ $AOS_OBJ == "${AT2_U:-}" ]] || exit 0
  local scratch
  scratch=$(realpath "$HOME/aos/scratch") || fail 'no scratch directory'
  [[ $AT2_U == "$scratch/"*/kernel/procs/at2-attention && ${AT2_PEER:-} == "${AT2_U%/*}/at2-peer" ]] || fail 'fixture endpoints not set'
  [[ ${AT2_HOME:-} == "$scratch/"* && -x $AT2_HOME/bin/aos && -S $AT2_PEER/.sock ]] || fail 'fixture peer or home is missing'
  [[ ! -L $AT2_U && ! -L $AT2_PEER && ! -L $AT2_U/attention ]] || fail 'fixture folders must not be links'
  mail=${1:-0}
  if (( mail )); then
    expect 0 m "$AT2_U" ls -a; [[ -z $out ]] || fail 'fixture user mailbox is not empty'
    expect 0 m "$AT2_PEER" ls -a; [[ -z $out ]] || fail 'fixture peer mailbox is not empty'
  fi
  expect 0 a ls --state all -j; [[ -z $out ]] || fail 'fixture queue is not empty'
  dir=$AT2_U/attention
  tag=decl-test-$$
  tmp=$(mktemp -d) || fail mktemp
  trap 'rc=$?; rm -rf -- "$tmp"; exit "$rc"' EXIT
  trap 'exit 1' HUP INT TERM
  mkdir "$tmp/saved" || fail 'make snapshot directory'
  # The fixture has no concurrent callers. Copy durable contents, never the live socket.
  local f
  for f in "$dir"/*; do
    [[ $f == "$dir/.sock" ]] && continue
    cp -a -- "$f" "$tmp/saved/" || fail 'save fixture attention folder'
  done
  trap 'rc=$?; if restore; then rm -rf -- "$tmp" || rc=1; else echo "fixture restore failed: $tmp/saved" >&2; rc=1; fi; exit "$rc"' EXIT
}
