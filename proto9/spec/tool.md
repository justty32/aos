tool 規範：agent 的工具基於介面——一份 tool 介面說什麼算一支工具（叫得動＋旁邊一份 MCP 形狀的 JSON 描述），參數是一個 JSON 物件、用 JSON Schema 描述與驗證；agent 只給模型看合介面的工具，叫之前先驗參數（12-06 晚，線 tool-iface-1206）。

# tool 規範

← [proto9 規範](README.md)｜介面怎麼判：[iface.md](iface.md)｜設計報告：[agent-tool基於介面-1206](../../proto8/thinking/2026-12/06/agent-tool基於介面-1206.md)（fable）

**一句話：`tools/` 裡每個工具＝一個叫得動的東西 `NAME`，加上旁邊一份 `NAME.json`（`name`、`description`、`inputSchema`，形狀照 MCP 的 tool）；合 tool 介面（[`proto9/iface/tool`](../iface/tool)）的才是工具。agent 只把合的工具給模型看（[`py/tool-ls`](../py/tool-ls)）、不合的藏起來照跑；模型要叫工具時，參數（一個 JSON 物件）先拿 `inputSchema` 驗過才執行，驗不過把錯誤回給模型（[`py/tool-call`](../py/tool-call)）；工具從 argv 拿到一個 JSON 字串。**

## 使用者原話（12-06 晚，逐字）

> 順便讓fable去設計關於讓agent tool基於我們這套介面的方法

fable 的報告出來之後：

> 都先按照推薦，我人還在外面玩。對了，.aosm不要濫用，以及可以去做結構化參數了，善用json和json schema

報告四題的裁定（照推薦，第 2、3 題照他同一句話改）：

1. 主軸＝寫一份 tool 介面，合它的才是工具；agent 的 `tools/` 裡每個都要合。（定・使用者 12-06 晚「都先按照推薦」）
2. 說明放哪：推薦原本是「資料夾工具用 `.aosm` 的 `description`、單檔用第二行註解」，但他同時說「.aosm不要濫用」「善用json和json schema」：改成**每支工具自己一份 JSON 描述**，不放 `.aosm`。（定・同一句；放哪【擬】，見第 2 節）
3. 參數：推薦原本是「先照舊一個字串」，他說「可以去做結構化參數了」：**參數是一個 JSON 物件，用 JSON Schema 描述與驗證**。（定・同一句；怎麼交給工具【擬】，見第 3 節）
4. 不合介面的工具藏起來不給模型看、agent 照跑。（定・「都先按照推薦」）

標記：「定」＝使用者說過；【擬】＝這條線（tool-iface-1206）擬的，可以撤。

## 1. 一支工具長什麼樣

```
tools/
├── upper          一支工具：叫得動的東西（腳本、執行檔、連結、帶入口的資料夾都行）
├── upper.json     它的描述（給模型看、也給程式解析）
├── search/        資料夾工具：入口 .aos/.exec（或 .exec），跟 aos-call 一樣
├── search.json
└── .notes         點開頭的不是工具，不看
```

`upper.json`：

```json
{
  "name": "upper",
  "description": "Prints the given text in upper case.",
  "inputSchema": {
    "type": "object",
    "properties": {"text": {"type": "string"}},
    "required": ["text"],
    "additionalProperties": false
  }
}
```

1. **描述的形狀照 MCP 的 tool**：`name`、`description`、`inputSchema`（JSON Schema 2020-12）；其他鍵（MCP 的 `title`、`outputSchema`、`annotations`）可以有，原樣留著、給模型看的清單也照抄。（形狀 定・任務書轉述使用者「善用json和json schema」；「形狀參考 MCP」是 eca-aos 的轉述，【擬】）
2. **`name` 要跟檔名一樣**，只能是 1～64 個英數、`_`、`-`（各家模型 API 收的工具名就這樣）。（【擬】・fable 報告第二節）
3. **`description` 是不空的字串，1024 字內**（Agent Skills 的上限）。（【擬】・fable 報告第六節）
4. **`inputSchema` 是一份合法的 JSON Schema，頂層 `"type": "object"`**：參數一律是一個 JSON 物件（MCP、OpenAI、Anthropic 都這樣要）。（定・「結構化參數」；頂層一定是物件【擬】）
5. **工具說明不放 `.aosm`。** `.aosm` 只放真正屬於那一夾的元資訊（[iface.md](iface.md) §4.6）。（定・使用者 12-06 晚「.aosm不要濫用」）

## 2. 描述放哪：一律在工具旁邊 `NAME.json`【擬】

單檔工具、資料夾工具、連結（連到系統指令、連到另一隻跑著的 agent）都一樣：描述是 `tools/` 裡跟它同名加 `.json` 的檔。程式裡知道這件事的只有一處（`py/tool_lib.py` 的 `desc_path`）。

