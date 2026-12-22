#!/usr/bin/env bash
# tree-proc-hookns.sh: fixture of proc/hook and proc/ns: a proclib proc holding hooks, the agent hook endpoint, two procs started shut in (sourced by fit; R W H SPEC, obj, need, waitfor).
# hook-proc: a proc with domain "holder" and the hook mixin (events before_go, before_stop); hook-dom is its aspect X/holder, where `aos req X hook ls` reaches the hooks (R D hook == R/D hook).
mkdir -p "$W/phsrc/hook" "$W/phsrc/ns"
cat > "$W/phsrc/hook/.exec" <<PY
#!/usr/bin/env python3
import os, sys
sys.path.insert(0, "$H/lib/base"); sys.path.insert(0, "$H/lib/proc/hook"); sys.path.insert(0, "$H/lib/proc")
import aos_path  # noqa: F401
import aos_lib as L
import proclib as P
from prochook import HookMixin
class Holder(HookMixin, P.Proc):
    DOMAIN = 'holder'
    def __init__(self, root):
        super().__init__(root)
        self.children = set()
        self.hook_setup('holder', ['before_go', 'before_stop'], os.path.join(self.dir, 'hooks.json'), 'holder proc')
        self.hooks_load()
    def fail_text(self, msg):
        return f'holder {self.root}: {msg}'
    def dom(self, argv, stdin, out):
        if argv and argv[0] == 'hook':
            return self.h_hook(argv[1:], out)
        return P.reply(out, 2, 'holder: only hook here')
sys.exit(Holder(os.environ['AOS_PROC_SELF']).run())
PY
chmod +x "$W/phsrc/hook/.exec"
PH_H=$(req "$R" kernel exec --log hook.log "$W/phsrc/hook") && obj hook-proc "$R/kernel/procs/$PH_H"
waitfor 10 req "$R/kernel/procs/$PH_H/holder" hook ls
req "$R/kernel/procs/$PH_H/holder" hook before_go add -- /bin/true >/dev/null 2>&1
req "$R/kernel/procs/$PH_H/holder" hook before_go add -b --name gate -- /bin/false >/dev/null 2>&1
req "$R/kernel/procs/$PH_H/holder" hook before_stop add -- /bin/true >/dev/null 2>&1
obj hook-dom "$R/kernel/procs/$PH_H/holder"
need hook-proc req "$R/kernel/procs/$PH_H" state
need hook-dom sh -c 'aos req "$1" hook before_go ls | grep -q "^gate	blockable	/bin/false$"' x "$R/kernel/procs/$PH_H/holder"
need hook-dom sh -c 'aos req "$1" hook ls | grep -q "^before_go	2$"' x "$R/kernel/procs/$PH_H/holder"
# agent-hook: the agent's own hook endpoint X/agent (the agent has `agent hook`, event new_mail, one hook by default)
obj agent-hook "$R/kernel/procs/$A/agent"
need agent-hook sh -c 'aos req "$1" hook ls | grep -q "^new_mail	1$"' x "$R/kernel/procs/$A/agent"

# ns-proc: a bare proclib proc started shut in (kernel exec --ns): fs given, net off, ps own. ns-open: the same with rest open, so no temp folder.
cat > "$W/phsrc/ns/.exec" <<PY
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
chmod +x "$W/phsrc/ns/.exec"
echo '{"fs":{},"net":"off","ps":"own"}' > "$W/phsrc/ns1.json"
echo '{"mem":"2G","env":["PATH","HOME","AOS_HOME"]}' > "$W/phsrc/ns2.json"
echo '{"fs":{"rest":"open","hide":["home"]},"net":"off"}' > "$W/phsrc/ns3.json"
PH_N=$(req "$R" kernel exec --log ns.log --ns "$W/phsrc/ns1.json" --ns "$W/phsrc/ns2.json" "$W/phsrc/ns") && obj ns-proc "$R/kernel/procs/$PH_N"
waitfor 10 req "$R/kernel/procs/$PH_N" state
need ns-proc req "$R/kernel/procs/$PH_N" state
need ns-proc test -f "$R/kernel/procs/$PH_N/ns/list.json"
need ns-proc test -d "$R/kernel/procs/$PH_N/ns/tmp"
PH_O=$(req "$R" kernel exec --log nso.log --ns "$W/phsrc/ns3.json" "$W/phsrc/ns") && obj ns-open "$R/kernel/procs/$PH_O"
waitfor 10 req "$R/kernel/procs/$PH_O" state
need ns-open req "$R/kernel/procs/$PH_O" state
need ns-open test -f "$R/kernel/procs/$PH_O/ns/list.json"
need ns-open test ! -d "$R/kernel/procs/$PH_O/ns/tmp"
