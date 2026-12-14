拆檔工人 S1 報告：aos-teams.md、07、03、team-model.md 四檔按 B 法拆完，入口留前言與錨點，逐字搬、驗收全過（index_gen 的 IndexStale 是 wf/public 別人的檔）。

← [README](README.md)

注意：四個檔在我動手前，工作樹就已被上一批改過（跟 HEAD 不同）。所以「原檔」以動手前的工作樹為準；「LOST」檢查（HEAD 的「…」引句）有一批已在動手前的工作樹就不存在，不是拆檔弄丟的（逐句比對動手前副本：拆檔造成的遺失 0 句）。

## 拆法與 bytes

| 檔 | 入口 bytes | 分檔（bytes） |
|---|---|---|
| `wf/workflows/dispatch/aos-teams.md`（原 14879） | 2292 | `aos-teams/08-誰做什麼.md` 6166；`aos-teams/09-五件常做的事.md` 7197（五件事加「回報、經驗、意見」） |
| `aos-teams/07-預設流程與agent-fsm.md`（原 14730） | 1942 | `07-預設流程與agent-fsm/01-正統規劃流程.md` 4742；`02-sol走agent-fsm.md` 5178；`03-commit.md` 4097（commit、回報、寄信怎麼寫、頂層也當 kernel） |
| `aos-teams/03-使用者原話.md`（原 13479） | 1879 | `03-使用者原話/01-使用者11-06原話現行隊形的出處.md` 5700（11-06、11-07 及其三個 ###）；`02-gpt測試預設不寫11-07晚.md` 4391（含 agy、11-13 晚、11-13 23:40）；`03-已被取代的原話留底.md` 3814 |
| `wf/workflows/team-model.md`（原 9517） | 2698 | `team-model/01-一角色三層.md` 4317；`02-二聰明度分級總分.md` 3860（二～七節） |

最大一份 7197 bytes（09），全部 ≤ 8192。沒有被程式讀的檔（grep .py/.sh/.json 除 `_index.json` 與 `index_gen_desc.json`、`progress.json` 的文字敘述外沒有程式引用），都能拆。

## 入口

- aos-teams.md：原有的「分檔目錄」表保留（01～07 列照舊），尾端加 08、09 兩列；`<a id>`：誰做什麼、五件常做的事、五件的 1～5 小標題各一、回報經驗意見。入口另保留前言與「交接」。
- 07、03、team-model.md：前言逐字＋新「分檔目錄」表＋每個 `##`／`###` 標題一個 `<a id>`（slug 與原錨點相同，含 `commit`、`寄信怎麼寫`、`正統規劃流程`、`使用者-11-07-原話家機假日隊形與-gpt-的分工限制` 等）。team-model.md 原有的「內容」「交接」與 Done when 留在入口。
- 07 檔內原本的 `<a id="正統規劃流程11-13-2340-重述">` 在前言區，原樣留在入口，03 裡指向它的舊連結不斷。

## 外部連結可改指分檔（不要自己改；入口錨點仍可用，不改也不會斷）

- `wf/workflows/common/rules-card.md:5` `aos-teams.md#誰做什麼` → `aos-teams/08-誰做什麼.md#誰做什麼`
- `rules-card.md:34、50` `aos-teams.md#五件常做的事` → `aos-teams/09-五件常做的事.md#五件常做的事`
- `rules-card.md:34、52`、`wf/public/recipes.md:32、34`、`wf/public/patch-and-commit.md:3`：`aos-teams/07-預設流程與agent-fsm.md#commit`／`#寄信怎麼寫` → `aos-teams/07-預設流程與agent-fsm/03-commit.md#commit`／`#寄信怎麼寫`
- `wf/session_logs/2026-11/2026-11-07.md:13`（凍結，不改）→ `03-使用者原話/01-使用者11-06原話現行隊形的出處.md#使用者-11-07-原話家機假日隊形與-gpt-的分工限制`
- `aos-teams/05-同機session與Argon.md:22` `03-使用者原話.md#agygemini-4-argon當第二意見11-08-午` → `03-使用者原話/02-gpt測試預設不寫11-07晚.md#…`；`:24` `03-使用者原話.md#使用者-11-07-原話…` → `03-使用者原話/01-使用者11-06原話現行隊形的出處.md#…`
- `wf/workflows/team-model.md` 沒有外部帶錨點的連結。

## 驗收輸出

- `check_anchors.py wf AGENTS.md`：0 行。
- `index_gen.py`（不帶 --apply）：`0 without a description`；唯一的錯是 `IndexStale wf/public/_index.json differs`，是別人正在改的 `wf/public/` 造成，不是我的檔（我沒跑 --apply）。
- 逐字驗「原檔＝前言＋各分檔」（連結目標解析後比對）：四個檔 OK。
- 「…」引句檢查：以 HEAD 為準有若干句不在（07：q1:fix、q2:move、「太多的請求…」、「家機」；03 十七句；aos-teams 兩句），全部在動手前的工作樹就已經沒有；以動手前副本比對，拆檔造成的遺失 0。
- `wc -c`：最大 7197，全部 ≤ 8192。

做不到的：無。自己的工作檔都在 scratchpad 的 `s1/`。

## 新增的檔

- `wf/workflows/dispatch/aos-teams/08-誰做什麼.md`
- `wf/workflows/dispatch/aos-teams/09-五件常做的事.md`
- `wf/workflows/dispatch/aos-teams/07-預設流程與agent-fsm/01-正統規劃流程.md`
- `wf/workflows/dispatch/aos-teams/07-預設流程與agent-fsm/02-sol走agent-fsm.md`
- `wf/workflows/dispatch/aos-teams/07-預設流程與agent-fsm/03-commit.md`
- `wf/workflows/dispatch/aos-teams/03-使用者原話/01-使用者11-06原話現行隊形的出處.md`
- `wf/workflows/dispatch/aos-teams/03-使用者原話/02-gpt測試預設不寫11-07晚.md`
- `wf/workflows/dispatch/aos-teams/03-使用者原話/03-已被取代的原話留底.md`
- `wf/workflows/team-model/01-一角色三層.md`
- `wf/workflows/team-model/02-二聰明度分級總分.md`
