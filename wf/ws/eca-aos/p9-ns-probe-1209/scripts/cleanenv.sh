#!/bin/bash
# cleanenv.sh: source me: drop AOS_* and the folders holding claude/codex/pi from PATH, set this probe's AOS_HOME (p9-ns-probe-1209).
for v in $(compgen -e | grep '^AOS_'); do unset "$v"; done
P=; IFS=: read -ra parts <<< "$PATH"
for d in "${parts[@]}"; do [ -e "$d/claude" ] || [ -e "$d/codex" ] || [ -e "$d/pi" ] || P="${P:+$P:}$d"; done
export PATH=$HOME/.aos/scratch/p9ns/h/bin:$P AOS_HOME=$HOME/.aos/scratch/p9ns/h
unset TMUX TMUX_PANE
