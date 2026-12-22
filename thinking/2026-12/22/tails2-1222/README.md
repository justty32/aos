tails2-1222：四個小尾巴一起收：中文規範樹同步（含等 agent-ops 的三頁 proc/kernel）、登記「eca 夾裡只有 ecascreen 叫 tmux」的測試、compact-hold 的 c4a-status 照 round: 行改期待、base/main-detail 寫明 AOS_MTPP 被拒退 2 寫 stderr

# tails2-1222

← [12-22](../README.md)｜相關 [eca-seam-1222](../eca-seam-1222/README.md)、[agent-ops-1222](../agent-ops-1222/README.md)

他 12-22 在 alt 畫面選「小尾巴一起收」。opus 帶隊審，sol7、sol8、sol9 寫檔，sonnet 跑測試。

## 做了什麼

1. **中文規範樹**（不進 git，沒有 commit）：`wf/tools/spec-zh sync`（預設走 llm-proxy，沒用 `--via`）產了 34 頁，33 頁一次過；`proc/kernel/readme.md` 兩次都用了禁字「程序」，再跑一次 `gen` 過了。`proc/kernel` 的 exec、readme、rename 三頁都重產了。之後 `status` 剩下的 `cost/readme.md`、`claim/readme.md`（缺）與 `cost/claim/readme.md`（孤兒）是 rf-s4-1222 還沒交的改動，不是本線的，沒動；`base/main-detail.md` 等第 4 件交了再重產。
2. **登記測試 eca-screen-seam**（`proto9/test/eca/screen-seam.sh`，登記在 `test/run`、`test/eca/README.md`）：在裝好的 `lib/agent/eca` 裡，除了 `ecascreen.py`，沒有一行（不算註解）有 `'tmux'` 字面、`tmux_argv(`、`SCREEN_KEYS`，或 shell 直接跑 tmux；`ecalib.py` 的 `from ecascreen import …` 轉出、提到 tmux 的錯誤訊息都放過。另兩項：`ecascreen.py` 自己找得到（掃描不是空轉）、在複本裡種兩處呼叫會被抓到。只用 grep，不起 kernel。
3. **compact-hold 的 c4a-status**：agent-ops 第 3 步（474e60c45）後跑一輪時 status 多一行 `round:`，`spec/agent/impl.md`「agent status」寫的順序就是 round: 在 compacting: 前面，所以程式對、測試的期待舊了。c4a 那時有一輪在跑（工具 b1 卡著），改成第 2 行查 `round: … tool … since … step …`（新項 c4a-round）、第 3 行查 compacting:。c4b 那時是 hook 擋著 compact、沒有一輪在跑，第 2 行本來就是 compacting:，不改。
4. **base/main-detail.md 的 AOS_MTPP**：被拒時 `aos` 在 stderr 寫一行英文說哪段被拒、退 2。對過程式：`lib/base/cmd/aos` 的 `check_mtpp`（`say` 寫 stderr、回 2）與 `aos_ops.py` 的 `plan`（`_refuse(2, …)`、`_fail` 寫 stderr）；跟 `base/call.md`「Common exit codes」（2＝被拒的呼叫）與 `base/cmd/main.md`「Its own output and exit code」（aos 自己的錯是 stderr 一行 `aos: `，2＝用法錯或拒絕）一致，沒有衝突要回報。別的呼叫端說法不同（kernel exec 包在自己的 cannot start 裡回 1，req 程式庫的 run 回 126／127），規範那句只講 `aos`，不寫訊息原文。

## 怎麼驗

- scratch（HEAD 加本線四個程式與規範檔，`cmp` 對過）`test/run --only eca-screen-seam compact-hold eca-clear check`：178 過、0 不過（check 55、compact-hold 90、eca-clear 30、eca-screen-seam 3）。
- 乾淨 HEAD `--only compact-hold`：88 過、1 不過，就是 c4a-status（讀到的是 `round: m12 tool ttool since … step 2 deadline …`）。
- 反證：在 scratch 安裝的 `agentscreen.py` 末尾加 `E.tmux_argv(name, 'ls')`，eca-screen-seam 的 seam-none 不過並點名那一行；還原後 3 過。
- `end-check` 沒有本線的問題（印出的都是 resource-framework-1221 的檔）。
- 沒跑整套、沒跑 fit。
