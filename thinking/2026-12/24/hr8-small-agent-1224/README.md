hr8-small-agent-1224：關進盒子的 eca 開機後會自己醒了；看門狗、排隊的訊息、log、信箱、目標檢查等幾條寫死的規矩改成可以設。

← [2026-12-24](../README.md)｜從 [hardrules-1224](../hardrules-1224/README.md) 施工計畫第 8 條（A10 A13 B14 B16 B19 B21）來

## 他的話

「乙 十條照順序全做」；「以後都不要寫死，就用預設」。

## 開機後睡著不醒的那隻

- 現象：12:28、12:57 兩次停起，活樹上一隻關進盒子的 eca（帶 kernel、有自己的清單）留在 `sleeping`，手動 `kernel wake` 馬上起來；旁邊沒清單的那隻有醒。
- 原因：一棵樹裡每個 kernel 各自叫醒底下的 proc，同時進行，每隻只試一次。它的清單寫了 `<root>/kernel/srv/eca-kernel`，清單上的路徑必須在；輪到它約在 12:57:52.8，那個連結要等 eca-kernel 12:57:53.07 起來才有。套不上清單就照規範記成睡著，之後沒人再試。navbot 那隻清單寫一樣的連結，但輪到得晚（53.5），所以都醒。
- 為什麼看不到：那句話寫在上面那個 agent 的 log，而它起的時候沒要 log。
- 改法：只有「清單套不上」這種失敗，kernel 在背景再試，每次重讀清單，最多 600 秒（`lib/proc/kernel/kernwake.py`）。別的 proc 和 agent 的 `started` 不等它；中間被 kill、改名、刪掉的就不動。
- 沒帶 kernel 的樣子也算：普通 kernel、清單是共用的 `kernel/ns.json`、寫著 `…/kernel/srv/<名字>`，走的是同一段（`launch` → `kernns.plan` → `NsError` → 背景再試），所以也會自己醒。12-24 Duet 補了測試 `test/misc/p-wake-late-link.sh`，程式不用改就過。
- 同一天 srv-simple 那條線把連結改成 `aos-boot` 在叫醒任何 proc 之前就放好（`kernel/links.json`），所以這種連結現在通常第一次就在；背景再試管剩下的（清單寫 sock、別的 proc 才會建的檔）。
- 重現：`test/misc/p-wake-late.sh`，暫存樹、真的盒子、假模型；清單改寫成一個服務的 sock，不靠 `kernel srv`（同天另一條線拿掉它）。舊程式醒不來。

## 其他

| 條 | 以前 | 現在 |
|---|---|---|
| 開機 | 叫不醒的原因只在 log | `kernel ls -j` 的 `unwoken` 寫著 |
| A10 | 排隊的訊息收不回 | `agent ctl cancel <id>` 收得回，不進歷史 |
| A13 | 看門狗不管 `kernel add` 收的 proc | 連三次沒回應寄一封，好了再寄；不起不停 |
| A13 | 叫不醒的只寄信（他 12-23 裁的） | 預設一樣；政策檔寫 `"not_woken": "start"` 就起，信裡有 kernel 說的原因 |
| B19 | 看門狗只會重起或寄一種信 | 每支可寫 `level`、`run`（出事時跑一次的程式） |
| B19 | log 1 MiB 切到 64 KiB | `K/kernel/conf.json` 的 `log_max`、`log_keep` |
| B19 | `src merge` 全收 | `src merge "<項目>" …` 只收指名的；指名 conflict 就拿原始碼夾的 |
| B19 | 信箱 2000 封、32 MiB | 收件人的 `agent/mail/limits.json` |
| B19 | attention 每次起來都把兩個 hook 放回去 | `attention/conf.json` 的 `"hooks": "keep"` 就照你改的 |
| B14 | 目標檢查 20 秒 | `goal set --check … -t SEC`（最多 280） |
| B14 | 原始碼夾的 hook 一律 60 秒、沒參數 | 旁邊放 `<hook>.json`：`timeout`、`argv`；`hook ls -l` 看得到時限 |
| B14 | 來自原始碼夾的 timer 刪了下次又回來 | 刪了就記住，手動加同名的才回來 |
| B16 | 登記的程式行寫不出 `$ARGS` 這種字 | 寫 `$$ARGS` |
| B21 | 「你不能送請求」「絕不叫使用者」「別寫 K/.sock」 | 說預設是什麼、由誰決定；執事不代他作主那幾條沒動 |

