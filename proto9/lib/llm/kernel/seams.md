llm kernel 程式的接縫：之後的人要改准入、排隊、定時、log、通知、環境與金鑰，從這裡找該動哪裡。

# lib/llm/kernel：接縫

← [lib/llm/kernel](README.md)

- **准不准進來**：`call` 先看串裡有沒有一個收這通的旗標與圖片（`fits`；一個都沒有就是 `Bad`，2，不記帳、不讀上限表），再叫一次 `PickMixin.admit(row, models, merged, raw, req, why, out)`。順序是「停了沒（1）→ 上限表（挑模型；全擋 5、表壞 1）→ 挑到的不收這通（`Bad`，2，不記帳）→ `before_call` hook（5；掛的時候帶 `--content` 的多拿 `req`；`door_hooks` 在另一條線上問，等的時候停下回 1、呼叫的人掛掉記 null，hook 之後回的不算；每次醒來先看停下與掛掉、再看 hook 回的，掛掉就結束那支 hook；沒有可擋的 hook 就不開線）」；回 `None` 就是給號碼、放進排隊，回 `(返回碼, 一句話)` 就是當場答掉並記一行帳（返回碼 None：人走了，不回）。停線不改這一段。
- **排頭重挑**：`my_turn` 用 `choose` 重挑（一次挑用同一份上限表、同一個時間，`Limits.snapshot`），新碰到的 warn 記一行（`warn_new`，同一通同一模型同一列只記一次）；挑到 hook 沒看過的模型，`wait_turn` 另開一條線叫 `hook_again` 再問一次 `before_call`，這通呼叫同時讓出隊頭（`hooking`：後面的可以先判、先送；停下、掛掉、drop 立刻結束它，hook 之後回的不算；停下與掛掉在 cv 裡當場記進 `why`，之後的 drop 被拒）：放行記進 `hooked`，擋下就把那個模型從 `models` 拿掉，再在原位重判。進來時挑的模型一直留著，串不會挑空。
- **排隊**：`self.q` 裡一顆一個 dict（`n` 號碼、`state` waiting／running／done、`size` stdin 位元組、`msgs` 歷史幾則、`models` 排頭可改挑的、`hooked` hook 放行過的、`warned` 記過的 warn、`why`、`end`…，見 `llmkline` 檔頭）。`done` 是答案已經在手上，`drop` 這時就來不及。改順序、暫停都改 `my_turn` 與 `self.q`，改完 `self.cv.notify_all()`。
- **先到先送**：排頭在等上限表 `"who": "each"` 那一列時，後面的人也一起等（不跳過它），先到先送照舊。
- **定時**：`LLMPart.tick()` 每 0.2 秒被 `tick_loop` 叫一次（現在只看停線到點沒），那條執行緒還順便看帶它的停了沒。通知另有一條，每秒一次（`Notifier.start`）：`on_start` 起，`on_stop` 收（在帶它的收尾之前，最後一次把該說的說掉或留進 `outbox.json`；那條執行緒上一次 tick 已經拿走的，`stop()` 等它說完、寄完或留進 `outbox.json` 才收，卡在 `busy()` 的不等）。
- **log**：`LLMPart.log(msg)` 交給 `Host.log`，一行開頭是 `llm:`；自己一隻 proc 與帶著的都一樣。每按一下按鈕一行，寫誰按的（`llmkwords.who`：X 的根或底下的路徑是「X itself」）。
- **對人說**：`Host.say(text)`、`Host.mail(to, title, text)`、`Host.busy()`；`Host.has_agent` 說帶它的有沒有 agent。自己一隻的 `Host` 沒有 agent，通知只進 log；`AgentHost`（`lib/agent/agentextllm.py`）用 X 的名義排一句 `say`（`--from <X>/llm`，不插進正在跑的那一輪）、從 X 的信箱寄、agent 不閒或 eca 畫面裡在跑一輪就算忙。每一則通知是不是新對話，看 X 自己的 llm 那行（例如 `aos-eca-llm claude --fresh`），不是這裡管。
- **給通知的點**（`llmkline.LineMixin` 上的空方法，由 `llmknmix.NoteMixin` 填，各在一個地方、鎖外、經 `hook_tell` 叫）：`on_start()`（`up` 最後；`self.hold`、`self.skipped` 已備好）、`on_stop()`（`close` 一開頭）、`on_call_end(e, rc, how, text)`（排進來的每一顆結束時，`how` 是 answered／hup／stopping／kill／drop／refused／broken）、`on_queue_change()`（進來、開始送、離開、被挪、讓到一邊問 hook 與問完回來）、`on_hold(h, replaced)`、`on_release(h, by, how)`（go／expired，起來時到點的也是 expired）、`on_content_hook(event, name, record)`、`on_limits(ok)`（進場時與排頭每讀一次上限表就說一次：判的時候、被佇列滿擋在判之前也算（那個滿是從表讀的上限），出 cv 後依判的先後，`tell_table` 擋掉比已說過的還舊的）、`on_ledger(ok)`、`queue_words()`（`llm queue` 第一行停線前面多的字）、`hook_outcome(...)`（prochook 的）；`queue_snapshot()` 給通知看佇列。
- **給模型與 hook 的環境**：`LLMPart.base_env()` 拿掉本體的 `AOS_PROC_SELF`、`AOS_KERNEL`、`AOS_OBJ`、`AOS_OP`；hook 的環境是 `hook_env()`（`prochook` 預設是自己的環境，那一塊覆寫成 `base_env()`），帶著的與自己一隻的 hook 看到的一樣。
- **金鑰**：名單的 `key_env` 從環境拿走後留在 `llmkconf.ENV_KEYS`，第二次 `ext add llm` 照樣找得到。
- **名單換掉**：一通呼叫在 `call` 裡一次 `cv` 內拿走它那幾個模型的紀錄與金鑰（`recs`，只在區域變數），之後 `fits`、`send` 只看它；`llm reload`（`llmkreload`）整份換掉 `self.models`／`presets`／`keys`、不改舊的。排進佇列的東西只留名字。
