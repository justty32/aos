main 的信沒跳進畫面，是因為 main 的 agent 那行 llm 還指著 12-17 拿掉的舊名路徑 `lib/agent-1207/eca-llm`，每一輪在叫 eca-llm 之前就失敗，信的通知從沒送到畫面；12-19 也一樣沒送到過。

← [2026-12-20](../README.md)

線 notify-miss-1220，12-20。他早上問「沒跳進畫面？派agent去查查爲何」。活樹只讀過，沒寄、沒下令、沒碰 tmux。

## 原因

1. `main/agent/save.json` 的 `llm` 是 `["/home/lorkhan/aos/home/lib/agent-1207/eca-llm", "claude", "--dangerously-skip-permissions"]`。`lib/agent-1207/` 在 77ae12978（12-17「拿掉舊名連結」）之後就不再裝了；`doing-eca.json` 記著 12-18 晚家機重裝後 argon 也撞到同一件事，所以從那時起這條路徑就不在了。今天 09:13 重裝的 home 裡也沒有它。
2. 新信進來時 `new_mail` 的 hook `mail_notify` 有跑，跑法是 `aos req main agent say --from …`（`proto9/lib/agent/mail/mail_notify` 末段）。say 開了一輪，`agentround.py:148` 的 `L.run_capture` 起不了程式，結果在 `:181-187` 收成 `llm failed: …/agent-1207/eca-llm: no such file or folder`，這一輪被停住（stalled）。eca-llm 一次都沒跑，所以 eca-a2a 不會把話寫進畫面的 socket。
3. 被停住的輪要等「下一則話」再一起送，下一輪照樣失敗，就這樣一直疊下去。活樹 `main/agent/status` 寫著：`waiting: m1 … m18 (their round stopped: llm failed: /home/lorkhan/aos/home/lib/agent-1207/eca-llm: no such file or folder; …)`。
4. 沒人發現，是因為 `eca peek status` 照樣印 `a2a: on, wait 30 s`。`agentecapeek.py` 判斷時只看 `split_llm`，而 `split_llm` 只比 llm 那行第一個字的檔名，不管那個檔在不在。

## 證據（活樹，只讀）

- `save.json` 的 `groups` 只有一組，`where: stalled`，18 則（m1–m18）全在裡面。依序是 #1（12-17 08:48Z）、#7、#8、#11、#12、#15、#16、#21、#22、#25、#26（12-19）、四則「8 unread from before」（每次起樹那則），以及今天的 #29、#31、#32。只要有任何一輪成功過，這一組就會被清掉；它一直在，表示從 #1 起沒有一輪成功過。
- `eca/a2a/events.jsonl` 只有今天 01:24:40Z 的一行 `start`（SessionStart、socket `/run/user/1000/cc-socks/25660.sock`、`source: resume`），沒有任何投遞或 prompt 的行。
- 活樹裡全部 eca/agent 的 `save.json` 都掃過一遍，只有 main 的 llm 指著不在的檔。
- 畫面的對話紀錄（`~/.claude/projects/-home-lorkhan-repo-aos/`）裡，12-18、12-19（b96f0070）、12-20（dc943ab9）都找不到一則 `<cross-session-message>`。12-19 那幾封（#12、#21、#22、#25、#26）到現在也還是 `new`。所以說「12-19 有跳進來」是記錯了：那天窗口是自己去看了檔，或被他問了才知道。

## 排除了的

- 忙碌中搶不到時機：eca-llm 根本沒跑，`eca/busy`、`a2a/waiting` 都不在。
- 重開畫面把狀態弄丟：settings.json 是 09:24 重寫的，五個 hook 都在；SessionStart 也記下了 socket，那個 socket 現在還在。
- 12-20 的改動留下了擋路的記號：`eca/a2a/stopped`、`waiting`、`eca/busy` 都不在。插話、Esc 那條路要等 eca-llm 跑起來才會走到。
- 重裝後 notify hook 沒掛回去：`agent hook ls` 印 `new_mail 1`，`mail_notify` 的連結也通到 `lib/agent/mail/mail_notify`；今天三封信在 history 裡各有一則 `[mail] 1 new`，表示 hook 確實跑了。

## 重現（暫存樹，假 CLI）

`scratch up --line notify-miss-1220`（HEAD e0c12f81f）。HEAD 比裝的 c2710b86d 多 4 個 commit，都是共用工具與上限表的整理，沒動 round、llm 那條路，不影響這次結果。PATH 最前面放一支假 `claude`，被叫到就寫檔、退 1。起 `src/eca-claude`，把 llm 設成舊路徑：`agent llm set` 會擋不存在的路徑，所以先做一條臨時連結、設好之後再刪掉。接著寄一封信給它：

- 信停在 `new`；`agent status` 是 `waiting: m1 (their round stopped: llm failed: …/lib/agent-1207/eca-llm: no such file or folder; …)`；`agent hook ls` 印 `new_mail 1`；`eca peek status` 照樣是 `a2a: on, wait 30 s`；假 claude 一次也沒被叫到。
- 改成 `agent llm set <home>/lib/agent/eca/eca-llm claude …`，再 `agent ctl retry`：假 claude 被叫到了（`-p --input-format stream-json …`），停住的原因也換成 `eca-llm: claude exited 1`。

收掉之後 pgrep 前後一樣。

## 修（交了）

`proto9/lib/agent/eca/agentecapeek.py`：llm 那行現在叫不起來時（`llm_run_argv` 給了理由，或第一個字 `L.runnable` 不成立），a2a 那行改印 `a2a: off (the llm line cannot be called now: <why>)`。規範 `agent/eca/impl/main.md` 本來就寫著 `a2a: off (<why>)`，所以規範不用改。eca-usage 看到這行會當成 off。

新測試 `proto9/test/eca/peek-llm.sh`（`run` 裡叫 `eca-peek-llm`）：舊路徑時印 off；say 之後 `waiting: … llm failed`；假 claude 沒被叫到；路徑修好後印 `on, wait 30 s`。用有修正的 home 跑是 5 過；用沒修正的 home 跑，`missing-off` 不過。全套 392 過、0 不過。

這個修只讓問題看得見，不會自己把信送進去。

## 窗口現在要做的（活樹，由窗口或他做，這條線沒做）

1. 先決定那 18 則停住的話要怎麼處理：`aos req <main> agent ctl cancel` 是丟掉，信本身還在信箱、仍是 `new`，窗口自己 `mail ls` 就看得到；`agent ctl retry` 會把 18 則一次塞進畫面，其中很多是舊的、重複的。建議丟掉。
2. `aos req <main> agent llm set /home/lorkhan/aos/home/lib/agent/eca/eca-llm claude --dangerously-skip-permissions`。這是裝好的 `src/eca-claude/agent/llm` 指到的同一支。
3. 驗：寄一封小信給 main，看畫面有沒有出現 `Message from @…`，`agent status` 也不該再有 `waiting:`。
4. 以後：拿掉舊名或搬路徑時，兩台機器的活樹都要掃 `save.json` 的 `llm`。77ae12978 只掃了公司那台。
