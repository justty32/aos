這份是 decl-require-1220 給 fable、astra 的簡報上半：他要的、現在有的、原話指到的既有東西（12-20 opus 帶三個 sonnet 收，只收事實不提設計）。

# decl-require-1220 / brief（上）

← [README](README.md)｜下半 [brief-2](brief-2.md)（距離、邊界、照前例定的、未決題）｜原話 [words](words.md)、[第 727 段](../../../quotes/aos-原話/第725段起.md)

路徑從 repo 根算。先讀原話全文，短。

## 0. 綁住這一輪的

- 大方向是他的（AGENTS.md 鐵律 5）；C、Unix、plan9 有前例的自己定，不問他（`wf/workflows/common/user.md:21`）。
- 12-19 的 .decl 裁決（`thinking/2026-12/19/think-1219/README.md:21-37`）：基礎操作仍是 plan9 那幾個；include＝宣稱，像 C，沒做到自己承擔；改意思＝開新版號，要帶就一律 `<名字>-x.y.z`；`.iface` 退場；`$lua` 第一版不做；「.decl保持小巧簡潔，如同C .h」。這次他說「我覺得decl那塊也不需要這麼麻煩」，哪些裁決被新格式取代、哪些還在，見 brief-2 §4。
- decl v1 第 6～8 步（portable 標記、其他領域搬成介面、從宣告產生 help）還等他點頭（`wf/progress/doing-spec.json` decl-v1）。

## 1. 他要的（照原話，不加料）

- 像 C++ requires／concept：一串敘述，滿足了就是那個東西，不管背後是啥。
- 敘述＝shell 指令。一條是「aos inst obj 格式」或直接一個 argv 陣列。
- `decl.json` ＝ `{envs:{}, requires:[]}`，「應該也只需要這個」。
- 保留字：`AOS_OBJ`（被描述的物件，一定要有）、`AOS_SPEC`（spec 本身所在）。`envs` 沒寫就只有這兩個；兩個都能被 `envs` 蓋掉。
- 所有字串可以寫成字串陣列，自動串起來；建議都拆成 `[]string`。
- 能用 directive。
- 不建議在敘述裡寫 stdin／stdout／stderr 的具體輸入輸出格式（不然每條很龐大）。
- 不認得的 key 隨意加，例 `_note`。

## 2. 現在的 .decl（v1，12-19 裝、12-20 換版後驗過）

- 規範 6 頁約 40 KB：`proto9/spec/base/decl.md`、`decl-fields.md`、`decl-include.md`、`decl-detail.md`、`cmd/decl.md`、`cmd/decl-check.md`。
- 形狀：`{decl:1, calls:{鍵:條}, include:[], from, version, spec}`。頂層 6 個 key（必填 `decl`、`calls`）。不認得的 key 忽略（`decl.md:51`）。
- 一條 call 有 12 個欄位（help、usage、args、stdin、stdout、exit、changes、needs、cost、example、spec、name）；`args` 每項 10 個 key；stdin／stdout 5 個 key。
- 鍵的第一個字 8 種（exec、req、六個操作）加單獨的 `.`；`<名>` 配任一字；最長前綴優先。
- include：位址 4 種（`/`、`$AOS_HOME/`、`aos-spec/`、相對），可帶 `at` 掛載；衝突、找不到、繞圈各有規則。
- 位置：`X/.decl` 是檔或夾（夾裡每個 `*.json` 一份）。規範樹裡手寫的 `decl.json` 只有 4 份共 3.6 KB：`base/req`、`base/ext`、`proc`、`agent/timer`；後三份 include `aos-spec/base/req`。
- `aos decl X` 只讀檔不叫 X。`--claims` 列 include 鏈。`--check` 當連結器：拿 usage／help 去問 X 的 `help`（req 條要 X 在跑）、操作鍵只看元表檔在不在；發現 5 種（mismatch、not declared、skipped、unresolved、clash），退出碼 0／1／2／126／127。
- 程式：讀取庫 `proto9/lib/base/aosdecl*.py` 9 檔 914 行；命令 `proto9/lib/base/cmd/aosdecl*.py` 5 檔 399 行。
- 讀 `calls` 的人：`aos call`（選 exec 或 req 側，`aoscall.py`）、`aos cost`（`cost` 欄，`aoscost.py:50-67`）、`aos help`（X 不收請求時從 .decl 讀，`aoshelpobj.py`）、timer（usage／help 從 decl.json 來，`lib/agent/timer/timerdecl.py`）。寫 `.decl` 的人：`proclib.py:138-146`、`agentdecl.py`、kernel，經 `aosdeclw.py`。
- 12-19 拿 timer 試精簡：70 條規則，留規範 49、搬 impl.md 8、拆兩半 5、形狀進 decl.json 8；要守的規範只少 6%（`thinking/2026-12/19/decl-v1-1219/README.md:40-58`，全表 `timer-rules-main.md`、`timer-rules-detail.md`）。

## 3. 原話指到的、已經有的

- **aos inst obj**：proto8 的 inst 單子，proto9 沒沿用。是 JSON 物件，`aos-exec` 的 `run_inst` 認 17 個 key、其餘忽略：`argv`（必填）、`cwd`、`envs`（疊在現有環境上）、`stdin`／`stdout`／`stderr`（檔路徑）、三種 append／merge、`timeout_ms`、`timeout_cycles`、`grace_ms`、`envs_clear`、三種 mkdir、`id`（`proto8/cpp/aos-exec/docs/03-環境變數.md:19-34`）。proto8 刻意沒有 aos-inst 命令列，它是 C 庫（`proto8/docs/NORMS.md:29`）。他的 `envs` 這個名字就是從這來的。
- **directive**：proto8 的 `$env`、`$ref`（修飾 `$path`、`$prefix`），規定在 `proto8/docs/NORMS/06-基礎設施-命令列與指示詞.md`（N-45）與兩個分檔；C++ 實作 `proto8/cpp/aos-directive`。`$ref` 陣列：全物件合 key、全陣列接起來。`$path` 拼字串補一個 `/`。proto9 的規範沒有 directive；`proto9/tool/lib/aostool/refpath.py` 照抄了 proto8 的位址解析，只給 index 工具用。wf 另有 `$fmt`（`wf/workflows/common/data-files-fmt.md:14`），明寫跟 aos 的不混用。proto9 另有一種：登記程式的 argv 裡整個字是 `$AOS_xxx` 或 `$AOS_xxx/…` 時，每次跑時換值（`proto9/spec/base/req/later.md:22-33`），不是 JSON 物件。
- **字串寫成陣列**：wf 的慣例（`wf/workflows/common/data-files.md:23`，他 12-16），一句一個元素；沒寫用什麼接，也沒有程式把它串回來。
- **AOS_OBJ**：有。跑元表時加進環境：找到元表那個夾的絕對路徑，不解連結（`proto9/spec/base/main-detail.md:98`）；跑一般執行檔時把繼承來的拿掉（同檔 104）；kernel `--env` 不准設（`proto9/lib/proc/kernel/kernenv.py:8`）；給 agent／模型前拿掉（agent-src、llm-kernel 等 7 處）。
- **AOS_SPEC**：沒有，全 repo 只在原話裡。最接近的是 decl.json 頂層與每條的 `spec` 欄（JSON 欄位，不是環境變數）與 `aos-spec/` 位址前綴（找 `AOS_IFACE_DEFS`、再找 `$AOS_HOME/iface/`）。
