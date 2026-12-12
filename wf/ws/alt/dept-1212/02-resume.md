這份是調查線 alt-dept-1212 的實測報告：在暫存 aos9 根上驗「aos9-down／重開機後 aos9-up，run 底下的 fsm 與 eca 是不是馬上接回」（董事長 12-12 第 443 段）。

- 實測：12-12 12:49～12:53，opus。程式是 `git archive HEAD`（commit 見 `~/.aos/scratch/dept-1212/commit.txt`）抄出、照 `proto9/install/install` 裝進 `~/.aos/scratch/dept-1212/h`，run 夾 `.../r`。沒碰 `~/aos9`。
- 搭法：`aos9-up` 起 kernel main 與 eca（`src/eca-claude`，CLI 是 run.sh 第 21 節的替身 claude，`CLAUDE_CONFIG_DIR` 指暫存夾）；main 底下一隻 fsm `alice`（fake-llm）＝F，再一個 kernel，裡面一隻 `alice`＝F2。每隻給了：對話、cwd set、加兩支工具、received hook、3 秒 timer、goal 與 `ext rm compact`（F、F2）、三封信（1 看過留著、2 看完刪、3 沒看）、F 根裡與 cwd 裡各一個 `mynotes.md`。eca 先走 -p 問一句、再 `eca open`、經畫面問一句。
- 腳本與輸出都在 `~/.aos/scratch/dept-1212/`：`setup.sh`、`env.sh`、`lib.sh`（snap）、`p1-populate.sh`、`p2-downup.sh`（甲）、`p3-kill.sh`（乙）、`p4-eca-flight.sh`（eca 正常停時有話在畫面裡）、`out-p*.txt`、`out/snap-*.txt`（0-before、A1/A2、B1/B2）。
- 甲＝`aos9-down` → 停機期間寄信 → `aos9-up`。乙＝用記下的 pid（命令列或 env 含暫存路徑才殺，清單 `out/killlist-B.txt`）把 kernel、各 agent、timer proc、tmux 畫面伺服器、正在跑的 fake-llm／eca-llm／工具全部 `kill -9`（像斷電），寄信，再 `aos9-up`。

- 引用的既有測試在同一份副本上實跑（`qa.sh`，qa 帽環境）：`run.sh` 2071 過 3 錯（錯的是 24.2～24.4 `eca open -a` 接終端機，沒被引用；第 25、26 節 36 項全過）、`install/test.sh` 147／0（6.11～6.21 共 14 項全過）、`test-down.sh` 7／0。輸出在 `out/run.txt`、`out/install.txt`、`out/down.txt`。

## 總表

| 項 | fsm 正常 down/up | fsm kill -9 | eca 正常 down/up | eca kill -9 |
|---|---|---|---|---|
| 1 物件、狀態、叫醒、pid | 接回：還在、running、自己醒（沒人下令）、pid 全換 | 接回：同左；名單停在 running，kernel 起來自己當 sleeping 叫醒 | 接回：同 fsm | 接回：同 fsm |
| 2 對話 | 接回：history 全留，話號接著編 | 接回（history 全留）；但被打斷的那句變樣，見第 6 項 | 接回：history 留；session id 留著，-p 與畫面都帶 `--resume <同一個 id>` | 接回：同左 |
| 3 信箱 | 接回：看過／沒看的都在；停機期間的信起來後收進來並提醒；但停之前沒看的那封不再提醒 | 同左 | 同左（提醒走 -p 答掉） | 同左 |
| 4 timer、goal、ext、hook、tools | 接回：全留；timer 停機期間不叫、起來後照排 | 接回：同左 | 接回：同左（eca 沒設 goal） | 接回：同左 |
| 5 畫面 | 不適用 | 不適用 | 變樣：down 時畫面跟著關；up 後不自己開；沒畫面照樣收信答話；第一次 open 接回同一段對話 | 變樣：畫面（tmux）跟著斷電沒了；up 後不自己開；其餘同左 |
| 6 做到一半 | 接著做（併進下一輪）：llm 那輪的話留著、跟下一句一起送；工具那次被收掉、不重跑、沒有結果 | 變樣：那句留在 history，可是沒有任何一輪答它，listen 等不到；工具不重跑 | 接著做：畫面裡那句記成 waiting，跟下一句一起答 | 變樣：同 fsm kill -9，那句沒人答 |
| 7 自己的檔、cwd | 接回：根裡的檔、cwd 裡的檔都在；cwd set 換過的留著 | 接回：同左 | 接回：cwd 留著（第一次起時的 AOS9_CWD） | 接回：同左 |
| 8 巢狀 | 接回：裡層 kernel 與它底下的 fsm 一起睡、一起醒 | 接回：裡層 kernel 自己也照「被切斷」把底下的叫回來 | （eca 沒有 kernel 領域，不能掛下屬；它的下屬掛在它上面那層 kernel，同 fsm） | 同左 |

