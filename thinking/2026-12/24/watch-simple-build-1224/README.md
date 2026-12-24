watch-simple-build-1224：「掛了再起」變成 kernel 裡每隻 proc 自己的設定 `--end-behavior`，外面只剩 `aos-ping` 問一聲、寄信；舊看門狗還在，換版時照這份搬；只寫沒跑，測試交給 Duet。

# watch-simple-build-1224

← [12-24](../README.md)｜計畫：[watch-simple-1224](../watch-simple-1224/README.md) 的乙。依據他的原話：選項框「乙 重起交給 kernel」；「看門狗確實可以想辦法簡化」。

## 做成什麼

| 要做的事 | 寫法 |
|---|---|
| 自己結束了要不要再起 | `kernel exec --end-behavior stay\|on-failure\|always`；起了以後改：`kernel set <id> --end-behavior …`（只給這個旗標時，跑著的也能改） |
| 幾次就停手、隔多久 | `K/kernel/conf.json`：`restart_tries` 3、`restart_window` 600 秒、`restart_waits` [2, 10, 60] 秒 |
| 看現在怎樣 | `kernel ls -l` 第四欄（只有設了的才有）；`kernel ls -j`：`end_behavior`、`restarts`、`restart_tries`、`restart_window`、`restarting`、`gave_up` |
| 活著但不回應 | `aos-ping ROOT 名單.json`，掛在一隻 agent 的 timer：連三次問不到寄一封，好了再寄一封 |

- `on-failure`：退出碼不是 0、或被訊號殺掉。`always`：退出碼 0（含 `ctl stop`）也起。
- `kernel kill`、`kernel sleep`、kernel 自己停：一律不起。
- 等下一次起的時候記成 `sleeping`，kernel 中途停了，回來會叫醒它。用完次數就是 `stopped` 加 `gave_up`。
- `exec`、`start`、`wake` 叫起來、當場就結束的：照舊回失敗給叫的人，不自動再起。
- 關起來的 proc 走跟叫醒同一條路；清單一時套不上的，照叫醒那套再試。
- 等下一次起的時候，`kernel kill` 或 `set --end-behavior stay` 讓它停著，`kernel sleep` 讓它睡著。
- 順手收了 Duet 的補丁 0002：登記簿寫不進去時，起來的 proc 照樣有人看著，開機那一輪一個出錯不拖垮其他的。
- `aos-ping` 不殺也不起。問不到時順便問它的 kernel：被 `kill`、`sleep` 停的不算；掛掉的會算，所以 kernel 放棄了也會有這封信。

## 現有的設定會怎樣

沒寫 `--end-behavior` 的 proc 跟以前一樣，`ls -l` 也還是三欄。`aos-mv` 搬 proc、`aos-fork` 複製 agent 時帶著這個設定。換回舊 kernel：它不認得，不理也不留。舊的 `aos-watch` 一個字沒動。

## 比計畫少或不一樣

- `aos-ping` 約 240 行，不是 100 行：多的是名單檢查、問 kernel 是不是故意停的、寄不出去再寄。
- 上層 kernel 被故意停掉時，名單上它底下的照樣算不回，會寄信。
- `always` 的 proc 自己結束、留下背景的子行程還活著時，會在它旁邊再起一隻（手動 `kernel start` 今天也這樣）。
- `aos-top` 還沒有 `--end-behavior` 的欄；先看 `kernel ls -l`。
- 已試次數不跨 kernel 重起；`gave_up` 會留。

## 自己選了什麼（沒問他，都能改）

| 點 | 預設 | 誰能改 | 在哪 |
|---|---|---|---|
| 小腳本的名字 | `aos-ping` | 還不能設 | `lib/proc/ping/` |
| 三次之間等多久 | 2、10、60 秒 | 管 kernel 的人 | `restart_waits` |
| 問幾次、等幾秒 | 3 次、5 秒 | 寫名單的人 | 名單的 `fails`、`wait` |

## For Duet

Nothing was run here: only `ast.parse`, `bash -n`, `end-check`, and reading. New tests, harness `audit-misc`, `proto9/test/misc/`:

- `p-end-behavior.sh` (end-behavior): `*-stay-*` nothing starts it; `on-failure-*`, `always-*` which ends start it again; `budget-*`, `gave-up-*` 1 run + 3 tries, then stopped, also over a boot; `kill-*`, `sleep-*` a stop on purpose is never undone (a failure there is a real fault, not timing); `waiting-*` the time between end and next start; `*-ending-at-once-*` the caller is told, no second start; `set-*` also on a running proc; `shut-*` needs bwrap.
- `p-ping.sh` (ping): counts to three, one letter, one more when it answers again (`first-*` … `back-*`); `purpose-*` stopped by hand sends nothing; `told-*`; `crash-*` a proc that is down gets a letter with its kernel's words; `unsent-*` a letter that failed is tried again; `bad-*` exit 2; `nested-*` the name `a/b`; `timer-*` on a real timer (timing: up to 40 s). Letters read empty in all `letter-*` at once: the test's way to read `mail ls -j`, not the tool.

