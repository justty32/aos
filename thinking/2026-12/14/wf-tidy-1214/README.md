線 wf-tidy-1214（12-14，公司 WSL）：照 tidy 工作流把 wf/ 跑一輪重構拆檔＋tidy 的報告主檔：分批、每批做了什麼、數字、驗證、要交的檔。

# wf-tidy-1214：wf/ 重構拆檔＋tidy

使用者 12-14 15:53 原話第 667 段：「然後派人走重構拆檔+tidy，針對wf/」。照 [tidy](../../../../AGENTS/skills/tidy/SKILL.md) 跑一輪：盤點 → 交接書 → 派工 → 核驗。派的是 alt。

| 份 | 內容 |
|---|---|
| [01-盤點](01-盤點.md) | 範圍、數字、病灶、分批 |
| [02-交接書](02-交接書.md) | 給精簡工人的共用交接書 |
| [03-拆檔交接書](03-拆檔交接書.md) | 給拆檔工人的共用交接書 |
| [04-拿不準與要定](04-拿不準與要定.md) | 拿不準沒刪的、要使用者定的、還在講地盤規矩的檔 |
| `05-原話檢查.tsv` | 原話檢查的輸出 |
| 11～14、21～23 | 各工人的報告 |

## 批 1：wf/ws 壞連結、一份過時指標頁（隊長自己做，可交）

- `wf/org/` 六份 README 的 12 條連結指向已清掉的 `wf/ws/…`：改成純文字（標籤加反引號），其他字不動。
- 刪 `wf/public/入庫紀錄.md`（300 bytes）：11-17 封存後留下的指標頁，內文說「原全文在本夾的 `archive/入庫紀錄.md`」，那個 `archive/` 11-17 已刪；活文件沒有連結連到它（只有生成的 `wf/public/_index.json` 列著它，交件時重生）。
- 驗：活文件裡指向不存在檔的連結 12 → 0（紀錄夾裡的 37 條不動）；錨點檢查跟交件前一樣只剩 `CLAIMS.md:41` 一條原本就壞的。

建議 commit 訊息：`wf/org 指向已清掉的 wf/ws 的 12 條連結改純文字、刪 wf/public/入庫紀錄.md（封存後留下的指標頁）（線 wf-tidy-1214）`

## 批 2：內容精簡（四個 opus，可交）

照 [02-交接書](02-交接書.md)：檔內刪沿革、作廢方案、已確定不存在的環境（`~/aos-home`、專區與 `aos-user`、`eca_main`、部長隊形、codex 隊員／terra），只留現行結論；不拆、不搬、不刪整份。報告：[11 A dispatch](11-精簡-A-dispatch.md)、[12 B 環境與流程](12-精簡-B-環境與流程.md)、[13 C public](13-精簡-C-public.md)、[14 D common 與 org](14-精簡-D-common與org.md)（明細 [14b](14b-精簡-D-明細.md)）。

| 組 | 檔數 | bytes 前 → 後 | 大的 |
|---|---|---|---|
| A dispatch＋team-model | 17 | 124,319 → 102,659 | CLAIMS 8,405→1,341（「歷史」表 29 列刪）、06 11,393→7,795 |
| B 環境與流程 | 24 | 133,822 → 105,186 | `dev-env/03-換機` 29,983→8,480 |
| C public | 24 | 132,205 → 約 124,300 | `user-zone-mail` 4,573→1,876 |
| D common／org／advices | 17 | 約 108,000 → 約 100,000 | `user/01` 12,032→8,472 |

隊長核驗（自己重跑）：原話檢查對 HEAD 逐檔跑，再對全 repo 找有沒有別處留著全文。印出的都是 AI 寫的字、標題或術語，或是被後來的原話推翻、別處（thinking／session_logs／wf/user）還有全文的舊原話（D 刪的專區 12 題、「通通允許 push」等，明細在 14b）。全 repo 都找不到的三句由隊長補回原處：`wf/tree/README.md` 的「repo aos這個樹會變成~/aos-home底下的一個proc」、`user/01` 的「弄一個互動式的」、`user/02` 的「感覺這塊能優化...」「1+3+4」。活文件壞連結 0；錨點檢查 0（`CLAIMS.md:41` 那條隨「歷史」表刪掉）。隊長另外刪了 `wf/advices/README.md` 兩句沿革。

建議 commit 訊息：`內容精簡：wf/ 的 dispatch、team-model、dev-env、testing、tidy、STRUCTURE、public、common/user 分檔、org、advices 刪沿革與已不存在的環境（~/aos-home、使用者專區、eca_main、部長與 codex 隊員隊形），只留現行結論（線 wf-tidy-1214）`

