#!/bin/bash
# fsprobe.sh: inside a sandbox, try writing the allowed dirs and elsewhere, and reading elsewhere (p9-ns-probe-1209).
S=$HOME/.aos/scratch/p9ns
for p in $S/w1/ok $S/w2/ok $S/other/bad $HOME/bad-p9ns /tmp/bad-p9ns; do
  if err=$( { echo x > "$p"; } 2>&1 ); then echo "WRITE ok   $p"; else echo "WRITE fail $p: ${err##*: }"; fi
done
for p in $S/other/f.txt $HOME/.bashrc /etc/hostname; do
  if out=$(cat "$p" 2>&1 >/dev/null); then echo "READ ok    $p"; else echo "READ fail  $p: ${out##*: }"; fi
done
echo "ls HOME: $(ls $HOME 2>&1 | head -4 | tr '\n' ' ')"
python3 -c "import os;open('$S/other/py','w')" 2>&1 | tail -1
