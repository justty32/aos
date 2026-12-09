#!/bin/bash
# aoskill.sh: on the scratch kernel from aostest.sh: kill (TERM path), kill -9 of the wrapper pid, see what is left and what the kernel says (p9-ns-probe-1209).
S=$HOME/.aos/scratch/p9ns; source $S/cleanenv.sh; K=$S/k
t=$(date +%s.%N); echo "-- kernel kill src-ro-alice: rc=$(aoscall $K kernel kill src-ro-alice; echo $?) in $(echo "$(date +%s.%N) - $t" | bc | cut -c1-4)s"
ls -a $K/kernel/procs/src-ro-alice | tr '\n' ' '; echo; tail -3 $K/kernel/procs/src-ro-alice/log
W=$(pgrep -f "sbx.py hide $S/h/src/alice"); echo "-- hide wrapper pid $W; inside: $(pgrep -P $(pgrep -P $W) -a | cut -c1-80)"
kill -9 $W; sleep 1.5
echo "-- after kill -9 of wrapper: ls -l: $(aoscall $K kernel ls -l | grep hide)"
echo "   leftover alice .exec processes: $(pgrep -af "src/alice/.exec" | cut -c1-90)"
ls -a $K/kernel/procs/src-hide-alice | tr '\n' ' '; echo
tail -4 $K/log
