llm kernel：管一份模型名單，排隊、記帳、把一次呼叫交給真的模型；可以自己是一隻 proc，也可以讓別的程式（agent）帶在自己這一級。

# lib/llm/kernel

← [lib](../../README.md)｜規範：[spec/llm/kernel](../../../spec/llm/kernel/readme.md)（帶在物件身上見 [as-llm](../../../spec/llm/kernel/as-llm.md)，通知見 [impl/notify](../../../spec/llm/kernel/impl/notify.md)）

## 入口

- `llm-kernel`：原始碼夾 S 的 `.exec`（出廠的 `src/llm` 連到它），由 `kernel exec` 不帶參數、`AOS_PROC_SELF=L` 起。它就是「一隻 proc＋一塊 `LLMPart`」：proc 那半（`L/.sock`、`state`、`ctl stop`、訊號、`L/state`）是 `proclib.Proc`，`llm …` 全交給那一塊。它跟任何物件一樣有自己的清單（`proclib` 的 `own_list`）：`L/llm/.sock` 開好之後在 `L/meta.json` 登記 `llm`，`L ext ls|add|rm|help` 在 `L/.sock` 與 `L/ext/.sock` 答；帶在 agent 身上時由 agent 的清單登記，那一塊不碰 `X/meta.json`。裝好在 `bin/aos-llm-kernel`。
- 帶在 agent 身上的那一份在 `lib/agent/agentextllm.py`（`X ext add llm`、原始碼夾最上層列了 `llm`）。

## 模組

每列只留第一句，完整說明在 [docs/modules.md](docs/modules.md)。

- `llmkpart.py`：`LLMPart`，llm 那一塊本身。
- `llmkbody.py`：讀 stdin；大小、時間、總量。
- `llmkdoor.py`：`DoorMixin`，box 的入口 `X/llm/door/`。
- `llmkline.py`：`LineMixin`，佇列與按鈕：輪到誰、`llm queue` 的字、`drop`、`move_to`、`llm limit ls|set`。
- `llmkhold.py`：`HoldMixin`，`llm hold`、`llm go`：停線狀態放 `X/llm/hold.json`，重起還在。
- `llmklimit.py`：上限表 `X/llm/limits.json`（`Limits`：判一顆；表的讀、`snapshot`、`ls`、`set` 在 `aos_limit.LimitTable`）。
- `llmkused.py`：`UsedMixin`，上限的「用了多少」（calls、in、out、sec）從帳本 `ledger/` 加起來。
- `llmkhost.py`：`Host`，那一塊對帶它的程式要的幾樣：根基、帶它的停了沒、log、`say`／`mail`。
- `llmkdom.py`：`DomMixin`，`llm` 後面的字怎麼分派（`dom`、`dom1`）。
- `llmkbase.py`：幾個部分共用的：旗標、上限與逾時、用法與 help 的字、`Bad`、`num`、`to_num`、`button_args`、`caller`（呼叫者的名字：`--from`，否則 stdin 的 `"agent"`，否則 `-`）。
- `llmknmix.py`：`NoteMixin`，把通知接上那一塊：第一次用到時做一個 `Notifier`、`queue_snapshot`。
- `llmknote.py`：`Notifier`，通知的總成：收事件、每秒一次 `tick`、`llm quiet`。
- `llmkwatch.py`：`Watcher`，純判斷，時間從外面給：每種狀況壞了沒、好了沒、併成一則。
- `llmkwords.py`：通知與信的字，與 `who`／`clean`／`one_line`／`at`。
- `llmknconf.py`：`X/llm/notify.json`、`X/llm/window.json` 的預設、檢查與重讀。
- `llmkquiet.py`：`llm quiet` 的開關（只在記憶體，重起就沒了）與 `parse_duration`（`llm hold` 也用）。
- `llmktell.py`：`Sender`，經 `Host.say` 對 X 的 agent 說、經 `Host.mail` 寄窗口。
- `llmkconf.py`：名單（先 `X/llm/conf.json`、再 `S/llm/conf.json`）、`llm models`、`llm presets`、`llm call` 的參數怎麼讀。
- `llmkreload.py`：`llm reload`，名單再讀一次。
- `llmkpick.py`：`PickMixin`，一通去哪個模型、准不准進來：`fits`、`choose`、`admit`、`warn_new`、`hook_again`、`answer_text`。
- `llmkledger.py`：`LedgerMixin`，帳本（`D/ledger/<UTC 日期>`）與 `llm tokens`（把一天加起來）。
- `llmkstat.py`：`llm readings` 的投影：帳列換成 `llm.tokens/v1` 的快照（一對呼叫者與模型一行）、`L/llm/ledger.epoch` 的 epoch 記號（`epoch`、`renew`）。
- `llmksend.py`：把一次呼叫交給模型：另一支 llm（它的 2、3、5 照傳回），或自己經 `lib/llm/oaicli.py` 問 OpenAI 格式的網址。

## 接縫

之後的人從哪裡接（准不准進來、排隊、排頭重挑、定時、log、對人說、給通知的點、環境、金鑰）：見 [seams.md](seams.md)。