## 逐項證據

**1. 物件、狀態、pid。** 甲：`aos9-down` 後 `r/main/kernel/registry.json` 是 `{'eca-claude': 'sleeping', 'alice': 'sleeping', 'kernel': 'sleeping'}`，裡層 `.../procs/kernel/kernel/registry.json` 是 `{'alice': 'sleeping'}`；`aos9-up` 只印 `kernel main is up`（沒有 started the eca），`kernel ls -l` 三隻 running。pid：F 1126350→1138518、F2 1126438→1138598、X 1138502（原 1126286）、kernel main 1126026→1138482（`out-p2.txt`）。乙：kill -9 後 registry 全是 `running`（沒來得及改）；`aos9-up` 後 `r/main/log` 有 `eca-claude was running when this kernel was cut off: it starts again with the sleeping ones`（alice、kernel 各一行，裡層 kernel 的 log 再一行 alice），四隻都 running、pid 全換（`out-p3.txt`）。既有測試同結果：`install/test.sh` 6.13（kill -9 後 aos9-up，每個 kernel 自己把 eca、下屬、alt 的 eca 起回來）、6.19（down 後名單是 sleeping）、6.21（down 再 up：叫醒、不重起新的 eca）；`run.sh` 26.2（被切斷的 kernel 再起，原本在跑的與睡著的一起起、停掉的照停）。

**2. 對話。** fsm：起來時 log 印 `agent: restored from .../agent/save.json (17 history lines)`；history 編號接著（甲後 F 從 13 起，乙後到 22）。eca：`eca/session.json` 在兩種情況前後都是同一個 `6ce8a1db-…`；起來後走 -p 的那次替身收到 `"--resume", "6ce8a1db-…"`（`sb/ran-argv.log`）；第一次 `eca open` 替身收到 `--resume 6ce8a1db-…`（甲乙都是，`out-p2.txt`、`out-p3.txt` 的 `screen argv sid`）。注意：畫面帶 `--resume` 的條件是 `CLAUDE_CONFIG_DIR/projects/*/<id>.jsonl` 在（`ecalib.py` `claude_saved`、`screen_argv`）；替身不寫這個檔，是我照 Claude Code 的做法手放一個空檔，不放就會變成 `--session-id <同一個 id>`。〔推論〕真的 Claude Code：-p 那條一律 `--resume <id>`（`ecalib.py` `turn_argv`），畫面那條在 Claude Code 寫過 jsonl 時 `--resume`，所以對話內容由 Claude Code 自己的 `~/.claude*/projects/…/<id>.jsonl` 接回；那個檔不在 `~/aos9/run`，在 Claude Code 的設定夾。

**3. 信箱。** 兩種情況起來後 `mail ls` 都是：`1 in seen`、`3 in new`、停機期間放的 `4 in new`（乙再多 `5`）；看完刪掉的 2 不回來。停機期間 `mail put` 回 `... is not running; the letter will be read when it starts.`，信進 `agent/mail/spool`（每隻 1 封）。起來後 history 多一句 `[mail] 1 new: #4 PROGRESS ... put while down A`，假模型答了。停之前就沒看的 #3：起來後不再提醒（提醒只算停機期間進來的；規範 agent 第 58 條就是這樣寫的），信還在、`mail ls` 看得到。eca 一樣，提醒由 -p 那條答掉（沒畫面也收信）。既有測試：`install/test.sh` 6.12、6.15。

**4. timer、goal、ext、hook、tools。** 甲乙起來後 snap 都一樣：`timer ls` 的 `t1 every 3 ... tick.sh F` 還在；停機 7 秒間 tick 數 10→10（不叫），起來後繼續增加（F 41 次）；goal `status: paused, reminders: 1, max: 1` 原樣；`agent ext ls` 是 `goal tools-call llm-self aos-mcp`（拿掉的 compact 沒回來）；`hook ls` 四個事件都在、hook-recv 起來後繼續寫 log；`tools ls` 多加的 `now slow` 在；llm 設定不變。存法：history、llm、system、tools、hooks、goal、cwd、mail、未答完的輪存在 `X/agent/save.json`；timer 名單在 `X/agent/timer/`；ext 在 `X/ext`。

