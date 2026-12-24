#!/usr/bin/env bash
# tty.sh: harness ns-tty: a shut-in agent's reply shows control characters and non-UTF-8 bytes as "?" on the caller's terminal, raw to a pipe and when not shut in.
# No kernel: a fake tree <work>/k/kernel/procs: P shut in (ns/list.json), Q not; F, G the same over .in/.out; M shut in, its .sock mapped into a folder with an
# ESC in its name; <work>/O a folder outside whose .sock links to P's. tty.py serves them and runs aos on ptys and pipes (tty-srv.py).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init ns-tty "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
PY=
bye() { [ -n "$PY" ] && kill "$PY" 2>/dev/null; }   # the server is a thread of tty.py: it goes with it
trap bye EXIT
K=$W/k/kernel/procs; ESC=$(printf 'd\033')
mkdir -p "$K/P/ns" "$K/F/ns" "$K/M/ns" "$K/M/$ESC" "$K/Q" "$K/G" "$W/O"
for x in P F M; do echo '{}' > "$K/$x/ns/list.json"; done
for x in P Q; do   # X's programs as the install puts them
  mkdir -p "$K/$x/eca" "$K/$x/agent/mail"
  python3 -B -c 'import sys; h, x = sys.argv[1:]; sys.path.insert(0, h + "/lib/base"); import aos_mt
aos_mt.place_stub(x + "/eca", h + "/lib/agent/eca/eca-attach"); aos_mt.place_stub(x + "/agent/mail", h + "/lib/agent/mail/mail-exec")' "$H" "$K/$x" \
    || echo "ns-tty: place_stub failed for $x"
done
for x in F G; do mkfifo "$K/$x/.in" "$K/$x/.out"; done
printf '{"mapping": {".sock": "d\\u001b/.sock"}}\n' > "$K/M/meta.json"
ln -s "$K/P/.sock" "$W/O/.sock"
python3 -B "$HERE/tty.py" "$H" "$W" & PY=$!
wait "$PY"; rc=$?; PY=
if read -r pass fail < "$W/count"; then :; else pass=0; fail=1; fi
[ "$rc" = 0 ] || { fail=$((fail+1)); echo "FAIL tty.py-ran (exit $rc)"; }
finish
