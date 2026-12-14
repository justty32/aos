這份是 12-14 的調查報告：alt 的背景 `sleep 6000` 為什麼讓 `eca open` 開不了，以及能不能把 `sleep` 遮蔽掉、或改成 aos 的休眠。

← [eca-aos 筆記](notes.md)｜細節、實測與文件原文：[01-證據與實測](sleep遮蔽-調查-1214/01-證據與實測.md)

標記：【測】暫存夾實際跑過；【讀】讀程式或對話紀錄推的；【文】Claude Code 官方文件；【猜】沒驗證。

## 結論

- **卡住的不是 `sleep`，是「背景指令活得比那一輪久」。**`claude -p` 照官方設計，會等主對話開的背景指令跑完（或到它的時間上限），再多做一輪才結束【文】。alt 帶了 2 小時的 timeout，所以 `claude -p` 會一直等到 16:50；這段時間 aos 認為一輪模型呼叫還在跑，`eca open` 就被拒絕【讀】。換成背景的 `tail -f`、伺服器、`while true` 也會一樣卡住，最多 2 小時。
- **只遮 `sleep` 一定有漏洞**：PATH、function、alias、namespace 這四種，都擋不住 `python -c time.sleep`、`zselect`、`timeout N tail -f` 這類寫法【測】；而且根本擋不到其他長的背景指令。
- **Claude Code 本身有開關**：`CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` 會把 `run_in_background` 整個拿掉【文】。只在 aos 起 `claude -p` 時設，畫面不受影響。
- 15:43 停 agent 時，`claude -p` 被 SIGKILL 收掉，但 Claude Code 用 `setsid` 開的殼和 `sleep 6000` 沒被收到，變成孤兒繼續跑【讀＋測】。這是另一個要修的洞。

## 1. 根因：各種情況會怎樣

| 情況 | 沒畫面（`claude -p`） | 有畫面（tmux 互動） |
|---|---|---|
| 前景 `sleep 600` | Claude Code 自己會擋開頭是長 sleep 的前景指令（工具說明寫的，門檻查不到）；就算跑了，最多 10 分鐘就停【文】 | 同左 |
| 背景 `sleep N` | **`-p` 一直等到它結束或到上限**（沒帶 timeout 是 10 分鐘，帶了最多 2 小時），這段時間 `eca open` 都被拒【文＋讀】 | 沒有時間上限；那一輪照常結束，`eca close` 也照常可以關（看的是 agent 是不是 busy）【讀】。跑完會叫醒模型多做一輪。關畫面時它多半會跟著被收掉，到點叫醒就悄悄沒了【猜】 |
| 背景長指令（`tail -f`、伺服器、`while true`） | 跟背景 sleep 一樣 | 跟背景 sleep 一樣 |
| 背景子 agent、Monitor | `-p` 最多多等 10 分鐘，到了就停掉，結果丟掉【文】 | — |

證據：`claude -p` 不是因為管線被佔住才不結束。Bash 工具的輸出是寫到檔案的；我用假的 claude 測過，只有「claude 自己等」才會卡住【測】。時間線在分檔第一節。

## 2. 遮蔽的幾條路

