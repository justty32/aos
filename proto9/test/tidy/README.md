The harnesses for the programs that move procs in a live tree (wf/tools/aos-refs, wf/tools/aos-mv), taken from the repo this folder is in.

# proto9/test/tidy

| Name | Files | What |
|---|---|---|
| aos-refs | refs.sh, refs_args.sh, refs.py | `wf/tools/aos-refs`: each class on a made-up tree and outside places (fake crontab, watch policies, a git repo), look-alike ids not hit, env values never printed, nothing changed without `--do`, an empty or dash-leading option value refused (never the default tree), links repointed and put back; then on a root at `<work>/r` an agent's llm line repointed and put back with its odd words, a stopped holder left and named |
| aos-mv | mv.sh, mv_move.sh, mv_cuts.sh, mv_more.sh, mv_args.sh | `wf/tools/aos-mv` on a root at `<work>/r`: an agent moved while letters are sent (each accepted letter arrives once; timer, env, log, history, inode kept), a proc named by an llm line and a `kernel/srv` link, a sub-kernel with a running and a stopped child; the move cut after steps 3, 4 (whole root restarted), 5 and 6, then run again; refusals (also of empty and dash-leading option values) change nothing; the `--dry` script does the move and holds no env value; `exec --stopped --staging` leaves an empty folder that cannot be started |
