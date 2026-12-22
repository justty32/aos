#!/usr/bin/env bash
# tree-test-proc.sh: the objects the test/ checks of proc and proc/hook change (line decl-wave2-1221, sub-line proc): holders, proclib procs that fire their hook events and carry the optional words.
# A holder: domain "holder", hook mixin (events before_go, after_go), words `holder fire EVENT [JSON]` (exit 1 and the reason when a blocking hook says no), `holder slow SEC` (a call that waits
# until SEC s or the stop), `holder say TEXT` (a line on stderr, so into X/log), `cwd`, `cwd set PATH`, `ctl pause`, `ctl resume`. Sourced by fit-test only (R W H SPEC, obj, need, waitfor).
# tp-main: a holder without a log; tp-log: with a log; tp-hook: a holder whose hooks the hook test changes; tp-hookd: its aspect X/holder (where `aos req X hook ls` reaches the hooks).
mkdir -p "$W/tpsrc/holder"
cat > "$W/tpsrc/holder/.exec" <<PY
#!/usr/bin/env python3
import os, sys, time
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
        self.paused = False
        self.hook_setup('holder', ['before_go', 'after_go'], os.path.join(self.dir, 'hooks.json'), 'holder proc')
        self.hooks_load()
    def fail_text(self, msg):
        return f'holder {self.root}: {msg}'
    def stopping_now(self):
        with self.cv:
            self.cv.notify_all()
    def handle(self, argv, stdin, out):
        if argv == ['cwd']:
            out.write(os.getcwd() + '\n'); return 0
        if argv[:2] == ['cwd', 'set'] and len(argv) == 3:
            if not argv[2].startswith('/'):
                return P.reply(out, 1, 'cwd set: give an absolute path')
            if not os.path.isdir(argv[2]):
                return P.reply(out, 1, 'cwd set: not a folder: ' + argv[2])
            os.chdir(argv[2]); return 0
        if argv == ['ctl', 'pause']:
            self.paused = True; self.log('paused'); return 0
        if argv == ['ctl', 'resume']:
            self.paused = False; self.log('resumed'); return 0
        return super().handle(argv, stdin, out)
    def dom(self, argv, stdin, out):
        if argv and argv[0] == 'hook':
            return self.h_hook(argv[1:], out)
        if argv[:1] == ['fire'] and len(argv) in (2, 3):
            import json
            r = self.gate(argv[1], json.loads(argv[2]) if len(argv) == 3 else {'event': argv[1]})
            if r:
                return P.reply(out, 1, f'blocked by {r[0]}: {r[1]}')
            return 0
        if argv[:1] == ['slow'] and len(argv) == 2:
            t0 = time.monotonic()
            with self.cv:
                self.cv.wait_for(lambda: self.stopping, float(argv[1]))
            if self.stopping:
                return P.reply(out, 1, 'holder: stopping, call ended early')
            return 0
        if argv[:1] == ['say'] and len(argv) == 2:
            print('holder: ' + argv[1], file=sys.stderr, flush=True); return 0
        return P.reply(out, 2, 'holder: fire, slow, say, hook here')
sys.exit(Holder(os.environ['AOS_PROC_SELF']).run())
PY
chmod +x "$W/tpsrc/holder/.exec"
tp_start() { local id; id=$(aos req "$R" kernel exec "$@" "$W/tpsrc/holder") || return 1; waitfor 10 aos req "$R/kernel/procs/$id" state || return 1; echo "$id"; }
TP_M=$(tp_start) && obj tp-main "$R/kernel/procs/$TP_M"
TP_L=$(tp_start --log log) && obj tp-log "$R/kernel/procs/$TP_L"
TP_H=$(tp_start) && obj tp-hook "$R/kernel/procs/$TP_H" && obj tp-hookd "$R/kernel/procs/$TP_H/holder"
waitfor 10 aos req "$R/kernel/procs/$TP_H/holder" hook ls
for o in tp-main tp-log tp-hook; do
  for w in state cwd "ctl pause" "ctl resume" "holder slow 0"; do need $o aos req "${OBJ[$o]}" $w; done
done
need tp-main test ! -e "${OBJ[tp-main]}/log"
need tp-log test -f "${OBJ[tp-log]}/log"
need tp-log aos req "${OBJ[tp-log]}" holder say tp-control
need tp-hookd aos req "${OBJ[tp-hookd]}" hook ls
need tp-hook aos req "${OBJ[tp-hook]}" holder fire after_go