**5. eca 畫面。** 甲：`aos9-down` 印 `the screen aos-eca-dc5117ee57 closed with its eca (the eca closed it as it stopped)`；`aos9-up` 後 tmux 伺服器沒有、`screen-argv.log` 0 行（沒起替身）。乙：tmux 伺服器也被殺（模擬關機），up 後一樣沒畫面。沒畫面時：`agent ask "eca after A no screen"` → `cli -p: eca after A no screen`，停機期間的信也照收照答，所以算接回。第一次 `eca open`（`eca open -a` 就是 open 再接上）起一個新的 CLI 行程，帶 `--resume <原 id>`，接上去看到的是 Claude Code 重新載入原對話的畫面〔推論：替身沒有畫面內容，真 CC 的樣子沒測〕。既有測試：`run.sh` 25.2（ctl stop 時畫面關、tmux 伺服器整台收掉）、25.3（再起不自己開畫面、`peek status: screen: closed`）、25.4（再 open 是同一個 session）、25.7（kernel 停時畫面跟著關）；`install/test.sh` 6.17b。

**6. 做到一半。** 甲（正常停）：F 正在跑 `slow 20` 的 llm 呼叫、F2 正在跑 25 秒的工具 `slow`。down 只花約 1 秒（llm 與工具行程都被收掉）。起來後 F 那句 m7 跟停機期間的信併成一輪答（`"ids": ["m7", "m8"]`）＝規範 agent 第 26 條。F2：history 留著 `[call slow]`（assistant 帶 calls），沒有工具結果；`slowtool.log` 只有 `start`、沒有 `end`，起來後也沒再跑（不重做）；那句 m7 併進下一輪答掉。eca（`p4-eca-flight.sh`，替身晚 15 秒才收話）：起來後 `agent status` 第二行 `waiting: m13 (their round stopped: the agent stopped; they go to the model with the next message ...)`，下一句來時 `"ids": ["m13", "m14"]` 一起答。既有測試 `run.sh` 25.6 同。
乙（kill -9）：F 的 `slow 20 B`（m10）、F2 的 `use slow {}`（m9）、eca 的 `eca in flight B`（m9）——起來後三隻的 `save.json` 裡 `groups` 都是空的，`listen m10`／`listen m9` 等到逾時（`timeout 3` → 124），之後的輪 ids 不含它們。F 的答案裡看得到 `echo: slow 20 B | …` 只是因為 fake-llm 會讀上一則 assistant 之後的 user 行；那句在 history 裡、模型看得到，但沒有一輪算答它。eca 走 -p 時只送這一輪的話給 CLI，所以那句連 CLI 都沒再收到（`sb/ran.log` 裡沒有它）。原因（程式）：`agent.py` 的 `save()`（約第 97～111 行）只存停著的輪（stalled、parked、retryq），正在跑的那一輪（`self.round`）只在正常停時先轉成停著的再存；kill -9 沒有這一步。規範 kernel 第 24 條對 kill -9 只寫「自己處理」，agent 規範沒寫被 SIGKILL 時正在答的話怎麼辦。

**7. 自己的檔、cwd。** `F/mynotes.md`、`wd2/mynotes.md` 兩種情況都在；F、F2 的 `cwd` 一直是 `cwd set` 換過的 `.../wd2`，eca 一直是第一次起時的 `.../wd`（`AOS9_CWD` 之後不再看，`aos9-up` 檔頭就這樣寫）。根裡的 `log` 接著寫（不清）。

**8. 巢狀。** main → kernel → alice（F2）：甲時三層一起記 sleeping、一起叫醒（registry 與 pid 見第 1 項）；乙時裡層 kernel 被 main 當「被切斷」起回來，它自己又照自己的名單把 F2 起回來（裡層 log 一行 `alice was running when this kernel was cut off`），F2 的 history、信、timer、goal 都接回。既有測試：`run.sh` 26.2「inside it, the subagent it was running」、第 28 節；`install/test.sh` 6.13 的下屬。

## 靠什麼接回

