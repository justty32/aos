kernel、proc、agent 介面第二版：照 demo → 測試版 → 正式版 → DLC → mod 分階段，一個階段一兩塊，總共 6 個模組（12-05 第 24、25 段）。
使用者原話見 `../../../proto8/thinking/2026-12/05/介面表示規範-1205.md` 第 23～29 段。

# kernel、proc、agent 介面：按階段切（第二版，12-05）

**結論：6 個模組，demo 4 個、測試版 2 個，全用 `.schema.json` 寫，一個模組一個檔。用第五版 `aos-fits` 量，`./run.sh` 25 項都照預期（`out.txt`），其中 10 項量的是真的東西（kernel-first-1204 的 root kernel、它起的 `sleep`、它起的 agent-first-1204 alice，與兩個原始碼夾）。** 正式版、DLC、mod 只寫規劃。第一版（上一層夾，20 個模組）不刪不改。

- 依據：使用者 12-05 第 24 段（逐字）「把他當遊戲設計來思考介面設計，先有基礎玩法demo，然後是測試版，正式版，再來是各種dlc，還有開放mod介面」；第 25 段（逐字）「二十個小模組太多了，就按照我剛剛的分法，重新設計。」
- **按階段切、每階段怎麼分、名字，都是我擬的【擬】**；成員本身的根據照第一版（12-04 第 7、13、15、17、21 段，12-05 第 8 段等），寫在第 2 節。

## 1. 疊層圖

```
mod     開口：任何人用 $override 疊、$ref 引用，不必動這 6 個檔（run.sh 第 2 節的 klive）
DLC     可選，每個一塊（只規劃）
正式版  每種再疊一塊（只規劃）
────────────────────────────────── 以下做出來了 ───
測試版  proc-test  = proc-demo + ctl + state
        agent-test = agent-demo + proc-test + .aos/decl
demo    proc-demo      .aos/proc（活著）
        kernel-demo    exec、procs/（每格 = proc-demo）、procs_ctl
        agent-src-demo .aos/.meta/call、llm、prompts、tools          ← 原始碼夾，call 它就起一隻
        agent-demo     = agent-src-demo + proc-demo + say、ask、state  ← 跑起來的那隻
```

**每個階段裡 kernel、proc、agent 三塊並列，不併成一塊。** 理由：三種是不同的物件（一個資料夾不會同時是名冊上的 sleep 和 kernel），量的時候要說「這個夾合 kernel」；併成一份檔得用 `$defs` 或 `anyOf`，第五版 `aos-fits` 只量整份檔，量不到 `檔#/$defs/kernel`，用 `anyOf` 又說不出合的是哪一種。並列只多兩個檔。

**測試版沒有 kernel 那一塊**：demo 的 kernel 已經有 exec、名冊、procs_ctl（12-04 第一版的全部），測試版沒有要加的。

demo 的玩法：kernel 的**起、看名冊、kill**（定・12-04 第 14 段「普通人只要知道我能起、能kill，就這樣」），加上**起一隻 agent、跟它說話**。測試版多的是「客氣地叫它做事」（`ctl`）、「看它在做什麼」（`state`）與宣告檔。

## 2. 六個模組

| 模組 | 階段 | 成員 | 根據 |
|---|---|---|---|
| `proc-demo` | demo | `.aos/proc` 在（斷了＝不在） | 名冊每格看 `.aos/proc`：定・12-04 第 17、21 段（跟 12-05 第 8 段的衝突見題 1） |
| `kernel-demo` | demo | `exec`（x）、`procs/`（夾，每個成員合 proc-demo，`.aos` 不算成員）、`procs_ctl`（x） | 必須只有 exec、其餘可選：定・12-04 第 15 段；`procs_ctl` 是 call 的小程式：定・12-04 第 21 段；demo 三樣都要：【擬】 |
| `agent-src-demo` | demo | `.aos/.meta/call`（x）、`llm`（x）、`prompts`（在就好）、`tools`（夾） | 資料夾被 call 看 `.aos/.meta/call`：定・12-04 第 13 段；`agent(llm, prompts, tools)` 是使用者 11-06 的；其餘【擬】 |
| `agent-demo` | demo | agent-src-demo＋proc-demo＋`say`（x）、`ask`（x）、`state`（r） | `say` 必須：12-03 第 4 題（定）；跑起來的跟原始碼同形、`ask`、`state`：【擬】（agent介面規劃-1204） |
| `proc-test` | 測試版 | proc-demo＋`ctl`（x）、`state`（r） | proc 直接用 `X/ctl`、`X/state`：定・12-05 第 8 段；ctl／state 歸 aos proc：定・12-04 第 7 段；ctl 是執行的：【擬】 |
| `agent-test` | 測試版 | agent-demo＋proc-test（多 `ctl`）＋`.aos/decl`（在就好） | `.aos/decl` 是 meta 宣告檔：定・12-04 第 5 段；格式不管：【擬】 |