- `p-no-registry.sh` (no-registry): your own patch 0002, ported by hand: `save_or_say` sits in `kernreg.py`, the stand-in `launch` takes `by`. 12 passed on your base; not run on this main.

Most at risk: `p-proc-boot`, `p-proc-set`, `p-proc-args`, `p-wake-late*`, `p-cut`, `p-fork`, `p-self-fork*`, `p-watch*`, `base/kernel-race.sh`, `spec/proc/kernel/test/*`, `spec/proc/kernel/decl.json` (`ls -l` now takes 3 or 4 columns), the own tests of `wf/tools/aos-mv`, the install tests that list `bin/`. No test covers: a run taken back after a cut-off kernel with `--end-behavior` set; the setting through `aos-mv`; an agent that is a kernel, taken off and on while a start is waiting.

## For the window at the swap

R is the live root (`~/aos/run/root`), W is `~/aos/watch`. Only after Duet is green and the new home is installed. In this order:

1. Take out the six `aos-watch` cron lines (and `P=`, `B=`, `W=`, `R=` if no other line uses them). Both at once would send two letters for one fault.
2. Swap, boot. Then, running procs and all:
   - `aos req R kernel set user --end-behavior on-failure`
   - in `R/kernel/procs/llms`: `api-proxy`, `api-local`, `eca-kernel`
   - in `R/kernel/procs/peer`: `manjaro`
   - in `R/kernel/procs/repo-aos`: `chores`, `alt-backup`
   Not set (letters only, as their policies say `never` today): `alt`, `ops`, and the third `never` in `repo-aos.json`.
   New and optional: the same on R for the lower kernels `llms`, `peer`, `repo-aos`, which nobody restarts today.
3. Write `W/ping.json` (absolute paths, `~` is not expanded):

   ```json
   {"tell": "R/kernel/procs/repo-aos/kernel/procs/alt",
    "procs": ["user", "llms/api-proxy", "llms/api-local", "llms/eca-kernel", "peer/manjaro",
              "repo-aos/chores", "repo-aos/alt-backup",
              {"repo-aos/alt": "R/kernel/procs/repo-aos/kernel/procs/alt-backup"}]}
   ```

   Add the two others that say `never` in `repo-aos.json` and `guanyu.json`, as `<kernel>/<id>`.
4. Try it once: `aos-ping R W/ping.json --from <root of chores>`: every line `ok`. Then hang it on `chores`:
   `aos req <root of chores> agent timer add --name ping --every 1m -t 50 -- $AOS_HOME/bin/aos-ping R W/ping.json`
5. After a minute: `agent timer ls` on `chores` says exit 0; `aos req K kernel ls -l` shows the fourth column for the seven.
6. With the user's word, delete in W: the six policies, `repo-aos.json.old`, `*.state.json` of the policies, `*.lock`, `tmpmxmm_rgf`, `watch.log`. Keep `ping.json` and its state.

What differs then: no letters for waiting, parked, overdue, long background work (see `aos-top`); an agent that does not answer is never killed; `chores` hanging or gone means no letters at all (its kernel starts it again when it crashes, nobody notices when it hangs). The file `pause` no longer stops the asking: `agent timer rm ping` does.

To delete in the repo afterwards, in a line of its own:

- `proto9/lib/proc/watch/` (3 files); `proto9/test/misc/p-watch.sh`, `p-watch-bg.sh`, `p-watch-fail.sh`, `p-watch-never.sh`, `p-watch-policy.sh`, `p-watch-taken.sh` (not `p-eca-watch.sh`: that is `eca watch`).
- Parts that name it: `aos-watch` in `proto9/install/install-bin` and in the `bin/` line of `install/docs/01-tree-and-run*.md`; its row in `proto9/lib/README.md`; the WATCH column and `--watch` of `lib/proc/top/aos-top` with `test/misc/p-top.sh`; the crontab and policy part of `wf/tools/aos_refs_scan.py` with `proto9/test/tidy/refs.py` (let it read `ping.json` instead); `wf/workflows/dev-env/08-看門狗.md` (rewrite) and its line in `dev-env.md`.

## 沒做

- 舊看門狗沒刪（說好等新的綠了再刪）；`aos-top` 的新欄位；`dev-env/08` 還是講舊的，換版時改。
