#!/bin/bash
# aosnest.sh: a hidden-mode kernel under the scratch kernel, a hidden-mode alice under it (bwrap in bwrap), and a plain subagent under a hidden alice (p9-ns-probe-1209).
S=$HOME/.aos/scratch/p9ns; source $S/cleanenv.sh; K=$S/k
id=$(aoscall $K kernel exec $S/src-hide-kernel); echo "exec kernel rc=$? id=$id"; K2=$K/kernel/procs/$id; sleep 1
echo "-- K2 state: $(aoscall $K2 state | head -1)"
id2=$(aoscall $K2 kernel exec $S/src-hide-alice 2>&1); echo "exec alice under K2 rc=$? out=$id2"
X2=$K2/kernel/procs/$id2; sleep 1
echo "-- ask (from outside, 2 layers in): $(timeout 20 aoscall $X2 agent ask hi 2>&1 | tail -1)"
echo "-- K2 ls -l: $(aoscall $K2 kernel ls -l)"
echo "-- process tree:"; ps -o pid,ppid,pgid,args -u $(id -u) --forest | grep -E "sbx.py|bwrap|src/(alice|kernel)/.exec" | grep -v grep | cut -c1-140
echo "-- subagent under hidden alice (as-kernel):"
X=$K/kernel/procs/src-hide-alice; aoscall $K kernel start src-hide-alice >/dev/null; sleep 1
sub=$(aoscall $X kernel exec $S/h/src/alice 2>&1); echo "   exec rc=$? out=$sub"
[ -n "$sub" ] && echo "   ask sub: $(timeout 20 aoscall $X/kernel/procs/$sub agent ask yo 2>&1 | tail -1)"
echo "-- kill outer K2 (should stop its tree)"; aoscall $K kernel kill $id; sleep 0.5
echo "   K2 ls -l after: $(aoscall $K2 kernel ls -l 2>&1 | head -2)"; tail -3 $K2/log
ps -o pid,args -u $(id -u) | grep -E "sbx.py hide" | grep -v grep | cut -c1-120
