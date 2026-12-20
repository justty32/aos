#!/usr/bin/env bash
# tree-proc-main.sh: the fixture builder of proc main (line decl-proc-1220): procl, a bare proc started with a log of 30 long lines, and the optional-word needs on core objects.
# procl: the same bare proclib proc as core "proc" but with up() writing X/state, started with --log log, so X/log exists and X log has something to cut (positive control of decl/log.json).
PM_SRC=$W/pm-src; mkdir -p "$PM_SRC"
sed 's/^sys.exit(Bare/Bare.up = lambda self: self.set_state("running")\nsys.exit(Bare/' "$W/procsrc/.exec" > "$PM_SRC/.exec"; chmod +x "$PM_SRC/.exec"
PM_ID=$(aos req "$R" kernel exec --log log "$PM_SRC") && obj procl "$R/kernel/procs/$PM_ID"
waitfor 10 aos req "$R/kernel/procs/$PM_ID" state
PM_X=$R/kernel/procs/$PM_ID
pm_fill() { local i; for i in $(seq 30); do printf '2026-12-20T00:00:00Z bare: line %s %s\n' "$i" "$(printf 'x%.0s' $(seq 60))" >> "$PM_X/log"; done; }
pm_fill
pm_cut() { local o; o=$(aos req "$PM_X" log) && [ "$(printf '%s\n' "$o" | wc -l)" -le 20 ] && [ "$(printf '%s\n' "$o" | wc -c)" -le 1025 ]; }
need procl aos req "$PM_X" state
need procl test -f "$PM_X/state"
need procl test -s "$PM_X/log"
need procl test "$(stat -c %a "$PM_X/log")" = 600
need procl pm_cut
# the optional words the core agent carries (cwd, src); the core proc, kernel and root do not
need agent aos req "${OBJ[agent]}" cwd
need agent aos req "${OBJ[agent]}" src
