#!/bin/bash
# escape.sh: from inside a hidden-mode bwrap that can see the kernel folder K read-only: ask the outside kernel to exec a proc (it runs unsandboxed) (p9-ns-probe-1209).
S=$HOME/.aos/scratch/p9ns; source $S/cleanenv.sh; K=$S/k
bwrap --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 --dev /dev --proc /proc \
  --ro-bind $S/h $S/h --ro-bind $K $K --unshare-all --die-with-parent --remount-ro / \
  bash -c "echo inside: can I read other/? \$(ls $S/other 2>&1); id=\$($S/h/bin/aoscall $K kernel exec $S/h/src/alice); echo inside: exec rc=\$? id=\$id"
id=$(aoscall $K kernel ls | grep '^alice' | tail -1); echo "outside: ls -l: $(aoscall $K kernel ls -l | grep "^$id")"
p=$(pgrep -f "^python3 $S/h/src/alice/.exec" | tail -1); echo "outside: newest alice pid $p, in bwrap? $(readlink /proc/$p/ns/mnt) vs mine $(readlink /proc/self/ns/mnt)"
aoscall $K kernel rm --kill $id >/dev/null