沒寫設定的，除了上面 A13 第一列與 timer 那列，行為都跟以前一樣；另外以前寫成 `$$NAME` 的字會原樣傳兩個 `$`，現在少一個。

## 跑過什麼、在哪份程式上

12-24 14:04 WSL 掛掉，之後他裁「丙 測試交給 Duet」，這台不再跑測試。下面都是掛掉前、在還沒併進 main 的複本上跑的；**現在的 main 一次都沒跑過，整套也沒跑過，真 CLI 沒試過**。

- 新測試全過：p-wake-late 17、p-log-limits 9、p-src-merge 12、p-watch-policy 33、p-attention-hooks 9、p-goal-check-time 7、p-mail-limits 12、p-hook-settings 10、p-timer-rm-source 9、p-ctl-take-back 15、p-later-escape 5；每支在舊程式上都有不過的。
- 旁邊的：kernel-race、p-orphan、ns-proc、p-top、p-watch 五支、updatable-follow、mail、mail-pointer、p-attention、p-me、p-goal、p-weak-model、p-timer、hook-robust、hookiso、blueprint-link、blueprint-cli、blueprint-tree、agent-cli。
- 沒跑完：ns/list、ns/updoor。沒跑過：`test/fit/tree-agent-timer.sh` 改的兩行（原本要求「刪了會回來」）、p-user-door。

Duet 要跑：整套，特別看 audit-misc（上面的 p-* 都在裡面）、kernel-race、ns-list、ns-updoor、ns-proc、mail、mail-pointer、updatable-follow、hook-robust、agent-cli、agent-save、blueprint-*、fit。

## 冷審

一位沒看過的 agent 只讀不跑，審出 8 點（一點中等、七點小），沒有擋下交件的，也沒有破壞調查說要留的規矩。修法在 [review.patch](review.patch)，**沒跑過所以沒套**。沒套之前：

1. **看門狗對 `kernel add` 收的 proc 多寄四種信**：不只沒回應，它在等人、停著、背景太久、逾時也會寄。補丁改回只看有沒有回應。
2. `"not_woken": "start"` 遇到名冊裡沒有 `since` 的舊紀錄，不起也不寄信。
3. `limits.json` 的 `bytes` 設很小時，比它大的信會被說成「讀掉一些就收」，其實永遠收不下；從 spool 收會多收一封。
4. hook 的 `<name>.json` 寫了大到離譜的 `timeout`，通知 hook 會停擺；巢狀太深則 agent 起不來。
5. 來源夾有一次起來時不在，刪掉的 timer 的紀錄就忘了，下次又回來。
6. 盒子裡的寄件人只看得到收件口時，用的是預設上限（補丁只補規範的話）。
7. 背景再試時名冊寫不進去，其他等著的就不再試。
8. 看門狗的 `run` 開不了暫存檔，那一輪後面的 proc 沒看。

套法：在 repo 根 `git apply thinking/2026-12/24/hr8-small-agent-1224/review.patch`，再跑 audit-misc、mail、fit。補丁裡第 3、4、5 點有測試，第 1、2、7、8 點沒有。

12-24 Duet 已套上並補了第 1、2、7、8 點的測試（在 p-watch-policy、p-wake-late）；第 3 點多改一處：收件人 log 那行也照實說裝不下。第 6 點只有規範的話，沒有測試。

## 沒做

- B14 的「摘要用別的模型寫」（`agent compact --llm <一行>`）：一行都沒寫。
- `system-noshell.md` 的「只寫你工作的夾」與 `eca-kernel.md` 第 21 行，也是「設定說了算」的話，這次沒改。

## 自己選了什麼（沒問他，都能改）

| 事 | 選的 |
|---|---|
| 開機再試 | 0.5 秒起慢慢拉長到 15 秒一次，共 600 秒；只試清單套不上的 |
| 看門狗 | `not_woken` 預設照舊只寄信；`run` 一次事故跑一次、最多 30 秒；`level` 預設 high |
| `goal set -t` | 最多 280 秒（工具本身上限 300） |
| log | `log_max` 0 是永不切；`log_keep` 不超過 `log_max` |
| 信箱 | 上限對信箱與每個 spool 各算各的 |
| timer | 刪了就一直不在，直到手動加同名的，或來源檔不再寫它 |

## 出過的錯

13:30 我把自己的 `kernlib.py` 複製進 repo，蓋掉 srv-simple 那條線還沒提交的改動（刪五行）。發現後用他們自己的工具放回，他們後來提交的內容是對的。之後的搬檔腳本遇到沒提交的改動就停。
