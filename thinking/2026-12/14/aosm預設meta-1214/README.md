這份是「.aosm 沒寫 meta 時預設吃同夾 meta.json」的施工計畫（使用者 12-14 晚；只擬，沒動規範、程式、.aosm）。

> 對了，我發現，.aosm裏面寫meta:meta.json，這種情況太多了。我覺得，就是說，agent/meta.json，agent領域，在.aosm沒寫的時候，他自己就是默認吃meta.json，這樣可以節省很多.aosm

## 結論

1. 規則放在**擴充通用規範第5條**（"meta" 字串那套在這裡定義）：每一級（X、X/agent、X/eca、X/wca…）的 meta **預設是那一級夾裡的 `meta.json`**；要放別處才寫 `.aosm`。第6條本體那句跟著改：本體不再寫 `.aosm`。
2. **介面通用規範的 `"meta": {"iface": …}` 不套預設**：介面夾常要列 `meta.json` 當成員（例如描述 agent 原始碼夾的）；預設吃它的話，它會被當成 layout 設定，照第5條「不認得的鍵答 2」直接壞掉。
3. 改 24 個檔（規範 5、出處表 6、程式 9、說明 4），刪 repo 裡追蹤的 9 份 `.aosm`（含 `{}` 那份）；安裝與起本體以後都不再產生。行為不變，用下面 V1～V7 對照。

## 邊界（建議）

| 題 | 建議 | 理由 |
|---|---|---|
| 「沒寫」 | 沒有 `.aosm`、有 `.aosm` 但沒有 `"meta"` 鍵，**兩種都算** | 他要省的是那一行；`.aosm` 留著做別的用時也該吃預設 |
| `.aosm` 是 `{}` | 算「沒寫」→ 吃預設 | 跟沒有鍵同一種；`defs/kernel` 沒有 meta.json，照樣什麼都不帶，可刪 |
| `.aosm` 讀不成 JSON 物件 | 警告一行，照預設 | 現在安靜當沒有；有了預設，安靜會藏住寫壞 |
| 預設的 meta.json 不在 | 這一級什麼都不帶、**不報錯不警告** | 跟現在「指了但檔不在」一樣；大多數夾沒有 meta，報錯會洗版 |
| 明講「這一級沒有 meta」 | `.aosm` 寫 `{"meta": null}`：有 meta.json 也不讀 | 不取新名字；給 meta.json 另有用途的夾。只是不帶東西，不放 meta.json 就好 |
| meta.json 算不算成員 | **算**，不是保留字，遍歷照樣看得到 | 保留字只有 `.aosm` 系列（概念第1條）；現在本來就看得到；要保留就得另設跳脫字 |
| 本體 | 本來就直接讀 `X/<級>/meta.json`，只是不再寫 `.aosm`；已有的 "meta" 寫了別的才改回 `"meta.json"` | 舊本體的 `.aosm` 照舊有效，不替他刪 |

## 一、規範逐條（`proto9/spec/aos/`）

- **ext-common.md**（0.10.0→0.11.0）
  - 第5條首句 原「（meta的位置由.aosm的 "meta" 指出，見下面）」→ 新「（每一級的meta預設是那一級夾裡的meta.json；要放別處才用.aosm的 "meta" 指，見下面）」
  - 原「X這一級：S/.aosm指出最上層那份meta」→ 新「X這一級：最上層那份meta（預設 S/meta.json）」；原「那一級自己的.aosm指出那一級的meta（例如 S/agent/.aosm 指出 agent 那一級的 meta.json）」→ 新「那一級自己的meta（例如 agent 那一級預設 S/agent/meta.json）」
  - 原「.aosm只用來找這一層的meta在哪：上一層的.aosm不替下面各級指路。.aosm用 "meta" 這個鍵指路，例如…」整句換成：「預設：那一級沒有.aosm、或.aosm裡沒有 "meta"（含 {}），meta就是那一級夾裡的meta.json；不在就是這一級什麼都不帶。要放別處才寫.aosm的 "meta"（字串，從這份.aosm所在的夾算，絕對路徑照用）；上一層的.aosm不替下面各級指路。"meta": null 是明講這一級沒有meta。例如 S/meta.json 是 {"ext": ["agent", "kernel"]}、S/agent/meta.json 是 {"ext": ["compact", "goal"]}，兩級都不用.aosm。」
  - 「meta是一個JSON物件…」後加：「meta.json不是保留字，照舊是這一級的成員。」
  - 第6條末 原「本體也跟原始碼夾一樣，每一級自己有.aosm，用 "meta" 指自己那一層的meta.json（例如…）」→ 新「本體每一級的meta就是上面這個位置的meta.json（第5條的預設），不另寫.aosm。」
