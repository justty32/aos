Facts only, from reading code on 12-23 (nothing run): what aos can do today when a proc is moved between kernels, and what is lost.

Paths are under `proto9/` unless said. K = `lib/proc/kernel/`.

## 1. Kernel commands

No command moves a proc to another kernel; the spec says it is not promised ("no call claims a stopped instance yet", spec/proc/portable/main.md:54).

| Command | Does / keeps | Refuses | Where |
|---|---|---|---|
| `exec [--cwd --name --env --log --ns] <target>` | new empty instance `K/kernel/procs/<id>`, starts it | name taken or folder exists (never numbered); bad cwd/env/name | K`kernexec.py:36,90,104` |
| `exec --stopped` | registers and makes the folder, runs nothing | — | K`kernexec.py:104-160` |
| `exec --stopped --like <id>` | copies target, cwd, env, nsopt, log of an exec proc **of the same kernel** (not instance contents) | a target; cwd inside the liked instance; added proc | K`kernexec.py:49-53`, `c_exec` |
| `exec --stopped --staging` | start/wake refused until `rename` clears it | — | K`kerncalls.py:188-201` |
| `start [--if-since]`, `wake` | runs stored target on the same instance | added, staging, running; old process still alive | K`kerncalls.py:188-205`, `kernlib.py:182-` |
| `kill`, `sleep` | stops, keeps instance and entry; a kernel child gets 20 s to sleep its own | sleep on added | K`kerncalls.py:207-266`, `kernlib.py:342` |
| `rm` / `rm --kill` | added: removes link (`--kill` also sends `ctl stop`); exec: `--kill` deletes the instance | `rm` without `--kill` on exec; processes still alive under it | K`kerncalls.py:268-` |
| `add <target>` | symlink `procs/<id> -> target`, entry kind `add`, status shown `added`; id from basename (no `--name`) | relative path; target not answering now (no .sock), so a stopped proc cannot be added | K`kerncalls.py:124-140` |
| `ls [-l\|-j] [-c -p]` | lists direct children only | `-l` with `-j` | K`kerncalls.py:147-170` |
| `rename <id> <new>` | see below | see below | K`kernrename.py` |

No command changes env, cwd or target of an existing entry (dispatch K`kerncalls.py:96-186`). An agent's own `cwd set` and `agent llm set` are agent commands.

### `rename`, step by step (K`kernrename.py`)
1. Under the kernel lock: proc exists; new name valid, free in registry and on disk (:23-33).
2. Exec proc: not busy, not running, root is a real folder, nothing alive under it (:34-48).
3. Write journal `K/kernel/rename.json` (:51).
4. `os.rename(old, new)` (:55).
5. Re-key the entry, drop `staging`, save registry; on failure put back (:59-69).
6. Delete journal. A cut-off rename is finished or undone at load (`kernreg.py:203-231`).

An added proc: only the link is renamed. Reusable for a two-kernel move: the checks of step 2, `kernold.alive_under`, the journal/finish pattern, `name_why`. Not reusable as is: one lock, one `k.procs`, one registry, one `pdir`, a two-field journal; `os.rename` also fails across filesystems. The other kernel is a separate process, so it would need a new call or a protocol (design point, not in code).

### `kernel add` as a link to a foreign proc
- Requests through it arrive: `kernel procs <id>` sends to the link path (K`kerncalls.py:171-183`).
- Letters addressed to `K/kernel/procs/<id>` arrive: the sender follows a link at R itself (`lib/agent/mail/mailput.py:82-90`); `agent/` and `agent/mail/` below must be real folders (:58-81). From a sender shut in by ns: not confirmed.
- The stored target is `normpath`, not realpath (K`kerncalls.py:129`), though spec says real path (spec/proc/kernel/main.md:100). If the target moves, the link dangles.
- A plain symlink left at an old path would be followed the same way for mail (same code); it then blocks `exec --name` of that name (K`kernexec.py:99`).

## 2. Registry entry

File `K/kernel/registry.json`, mode 0600 (K`kernreg.py:154-165`; keys :12-14).

| Key | In `ls -j`? (K`kerncalls.py:50-71`) |
|---|---|
| kind, status, target | yes (status `added` for add) |
| cwd, log | yes, when set |
| env (name→value) | **names only** |
| nsopt (`--ns` files) | **no** |
| ns (lists used at last start, shared `ns.json` included) | yes |
| staging, since, exit, ran, by | yes (end facts only when not running) |
| pid | only while running |
| pid_start, boot_id | no |

