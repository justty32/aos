#!/bin/bash
# aosmin2.sh: a tool call from alice (fake model) under the smallest list, then with the tool folder listed (p9-ns-probe-1209).
S=$HOME/.aos/scratch/p9ns; source $S/cleanenv.sh; K=$S/k
for l in "--ro $S/h/lib --ro $S/h/src/alice" "--ro $S/h/lib --ro $S/h/src/alice --ro $S/h/tool"; do
  aoscall $K kernel rm --kill src-min-alice >/dev/null 2>&1
  printf "/usr\n%s\n" "$l" > $S/min.list; aoscall $K kernel exec $S/src-min-alice >/dev/null
  echo "== list: ${l//$S/S}"; timeout 20 aoscall $K/kernel/procs/src-min-alice agent ask 'use add {"a": 2, "b": 3}' 2>&1 | tail -3
  aoscall $K/kernel/procs/src-min-alice agent status 2>&1 | grep -i warn | head -3
  grep -i "warn" $K/kernel/procs/src-min-alice/log | head -3
done
aoscall $K kernel rm --kill src-min-alice >/dev/null 2>&1
