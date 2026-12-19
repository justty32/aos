spec-zh 改成「英文為正、haiku 產中文」的施工紀錄：規矩改了哪裡、工具 wf/tools/spec-zh 怎麼用、10 頁抽驗的結果與留了哪幾頁。

# spec-zh-1219：中文規範改由 haiku 產

依據：他 12-19 晚「英文為正、haiku 產中文」（token-cost-1219 第三題的裁決）。線 spec-zh-1219，opus 帶、sonnet 寫工具與審稿、haiku 翻。

## 規矩（改了的地方）

- 只改英文 `proto9/spec/`。中文頁用 `wf/tools/spec-zh gen <英文頁>`（或 `--since <commit>`）產，不手改。唯一手寫的是 `proto9/spec-zh/readme.md`（最上層，說這棵樹是什麼、列 `.gen`）。
- 標記用旁邊一份紀錄，不動頁面本身：`proto9/spec-zh/.gen`，一頁一列「頁、英文檔的 blob、commit（英文檔還沒 commit 時後面帶 +）、日期」。檢查器本來就認點開頭的檔，不用改檢查器；`--same-as` 照舊。
- 改了：`proto9/spec/readme.md`、`proto9/spec/spec/structure-run.md`（中文頁用工具重產）、`proto9/spec-zh/readme.md`、`proto9/README.md`、`AGENTS.md` 一行、`wf/workflows/dispatch/aos-teams/10-交件檔.md` 的 spec 那列。`decl.json` 照舊只在英文樹。

## 工具

`wf/tools/spec-zh`：`gen`（翻、查、寫、記、跑成對檢查）、`gen --out DIR`（試翻到別處）、`adopt DIR`（把試翻過的收進來）、`check DIR`、`status`（哪些頁過期、哪些還是手寫）、`prompt`。叫法是 `claude -p --model haiku`、`CLAUDE_CONFIG_DIR=~/.claude-alt`、在 repo 外的暫存夾跑、清掉 `AOS_*`、不給工具。系統提示與詞表在 `wf/tools/spec_zh_system.md`（英文，給模型看）。

翻完先自動修（程式碼區塊照英文放回、改掉的反引號片段放回、反引號外的 `aos-spec/` 換成 `aos規範/`），再查：標題層級、連結、程式碼區塊逐位元組、反引號片段、每一行的種類（第一行還是那句話、標題、← 行、表格、清單）、第一行要中文開頭、不能留 4 個字以上的英文、不能有簡體字與「計時器、日誌、程序」、引用的標題要用樹裡已有的譯法。不過就帶原因重翻一次，還不過就不寫、留在暫存的 rejected/。

## 抽驗（10 頁）

挑了 10 頁（不碰 agent/eca 與 decl 頁），每頁 haiku 新翻一份，兩隻 sonnet 各審 5 頁：照英文比新的與手寫的意思對不對。前兩輪抓到的問題（標題與 ← 行跑到第一行前面、第一行留英文、計時器、引用標題譯錯、一處把 added 譯成擱著）都加成了自動檢查或提示，再整批重翻；下表是最後一輪。

| 頁 | 新的錯（意思/漏/多/用詞） | 手寫的錯 | 判 |
|---|---|---|---|
| proc/hook/impl.md | 0/0/0/0 | 0 | 一樣 |
| llm/tooldef.md | 0/0/0/0 | 4（過期：英文改了沒跟） | 新的好 |
| other/peer/readme.md | 0/0/0/0 | 多 1 | 一樣 |
| base/home/main.md | 0/0/1/2 | 0 | 手寫稍好 |
| proc/kernel/exec.md | 0/0/0/1 | 0 | 一樣 |
| agent/attention/main-user.md | 0/0/0/1 | 用詞 2 | 一樣 |
| agent/mail/main/event.md | 0/0/0/2 | 0 | 一樣（手寫稍順） |
| proc/log.md | 0/0/0/0 | 多 2 | 一樣，新的稍好 |
| webchat/main-send.md | 0/0/0/4（「返碼」三次） | 用詞 2 | 意思一樣、用詞較差 |
| llm/kernel/queue.md | 0/0/0/2 | 用詞 2 | 一樣 |

- 最後一輪：新的 10 頁意思錯 0、漏 0，多 1（home/main 多了一個「要」）；用詞小問題 12 處。手寫的有 1 頁過期（4 處）、多 3、用詞 6。讀起來手寫的多半順一點（審稿給 4～5 分，新的 3.5～5 分）。
- 留下：新的比手寫好或一樣的 8 頁收進 spec-zh（記在 `.gen`）；home/main 與 main-send 留手寫，因為新的較差。加上規矩改動重產的 structure-run.md，現在 209 頁裡 9 頁是工具產的。
- haiku 的錢（CLI 回報的 total_cost_usd）：最後一輪 10 頁 $0.044，一頁約 $0.004；連前面幾輪與試跑全部約 $0.14。一頁常要 2 次（最後一輪約一半第一次沒過檢查，帶原因重翻多半就過，10 頁裡 1 頁要再跑一次 gen）。

## 還開著的

- haiku 的用詞會飄（紀錄 vs log、呼叫的人 vs 叫的人、子命令），檢查只抓得到列進禁字的。要更像手寫，可以換 sonnet 翻（一頁大概貴幾倍，仍是幾分錢），要他裁。
- 其餘 199 頁還是手寫的；照規矩，英文動到哪頁才重產哪頁，不整批重產。

## 12-19 夜：預設改 sol

他說「乾脆上fsm sol好了」：`wf/tools/spec-zh` 預設改走活的 llm-proxy 的 `llm call --model sol --effort low`（`--model sol-high` 或 `--effort` 可調；`SPEC_ZH_PROXY`、`SPEC_ZH_FROM` 可換路徑），`--model haiku|sonnet` 仍走 Claude CLI、行為不變。重試帶原因與確定性檢查沒動。