| 路 | 做不做得到 | 擋得到 | 漏掉的 | 代價 |
|---|---|---|---|---|
| (a) namespace：把假 sleep 綁到 `/usr/bin/sleep` 上 | 這台 WSL2 上 `unshare -Urm` 和 `bwrap --ro-bind` 都試成功了【測】。但 `kernns.py` 現在只有 `ro`、`rw`、`mail` 三種，沒有「拿 A 蓋在 B 上」；eca-claude 也沒有 `kernel/ns`。另外，畫面裡的 CLI 是 tmux server 起的，根本不在 kernel 起的 proc 裡面【讀】 | 所有寫法的 `sleep`，含絕對路徑 | python、perl、zselect、`read -t`、`tail -f`、忙等迴圈 | 大：整隻 eca（CLI、設定夾、網路、repo）都要放進 bwrap，畫面那條路還得另外包 |
| (b) 環境變數：假 sleep 放在 PATH 最前面 | 做得到：快照最後會 `export PATH=…`，存的是 CLI 起來時、讀過 `.zshrc` 之後的 PATH【讀】；aos 能控制兩個入口（`eca-llm` 的 `cli_env`、畫面的 `SCREEN_ENV`） | `sleep`、`command sleep`、`env`、`nohup`、`timeout`、`xargs`、`sh -c` 裡的 sleep【測】 | `/usr/bin/sleep`、`/bin/sleep` 和上面那幾種 | 小。但模型叫的測試腳本也會吃到（例如 agent-1207 的測試裡有 8 處 `sleep 120`） |
| (c) alias／function | function 放進 `CLAUDE_ENV_FILE`，每個 Bash 指令前都會載入【文】；alias 經過 `eval` 也會展開【測】 | 只有直接寫 `sleep`、`\sleep` | `command`、`env`、`nohup`、`timeout`、`xargs`、子殼、絕對路徑，全都漏【測】 | 最小，也最弱 |
| (d) Claude Code 這一層 | ① 設 `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`，背景參數整個不見【文】。② 用 PreToolUse hook 擋 `run_in_background:true`，或用 `updatedInput` 把它拿掉；但 aos 的 hook 現在只裝在畫面那條路，`claude -p` 一個都沒有【讀】 | 跟背景有關的全部（不只 sleep） | Monitor、MCP task 還是會在背景跑（`-p` 最多多等 10 分鐘）【文】 | ① 一行，但 `-p` 裡的子 agent 會變成前景，派隊員的那一輪會一直跑到隊員做完。② 要給 `-p` 加 `--settings`，會碰到洞 197（使用者自己帶了 `--settings`） |
| (e) aos 這邊不擋，改掉「卡住」 | ① eca-llm 改用 `stream-json`，看到 `result` 就先回答，再用 SIGTERM 收掉 CLI（Claude Code 會收掉 Bash 行程樹）【文】。② 收一輪時先送 SIGTERM、等一下再 SIGKILL，避免留下孤兒。③ `eca open` 被拒時，訊息加一句 `agent ctl cancel` 這條現成的路，或加 `--force`【讀】 | 什麼指令都管得到 | ① 背景指令會被收掉，「跑完叫醒」的效果沒了 | ① 中等，要改 eca-llm 的讀法；② 和 ③ 小 |

`-p` 沒有「不等背景工作」的旗標。`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS` 只管子 agent、workflow、Monitor，管不到背景指令；時間上限的變數也只能調長、不能調短【文】。

## 3. 「sleep 變成 aos 的休眠」

aos 已經有的：`X agent timer add --after D|--at T -- <target>`（timer 0.3.0），alt 後來就是用 `--at 16:50 -- aos req X agent say --from X "…"`。kernel 的 `sleep`／`wake` 是「把 proc 收掉、記成 sleeping」，不是「睡 N 秒」，用不上。

假的 `sleep N` 可以有幾種做法（都是 (b) 或 (a) 的假 sleep，只有 N 超過門檻才動作，門檻例如 30 秒）：

1. **拒絕**：印一句英文，告訴模型改用 `agent timer add --after N`，然後非 0 結束。坑：寫成 `sleep 600; git push`（分號）的話，後面那段會**馬上**跑；輪詢迴圈、`set -e` 的腳本會失敗。
2. **轉成 timer**：替它 `agent timer add --after N -- … agent say`，說的內容是「你 HH:MM 下的 `<整行指令>` 到點了」（整行指令可以從 `/proc/$PPID/cmdline` 讀到），印一句「已排 timer，請結束這一輪」，然後非 0 結束。坑：跟 1 一樣，分號後面那段會提早跑；**子 agent 的 sleep 也會變成叫醒主 agent**（同一個 CLI 的環境，假 sleep 分不出是誰叫的）；沒有 `AOS_AGENT_SELF` 時要退回真的 sleep。
3. **2 再加上殺掉呼叫它的殼**（`kill $PPID`），讓後面那段不跑。坑：在腳本或 python 裡被叫到時，殺掉的是那支腳本，太粗暴。
4. **只在 `-p` 動作**：aos 只在 eca-llm 起 CLI 時設一個標記變數，畫面裡照真的睡。理由是畫面裡背景 sleep 不會擋到東西【讀】。坑：關畫面時它會被收掉，叫醒就沒了【猜】。

前景 `sleep 2` 這種短的，只能靠門檻來分；假 sleep 看不到 `run_in_background`，只有 hook 看得到（(d)②）。

## 4. 推薦

**一句話**：問題出在「`-p` 會等背景工作」，不是出在 `sleep`；最划算的是在 aos 起 `claude -p` 時關掉背景工作，再補上「收一輪時不留孤兒」；要不要再做假 sleep，由你決定。

**最小的一步**：在 `eca-llm` 起 `claude -p` 的環境裡加 `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`（只有 claude、只有沒畫面這條路），再用假 claude 寫一個測試，確認這個變數有傳進去。代價：`-p` 那一輪派的子 agent 會變成前景，那一輪會一直跑到隊員做完。

**最大的不確定**：這個變數在 2.1.346 的 `-p` 裡，是不是真的跟文件寫的一樣有效（照規矩不能用真帳號測，要等換版後拿一個小工作驗）。另外，畫面關掉時背景指令會不會跟著被收掉，也還沒驗。
