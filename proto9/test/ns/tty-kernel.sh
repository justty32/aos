# tty-kernel.sh: sourced by tty.sh: boots a real kernel at <work>/r, a kernel A under it, procs to be stopped and, with bwrap, shut-in procs exec'd in both.
# Sets R (empty when the boot failed). tty-hops.py adds the server folders and asks; aos-shutdown in tty.sh's EXIT trap ends all of it.
R=$W/r
mkdir -p "$W/hb" "$W/zz" "$W/zb"
cat > "$W/hb/.exec" <<'PY'
#!/usr/bin/env python3
import os, socket
os.chdir(os.environ['AOS_PROC_SELF'])      # a bare name: a sock path has a length limit
s = socket.socket(socket.AF_UNIX); s.bind('.sock'); s.listen(16)
def f(k, b): return b'%s %d\n' % (k, len(b)) + b
while True:
    c, _ = s.accept()
    try:
        if c.makefile('rb').readline():
            c.sendall(f(b'o', b'w\x1b[2J\xc2\x9b\x9b\xff\r\xe4\xb8\xad\n') + f(b'e', b'z\x07\x1b]0;t\x07\xc0\n') + b'x 7\n')
    except OSError:
        pass
    c.close()
PY
printf '#!/bin/sh\nexec sleep 300\n' > "$W/zz/.exec"; cp "$W/zz/.exec" "$W/zb/.exec"
chmod +x "$W/hb/.exec" "$W/zz/.exec" "$W/zb/.exec"
echo '{"fs":{"rest":"hidden","ro":["sys"]}}' > "$W/box.json"
setup() {   # setup NAME KERNEL WORDS...: one set-up request to KERNEL; a failure is a FAIL
  local n=$1 k=$2 out; shift 2
  out=$(aos req "$k" kernel "$@" 2>&1) && return 0
  fail=$((fail+1)); echo "FAIL hops-setup-$n"; printf '%s\n' "$out" | sed 's/^/  | /'
}
BOXED=
if ! out=$(aos-boot "$R" 2>&1); then
  fail=$((fail+1)); echo "FAIL hops-boot"; printf '%s\n' "$out" | sed 's/^/  | /'; R=
else
  R=$(realpath "$R")
  setup A "$R" exec --name A --log log "$H/src/kernel"
  for i in $(seq 100); do aos req "$R/kernel/procs/A" kernel ls >/dev/null 2>&1 && break; sleep 0.1; done
  setup zz "$R" exec --name zz "$W/zz"
  setup zz-kill "$R" kill zz
  if command -v bwrap >/dev/null; then
    BOXED=1
    setup hb "$R" exec --name hb --log log --ns "$W/box.json" "$W/hb"
    setup hb2 "$R/kernel/procs/A" exec --name hb2 --log log --ns "$W/box.json" "$W/hb"
    setup zb "$R" exec --name zb --ns "$W/box.json" "$W/zb"
    setup zb-kill "$R" kill zb
    for i in $(seq 100); do [ -S "$R/kernel/procs/hb/.sock" ] && [ -S "$R/kernel/procs/A/kernel/procs/hb2/.sock" ] && break; sleep 0.1; done
  else
    echo "(ns-tty: no bwrap: the cases with exec'd shut-in procs are not run)"
  fi
fi