- 規範：kernel 第 19 條（running／stopped／sleeping）、第 22～24 條（start、sleep／wake；kernel 停時把在跑的收掉記 sleeping，再起時自動叫醒；被 kill -9 時名單上還記 running 的也照樣起、先確認舊的不在）、第 34 條（kernel 底下的 kernel 一層層往下）；agent 第 26 條（再起時接著 history 與 system、llm、tools、hook、cwd，不從原始碼重來；停時沒答完的併進下一輪）、第 28 條（cwd）、第 34 條（停著、擱著的輪與已答的答案也存）、第 52～53 條（timer 名單接著、起來後才開）、第 57～58 條（投遞程式停著也在，停機期間的信先放好，起來收進來合成一次 new_mail）；eca 第 10、62、63 條（停時關畫面、再起不自動開畫面、被畫面擋下的輪自動重跑）、第 6 條（畫面與 llm 那條是同一段對話）。
- 存在哪：`r/<kernel>/kernel/registry.json`（每隻的狀態；sleeping 就是這裡記的）；`X/agent/save.json`（history 等）；`X/agent/timer/`；`X/agent/mail/spool`（停機期間的信）；`X/eca/session.json`（CLI 的 session id）；對話本體另在 Claude Code 自己的 `projects/…/<id>.jsonl`。
- 程式：`kernlib.py` 第 105～107 行（載入名單時把 running 改 sleeping 並記 cut off）、第 122～124 行（起來時叫醒所有 sleeping）、第 131～149 行（停時全部收掉記 sleeping）；`kernold.py`（舊的還活著就不起第二隻）；`agent.py` `save()`／`restore()`；`ecalib.py` `read_session`／`write_session`、`turn_argv`、`screen_argv`、`claude_saved`。
- `aos9-up` 怎麼決定叫醒誰：它不決定。它只起 kernel（`setsid … kernel K`），叫醒誰全由 kernel 照自己的 registry 做；`aos9-up` 只在 registry 空（第一次）時多 `kernel exec` 一隻 eca。`aos9-down` 只對每個 kernel 發 `ctl stop`，再收留下的畫面、列（不殺）剩下的行程。
- 重開機後誰跑 `aos9-up`：沒有。`proto9/install/` 與 repo 裡沒有 systemd 單元、cron、shell profile 叫 `aos9-up`；README 寫的是「隔天開機（或 17:00 直接關機後）：aos9-up 就好」，是人手跑。`systemctl --user list-unit-files | grep -i aos` 只有 proto8 那一代的 `aos-user-tick.service/.timer`（disabled）與 `aos-view.service`（disabled，跑 `~/aos-home/.../aos-view`），都跟 aos9 無關。

## 董事長那句話哪裡對、哪裡要加但書

- 對：`aos9-down` 後關機或直接斷電，之後手跑一次 `aos9-up`，fsm 與 eca 都會自己回來（不用再 exec），名字、history、cwd、信箱、timer、goal、ext、hook、工具、根裡自己的檔都在；kernel 底下掛 kernel 也一層層回來；eca 跟 Claude Code 的同一段對話（同一個 session id，`--resume`）也接著。
- 但書一：不是「開機就接回」，要有人跑 `aos9-up`；沒有任何自動起的安排。
- 但書二：eca 的畫面不會自己回來。沒畫面時它照樣收信、答話（走 -p），要看畫面得自己 `eca open -a`，那時才起一個新的 Claude Code 接原對話。
- 但書三：斷電／kill -9 那一刻正在答的那句話會變成沒人答（在 history 裡，但 listen 永遠等不到、下一輪也不算它；eca 那句連 CLI 都沒再收到）。正常 `aos9-down` 沒這個問題（併進下一輪）。
- 但書四：不論哪種停法，正在跑的工具呼叫被收掉、不重跑、沒有結果；llm 那一輪要等下一句話來才補答，不會自己接著做。
- 但書五：停之前就沒看的信，起來後不再提醒（只提醒停機期間進來的），信本身還在。
- 但書六：timer 停機期間不叫，起來後照排（錯過的補不補照 `--missed`，規範 timer 第 5 條，沒單獨測）。

## 沒測到的

- 真的重開機（只用 kill -9 模擬；沒測 tmux 的 socket 檔、/tmp 被清之類開機後才有的差別）。
- 真的 Claude Code：畫面上看到什麼、`--resume` 真的載回內容、第一次的信任問題（替身沒有）；只讀程式推。
- 只有 kernel 被殺、agent 還活著（`run.sh` 26.3 有測：不起第二隻、留著 sleeping），這次沒另測。
- timer 的 `--missed once` 補叫那一次沒單獨看；被畫面擋下的輪（eca 第 63 條）在 kill -9 時沒測。
- 多帳號 kernel（`alt.env`）沒搭；`install/test.sh` 6.9、6.13 有。
