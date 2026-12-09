#!/bin/bash
# tmuxtest.sh: tmux server outside vs inside a hidden-mode bwrap, a plain command standing in for the CLI; can the outside reach it, can the inside reach out (p9-ns-probe-1209).
S=$HOME/.aos/scratch/p9ns; source $S/cleanenv.sh; T=/tmp/tmux-$(id -u); rm -f $S/other/escaped
B=(bwrap --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 --ro-bind /etc /etc --dev /dev --proc /proc
   --tmpfs /tmp --bind $S/w1 $S/w1 --unshare-pid --unshare-ipc --die-with-parent)
echo "== A server outside, pane command in sandbox"
tmux -L p9ns-a new-session -d -s a "${B[*]} sh -c 'echo hi from inside; ls /home; sleep 5'"; sleep 1
tmux -L p9ns-a capture-pane -p -t a | grep -v '^$'; tmux -L p9ns-a kill-server
echo "== B server started inside sandbox, /tmp private"
"${B[@]}" sh -c "tmux -L p9ns-b new-session -d -s b \"sh -c 'echo hi; sleep 5'\"; tmux -L p9ns-b ls; sleep 3" & BP=$!; sleep 1
echo "   outside sees: $(tmux -L p9ns-b ls 2>&1)"; wait $BP
echo "== C server inside sandbox, $T bound rw"
"${B[@]}" --bind $T $T sh -c "tmux -L p9ns-c new-session -d -s c \"sh -c 'echo hi; ls /home; sleep 8'\"; sleep 6" & BP=$!; sleep 1.5
echo "   outside ls: $(tmux -L p9ns-c ls 2>&1)"; echo "   pane: $(tmux -L p9ns-c capture-pane -p -t c | grep -v '^$' | tr '\n' ' ')"
tmux -L p9ns-c new-window -t c "touch $S/other/from-outside-window"; sleep 0.5; echo "   new-window from outside wrote other/: $(ls $S/other | tr '\n' ' ')"
wait $BP; echo "   after sandbox ended: $(tmux -L p9ns-c ls 2>&1)"; tmux -L p9ns-c kill-server 2>/dev/null
echo "== D server outside, its socket bound into sandbox: escape?"
tmux -L p9ns-d new-session -d -s d "sleep 20"
"${B[@]}" --bind $T $T sh -c "tmux -L p9ns-d new-window -t d 'touch $S/other/escaped'; echo inside rc=\$?"; sleep 0.5
echo "   other/ now: $(ls $S/other | tr '\n' ' ')"; tmux -L p9ns-d kill-server
