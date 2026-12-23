CSV 小試驗：把「叫 agent 做事」包成一個普通 Python 函數，用最便宜的模型（luna）跑四份小 CSV，看得到成功率、錯在哪幾列、花多少，改一處再跑就有前後對照；已經能自己跑。

# csv-trial-1223

← [12-23](../README.md)｜方向：[direction-1223](../direction-1223/README.md)｜卡在 aos 哪裡：[notes.md](notes.md)（英文）

## 跑它

```
~/repo/aos/thinking/2026-12/23/csv-trial-1223/csv-trial
```

不用先準備。它自己起一套暫存的 aos、跑完收掉，不碰活樹。約 1 分鐘，**約 48 次模型呼叫**（4 份 × 3 次 × 每次約 4 次），約 17 萬 token。真模型只有 luna 和 haiku 可選，貴的沒放進名單。想先看它會動、不花模型：後面加 `--fake`（答案是寫死的，故意錯三份）。

## 你會看到

下面是 12-23 用 luna 真跑的（`--runs 2`，每份跑兩次）：

```
case          pass     tokens in/out  sec/run   calls  per run: median
duplicate      2/2         13854/372     12.3       4
quoted         2/2         13736/209      8.8       4
refund         0/2         14441/524     14.6       4
unseen         2/2         14253/485     13.9       4
total: pass 6/8, success 75% (95% range 41-93%)
       tokens in/out 112568/3182, model calls 32, wall 37.9s
failing rows
  refund: 2 of 2 runs failed
    x2 cy@x.com: total want 106.20 got 100.95
    x2 missing row flo@x.com
    x1 eve@x.com: orders want 1 got 2
```

- 成功率印成範圍，因為只跑幾次，一個數字會騙人。
- 不知道的花費印 `-`，只知道一部分印 `>=`，不會印成 0。
- `unseen` 這份只算過不過，不告訴你錯在哪，免得照著它調。

## 改一處再跑

只改一個檔：[worker.toml](worker.toml)。裡面四樣，一次改一樣：

| 欄 | 是什麼 | 例 |
|---|---|---|
| `task` | 跟它怎麼說 | 加一句「退款要從 total 扣掉」（英文中文都可以） |
| `tools` | 多給它什麼工具 | `["$AOS_HOME/tool/base/shell"]` |
| `model` | 用哪個模型 | `luna`、`haiku` |
| `source` | 用哪份 agent 原始碼 | 別的資料夾 |

再打同一行指令，表後面多一段前後對照。這是真跑的，只在 `task` 加了三句規則：

```
case                   pass            tokens in+out           sec/run
refund           0/2 -> 1/2           14965 -> 15069      14.6 -> 13.9
total            6/8 -> 7/8         115750 -> 116491
kept: the new version passes more (seen passes 4 -> 5, unseen passes 2 -> 2)
the ranges overlap: this may be luck; more --runs tells more
```

（中間幾列略。）最後一行是提醒：差一次可能只是運氣，要更確定就加 `--runs 10`，這時呼叫數也要跟著開大，例如 `--max-total-calls 300`；跑的次數或上限改了，前後就不比，要先把舊的 `kept` 夾移走。

- 留不留怎麼判：看得到的三份過得比較多、`unseen` 沒變差，就留新的；過的一樣多但 token 少一成以上，也留新的；其他都留舊的。
- 留舊的時你的 `worker.toml` 不會被動。要換回留下的那版：`csv-trial restore`。再看一次上次的表：`csv-trial show`。

## 上限

每次叫 agent 最多 120 秒、12 次模型呼叫；整輪送滿 100 次就不再開新的。都能用選項改（`csv-trial --help`）。碰到上限，表上會寫是哪一種。整輪的上限可能多出正在跑的那幾次。token 只量不擋，因為預算怎麼管還等你裁。

## 在自己的程式裡用

```python
from tree import Tree
from agentcall import call_agent

with Tree() as tree:
    r = call_agent(tree=tree, source="$AOS_HOME/src/fsm-text", model="luna",
                   task="Write a haiku into out.txt", folder="/絕對路徑/某個空夾")
print(r["outcome"], r["model_calls"], r["tokens_in"], r["tokens_out"], r["seconds"])
```

每叫一次得到一筆紀錄：怎麼結束、答了什麼、幾次呼叫、多少 token、幾秒、檢查過不過。`csv-trial` 把它們一行一筆寫進 `calls.jsonl`。agent 被關在那個夾裡，看不到標準答案。

## 檔案

| 檔 | 是什麼 |
|---|---|
| `worker.toml` | 你改的那一個 |
| `cases/` | 四份題目、標準答案與規則（[說明](cases/README.md)） |
| `agentcall.py`、`tree.py` | 叫 agent 的函數；暫存樹 |
| `csv-trial`、`trial.py`、`table.py`、`check_rows.py` | 跑、印表、比對 |
| `plumbing_check.py`、`llm.conf.json` | 不用模型的自我檢查；模型名單 |

結果放 `~/aos/scratch/csv-trial-1223/results/`（`--results` 可改），留下的版本在其中的 `kept/`。

## 這次試出來的

- luna 只聽一句隨口的要求，重複客戶、引號逗號都做對，錯在退款多的那份：重複的退款行扣了兩次、只有退款的客戶漏掉。
- 加三句規則、或給它 shell，各試一次，都是 6/8 變 7/8。次數太少，還不能說哪個真的有用。
- 做的時候一共用了 145 次 luna 呼叫。
