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

## 審查後改（opus 審查，12-14 晚；照改）

- **拿掉 `{"meta": null}`**：不另設「明講沒有」。`null` 跟空字串、數字一樣算寫錯（這一級不帶、警告一行）。`write_meta` 完全不碰 `.aosm`（本體的位置第6條本來就定死在 `X/<級>/meta.json`）；p9ft 的 `registered()` 直接讀 `X/meta.json`。上面邊界表「明講這一級沒有 meta」與「本體……已有的 "meta" 寫了別的才改回」兩格作廢。
- **拍板題第 1 題定案（照推薦）**：`"meta"` 寫成物件時，物件裡沒有管 ext 的那一格，ext 那一級算沒寫、吃預設。洞 255 是**解一半**，不是「順便解掉」：ext 放預設、iface 寫物件可以並存；ext 要放別處（字串）又要 iface（物件）時照樣寫不下。
- **iface 不套預設的理由補一條**：介面通用規範第5條「指到的 meta 在這一層裡就不算成員」——套了預設，介面夾這一層的 meta.json 就不算成員。
- **結論第 3 點改**：不是「行為不變」，是**現有的樹跑起來結果不變**。會變的兩處：讀不成 JSON 物件的 `.aosm` 現在多一行警告（以前安靜當沒有）；`"meta"` 寫成物件時以前警告、一個也不帶，現在吃預設。
- **版號**：擴充通用規範 0.10.0→0.11.0；agent・原始碼 0.6.1、eca 0.20.1、wca 0.3.1 檔頭與版本表的「需要擴充通用規範」都升到 ≥ 0.11.0；介面通用規範 0.3.2。`map/ext-eca-a2a.md` 第9條那列跟著改。
- **出處**：`map/ext-common` 寫明他原話舉的是 agent 領域，推到 X、eca、wca 每一級是 AI 推的。
- **刪 9 份 `.aosm`**：授權出處是他這句「這樣可以節省很多.aosm」。
- **驗法補**：V2 加四例（"meta" 指別處而檔不在時不退回 meta.json〔相對、絕對〕、"meta" 寫成物件、預設的 meta.json 讀不成時警告、`"meta": ""`／數字）；V3 加一隻 llm 是 eca-llm 的；V6 加 examples 4（`finish_agent`）；新增 V8 靜態檢查。proto9 的測試 12-14 已全刪，V1～V8 就是全部防線。

## 做完（12-14 晚，線 aosm-default-1214）

改 27 個檔（規範 6：ext-common、agent-src、eca、wca、iface、版本表；出處表 7：ext-common、agent-src、eca、wca、iface、iface-check、ext-eca-a2a；程式 9：extdom、agentext、agentsrc、agent、p9ft/disk.py、p9ft、aos.lua、examples/2-tool.lua、install；說明 4：agent-1207、lualib、p9ft、install 的 README；加本檔），刪 9 份 `.aosm`。分兩筆：規範 `ca0abbd9f`；程式、說明、刪檔與本檔是緊接的下一筆（線名 aosm-default-1214）。

驗法全在 `/tmp/claude-1000/s/473531927825/scratchpad/aosm/`，舊碼是 `git archive 02319c6c9` 抄的一份：

| 項 | 結果 |
|---|---|
| V1 | `read_levels(defs/{alice,eca,human,kernel})` 刪 `.aosm` 前後逐字一樣、0 警告 |
| V2 | 21 例：沒 `.aosm`、`{}`、沒 "meta" 鍵、"meta" 物件 → 吃預設；"meta" 指別處而檔不在（相對、絕對）→ 空、不退回；指別處而檔在 → 讀它；`null`、`""`、數字 → 空＋警告；`.aosm` 壞 JSON、不是物件、是資料夾 → 警告＋預設；預設的 meta.json 壞 JSON、不是物件、"ext" 寫錯 → 空＋警告；meta.json 不在、沒 "ext" → 空、不警告。跟舊碼不同的只有預期的那幾例 |
| V3 | 新碼起 K、`kernel exec` alice（fake-llm）、human、eca（llm 是 eca-llm，沒開畫面）：`ext ls`、`agent ext ls`、`eca ext ls`、`agent ext rm/add goal`、rm compact、kill／start 後清單留著；本體底下 `.aosm` 0 份（含 `X/eca/`）；七份 meta.json 四鍵跟舊碼逐字一樣 |
| V4 | 舊碼起的本體（7 份 `.aosm`）停掉、換新碼再起：三隻的清單一樣，再 add 一個也正常；`.aosm` 內容與 mtime 都沒動 |
| V5 | `registered()`／`fits()`：舊碼起的本體新舊一樣；新碼起的本體新 p9ft 認得登記、舊 p9ft 靠看夾也判一樣；手做的「`.aosm` 指別處」本體照第6條改看 X/meta.json（預期的不同）。掛 scratch K，`--have agent`、`--have eca`、`--have kernel`、`--nohave agent` 新舊 p9ft 看到的節點一樣 |
| V6 | `aos-lua` examples 1～4：`--show` 只少 `.aosm` 兩行；build 出來的夾除了 `.aosm` 逐檔一樣；`read_levels` 新舊一樣（examples 4 的 `finish_agent` 照樣補 llm-self）；README 的範例輸出跟新的 `--show` 一致 |
| V7 | `install --commit 0` 到 scratch：新的 `find -name .aosm` 0 份（舊的 15 份）；六個 src 夾的 `read_levels` 新舊一樣；兩棵樹除了 `.aosm`、`installed-from` 只差改過的四支程式與兩份說明 |
| V8 | `git ls-files \| grep '\.aosm$'` 0；`git grep '\.aosm' proto9` 剩下的是規範本身（base、req、iface、ext-common 的現行條文）、出處表、原話、`user-advice`、`agent-1207/docs` 與 README 的歷史段、`layout-check` 的佈局名單、現在寫「不寫 `.aosm`／要放別處才寫」的說明 |

speccheck 前後都是 6 errors、78 warnings（只有兩行 warning 的版號字跟著變）。活樹 `~/aos9` 沒碰；那裡的 12 份 `.aosm` 照樣有效。
