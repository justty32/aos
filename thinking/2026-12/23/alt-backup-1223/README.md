alt-backup-1223：alt 的備援 `alt-backup` 準備好了：平時睡著幾乎不用 CPU，看門狗講 alt 的信改寄給它；它先看、告訴他、請 ops 與 comp-wsl 先等，alt 當掉才起一次。活樹還沒動，照 runbook 做。

# alt-backup-1223

← [12-23](../README.md)｜他的話（12-23，alt 的畫面，問「alt 出事時信寄給誰」）：「掛一個alt-backup。就是一個平時是休眠狀態不太占cpu的，你的備援」

| 檔 | 是什麼 |
|---|---|
| [runbook.md](runbook.md) | alt 照做的步驟：指令、看到什麼算對、怎麼退 |
| [system.md](system.md) | 它的系統文字（英文，4 KB 內），放到 `~/repo/aos-comp-wsl/alt-backup/` |
| [alt.json](alt.json) | 新政策檔：看 alt，信寄給 alt-backup |
| [repo-aos.json](repo-aos.json) | 取代現在那份：看 chores、comp-wsl、alt-backup，信寄給 alt |
| [check-policy.sh](check-policy.sh) | 三份政策一次試跑，不寄信 |

平時的說明在 [dev-env/10-alt-backup](../../../../wf/workflows/dev-env/10-alt-backup.md)。

## 設定與理由

- **`$AOS_HOME/src/eca-claude`、kernel repo-aos、名字 alt-backup**：跟 alt 同一種、並排，alt-backup 可以直接請同一個 kernel 起 alt。
- **cwd `/home/guanyu/repo/aos`**：跟 alt 一樣，頂上時規矩（`AGENTS.md`）自動讀到。
- **帳號 `~/.claude`（不寫 env）**：alt 用 `~/.claude-alt`，同帳號的話額度一用完兩個一起啞。代價：它跟 comp-wsl、ops 等共用額度，那邊用完時它醒不來（alt 會收到講它的信）。
- **`--fresh`**：每封信開新對話，花費固定；跨封的記憶靠 `~/aos/scratch/alt-backup/log.md`。
- **opus、effort high**：很少醒，醒了要判得準；要它頂上時也是窗口的工作。每輪多少錢見「試過的」。
- **`--dangerously-skip-permissions`**：樹上的 eca 都這樣；沒畫面時沒有人能按同意。所以「不准做什麼」靠系統文字，不是機器擋。
- **llm 行不寫 `--eca-kernel`**：alt 要用的那個 eca-kernel 滿了或停了，正是備援該醒的時候；寫了就會跟著等（最多三小時）或失敗。代價：它那一輪短的 claude 不算在 10 個名額裡。
- **畫面**：aos 不會自己開，只有人打 `eca open` 才開。
- **講 alt-backup 的信寄給 alt**：兩邊同時叫不到模型時（例如斷網），會互相寄 `stalled`／`recovered` 直到有一邊恢復；那些回合都是失敗的，幾乎不花額度。不想要的話改寄到他的待看清單（`notify` 用 `attention`，`from` 要寫絕對路徑）。
- **alt-backup 崩了讓看門狗重起**（`alt`、`comp-wsl` 是 `never`）：它平時沒有手上的事，重起不會弄丟東西；沒回應只寄信。
- **`alt.json` 的 `background_sec` 是 1800**：alt 派背景工作是常態，照預設 5 分鐘會一直叫醒它。

## 試過的（暫存樹，已收掉）

- 假 CLI，裝著的版本 1b5ec4bac 與現在的 main 都跑過：建立那行、設模型與文字、來信跑一輪、回到 idle。
- **睡著的花費**：兩支 python（agent、timer），RSS 26 + 18 MB（PSS 14 + 8 MB），60 秒用 CPU 0.02～0.03 秒；沒有 claude。
- main 上：`kill -9` alt（畫面開著）→ 看門狗寄 `down` → alt-backup 醒。alt 的畫面還在；`kernel start --if-since` 起回來後接回同一個畫面；重複起會被拒（退出碼 1）。
- 不停 alt 的演練（假的舊狀態檔）會寄出 `recovered`。
- **真的小模型**（haiku，2 輪，main 的版本）走完整條：alt 被 `kill -9` → 看門狗寄 `down` → 它判「當掉」、起一次、放一則中文通知、寄信給 ops 與 comp-wsl、記兩行、結束（23 秒）；接著的演練信它判「沒事」、只記一行（13 秒）。之後系統文字只改了兩個小地方（通知寫本地時間、刪半句）。
- **叫醒一次多少錢**：照這兩輪的 token 數用 opus 的單價算（單價由 butler 的用量紀錄反推）約 0.17～0.26 美元；真的 opus 沒跑過，會想得多一點。一次事故通常兩封信。
- 建立那行的來源要寫完整路徑：寫 `'$AOS_HOME/src/eca-claude'` 會被拒（實際撞到，runbook 已改）。

沒看過這份東西的 opus 讀過一遍，找到 15 處，改進去 13 處：其中一條（講它自己的信改寄給他）照任務書留給 alt，理由寫在上面；一條（下個版本「閒著但有背景工作」超過 30 分會叫醒它）只記在這，alt 平常開著畫面，碰不到。

## 沒試過的

- 活樹上什麼都沒動；第 4 步的 `check-policy.sh` 與 crontab 那段沒有跑過（要新版）。
- 額度真的用完、`ops` 或 `user` 停著、他在 alt-backup 的畫面上要它頂上，都只寫在文字裡。

## 要他定的

1. **帳號**：甲 `~/.claude`（推薦，alt 的額度用完時它還醒得來；跟 comp-wsl、ops 共用額度）／乙 `~/.claude-alt`（跟 alt 一起啞）。
2. **模型**：甲 opus（推薦，每次約 0.2～0.3 美元，頂上時也夠用）／乙 sonnet（較省，沒量）。
3. **它可以自己做到哪**：甲 alt 當掉時自己起一次（推薦；當掉時起它不會弄丟東西，畫面還在）／乙 只通知，不起（把 system.md 的 `START, TELL, MAIL` 改成 `TELL, MAIL`，並刪掉 START 那段）。要不要在活樹上真的停一次 alt 來試，也由他說；不試就只有暫存樹的證據。
