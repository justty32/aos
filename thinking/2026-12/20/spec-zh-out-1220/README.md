spec-zh-out-1220：thinking/ 底下的 README（線、日索引、月索引）改算一般頁 8 KB；中文規範頁 proto9/spec-zh/ 出 repo（不追蹤、忽略，硬碟上的留著），要時 `wf/tools/spec-zh sync` 產生與同步；剩幾份超大小的舊檔沒拆。

## 1. thinking/ 的 README 8 KB

他 12-20 裁：線的 README、日索引、月索引算一般給人看的頁，8 KB，不是 README 的 4 KB；別處入口 README 仍 4 KB。

- `wf/tools/end_check_rules.py` 的 `md_cap()`：`thinking/` 底下的 README 用 8 KB（hand-in 共用這個函式，沒有自己的一份）。
- 規矩文字：STRUCTURE/02 觸發 A 第 1 款、aos-teams/10 交件檔表、工位 keep 與 impl 的 README。
- 現況：`thinking/2026-12/README.md`（約 9.9 KB）與 `thinking/2026-12/20/README.md`（約 9.5 KB）連 8 KB 都超，沒在這條線拆。

## 2. 中文規範頁出 repo

他 12-20：「中文頁確實可以先不進repo沒問題，我大部份時候也是問agent，但當我需要時，必須做產生與同步。」

- `proto9/spec-zh/` 的 206 個檔從 git 拿掉（工作樹上的留著），`.gitignore` 加 `/proto9/spec-zh/`；紀錄檔 `.gen` 本來就在那夾裡，跟著不進 git。
  commit-request 的 `--rm` 要檔不在工作樹，所以交件那幾秒把夾改名移開、交完改回來，內容沒動。
- `wf/tools/spec-zh`：
  - 新的 `sync`：整棵同步。產缺的頁、過時的工具產頁、過時的手寫頁；英文已刪的中文頁就刪。
  - `gen`、`sync` 加 `--dry-run`：只列要產、要刪的，不叫模型、不寫檔。
  - 手寫頁沒有 `.gen` 列：拿 git 歷史裡最後一次新增或改那頁的 commit 當基準，那時的英文跟現在不同就算過時。刪檔的 commit 不算，所以這次拿掉不會讓全部變過時。
  - `status` 分六類列出。
  - 新檔 `spec_zh_sync.py`：分類與計畫。
- 標題對照 bug 修了：過時的頁以前拿現在的英文標題照位置配舊中文標題，改了名的標題會留舊字。現在改拿那頁中文當初對的英文（`.gen` 記的 blob，或手寫頁基準 commit 的英文）來配；拿不到那頁就不用。
  用暫存的兩棵樹試過：英文「Old name」改成「New name」，以前得到 New name→舊名，現在是 Old name→舊名。
- 拿掉要成對的檢查：
  - `end-check` 的 spec/spec-zh 成對與 `--same-as`；`end_check_rules.py` 的 ZH、`check_pairs`。
  - `hand-in` 只對 `proto9/spec` 跑 spec 檢查器。
  - repo-check 本來就沒查這個。
  - spec 檢查器的 `--same-as` 是通用選項，留著；`spec-zh` 產完自己還用它驗結構。
- 規矩：
  - 改了 AGENTS.md 開頭、改規範那條、end-check 那條。
  - 也改了 STRUCTURE/02、aos-teams/10、keep 與 impl 工位 README、proto9/README.md、`proto9/spec/readme.md`、`spec/structure-run.md`。
  - `proto9/tool/llm`、`proto9/tool/peer` 的 README 和 `spec/concept.md` 原本連到中文頁，改連英文頁。
  - decl-fit0-1220/wave1.md 拿掉「每批完窗口跑 spec-zh gen」。
- 驗（都不叫模型）：
  - `spec-zh status`：204 頁，工具產的 48 頁最新、11 頁過時；手寫的 96 頁最新、49 頁過時；缺 0、孤兒 0。
  - `sync --dry-run`：要產 60 頁、要刪 0 頁。
  - 也跑了 `gen --dry-run`、`prompt`。
  - end-check 對改到的檔：只剩三份本來就超的。

## 留著的

- 超大小、沒拆（本來就超，這次只改了一句，檔都變小）：
  - `proto9/tool/llm/README.md` 6.1 KB、`proto9/tool/peer/README.md` 7.6 KB（上限 4 KB）。
  - `thinking/2026-12/20/decl-fit0-1220/wave1.md` 9.0 KB（上限 8 KB）。
  - `thinking/2026-12/README.md`、`thinking/2026-12/20/README.md` 約 9.5～9.9 KB。
- 進度 decl-all 的 what 與 next 還寫「窗口跑 spec-zh gen」；那是共用條目，沒動。
- HANDOFF、`wf/ws/main/now.md` 的「spec-zh 出 repo」待辦是窗口的檔，沒動。
- 中文頁實際重產沒跑：要時他打 `wf/tools/spec-zh sync`。