- **為什麼這樣擬**：一條規則管所有形狀；編譯過的執行檔、連到別處的東西（例：把跑著的 bob 連進 carl 的 `tools/`）不用改它本身，在旁邊放一份描述就變成工具；`tool-ls` 只要看 `tools/` 這一夾。
- **代價**：
  - 一支工具是兩個檔，搬的時候要一起搬。
  - 檢查一支工具要看它旁邊的檔，不是只看它自己；所以「一支工具」不能單獨拿去當 `iface-test` 的案例（案例夾裡每個名字都是一個案例，`NAME.json` 會被當成另一個案例）。夾具因此做成「一個 tools 夾」一個案例（`proto9/iface/tools-cases`）。
- **沒選的**：資料夾工具把描述收在自己裡面（例如 `X/.aos/tool.json`），單檔工具才放旁邊。資料夾工具自成一包，但兩種形狀兩條規則，連結進來的東西也得改它本身。要換只改 `desc_path` 一處與這一節。

## 3. 參數：一個 JSON 物件，argv 一個字串交給工具【擬】

1. 模型給的參數是一個 JSON 物件（文字）。agent 叫工具前先驗：是 JSON、是物件、合那支工具的 `inputSchema`。驗不過不執行，錯誤回給模型（它下一輪看得到、可以改）。（定・「結構化參數」「善用json和json schema」）
2. **交給工具的方式：argv 一個 JSON 字串**：`aos-call tools/upper '{"text": "hi"}'`。（【擬】）
   - 為什麼：核心規則的 exec 是「給予環境與參數」，stdin 不在基礎裡（fable 報告第四節）；現在的 agent 叫工具時 stdin 本來就接空；人也能直接在殼裡這樣試工具。
   - 代價：Linux 單一個 argv 字串上限 128 KiB（`MAX_ARG_STRLEN`），超過叫不起來（`tool-call` 回 126）；參數很大的工具要改 stdin，到時再定。
   - 沒選的：stdin 給 JSON（沒有大小上限，但 exec 多一條管道；工具不能再「只看參數」）。
3. 交給工具的是模型寫的那段文字原樣（驗過的），不重排。
4. 工具自己解析 JSON（python 一行 `json.loads(sys.argv[1])`）；sh 寫的工具不看參數就不用解析（例：bob 的 `now`）。

## 4. tool 介面與 tools 介面

| 東西 | 是什麼 | 0 ＝ |
|---|---|---|
| [`proto9/iface/tool`](../iface/tool) | **tool 介面**：規則 1 的可執行檢查程式，`tool T` | T 合：名字能用、`aos-call` 叫得動（能執行的普通檔或連到它的連結；資料夾的入口 `.aos/.exec`、沒有才 `.exec`，要能執行，`.aos` 在就要是資料夾）、`T.json` 在、64 KiB 內、UTF-8、一個 JSON 物件、上面第 1 節 1～4 條都合 |
| [`proto9/iface/tools`](../iface/tools) | **tools 介面**：一個工具夾，`tools T` | T 是資料夾，裡面每支工具都合 tool 介面（點開頭不看；`NAME.json` 跟 `NAME` 一起量；`NAME.json` 旁邊沒有 `NAME` 不合）；空夾也合 |
| [`proto9/iface/tools-cases`](../iface/tools-cases) | tools 介面的夾具（`iface-test` 吃的腳本） | 6 好例、22 壞例 |

- 兩支都放在 **`$AOS_HOME/iface/`**（proto9 的 home 裡 `iface -> ../iface`）：aos 自己的介面的標準位置，跟 `$AOS_HOME/tool/` 並排。（【擬】）
- **不執行工具本身**，只開 `T.json`（fable 報告第三節：檢查不能去試跑工具）。所以「叫得動」只看得到「有 x、入口在」，看不到「一跑就死」。
- 結束碼：0 合；1 不合（stdout 一行一個 `路徑: 原因`）；2 用錯，或**判不了**——內建的小驗證器碰到不認得的 JSON Schema 關鍵字（見第 6 節）。判不了不算合（`iface-test` 的先例）。
- 用的是通用的路：`iface-check $AOS_HOME/iface/tool 某工具`、`iface-test $AOS_HOME/iface/tools $AOS_HOME/iface/tools-cases`。
- `iface-way2-1206/agent-running/tools/.aos/.iface`（跑起來的 agent 那個介面的 `tools/` 那一格）改成直接交給 tools 介面量。

## 5. agent 怎麼用

