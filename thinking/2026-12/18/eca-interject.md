做得到：最省又穩的路是把畫面關著時跑的那次 `claude -p` 改成 stream-json 輸入、stdin 一直開著，aos 把插進來的話當成下一則 user 訊息寫進去；但「CLI 在這一輪做到一半時就收下這句話」還沒用真模型跑過驗證。

# eca 畫面關著時中途插話：可行性（12-18，只讀、沒叫模型）

## 1. 現在怎麼跑（已讀碼）
- 一輪 = eca-llm 起一次 `claude -p --output-format json`，接著帶 `--resume <sid>`（新對話帶 `--session-id`）、`--append-system-prompt`，再加 aos 的 MCP 設定。prompt 從 stdin 一次給完，然後 `subprocess.run` 等它結束（ecaargv.py `turn_argv`；eca-llm 第 169 行）。
- 對 agent 本體來說，整次 CLI 只算一次「問模型」。本體的規矩是「新的話在下次問模型前加進去」，可是 eca 在一輪裡沒有下一次問模型，所以這句話要等這次 `-p` 跑完，下一輪才帶 `--resume` 送進去。12-07 定的也是這樣：「畫面沒開，等這一輪完，下一輪一起送」。這一段是從規範和碼讀出來的，沒有實跑過。

## 2. 候選做法
| 做法 | Claude Code 支援嗎 | aos 要改什麼 | 風險 |
|---|---|---|---|
| A. `--input-format stream-json --output-format stream-json`，stdin 不關，跑到一半再寫一則 user 訊息 | `--help` 有寫（已驗）：stream-json 是 "realtime streaming input"，另有 `--replay-user-messages` 回報收到哪則。在 2.1.352 執行檔的字串裡看到 stdin 訊息帶 priority now/next/later、"delivered mid-turn"、queued_command attachment（推論：next 會在下一個工具邊界插進去）。沒實跑 | eca-llm 改成 Popen 加讀事件的迴圈，用量從 `result` 事件取；開一條旁路（例如 X/eca 底下一個檔或 socket），讓本體把話交給正在跑的 eca-llm；本體要把這句話記成「已收進這一輪」，和這一輪共用一個回答；eca/main.md 的規範要補一段 | 話剛好在 `result` 那一刻到，接不上，要退回下一輪送；收完要記得關 stdin，CLI 才會結束 |
| B. PostToolUse hook 回 `additionalContext` | 執行檔裡有 `hookSpecificOutput.additionalContext`（已驗字串）。畫面關著時 eca 本來就掛了 PostToolUse（steps 那組） | hook 去讀待收的話塞進去；記成已收的問題跟 A 一樣 | 只有用工具時才會觸發，純講話的一輪送不進去；模型看到的是附加上下文，不是有人說話，語意比較弱 |
| C. 開一個沒人看的 tmux 窗格，走畫面那條路（eca-a2a 現成就能在中途送話） | 畫面那條路已經在用 | 要多一種「畫面開著但沒人在看」的狀態；畫面開著時 `-p` 會被擋、open/close 的規範都要重想 | 改動大，CLI 要多開一個 TUI，又要靠貼上和 receipt，比較脆 |
| D. 中斷正在跑的 `-p`，再帶 `--resume` 把話重送 | 一定做得到 | 本體加「打斷後重跑」 | 做到一半的會丟掉或重做，工具的副作用可能做兩次，也白燒額度 |

agy 這次沒查，它要另外找路；以前的筆記寫 pi 在 rpc 模式下原生就能 steer。

## 3. 建議
- 做得到。照 A 做，B 當不想開旁路時的備案，C、D 不建議。
- 第一步先花一次 haiku 實測：開 `-p` stream-json，在它跑工具時寫入第二則訊息，看會不會在同一個 turn 裡被收下、priority 的值該怎麼填。收得下就照 A 做；收不下的話，A 退回成「這次跑完馬上接著送」，仍然比現在少起一次 CLI。
- 工作量（推估）：eca-llm 的串流跑法約 200 行，旁路加本體交話和記帳約 100 行，再加用假 CLI 的測試、規範一兩段，大約 agent 一到兩天。
