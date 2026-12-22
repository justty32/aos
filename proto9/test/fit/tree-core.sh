#!/usr/bin/env bash
# tree-core.sh: the core fixture builder: root, kernel, proc, agent, stopped, folder (sourced by fit and fit-test; has R W H SPEC, obj, need, waitfor).
FAKE=$H/lib/llm/fake-llm
req() { aos req "$@"; }
obj root "$R"
need root req "$R" kernel ls

K=$(req "$R" kernel exec --log kernel.log "$H/src/kernel") && obj kernel "$R/kernel/procs/$K"
waitfor 10 req "$R/kernel/procs/$K" kernel ls
need kernel req "$R/kernel/procs/$K" kernel ls

# proc: a bare proc built on proclib.py (domain "bare"), no ext list, no log asked
mkdir -p "$W/procsrc"
cat > "$W/procsrc/.exec" <<PY
#!/usr/bin/env python3
import os, sys
sys.path.insert(0, "$H/lib/base")
import aos_path  # noqa: F401
import aos_lib as L
import proclib as P
class Bare(P.Proc):
    DOMAIN = 'bare'
    def dom(self, argv, stdin, out):
        return P.reply(out, 2, 'bare: nothing to ask here')
sys.exit(Bare(os.environ['AOS_PROC_SELF']).run())
PY
chmod +x "$W/procsrc/.exec"
N=$(req "$R" kernel exec --log proc.log "$W/procsrc") && obj proc "$R/kernel/procs/$N"
waitfor 10 req "$R/kernel/procs/$N" state
need proc req "$R/kernel/procs/$N" state

# agent: fsm-text with its llm on the fake; no say is ever sent
A=$(req "$R" kernel exec "$H/src/fsm-text") && obj agent "$R/kernel/procs/$A"
waitfor 10 req "$R/kernel/procs/$A" agent status
req "$R/kernel/procs/$A" agent llm set "$FAKE" fake >/dev/null 2>&1
need agent sh -c 'aos req "$1" agent llm | grep -qF "$2"' x "$R/kernel/procs/$A" "$FAKE"
need agent req "$R/kernel/procs/$A" agent status
need agent req "$R/kernel/procs/$A" agent timer help add
need agent req "$R/kernel/procs/$A" agent mail ls

# stopped: a second agent, stopped with ctl stop; its folder stays (meta.json, agent/, ext/) but it has no sock and no state
S=$(req "$R" kernel exec "$H/src/fsm-text") && obj stopped "$R/kernel/procs/$S"
waitfor 10 req "$R/kernel/procs/$S" agent status
req "$R/kernel/procs/$S" ctl stop >/dev/null 2>&1
stopped() { [ ! -S "$R/kernel/procs/$S/.sock" ] && [ -d "$R/kernel/procs/$S" ]; }
waitfor 10 stopped
need stopped stopped

mkdir -p "$W/plain"; obj folder "$W/plain"
need folder test -d "$W/plain"
