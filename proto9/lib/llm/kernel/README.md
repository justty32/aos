llm kernel：管一份模型名單，排隊、記帳、把一次呼叫交給真的模型；可以自己是一隻 proc，也可以讓別的程式（agent）帶在自己這一級。

# lib/llm/kernel

← [lib](../../README.md)｜規範：[spec/llm/kernel](../../../spec/llm/kernel/readme.md)（帶在物件身上見 [as-llm](../../../spec/llm/kernel/as-llm.md)，通知見 [impl/notify](../../../spec/llm/kernel/impl/notify.md)）

## 入口

- `llm-kernel`：原始碼夾 S 的 `.exec`（出廠的 `src/llm` 連到它），由 `kernel exec` 不帶參數、`AOS_PROC_SELF=L` 起。它就是「一隻 proc＋一塊 `LLMPart`」：proc 那半（`L/.sock`、`state`、`ctl stop`、訊號、`L/state`）是 `proclib.Proc`，`llm …` 全交給那一塊。它跟任何物件一樣有自己的清單（`proclib` 的 `own_list`）：`L/llm/.sock` 開好之後在 `L/meta.json` 登記 `llm`，`L ext ls|add|rm|help` 在 `L/.sock` 與 `L/ext/.sock` 答；帶在 agent 身上時由 agent 的清單登記，那一塊不碰 `X/meta.json`。起來後在 `L/.decl/` 宣告它收的字（`x.json`、`llm.json`，`proclib` 的 `declare`）；帶在 agent 身上時由 agent 寫 `X/.decl/llm.json`。裝好在 `bin/aos-llm-kernel`。
- 帶在 agent 身上的那一份在 `lib/agent/agentextllm.py`（`X ext add llm`、原始碼夾最上層列了 `llm`）。

## 模組

- `llmkpart.py`：`LLMPart`，llm 那一塊本身。不碰本體的 `.sock`、`X/state`、訊號與行程；自己開 `X/llm/.sock`、寫 `X/llm/status`，答 `llm` 後面的字。開（讀名單、上限表、停線狀態）、起、停、收，與一顆 `llm call` 從頭到尾（`call`）都在這。
- `llmkline.py`：`LineMixin`，佇列與按鈕：輪到誰（`wait_turn`、`my_turn`：停著不送、先到先送除非被挪過、同時送的少於上限、排頭再對一次上限表、模型再挑一次）、`llm queue` 的字、`drop`、`move_to`、`llm limit ls|set`；hook 的環境（`hook_env`）；留給通知的那幾個點（見下）。
- `llmkhold.py`：`HoldMixin`，`llm hold`、`llm go`：停線狀態放 `X/llm/hold.json`（經暫存檔寫，重起還在；佇列不留），有時間的到點自己放開（`tick` 裡），起來時讀回、關機期間到點的起來就放開。
- `llmklimit.py`：上限表 `X/llm/limits.json`（`Limits`：判一顆、`ls`、`set`、`llm queue` 第一行的上限與表讀得好不好）；不認得 kernel，只拿夾、「正在送幾顆」的回呼、開始時間與名單上的名字。
- `llmkhost.py`：`Host`，那一塊對帶它的程式要的幾樣：根基、帶它的停了沒、log、`say`／`mail`。
- `llmkdom.py`：`DomMixin`，`llm` 後面的字怎麼分派（`dom`、`dom1`），加一個字就是 `dom1` 一個分支加 `llmkbase.HELP` 一列；`LEVELS` 是 help 往下走的那幾級（`limit`、`hook`），宣告也照它。
- `llmkbase.py`：幾個部分共用的：旗標、上限與逾時、用法與 help 的字、`Bad`（退 2 的錯）、`num`（有限的數：`limits.json`、`notify.json`、`window.json` 共用；NaN、inf、大到變不成 float 的整數都不算）、按鈕的參數怎麼讀（`button_args`：`--from` 放哪都行，`-1` 這種是字不是旗標）。
- `llmknmix.py`：`NoteMixin`，把通知接上那一塊：第一次用到時做一個 `Notifier`，填 `llmkline` 留的那幾個點、prochook 的 `hook_outcome`／`hook_removed`，答 `llm quiet`。一顆呼叫怎麼結束對到通知的分類（ok、unreachable、timeout、failed 加 too fast／`HTTP <碼>`／other、cut）在 `outcome()`；分類是 `llmksend` 放在佇列那顆上的 `outcome`／`cls`，不留上游的字。
- `llmknote.py`：`Notifier`，通知的總成：收事件、每秒一次 `tick`（讀設定、看佇列、輪到時說或寄）、`llm quiet`、`llm queue` 多的字。
- `llmkwatch.py`：`Watcher`，純判斷，時間從外面給：每種狀況壞了沒、好了沒（有落差）、併成一則、寄窗口的信什麼時候到。
- `llmkwords.py`：通知與信的字（第一行 `[llm line]`、按鈕的用法），與 `who`／`clean`／`one_line`／`at`（按鈕也借）。
- `llmknconf.py`：`X/llm/notify.json`、`X/llm/window.json` 的預設、檢查與重讀（改了才讀，每改一次記一行）。
- `llmkquiet.py`：`llm quiet` 的開關（只在記憶體，重起就沒了）與 `parse_duration`（`llm hold` 也用）。
- `llmktell.py`：`Sender`，經 `Host.say` 對 X 的 agent 說、經 `Host.mail` 寄窗口；寄不出去的留在 `X/llm/outbox.json`（最多 50 封、每 60 秒再試，重起接著試）。`Host.has_agent` 是假的只寫 log。
- `llmkconf.py`：名單（先 `X/llm/conf.json`、再 `S/llm/conf.json`）、`llm models`、`llm presets`、`llm call` 的參數怎麼讀；preset 的 `"model"` 可寫一串。
- `llmkpick.py`：`PickMixin`，一通去哪個模型、准不准進來：`fits`（能去的）、`choose`（照順序第一個上限表不擋的；進來時與排頭各挑一次）、`admit`、`answer_text`（回覆加 `"model"`，不解開重寫）。
- `llmksend.py`：把一次呼叫交給模型：另一支 llm（它的 2、3、5 照傳回），或自己經 `lib/llm/oaicli.py` 問 OpenAI 格式的網址；帳本與 `llm tokens`。

