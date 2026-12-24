#!/usr/bin/env bash
# p-later-escape.sh: in a registered program, $$name and $$name/... stand for the text $name... ("Words with $" in base/req later).
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init later-escape "$1" "$2"
rm -rf "$W"; mkdir -p "$W/work"
R=$W/r; X=$R/kernel/procs/g
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
aos-boot "$R" >"$W/boot" 2>&1 || { echo "FAIL boot"; sed 's/^/  | /' "$W/boot"; finish; exit 1; }
aos req "$R" kernel exec --name g --cwd "$W/work" "$H/src/fsm-text" >/dev/null 2>&1
for i in $(seq 100); do aos req "$X" agent status >/dev/null 2>&1 && break; sleep 0.1; done
A() { timeout 20 aos req "$X" agent "$@" </dev/null; }
printf '#!/bin/sh\nfor a; do printf "[%%s]" "$a"; done >>"%s/argv"; echo >>"%s/argv"\n' "$W" "$W" >"$W/argv.sh"; chmod +x "$W/argv.sh"
A llm set "$H/lib/llm/fake-llm" >/dev/null

t add 0 argv.sh '' A hook cancelled add -- "$W/argv.sh" '$$ARGS' '$$HOME/x' 'a$$B' '$$' '$$1' '$B.txt' '$$AOS_HOME'
t listed-as-stored 0 1 '' eval 'A hook cancelled ls | grep -c -F "\$\$ARGS \$\$HOME/x a\$\$B \$\$ \$\$1 \$B.txt \$\$AOS_HOME"'
A ctl pause >/dev/null
m=$(A say x); A ctl cancel "$m" >/dev/null
for i in $(seq 50); do [ -s "$W/argv" ] && break; sleep 0.1; done
t run-with-text 0 '[$ARGS][$HOME/x][a$$B][$$][$$1][$B.txt][$AOS_HOME]' '' cat "$W/argv"
t refusal-names-escape 0 1 '' eval 'A hook cancelled add -- "$W/argv.sh" "\$HOME/x" | grep -c -F "write \"\$\$HOME/x\""'

cat >"$W/pure.py" <<'PY'
import sys
sys.dont_write_bytecode = True
sys.path[:0] = [sys.argv[1] + '/lib/base', sys.argv[1] + '/lib/base/req']
import aos_later as A
w = A.from_file('$$x $$y', '/d')
print(w, A.text(w))
try:
    A.replace(w)
except A.CannotCall as e:
    print('cannot:', 'not an absolute path' in str(e))
PY
t target-not-joined 0 $'[\'$$x\', \'$$y\'] $$x $$y\ncannot: True' '' python3 "$W/pure.py" "$H"
finish