So `ls -j` alone cannot recreate an entry: env values are missing and `nsopt` cannot be told apart from `ns`. The file has everything. Paths under `$AOS_HOME` are stored as `$AOS_HOME/...`, others absolute (`kernreg.py:13,160`). Nothing stores the instance's own path as a key.

## 3. State after `kill`, then `cp -a old/. new/`

| State | Kept? | Evidence / catch |
|---|---|---|
| History, pending rounds, goal, usage | yes | `agent/save.json` (`lib/agent/agentsave.py:28,64-83`) |
| Mailbox and numbering (`n`) | yes | same file (`agentsave.py:28`, `lib/agent/mail/maildoor.py:205`) |
| Spooled letters | those present at copy time | `agent/mail/door/spool`, `agent/mail/spool` (`mailspool.py:61-66`). A stopped old copy **still accepts** letters into its spool (`mailput.py:143-144,262-`) |
| Old paths inside history and letters | copied unchanged | content is never rewritten (portable/main.md, "Kept paths"). Live example: `repo-aos/alt` save.json has 117 copies of its own path, all in history and mail, none in llm/tools/hooks/cwd_set |
| Timers | yes | `agent/timer/list.json`, absolute epoch `next` (`timer/timerproc:55-78`). At start a missed one-shot fires once; a periodic one fires once or skips per `--missed` (`timerclock.py:22-50`) |
| Tools, hooks, llm line, cwd_set | yes | only `$AOS_HOME/` paths are folded (`agentsave.py:13-35`); a path inside the old instance stays old |
| Ext list | yes | names in `meta.json`, per level (`lib/base/ext/extdomreg.py:9-18`); no links |
| Instance links | yes | only `agent/state -> status` seen (`agent.py:73`) |
| cwd | depends | without `--cwd` it is the new instance; a saved `cwd_set` wins (`agent.py:79,88`) |
| env, `--log` name, `--ns` | **not** in the instance | must be given again to `exec`; `log` file copies along |
| eca session id | yes | `eca/session.json` (`eca/ecalib.py:47-60`) |
| CLI conversation behind eca | lost if the agent's cwd changes | store is keyed by CLI cwd (portable/main.md, "What does not move"); claude then starts anew with a recap (`eca/ecallmclaude.py:4-6,40-44`) |
| Open eca screen (tmux) | orphaned | name = sha1 of root (`eca/ecascreen.py:11-15`) |
| eca `mcp.json` (holds own path) | rewritten each turn | `eca/ecaargv.py:18`. Other eca settings files holding the old path (`claude/settings-llm.json`, `a2a/settings.json`): rewrite not confirmed |
| Sandbox | follows the **new** kernel | lists = new `K/kernel/ns.json` + `--ns` (`lib/proc/ns/kernns.py:33-43`); record `P/ns/list.json` redone at start (:61-75) |
| Sockets | not state | recreated at start |
| llm-kernel ledger, limits | copied with the domain folder | `lib/llm/kernel/llmklimit.py:60-72`; rows name callers by root, so history stays under old names (not confirmed for every row type) |
| eca-kernel slots and numbering | never kept across any restart | `eca/kernel/ecakpart.py:5`; limits and ledger are files |
| Sub-kernel children | yes, they come inside `kernel/procs/` | its own `registry.json` has no instance path; children go `sleeping` on kill and wake on start (`kernlib.py:120-129,142`). Their instance paths all change too |
| Sub-kernel children: cwd/env/nsopt/add-links pointing inside the old tree | stay old | only `$AOS_HOME` is folded (`kernreg.py:160`); add links are absolute |

Also: `exec` of a new name plus `cp` is not a spec'd move; no code checks that the copy matches the entry. `kernel rm` of the old one deletes anything left there.

## 4. Addresses that are gone, and letters in flight

