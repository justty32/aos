這檔是線 fsm-fix-1215 修 fsm 試用毛病 1、2、3、4、7（圖與 llm 那一帶）的紀錄：根因、改法、重現與驗證、沒修的與原因、模型呼叫次數。

依據：使用者 12-15「fsm那幾條毛病派人去修」。毛病編號照 [fsm-try-1215/README](../fsm-try-1215/README.md)。12-15 14:33～14:45，公司 WSL。第 5、8 條另一隻在修，這邊沒碰 `agentcompact.py`、`timerproc`、`timercmds.py`。

## 總表

| # | 結果 | 改的檔 |
|---|---|---|
| 1 高 | 修了 | `agentmedia.py`、`llm/litellm` |
| 2 中 | 修了 | `oailib.py`、`llm/litellm` |
| 3 中 | 修了 | `llm/litellm` |
| 4 中 | **只寫計畫**（規範沒有「截斷」的說法） | 沒改 |
| 7 低 | 修了 | `llm/litellm` |

另改 `proto9/experiments/agent-1207/README.md` 兩處（`agentmedia.py` 那列、litellm 參數那段）。`agentround.py`、`agentbase.py` 沒動；`agentmedia.py` 202 行、`llm/litellm` 188 行、`oailib.py` 119 行。每改完一條跑 `git apply --check ~/.aos/scratch/home-ref-1215/step1.patch`，都過。

## 1. 模型不收的圖卡住 agent

- 根因：`agentmedia.py` 的 `check_one`（改前 30～50 行）只看檔頭與位元組數，不看寬高、不看檔有沒有完整；收下的圖照第66條留在 history，每輪重送、每輪被拒。失敗訊息只有上游原文，沒說是哪張、怎麼解。
- 改法①（收圖時擋，審查後改）：`agentmedia.py` 加 `size_of`（25～80 行）只讀檔頭的寬高，不解碼。**原則：只擋確定不行的**——讀不出寬高（png 沒有 IHDR、jpeg 在 SOF 之前就斷或沒有 SOF、gif 不到 13 位元組、webp 沒有讀得懂的 VP8／VP8L／VP8X 標頭）、寬×高超過 `MEDIA_MAX_PIXELS = 25_000_000`（第 8 行，5000×5000）、檔頭冒充（原本就有）。**結尾怪的一律放行**（png 沒 IEND 或 CRC 錯、jpeg 沒 FF D9、gif 沒 `;` 或 `;` 後還有位元組、webp 長度不合 RIFF）：解碼器多半解得開，誤擋使用者的正常圖比漏掉一張壞圖嚴重，漏網的有改法②那句訊息接著。jpeg 的 marker 前多塞 0xFF 填充照標準跳過。訊息如 `is a broken png picture: no IHDR header at the start`、`picture too large: 8000 x 8000 pixels, limit 25000000 pixels in all (...)`。
  - 第一版（14:40）還查結尾，審查指出會擋掉解得開的圖（結尾多位元組的 gif、帶填充位元組的 jpeg），照必修改成現在這樣。
  - **像素上限沒改規範**：第62條原文「每張多大、一句幾張的上限是實作」，跟 5 MiB、8 張同一層，所以只加在實作、條文一字沒動。這是我的判斷，**請審查確認**；不同意就把第 8 行與 `check_one` 裡那兩行拿掉（讀不出寬高的檢查照留）。
  - 數字：上游說 8000×8000＝62500 patches、上限 30000（一 patch 約 32×32，約 3070 萬像素），取 2500 萬留餘裕。
- 改法②（漏網時）：`llm/litellm` 的 `media_note`（46 行）：送了圖而失敗（HTTP 錯、200 帶錯誤）時，訊息後面加一句英文：這次帶圖的是 history 第幾則（原檔名）、模型拒收的話之後每輪都會同樣失敗、`agent ctl cancel` 丟掉停下的那輪、`agent history rm N` 拿掉某一則（從大號開始）、被拒後代理約 5 秒回 429、等 5 秒再試。沒有加任何重試。`--fresh` 時則號照 `history ls` 算（加回前面略掉的則數）。
- 重現：舊的 `check_one` 收 8000×8000 png；真模型卡住見 fsm-try 細節 3e，不再花額度。
- 驗證（審查後重跑，不花模型額度，PIL 當對照）：自生 24 種正常變體（png 交錯／調色盤／16 位元／沒 IEND／CRC 錯等，jpeg 漸進／大 EXIF／CMYK／填充位元組／沒 FF D9 等，gif 87a／89a／動畫／結尾多位元組／沒 `;`，webp 有損／無損／透明／動畫）全收、寬高跟 PIL 一致；掃這台 `/usr/share` 與 python 套件裡的 png／gif／jpg／webp 309 個：PIL 讀得開 308 個，**全收、寬高全對、誤擋 0**（earth.gif 在 `/usr` 下沒找到）；仍擋：8000×8000、沒 IHDR 的 png、文字冒充 png、只剩 20 位元組的 jpeg、不到 13 位元組的 gif、標頭亂的 webp，六種都回 2；亂改位元組 30000 次沒有沒接住的例外。fsm-try 的 `trunc.png`（截斷 png）現在會收，模型拒收時由改法②接。
  - 漏網路（第一版時驗的，litellm 沒再改）：假伺服器（有圖就 HTTP 200 回錯誤物件）：第一句帶圖回 3、訊息有 `history entry 1 (red.png)` 與解法；第二句照樣失敗；`ctl cancel` 後下一句回 0、media 清空。

