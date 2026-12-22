#!/usr/bin/env bash
# fit.sh: harness fit: every spec folder with decl files is checked against every live object of the fixture; fits exactly where the kinds-*.tsv tables say.
# Boots a kernel of its own at <work>/r, builds the objects (tree-*.sh), then runs the cells 8 at a time; a cell that times out is run again alone (SLOW).
# A third argument --real also builds tree-real-*.sh.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
. "$HERE/fitlib.sh"
fit_setup fit "$1" "$2" "${3:-}"
fit_tables
fit_cells "" 8 ""
fit_time fit 8
finish
