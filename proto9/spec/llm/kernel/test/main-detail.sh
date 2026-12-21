#!/usr/bin/env bash
# Checks that the stand-alone kernel refuses to change the fixed domain list.
. "$AOS_SPEC/test/check.sh"
begin "${TL_KERNEL:-}"
before=$(x ext ls) || fail 'ext ls'
[[ $before == llm ]] || fail 'stand-alone L should carry only llm'
cp "$AOS_OBJ/meta.json" "$tmp/meta" || fail 'read instance record'
refused() {
  local out rc
  out=$(x ext "$@" 2> "$tmp/err"); rc=$?
  [[ $rc == 1 && $out =~ [A-Za-z] && ! -s $tmp/err ]] || fail "ext $*: expected exit 1 and an explanation on stdout"
  [[ $(x ext ls) == "$before" ]] && cmp -s "$AOS_OBJ/meta.json" "$tmp/meta" || fail "ext $* changed the domain list"
  l status >/dev/null || fail "ext $* took llm off"
}
refused add "$tag"
refused rm llm
