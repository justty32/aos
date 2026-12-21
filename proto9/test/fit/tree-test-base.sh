#!/usr/bin/env bash
# tree-test-base.sh: the object the test/ checks of base change (line decl-wave2-1221): base-ext, an agent of its own whose ext top and agent level the ext tests add to and remove from.
BT_A=$(aos req "$R" kernel exec "$H/src/fsm-text") && obj base-ext "$R/kernel/procs/$BT_A"
waitfor 10 aos req "$R/kernel/procs/$BT_A" agent status
need base-ext aos req "$R/kernel/procs/$BT_A" ext ls
need base-ext aos req "$R/kernel/procs/$BT_A" agent ext ls
