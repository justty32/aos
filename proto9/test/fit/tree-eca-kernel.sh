#!/usr/bin/env bash
# tree-eca-kernel.sh: eca kernel fixture (line decl-eca-1220): eca-kernel-held, an own eca kernel (src/eca-kernel) with one slot held by a background take of kind claude from ek-fixture.
EK_K=$(aos req "$R" kernel exec --log eca-kernel-held.log "$H/src/eca-kernel") && obj eca-kernel-held "$R/kernel/procs/$EK_K"
waitfor 10 aos req "$R/kernel/procs/$EK_K" eca-kernel status
aos req "$R/kernel/procs/$EK_K" eca-kernel take claude --from ek-fixture >"$W/ek-take.out" 2>&1 &
rec_pid $!
ek_held() { aos req "$1" eca-kernel queue | awk -F'\t' 'NR>1 && $2=="held" && $4=="claude" && $6=="ek-fixture" {f=1} END {exit !f}'; }
waitfor 10 ek_held "$R/kernel/procs/$EK_K"
need eca-kernel-held aos req "$R/kernel/procs/$EK_K" eca-kernel status
need eca-kernel-held ek_held "$R/kernel/procs/$EK_K"
need eca-kernel-held grep -q '^slot [0-9][0-9]* [^ ][^ ]*$' "$W/ek-take.out"
