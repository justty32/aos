#!/usr/bin/env bash
# fit-test.sh checks the pairs listed in tests-*.tsv with --test, one cell at a time; every require in a cell must pass.
# Boots a kernel of its own at <work>/r, builds the objects (tree-*.sh, then tree-test-*.sh). Usage: fit-test.sh HOME WORK [--real] [--spec Y]...
# --real also builds tree-real-*.sh; each --spec Y limits the rows run and the missing-row check to that spec (test/run passes neither).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
. "$HERE/fitlib.sh"
usage() { echo "usage: fit-test.sh HOME WORK [--real] [--spec Y]..." >&2; exit 2; }
[ $# -ge 2 ] || usage
HOME_ARG=$1; WORK_ARG=$2; shift 2; REALARG=(); declare -A FILT; NFILT=0
while [ $# -gt 0 ]; do
  case $1 in
    --real) REALARG=(--real);;
    --spec) shift; [ $# -gt 0 ] || usage; FILT[${1%/}]=1; NFILT=$((NFILT+1));;
    *) usage;;
  esac; shift
done
declare -A TSPEC PAIR; PAIRS=()
fit_tests() {   # fit_tests: specs with test/*.json into TSPEC; the rows of tests-*.tsv (deduplicated) into PAIRS; the table's own faults are FAILs
  local d f n s o l p
  while IFS= read -r d; do d=${d#"$SPEC"}; d=${d#/}; TSPEC[$d]=1; done < <(find "$SPEC" -type f -regex '.*/test/[^/]*\.json' -printf '%h\n' | sed 's#/test$##' | sort -u)
  for s in "${!FILT[@]}"; do [ -n "${TSPEC[$s]+x}" ] || bad "fit-test $s: no test/*.json"; done
  for f in "$FITDIR"/tests-*.tsv; do
    [ -e "$f" ] || continue; n=0
    while IFS=$'\t' read -r s o; do
      n=$((n+1)); case $s in ''|'#'*) continue;; esac
      [ "$NFILT" = 0 ] || [ -n "${FILT[$s]+x}" ] || continue
      if [ -z "${TSPEC[$s]+x}" ]; then bad "table $(basename "$f"):$n: spec $s has no test/*.json"
      elif [ -z "${OBJ[$o]+x}" ]; then bad "table $(basename "$f"):$n: unknown object $o"
      elif [ -z "${PAIR[$s|$o]+x}" ]; then PAIR[$s|$o]=1; PAIRS+=("$s|$o"); fi
    done < "$f"
  done
  for s in $(printf '%s\n' "${!TSPEC[@]}" | sort); do
    [ "$NFILT" = 0 ] || [ -n "${FILT[$s]+x}" ] || continue
    l=0; for p in "${PAIRS[@]}"; do [[ $p == "$s|"* ]] && l=1; done
    [ "$l" = 1 ] || bad "fit-test $s: no object listed to test"
  done
}
fit_run() {   # fit_run: each pair in turn, decl-check --test; PASS/FAIL, then TIME cell
  local p s o t0 r rc
  for p in "${PAIRS[@]}"; do
    s=${p%%|*}; o=${p#*|}; t0=$(now)
    r=$("$DECL_CHECK" "${OBJ[$o]}" --spec "$SPEC/$s" --test 2>&1 </dev/null); rc=$?
    if [ "$rc" = 0 ] && awk -F '\t' '$1 == "summary" { ok = ($5 ~ /, 0 optional failed, /) } END { exit !ok }' <<< "$r"; then
      ok "fit-test $s $o"
    else
      bad "fit-test $s $o"; echo "  want fits"; printf '%s\n' "$r" | sed 's/^/  | /'
    fi
    echo "TIME cell $s $o $(secs "$t0" "$(now)")"
  done
}
fit_setup fit-test "$HOME_ARG" "$WORK_ARG" "${REALARG[@]}"
fit_tree_test
fit_tests
fit_run
echo "TIME fit-test: ${#PAIRS[@]} cells, ${#TSPEC[@]} specs with test x ${#OBJS[@]} objects, $(secs "$TB" "$(now)") s wall, boot+build $(secs "$T0" "$TB") s"
finish
