使用者 12-06 晚「一個同時實作 agent、proc、tool、kernel 四種介面的 agent，再拿來搭配組合」的施工書：四個介面的現況與缺口、四合一 agent 的兩棵樹、三種主劇本加九種追加組合、邊緣狀況、五刀施工順序、三題待裁（線 quad-plan-1206，fable，只讀只想，沒改程式）。

← [2026-12-06](README.md)｜規範：[proto9/spec/iface.md](../../../../proto9/spec/iface.md)、[proto9/spec/README.md](../../../../proto9/spec/README.md)（第 13～21 條）｜上一份：[agent-tool基於介面-1206](agent-tool基於介面-1206.md)

# 四合一 agent：同時是 agent、proc、tool、kernel

## 使用者原話（12-06 晚，逐字）

> 對了，可以試試看，關於一個同時實作了agent,proc,tool,kernel等介面的agent，包括原始碼和執行時都實作了這四種。然後以此做搭配組合，agent當kernel管理agent，agent呼叫作為tool的agent定義與執行中的agent提供的特定功能

稍後追加（經頂層轉，逐字）：

> 可以嘗試更多組合

相關的舊話（都是他的，逐字）：

- 12-06 晚：「都先按照推薦，我人還在外面玩。對了，.aosm不要濫用，以及可以去做結構化參數了，善用json和json schema」
- 11-29 深夜（spec 第 21 條）：「也就是把這個agent當kernel去起proc，agent本身也可以把自己當kernel去起proc」
- 11-29 深夜（spec 第 19 條）：「我希望兩個就是同一種東西，只要符合佈局就是。」（還沒跑的 kernel 與活著的 kernel）
- 12-01（spec 第 13 條）：「只要你有.aos/kernel，那我們應該可以使用.aos/kernel/exec，讓你做為kernel，去啟用另一個proc。」

全文標記：沒有標的都是【擬】（這份的讀法與實作抉擇，接手的實作線照做，使用者看到可以撤）；「定」才是他說過的。要他裁的三題在第七節。

## 結論

1. **做得出來，而且大半是現成零件拼的。** 跑起來的 agent 那一格（`K/procs/<名>`）跟 `aos-kernel` 擺的東西**沒有一個名字相撞**（agent：`say ask ctl state prompts llm tools`；kernel：`exec procs/ procs_ctl ns`），所以同一個夾可以同時合 agent、proc、kernel 三份現有介面；tool 那面加一格 `funcs/`。
2. **四個介面現在有三個半**：agent（原始碼、跑起來）、proc（跑起來）、kernel（跑起來）、tool（另一條線 tool-iface-1206 做好了還沒交）都有；**缺的是「原始碼夾的 proc／kernel 面」沒有介面**（第七節第 1 題），以及「照 spec 第 13、14 條的 `.aos/kernel/exec`」沒有介面檔量它（補一份一個葉子的小介面 `kernel-13`）。
3. **真正相撞的不是名字，是「執行這個夾」的意思**：agent 說是問一句（`ask`），tool 說參數是一包 JSON，kernel 說是起東西。解法：整夾的入口維持 agent 的意思；kernel 走 `exec`；tool 走另一格 `funcs/`（裡面每支都是正規的 tool）。
4. **跟 aos-daemon 的 kernel 只對得上 `.aos/kernel/exec` 這一點**：daemon 的 `ctl` 是「寫一行進去」的檔，agent 的 `ctl` 是執行檔，同名不同種；四合一照介面這一邊（`procs_ctl`），不學 daemon 的 `ctl`、`status`、`events`。
5. **最大的坑是卡死**：agent 一次只做一件事，叫工具時整隻停住。兩隻互問、或被管的回頭問老闆，就互等到天荒地老。所以逾時與遞迴上限不是加分題，是第 5 刀必做。
6. **施工 5 刀**（第六節）：第 1 刀（agent＋proc＋kernel 三合一）不用等 tool-iface-1206，現在就能開；第 2～5 刀都要它先交件。全部放 `proto9/experiments/quad-1206/`，假模型跑通。

## 一、四個介面：現在有沒有、在哪、缺什麼