## 批 3：拆檔（三個 sonnet）＋刪 aos-teams/04（可交）

照 [03-拆檔交接書](03-拆檔交接書.md)：B 法，按 `##` 逐字搬到分檔，原路徑留入口；每個被錨定的標題在入口留 `<a id>`，外部連結一條都沒改也不斷。報告：[21 S1](21-拆檔-S1-dispatch.md)、[22 S2](22-拆檔-S2-環境與tidy.md)、[23 S3](23-拆檔-S3-public與org.md)（各列了可以改指到分檔的外部連結，沒改）。

| 原檔 | 拆成 | 最大一份 |
|---|---|---|
| `dispatch/aos-teams.md` | 入口＋`aos-teams/08`、`09` | 7,197 |
| `aos-teams/07-預設流程與agent-fsm.md` | 入口＋同名夾 3 份 | 5,178 |
| `aos-teams/03-使用者原話.md` | 入口＋同名夾 3 份 | 5,700 |
| `team-model.md` | 入口＋`team-model/01`、`02` | 4,317 |
| `dev-env.md` | 入口＋`dev-env/04`～`06` | 4,526 |
| `dev-env/03-換機.md` | 入口＋同名夾 2 份 | 4,507 |
| `testing.md` | 入口＋`testing/` 2 份 | 7,232 |
| `tidy/README.md` | 入口＋`tidy/01`、`02` | 4,520 |
| `public/pitfalls.md`、`public/patch-and-commit.md` | 入口＋同名夾各 2 份 | 5,758 |
| `org/README.md` | 入口＋`org/01`、`02` | 5,114 |

另外隊長刪了 `aos-teams/04-進度回報.md`（1 KB 指標頁：桌面看板與論壇 11-14 停用，只剩一句「回報寄任務書指定的對象」，入口與 07 已寫）。拿掉入口分檔表那一列，03 的「下一份」改指 05。還連著它的只有 `thinking/` 的舊紀錄（不改）。

建議 commit 訊息：`wf/ 拆檔：aos-teams、aos-teams/03、07、team-model、dev-env、dev-env/03-換機、testing、tidy/README、public/pitfalls、patch-and-commit、org/README 超過 8 KB 照 STRUCTURE 拆成入口配分檔（逐字搬、舊錨點留 <a id>）；刪 aos-teams/04-進度回報.md（看板停用後的指標頁）（線 wf-tidy-1214）`

## 前後數字與驗證（12-14 收尾，隊長自己跑）

- 範圍內的檔：353 份、2,019,958 B → 376 份、1,965,951 B。扣掉紀錄與生成物：130 份、648,187 B → 153 份、594,180 B。
- 超過 8 KB 的 `.md`：範圍內 30 → 14，活文件 20 → 4（剩下的與理由見 [04](04-拿不準與要定.md)）。
- 刪檔 2：`wf/public/入庫紀錄.md`、`wf/workflows/dispatch/aos-teams/04-進度回報.md`。
- 活文件壞連結：12 → 0。`check_anchors.py wf AGENTS.md`：0 行。
- 原話：[05-原話檢查.tsv](05-原話檢查.tsv)。全 repo 都找不到全文的 34 筆，逐筆看過，都不是使用者原話。
- `index_gen.py`（不帶 `--apply`）：0 without a description。只報一條 `IndexStale wf/public/_index.json`，因為 public 刪了檔、新增了夾，交件時由排隊重生。`index_gen` 只看追蹤的檔，所以 25 份新檔另用它的 `file_desc` 逐份查過，都取得到一句話；新夾都有同名的 `x.md` 當描述。
- 沒有 commit、`git add`、push，也沒跑 `--apply`；`rules-card.md`、`conventions.md`、`user.md`、`AGENTS.md`、`wf/ws`、`wf/user`、`wf/tools`、紀錄夾都沒動。

## 要交的檔

交件清單（新增與修改、刪除各一份）交完就不留在 repo。三批動到的檔有重疊（精簡過的檔又被拆），分三個 commit 不好切，**建議一個 commit 交**，訊息合併上面三則。批 1 可以單獨先交：`wf/org/*/README.md`、`wf/org/README.md` 只動連結那一行，但 `org` 後來又被精簡與拆檔，要單獨交就只能交 `wf/public/入庫紀錄.md` 的刪除。拿不準與要使用者定的在 [04](04-拿不準與要定.md)。
