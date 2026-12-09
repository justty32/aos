tool 規範：agent 的工具＝合 tooldef 介面 v0.1.0 的東西（12-07 取代 12-06 的「旁邊一份 NAME.json、參數走 argv」）——描述是資料夾的 `X/tooldef.json` 或檔案的 `X tooldef`，內容 MCP 形狀（name、description、inputSchema），叫的時候照呼叫格式、參數 JSON 走 stdin；這份收 tooldef 原文、還有效的細則、改前改後與跟不上的程式。12-08 起現行規範在 [aos/](../../spec/aos/README.md)，本檔是 12-01～12-06 的版本：§1 以 [aos/tooldef.md](../../spec/aos/tooldef.md) 為準，§2～§4 細則與 §7 舊程式清單照留。

# tool 規範

← [proto9 規範](../../spec/README.md)｜呼叫格式與 tooldef 原文：[aos呼叫格式](../../user-advice/20261207-aos呼叫格式.md)｜介面怎麼判：[iface.md](../../spec/iface.md)｜12-06 設計報告：[agent-tool基於介面-1206](../../../thinking/2026-12/06/agent-tool基於介面-1206.md)（fable）

**一句話：一支工具＝一個合 [tooldef 介面 v0.1.0](../../user-advice/20261207-aos呼叫格式.md) 的東西 `X`（照呼叫格式叫得動的檔案或資料夾）：資料夾讀 `X/tooldef.json`、檔案呼叫 `X tooldef`，拿到 `{"name", "description", "inputSchema"}`；叫它時照呼叫格式、參數 JSON 走 stdin，stdout 是給模型看的結果。agent 用 `X agent tools add <絕對路徑>` 註冊（agent 執行中的本體 v0.1.4），叫之前先拿 `inputSchema` 驗參數。12-06 的「`tools/` 裡 `NAME` 旁邊一份 `NAME.json`、參數走 argv 一個 JSON 字串」退場。**

**為什麼寫成這樣（短文件＋細則）**：tooldef 原文只有兩條，住在使用者說「我之後整理」的 user-advice 草稿裡；整份照抄一遍會跟著那份漂。所以這裡逐字引原文（第 1 節），只寫原文沒說、但做實作要用到的細則（第 2～5 節），其餘指回去。12-06 那版的 `NAME.json`、argv、tool／tools 介面檢查程式整段退場，改前改後在第 6 節。

標記：「定」＝使用者說過（含 12-07 呼叫格式、agent、tooldef 的條文）；【擬】＝12-06 線 tool-iface-1206 擬的，12-07 照新規範看過仍適用，可以撤；【擬・12-07】＝12-07 改這份時新規範沒說、這次擬的，之後一題一題問。

## 使用者原話

12-06 晚（逐字）：

> 順便讓fable去設計關於讓agent tool基於我們這套介面的方法

> 都先按照推薦，我人還在外面玩。對了，.aosm不要濫用，以及可以去做結構化參數了，善用json和json schema

12-07（agent 第 11 段，eca-aos 說 v0.1.3 tools 可沿用這份、只有參數塞成 argv 跟呼叫格式打架，問參數怎麼交）：

> 這外我有意見，"旁邊一份NAME.json"太麻煩了。工具這東西就是一種函數呼叫，所以要註冊工具，就是註冊函數。我們先前的函數呼叫格式就可以，只是說要添加tool json schema格式。所以我會覺得，X agent tools add <target>，這個target必須符合tooldef介面v0.1.0，這個tooldef介面v0.1.0，就是承繼於函數呼叫，如果是資料夾，那要有X/tooldef.json，如果是檔案，那要能用X tooldef取得相應json。

agent 第 12 段（eca-aos 擬完 tooldef v0.1.0〔參數 JSON 走 stdin 等〕，說 `proto9/spec/tool.md` 之後要跟）：

> 好，就是這樣。

## 1. tooldef 介面 v0.1.0（原文，逐字照 [aos呼叫格式](../../user-advice/20261207-aos呼叫格式.md)）

