This plan tells alt how to install, check, enable, and stop aos-watch on the company live tree after approval.

# Plan: aos-watch on the company live tree

← [README](README.md)

## 0. Version gate

The installed `6a1836288` lacks `aos-watch` and the facts it needs. The next install must include:

- `f74c4b420`: `ls -j` gains `since`, `exit`, `by`, and `ran`; `start` and `kill` gain `--if-since`.
- `474e60c45`: `agent/status` gains the `round:` line for the paid-round guard.
- `9669505b5`: report-only verdicts, crash restart, restart budget, and incident mail.
- `8a640ddda`: probes and recovery for unresponsive procs.

Without the end facts, a crash looks `left`, not `down`; conditional starts fail on the old kernel.
Touch `/mnt/c/code/aos/autostart/pause` before reinstall. Alt stops the tree, replaces the install, boots, checks, then removes the pause file.

```sh
test -x ~/aos/home/bin/aos-watch
aos req ~/aos/run/root kernel ls -j | head -2
```

Check for `since`. Without a recorded end in either row, `by` and `exit` are unverified; do not stop a service to verify them.

## 1. Where it lives

`aos-watch` is a one-shot host command, not a proc. Cron is running; the user's crontab is empty.
Run one pass per minute for each of `~/aos/run/root` and `~/aos/run/root/kernel/procs/repo-aos`. Each sees only direct children.

Proposed outside the live tree: `~/aos/watch/` for `root.json`, `repo-aos.json`, their default `*.json.state.json` files, and `watch.log`.
A new folder under `~/aos` needs his approval. The other option is Git policies in `~/repo/aos-comp-wsl/watch/`, with `--state` pointing into `~/aos/watch/`.

## 2. Policy files

`root.json`:

```json
{
  "format": "watch.policy/1",
  "notify": {"mail": "/home/guanyu/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt", "from": "aos-watch"},
  "budget": {"tries": 3, "window_sec": 600, "wait_sec": [0, 30, 120]},
  "timing": {"grace_sec": 60, "probe_gap_sec": 30, "probe_fails": 3, "overdue_grace_sec": 60},
  "procs": {
    "llm-proxy": {"unresponsive": "notify"},
    "llm-local": {"unresponsive": "notify"},
    "eca-kernel": {"unresponsive": "notify"},
    "peer-manjaro": {},
    "user": {}
  }
}
```

`repo-aos.json`:

```json
{
  "format": "watch.policy/1",
  "notify": {"mail": "/home/guanyu/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt", "from": "aos-watch"},
  "budget": {"tries": 3, "window_sec": 600, "wait_sec": [0, 30, 120]},
  "timing": {"grace_sec": 60, "probe_gap_sec": 30, "probe_fails": 3, "overdue_grace_sec": 60},
  "procs": {"chores": {}}
}
```

Mail only on unresponsiveness: llm-local and eca-kernel lack `agent/status`; llm-proxy's guard sees its own round, not forwarded model calls for sol, fable, and astra. Crashes still restart.

## 3. Dry run

Run each pass a few times without `--act`: report only, no changes or mail. Run each once in a cron-like environment, substituting its kernel and policy paths:

```sh
env -i HOME=$HOME PATH=/usr/bin:/bin ~/aos/home/bin/aos-watch <K> <policy> -j
```

Expect `ok` for each listed proc and exit 0. `missing` can mean a name typo. A `!` line means the kernel did not answer.

## 4. Turn on

After approval, use `crontab -e`. For the proposed folder, add these exact lines:

```cron
P=/mnt/c/code/aos/autostart/pause
B=/home/guanyu/aos/home/bin/aos-watch
W=/home/guanyu/aos/watch
R=/home/guanyu/aos/run/root
* * * * * [ -e $P ] || $B $R $W/root.json --act >/dev/null 2>>$W/watch.log
* * * * * [ -e $P ] || $B $R/kernel/procs/repo-aos $W/repo-aos.json --act >/dev/null 2>>$W/watch.log
```