寫法（【擬】）：每個檔頂層 `".aos"` 有 `name`、`description`、`mode: d?????????`、`all_required: true`；成員只在要求 x、r、是夾時寫 `mode`；**`owner`、`group` 一個都不寫＝不管**（`.schema.json` 沒寫就不查）。第一版的 `.aos/{mode,owner,group}` 一大堆檔，這版一個都沒有。

## 3. 量了什麼（`./run.sh`，25 項照預期）

- **第 1 節（14 項）做出來的物件**：
  - kernel：缺 `procs`、`procs_ctl`；`exec` 沒 x；名冊有一格是檔；名冊有一格 `.aos/proc` 斷了，都回 1 並說哪裡。
  - proc：只有 `.aos/proc` 的合 proc-demo、不合 proc-test；`ctl` 沒 x 不合。
  - agent：`tools` 是檔不合 agent-src-demo；原始碼夾不合 agent-demo（沒有 say、ask、state、`.aos/proc`）。
  - 名字不存在回 2。
- **第 2 節（1 項）mod**：在 `iface/` 外面寫一份 `klive.schema.json`（`$override` kernel-demo、proc-demo），不動 6 個檔就疊出「本身也活著的 kernel」。做出來的假 kernel 沒有 `.aos/proc`，回 1。
- **第 3 節（10 項）真的東西**（kernel-first-1204 的 `aos-kernel` 起 root kernel `R`，在裡面 exec 一支 `sleep` 與 agent-first-1204 的 alice）：
  - `R` 合 kernel-demo、klive。
  - `R/procs/sleep` 合 proc-demo，不合 proc-test（沒擺 ctl、state）。
  - `R/procs/alice` 合 agent-src-demo、agent-demo，不合 agent-test（agent-first 沒做 `ctl`）。
  - `agent-first-1204/alice/` 合 agent-src-demo、不合 agent-demo（它沒在跑）；`kernel-first-1204/samples/agent` 不合 agent-src-demo（只有入口，沒有 llm、prompts、tools）。
  - 收尾：`procs_ctl kill` 兩隻、SIGTERM kernel、`wait`；跑完查過沒有殘留行程。
- `./fits` 是第一版那支 11 行的轉接（原樣載入第五版 `aos-fits`，名字改在這個夾的 `iface/` 找）。第 3 節要能寫的 cgroup。

## 4. 後面的階段（只規劃，全部【擬】）

**正式版**（每種一塊，疊在測試版上；把「在就好」換成有內容的要求）：

| 模組 | 加什麼 | 根據 |
|---|---|---|
| `proc-release` | `state` 至少有 `aos_name`、`aos_pid` 等行；`ctl` 至少收 `stop` | 11-25 草稿（定過一批，12-04 第一版拿掉 status）；12-04 第 14 段「停、繼續是後續」 |
| `kernel-release` | 宣告它給的世界（namespace） | 「最重要的就是namespace，其他的都隨意」：定・12-04 第 2 段；格式沒定 |
| `agent-release` | `.aos/decl` 的格式 | 12-04 第 5 段「細節後續再設計」 |

內容合不合，基礎檢查量不到（規範 §8.5：不開物件那邊的檔），正式版要另外的檢查。

**DLC**（每個一塊，可選；不裝也是完整的 kernel／proc／agent）：
- `kernel-mech`：cgroup、net、seccomp 這類機制（proto9 spec 第 41 條）；
- `proc-life`：停／繼續、`procs_ctl stop/start`、persists（12-04 第 14、15 段：後續）；
- `agent-talk`：`listen`、`chat`、`say.in`（投遞，頂層 spec 第 2、3 條）、`cancel`。

**mod**（開口，不是模組）：
- 用規範現有的兩樣：`$override`（以某塊為底再加）、`$ref`（某個成員就是某塊）；名字不固定的成員用 `additionalProperties`。
- 規矩：只疊不改原檔；改了出新名，不覆蓋。
- 別人的 mod 放在別處時，`$override` 寫檔路徑就好（第 2 節的 klive 寫絕對路徑）。

## 5. 規範寫不出來、或要小心的地方（沒改規範）

