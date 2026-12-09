#!/bin/bash
# socktest2.sh: hidden-mode bwrap (--unshare-all, everything outside the list invisible) and outside unix sockets: bind the sock file vs its folder, and a server restarted after the sandbox started (p9-ns-probe-1209).
cd "$(dirname "$0")"; D=$PWD
H=(bwrap --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 --ro-bind /etc /etc
   --dev /dev --proc /proc --bind $D/root1 $D/root1 --ro-bind $D/sk.py $D/sk.py --die-with-parent --unshare-all)
R=(--remount-ro /)
srv() { timeout 6 "$@" & SP=$!; sleep 0.5; }
echo "== 4a sock file bound in (ro-bind of the sock file)"
srv ./sk.py serve $D/outside/.sock 1; "${H[@]}" --ro-bind $D/outside/.sock $D/outside/.sock "${R[@]}" ./sk.py ask $D/outside/.sock; wait $SP
echo "== 4b sock file bound in, server restarted while sandbox runs"
srv ./sk.py serve $D/outside/.sock 1
"${H[@]}" --ro-bind $D/outside/.sock $D/outside/.sock "${R[@]}" bash -c "./sk.py ask $D/outside/.sock; sleep 1.5; ./sk.py ask $D/outside/.sock" & BP=$!
wait $SP; sleep 0.3; timeout 3 ./sk.py serve $D/outside/.sock 1 & SP=$!; wait $BP; kill $SP 2>/dev/null; wait $SP 2>/dev/null
echo "== 4c folder bound ro, server restarted while sandbox runs"
srv ./sk.py serve $D/outside/.sock 1
"${H[@]}" --ro-bind $D/outside $D/outside "${R[@]}" bash -c "./sk.py ask $D/outside/.sock; sleep 1.5; ./sk.py ask $D/outside/.sock" & BP=$!
wait $SP; sleep 0.3; timeout 3 ./sk.py serve $D/outside/.sock 1 & SP=$!; wait $BP; wait $SP 2>/dev/null
echo "== 4d option order: --remount-ro / before a later --bind"
"${H[@]}" "${R[@]}" --bind $D/w1 $D/w1 true