| 介面 | 原始碼夾（還沒跑） | 跑起來的夾 | 缺什麼 |
|---|---|---|---|
| **agent** | 有：`iface-modules-1205/iface/agent-src-demo`（介面檔）、`iface-dir-1206/iface/agent-src-demo/`（資料夾寫法，入口連回前者）。要 `.aos/.exec` 能執行、`llm` 能執行、`prompts`、`tools/` | 有：`iface-way2-1206/agent-running/`（剛完善，9483ab9c7；會執行對方的 `ctl`、`prompts`）、`iface-modules-1205/iface/agent-release` | 不缺。`agent-running` 說不出「要有 `.aos/.exec`」是已知的洞，照舊 |
| **proc** | **沒有**。proc 介面要的是 `.aos/proc`（連到 `/proc/<PID>`），還沒跑的東西沒有 PID | 有：`proc-demo`（`.aos/proc`）、`proc-test`／`proc-release`（加 `ctl`、`state`） | 原始碼那面怎麼讀要他裁（第七節第 1 題）。推薦不另寫介面：「`aos-call` 叫得動、起了之後那格合 proc」就算，叫得動這件事 tool 介面第 2 條已經在量 |
| **tool** | 有（未交）：`proto9/iface/tool`——`T` 叫得動＋旁邊 `T.json`（`name`、`description`、`inputSchema`）。原始碼夾 `S` 加旁邊的 `S.json` 就合 | 有（未交）：`proto9/iface/tools`——一個夾裡每支都合 tool。跑起來的夾用它量 `P/funcs/` | 介面不缺；缺的是「跑起來的 agent 把功能擺在哪」的約定（`funcs/`，第二節）。**依賴 tool-iface-1206 交件** |
| **kernel** | **沒有介面**。只有條文（第 19 條「配方與活著的是同一種東西」）與先例（`aos-boot-1130` 的 `root/.aos/kernel/exec`：給 CMD 就臨時起、跑完收） | 兩套佈局：甲＝介面這邊 `kernel-demo`／`kernel-release`／`kernel-ns`（`exec`、`procs/`、`procs_ctl`、`ns`），`py/aos-kernel` 合；乙＝spec 第 13、14 條的 `K/.aos/kernel/exec`，`aos-daemon`、pack 照這個，**沒有介面檔量它** | 補一份 `kernel-13`：資料夾寫法，只有一個葉子 `.aos/kernel/exec`（要能執行）。原始碼夾、跑起來的夾、aos-daemon 的目錄都能拿它量 |

兩種形態各合哪幾份：

| 形態 | 合的介面 |
|---|---|
| 原始碼夾 `S`（連同旁邊的 `S.json`） | `agent-src-demo`、`tool`（`iface-check tool S`）、`kernel-13`（配方入口，等第 1 題）；`S/tools`、`S/funcs` 各合 `tools` |
| 跑起來的夾 `P` | `agent-running`、`agent-release`、`proc-release`、`kernel-release`、`kernel-ns`、`kernel-13`；`P/funcs`、`P/tools` 各合 `tools` |

另外寫兩份**組合介面**當一鍵驗收：`quad-src/`、`quad-running/`，都是「只有入口」的介面夾（規則 4）：入口是一支 sh，逐份叫 `iface-check 上表那幾份 目標`，全 0 才 0，哪份不合照印。不發明新機制、不動 `.aosm`。

## 二、四合一 agent 的兩棵樹

### 原始碼

```
defs/                         一夾定義；整夾合 tools 介面（每個定義都是一支工具）
├── quad/                     S
│   ├── .aos/.exec            → quad-agent（入口。agent：被 kernel 起；tool：被叫；見下「一個入口三種叫法」）
│   ├── .aos/decl             一份 JSON 物件（agent-running 要它在）
│   ├── .aos/kernel/exec      kernel 配方入口：給 CMD 就臨時起一隻自己、在它裡面跑 CMD、跑完收（等第 1 題）
│   ├── llm                   → fake-llm
│   ├── prompts/0000-system
│   ├── tools/                它能用的工具（合 tools）
│   └── funcs/                它跑起來後額外提供的自訂功能（合 tools；可以是空的）
└── quad.json                 tool 描述：{"name": "quad", "description": …, "inputSchema": {"text": 字串}}
```

