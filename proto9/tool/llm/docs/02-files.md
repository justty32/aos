`X/llm/` 底下的檔、兩本帳、為什麼不為省錢停它，以及提示草稿在哪。

← [README](../README.md)

## X/llm/ 底下的檔

| 檔 | 是什麼 | 誰寫 |
|---|---|---|
| `conf.json` | 模型名單；通常是連結，指到節點自己 repo 裡的檔；名單裡的相對路徑從真的那個檔的夾算 | 節點；`llm-setup` 建連結 |
| `hooks.json`、`ledger/`、`status`、`models`、`presets` | 照舊 | L（llm 那一面的程式） |
| `limits.json` | 上限表 | 節點；`llm limit set` 改一列的 `max` |
| `hold.json` | 停線狀態（誰、從何時、到何時或沒寫、理由）；跨重起留著；沒有這個檔＝沒停 | L |
| `notify.json` | 員工能改的門檻（積壓幾顆、排頭等幾秒…）；缺的鍵用預設 | 節點 |
| `window.json` | `{"window": "<根>", "hold_first": 600, "hold_every": 21600, "bad_first": 1800, "bad_every": 7200}`；缺檔或缺鍵用這些；沒有 `"window"` 就什麼都不寄 | `llm-setup --window`、窗口 |
| `outbox.json` | 還沒寄出去的給窗口的信（最多 50 封，每 60 秒重試，空了就刪） | L |

`llm quiet`（免打擾）只在記憶體，重起就結束。

## 帳有兩本

| 哪一本 | 記什麼 |
|---|---|
| `X/llm/ledger/`、`X llm tokens` | 別人經過這條線問了多少 |
| `X/eca/usage.jsonl` | X 自己的模型花了多少（它的薪水，不經過這條線） |

問「這個物件花了多少」是第二本。兩本不加在一起。

## 不為省錢停它（07 第 2 題，12-18 裁的）

帶著 llm 的物件，不為了省錢、也不因為員工閒著去停它或 `sleep` 它：它一停，所有靠它想事情的 fsm 都停在那一輪。要停之前先看 `aos req X llm queue`。以後做 eca-sleep、列「閒著的 agent」清單時跳過它。這一條只是規矩，程式不擋（規範 `as-llm` 的「Not stopped to save」）。

另外兩條：X 自己的模型（`X agent llm`）不可以指到 X 自己；刪 X（`kernel rm --kill`）會把帳、停線狀態、上限表一起刪掉，這支程式能把殼重建，帳救不回。

## 提示草稿

[prompt.md](../prompt.md)（英文，正本）與 [prompt.zh.md](../prompt.zh.md)（中文對照）：身分那一句、19 的七句、每個按鈕一行、兩本帳、「自己的模型不指到自己」。由窗口定稿，放進 X 自己的 repo；這邊的線不寫那個 repo。
