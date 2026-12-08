# 第 3 處：wf/progress.json 的盤點（32 條哪些其實結了、結掉的去哪、收完剩多大）

← [入口](../2026-12-08-規範線盤點.md)｜上一份 [02-spec舊五檔](02-spec舊五檔.md)｜下一份 [04-experiments](04-experiments.md)

## 現況數字

- 54832 B；32 條（status：open 18、等使用者 9、暫停 4、凍結 1）。檔頭說明與欄位約 1 KB，其餘 52 KB 是條目。
- 最肥：arena-feedback-1124 3475 B、ops-feedback-1124 2886、idle-polling 2820、aos-hook-iface 2646、aos-compile 2461（另有 12 KB 在 `progress/aos-compile.md`）、aos-user-home 2417。
- **32 條裡 31 條最後一次改是 11-25 以前**；只有 proto9-iface-v01 是 12-06～12-07 寫的。12-01 起整個專案轉去 proto9（使用者 12-07「別管proto8了」），之後 progress 只在 12-05 收過一次（`462751cae`，使用者「都按照推薦，12條都移除」，其中 5 條理由是「被 proto9 後來的定案取代」）。
- 旁邊的 `wf/progress/`（7 檔 34 KB）：`aos-compile.md`、`overview-page.md` 是條目的 `$ref` 內文；`改寫前-aos-hook-iface.md`、`改寫前-design-tails-1113.md` 被條目的 see 連著；**`prompt-cost-cache.md`、`改寫前-decisions-1118-night.md` 沒有任何地方連到**（條目早就關了，檔沒收）。

## 規矩：結掉的去哪

`AGENTS.md`「只列 open，完成即移除、不留已完成清單」；`wf/progress/README.md`「條目關掉時同名的 md 也該收掉；刪檔照鐵律 2 要授權」。所以結掉的**直接刪那一鍵**（走 `commit-request --op progress_delete`），commit 訊息列出刪了哪些與理由（照 12-05 那次的寫法）；內容靠 git 歷史找。要留一份可讀的底，前例是 11-17 的 `proto8/thinking/2026-11/17/session-log-瘦身留底.md`。

## 清單

判斷欄：**已結**＝有證據做完或被取代；**proto8 尾巴**＝事情沒做完，但它講的是 proto8 活樹（aos-loop、daemon、templates、知識庫、全景頁），12-01 起沒人動；**開著**＝跟 proto9 無關、還真的在等。

| 鍵 | 是什麼 | 大小 | 狀態 | 判斷 | 建議 | 理由 |
|---|---|---|---|---|---|---|
| proto9-iface-v01 | proto9 介面主線（呼叫格式、agent 介面） | 1.1 KB | 等使用者 | **已結** | 刪 | 「等他整理成定稿」已由 12-08 的 `proto9/spec/aos/`＋tag `spec-1208` 做完；next ① 談到第 215 段、③ 規範夾已寫；② 的題單頁已問完、quad-1206 與 `tool.md` 兩件已抄進 `aos-原話.md`「先放著的」 |
| arknights-kb | arknights 凍結 | 0.2 KB | 凍結 | 開著 | 不動 | 凍到至少 12-14 |
| org-1123 | wf/org 工作室分工的尾巴 | 2.0 KB | open | 開著 | 不動 | 規矩卡現在仍 9206 B（③）、位子定義夾沒做（⑤）、〔提案〕沒給使用者看（⑥）；是 wf 自己的事 |
| workspace-stack-alloc | 家機的舊檔清理 | 2.4 KB | 等使用者 | 開著 | 不動 | 公司這台 11-25 清完，家機那批要在家機照同一判準清 |
| norms-text、wrapup-1115、aos-hook-iface、kb-md-leftovers | proto8 條文大修、guard、hook 條文補字、知識庫舊路徑 | 0.7～2.6 KB | 等使用者／暫停／open | proto8 尾巴 | 題 4 | 都在等「proto8 條文大修」；方向已轉 proto9 |
| aos-compile、aos-ns、aos-inherit、subuid-1119、aos-kres、aos-htop-1119 | proto8 的編譯、命名空間、繼承、子帳號、kernel 資源、htop | 0.7～2.5 KB（＋12 KB `$ref`） | 等使用者／open／暫停 | proto8 尾巴 | 題 4 | 都是 11-19～11-20 的 proto8 設計刀，等使用者親手試或答題，12-01 起沒動 |
| idle-polling、compact-improve、fs-tmpfs-1124、relative-paths-1124 | proto8 閒置耗 CPU、compact、樹放 tmpfs、相對路徑 | 1.1～2.8 KB | open／暫停 | proto8 尾巴 | 題 4 | 使用者 11-25「做到第 3 刀就停…新介面改在 proto9 做」；relative-paths 自己寫「等 aos proc 介面定了一起定」，proc 介面現在在 `aos/proc.md`、`aos/home.md` |
| overview-page、eca-rest、design-tails-1113、waiting-1121、aos-goals-1124、refactor-tidy-inventory | 全景頁、eca 剩的、11-13 設計尾巴、11-21 沒答的題、聊 aos 目標、11-17 盤點剩的 | 0.6～2.3 KB（＋4.6 KB `$ref`） | open／等使用者 | proto8 尾巴 | 題 4 | 全景頁：使用者 12-07 第 124 段「全景頁這塊也先不管…之後會整個重新規劃」；aos-goals ①「aos proc 介面要不要先寫成規格」已由 proto9 規範做掉；其餘 11-25 以前 |
| ops-feedback-1124、arena-feedback-1124、mine-arena-dir-1123、eca-bg-mail-1124、narr-amber-fb-1124、aos-user-home、sol-high-pack | 別的專案（ops、mine_arena、narr-amber）用 proto8 回報的事、aos-user、公司機的包名 | 0.5～3.5 KB | open／等使用者 | proto8 尾巴（但 proto8 活樹還在給別的專案用） | 題 4 | 大部分已修、已回信；剩「三分切完後派 core」「實地試一次」這類 proto8 的後續 |
| arcagi | arcagi | 0.2 KB | 暫停 | proto8 尾巴 | 題 4 | 自己寫「等 aos 大修完」 |

合計：已結 1、開著 3、proto8 尾巴 28。

## 收完大概剩多大

- 只照規矩收「已結」那 1 條：剩約 53.7 KB，幾乎沒變。
- 題 4 照推薦（28 條收成一條「proto8 舊尾巴」指到一份留底）：剩 arknights-kb、org-1123、workspace-stack-alloc、新的一條，加檔頭，**約 6～7 KB**；留底那份約 45 KB，放 thinking。
- `wf/progress/` 跟著收：`aos-compile.md`、`overview-page.md`、兩份「改寫前」與兩份沒人連的，共 6 檔約 32 KB 進留底或刪；剩 README。刪檔要使用者授權（題 4 一起問）。

## 動手的風險

- `progress.json` 只能走 `--op progress_delete`／`progress_upsert`，不能放進 `--files`。
- 指到 `wf/progress/*.md` 的連結：`aos-compile.md` 1 處、`overview-page.md` 3 處、兩份「改寫前」各 1 處（都在 progress.json 自己或 thinking 裡）；收掉時 progress.json 那幾處一起消失，thinking 裡的照「舊紀錄不回頭改」不動。
- 條目裡寫著要回信的對象（mine_arena/main、ops）與信號碼；收進留底時要逐字帶走，免得以後要回信時找不到。
