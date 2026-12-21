blueprint-gaps-1221：藍圖補上拆除（`aos-blueprint destroy`）、任務參數（`--var name=value`）、接線（信、目標、鐘）與測試；走正統規劃流程（sonnet 收、opus 匯總、fable 設計與審兩輪、Argon 審、opus 採納表）；sonnet 與 sol4 施工。

# blueprint-gaps-1221：藍圖的拆除、任務參數、接線、測試

← [12-21](../README.md)

依據：他 12-20 約 13:45「點子清單能派就派，剩下都按推薦，portable就用檢查。」（名字按推薦：`aos-blueprint destroy`、`--var name=value`；先後 portable → updatable → 藍圖）；12-21 說能派的派出去。進度條目 `blueprint-gaps`。

## 結論

1. `aos-blueprint destroy` 只拆藍圖列出的、符合藍圖且底下空的 proc，先拆葉子。一隻都沒留下，且原始碼夾跟藍圖會寫的一樣，才刪原始碼夾。再跑只印 `not there`。用 `--var name=value` 傳參數，藍圖用 `var("name")` 讀；三份範例改用 `--var work=`。`proc(mail=, goal=)` 只在 `build` 新起那隻時各寄一次、設一次，原本就在的不送。`src(timers=)` 寫原始碼夾的 `agent/timer/timers.json`。
2. 新起的 proc 要等它答得出才送第一個請求。12-21 在暫存夾實測，`kernel exec` 一回來就送 `ext add`，得到 exit 127。施工時 `blueprint-tree` 第 2 次跑因為新起的 kernel 還不答 `kernel ls -j` 而失敗；補上等待 `ext ls`／`kernel ls -j` 後，連跑 5 次全過。
3. 新測試 `blueprint-cli` 28 項、`blueprint-tree` 63 項（自己起根，不叫模型）；`blueprint-link` 5 項照過。全套 `proto9/test/run`：HEAD 只疊本線的檔 2449 過、32 不過，疊整個工作樹（含別線未交）2590 過、43 不過；不過的全在 fit／fit-test（decl 在負載下 2 秒逾時，與別線未交的 spec），本線的全過。
4. 兩個名字還要他點頭：讀 `--var` 的 `var()`（也可把 `--var` 注入成藍圖檔的全域變數），以及 `destroy` 的 `not there`（也可用 `gone` 或不印）。照做了，沒當成已核准。
5. 沒做：拆時不撤回留下那隻的 `ext_add`，`destroy` 沒有預覽。`build` 不留紀錄；手起的 proc 若 id、target、cwd、env 名都相同，分不出來，會被拆。沒做逐隻 `timer add`、`say`、`reply_to`；讀回看不出綁到哪個 kernel（等 kernel 一族）。`team.py` 的 eca 那段要 Claude Code，沒實跑；也沒在全新電腦走過。
6. 兩支新 harness 還沒登記：`test/run` 在 agent-clear-1221 手上。它交了之後補：`test/run` 的 HARNESSES 在 `('blueprint-link', 'base/blueprint-link.sh'),` 後加 `('blueprint-cli', 'base/blueprint-cli.sh'), ('blueprint-tree', 'base/blueprint-tree.sh'),`；`test/README.md` 在 blueprint-link 那列後各加一列。
7. sol4 做了四件小事（新起 proc 的等待擴到 `ext ls`／`kernel ls -j`、壓短 collect-code、改 docs/02 一段、寫本檔），一次就對，改的範圍守得住；大段施工仍是 sonnet。

## 各檔

| 檔 | 一句話 |
|---|---|
| [collect-code](collect-code.md) | 藍圖工具現在的程式（資料模型、show／build、沒有紀錄、測試的寫法） |
| [collect-reqs](collect-reqs.md) | aos 現有能拆、寄信、設鐘、給目標的請求 |
| [01-summary](01-summary.md) | opus 給 fable 的匯總與四題 |
| [02-design](02-design.md) | fable 的設計 |
| [03-plan](03-plan.md) | opus 的實作計畫（fable 審兩輪後同意） |
| [04-adoption](04-adoption.md) | Argon 意見的採納表，加暫存夾實測 |
| [05-argon](05-argon.md) | Argon 的原文 |
| [06-argon-b](06-argon-b.md) | Argon 原文的 (B) 提案 |
