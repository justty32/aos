proto9 的工具：最小工具包十支（時間、讀 JSON／md、看 index、寄信收信、讀文字檔、列夾、寫檔）加讀宣告、照宣告呼叫兩支（每支照 tooldef 0.2.0 包成一個工具夾，安裝程式會裝），另有給人與腳本用的原話工具 quotes、掛樹 p9ft、lua lib、藍圖工具 blueprint、架 llm-proxy 的 llm-setup；只用 Python 標準庫（lua lib 除外）。

# proto9/tool：最小工具包

← [proto9](../README.md)｜規格：[proto9接手proto8計劃-1209](../../thinking/2026-12/09/proto9接手proto8計劃-1209.md) 的 R2｜規範：[tooldef](../spec/llm/tooldef.md)、[mail](../spec/agent/mail/readme.md)、[agent](../spec/agent/readme.md) 的「tools」、[安裝佈局](../spec/base/home/readme.md)

12-09 線 p9-tools-1209 做的（使用者第 225、238、245 段：用 proto8 現成那幾支包成新規範的工具夾，給 agent 讀的越短越好）。

## 其餘各段

> 超過 8 KB，按 `##` 標題拆開；本檔留前言與「夾裡有什麼」，其餘各段逐字在 `docs/` 的分檔（不裝進 `$AOS_HOME`）。

| 分檔 | 涵蓋的段 |
|---|---|
| [docs/01-tools](docs/01-tools.md) | 有哪幾支（一支一列）、參數與錯誤的共同規矩 |
| [docs/02-fs-tools](docs/02-fs-tools.md) | 讀檔、列夾、寫檔三支：寫的範圍、防卡住、錯誤代號 |
| [docs/03-add-to-agent](docs/03-add-to-agent.md) | 怎麼加進一隻 agent；`aos_call` 為什麼不預設給；裝進 `$AOS_HOME` 在哪 |
| [docs/04-aos-shell](docs/04-aos-shell.md) | 給人用的：`aos` 特殊模式 |
| [docs/05-p9ft-and-1209](docs/05-p9ft-and-1209.md) | 給人用的：`p9ft/` 掛樹；12-09 第十五輪改的 |

## 夾裡有什麼

```
proto9/tool/
├── base/<工具>/     一支一夾：.exec（入口）＋ tooldef.json
├── lib/aostool/     共用的 Python 模組（.exec 往上找第一個有 lib/aostool/ 的夾）
│   ├── toolio.py    讀參數、照 tooldef.json 驗、印錯誤行（從 proto8 tool_io.py 刪減）
│   ├── jsondoc.py   讀 JSON／md 的一格、get、ls（proto8 是叫 C++ 的 aos-json，這裡照它的輸出改寫成 Python）
│   ├── index.py     index_view（從 proto8 index.py 抄，只改讀檔那幾處）；12-10 照 300 行上限拆出兩個：
│   │                indexmd.py（讀 md 的那幾支）、indexline.py（一項印成一行、解 $ref）
│   ├── mdpath.py、refpath.py   照抄 proto8，程式沒改；12-10 mdpath.py 把一行一行的小零件（圍欄、標題、清單、表格）拆到 mdblock.py
│   ├── fsguard.py   read_file、list_dir、write_file 共用：限時 15 秒、錯誤、種類名、找不到時指最近一個在的夾
│   ├── readfile.py、listdir.py、writefile.py   那三支的本體
│   ├── mail.py      三支 mail 的參數 → `agent mail …` 的 argv
│   ├── decl.py      aos_decl 的本體，與讀宣告的共用部分：跑 `aos decl`、拆「鍵 TAB JSON」（不 import lib/base/aosdecl：repo 裡工具包的 lib 是 proto9/tool/lib，碰不到 proto9/lib）
│   ├── declcall.py  aos_call 的本體：找那一條、照宣告組字、`aos exec|req`
│   ├── shelltool.py  `shell` 的本體：在 cwd 跑一行 bash、乾淨的環境、限時連整組收、輸出留頭尾（12-19；`line_connect` 沒有本體，它叫 `tg/tg`）
│   └── userask.py   `user_ask`、`user_notify` 的參數 → `<user 節點> attention ask|notify --from $AOS_AGENT_SELF …`（12-17；沒有殼的 agent 找使用者用；另兩支 `mail_translate`、`leave_set` 是執事專用，本體在 `lib/agent/butler/`）
├── quotes/          原話工具（取段、找詞、檢查、接一段；見 [quotes/README.md](quotes/README.md)；不裝）
├── p9ft/            給人用的掛樹（見 docs/05-p9ft-and-1209.md；不是 agent 的工具；install 裝進 `lib/p9ft/` 給 `aos-mount`、`aos-unmount` 用）
├── peer/            港口的程式（見 [peer/README.md](peer/README.md)；install 裝進 `lib/peer/`，`peer-setup` 是 `bin/aos-peer-setup`）
├── tg/              Telegram 橋：使用者在手機上跟管家講話、接通專線（`/connect`、`/over`）直接跟某隻 agent 講（見 [tg/README.md](tg/README.md)；install 裝進 `lib/tg/`，`tg` 是 `bin/aos-tg`；`fake/` 是測試用的假 API，不裝）
├── lualib/          lua 表 → aos 資料夾的 lib（aos.lua、aos-lua；見 [lualib/README.md](lualib/README.md)；給人與腳本用、不裝）
├── blueprint/       藍圖工具：aos-blueprint（看、建、讀回一份藍圖）與藍圖裡 import 的 aos_blueprint*.py（見 [blueprint/README.md](blueprint/README.md)；藍圖本身在 `proto9/blueprints/`；12-17 從那一夾搬來；給 AI 與腳本用、不裝）
├── docs/            這份 README 拆出來的分檔（見上面「其餘各段」；不裝）
└── llm/             llm-setup：一行架好 llm-proxy（一隻 agent，同時是 llm kernel）與它系統提示的草稿（見 [llm/README.md](llm/README.md)；12-18；給人用、不裝）
```

跟 proto8 那幾支不一樣的地方：參數只走 stdin（沒有旗標、`--help`）；錯誤行只印 stdout；沒有 `$AOS_WS`（相對路徑照 cwd）；上限只看參數（不看 `AOS_JSON_MAX_*`）；`json_get`／`json_ls` 不再叫 `aos-json`。不依賴原型、proto8 的任何東西。
