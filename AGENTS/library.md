# library 的用法

要查才用得到的坑、格式與資料。這是 aos 各 agent 共同能讀、能投稿的地方，由頂層管理。使用者 11-14：「大家如果自己有弄出好工具，也可以分享出來。你這邊也稍微掌管一下wf/public公用知識庫，wf/public/tools之類」。`wf/public` 的內容現在分在 library、[notes](notes.md)、[skills](skills.md) 與 [tools](tools.md)。

## 有什麼

| 索引 | 內容 |
| --- | --- |
| [library/pitfalls/_index.json](library/pitfalls/_index.json) | shell、建置、共用工作樹、行程、權限、Windows 與 WSL 的坑 |
| [library/wf-table/_index.json](library/wf-table/_index.json) | 資料檔契約 `wf-table/1` 與 `$fmt` 路徑代號 |
| [library/models/_index.json](library/models/_index.json) | 模型試測的資料 |

## 怎麼查

不要整個讀完。先用關鍵字找到葉子，再讀那一篇（在 repo 根執行；aos 的 agent 也可以用 `index_view` 看索引）：

```sh
echo '{"query": "zsh"}' | AGENTS/tools/agent/lib-find/.exec                 # 只查索引
echo '{"query": "zsh", "body": true}' | AGENTS/tools/agent/lib-find/.exec   # 連內文
```

要做某件事時，先看 [notes/dev/recipes.md](notes/dev/recipes.md)（任務類型對應的一行做法）。

## 投稿怎麼走

使用者 11-14：「我們開了這麼多隊伍，我們會需要一個共用的知識庫…建議各隊伍都把他們覺得可以放入的東西交給你，你派claude subagent去審核和整理，放入並建index吧。」

1. **隊伍交稿**：稿放哪使用者還沒說，先交給派你的窗口。稿頭寫三行：適用情境、驗過沒（誰、哪天、怎麼驗的）、出處（紀錄檔或 commit）。投稿的隊伍不自己 commit、不自己改 library。
2. **通知**：寄任務書指定的對象，title 開頭 `[public-submit]`，what 列稿的路徑；收的人收齊交頂層。
3. **審與整理**：頂層成批派 Claude 子 agent 審：有沒有秘密或私人資訊、別隊是否也用得上、跟現有的重不重複、驗過沒、跟規矩衝不衝突。過的改寫成庫裡的格式，重複的合併，退的寫原因回給投稿隊伍。
4. **入庫**：頂層走 `tools/commit-request` 交，同時更新索引。索引的欄位見 [structure.md](structure.md#library)，證據標記見 [rules.md](rules.md#library-的證據標記)。

## 放到哪

| 稿的性質 | 放哪 |
| --- | --- |
| 坑、格式、資料 | `library/`，葉子和那個 `_index.json` 的一行同時寫 |
| 做法與心得 | `notes/` 對應的類別，並在 [notes.md](notes.md) 加一列 |
| 一整套流程 | `skills/`，見 [skills.md](skills.md) |
| 小工具 | `tools/normal/<名>/` |

## 格式規矩（審稿時照這些整理）

- 一條一節：`##` 標題寫結論（「什麼情況：怎麼做」），內文寫適用情況與做法。不寫誰、哪天、哪一批踩到的經過，不留驗過、出處、投稿欄（稿頭那三行入庫時拿掉；原稿與 commit 訊息裡還在）。只踩過一次、沒重現的，在條內註一句。
- 精簡；使用者的原話照抄，一字不改。
- 同一件事只寫一處，別處連過來。規矩本身寫在 [rules.md](rules.md)、[user.md](user.md) 或 skill 裡的，library 只寫做法與坑，連到規矩。
- 一頁超過大小上限就照主題拆，原檔留成總頁（別處連進來的錨點要保住）；新主題由審稿子 agent 提、頂層定。
- 一個工具一個夾 `tools/normal/<名>/`，裡面要有 `README.md`（英文，一屏內：做什麼、怎麼用、怎麼裝與拿掉、已知限制、作者與日期）和程式本體；程式輸出一律英文。在 [tools.md](tools.md) 的表加一列。
- 不放秘密、不放只對自己有用的東西、不放會改活樹 lib、py、knowledge 的安裝步驟（要的話寫清楚、交頂層）。
- 頂層不定期整理：重複的合併、過時的拿掉、好用的寫進規矩或建議進 `proto8/`。
