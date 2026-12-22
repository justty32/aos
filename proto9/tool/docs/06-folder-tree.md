proto9/tool 夾裡有什麼：各子夾與 `lib/aos_tool/` 各檔的清單，以及跟 proto8 不一樣的地方。

← [README](../README.md)

## 夾裡有什麼

```
proto9/tool/
├── base/<工具>/     一支一夾：.exec（入口）＋ tooldef.json
├── lib/aos_tool/     共用的 Python 模組（.exec 往上找第一個有 lib/aos_tool/ 的夾）
│   ├── toolio.py    讀參數、照 tooldef.json 驗、印錯誤行（從 proto8 tool_io.py 刪減）
│   ├── jsondoc.py   讀 JSON／md 的一格、get、ls（proto8 是叫 C++ 的 aos-json，這裡照它的輸出改寫成 Python）
│   ├── index.py     index_view（從 proto8 index.py 抄，只改讀檔那幾處）；12-10 照 300 行上限拆出兩個：
│   │                indexmd.py（讀 md 的那幾支）、indexline.py（一項印成一行、解 $ref）
│   ├── mdpath.py、refpath.py   照抄 proto8，程式沒改；12-10 mdpath.py 把一行一行的小零件（圍欄、標題、清單、表格）拆到 mdblock.py
│   ├── fsguard.py   read_file、list_dir、write_file 共用：限時 15 秒、錯誤、種類名、找不到時指最近一個在的夾
│   ├── readfile.py、listdir.py、writefile.py   那三支的本體
│   ├── mail.py      三支 mail 的參數 → `agent mail …` 的 argv
│   ├── shelltool.py  `shell` 的本體：在 cwd 跑一行 bash、乾淨的環境、限時連整組收、輸出留頭尾（12-19）
│   └── userask.py   `user_ask`、`user_notify` 的參數 → `<user 節點> attention ask|notify --from $AOS_AGENT_SELF …`（12-17；沒有殼的 agent 找使用者用；另兩支 `mail_translate`、`leave_set` 是執事專用，本體在 `lib/agent/butler/`）
├── quotes/          原話工具（取段、找詞、檢查、接一段；見 [quotes/README.md](../quotes/README.md)；不裝）
├── p9ft/            給人用的掛樹（見 docs/05-p9ft-and-1209.md；不是 agent 的工具；install 裝進 `lib/p9ft/` 給 `aos-mount`、`aos-unmount` 用）
├── peer/            港口的程式（見 [peer/README.md](../peer/README.md)；install 裝進 `lib/peer/`，`peer-setup` 是 `bin/aos-peer-setup`）
├── lualib/          lua 表 → aos 資料夾的 lib（aos.lua 與它的 aos_agent.lua、aos_build.lua、aos-lua；見 [lualib/README.md](../lualib/README.md)；給人與腳本用、不裝）
├── blueprint/       藍圖工具：aos-blueprint（看、建、拿掉、讀回一份藍圖）與藍圖裡 import 的 aos_blueprint*.py（見 [blueprint/README.md](../blueprint/README.md)；藍圖本身在 `proto9/blueprints/`；12-17 從那一夾搬來；給 AI 與腳本用、不裝）
├── docs/            這份 README 拆出來的分檔（見上面「其餘各段」；不裝）
└── llm/             llm-setup：一行架好 llm-proxy（一隻 agent，同時是 llm kernel）與它系統提示的草稿（見 [llm/README.md](../llm/README.md)；12-18；給人用、不裝）
```

跟 proto8 那幾支不一樣的地方：參數只走 stdin（沒有旗標、`--help`）；錯誤行只印 stdout；沒有 `$AOS_WS`（相對路徑照 cwd）；上限只看參數（不看 `AOS_JSON_MAX_*`）；`json_get`／`json_ls` 不再叫 `aos-json`。不依賴原型、proto8 的任何東西。