### 跑起來（`P＝K/procs/<名>`）

```
P/
├── .aos/proc → /proc/<PID>   proc（外面的 kernel 擺的）
├── .aos/.exec → ../ask       agent（執行整夾＝ask）
├── .aos/decl                 agent
├── .aos/kernel/exec          kernel（第 13、14 條）：一支兩行的 sh，轉給 P/exec
├── state、ctl                proc-release 與 agent 共用（本來就同一份要求）
├── say、ask、prompts、llm    agent
├── tools/                    agent：我能用的。真的資料夾，裡面逐支連回 S/tools（見衝突 6）
├── funcs/                    tool：我提供的。合 tools 介面
│   ├── ask、ask.json         內建：問一句、等答案        {"text"}
│   ├── say、say.json         內建：交代一句、不等        {"text"}
│   ├── prompts、prompts.json 內建：看到目前為止的對話    {}
│   ├── state、state.json     內建：看狀態                {}
│   └── <自訂>、<自訂>.json   從 S/funcs 帶過來
├── exec、procs/、procs_ctl、ns   kernel-release＋kernel-ns（aos-kernel 擺的）
└── .agent.sock、.sock        實作，不是介面
```

### 相撞的地方與怎麼辦

| # | 撞在哪 | 怎麼辦 |
|---|---|---|
| 1 | **「執行這個夾」三種意思**：agent 介面＝`ask 一句話`；tool 的叫法＝argv 一包 JSON；kernel 的 `K CMD`（第 15 條，選配）＝起 CMD | 整夾入口維持 agent 的（先定的）。kernel 不宣告 `K CMD`，走 `exec` 與 `.aos/kernel/exec`。跑起來的 tool 面不走整夾，走 `funcs/`。這也補上 tool 規範第 5 節記的洞（「跑著的 agent 連進 tools/，被問的是整段 JSON 文字」） |
| 2 | **`ctl`**：agent／proc 的是執行檔（`ctl stop`）；aos-daemon 的是寫入檔（寫一行指令） | 同名不同種，一個夾只能選一種。照介面這邊。管理指令走 `procs_ctl`。結果：四合一合不了 aos-daemon 那套目錄，只共用 `.aos/kernel/exec` |
| 3 | **tool 的描述放「旁邊」，kernel 的 `procs/` 規定「每個成員都是 proc」**：`P` 的旁邊就是 `K/procs/`，放一份 `P.json` 會讓 K 不合 kernel 介面 | 跑起來的夾**不能整隻當一支 tool**，功能只能放夾裡的 `funcs/`。原始碼夾沒這問題（`defs/` 是自己的地方） |
| 4 | **tool 的 `name` 要等於檔名**：把 w1 的 `funcs/ask` 連進老闆的 `tools/w1-ask`，描述裡的 name 是 `ask`、對不上 | 掛進來時描述不能連結，要另寫一份改了 name 的（第三節 c 的 `mount`） |
| 5 | **`P/funcs/ask` 被人從別處連過去叫時找不到 P**：現有 `agent-client` 靠 argv[0] 的路徑認 P，經別人的連結就認錯 | `funcs/` 裡每支是 agent 起來時寫的小殼（sh，P 的絕對路徑寫死在裡面），不是連結 |
| 6 | **`P/tools` 現在是連到 `S/tools` 的連結**：動態掛一支工具＝改到定義夾，同定義的每一隻一起多一支 | 四合一的 `P/tools` 是真的資料夾，起來時逐支連回 `S/tools` |
| 7 | **`aos-kernel` 不肯進有活行程的格**（`.aos/proc` 指著別人就拒絕起），收攤時還會把 `.aos/proc` 刪掉 | 改 `py/aos-kernel` 兩行：那個活行程是我的上一層（`getppid`）就照起；`.aos/proc` 不是我擺的就不刪。原有 98 項測試要照過 |
| 8 | `prompts`：原始碼是資料夾、跑起來是程式 | 已知，兩棵樹本來就不同，不處理 |
| 9 | aos-daemon 的 `procs/<名>/state` 是 `alive`／`dead`，agent 的 `state` 是「名: 值」 | 只有 daemon 來管四合一時才撞；這輪不做（第三節 r） |