1. **多個底時，後面那個底的 `.aos/name` 會蓋掉前面的。** agent-demo 以 agent-src-demo、proc-demo 為底，沒寫自己的 `name` 時組出來叫 `proc`。所以 agent-demo、agent-test 自己再寫一次 `name: agent`。
2. **`x`、`r` 只說得出「擁有者有」**，說不出「叫的人能」。
3. **「不是殭屍」量不到**（定・12-04 第 21 段）；`aos-fits` 只看檔案系統。
4. **名冊每格只能同一種**：`additionalProperties` 一份套全部，所以只能要求共同的 `.aos/proc`。
5. **`all_required` 會傳進 `$ref` 換進來的那段**（規範 §5.8 h）：名冊得自己寫 `"required": []`，不然每格要有的東西會被算錯。
6. **12-05 第 8 段跟 12-04 對不上**：proc 是 `.aos/proc` 還是 ctl／state。這版照上次推薦的 a：demo 看 `.aos/proc`，測試版加 ctl／state。見題 1。
7. 第一版的「連結過去不能補說明」「放寬權限要每個夾寫三個檔」，改用 `.schema.json` 後都沒了；代價是 `.schema.json` 不能引用資料夾寫的介面（定・12-05 第 19 段），這 6 塊之間只能互相引用。

## 6. 要使用者拍板的題

### 大題（一次一題）

**題 1（上次的，還沒回）：「proc」要什麼——`.aos/proc` 還是 ctl／state？**——**已回 (a)**，定・12-05 第 29 段
- a）demo 只看 `.aos/proc`，測試版加 ctl＋state。**推薦**（這版的做法）。代價：名冊上的普通程式（`sleep`）只合 demo，不合測試版。
- b）demo 就要 `.aos/proc`＋ctl＋state。代價：kernel 起的普通程式都不算 proc，要 kernel 替它擺 ctl、state。
- c）照 12-05 第 8 段，只看 ctl＋state，`.aos/proc` 退出介面。代價：推翻 12-04 第 17、21 段；kill 要另找 PID。

**題 2：每個階段裡 kernel、proc、agent 怎麼放？**——**已回 (a)**，定・12-05 第 26 段
- a）三塊並列，各一個檔。**推薦**（這版的做法）：量的時候知道合的是哪一種；只多兩個檔。代價：「一個階段」不是一個檔。
- b）一個階段一個檔，裡面用 `$defs` 放三種。代價：第五版 `aos-fits` 量不到檔裡的一段，要改檢查程式，或每種再寫一個一行的 `$ref` 檔（檔又變多）。
- c）一個階段一個檔，用 `anyOf`：合任何一種就算合。代價：說不出合的是哪一種，不合時的訊息也看不懂。

**題 3：agent 的原始碼夾與跑起來的那隻，要不要分兩塊？**——**已回 (a)**，定・12-05 第 27 段
- a）分兩塊，跑起來的以原始碼那塊為底（agent-src-demo、agent-demo）。**推薦**（這版的做法）：兩種夾都量得到，跑起來的只多 4 樣。代價：demo 有 4 塊，不是 3 塊。
- b）只留跑起來的那塊；原始碼夾只要求「可以被 call」，不另立模組。代價：量不出一個原始碼夾缺 llm、tools。
- c）併成一塊，`say`、`ask`、`state`、`.aos/proc` 都改成可有可無。代價：量不出一隻跑起來的 agent 缺 say。

**題 4：demo 要不要包含 agent？**——**已回 (a)**，定・12-05 第 28 段（上次的題 2，模組變少了，還適用）
- a）包含（這版的做法）。**推薦**：兩個實驗都跑得動、量得到真東西。代價：demo 4 塊。
- b）demo 只有 kernel＋proc，agent 從測試版開始。代價：demo 看不到 aos 要做的主角。

### 小【擬】（三條一批）

第一批：
1. 全用 `.schema.json`，一個模組一個檔；成員只在要求 x、r、是夾時寫 `mode`，`owner`、`group` 不寫（＝不管）。
2. `ctl` 是執行的工具，跟 `procs_ctl` 一樣（12-04 第 21 段）。
3. `prompts` 在就好（agent-first 題 2 的程式、夾兩種都合），`tools` 要是夾。

第二批：
4. 測試版沒有 kernel 那塊（demo 已有 12-04 第一版的全部）。
5. 「本身也活著的 kernel」不出模組，用的人自己疊（就是 mod 的例子 klive）。
6. `.aos/decl` 放在 agent-test，只要在；原始碼夾的 decl 等正式版定了格式再要求。

第三批：
7. 名字 `<種類>-<階段>`：`demo`、`test`、`release`；DLC 用 `<種類>-<功能>`。
8. agent-demo、agent-test 自己寫 `name`（第 5 節第 1 條）。
9. 「不是殭屍」由用的人另外查，介面不管。

## 7. 夾裡有什麼

```
v2/
├── design.md   這份
├── iface/      6 個 .schema.json
├── fits        轉接（同第一版）
├── run.sh      25 項；物件建在 work-XXXXXX，跑完刪掉、行程收乾淨
└── out.txt     上一次的結果（家機 12-05）
```
