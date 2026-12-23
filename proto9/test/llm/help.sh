#!/usr/bin/env bash
# help.sh: harness llm-help: every llm we ship answers `help` ("help" in aos-spec/llm/main): lines "word TAB sentence", exit 0, nothing on stderr, no model call and no stdin read. No kernel needed.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init llm-help "$1" "$2"
rm -rf "$W"; mkdir -p "$W"

chk() {   # chk NAME CMD...: run CMD with stdin per $IN; exit 0, stdout non-empty with a TAB in every line, stderr empty, within 5 s
  local name=$1; shift
  local out rc
  case "$IN" in
    null) out=$(timeout 5 "$@" 2>"$W/err" </dev/null); rc=$?;;
    never) out=$(timeout 5 "$@" 2>"$W/err" < <(exec sleep 7)); rc=$?;;      # a stdin that never ends: a program that reads it would time out
    closed) out=$(timeout 5 "$@" 2>"$W/err" <&-); rc=$?;;
  esac
  if [ "$rc" = 0 ] && [ -n "$out" ] && ! printf '%s\n' "$out" | grep -qv "$(printf '\t')" && [ ! -s "$W/err" ]; then
    pass=$((pass+1)); echo "PASS $name"
  else
    fail=$((fail+1)); echo "FAIL $name"
    printf '  rc=%s\n  stdout:\n%s\n  stderr:\n%s\n' "$rc" "$out" "$(cat "$W/err")" | sed 's/^/  | /'
  fi
}

L=$H/lib
# program: how it is called with help; some need their own first word
for spec in "llm/fake-llm" "llm/human-llm" "llm/openai-text" "llm/openai-image" "llm/openai-step" "llm/openai-image-gen" "agent/eca/eca-llm claude" "agent/wca/webchat-llm W"; do
  prog=${spec%% *}; pre=${spec#"$prog"}; pre=${pre# }
  n=$(basename "$prog")
  for IN in null closed; do chk "$n-help-stdin-$IN" "$L/$prog" $pre help; done
  IN=never; chk "$n-help-stdin-never" "$L/$prog" $pre help
  IN=null; chk "$n-model-help" "$L/$prog" $pre --model x help
done
# help alone does not need the program's required flags, and `help` as a flag's value is not the word
out=$(timeout 5 "$L/llm/fake-llm" --model help </dev/null 2>&1); rc=$?
if [ "$rc" = 2 ]; then pass=$((pass+1)); echo "PASS fake-llm-model-help-is-a-value"
else fail=$((fail+1)); echo "FAIL fake-llm-model-help-is-a-value (rc=$rc: $out)"; fi
finish