## 2. 抄本不見了提示不對、一次只報一則

- 根因：`oailib.py` `to_messages` 碰到第一個讀不到的就 raise（改前 31～33、41 行）；`llm/litellm` 改前 125 行只印那一則。agent 那邊的 `ask_stalled_text`（`agentbase.py:107`）是通用說明「ctl cancel」，對已答完的舊則沒用。
- 改法：`to_messages` 把每則的錯收進清單、最後一次 raise，`MediaError` 多帶 `every`（`n`、`why` 照舊是第一個，`llmksend.py` 不用改）；litellm 一次列出所有則與原因，並說「已在 history 裡的 ctl cancel 拿不掉，用 history rm N，從大號開始（history rm 7, history rm 5, history rm 3）」。`agentbase.py` 在 home-ref 補丁裡，沒動它。
- 重現（舊 litellm）：三則共用一張、抄本刪掉 → 只報 entry 1。
- 驗證：agent 上同樣做法 → 一次報 3、5、7 與順序；照著 rm 7、5、3 後 `ctl retry`、`listen` 拿到回答。

## 3. 代理用 HTTP 200 回錯誤

- 根因：`llm/litellm` 改前 130～134 行只認 `choices[0].message`，其餘一律「not a chat completions reply」。
- 改法：JSON 有 `error` 而沒有 `choices` 時印 `the proxy answered with an error (HTTP 200) (code 200): <message>`（179 行），返回碼照舊 1；帶圖時再加改法②那句。
- 重現／驗證：假伺服器回 fsm-try 那段 62500 patches 的錯誤物件，舊的印 not a chat completions reply，新的印原因。

## 4. 回應被截斷時不知道（只寫計畫）

- 根因：`oailib.from_reply`（`oailib.py` 92 行起）不看 `finish_reason`。
- 重現：假伺服器回 `finish_reason: "length"`、半句話，新舊 litellm 都回 0、把半句當答案。
- 沒修的原因：llm 介面第4、5、7條只有「回了（0）／沒問成（非0）」與可多帶的鍵，沒有「截斷」的說法；回非0會改變對外行為，多帶一個鍵要取新名字，都是要停下的情況。
- 計畫：甲、llm 介面第7條加一個回覆鍵（例如 `"cut": "length"`），agent 照第15條先不理、只在 `X/log` 寫一行；乙、litellm 在截斷時把一行英文提醒接在 text 後面（不用新鍵，但改了模型的話）；丙、截斷算沒問成回 1。我推甲。

## 7. 錯的埠等滿 120 秒

- 根因：`llm/litellm` 改前 123 行 `urlopen(hr, timeout=a.timeout)` 一個逾時管連線也管等回答；這台對沒人聽的埠不馬上拒絕。
- 改法：`QuickConn`／`OPEN`（http:// 才用；https 照 urllib 原樣）：連線上限 `CONNECT_TIMEOUT = 10` 秒（11 行；`--timeout` 比 10 小就用 `--timeout`），連上之後等回答仍是 `--timeout`。訊息：`cannot reach ...: no connection within 10 s (connect timeout; --timeout 120 is for the answer)`（localhost 解成兩個位址時最多 20 秒）。
- 重現／驗證：`--url http://localhost:4999/...`：舊的 120 秒、新的 10 秒。

## 沒弄壞相鄰的（真模型 gpt astra，暫存樹 r1）

一張 red.png → `Red`；一句四張四種格式 → `4; red; 738; blue; HELLO`；`kernel kill`／`start` 後問 jpeg 的數字 → `738`；`compact -k 2`（留下的沒圖）→ media 清空、再問 webp 的字 → `HELLO`；progressive jpeg → `Green`；再 `compact -k 2` 留下帶圖那則 → media 留 1 張、問圖上的字 → `P`。

## 用量與收尾

- 模型呼叫 **8 次**（其餘打假伺服器或收圖時就擋）。
- 暫存 `~/.aos/scratch/fsm-fix-1215a/`（樹、假伺服器 `fakeoai.py`、測試圖 `img/`、`img2/`）；樹已停、假伺服器已 kill，沒留行程。
