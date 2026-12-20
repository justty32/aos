Line chores-home-1220: the chores timer pages move from wf/temp/chores/ in the repo into the chores agent's own root, and the 11-14 note that gave agents wf/temp as a workspace is deleted.

# chores-home-1220

依據：他 12-20「11-14太久了，忽略他。」；選項框選「放 chores 自己的夾」（活樹裡它自己的根，像它自己的 log，窗口只讀）；「相關的筆記也刪掉」。

## Where the pages go now

`<chores root>/logs/timer/`: `morning.txt`, `wrapup.txt`, `scratch.txt`.

- Home: `~/aos/run/kernel/procs/repo-aos/kernel/procs/chores/logs/timer/`
- Company: `~/aos/run/root/kernel/procs/repo-aos/kernel/procs/chores/logs/timer/`
- From the window (both machines): `$AOS_KERNEL/kernel/procs/chores/logs/timer/morning.txt`

Why this spot (aos-spec, followed as written, not a new name):

- aos-spec/base/req top.md 「Wrap the endpoint's top level」: the top of a root holds only `.sock`/`.in`/`.out`, metatable files, `.aosm`, and proc's names (`state`, `log`, `src`); other things go under a folder. So not `<chores>/morning.txt`.
- aos-spec/proc log.md 「Logs of subdomains」: 「For special needs, use `X/logs/`, for example `X/logs/<domain>.log` or `X/logs/<domain>/<name>.log`」. The pages are written by the timers' targets, so the domain is `timer` and the name is the timer's name. `logs` is not a domain name (no spec folder `logs`), and `<chores>/meta.json` lists only `agent`, so `logs/` never becomes an aspect folder (aos-spec/base/ext aspect.md).
- Not `<chores>/agent/timer/`: that folder is timer's own (`list.json`), and aos-spec/agent/timer says 「Do not keep the target's stdout」; a page there would read as timer keeping output.
- Each page is replaced every run (`-o` writes to a temp file and renames), so nothing grows (aos-spec/proc main 「Write little, and nothing that grows forever」). `-o` makes the parent folders, so `logs/timer/` appears on the first run.
- The chores proc has no namespace (`kernel exec` without `--ns`), so its timer targets can write into its root; this is the agent writing its own folder, not the window writing the live tree.

## What changed

- `wf/workflows/dev-env/03-換機.md` 「這台該有的鐘」: text and `O=$C/logs/timer`.
- `AGENTS.md` 開場 step 3 and `wf/ws/main/README.md`: the window reads `$AOS_KERNEL/kernel/procs/chores/logs/timer/morning.txt`.
- Deleted (his 「相關的筆記也刪掉」): the 11-14 quote 「他們的工作區...你可以在wf弄temp/xxx分給他們」 in `wf/workflows/dispatch/aos-teams/07-預設流程與agent-fsm/03-commit.md`. A grep of `wf/` and `AGENTS.md` found no other rule giving `wf/temp/<line>` as a workspace. Left alone: thinking/ history, `wf/agents-history.md`, the `.gitignore` `temp/` rule, the lines that only say every `temp/` is git-ignored.
- `thinking/2026-12/20/chores-quiet-1220/README.md`: a note under 「Where the pages go」.

## For the window (home machine, live tree)

The live `chores` has had its three timers since 12-20 13:56 (proc started 13:55:55), still with `-o ~/repo/aos/wf/temp/chores/…`. Swap them, same schedule as 03-換機 (home: `--with-tree ~/aos/run`, no `--url`, wrapup 22:30, window `main`):

```sh
T=~/repo/aos/wf/tools
K=~/aos/run/kernel/procs/repo-aos
W=$K/kernel/procs/main
C=$K/kernel/procs/chores
O=$C/logs/timer
for n in morning wrapup scratch; do $T/aos-clean req $C agent timer rm $n </dev/null; done
$T/aos-clean req $C agent timer add --name morning -t 180 --missed once --at 08:00 --every 1d -- $T/repo-check --with-tree ~/aos/run -o $O/morning.txt --mail-to $W </dev/null
$T/aos-clean req $C agent timer add --name wrapup -t 120 --missed skip --at 22:30 --every 1d -- $T/repo-check -o $O/wrapup.txt --mail-to $W </dev/null
$T/aos-clean req $C agent timer add --name scratch -t 120 --missed once --at 08:05 --every 7d -- $T/scratch-sweep -o $O/scratch.txt --mail-to $W </dev/null
$T/aos-clean req $C agent timer ls </dev/null
```

The `timer_failed` hook stays as it is. None of the three has run yet (`last` null), so nothing is lost; after the swap the empty `~/repo/aos/wf/temp/chores/` can go (`rmdir`).