- **agent/agent-src.md** 第7條（0.6.0→0.6.1，需要擴充 ≥0.11.0）：原「S/.aosm指出最上層那份，寫…」「S/agent/.aosm指出agent那一級那份，寫…」→ 新「最上層那份（預設 S/meta.json）寫…」「agent那一級那份（預設 S/agent/meta.json）寫…」
- **eca/README.md** 第11條（0.20.0→0.20.1）：原「S/eca/.aosm 指出它在哪」→ 新「預設 S/eca/meta.json」。**wca.md** 第17條同樣改 `S/wca/.aosm`（0.3.0→0.3.1）。
- **iface/README.md** 第5條（0.3.1→0.3.2）：「只管指它的那一層，不往下傳…」後加「iface領域的meta沒有預設：沒指就是沒有，這一層的meta.json照舊是成員（擴充通用規範第5條的預設只管那一級的ext清單）。」
- **不動**：`base/01-概念.md`（他親手寫的；新規矩不違背「.aosm 是唯一保留字」）、`base/02-操作.md` 第5條、`req.md` 第9條、`iface-check/01、02`（都按條號引，跟著走）。
- **出處表 `map/`**：ext-common（新字引這句原話；洞 243「K 要不要 .aosm」那半解掉）、agent-src、eca、wca、iface（洞 255 加一句：字串那半不用寫了）、iface-check（洞 257 一句）。

grep 過，其餘提到 `.aosm` 的是歷史（原話、`map/history`、`agent-1207/docs/`）或草稿，不改。

## 二、程式

| 檔 | 改什麼 |
|---|---|
| `experiments/agent-1207/extdom.py` | `read_ext`：照上表吃預設、`null`、讀壞警告；`write_meta` 不再新建 `.aosm`（已有且 "meta" 不是 `meta.json` 才改回）；檔頭與註解 |
| `agentext.py`、`agentsrc.py`、`agent.py` | 只改註解 |
| `tool/p9ft/disk.py`、`p9ft` | `registered()`：沒 `.aosm`／沒 "meta" → 讀 `meta.json`（物件看拍板題），`null` → 沒登記；說明 |
| `tool/lualib/aos.lua`、`examples/2-tool.lua` | `aos.meta` 只寫 `meta.json`（刪 `put(d, ".aosm", …)`），錯誤訊息與註解 |
| `install/install` | 刪 eca-claude、eca-claude-sub 各三行 `echo '{"meta"…}' > …/.aosm`，改註解 |

**`kernel exec` 自己不寫 `.aosm`**；寫的是 agent 起來時 `ext_load`→`write_meta`：`X/.aosm`、`X/agent/.aosm`，是 eca／wca 時再加那一級。單純的 kernel 什麼都不寫。不改：`proto9/aos/`（`aosmt` 是 metatable）、`listdir.py`、`layout-check`。

說明檔：`tool/lualib/README.md`（範例輸出的 `.aosm` 行）、`tool/p9ft/README.md`、`install/README.md`、`experiments/agent-1207/README.md`。

## 三、可刪的 .aosm

- repo 追蹤 9 份：`experiments/agent-1207/defs/{alice,eca,human}` 各級 8 份 `{"meta": "meta.json"}`，加 `defs/kernel/.aosm` `{}`。
- 以後不再產生：安裝 6 份＋抄 defs 的 9 份；起本體每隻 agent 2～3 份。
- 活樹 `~/aos9` 12 份（src 6、本體 6）不碰：改完照樣有效；src 那 6 份下次換版就沒了，本體那 6 份留著無害。

## 四、驗法（全在 scratch；舊碼用 `git archive` 抄一份對照）

- V1 `read_levels(defs/<名>)` 四份刪前刪後一樣、0 警告（刪前實測：alice X=[agent,kernel]、agent 五個、eca=[eca-a2a]；eca 的 X 多 eca；human agent=[llm-self]；kernel 全空）。
- V2 `read_ext` 邊界六例：有/無 `.aosm`、`{}`、`null`、壞 JSON、meta.json 不在。
- V3 起 K、`kernel exec` alice（fake-llm）與 human：`ext ls`、`agent ext ls/add/rm goal`、kill／start 後清單留著；本體沒 `.aosm`；四鍵 meta.json 跟舊碼一樣。
- V4 舊碼起過的本體（帶 `.aosm`）交給新碼再起：清單一樣，`.aosm` 不被動。
- V5 p9ft：有無 `.aosm` 的本體 `registered()` 一樣；掛 scratch K、`--have agent` 節點一樣。
- V6 `aos-lua --show` 跑 examples 2、3：沒 `.aosm`；build 後 `read_levels` 跟舊的一樣。
- V7 `install` 到 scratch：`find -name .aosm` 為 0，`read_levels(src/eca-claude)` 跟舊安裝一樣。

## 要他拍板

1. **`.aosm` 的 "meta" 寫成物件（介面那種 `{"iface": …}`）時，ext 那一級要不要照預設吃 meta.json？** 推薦要：同一份 `.aosm` 就能同時當介面又帶 ext 清單，洞 255「兩種寫法寫不下」順便解掉。不要的話，照現在算寫錯：警告、一個也不帶。
