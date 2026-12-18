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
- `llmklimit.py`：上限表 `X/llm/limits.json`（`Limits`：判一顆、`snapshot`（一次挑用的同一份表）、`ls`、`set`、`llm queue` 第一行的上限與表讀得好不好）；不認得 kernel，只拿夾、「正在送幾顆」的回呼、開始時間與名單上的名字。
- `llmkhost.py`：`Host`，那一塊對帶它的程式要的幾樣：根基、帶它的停了沒、log、`say`／`mail`。
- `llmkdom.py`：`DomMixin`，`llm` 後面的字怎麼分派（`dom`、`dom1`），加一個字就是 `dom1` 一個分支加 `llmkbase.HELP` 一列；`LEVELS` 是 help 往下走的那幾級（`limit`、`hook`），宣告也照它。
- `llmkbase.py`：幾個部分共用的：旗標、上限與逾時、用法與 help 的字、`Bad`（退 2 的錯）、`num`（有限的數：`limits.json`、`notify.json`、`window.json` 共用；NaN、inf、大到變不成 float 的整數都不算）與 `to_num`（字變成這種數）、按鈕的參數怎麼讀（`button_args`：`--from` 放哪都行，`-1` 這種是字不是旗標）。
- `llmknmix.py`：`NoteMixin`，把通知接上那一塊：第一次用到時做一個 `Notifier`，填 `llmkline` 留的那幾個點、prochook 的 `hook_outcome`／`hook_removed`，答 `llm quiet`，給通知看佇列的 `queue_snapshot` 也在這。一顆呼叫怎麼結束對到通知的分類（ok、unreachable、timeout、failed 加 too fast／`HTTP <碼>`／other、cut）在 `outcome()`；分類是 `llmksend` 放在佇列那顆上的 `outcome`／`cls`，不留上游的字。
- `llmknote.py`：`Notifier`，通知的總成：收事件、每秒一次 `tick`（讀設定、看佇列、輪到時說或寄）、`llm quiet`、`llm queue` 多的字。
- `llmkwatch.py`：`Watcher`，純判斷，時間從外面給：每種狀況壞了沒、好了沒（有落差）、併成一則、寄窗口的信什麼時候到。
- `llmkwords.py`：通知與信的字（第一行 `[llm line]`、按鈕的用法），與 `who`／`clean`／`one_line`／`at`（按鈕也借）。
- `llmknconf.py`：`X/llm/notify.json`、`X/llm/window.json` 的預設、檢查與重讀（改了才讀，每改一次記一行）。
- `llmkquiet.py`：`llm quiet` 的開關（只在記憶體，重起就沒了）與 `parse_duration`（`llm hold` 也用）。
- `llmktell.py`：`Sender`，經 `Host.say` 對 X 的 agent 說、經 `Host.mail` 寄窗口；寄不出去的留在 `X/llm/outbox.json`（最多 50 封、每 60 秒再試，重起接著試）。`Host.has_agent` 是假的只寫 log。
- `llmkconf.py`：名單（先 `X/llm/conf.json`、再 `S/llm/conf.json`）、`llm models`、`llm presets`、`llm call` 的參數怎麼讀；preset 的 `"model"` 可寫一串。
- `llmkpick.py`：`PickMixin`，一通去哪個模型、准不准進來：`fits`（能去的）、`choose`（照順序第一個上限表不擋的，一次挑只讀一次表；進來時與排頭各挑一次）、`admit`（`door_hooks`：進來時的 hook 也在另一條線上問，停下、掛掉不等它；每次醒來先看停下與掛掉再看 hook 回的；掛掉就結束那支 hook；沒有可擋的 hook 不開線）、`warn_new`（warn 每通每模型每列記一次）、`hook_again`（排頭換到 hook 沒看過的模型時另開一條線再問 `before_call`，問的時候讓出隊頭）、`answer_text`（回覆加 `"model"`，不解開重寫）。
- `llmksend.py`：把一次呼叫交給模型：另一支 llm（它的 2、3、5 照傳回），或自己經 `lib/llm/oaicli.py` 問 OpenAI 格式的網址；帳本與 `llm tokens`；回來的字遮金鑰（`mask`，在 `lib/llm/oaimask.py`：原字照換，是 JSON 的話也看解開跳脫後的每個字串，有中才重寫）。

## 接縫

之後的人從哪裡接（准不准進來、排隊、排頭重挑、定時、log、對人說、給通知的點、環境、金鑰）：見 [seams.md](seams.md)。
