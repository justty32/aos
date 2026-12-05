kernel、proc、agent 介面第二版：照 demo → 測試版 → 正式版 → DLC → mod 分階段，做到正式版，總共 9 個模組（12-05 第 24、25 段）。
使用者原話見 `../../../proto8/thinking/2026-12/05/介面表示規範-1205.md` 第 23～29 段。

# kernel、proc、agent 介面：按階段切（第二版，12-05）

**結論：9 個模組，demo 4 個、測試版 2 個、正式版 3 個，全用 `.schema.json` 寫，一個模組一個檔。用第五版 `aos-fits` 量，`./run.sh` 39 項都照預期（`out.txt`），其中 15 項量的是真的東西（kernel-first-1204 的 root kernel、它起的 `sleep` 與 `good-proc`、它起的 agent-first-1204 alice，與兩個原始碼夾）。** DLC、mod 只寫規劃。第一版（上一層夾，20 個模組）不刪不改。

**正式版（12-05 下午加）**：三塊各疊在前一階段上，把「在就好」換成有內容的要求——`proc-release`（`state` 至少有 `aos_name`、`aos_pid` 兩行；`ctl` 不認得的字退 2）、`kernel-release`（多一個 `ns`：它給的世界，一行一個掛載）、`agent-release`（`.aos/decl` 是一份可讀的檔，內容一個 JSON 物件）。**內容 `aos-fits` 量不到**（規範 §8.5），量得到的只有 `ns` 要在、要能讀，`.aos/decl` 要是檔、要能讀；內容只寫在每塊的 `description`。kernel-first、agent-first 都不合正式版（沒有 `ns`、沒有 `ctl`），是預期的。四道大題（第 6 節題 5～8）等你回。

- 依據：使用者 12-05 第 24 段（逐字）「把他當遊戲設計來思考介面設計，先有基礎玩法demo，然後是測試版，正式版，再來是各種dlc，還有開放mod介面」；第 25 段（逐字）「二十個小模組太多了，就按照我剛剛的分法，重新設計。」
- **按階段切、每階段怎麼分、名字，都是我擬的【擬】**；成員本身的根據照第一版（12-04 第 7、13、15、17、21 段，12-05 第 8 段等），寫在第 2 節。

## 1. 疊層圖