### kernel 那面怎麼來

agent 起來時另起一支 `aos-kernel P` 當子行程（不是寫進 agent 的迴圈裡）。原因：agent 叫工具時整隻停住，工具裡又要 `P/exec` 起東西——kernel 若跟 agent 同一條執行緒就自己等自己。子行程繼承 agent 的 cgroup，所以外面 kill 這隻 agent 時整串一起收。

### 一個入口三種叫法（`quad-agent`，從 `py/agent` 抄來改）

用「我是不是被 kernel 起在自己的格裡」（`AOS_NAME_PID` 等於自己的 PID）來分，**不猜參數**：

| 怎麼被叫 | 做什麼 |
|---|---|
| `K/exec S`（在格裡、沒參數） | 常駐：起 kernel 面、擺 `funcs/`、照舊跑迴圈 |
| `K/exec S --once --depth=N --deadline=T '{"text": …}'`（在格裡） | 短命：照常駐起來，把那句話當第一句，答案印到 stdout 就結束（0；模型失敗 1；超過死線 124） |
| `aos-call S '{"text": …}'`（不在格裡＝被當 tool 叫） | 找呼叫者的 kernel 面（`$AOS_SELF/exec` 在而且能執行），轉成 `$AOS_SELF/exec S --once …`；呼叫者不是 kernel 就拒絕（125，一行原因）。參數不是 JSON 物件一律拒絕（2） |

深度與死線走**參數**不走環境變數：`K/exec` 起的東西拿的是 kernel 的環境，不是叫的人的（第四節「環境」）。

## 三、搭配組合

每個劇本都用假模型（`fake-llm` 的 `use 工具 {JSON}`）驅動，寫進 `run.sh` 驗。

### 主劇本（使用者點名的三種）

**a. agent 當 kernel 管理 agent**

- 劇本：根 kernel `K0`（`py/aos-kernel`）起 `boss`（四合一）。boss 的 `tools/` 有四支管理工具，都只是包一層 `P/exec`、`P/procs_ctl`：`spawn {"def", "name"}`（起一隻常駐的，等它的 `say` 出現才回）、`ps {}`、`stop {"name"}`（客氣：`ctl stop`）、`kill {"name"}`（硬：`procs_ctl kill`）。問 boss：`use spawn {"def": "worker", "name": "w1"}` → `use ps {}` → `use kill {"name": "w1"}`。
- 名字怎麼指定：kernel 用目標的檔名當格名。`spawn` 先做一個叫 `w1` 的連結指向定義夾，再 `P/exec 那個連結`，不用改 kernel。
- 驗：`boss/procs/w1` 出現，合 `agent-running`、`proc-release`；boss 那格合 `kernel-release`、`kernel-13`、`quad-running`；`ps` 的答案有 w1；kill 後那格當場不見、行程不在。
- **跟 aos-daemon 對得上嗎**：只對得上 `.aos/kernel/exec`。有編好的 aos-daemon 時加兩項：`kernel-13` 量 daemon 目錄＝0、`kernel-demo` 量它＝1（缺 `exec`、`procs_ctl`），把「兩套 kernel 佈局只有這一點交集」印成實測；沒編就印一行跳過。

**b. agent 把另一隻 agent 的定義當 tool 叫**

- 劇本：boss 的 `tools/helper` 連到 `defs/helper`、旁邊 `helper.json`。問 boss：`use helper {"text": "hi"}`。`tool-call` 驗參數 → `aos-call` 跑定義夾的入口 → 入口發現不在格裡、boss 有 kernel 面 → 在 boss 裡起一隻短命的 helper → 答完就走（等第 2 題；推薦短命）。
- 驗：boss 的答案含 `tools said: answer to: hi`；把假模型放慢時 `boss/procs/helper` 看得到、合 `agent-running`；答完那格不見；參數不合 schema 時 helper **沒被起**、boss 的對話裡有 `ArgumentsBad`；呼叫者不是 kernel（拿普通的 alice 叫）時回 125。

**c. agent 把執行中的 agent 提供的功能當 tool 叫**