| Case | Result |
|---|---|
| Letter to a removed root | "nothing is at R (no such folder): not sent", 127 (`mailput.py:86-87`); `mail send` turns it into exit 1 (`agentmail.py:284`) |
| Letter to a folder without a mail door | "... does not look like an agent; not sent", 1 (`mailput.py:95-98`) |
| Letter to a stopped old copy | accepted into spool, sender sees success |
| Request to a removed or stopped endpoint | "takes no requests now (no .sock, no .in/.out there)...", 127 (`lib/base/req/aos_req.py:37-38,200`) |
| `kernel procs <gone id>` | `no proc "<id>"`, 127 (`kerncalls.py:175`) |
| Letter in flight | delivery is synchronous by the sender into R (running agent's sock, else spool) (`mailput.py:123-153`); uncertain delivery is reported as such and not retried (`agentmail.py:278-283`) |

No forward, redirect, alias or name lookup was found in `lib/agent/mail`; `deliver(to)` takes a root path as given (`mailput.py:148-153`). `reply_to`/`from` in old letters keep the old path, so `mail send --re` goes there (`agentmail.py:268-270`).

## 5. aos-blueprint (`tool/blueprint/`)

- Match: by proc id under the same kernel; then `kind` add or different target = "not the blueprint's"; cwd and env **names** differences are reported only (`aos_blueprint_run.py:254-290,344-360`).
- `build` only adds: missing procs are exec'd; existing ones get only never-removed `ext add` (:368-389). No goal or mail to existing ones; a stopped proc halts the build (:276-278). No move, rename or `agent llm` on any proc; `proc()` has no llm field (`aos_blueprint.py:261`). Only `src(llm=)` sets it, in a new source folder.
- `destroy` can `rm --kill` matching procs; keeps ones with log/ns or unlisted children (`aos_blueprint_destroy.py`).
- `read` writes id, target, cwd, env names, ext changes; recurses only into running kernels (`aos_blueprint_read.py:36-60`). A blueprint of the present tree would lack: changed llm lines (comment only), tools, goals, timers, env values, `kernel add` procs (:5-10,46-52), all history/mail; `--log`/`--ns` cannot be expressed. `read` was not run here.

## 6. Viewers

| Tool | Sub-kernels | Takes |
|---|---|---|
| `aos-top [-d N] [kernel]` | yes, recursive, only into `running` kernels (`lib/proc/procview.py:162-190`); added ones are status `added`, so not entered | path (default `$AOS_KERNEL` / `~/aos/run/root`, `lib/proc/top/aos-top:5-6`) |
| `aos-watch K POLICY` | no, `depth=0` (`lib/proc/watch/aos-watch:106-117`); policy keyed by proc id | path |
| `aos-mount [root]` | whole tree, flat folders | path |
| `kernel ls` | no | — |

`aos-ls`, `aos-tree`: none in `~/aos/home/bin`.

## 7. Tests that move things

- `test/portable/move.sh` (registered `test/run:13`): copy home, boot, shut down, `mv` home and tree, boot with new `AOS_HOME`. Checks `ls -l` same, tools/timer/hook/llm/ask, a letter to a stopped agent, no old path in registry/save/list/hooks json or links, source folders run from outside, refusal without `AOS_HOME` (:55-108). It moves the **whole tree**; never one proc between kernels.
- `spec/proc/kernel/test/rename.sh`: refusals; same inode; contents mentioning the old path not edited; env, cwd, log, state kept; added link only (:29-65).
- Duration: not stated in `test/README.md`; not confirmed. Whole-run timeout constant 1800 s per harness (`test/run:26,51`).

## 8. Earlier decisions

(All under `thinking/2026-12/`.)

| File | Decision | His words |
|---|---|---|
| `14/README.md:16` | `kernel rename` added: stopped/sleeping only, all or nothing; he fixed the name, edge rules were not ruled one by one | — |
| `15/home-ref-1215/README.md:18-22` | paths into home stored as `$AOS_HOME/...`; mail addresses left alone, tell the agent after a move | 「run裡面那些檔案為何不能搬？信箱位址這塊不用管，搬家之後跟agent講一聲就好」 |
| `18/portable-updatable-1218.md:72` | idea: instance keeps "how to start me" (like a unit file), env names only | not confirmed as his words |
| `20/portable-1220/README.md` | portable promises same-machine install move, tree move, rename in its kernel; "instance records how to start itself" still open, needs him | 「portable就用檢查。」 |
| spec/proc/portable/main.md:52-60 | moving X alone to another kernel not promised; addresses in letters/history are not rewritten | — |

No earlier decision on a name service or mail forwarding was found by grep of `thinking/2026-12/1[4-9]`, `2[0-3]` and `wf/progress*` (not exhaustive; October–November not read).
