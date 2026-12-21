#!/usr/bin/env bash
# tree-test-kernel-a.sh: the object the test/ checks of proc/kernel change (line decl-wave2-1221, sub-line kernel-a):
# ka-kern, a kernel of its own under root, so the tests start and stop children there.
KA_K=$(aos req "$R" kernel exec "$H/src/kernel") && obj ka-kern "$R/kernel/procs/$KA_K"
waitfor 10 aos req "$R/kernel/procs/$KA_K" kernel ls
need ka-kern aos req "$R/kernel/procs/$KA_K" kernel ls
need ka-kern test -S "$R/kernel/procs/$KA_K/kernel/.sock"
need ka-kern test -d "$R/kernel/procs/$KA_K/kernel/procs"