```
aos tooldef介面v0.1.0（承繼呼叫格式v0.0.9，加上tool的JSON Schema描述）：
    一個可以拿來當工具的函數。
    1.描述：X爲資料夾時讀 X/tooldef.json（只認這個名字，不套找檔規則）；X爲檔案時，X tooldef 的stdout就是那份json。
      內容：{"name": "...", "description": "...", "inputSchema": {JSON Schema}}
    2.呼叫：照呼叫格式，參數json走stdin；stdout爲結果（給模型看的）；返回碼0表示成功，非0表示失敗，結果照樣交給模型。
```

這段是 AI 照第 11 段擬、使用者第 12 段「好，就是這樣」；內容的三個鍵照 12-06 的 MCP 形狀，參數走 stdin 是 AI 照設計原則第 1 條（「這份json就是stdin」）當成甲（呼叫格式那份「agent 那幾段裡，AI 自己加的或取的」有記）。第 1 條括號「只認這個名字」是第 70 段加的；agent 第 84 段後依呼叫格式 v0.0.9，第 2 條後半從「走.sock、.in/.out時沒有返回碼，stdout第一行 error: 表示失敗」改成「非0表示失敗，結果照樣交給模型」。

用到它的條文：agent 執行中的本體 v0.1.4（`tools add <target>` 要合 tooldef、名字取自 name、撞名失敗、`--name N`、記路徑不複製、只收絕對路徑、`--desc TEXT`、叫之前拿 inputSchema 驗、env 帶 `AOS_AGENT_SELF`、呼叫 llm 時 stdin 的 tools 就是各支的 tooldef）；agent 原始碼 v0.1.3（`S/agent/tools/` 一支工具一個，合 tooldef 的檔案、資料夾或連結）。

## 2. 描述的細則

```
tools/                 （例：原始碼夾 S/agent/tools/，或任何地方；位置不重要，tools add 記的是路徑）
├── echo               檔案工具：`echo tooldef` 印出 tooldef；被叫時讀 stdin 的 JSON
└── add/               資料夾工具：add/tooldef.json 是描述，add/.exec 是被叫時跑的
    ├── .exec
    └── tooldef.json
```

`tooldef.json`（或 `X tooldef` 印的）：

```json
{
  "name": "add",
  "description": "Adds two integers and prints the sum.",
  "inputSchema": {
    "type": "object",
    "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}},
    "required": ["a", "b"],
    "additionalProperties": false
  }
}
```

1. **形狀照 MCP 的 tool：`name`、`description`、`inputSchema`（JSON Schema 2020-12）。** 其他鍵（MCP 的 `title`、`outputSchema`、`annotations`）可以有，原樣留著、照抄給模型。（三個鍵 定・tooldef 第 1 條；其他鍵原樣【擬】）
2. **`name` 只能是 1～64 個英數、`_`、`-`**（各家模型 API 收的工具名就這樣）。（【擬】・fable 報告第二節）
   - 12-06 的「`name` 要跟檔名一樣」退場：agent 的名字取自 tooldef 的 `name`，要換用 `tools add --name N`（agent v0.1.4），檔名不再相干。（改・12-07，照 agent v0.1.4）
3. **`description` 是不空的字串，1024 字內**（Agent Skills 的上限）。加的人不信任它時用 `tools add --desc TEXT`（有空白、走 `.sock` 時用 `--desc -` 從 stdin 讀）蓋掉。（上限【擬】・fable 報告第六節；`--desc` 定・agent 第 39 段，`--desc -` 是呼叫格式那份 AI 直接定的）
4. **`inputSchema` 是一份合法的 JSON Schema，頂層 `"type": "object"`**：參數一律是一個 JSON 物件（MCP、OpenAI、Anthropic 都這樣要）。（定・12-06「結構化參數」；頂層一定是物件【擬】）
5. **資料夾工具只認 `X/tooldef.json` 這個名字**，不套 agent 原始碼 v0.1.3 的找檔規則（`tooldef.md`、`tooldef` 之類不算）。（定・agent 第 70 段選甲，題單篩第 6 點；tooldef 第 1 條字面就是 `X/tooldef.json`）
6. **工具本身要照呼叫格式叫得動**：檔案是可執行檔或 sock；資料夾有 `X/.exec`、`X/.sock` 或 `X/.in`／`X/.out`（呼叫格式第 2、3、5 條）。（照 tooldef「承繼呼叫格式」推）
   - 叫不動的普通檔：照呼叫格式第 4 條，`X tooldef` 會印出 X 的整份內容，叫它也只印出自己。所以一份內容就是 tooldef JSON 的純文字檔「合」tooldef，被叫時只會把那份 JSON 當結果。規範不另外擋。（【擬・12-07】）