- 劇本：w1 常駐。boss 用 `mount {"name": "w1"}` 把 `boss/procs/w1/funcs/` 每支掛成自己的 `tools/w1-<功能>`（執行檔用連結，描述另寫一份改 name）。問 boss：`use w1-ask {"text": "hello"}`、`use w1-state {}`。
- 驗：答案帶 w1 的回話；`w1/funcs` 合 `tools` 介面；`tool-ls boss/tools` 列得出 `w1-ask`；w1 被 kill 後 `tool-ls` 把 `w1-*` 藏起來（斷掉的連結不合 tool 介面）、boss 照跑；模型硬叫回 127。

### 追加組合（使用者「可以嘗試更多組合」）

| # | 組合 | 一句劇本 | 驗什麼 | 難度 | 做不做 |
|---|---|---|---|---|---|
| d | **kernel 管 kernel（巢狀）** | boss 起 mid（也是四合一），mid 起 w | 三層的格都合各自介面；從最上面 kill mid，w 一起不見；`ctl stop` mid，w 也收 | 低（第 1 刀做完幾乎白送） | **做**，第 2 刀 |
| e | **收養**：別的 kernel 起的 agent 被 boss 收進名冊 | `K0` 起 w；boss `procs_ctl add w <P> kill` | `boss/procs/w` 是連結、合 proc 與 agent 介面；boss kill 它之後兩邊的格都不見；沒勾 `kill`（`none`）時 boss 殺不動，回 1；兩個 kernel 都有它時誰收屍 | 低（`add` 與 obey 現成） | **做**，第 2 刀 |
| l | **agent 當 kernel 起普通程式** | `run {"argv": ["sleep", "60"]}`：boss 在自己的 kernel 面起一支普通程式，回格名 | 名冊有它、合 `proc-demo`；`kill` 連它生的一起收——正好補 tool 規範已知的洞 4（工具的子行程收不乾淨） | 中 | **做**，第 2 刀。注意：這等於給模型一支 shell，只在假模型下試，README 標明 |
| f | **一隻同時當多隻的 kernel，又把它們全當 tool**（扇出） | boss spawn w1、w2、w3 並自動 mount，同一輪 `use w1-ask …`、`use w2-ask …` | 依序做完、答案都回來；殺掉 w2 之後清單自動少一組、其他照常 | 中 | **做**，第 4 刀 |
| k | **被管的回頭用老闆的功能**（向上回報） | w1 的 `tools/boss-say` 連到 `boss/funcs/say`；w1 做完 `use boss-say {"text": "done"}` | boss 下一輪的對話裡看得到；改用 `boss-ask` 而 boss 正在等 w1 時會互等（第四節），要靠逾時解 | 低 | **做**，第 4 刀（`say`）；`ask` 那半放第 5 刀當卡死案例 |
| h | **原始碼夾同時當 tool 與 kernel 配方** | 同一個 `defs/quad`：在別人 `tools/` 裡被叫；又 `defs/quad/.aos/kernel/exec sleep 1` 臨時起自己跑 CMD | `kernel-13` 與 `tool` 量同一個夾都 0；配方跑完沒有殘留行程與格 | 中 | **做**，第 3 刀；**等第 1 題**（他選丙就不做） |
| g | **tool 回頭當 kernel**（被叫的短命 agent 自己再起 agent） | helper 的 `tools/` 也有 `helper`；`use helper {"text": "use helper {…}"}` | 每一層都住在上一層的 `procs/` 裡；到深度上限那層回錯誤、一路傳回；整串收乾淨 | 低 | **做**，第 5 刀（就是遞迴那一題） |
| i | **tool 鏈**：a → b 的定義（短命）→ c 的功能（常駐） | a `use b {"text": "use c-ask {…}"}` | 答案一路傳回 a；整條鏈共用一個死線，c 慢到超過時每一層都在死線前回錯 | 低 | **做**，第 5 刀 |
| j | **兄弟互為 tool** | w1 掛 w2 的功能、w2 掛 w1 的；互相 `ask` | 互等、逾時解開、兩隻都還活著能接下一句；改 `say` 就不會卡 | 低 | **做**，第 5 刀 |

**跳過的（原因）**

