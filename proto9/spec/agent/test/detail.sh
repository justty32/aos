# Checks message and flag splitting, strict history ranges, and long-history output.
set -o pipefail
. "${BASH_SOURCE[0]%/*}/check.sh"
setup "${AM_LLM:-}"
dirty=1
out=$(a ask words -t 2 together) || fail 'flags among words'
equal "$out" 'echo: words together' 'flags removed from message'
out=$(a ask -t 2 'fix the -t bug') || fail 'quoted flag-like word'
equal "$out" 'echo: fix the -t bug' 'quoted message'
out=$(a ask -t 2 -- include -x here) || fail 'message after --'
equal "$out" 'echo: include -x here' 'literal words after --'

printf '%0250d' 0 | a history append >/dev/null || fail 'append long entry'
idxs() {
  local want=$1 got; shift
  got=$(a history ls "$@" | cut -f1 | paste -sd ' ' -) || fail "history ls $*"
  equal "$got" "$want" "entry numbers for $*"
}
idxs '3 4 5' 3-5
idxs '5 6 7' 5-
idxs '5' -- -3
idxs '5 6 7' -3-
idxs '4 5 6' 4--2
idxs '5 6' -3--2
idxs '' -n 0
idxs '1 2 3 4 5 6 7' -n 99
out=$(a history ls -1) || fail 'read truncated history entry'
text=${out##*$'\t'}
[[ ${text:0:200} == "$(printf '%0200d' 0)" && ${text:200} != 0* && ${#text} -lt 250 ]] || fail 'default output did not truncate at 200'
out=$(a history ls -l -1) || fail 'read long history entry'
equal "${out##*$'\t'}" "$(printf '%0250d' 0)" 'untruncated history'

range_error() {
  local expected=$1 out rc; shift
  out=$(a history "$@"); rc=$?
  [[ -n $expected && $rc == 2 && $out == *"$expected"* ]] || fail "history $*: exit $rc: $out"
}
before=$(a history ls -a -j) || fail 'read history before refusals'
range_error "$AM_RANGE_OUTSIDE" ls 8-3
range_error "$AM_RANGE_REVERSED" ls -1--3
range_error "$AM_RANGE_OUTSIDE_ZERO" rm 0
range_error "$AM_RANGE_BAD_ALL" rm -- --all
range_error 'bad entry number' set -2-
range_error 'takes a count' ls -n -3
out=$(a history ls 2 3); rc=$?
[[ $rc == 2 && $out =~ [[:alpha:]] ]] || fail 'two ranges did not refuse'
equal "$(a history ls -a -j)" "$before" 'refusals left history unchanged'
a history rm --all >/dev/null || fail 'history rm --all'
range_error "$AM_RANGE_EMPTY" ls -1
