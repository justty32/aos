#!/bin/bash
# aostest.sh: a scratch kernel with alice (fake model) plain, under bwrap ro, under bwrap hide; state, agent ask, ls -l, kill (p9-ns-probe-1209).
S=$HOME/.aos/scratch/p9ns; source $S/cleanenv.sh
K=$S/k; rm -rf $K/kernel/procs/* 2>/dev/null
kernel $K & KP=$!; echo "kernel pid $KP"; echo $KP > $S/kernel.pid
for i in $(seq 50); do [ -S $K/.sock ] && break; sleep 0.1; done
for src in $S/h/src/alice $S/src-ro-alice $S/src-hide-alice; do
  n=$(basename $src); echo "=== $n"
  id=$(aoscall $K kernel exec $src); echo "exec rc=$? id=$id"
  X=$K/kernel/procs/$id; sleep 1
  echo "-- state: $(aoscall $X state 2>&1 | head -2 | tr '\n' ' ') rc=$?"
  echo "-- ask: $(timeout 20 aoscall $X agent ask hello 2>&1 | tail -2 | tr '\n' ' ')"
  echo "-- procs: $(timeout 5 aoscall $K kernel procs $id state 2>&1 | head -1)"
done
echo "=== ls -l"; aoscall $K kernel ls -l
ps -o pid,pgid,ppid,args --ppid $KP | cut -c1-150