| # | 組合 | 為什麼不做 |
|---|---|---|
| n | 換老闆：boss 要走，把 w 交給 boss2 繼續管 | `aos-kernel` 結束時一律收掉自己起的，被管的又住在它的 cgroup 底下；要做得加「放手不殺」的指令與搬 cgroup，是改 kernel 的工程，超出這輪。收養（e）只做得到「多一個管的人」，做不到「換人」 |
| r | aos-daemon 當最外層起四合一（真沙箱） | daemon 的 `procs/<名>/` 是 daemon 自己的資訊夾，agent 不能往裡擺東西，`ctl` 又撞名（衝突 2、9）。要先定「agent 的夾放哪」，是方向題。這輪只做 `kernel-13` 的量測 |
| o | agent 當另一隻的 `llm` | 有趣，但 llm 不在他點的四個介面裡，叫法（stdin 一包對話）也沒有介面。記著，不排 |
| p | 拿跑著的 agent 當介面（`iface-check P X`） | 今天就會發生而且結果很怪：規則 4 會跑 `P/.aos/.exec X`＝問它一句「X」，它有回答就算「合」。不是功能，是坑；第 5 刀放一項測試把這行為印出來，寫進 README 提醒 |
| q | agent 自己寫新工具、新定義再起 | 模型寫的程式直接以 agent 的身分跑，是方向題也最危險；不碰 |

## 四、邊緣狀況

**遞迴與互叫**

| 狀況 | 會怎樣 | 做法 |
|---|---|---|
| 把自己的定義當 tool（g） | 每叫一次多一層 agent 加一支 kernel，沒上限就一路生到資源用完 | `--depth` 每層加 1，超過上限（預設 3）那層不起、回 125 一行原因 |
| 互問（j、k 的 ask） | 兩隻都停在「等工具」那一格，誰也不會回 | 只有逾時解得開（下一列）。README 寫明：要互通用 `say`，`ask` 只能單向往下 |
| 自己叫自己的 `funcs/ask` | 自己等自己，必卡 | `mount` 拒絕掛自己；硬連的照逾時 |

**卡死與逾時**

- 現況：agent 叫工具沒有上限（tool 規範已知的洞 1），`ctl stop` 也要等。
- 做法：`quad-agent` 叫工具加一個統一上限（預設 30 秒，測試用環境變數調短），到了就殺那支工具（連它的行程組），模型看到 `error: 名 exited 124: timed out`。
- 短命 agent 殺不到：`K/exec` 那一頭被殺，kernel 裡那隻照跑（`aos-kclient` 的既有行為）。所以死線用 `--deadline=<絕對時間>` 傳下去，每一層自己到點就結束（124），整條鏈共用同一個死線。
- 常駐的被問到一半、問的人逾時走了：它照樣做完，答案沒人收（現有行為，答案還在它的 `prompts`）。
- tool-iface 線之後若自己做逾時，這裡改用它的。

**環境與權限**

- **被起的 agent 拿到的是「當 kernel 那隻」的整份環境**，含金鑰：`aos-kernel` 用自己的環境起東西，而它是 boss 的子行程。所以 boss 管的每一隻、它叫的每個短命 helper，都拿著 boss 的金鑰。這輪不擋（假模型沒有金鑰），第 5 刀放一項把它印出來（設一個記號變數，看被管的讀不讀得到）。真要隔開是 namespace 那層的事（aos-daemon 的路）。
- **誰摸得到 `P` 誰就能用**：`P/exec` 能以 boss 的身分起任何程式，`P/funcs/ask` 能叫它花模型的錢。全部 agent 同一個 Linux 帳號，這輪擋不了。
- **被管的可以往上爬**：w1 知道自己在 `…/procs/w1`，往上兩層就是 boss 的 `exec`、`procs_ctl`，能起兄弟、殺兄弟。spec 第 20 條說「起同級是選配」，這裡等於預設全開。只記下、印成一項測試。
- `mount` 掛進來的功能描述是對方寫的，會原樣給模型看（1024 字內）：被管的 agent 可以在描述裡對老闆的模型下指令。只記下。

**生命週期**