7. **檔案工具要拿描述，就得呼叫它一次（`X tooldef`）**；`tools add` 因此一定會執行它。檢查時准做哪些呼叫不規定（使用者 12-07 agent 第 42 段，題單頁 A4 選乙）。（定）
8. **工具說明不放 `.aosm`。** `.aosm` 至高、偏入口、只指路（[iface.md](../../spec/iface.md) §4.6）。（定・使用者 12-06 晚「.aosm不要濫用」、12-07 呼叫段 1）

## 3. 呼叫的細則

1. **照呼叫格式：參數 JSON 走 stdin，stdout 是給模型看的結果，返回碼 0 表示成功。**（定・tooldef 第 2 條）
   - 12-06 的「argv 一個 JSON 字串」退場，連帶 Linux 單一 argv 128 KiB 上限那個洞也沒了。
2. **叫的時候不帶 argv**：只有 stdin。帶 argv 的 `X tooldef` 是拿描述，不是叫它。（【擬・12-07】，照原型 [agent-1207](../../experiments/agent-1207/README.md) 的做法）
3. **交給工具的是模型寫的那段 JSON 原樣（驗過的），不重排。** 叫之前 agent 先驗：是 JSON、是物件、合 `inputSchema`；驗不過不執行，錯誤當這次的結果回給模型。（驗 定・agent v0.1.4；原樣不重排【擬】）
4. **env**：叫工具時 env 多一個 `AOS_AGENT_SELF`＝那隻 agent 的根基（絕對路徑），其餘照呼叫格式第 7 條「誰執行用誰的 env」。金鑰要不要給工具，規範不管（題單頁 B1 選乙）。（定・agent 第 45 段、v0.1.4）
5. **失敗怎麼看**：看返回碼，自己執行、`.sock`、`.in`／`.out` 都一樣（tooldef 第 2 條；呼叫格式 v0.0.9 第 6 條：交給對方執行時返回碼由回覆最後的收尾 `\0exit N\n` 帶回）。工具走 `.sock`、`.in`／`.out` 卻沒送收尾（當掉、斷線、沒照做）算失敗，返回碼由 agent 那邊給（125），已收到的內容加上那一行英文提示照樣交給模型。工具是自己執行的小殼、裡面再接 `.sock`（`.in`／`.out`）時，小殼要自己拆收尾、用 N 當自己的返回碼（呼叫格式 v0.0.11 第 6 條，定・agent 第 116 段；原樣 `nc -U` 轉出會讓模型看到 `^@exit N`、失敗變成功）。（定・agent 第 84～86 段；125 與「照樣交給模型」照 v0.0.9、tooldef 第 2 條推。12-07 早先的「stdout 第一行 `error:`」【擬・12-07】退場）
6. stderr 預設混進 stdout（呼叫格式第 7 條），會一起當結果回給模型；不想讓模型看到的別往 stderr 印。（照呼叫格式第 7 條推）
7. 工具自己解析 stdin 的 JSON（python `json.load(sys.stdin)`）；不看參數的工具可以不讀 stdin。（【擬】，照 12-06 第 3 節第 4 條改成 stdin）

## 4. JSON Schema 怎麼驗：有 jsonschema 就用，沒有用內建的一小套