| 步 | 誰 | 做什麼 |
|---|---|---|
| 給模型看 | [`py/tool-ls`](../py/tool-ls) `[--iface=A] TOOLS` | 每支工具 `iface-check A TOOLS/NAME`（A 預設是 tool 介面），合的把 `NAME.json` 原樣放進一個 JSON 陣列印出來；不合的、判不了的、沒工具的描述在 stderr 各印一行 `tool-ls: warning: left out …`（原因接在下面）。退 0 全收、1 有藏起來的（清單照印）、2 用錯或 TOOLS 不是夾 |
| 轉給模型 | `llm-ask`（try-1205） | 叫 `tool-ls`，把每份描述轉成 OpenAI 的 function（`parameters`＝`inputSchema`）；`tool-ls` 的 stderr 原樣進它的 stderr，`cells/think` 與 `py/agent` 把它寫進 agent 的 log |
| 叫 | [`py/tool-call`](../py/tool-call) `[--iface=A] TOOLS NAME ARGS` | 名字不能有 `/`、不能點開頭；`TOOLS/NAME` 要合 A，不合退 127「no such tool」（跟 `tool-ls` 藏起來一致）；ARGS 要是 JSON 物件、合 `inputSchema`，不合退 2、stderr 一行 `tool-call: error: ArgumentsBad NAME: args/…: …`，**不執行**；都過了 `exec aos-call TOOLS/NAME ARGS`，結束碼是工具自己的 |
| 回給模型 | `py/agent`、`try-1205/bob/cells/tool` | 照舊：退 0 給輸出；不是 0 給 `error: NAME exited CODE: …`（`tool-call` 的錯誤也在裡面） |

- agent 這邊的訊息裡 `calls[].args` 是**模型寫的那段 JSON 文字**（字串），原樣交給 `tool-call`、原樣還給模型 API；不在 agent 裡解析。（【擬】）
- `py/fake-llm`（假模型）不看工具清單；劇本 `use NAME ARGS` 的 ARGS 原樣當參數（沒寫＝`{}`），所以 `use upper abc` 會被 `tool-call` 擋下（不是 JSON），測試用它看錯誤回到模型。
- 跑著的 agent 連進別人的 `tools/` 當工具時，被問的那句是整段 JSON 文字（`{"text": "…"}`）；agent 的 `ask` 不拆 JSON。（已知的洞）

## 6. JSON Schema 怎麼驗：有 jsonschema 就用，沒有用內建的一小套

- **有 python 的 `jsonschema` 套件（MIT）就用它**（2020-12）：查 `inputSchema` 是不是合法的 JSON Schema（拿 meta-schema 驗）、驗參數。**不加相依**：沒有它也能跑。（照 `schema-check` 的先例，[iface.md](iface.md) §7）
- **沒有就用 [`py/tool_lib.py`](../py/tool_lib.py) 內建的一小套**：`type`、`enum`、`const`、`properties`、`required`、`additionalProperties`、`items`、`min/maxLength`、`min/maxItems`、`min/maxProperties`、`pattern`、`minimum`、`maximum`、`exclusiveMinimum/Maximum`、`allOf`、`anyOf`、`oneOf`、`not`，加只是註記的 `$schema`、`$id`、`$comment`、`title`、`description`、`default`、`examples`、`deprecated`、`readOnly`、`writeOnly`、`format`（2020-12 的 `format` 預設只是註記）。碰到別的關鍵字：tool 介面回 2（判不了，叫你裝 jsonschema）、`tool-call` 回 2。
- 兩邊印的錯誤不保證一字不差（照 jsonschema 的句型模仿常見的幾種）；路徑的寫法一樣（`args/text: …`、`inputSchema/properties/text/type: …`）。測試每一項兩種各跑一次（內建那次設 `PYTHONNOUSERSITE=1`，看不到家目錄裝的套件）。

## 7. 已知的洞（這一刀不做）

fable 報告第六節說要另外的機制，這次只記下來：

1. **工具卡住沒有上限**：agent 停在 `tool 名` 那一格，`ctl stop` 也要等它。
2. **輸出沒有上限、不是 UTF-8 的原樣塞進對話**。
3. **工具拿到 agent 的整份環境**（含金鑰）；合 tool 介面只是形狀對，不是安全檢查。誰能往 `tools/` 放東西，誰就能用這隻 agent 的身分跑程式。
4. **工具被殺時它生的子行程**要等 kernel 收整隻 agent 才一起收。
5. **每輪都重新量**：沒有快取。每支工具多兩支 python（`iface-check`、`tool`，有 jsonschema 時再加載入它約 60 毫秒），一支約 0.1 秒；工具多了會慢。報告說的「照（路徑、修改時間）記住」還沒做。
6. 參數超過 128 KiB 叫不起來（第 3 節）。
7. `tool-ls` 的清單與 `tool-call` 當下量的可能不一樣（中間有人換了工具）：以叫的那一刻為準，模型會看到 127 或 2。