## 接縫（之後的人從這裡接）

- **准不准進來**：`PickMixin.admit(row, models, merged, raw, req, why)`，`call` 認得參數之後叫一次。順序是「停了沒（1）→ 上限表（挑模型；全擋 5、表壞 1）→ 挑到的不收這通（`Bad`，2，不記帳）→ `before_call` hook（5；掛的時候帶 `--content` 的多拿 `req`）」；回 `None` 就是給號碼、放進排隊，回 `(返回碼, 一句話)` 就是當場答掉並記一行帳。停線不改這一段。
- **排隊**：`self.q` 裡一顆一個 dict（`n` 號碼、`state` waiting／running／done、`size` stdin 位元組、`msgs` 歷史幾則、`models` 排頭可改挑的、`why`、`end`…，見 `llmkline` 檔頭）。`done` 是答案已經在手上，`drop` 這時就來不及。改順序、暫停都改 `my_turn` 與 `self.q`，改完 `self.cv.notify_all()`。
- **先到先送**：排頭在等上限表 `"who": "each"` 那一列時，後面的人也一起等（不跳過它），先到先送照舊。
- **定時**：`LLMPart.tick()` 每 0.2 秒被 `tick_loop` 叫一次（現在只看停線到點沒），那條執行緒還順便看帶它的停了沒。通知另有一條，每秒一次（`Notifier.start`）：`on_start` 起，`on_stop` 收（在帶它的收尾之前，最後一次把該說的說掉或留進 `outbox.json`；那條執行緒上一次 tick 已經拿走的，`stop()` 等它說完、寄完或留進 `outbox.json` 才收，卡在 `busy()` 的不等）。
- **log**：`LLMPart.log(msg)` 交給 `Host.log`，一行開頭是 `llm:`；自己一隻 proc 與帶著的都一樣。每按一下按鈕一行，寫誰按的（`llmkwords.who`：X 的根或底下的路徑是「X itself」）。
- **對人說**：`Host.say(text)`、`Host.mail(to, status, title, text)`、`Host.busy()`；`Host.has_agent` 說帶它的有沒有 agent。自己一隻的 `Host` 沒有 agent，通知只進 log；`AgentHost`（`lib/agent/agentextllm.py`）用 X 的名義排一句 `say`（`--from <X>/llm`，不插進正在跑的那一輪）、從 X 的信箱寄、agent 不閒或 eca 畫面裡在跑一輪就算忙。每一則通知是不是新對話，看 X 自己的 llm 那行（例如 `aos-eca-llm claude --fresh`），不是這裡管。
- **給通知的點**（`llmkline.LineMixin` 上的空方法，由 `llmknmix.NoteMixin` 填，各在一個地方、鎖外、經 `hook_tell` 叫）：`on_start()`（`up` 最後；`self.hold`、`self.skipped` 已備好）、`on_stop()`（`close` 一開頭）、`on_call_end(e, rc, how, text)`（排進來的每一顆結束時，`how` 是 answered／hup／stopping／kill／drop／refused／broken）、`on_queue_change()`（進來、開始送、離開、被挪）、`on_hold(h, replaced)`、`on_release(h, by, how)`（go／expired，起來時到點的也是 expired）、`on_content_hook(event, name, record)`、`on_limits(ok)`（進場時與排頭每讀一次上限表就說一次：判的時候、被佇列滿擋在判之前也算（那個滿是從表讀的上限），出 cv 後依判的先後，`tell_table` 擋掉比已說過的還舊的）、`on_ledger(ok)`、`queue_words()`（`llm queue` 第一行停線前面多的字）、`hook_outcome(...)`（prochook 的）；`queue_snapshot()` 給通知看佇列。
- **給模型與 hook 的環境**：`LLMPart.base_env()` 拿掉本體的 `AOS_PROC_SELF`、`AOS_KERNEL`、`AOS_OBJ`、`AOS_OP`；hook 的環境是 `hook_env()`（`prochook` 預設是自己的環境，那一塊覆寫成 `base_env()`），帶著的與自己一隻的 hook 看到的一樣。
- **金鑰**：名單的 `key_env` 從環境拿走後留在 `llmkconf.ENV_KEYS`，第二次 `ext add llm` 照樣找得到。
