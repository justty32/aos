# AGENTS/ 內的規則

內容上的規則，適用於 `AGENTS/` 內所有文字檔。資料夾怎麼擺、太大怎麼拆，在 [structure.md](structure.md)。全專案的硬規則只寫在 [../AGENTS.md](../AGENTS.md) 的「鐵律」，他的偏好只寫在 [user.md](user.md)。

## 大小上限

1. `AGENTS/` 的 `.md`：**8 KB**（8192 位元組）**且 300 行**，兩個都要守。中文一字 3 位元組，8 KB 約 2,700 字。
2. `AGENTS/` 的程式與 agent 定義（`tools/`、`source/`）：900 行、24 KB、一行 200 字內。資料 `.json`：24 KB。
3. `AGENTS/` 以外，依誰讀分兩種（他 12-20：「檔案大小上限這塊不能退讓，要給人類看的東西必須嚴格遵守這樣，如果是人類不看的，那可以放寬到三倍。」）：
   - 人看的（中文文件、`thinking/`、`proto9/spec/`、`proto9/install/handbook/`）：README 4 KB，其他 8 KB；`thinking/` 的 README 也是 8 KB。
   - 人不看的：程式 900 行、24 KB；給 agent 的英文文件 README 12 KB、其他 24 KB。
4. 快到上限就照 structure.md 拆，不刪內容、不縮寫來硬塞。真的放不下的列進 agents-check 的 `known_over` 並寫原因。

改完跑這一支就好，`AGENTS/` 的部分它會去叫 `tools/agent/agents-check`：

```sh
AGENTS/tools/end-check
```

## 內容

5. 寫查證過的事實並註明日期；推測要標明是推測，沒試過的寫「沒試過」。
6. 一件事只寫在一個地方，別處用連結。簡介可以重述結論，細節只留一份。
7. 只留現在的做法。舊說法直接改掉；過程與舊版看 git 歷史，討論與決定的經過寫 `thinking/`。
8. 他的原話用「」逐字照抄並附日期，不改寫。
9. repo 是公開的：不寫 token、email、公司內容；自己的家目錄寫 `~`。
10. 第一行說這檔是什麼。`SKILL.md` 與 `memory.md` 由 frontmatter 的 `description` 說。
11. 給 agent 讀的寫英文，給窗口與使用者讀的寫繁中；不為了統一而翻譯。

## library 的證據標記

12. 葉子裡的事實在句尾或小節標題後標怎麼知道的，索引的 `evidence` 要跟內文一致。

| 標記 | `evidence` | 意思 |
| --- | --- | --- |
| 【實測】 | `tested` | 跑過，看到結果 |
| 【讀碼】 | `code` | 從程式或規範讀出來的 |
| 【讀到】 | `web` | 網頁或別人的文件，附出處 |
| 【推測】 | `guess` | 沒有直接證據 |
| 【沒試過】 | `untested` | 應該可行但沒跑過 |
| （沒有標記） | `unrated` | 12-25 從 `wf/public/` 搬來時沒有等級，還沒評 |

13. `unrated` 的葉子多半是踩過的坑，但沒記當時怎麼驗的。重新驗過就補標記，並改 `verified`。

## skills 與 memory

14. skill 只寫流程和要先問他的地方，細節連出去。frontmatter 的 `walked` 寫最近一次走過的日期與證據在哪，查不到就寫「未查到」。
15. 一則 memory 只講一件事，不超過 2 KB，寫明為什麼與怎麼用。[user.md](user.md) 有的不重複。不成立了就改掉或刪掉。

## handoff.md

16. **只留一條**：寫新的就把舊的整條換掉，標題是二級標題加日期時間；hook 會把第一條讀回上下文。
17. 寫 session 內的授權、正在討論的設計（已定、未定）、還在跑的線、等他的事。只有窗口寫。
18. 寫給完全沒有上下文的人看：寫出路徑與指令，不寫「剛才那個」。他還沒同意的事要寫明。

## 活狀態

| 什麼 | 在哪 |
| --- | --- |
| 還沒做完的、等他做或驗或裁的 | `progress.json` 是骨架，條目在 `progress/<類>.json`；完成即刪。條目想寫啥就寫啥，只用 commit-request 的 op 改：`progress_set`、`progress_append`、`progress_delete`，可給 `field` 只動一欄；新鍵給 `category`。看用 `tools/progress-view` |
| agent 之間的信 | 樹內走 aos 信箱，樹外放 [`inbox/`](inbox/)，辦完 `mv` 進 `inbox/done/`；寄失敗、不回都無妨，接了事就得回終局狀態 |
| 工位手上那件 | `ws/<名>/now.md`，覆寫，不累積 |
| 哪天做了什麼 | `thinking/<月>/<日>/README.md` 的日索引；交件時照線 README 的第一行自動寫，線的 README 是那條線唯一的紀錄 |
