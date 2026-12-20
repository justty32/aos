點子 #5（agent 畫架構與狀態圖）甲案的兩步，12-20 做完：不叫模型的 `wf/tools/tree-draw` 把一棵 aos 樹畫成 ASCII（`--html FILE` 另寫一頁自含的 HTML/SVG），以及給 agent 的畫圖規則頁 `pictures.md`。

← [2026-12-20](../README.md)

線 tree-draw-1220，12-20。依據：他 12-20 說「剩下都按推薦」，即 [ideas-plan-1220](../ideas-plan-1220/review.md) 第 4 題甲案；做法照 [fable.md §2](../ideas-plan-1220/fable.md) 第 1、2 步。活樹只發讀的請求看了一次，沒寫、沒下令。

## (1) wf/tools/tree-draw

- 用法：`tree-draw [--html FILE] ROOT`，要有 `AOS_HOME`。照 `tree-check` 的路子：清過的環境（HOME、PATH、AOS_HOME）、每個請求 10 秒、全部 60 秒；只發 `ext ls`、`kernel ls -l`、`agent status`、`agent timer ls -j`。停著的不問，從 `meta.json` 讀 ext；不收 `ext ls` 的也退回讀 `meta.json`。
- 每隻一行：名字（`|-- `、`` `-- `` 的純 ASCII 樹）、種類（ext）、running/stopped、agent 狀態、原始碼夾名、鐘數（幾個叫不起來或上次非 0）。最後一行總數，再列警告（停著、狀態不是 idle/busy、鐘 `last` 非 0 或 `cannot_call`、問不到的）。
- `--html FILE`：一頁 HTML，內嵌 SVG 縮排節點圖，停著的灰、有警告的紅框，附圖例、警告清單、摺起來的 ASCII；不連外。
- 檔：`wf/tools/tree-draw`（收資料與 ASCII）、`wf/tools/tree_draw_html.py`（HTML 頁，照 `codemap` + `codemap_render.py` 的拆法）、`wf/tools/test_tree_draw.py`（unittest，四條，不需 aos 在跑）。

### 驗

- `python3 wf/tools/test_tree_draw.py`：4 過。
- scratch 樹（`scratch up --line tree-draw-1220`）：起一隻 human、一隻起了再 `kernel kill`，掛兩個每 2 秒的鐘（`/bin/false` 與不存在的目標）：

```text
r          kernel  running  -     -      timers 0
|-- a2     agent   stopped  -     human  timers 0
`-- human  agent   running  idle  human  timers 2, 2 failing
kernels 1, procs 2 (running 1, stopped 1), agents 2
warnings: 3
- r/a2: state stopped (not asked)
- r/human: timer bad last exit 1
- r/human: timer ghost cannot call its target /nonexistent/x
```

（這是改警告路徑前的輸出；現在路徑從根以下算，寫成 `a2`、`human`，根本身寫 `/`。）`scratch down --rm` 正常。

- 活樹唯讀跑一次：14 隻全 running，11 隻 agent；唯一的警告是 `user/tg` 不收 `ext ls`、也沒有 `meta.json` 的 ext，種類顯示 `-`。

## (2) proto9/install/handbook/pictures.md

英文頁：選哪種圖、80 欄寬、一張圖只用一套字（ASCII 或 Unicode 框線）、框內不放中日韓字（佔兩欄會推歪右框，放圖下的圖例）、框寬一致、巢狀最多兩層、匯流不交叉、樹的寫法、送出前怎麼量、何時改用手寫 SVG、自含 HTML 的骨架。`readme.md` 的 things 清單補一行。

### 驗

照 §2 的驗法，haiku、sonnet、opus 各讀這頁畫同一個小系統（含一個中文名字的 agent）：三張都 ASCII、最寬 68／78／72 欄、無 tab、每個框的右邊界對齊、中文名都只在圖下的圖例。對齊用一支小腳本量（框線被連線穿過的交點它會誤報，三張各剩 0、1、1 處誤報，逐一看過都是連線交點）。畫的內容對不對（haiku 把 llm-proxy 畫到 run 外面）不在這頁管的範圍。

## 留著的

- 進度條目 `status-pictures` 還沒有（另一條線在建）；建好後這兩步可記為做完，剩第 3 步（生圖）。
- `tree-draw` 沒裝進 home（跟 chores 的 `tree-check` 一樣放 `wf/tools/`），樹裡的 agent 用不到；`pictures.md` 隨下次換版裝進 `doc/handbook/`。
