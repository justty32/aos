#!/bin/bash
# socktest.sh: unix sockets across a bwrap / Landlock boundary, both directions (p9-ns-probe-1209).
cd "$(dirname "$0")"; D=$PWD
B=(bwrap --ro-bind / / --dev /dev --proc /proc --bind $D/root1 $D/root1 --die-with-parent)
H=(bwrap --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 --ro-bind /etc /etc
   --dev /dev --proc /proc --bind $D/root1 $D/root1 --ro-bind $D/sk.py $D/sk.py --remount-ro / --die-with-parent --unshare-all)
srv() { timeout 5 "$@" & SP=$!; sleep 0.5; }
echo "== 1 inside(ro-bind /) -> outside sock"; srv ./sk.py serve $D/outside/.sock 1; "${B[@]}" ./sk.py ask $D/outside/.sock; wait $SP
echo "== 2 outside -> sock made inside in bound root"; srv "${B[@]}" ./sk.py serve $D/root1/.sock 1; ./sk.py ask $D/root1/.sock; wait $SP
echo "== 3 same with --unshare-pid --unshare-net"
srv ./sk.py serve $D/outside/.sock 1; "${B[@]}" --unshare-pid --unshare-net ./sk.py ask $D/outside/.sock; wait $SP
srv "${B[@]}" --unshare-pid --unshare-net ./sk.py serve $D/root1/.sock 1; ./sk.py ask $D/root1/.sock; wait $SP
echo "== 4 hidden mode (--unshare-all): outside sock not listed, then bound in"
srv ./sk.py serve $D/outside/.sock 1; "${B[@]:0:0}" "${H[@]}" ./sk.py ask $D/outside/.sock; "${H[@]}" --bind $D/outside/.sock $D/outside/.sock ./sk.py ask $D/outside/.sock; wait $SP
echo "== 4b hidden mode: bind the outside FOLDER (sock recreated after start)"
srv "${H[@]}" --bind $D/outside $D/outside bash -c "sleep 1.5; ./sk.py ask $D/outside/.sock" ; sleep 0.2; timeout 3 ./sk.py serve $D/outside/.sock 1; wait $SP
echo "== 5 landlock: inside -> outside; outside -> inside; bind outside allowed dirs"
srv ./sk.py serve $D/outside/.sock 1; ./llrun.py $D/root1 -- ./sk.py ask $D/outside/.sock; wait $SP
srv ./llrun.py $D/root1 -- ./sk.py serve $D/root1/.sock 1; ./sk.py ask $D/root1/.sock; wait $SP
./llrun.py $D/root1 -- ./sk.py serve $D/outside/x.sock 1 2>&1 | tail -1
echo "== 6 abstract sock and TCP localhost from --unshare-net"
"${B[@]}" --unshare-net python3 -c "
import socket
try: socket.create_connection(('127.0.0.1',22),1); print('tcp ok')
except OSError as x: print('tcp fail:',x)
try: socket.create_connection(('1.1.1.1',443),2); print('net ok')
except OSError as x: print('net fail:',x)"