```
mod     開口：任何人用 $override 疊、$ref 引用，不必動這 9 個檔（run.sh 第 2 節的 klive）
DLC     可選，每個一塊（只規劃）
────────────────────────────────── 以下做出來了 ───
正式版  proc-release   = proc-test + state 至少 aos_name、aos_pid 兩行；ctl 不認得的字退 2   （內容量不到）
        kernel-release = kernel-demo + ns（r，一行一個掛載）
        agent-release  = agent-test + proc-release + .aos/decl 是可讀的檔（一個 JSON 物件）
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

## 2. 九個模組

| 模組 | 階段 | 成員 | 根據 |
|---|---|---|---|
| `proc-demo` | demo | `.aos/proc` 在（斷了＝不在） | 名冊每格看 `.aos/proc`：定・12-04 第 17、21 段（跟 12-05 第 8 段的衝突見題 1） |
| `kernel-demo` | demo | `exec`（x）、`procs/`（夾，每個成員合 proc-demo，`.aos` 不算成員）、`procs_ctl`（x） | 必須只有 exec、其餘可選：定・12-04 第 15 段；`procs_ctl` 是 call 的小程式：定・12-04 第 21 段；demo 三樣都要：【擬】 |
| `agent-src-demo` | demo | `.aos/.meta/call`（x）、`llm`（x）、`prompts`（在就好）、`tools`（夾） | 資料夾被 call 看 `.aos/.meta/call`：定・12-04 第 13 段；`agent(llm, prompts, tools)` 是使用者 11-06 的；其餘【擬】 |
| `agent-demo` | demo | agent-src-demo＋proc-demo＋`say`（x）、`ask`（x）、`state`（r） | `say` 必須：12-03 第 4 題（定）；跑起來的跟原始碼同形、`ask`、`state`：【擬】（agent介面規劃-1204） |
| `proc-test` | 測試版 | proc-demo＋`ctl`（x）、`state`（r） | proc 直接用 `X/ctl`、`X/state`：定・12-05 第 8 段；ctl／state 歸 aos proc：定・12-04 第 7 段；ctl 是執行的：【擬】 |
| `agent-test` | 測試版 | agent-demo＋proc-test（多 `ctl`）＋`.aos/decl`（在就好） | `.aos/decl` 是 meta 宣告檔：定・12-04 第 5 段；格式不管：【擬】 |
| `proc-release` | 正式版 | proc-test＋內容：`state` 一行一個「名稱: 值」、至少 `aos_name`、`aos_pid`；`ctl <字>` 退 0＝做完、不認得的字退 2 並在 stderr 印一行；**不規定認哪個字**（量不到，只寫在 description） | 「名稱: 值」、`aos_` 開頭是標準行、`aos_name`、`aos_pid`：11-25 草稿（定）；agent-first 的 state 本來就有這兩行；不認得的字要讓呼叫失敗：11-25 草稿第 6 節（定，當時 ctl 是寫入的檔）；不規定字：12-04 第 14 段「普通人只要知道我能起、能kill」；挑哪兩行、退 2：【擬】，題 5、6 |
| `kernel-release` | 正式版 | kernel-demo＋`ns`（r）：在這裡起的 proc 看到的世界，一行一個掛載（照 aos-daemon `procs/<名>/ns`）；空檔＝跟 kernel 自己看到的一樣 | 「最重要的就是namespace」：定・12-04 第 2 段；kernel＝機制＋一個 namespace：定・proto9 spec 第 41 條；`ns` 這個名字：定・11-26（aos-daemon）；放在 `K/ns`、空檔的意思：【擬】，題 7 |
| `agent-release` | 正式版 | agent-test＋proc-release＋`.aos/decl` 是檔、能讀（`-r????????`），內容一個 JSON 物件，key 不規定 | `.aos/decl` 當 meta 宣告檔：定・12-04 第 5 段；舊的 `.aos/decl/<名>` 那套丟棄、「或許會換成普通的json」：12-04 第 7 段；agent-first 的 `decl/alice.json` 就是一個 JSON 物件；key 不規定：【擬】，題 8 |

寫法（【擬】）：每個檔頂層 `".aos"` 有 `name`、`description`、`mode: d?????????`、`all_required: true`；成員只在要求 x、r、是夾時寫 `mode`；**`owner`、`group` 一個都不寫＝不管**（`.schema.json` 沒寫就不查）。第一版的 `.aos/{mode,owner,group}` 一大堆檔，這版一個都沒有。

## 3. 量了什麼（`./run.sh`，39 項照預期）

- **第 1 節（14 項）做出來的物件**：
  - kernel：缺 `procs`、`procs_ctl`；`exec` 沒 x；名冊有一格是檔；名冊有一格 `.aos/proc` 斷了，都回 1 並說哪裡。
  - proc：只有 `.aos/proc` 的合 proc-demo、不合 proc-test；`ctl` 沒 x 不合。
  - agent：`tools` 是檔不合 agent-src-demo；原始碼夾不合 agent-demo（沒有 say、ask、state、`.aos/proc`）。
  - 名字不存在回 2。
- **第 2 節（1 項）mod**：在 `iface/` 外面寫一份 `klive.schema.json`（`$override` kernel-demo、proc-demo），不動 6 個檔就疊出「本身也活著的 kernel」。做出來的假 kernel 沒有 `.aos/proc`，回 1。
- **第 3 節（9 項）做出來的物件對正式版**（`aos-fits` 只看名字與權限，不看檔裡寫什麼）：
  - kernel：有 `ns`（444）的合 kernel-release；沒 `ns`、`ns` 權限 000 的不合。
  - proc：第 1 節的 `P`（`ctl`、`state` 都是空檔）合 proc-release——**跟合 proc-test 一模一樣，因為正式版多的全是內容**；只有 `.aos/proc` 的不合。
  - agent：一隻做出來的 agent（`.aos/decl` 是檔）合 agent-test、agent-release；`.aos/decl` 換成夾的合 agent-test、不合 agent-release。
- **第 4 節（15 項）真的東西**（kernel-first-1204 的 `aos-kernel` 起 root kernel `R`，在裡面 exec 一支 `sleep`、kernel-first 的 `samples/good-proc` 與 agent-first-1204 的 alice）：
  - `R` 合 kernel-demo、klive。
  - `R/procs/sleep` 合 proc-demo，不合 proc-test（沒擺 ctl、state）。
  - `R/procs/alice` 合 agent-src-demo、agent-demo，不合 agent-test（agent-first 沒做 `ctl`）。
  - `agent-first-1204/alice/` 合 agent-src-demo、不合 agent-demo（它沒在跑）；`kernel-first-1204/samples/agent` 不合 agent-src-demo（只有入口，沒有 llm、prompts、tools）。
  - 正式版（5 項，都不合，照預期）：`R` 沒有 `ns`；`sleep` 沒有 `ctl`、`state`；`good-proc` 的 `ctl` 是具名管道（`prw-r--r--`，kernel-first 做在「ctl 是執行的」之前），連 proc-test 都不合；alice 沒有 `ctl`。alice 的 `.aos/decl` 連到 `decl/alice.json`，是能讀的檔，這部分合。
  - 只印、不量：`good-proc` 與 alice 的 `state`。alice 有 `aos_name`、`aos_pid`，內容合正式版；`good-proc` 寫的是 `name`、`pid`（沒有 `aos_`），內容不合——但這兩件 `aos-fits` 都看不到。
  - 收尾：`procs_ctl kill` 三隻、SIGTERM kernel、`wait`；跑完查過沒有殘留行程。
- `./fits` 是第一版那支 11 行的轉接（原樣載入第五版 `aos-fits`，名字改在這個夾的 `iface/` 找）。第 4 節要能寫的 cgroup。

## 4. 正式版怎麼做的，與後面的階段

**正式版（做了，成員與根據見第 2 節）**：每種一塊，以前一階段為底（`$override`），只加最少的：

- **proc-release**：規劃寫的是「`ctl` 至少收 `stop`」，做的時候改成**不規定字**（題 5）：12-04 第 14 段說停、繼續「都是後續的事情」，`stop` 留給 DLC `proc-life`。正式版對 `ctl` 只要求「不認得的字退 2」，叫的人才分得出「它不會」與「做了」。
- **kernel-release**：只加 `ns`。機制（cgroup、cpu…）照第 41 條「依各 kernel 的實作而各有不同」，不進正式版，留給 DLC `kernel-mech`。名冊每格仍只要 proc-demo（kernel 起的普通程式不會擺 `ctl`、`state`）。
- **agent-release**：`.aos/decl` 從「在就好」變成「一份能讀的檔，一個 JSON 物件」。哪些 key 不定（12-04 第 5 段「細節後續再設計」）。
- 內容的要求寫在每塊（與 `ctl`、`state`、`ns`、`decl` 各自）的 `".aos"` 的 `description`。規範的另一條路 `format`（值是一個介面名）沒用：要先有一個描述「名稱: 值」這種內容的介面，而且基礎檢查也不看（§8.5），只多一個檔。
- **量不到的**：`state` 有沒有那兩行、`ctl` 不認得的字退不退 2、`ns` 的每一行、`decl` 是不是 JSON。`run.sh` 第 4 節把兩隻真 proc 的 `state` 印出來給人看，不算分。要量就得另寫一支看內容的檢查，這次沒做（不擴充檢查程式）。

**DLC**（每個一塊，可選；不裝也是完整的 kernel／proc／agent）：
- `kernel-mech`：cgroup、net、seccomp 這類機制（proto9 spec 第 41 條）；
- `proc-life`：停／繼續、`procs_ctl stop/start`、persists（12-04 第 14、15 段：後續）；
- `agent-talk`：`listen`、`chat`、`say.in`（投遞，頂層 spec 第 2、3 條）、`cancel`。

**mod**（開口，不是模組）：
- 用規範現有的兩樣：`$override`（以某塊為底再加）、`$ref`（某個成員就是某塊）；名字不固定的成員用 `additionalProperties`。
- 規矩：只疊不改原檔；改了出新名，不覆蓋。
- 別人的 mod 放在別處時，`$override` 寫檔路徑就好（第 2 節的 klive 寫絕對路徑）。

## 5. 規範寫不出來、或要小心的地方（沒改規範）

1. **多個底時，後面那個底的 `.aos/name` 會蓋掉前面的。** agent-demo 以 agent-src-demo、proc-demo 為底，沒寫自己的 `name` 時組出來叫 `proc`。所以 agent-demo、agent-test、agent-release 自己再寫一次 `name: agent`。
2. **`x`、`r` 只說得出「擁有者有」**，說不出「叫的人能」。
3. **「不是殭屍」量不到**（定・12-04 第 21 段）；`aos-fits` 只看檔案系統。
4. **名冊每格只能同一種**：`additionalProperties` 一份套全部，所以只能要求共同的 `.aos/proc`。
5. **`all_required` 會傳進 `$ref` 換進來的那段**（規範 §5.8 h）：名冊得自己寫 `"required": []`，不然每格要有的東西會被算錯。
6. **12-05 第 8 段跟 12-04 對不上**：proc 是 `.aos/proc` 還是 ctl／state。這版照上次推薦的 a：demo 看 `.aos/proc`，測試版加 ctl／state。見題 1。
7. 第一版的「連結過去不能補說明」「放寬權限要每個夾寫三個檔」，改用 `.schema.json` 後都沒了；代價是 `.schema.json` 不能引用資料夾寫的介面（定・12-05 第 19 段），這 9 塊之間只能互相引用。
8. **正式版的 proc 跟測試版量起來一樣。** proc-release 多的全是內容，`aos-fits` 看不出差別：一個 `state` 是空檔的 proc 也合正式版。
9. **`description` 是給人看的，沒有機器能讀的寫法。** 「至少 `aos_name`、`aos_pid`」寫成英文句子；以後要量，得另外有寫法（例如 `format` 指到一個內容介面），規範沒有。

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

**題 5（正式版）：proc 的 `ctl` 正式版要認哪些字？**
- a）**不規定字**，只要求「不認得的字退 2、stderr 印一行」。**推薦**（這版的做法）：12-04 第 14 段停、繼續是後續；每隻 proc 自己定字。代價：拿到一隻陌生的 proc，不知道對它的 `ctl` 能說什麼，只能試。
- b）至少認 `stop`（做完手上這一步就結束，11-25 草稿的意思）。代價：kernel-first 的 good-proc、以後每隻 proc 都得做 `stop`；跟 12-04 第 14 段「停是後續」對不上。
- c）照 11-25 草稿全收：`stop`、`pause`、`resume`。代價：最重，三個字每隻都要做，DLC `proc-life` 就沒東西了。

**題 6（正式版）：proc 的 `state` 至少要哪幾行？**
- a）`aos_name`、`aos_pid` 兩行。**推薦**（這版的做法）：agent-first 的 alice 已經有；11-25 定過這兩行。代價：看不出它在不在忙（agent 自己另寫 `stage`）。
- b）再加 `aos_phase`、`aos_started_at`（11-25 草稿的整批）。代價：`aos_phase` 的值（running／paused／stopping）牽涉停、繼續，那是後續。
- c）一行都不規定，只要「名稱: 值」。代價：沒有共同的一行，連「這是誰」都要各自猜。

**題 7（正式版）：kernel 的 namespace 怎麼擺？**
- a）`K/ns`，能讀，一行一個掛載（照 aos-daemon `procs/<名>/ns`），空檔＝跟 kernel 自己看到的一樣。**推薦**（這版的做法）：名字與寫法 aos-daemon 已經有；kernel-first 這種沒換世界的 kernel 擺一個空檔就合。代價：一行的欄位這次沒定；aos-daemon 的 `ns` 是每隻 proc 一份，這裡是每個 kernel 一份（kernel 起的每隻看到同一個世界）。
- b）`K/ns.json`（同一張表的 JSON）。代價：多一種格式；殼裡 `cat` 不好讀。
- c）正式版不要求，namespace 跟機制一起進 DLC `kernel-mech`。代價：正式版的 kernel 跟 demo 一樣，「最重要的就是namespace」量不到也看不到。

**題 8（正式版）：`.aos/decl` 正式版要什麼格式？**
- a）一份能讀的檔，內容一個 JSON 物件，key 先不定。**推薦**（這版的做法）：12-04 第 7 段「或許會換成普通的json」；agent-first 的 `alice.json` 已經合。代價：key 不定，讀的人只知道是 JSON，不知道裡面有什麼。
- b）用介面規範本身寫（一份 `.schema.json` 的內容，或一個資料夾）：`.aos/decl` 就是這隻 agent 的介面，`aos-fits` 能拿它量 agent 自己。代價：碰到 12-05 第 8 段「實現了哪些介面、宣稱」那塊（說了先不用）；`aos-fits` 只認 `.schema.json` 結尾的檔名，`decl` 得改名或連結。
- c）正式版還是只要在，格式留到 DLC。代價：正式版的 agent 跟測試版量起來一樣。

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

第四批（正式版）：
10. 正式版三塊：proc-release、kernel-release、agent-release；agent-release 以 agent-test、proc-release 為底。
11. 內容的要求只寫在 `description`（英文），不用 `format`、不另寫內容的檢查；`run.sh` 只把真 proc 的 `state` 印出來給人看。
12. kernel-release 的名冊每格還是只要 proc-demo（kernel 起的普通程式不必有 `ctl`、`state`）。

第五批（正式版）：
13. 機制（cgroup、cpu、mem…）不進正式版，留給 DLC `kernel-mech`（第 41 條：各 kernel 各有不同）。
14. `ctl` 不認得的字退 2（跟 `aos-fits`、kernel-first `procs_ctl` 的「寫錯」同一個碼）。
15. `.aos/decl` 要能讀（`-r????????`）、要是檔：連結過去的檔也算（alice 就是連結）。

## 7. 夾裡有什麼

```
iface-modules-1205/
├── README.md   這份
├── iface/      9 個 .schema.json（demo 4、測試版 2、正式版 3）
├── fits        轉接（同第一版）
├── run.sh      39 項；物件建在 work-XXXXXX，跑完刪掉、行程收乾淨
└── out.txt     上一次的結果（家機 12-05 下午，加正式版後重跑）
```
