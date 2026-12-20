#!/usr/bin/env bash
# fit-test.sh: harness fit-test: every listed (must-fit) pair whose spec has test/*.json is checked with --test, one cell at a time (they change things).
# Boots a kernel of its own at <work>/r, builds the objects (tree-*.sh). A third argument --real also builds tree-real-*.sh.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
. "$HERE/fitlib.sh"
fit_setup fit-test "$1" "$2" "${3:-}"
fit_tables
fit_cells --test 1 listed
fit_time fit-test 1
finish