驗 `inputSchema` 本身與驗參數，兩處都要（agent v0.1.4「叫工具前，先拿inputSchema驗參數」）。12-06 的做法照舊可用（【擬】）：

- **有 python 的 `jsonschema` 套件（MIT）就用它**（2020-12）：查 `inputSchema` 是不是合法的 JSON Schema（拿 meta-schema 驗）、驗參數。**不加相依**：沒有它也能跑。（照 `schema-check` 的先例，[iface.md](../../spec/iface.md) §7）
- **沒有就用內建的一小套**（[`py/tool_lib.py`](../../py/tool_lib.py)；原型 agent-1207 的 `aoslib.py` 另有一份小子集）：`type`、`enum`、`const`、`properties`、`required`、`additionalProperties`、`items`、`min/maxLength`、`min/maxItems`、`min/maxProperties`、`pattern`、`minimum`、`maximum`、`exclusiveMinimum/Maximum`、`allOf`、`anyOf`、`oneOf`、`not`，加只是註記的 `$schema`、`$id`、`$comment`、`title`、`description`、`default`、`examples`、`deprecated`、`readOnly`、`writeOnly`、`format`（2020-12 的 `format` 預設只是註記）。碰到別的關鍵字算判不了：`tools add` 加不進去，訊息叫你裝 jsonschema。（加不進去那句【擬・12-07】，12-06 是 tool 介面回 2、`tool-call` 回 2）
- 錯誤路徑的寫法：`args/text: …`、`inputSchema/properties/text/type: …`；兩種驗證器印的句子不保證一字不差。

## 5. 已知的洞（照 12-06 第 7 節，12-07 看過）

1. **工具卡住沒有上限**：規範沒寫逾時。
2. **輸出沒有上限、不是 UTF-8 的原樣塞進對話**。
3. **工具拿到 agent 的整份環境**（含金鑰，呼叫格式第 7 條）；合 tooldef 只是形狀對，不是安全檢查。能執行任意指令的工具規範不限，要擋就掛 `before_tool` 的 `-b` hook（agent v0.1.5，題單頁 B4 選乙）；隔離交給執行環境（題單頁 B2 選乙）。
4. **工具被殺時它生的子行程**要等 kernel 收整隻 agent 才一起收。
5. **加進去之後才變的工具不會重驗**：`tools add` 時驗一次 tooldef；之後檔案被換掉、`X tooldef` 印的變了，agent 用的是哪一份，規範沒說。（【擬・12-07】記成洞；12-06 是每輪重新量、沒有快取，沒有這個洞但慢）
6. **普通檔也「合」tooldef**（第 2 節第 6 條）：純 JSON 檔加得進去，叫了只會印出自己。

## 6. 12-06 → 12-07 改前改後

