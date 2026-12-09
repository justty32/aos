#!/bin/bash
# aosmin.sh: shrink the list alice (fake model) runs with under the hidden-mode sandbox and show the error each missing piece gives (p9-ns-probe-1209).
S=$HOME/.aos/scratch/p9ns; source $S/cleanenv.sh; K=$S/k
try() { # label, SBX_SYS, SBX_LIST
  aoscall $K kernel rm --kill src-min-alice >/dev/null 2>&1
  printf "%s\n%s\n" "$2" "$3" > $S/min.list; out=$(aoscall $K kernel exec $S/src-min-alice 2>&1); rc=$?
  if [ $rc = 0 ]; then a=$(timeout 15 aoscall $K/kernel/procs/src-min-alice agent ask hi 2>&1 | tail -1); echo "== $1: exec ok; ask: $a"
  else echo "== $1: exec rc=$rc: $(echo "$out" | tail -2 | tr '\n' ' ' | cut -c1-300)"; fi
}
try "usr+etc, h ro, no K"           /usr:/etc "--ro $S/h"
try "usr only, h ro"                /usr      "--ro $S/h"
try "usr+etc, no h"                 /usr:/etc ""
try "usr+etc, only h/lib+src/alice" /usr:/etc "--ro $S/h/lib --ro $S/h/src/alice"
try "usr+etc, only h/src/alice"     /usr:/etc "--ro $S/h/src/alice"
aoscall $K kernel rm --kill src-min-alice >/dev/null 2>&1