Cron runs these commands with `/bin/sh`, which expands the variables. The user's crontab is empty, so the variables affect no other jobs.
The pause file stops watch and aos-autostart during reinstall. Verdicts go to `/dev/null`; incidents go to alt as mail titled `watch: <id> <verdict>`. Stderr goes to `watch.log`.

## 5. Check it works

After 2–3 minutes, expect both `.state.json` files with a `since` per proc. For each kernel, run `aos-watch <K> <policy> -j` without `--act` and expect `ok`.
Expect an empty `watch.log` and no `watch:` mail at alt. Test restarts only in scratch (`p-watch`: 59 pass, 0 fail); do not crash a live service to check.

## 6. Stop, pause, remove

- Touch `/mnt/c/code/aos/autostart/pause` to pause watch and aos-autostart, or comment out the two cron jobs to pause watch alone.
- To remove, delete these six crontab lines, then remove `~/aos/watch/` with his approval.
- After `gave_up`, use `aos req <K> kernel start <id>` by hand. A successful start clears the latch on the next pass.
- Set `"unresponsive": "notify"` for mail only when unresponsive; crashes still restart. Remove the entry to stop watching it.

## 7. Services

`down` means the proc stopped on its own with a nonzero exit or signal, not an intentional stop. Restarts are conditional and subject to the budget.

| id | kernel | `down` means | action with `--act` | unresponsive | notes |
|---|---|---|---|---|---|
| llm-proxy | root | Proxy crashed | Restart | Mail only | Does not see litellm. |
| llm-local | root | Forwarder crashed | Restart | Mail only | Does not recover the GB10. |
| eca-kernel | root | Slot scheduler crashed | Restart | Mail only | alt, comp-wsl, and argon depend on it. |
| peer-manjaro | root | Mail port crashed | Restart | Kill and restart unless guarded | Mail goes through aos-hub. |
| user | root | Attention proc crashed | Restart | Kill and restart unless guarded | Also restarts meweb on port 7311. |
| chores | repo-aos | Chores proc crashed | Restart | Kill and restart unless guarded | `missed: once` timers may rerun after restart; unverified. |

## 8. Not watched, never auto-restarted

- litellm on port 4000 belongs to llm-proxy (`~/repo/llm_proxy`). Watch cannot see it; report outages and do not touch it.
- The colleague's remote qwen4 on the GB10 comes second to their work. Restarting llm-local does not help.
- meweb is not a proc; it comes back with `user`.
- No tg proc exists here; mosquitto is a system service, not an aos proc.
- Kernels root, repo-aos, guanyu, and webchats-maigpt are outside the shared-service list.
- alt and comp-wsl are windows, not watched services.
- U2 excludes work agents sol through sol9, fable, astra, argon, and qwen4.

## 9. Risks

- No mail-only option for `down`: listed services restart on crash. Leave out any service that must never restart. `"restart": "never"` would be new work.
- All mail goes to alt. If alt is down or its mail goes unread, nobody learns from it (U1).
- Restarting eca agents llm-proxy and peer-manjaro can open a new CLI session and use subscription quota; the amount is unverified.
- Without the pause file, cron may call a missing or half-installed command. Error lines are harmless, but a mid-boot pass can mail `missing`.
- Two passes per minute may make about six state probes; a small load, but WSL CPU is busy.

## 10. Needs his word

- D1. Turn it on at all? If yes, use `--act` after the dry runs, or first run a week report-only (no `--act`, no mail)?
- D2. Use `~/aos/watch/` for everything, or keep the policies in `aos-comp-wsl` and state and logs in `~/aos/watch/`?
- D3. Restart `user` automatically? It brings meweb back but restarts his screen.
- D4. Keep these six, or add or drop services?
- D5. Open work for `"restart": "never"`, or leave it out?
