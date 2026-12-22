`aos.lua` 每個函式的說明。

← [README](../README.md)

## 每個函式

內容（放在 `aos.dir` 裡、`a:add` 的第二個參數）：

| 寫法 | 寫出來的 | 說明 |
|---|---|---|
| `"文字"` | 一般檔，0644 | 位元組照給的寫，**不自動補結尾換行**（要換行自己寫 `\n`）；可以有 NUL、任意位元組 |
| `aos.file "文字"`、`aos.file{ text=…, mode="0600" }` | 一般檔 | mode 是八進位字串（`"600"`、`"0644"`），最多 `0777`；給數字拒絕（lua 沒有八進位字面值，`0644` 會變成十進位 644） |
| `aos.exec "#!…"`、`aos.exec{ text=…, mode=… }` | 可執行檔，預設 0755 | |
| `aos.cmd "一行 sh"` | `#!/bin/sh` + `exec 一行 "$@"`，0755 | 字串照抄進 sh（裡面的引號自己負責）；不准換行 |
| `aos.cmd{ "prog", "參數", … }` | 同上 | 每個字各自加單引號，空白、引號、`$` 都原樣傳給 prog |
| `aos.link "目標"` | 符號連結 | 目標照寫，不解析、不檢查在不在 |
| `aos.copy "路徑"` | 抄一個現成的檔或夾 | `cp -R -H -p`：保留模式（含可執行位）與時間；**來源本身是連結就跟過去**抄它指的東西；**夾裡的連結原樣保留**（目標字串不改）。相對路徑從 `aos.here` 算（`aos-lua` 設成那支 .lua 所在的夾），沒有就從目前的夾；在 `aos.copy` 被叫的當下定。來源不在，build 時報錯 |
| `aos.dir{…}` 或普通表 | 子夾 | |
| `aos.meta{…}`（不給名字，放在表的陣列部分） | `meta.json`（那個物件） | 照擴充通用規範第 5 條：每一級的 meta 預設就是那一級夾裡的 meta.json，不另寫 `.aosm`（12-14 晚起；之前會多寫一份 `{"meta": "meta.json"}` 的 `.aosm`） |
| `aos.tool{…}`（不給名字就用工具名當夾名） | 工具夾 | 見下 |

函式：

- **`aos.dir(t)`**：把一張表變成夾。鍵＝檔名，值＝上表的內容；陣列部分只收 `aos.meta`、`aos.tool`。回傳的夾有方法 `d:add(路徑, 內容)`（路徑用 `/` 分段，缺的夾自動建，撞名或穿過一個檔就報錯；回傳 d，可以接著串）、`d:get(路徑)`。
- **`aos.tool{ name, description, input, exec }`**：tooldef 第 1 條的工具夾：`.exec` ＋ `tooldef.json`（`{"name","description","inputSchema"}`）。name 只收英文字母、數字、`_`、`-`，1～64 字；description 省略＝空字串；input 省略＝`{"type": "object", "properties": {}}`；exec 見「.exec 的幾種寫法」。
- **`aos.meta(t)`**：見上表。t 是 meta.json 的物件（例如 `{ ext = { "agent" } }`）。
- **`aos.agent{ name, system, llm, tools, hooks, llm_timeout, domains, ext, runtime }`**：agent・原始碼規範第 4、7 條的原始碼夾：
  - `.exec`：runtime 字面上在 `$AOS_HOME` 底下（預設 `$AOS_HOME/lib/agent`）→ 一支小 sh 程式（內容跟 python `aos_mt.stub_text` 一樣），`meta.json` 是 `{"ext": domains, "mapping": {".exec": "$AOS_HOME/lib/agent/agent-src"}}`；runtime 給 `$AOS_HOME` 之外的絕對路徑 → 連到 `<runtime>/agent-src` 的絕對連結、沒有 mapping（這種夾搬不動）。domains 預設 `{"agent"}`，要 kernel 就寫 `{"agent","kernel"}`。
  - `ext` 給了才寫 `agent/meta.json` `{"ext": ext}`（沒寫＝不帶任何 agent 擴充，規範「列了的才帶」）。
  - `system` → `agent/system.md`（照給的位元組）；`llm` → `agent/llm` 一行；`llm_timeout`（正數）→ `agent/llm-timeout` 一行。
  - `tools`：陣列項是 `aos.tool{…}`（夾名＝工具名）或一個路徑字串（名字取最後一段）；鍵值項 `名 = aos.tool/路徑/aos.link/aos.copy…`。這裡的字串是路徑，不是檔案內容。路徑字面上在 `$AOS_HOME` 底下（絕對路徑，或寫成 `$AOS_HOME/…`；不含 `.`、`..`、`//`，只用英數與 `._/+@%-`）→ 寫成一支小 sh 程式（內容跟 `aos_mt.file_stub_text` 一樣）；是夾（`AOS_HOME` 有設時看磁碟；看不到就當 `tool/` 開頭的是夾）用夾的寫法（`tooldef` 印它的 tooldef.json）。其他路徑照舊是連結。要連結就用 `aos.link`。
  - `hooks = { 事件 = { notify = { 名 = 程式 }, blockable = { … } } }` → `agent/hooks/<事件>/<notify|blockable>/<名>`；程式是 `aos.exec`/`aos.cmd`/`aos.copy`/`aos.link`；值是字串＝路徑（現成的 hook，例如 `$AOS_HOME/lib/agent/mail/mail_notify`），規則同 tools：在 `$AOS_HOME` 底下寫成小程式（一律程式的寫法），其他路徑是連結；陣列項只收字串，名字取最後一段。
  - `runtime`：見「規則」。回傳的仍是一個夾，可以再 `a:add("agent/x", …)`。
- **`aos.runtime{ runtime = … }`**：照 agent 的規則算出 runtime 的路徑（絕對路徑；給例子用來拼 `../llm/fake-llm` 之類的路徑）。
- **`aos.build(t, 路徑[, { force = true }])`**：真的寫出來，回傳路徑；見「規則」。
- **`aos.show(t)`**：不寫任何東西，回傳樹的文字（不自己印）：一行一項「路徑 TAB 種類 TAB 大小（位元組）或連結目標或抄的來源」，種類是 `dir`、`file`、`exec`（有任何 x 位）、`link`、`copy`；檔案模式不是 0644／0755 時多第四欄（`0600`）。順序固定：深度優先、同一夾裡照名字的位元組排。包含 build 會放的標記檔。`aos-lua --show` 下 `aos.build` 印 `# aos.build <路徑> (--show: nothing written)` 加這份樹。
- **`aos.json(v)`**：一行 JSON（見「規則」）；`aos.array(t)`、`aos.object(t)` 標明陣列／物件，`aos.null` 是 null。
- `aos.quote(s)`：給 sh 的單引號字串（lib 自己用的那支）。`aos.flatten(t)`：寫出來的清單（show 與 build 共用）。
