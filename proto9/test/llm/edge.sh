#!/usr/bin/env bash
# edge.sh: harness llm-edge: a UTF-16 JSON error body must not leak the key written with escapes, and hook_seal must not hang on a stuck second lookup.
# Runs edge.py against the home under test (imports of oaicli, aos_caller, prochook come from <home>/lib); no kernel, everything under <work>.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init llm-edge "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
python3 "$HERE/edge.py" "$H" "$W"