| # | 哪裡 | 12-06（這份舊版） | 12-07 | 依據 |
|---|---|---|---|---|
| 1 | 描述放哪 | `tools/` 裡 `NAME` 旁邊一份 `NAME.json` | 資料夾 `X/tooldef.json`；檔案 `X tooldef` 的 stdout | tooldef 第 1 條（定，agent 第 11 段「"旁邊一份NAME.json"太麻煩了」） |
| 2 | 參數怎麼交 | argv 一個 JSON 字串（`aos-call tools/upper '{"text": "hi"}'`） | stdin 一份 JSON，不帶 argv | tooldef 第 2 條（定）；不帶 argv【擬・12-07】 |
| 3 | 名字 | `name` 要跟檔名一樣 | 名字取自 `name`，檔名不相干；換名 `tools add --name N` | agent v0.1.4（定） |
| 4 | 哪些算工具 | 一個 `tools/` 夾，點開頭不看；合 tool 介面（`proto9/iface/tool`）的才給模型看，不合的藏起來 | `tools add <target>` 一支一支註冊，不合 tooldef 就加不進去；原始碼夾 `S/agent/tools/` 一支一個 | agent v0.1.4、原始碼 v0.1.3（定） |
| 5 | 怎麼檢查 | `iface-check $AOS_HOME/iface/tool 某工具`（規則 1 的檢查程式，0／1／2，不執行工具、只開 `T.json`） | `tools add` 當下驗；檔案工具一定要呼叫 `X tooldef`；准做哪些呼叫不規定 | agent v0.1.4、agent 第 42 段（定） |
| 6 | 給模型看、叫工具 | `py/tool-ls`（印 JSON 陣列）、`py/tool-call`（驗參數再 `exec aos-call TOOLS/NAME ARGS`，不合退 127／2） | agent 自己做：`tools ls`／`get`，呼叫 llm 時 stdin 的 `tools` 就是各支 tooldef；驗不過把錯誤當結果回給模型 | agent v0.1.3、v0.1.4（定） |
| 7 | 結果 | 退 0 給輸出；非 0 給 `error: NAME exited CODE: …` | stdout 是結果、返回碼 0 成功、非 0 失敗；走 `.sock`、`.in`／`.out` 時返回碼由收尾帶回，沒收尾算失敗 | tooldef 第 2 條（定，agent 第 84～86 段後依呼叫格式 v0.0.9；原本 `.sock` 看第一行 `error:` 是【擬・12-07】，退場） |
| 8 | 放哪個夾的介面 | `$AOS_HOME/iface/`（`tool`、`tools`、`tools-cases`） | 沒有對應的介面檔；tooldef 是呼叫格式上的約定，由 `tools add` 驗 | 照上面幾列推 |
| 9 | 出廠的工具放哪 | 沒定（示範工具在 `proto9/py/alice/tools/`；12-06 說的 `$AOS_HOME/tool/` 放的是 schema-check 這類標準實作） | 出廠工具包放 `$AOS_HOME/tool/<包>/<工具>/`，每支合 tooldef；schema-check、iface-check 這類檢查器改放 `$AOS_HOME/bin/`；proto8 的 packs 名字退場 | 「aos安裝佈局（$AOS_HOME）v0.1.0」（定，agent 第 112、113 段；版號與名字 AI 取的），在 [aos 呼叫格式](../../user-advice/20261207-aos呼叫格式.md) |

## 7. 跟這份不一致的程式（只列，還沒改）

- [`proto9/iface/tool`](../../iface/tool)、[`proto9/iface/tools`](../../iface/tools)、[`proto9/iface/tools-cases`](../../iface/tools-cases)：量的是 `NAME` 旁邊的 `NAME.json`、`name` 要等於檔名、認 `.aos/.exec` 入口、只用退出碼答（[iface.md](../../spec/iface.md) §3 第 2 條改成 stdout）。
- [`py/tool_lib.py`](../../py/tool_lib.py)：`desc_path` 是 `NAME.json`。JSON Schema 小驗證器（第 4 節）還能用。
- [`py/tool-ls`](../py/tool-ls)、[`py/tool-call`](../py/tool-call)：照 `NAME.json`、參數走 argv（`exec aos-call TOOLS/NAME ARGS`）、`aos-call` 認 `.aos/.exec`。
- [`py/agent`](../py/agent)、`experiments/try-1205`（`llm-ask`、`bob/cells/tool`、`bob/tools/`）、`experiments/quad-1206`（`quad-agent`、`quad-tools`、`quad_lib.py`、`func-client`；使用者說「先不用派工改」）：12-06 的 `tools/` 夾＋`tool-ls`／`tool-call` 那條路。
- `py/tests/tool.sh`（與 `tool.out.txt`）：測的是舊介面。
- [`proto9/spec/README.md`](../../spec/README.md) 開頭講 tool 的那段（「`tools/` 裡每支工具旁邊一份 MCP 形狀的 `NAME.json`」）、[`proto9/iface/README.md`](../../iface/README.md)。
- 已照 12-07 做的：原型 [`experiments/agent-1207`](../../experiments/agent-1207/README.md)（`aoslib.read_tooldef`、`tools/` 範例：檔案 `echo`、資料夾 `add/`）。
