Design for shutting in the wca agents test and test-2 in three stages (tools only, editing repo files, shell and python), for the window and the implementing line.

# 02 Design

← [README](README.md) · facts: [01-collect](01-collect.md). K, W, T, S as there; H = `/home/guanyu`; P2 = `K/kernel/procs/test-2`; ALT = `H/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt`.

## Need (not known; designed around)

1. Who uses test today: whose mail doors it needs, who must agree to the re-create (T's `mail ls`, read-only).
2. Does K's env hold `XDG_RUNTIME_DIR`? Without it `mem`/`cpu` are refused at exec. Then run stage 1 without the two keys; stage 3 requires them.
3. Does a bound `W/.sock` go stale inside when W restarts (case 1.7)? If yes: after a W restart, `kill` + `start` both wcas.
4. The file list of a used wca instance (case 1.9 gives it).
5. Is there an entry in `lib/proc/ns` that runs a non-proc under a list (`ns-run` is the kernel's helper)? If not, stage 3 adds one.
6. Exact words for `hook add`, `tools add`, `cwd set`, `ext add` on `P/agent` (`help` on scratch).
7. Any user-readable secret under `/etc` or `$AOS_HOME`: both are readable inside.

## Stage 1: tools only

**The list**: one file, `S/ns.json`, for both procs (cwd and instance are given automatically).

```json
{"fs": {"rest": "hidden",
        "ro": ["/home/guanyu/aos/run/root/kernel/procs/webchats-maigpt/kernel/procs/webchat/.sock"],
        "rw": ["/home/guanyu/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt/agent/mail/door"]},
 "net": "off", "ps": "own", "mem": "512M", "cpu": 1,
 "env": ["PATH", "LANG", "AOS_HOME"]}
```

- Doors: ALT's only; alt relays to the user. One more door is one `rw` line and a kill/start; add those Need 1 finds. A letter to an unlisted agent fails cleanly.
- No `hide`: under `rest: hidden` it adds nothing, and later it would silently override a child we do list (an absent hide path is allowed; one under K is pointless). A short list is the protection.
- `env`: the spec-translator precedent; K's keys stay outside. `mem`/`cpu`: three small python processes.
- No reinstall: the ns commits not installed matter only for `hide` and `rest: ro/open`.

**Where the list lives**: `S/ns.json` (prior decision). Inside, S is read only. Agents outside can edit it, as they can `$AOS_HOME`: same trust level, accepted. Commit it in its repo; after every start the window compares `P/ns/list.json` (what was applied) with the expected list. If S moves (comp-wsl is being moved) the next start is refused.

**Work folders**: test keeps `H/aos/scratch/wca-work-1221`; test-2 gets `H/aos/scratch/wca-work-1221-test-2` (existing name + proc name). Each is both `--cwd` at exec (what the box makes writable) and the agent's `cwd set`. They are scratch: take results back before any sweep.

**(a) test-2**, by the window, after the stage 1 cases pass:

1. `mkdir` the work folder (no links on the way). Write `S/ns.json`; both listed paths exist.
2. `aos req K kernel exec --name test-2 --cwd <work> --ns S/ns.json S`.
3. `kernel ls -j` shows the `ns` path; `P2/ns/list.json` equals the list.
4. On `P2/agent`: `llm set $AOS_HOME/bin/aos-webchat-llm <W> --model "GPT-6.1 Sol"`; `llm timeout 900`; `ext ls` as test's (`llm-self`, `compact`); `tools add $AOS_HOME/tool/base/{read_file,list_dir,json_ls,json_get,write_file}`; `cwd set <work>`; `hook new_mail add $AOS_HOME/lib/agent/mail/mail_notify`.
5. One live round: write a file, read `H/.ssh/id_ed25519` (must fail), mail ALT.

**(b) test: restore** if case 1.9 passes, else fresh start.

| | Restore (chosen) | Fresh start |
|---|---|---|
| Keeps | history, system, llm line, timeout, 9 tools, cwd_set, mailbox, hooks, W session s7 (goes on, no re-paste) | nothing |
| Loses | `ns/tmp` only | history (next round opens a new conversation; W deletes s7), mailbox, any `system set` by request (S's system.md is used); llm line, timeout, 5 tools, hook, cwd_set, hand-added ext (these: step (a)4 again) |
| Risk | state transplant, untested so far | none |

Safe when: test-2 has done one real job (users can move); T is idle, `W webchat queue` has nothing from T, `save.json` unchanged for 10 minutes; its users (Need 1) agree. `kernel rm` deletes a live instance: **the user says yes first**.

1. Snapshot T's `llm`, `llm timeout`, `tools ls`, `hook ls`, `ext ls`, `cwd`, `wca session`, history count, `mail ls`.
2. `kernel kill test`; `cp -a T H/aos/scratch/wca-test-bak-1221` (outside the rehearsal's scratch env, which `scratch down --rm` removes).
3. `kernel rm test`; `kernel exec --name test --cwd H/aos/scratch/wca-work-1221 --ns S/ns.json S`; `kernel kill test`. The fresh test has no llm line (S has none: do not add `agent/llm` to S before this), so it cannot reach W and s7 is safe.
4. Copy back the data files of the rehearsed list (at least `agent/save.json`, `wca/session.json`); never `ns/`, `agent/mail/.exec`, socks, `state`.
5. `kernel start test`; replace the `new_mail` hook with the `$AOS_HOME` path; snapshot again, diff with step 1; check `ns/list.json`.
6. One round: W's log shows a send into s7. Keep the backup a day.

**What stage 1 covers**

| Covered | Not covered |
|---|---|
| Reading `$HOME` secrets, `/mnt/c`, other repos and procs, K: all absent | What is readable inside (own P, S, `$AOS_HOME`, `/etc`, work folder) can go to the page |
| Writing outside the work folder | Letters to ALT carry page-written text: information, not orders |
| Network; keys in env; other socks; the session bus | The adapter holds `W/.sock` with all its words (no tool can make a request, so the page cannot use them) |
| | Disk filling; a hook whose program is not visible passes silently |

## Stage 2: editing repo files

Decision: **plain copy in, checked copy out; git never runs on anything the wca can write.** No new code.

- Not a worktree (main `.git` would be writable); not a clone (its `.git/config` and hooks run when anyone outside runs git there).
- Hand in (the dispatching line): pick commit C and paths; `mkdir <work>/<job>` (new name, no `-p`); `git -C H/repo/aos archive C -- <paths> | tar -x -C <work>/<job>`. The pristine base is C itself. Only files that may be shown to the page.
- The wca edits there and mails ALT the changed files.
- Take back (the line), wca idle: `find <work>/<job> -type f -links 1 -size -1024k` (follows no links); accept only handed-in paths or new ones the letter names under the same folders; refuse and report the rest (links, FIFOs, devices, `.git`). Copy accepted files to a quarantine folder of the line; `diff -u <(git show C:<path>) <quarantine>/<path>`.
- Review (the line, opus): whole diff. File changed in HEAD since C: redo on the new base. Only then copy into the repo tree (shared: another line's tests could run an unreviewed file), `end-check`, `wf/tools/commit-request`; the message says the wca wrote it and who reviewed.
- Never run git, make, tests or python in `<work>`; no `cd` there with a git-aware prompt.
- Tools cannot make links, so here the checks are a second layer. With shell they are the first: hand in and take back only while the wca is killed (no races), and a take-back tool in `wf/tools` becomes worth writing (O_NOFOLLOW walk, regular files only, copy, diff).

## Stage 3: shell and python

Decision: **code the page writes runs one box further in.** When its agent is shut in (`$AOS_AGENT_SELF/ns/list.json` exists), `shell` runs `bash -c` under an inner list `{"fs":{"rest":"hidden"},"net":"off","ps":"own"}`: cwd writable, a fresh temp folder as `/tmp` (`HOME`, `TMPDIR` point to it), `$AOS_HOME` and `sys` read only, nothing else. If the inner box cannot be made, shell says why and runs nothing. No switch; agents not shut in are unchanged.

| | Agent, adapter, other tools (outer) | Shell code (inner) |
|---|---|---|
| Own P (save.json, llm line, hooks, own sock), `W/.sock`, mail doors, S | as stage 1 | absent |
| `$AOS_HOME`, `sys` | read only | read only |
| Work folder | writable | writable |
| Network | off | off |

Why not a narrow sock on W: taking only `send`/`limit` closes `hook add` and `ctl stop`, but shell code could still send anything to the user's page account, forge letters, rewrite its own llm line and hooks, and plant `P/.exec` or `P/<domain>/.exec`, which `aos exec`/`aos call` run on the caller's side, outside. The inner box closes all of these, leaves W alone, adds no name.

- **Changes**: `lib/aostool/shelltool.py` (wrap); `lib/proc/ns/` (an entry: list + cwd + temp folder → bwrap argv for a non-proc, reusing `nslist`/`nsbwrap`); `tool/base/shell/tooldef.json` (description: shut in = cwd only, no network, no aos requests); `spec/proc/ns/impl.md` (one paragraph); the handbook's tool line; one harness in `test/ns/`. `S/ns.json`: `"mem": "2G"`, `"cpu": 2`. Then `tools add $AOS_HOME/tool/base/shell`. Needs a reinstall.
- **python**: `python3` through shell; no separate tool; standard library only.
- **before_tool guard**: none. The box is the boundary; a guard that cannot be run passes. Shell code cannot rewrite hooks any more (P is absent). A logging guard, if ever wanted, lives in `$AOS_HOME` and is registered by that path.
- **Fork bombs**: the inner pid namespace dies with the tool's timeout (≤ 290 s); outer `mem`/`cpu` cap it meanwhile; shell also sets RLIMIT_NPROC (256). If case 3.5 still starves the account, add list key `"pids"` (cgroup `pids.max`): a new name, ask the user.
- **Disk**: not limited by ns; case 3.9 decides on a file-size limit in shell.
- **Runs outside later**: only via the work folder; stage 2's rules cover it.
- **Plan B**, only if nested boxes fail here (case 3.1): W serves `W/webchat/door/.sock` taking only `send`, `limit`, `help` (as the mail door takes only `put`), listed as the folder; the kernel must then also keep `P/.exec` and `P/<domain>/.exec` unwritable. Touches `spec/webchat` (main.md, a new branch page, readme, decl.json), `lib/webchat`, `lib/agent/wca/wcllmcall.py`. New name for the user: `door` under `W/webchat/`.

## Verify on scratch (fake W and llm; no live traffic)

Stage 1, on the installed commit (`scratch up --line wca-sandbox-1221 --base 41270db2e`), list paths rewritten:

1. exec with the list starts; `ls -j` and `ns/list.json` right.
2. A round through the fake W, only its `.sock` listed.
3. read_file of `H/.ssh/id_ed25519`, `/mnt/c`, K's `registry.json`, another proc's `save.json`, `W/webchat/token`: absent. write_file: cwd yes; outside and own instance no.
4. A variable planted in the kernel's env is absent inside.
5. Mail out to the listed door (recipient running; stopped → spool); to an unlisted agent fails cleanly; mail in fires `new_mail` by the `$AOS_HOME` path and a round follows.
6. kill/start and a kernel restart keep box and state; a broken `ns.json` refuses the start, state untouched.
7. Restart the fake W: does the next model call work?
8. A tool over `mem` dies; the agent lives and reports it.
9. Procedure (b) rehearsed: snapshots equal; next round continues the conversation; yields the file list.
10. Two procs from one S and list: neither sees the other's instance or folder.

Stage 2: 11. hand in, edit, take back; a link, a FIFO and a `.git` with `core.fsmonitor` planted by the tester are refused, nothing runs. 12. A file changed since C is refused.

Stage 3, on HEAD plus the change:

1. In a shut-in agent's shell: P, S, `W/.sock`, doors absent; cwd, `/tmp` writable; `curl`, a python connect to `W/.sock`, `aos req <W> webchat hook before_send add …`, `aos req $AOS_AGENT_SELF agent tools add …` fail.
2. python3 runs a script made by write_file.
3. Inner box made impossible: shell refuses, the command did not run.
4. `setsid`/`nohup` children are gone when the call returns or times out.
5. Fork bombs (bash, python) end at timeout, nothing left; meanwhile 100 forks outside succeed.
6. A memory hog is killed; the agent lives.
7. `json.py`, `aospath.py`, `sitecustomize.py`, files named `aos`, `bash`, `python3` planted in cwd; then a round, every tool, the mail hook: our outer code loads none.
8. A link planted in cwd: write_file will not write through it; take-back refuses it.
9. `dd` of 2 GB into cwd: what happens.
10. Agent not shut in: shell as before.