| 事件 | 被管的怎麼辦 | 驗 |
|---|---|---|
| 外面 kill boss | 整個 cgroup 一起收（boss、它的 kernel、被管的、短命的） | 第 1 刀 |
| boss 被 `ctl stop` | 做完手上這步 → 叫它的 kernel 收攤（kernel 收掉自己起的）→ 結束 | 第 1 刀 |
| boss 的 kernel 子行程自己死了 | boss 發現後記一行、退 1（kernel 面沒了就不是四合一）；外面的 kernel 清它留下的 | 第 5 刀 |
| boss 被硬殺、而且這台沒有可寫的 cgroup | 被管的變孤兒繼續跑（`py/README` 拿不準第 8 條的既有缺口） | 用現成開關 `AOS_KERNEL_NO_CGROUP` 印出來，不修 |
| 收養來的（e）boss 死了 | 不是 boss 起的，不收；原本的 kernel 照管 | 第 2 刀 |
| 被掛功能的那隻死了 | 連結斷掉，`tool-ls` 藏起來、stderr 一行原因 | 第 4 刀 |
| 短命 helper 還在跑、boss 收到 stop | stop 本來就等手上這步做完 | 第 3 刀 |

**量介面會執行對方的程式**

- `agent-running` 會跑目標的 `ctl`（不給字）與 `prompts`。boss 在收一隻不認識的 agent 之前量它＝用 boss 的身分與環境跑對方的程式。
- `tool`、`tools`、`agent-src-demo`、`kernel-demo`、`kernel-13` 都不執行目標，安全。所以**量原始碼夾是安全的，量跑起來的夾不是**。
- 這輪的做法：`spawn` 之前只量原始碼夾（安全的那幾份）；跑起來之後的量測只在 `run.sh` 裡做，boss 自己不量。要 boss 自己量就得加 `--run=no`（只比佈局）或交給被管那一格去量，等他有興趣再說。
- 反過來的坑見組合 p。

## 五、現成的輪子

這段憑記憶寫，沒上網核對；實作線第一步照規矩（使用者 11-27「實作的時候先上網去看看」）再查一次授權。都只借概念，不抄程式。

| 輪子 | 借什麼 |
|---|---|
| A2A 的 agent card（一份 JSON 列出這隻 agent 的技能） | 跟 `funcs/*.json` 同一個想法；我們用 MCP 的 tool 形狀就夠，不另抄欄位 |
| OpenAI Agents SDK 的「agent 當 tool」與 handoff | 印證 b 的讀法：叫一次、給一句、拿一個答案；它的 handoff（整段對話交出去）我們不做 |
| Erlang/OTP 的 supervisor | 「管的人死了底下怎麼辦」的幾種策略名字可以拿來對照；init 只做最小（spec 第 35 條），重起策略這輪不做 |
| MCP | 已經在用（tool 描述的形狀）；跑著的 agent 的 `funcs/` 之後要對外，包成一個 MCP server 是順的，不在這輪 |

## 六、施工順序（給接手的 opus 實作線）

**位置**：`proto9/experiments/quad-1206/`（`quad-agent`、`func-client`、`defs/`、`iface/`、`run.sh`、`out.txt`、`README.md`）。`proto9/py/` 只動第 1 刀那兩行。

**每刀共同的規矩**：`run.sh` 開頭 unset 所有 `AOS_*`；暫存樹起在 `~/.aos/scratch/quad-1206/run-*`；只 kill 自己記下的 PID、不用 `pkill`；活樹（`~/aos-home`）不碰；假模型、不連網；交件走 `commit-request`、不 push。任務書照 [06](../../../../wf/workflows/dispatch/aos-teams/06-公司WSL活樹與任務書硬規則.md) 貼九條硬規則。

