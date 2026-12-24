#!/usr/bin/env bash
# sock.sh: harness ns-sock: a namespace list may name a socket inside another proc's instance, or that whole instance; a FIFO in it is refused.
# Boots a kernel of its own at <work>/r; `srv` answers `pong` on a socket, `cli` is given just that socket and must get the answer.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init ns-sock "$1" "$2"
rm -rf "$W"; mkdir -p "$W/srv" "$W/cli"
R=$W/r
trap 'aos req "$R" kernel kill srv >/dev/null 2>&1; aos-shutdown "$R" >/dev/null 2>&1' EXIT
cat > "$W/srv/.exec" <<'PY'
#!/usr/bin/env python3
import os, socket
p = os.path.join(os.environ['AOS_PROC_SELF'], 'svc.sock')
s = socket.socket(socket.AF_UNIX); s.bind(p); s.listen(5)
while True:
    c, _ = s.accept(); c.sendall(b'pong'); c.close()
PY
chmod +x "$W/srv/.exec"
if ! out=$(aos-boot "$R" 2>&1); then echo "FAIL boot"; echo "$out" | sed 's/^/  | /'; fail=1; echo "$NAME: 0 pass, 1 fail"; exit 1; fi
R=$(realpath "$R")
out=$(aos req "$R" kernel exec --log srv.log "$W/srv" 2>&1); rc=$?
S=$R/kernel/procs/srv
for i in $(seq 50); do [ -S "$S/svc.sock" ] && break; sleep 0.1; done
if [ "$rc" != 0 ] || [ ! -S "$S/svc.sock" ]; then
  echo "FAIL srv-up"; printf '  exec rc=%s\n%s\n%s\n' "$rc" "$out" "$(cat "$S/srv.log" 2>/dev/null)" | sed 's/^/  | /'
  fail=$((fail+1)); echo "$NAME: $pass pass, $fail fail"; exit 1
fi

cat > "$W/cli/.exec" <<PY
#!/usr/bin/env python3
import os, socket, time
s = socket.socket(socket.AF_UNIX); s.connect("$S/svc.sock")
open(os.path.join(os.environ['AOS_PROC_SELF'], 'got'), 'w').write(s.recv(16).decode())
time.sleep(300)
PY
chmod +x "$W/cli/.exec"

# lst NAME PATH...: write the list <work>/NAME.json giving each PATH read only
lst() { local n=$1; shift; python3 -c 'import json,sys; print(json.dumps({"fs": {"ro": sys.argv[2:]}}))' x "$@" > "$W/$n.json"; }
cli() {   # cli NAME PATH: exec cli with a list of PATH (plus /usr, for python3); sets out rc
  lst "$1" "$2" /usr
  out=$(aos req "$R" kernel exec --log "$1.log" --ns "$W/$1.json" "$W/cli" 2>&1); rc=$?
}
given() {   # given NAME PATH: exec cli with a list of PATH; it must connect to the socket in S and get the reply
  rm -f "$R/kernel/procs/cli/got"
  cli "$1" "$2"
  local id=$out      # "cli-2"... when the entry of a killed "cli" is still there
  for i in $(seq 50); do [ "$rc" = 0 ] && [ -e "$R/kernel/procs/$id/got" ] && break; [ "$rc" = 0 ] || break; sleep 0.1; done
  got=$(cat "$R/kernel/procs/$id/got" 2>/dev/null)
  if [ "$rc" = 0 ] && [ "$got" = pong ]; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  exec rc=%s\n%s\n%s\n  got: %s\n' "$rc" "$out" "$(cat "$R/kernel/procs/cli/$1.log" 2>/dev/null)" "$got" | sed 's/^/  | /'; fi
  aos req "$R" kernel kill "$id" >/dev/null 2>&1
}
given sock-given "$S/svc.sock"
given instance-given "$S"

refused() {   # refused NAME PATH: exec must fail and the kernel's list of procs must not change
  local before; before=$(aos req "$R" kernel ls 2>&1)
  cli "$1" "$2"
  if [ "$rc" != 0 ] && [ "$(aos req "$R" kernel ls 2>&1)" = "$before" ]; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  exec rc=%s\n%s\n' "$rc" "$out" | sed 's/^/  | /'; fi
  aos req "$R" kernel kill cli >/dev/null 2>&1
}
mkfifo "$S/f"
refused fifo-refused "$S/f"
finish