| 刀 | 做什麼 | 驗什麼 | 等誰 |
|---|---|---|---|
| **1** | **三合一（agent＋proc＋kernel）**：`quad-agent`（抄 `py/agent`，起來時多起一支 `aos-kernel P`、擺 `.aos/kernel/exec`、收攤時先收 kernel）；`py/aos-kernel` 改兩行（衝突 7）；介面 `iface/kernel-13/`、`iface/quad-running/`（這刀先不含 tool 那份） | `P` 同時合 `agent-running`、`proc-release`、`kernel-release`、`kernel-ns`、`kernel-13`；`P/exec sleep 60` 起得來、`P/procs/sleep` 合 `proc-demo`；`P/.aos/kernel/exec true` 回 0；生命週期前兩列；`py/tests/run.sh` 原 98 項照過 | **不用等，現在能開**。`py/agent` 那條線正在改，抄的時候抄它交件後的版本，或先抄 HEAD、第 2 刀再跟上 |
| **2** | **agent 當 kernel**：管理工具 `spawn`、`ps`、`stop`、`kill`、`run`（各帶 `.json`）；`P/tools` 改成真的資料夾（衝突 6）。劇本 a、d（巢狀）、e（收養）、l（起普通程式） | 第三節各列的「驗」；有 aos-daemon 的執行檔時加那兩項對照 | tool-iface-1206 交件 |
| **3** | **定義當 tool**：入口的三種叫法（`--once`、被當 tool 叫）、`defs/` 整夾合 `tools`、介面 `iface/quad-src/`。劇本 b、h（配方入口） | 第三節 b、h；`iface-test` 夾具：好例＝`defs/quad`，壞例＝少 `.json`、入口沒 x、沒 `llm` | tool-iface-1206；h 與 `quad-src` 裡的 `kernel-13` 等第 1 題；短命或常駐等第 2 題 |
| **4** | **跑著的功能當 tool**：`funcs/`（四個內建＋自訂）、`func-client`、`mount`／`unmount`；`quad-running` 補上 `funcs` 合 `tools`。劇本 c、f（扇出）、k 的 `say` 那半 | 第三節 c、f、k | tool-iface-1206；等第 3 題 |
| **5** | **邊緣**：深度上限、工具逾時、死線；劇本 g、i、j、k 的 `ask` 那半；kernel 子行程死掉；環境可見、往上爬、拿活 agent 當介面（p）各一項「印出來」的測試；README 定稿 | 每個卡死案例都在時限內解開、解開後兩邊都還能接下一句；跑完沒有殘留行程、cgroup、暫存夾 | 第 2～4 刀 |

第 2、3、4 刀互不相依（都只依賴第 1 刀與 tool-iface），可以照他先答哪一題調順序；第 5 刀最後。每刀交一個 commit、`out.txt` 附上。

**實作線自己定就好的（不問）**：逾時預設 30 秒、深度上限 3；`funcs` 這個名字；掛進來的工具叫 `<agent 名>-<功能>`；`spawn` 用連結指定格名；組合介面用入口腳本；`quad-agent` 放實驗夾、不進 `py/`（他說好再搬）。

## 七、要他裁的題（三題）

1. **原始碼夾還沒跑，它的 proc／kernel 面要長怎樣？**
   - 甲（推薦）：kernel 面放一個入口 `.aos/kernel/exec`，執行它＝臨時起一隻自己、在它裡面跑你給的指令、跑完收掉（你 11-29 說的「配方跟活著的是同一種東西」）。proc 面不另擺東西：叫得動、起了之後那格合 proc 就算。
   - 乙：原始碼夾也擺齊 `exec`、`procs/`、`procs_ctl`、`.aos/proc` 這些名字。量起來四份都過，但都是空殼。
   - 丙：原始碼只算 agent＋tool 兩種，proc／kernel 只看跑起來的。最省，但跟「原始碼和執行時都實作了這四種」差最遠。
2. **把 agent 的定義當工具叫一次，是什麼意思？**
   - 甲（推薦）：叫一次起一隻短命的，答完就走，不記得上一次。乾淨、不用收。
   - 乙：第一次叫時起來就留著，之後都問同一隻。有記憶，但要有人管它什麼時候收，而且跟「叫跑著的 agent 的功能」那條重疊。
3. **「執行中的 agent 提供的特定功能」是哪些？**
   - 甲（推薦）：跑起來的夾多一格 `funcs/`，先放四個內建（問並等答案、交代一句不等、看對話、看狀態），定義夾也能自己加。
   - 乙：只算定義夾自己寫的功能，內建那四個不算。
   - 丙：整隻就是一支工具（＝問它一句），不分功能。跟 kernel 的 `procs/` 規定相撞（第二節衝突 3），要改 tool 描述放哪。

不問的邊緣狀況（照「實作時自然能解」先記在第四節）：金鑰往下傳、被管的往上爬、功能描述裡夾指令、換老闆。
