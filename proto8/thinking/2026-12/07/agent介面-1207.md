# agent 介面（12-07 早上，公司；compact 之後）

← [2026-12-07](README.md)｜前一份：[呼叫格式-1207](呼叫格式-1207.md)（呼叫格式 v0.0.8 與 kernel／proc 規範；第 7 段是開場前補的設計原則）｜12-04 的材料：[agent介面pseudo-1204](../04/agent介面pseudo-1204.md)、[agent介面簽章-1204](../04/agent介面簽章-1204.md)、[agent介面規劃-1204](../04/agent介面規劃-1204.md)

使用者 12-07 compact 後「我們直接來討論agent介面」。**這份記原話與當場定的**；AI 擬的稿標明是 AI 擬的。

## 定了的

### agent 規範 v0.1.0（AI 擬；使用者「你寫的這塊我覺得OK，剩下一些細微之處實作的時候自然就能補足」）

```
aos agent規範v0.1.0（依呼叫格式v0.0.8，領域爲agent；本身是一個aos proc，有 ctl stop、state、src）：
    1.say：交一句話給它。話走stdin；人用的時候也可以直接寫在argv後面
      （X agent say 幫我看一下log，剩下的argv用空白接回一句話）。
      收下就回、不等做完；返回碼0表示收下，stdout最後一行爲這句話的id。
    2.ask：同say，但等到有回答；stdout爲回答。
    3.listen <id>：拿say那句話的回答，還沒有就等。（可選）
    啓動：kernel exec <S>，S爲agent的定義（原始碼）。
```

- **say／ask／listen 放在 agent 子領域**（第 2 段）：`X agent say …`、`X/agent/say …`、往 `X/agent/.sock` 寫 `say …`，照呼叫格式第 4 條都一樣；跟 kernel 規範同一個寫法。
- **agent 規範分兩份**（第 3 段）：原始碼一份、執行中的本體一份。上面那版是**執行中的本體**那份；原始碼那份 AI 另擬，見對話（還沒定）。
- **插話**（第 3 段）：預設用甲（照 pseudo code 的順序：新的話在下次問模型前加進去，同一輪收進來的幾句共用一個回答）；用 `--xxx` 設定排隊與否（排隊＝一輪做完才收這句、一句一答）。旗標名字 AI 先寫 `--queue`。
- **原始碼那份**（第 4 段選乙）：只管「起得來」，沒有一次性的 `agent ask`；要問一定先 `kernel exec` 起一隻、再對那隻 ask。

```
aos agent規範v0.1.0・原始碼（依呼叫格式v0.0.8，領域爲agent）：
    這是agent的定義，還沒跑起來。
    1.必須能用 kernel exec <S> 起成一隻；起來的那隻符合執行中的本體那份規範，它的 src 指回 S。
```

- **一份定義本身就是一支工具，放 v0.1.1**（第 5 段）：原始碼 v0.1.1 加（可選）`S agent ask`＝臨時起一隻、交這句話、回答印在 stdout、然後收掉。
- **看對話**（第 5 段）：參考 proto8 `aos-agent history`（ls／rm／summarize／set；ls 一則一行 `LINE TAB ROLE TAB TEXT`，工具呼叫寫成 `-> name(arguments)`）。工具呼叫三種顯示：跳過、濃縮（像 Claude Code，一行只說用了哪支工具、成功與否）、完整；**預設濃縮**，用 `--xxx yyy` 設定（AI 先寫 `--tools skip|brief|full`）。
- **v0.1.1 執行中的本體整組照 proto8 搬**（第 6 段選甲）：history、tools、llm 三組改成呼叫格式的寫法；history 另外加 `append`。
- **版本切法改了**（第 8 段）：執行中的本體 v0.1.1 只加 history；v0.1.2 是 llm；v0.1.3 才是 tools。「我們一個一個慢慢來」。（第 6 段的「三組照搬」因此只剩 history 照搬。）
- **history 的小細節照 AI 預設**（第 8 段「history這塊可以」）：ls 預設最後 20 則、`-a`／`-n K`／範圍、行號從 1 算；太長截 200 字、`-l` 不截、`-j` JSON；`--tools skip|brief|full` 預設 brief；append `--role` 預設 user；rm／set／summarize 換掉的不留；跑著時被改，從下一次問模型起生效，不另加 pause。
- **llm 是一個可呼叫的東西**（第 9 段選乙）：llm 就是一個根基，照呼叫格式呼叫；對話以 JSON 走 stdin，回覆從 stdout 出來；`X agent llm` 印現在用哪個，`X agent llm set <路徑>` 換；換 model、effort 是那個 llm 自己的參數與修正。stdin／stdout 長什麼樣還要定。
- **llm 的呼叫格式用自己的最小格式**（第 10 段選甲）：stdin `{"history": [一則...], "tools": [...]}`，一則＝`{"role", "text"}`（assistant 可帶 `calls: [{id, name, args}]`，tool 帶 `id`）；stdout 一則回覆 `{"text", "calls"}`，沒有 calls 就是最後的回答；返回碼 0 回了、非 0 沒問成（原因在 stdout）；`llm set L --model X` 連後面的參數一起記、每次呼叫都帶。接哪一家由那個 llm 自己轉。
- **工具＝函數，註冊工具＝註冊函數**（第 11 段）：不要「旁邊一份 NAME.json」（太麻煩）。`X agent tools add <target>`，target 必須合 **tooldef 介面 v0.1.0**：承繼函數呼叫格式，加上 tool 的 JSON Schema 描述——資料夾要有 `X/tooldef.json`，檔案要能用 `X tooldef` 取得那份 JSON。（跟 12-06 `proto9/spec/tool.md` 的 `NAME.json` 不同，spec 之後要跟。）
- **範圍：甲**——v0.1.0 只管對話（say／ask／listen）；`llm`、`prompts`、`tools` 留到 v0.1.1 再疊上去，像 kernel 一版疊一版。

## 原話（逐字，按講的順序）

### 第 1 段

（eca-aos 把第 7 段補進 user-advice 後，擺了上面那版 agent v0.1.0，問第一題「v0.1.0 管到多大」：甲〔推薦〕只管對話，`llm`／`prompts`／`tools` 留到 v0.1.1；乙一開始就把三個參數做成子領域。另提 12-04 還開著兩題：插話時 ask 拿回誰的回答、執行 agent 的資料夾是什麼意思〔大半被呼叫格式答掉〕。他回：）

> 甲。你寫的這塊我覺得OK，剩下一些細微之處實作的時候自然就能補足。記下來吧。然後咱們繼續

### 第 2 段

（eca-aos 正在把第 1 段記下來時，他補：）

> 啊對，這是agent子領域的東西

### 第 3 段

（eca-aos 問下一題：它正在做一句話時又有人說話，ask 拿回誰的回答——甲〔推薦〕照 pseudo code 的順序、同一輪共用回答；乙排隊、一句一答；丙兩種都留，say 插話、ask 排隊。他回：）

> 然後agent規範這塊，也要分為原始碼和執行中的本體的兩種規範。然後你說的這個，我覺得就是預設用甲，然後可以用--xxx來設定排隊與否。

### 第 4 段

（eca-aos 擬了原始碼那份：1 能用 `kernel exec <S>` 起成一隻、src 指回 S；2〔可選〕`S agent ask`＝臨時起一隻、問一句、答完收掉〔12-06 quad 第 3 刀「定義當 tool 叫一次」的呼叫格式寫法〕。問要不要第 2 條：甲〔推薦〕留著可選，定義本身就是一支工具；乙不要，原始碼只管起得來。他回：）

> 乙。

### 第 5 段

（eca-aos 記下第 4 段，接著問 v0.1.1 的 prompts 怎麼露：甲〔推薦〕做成呼叫 `X agent prompts`／`add`／`rm`／`set`，對話平常在記憶體；乙真的資料夾 `X/agent/prompts/` 一則一檔。他回：）

> 剛剛那個一份定義本身就是一支工具，應該放在v0.1.1。然後我們繼續這邊，要看對話...去看看proto8的aos-agent xxx吧，我記得有history。不過那裏面混雜了工具呼叫之類...但或許可以用--only-chat來限制沒有工具呼叫...不對，應該說history默認就是跳過工具呼叫？claude code這類的作法是工具呼叫會被濃縮成一行，只說用了啥工具、成功與否...所以有三種：跳過、濃縮、有，預設用濃縮吧，然後可以有相關的--xxx yyy做設定

### 第 6 段

（eca-aos 列了 proto8 `aos-agent history` 的樣子〔ls／rm／summarize／set；ls 預設最後 20 則、-a／-n／-l／-j；刪掉的預設留一份；改前建議 ctl pause〕，另有 tools〔ls／get／add／rm／reset〕、llm〔ls／set／rm／reset〕。問 v0.1.1 要不要整組照搬：甲〔推薦〕三組照搬改寫法；乙只放 history ls、其餘往後挪。他回：）

> 甲。然後history這邊除了ls,rm,set之外，也幫我添加append

### 第 7 段

（eca-aos 正在記第 6 段、草稿裡寫「旗標名、--role 預設user、proto8 的 -n／--keep／reset 等小細節…實作時再刪補」時，他補：）

> 小細節這塊馬上就來做處理

### 第 8 段

（eca-aos 列了 13 條小細節的預設：history 1～6〔ls 則數與範圍、截斷與 -l／-j、--tools、append --role、換掉的不留、跑著時被改從下次問模型起生效〕、tools 7～10、llm 11～13，說比較沒把握的是 5〔不留〕與 12〔set 改成 argparse 寫法〕。他回：）

> history這塊可以。tools和llm先別動。...v0.1.1還是只加history就好了吧。然後v0.1.2就是llm，1.3才是tools。我們一個一個慢慢來

### 第 9 段

（eca-aos 問 v0.1.2 的大題：llm 對 agent 是什麼——甲一組設定〔proto8：model、effort，怎麼連是 agent 內部的事〕；乙〔推薦〕一個可呼叫的東西〔pseudo code 的 `llm(prompts, tools)`、12-04 alice 的 `S/llm`〕，照呼叫格式呼叫，`llm set <路徑>` 換，model 等是它自己的參數。他回：）

> 乙！

### 第 10 段

（eca-aos 擬了 llm 的呼叫〔stdin history＋tools、stdout 一則回覆、返回碼、`llm set L --model X` 連參數一起記〕，問「一則」與「回覆」的形狀：甲〔推薦〕自己的最小格式，跟 history `ls -j` 同一份；乙照某一家 API〔如 OpenAI chat messages〕。他回：）

> 甲

### 第 11 段

（eca-aos 說 v0.1.3 tools 可沿用 12-06 `proto9/spec/tool.md`〔`NAME`＋旁邊 `NAME.json`、MCP 形狀、JSON Schema 驗參數〕，只有參數塞成 argv 一個 JSON 字串跟呼叫格式打架；問參數怎麼交：甲〔推薦〕JSON 走 stdin；乙 JSON 頂層攤成 argv。他回：）

> 這外我有意見，"旁邊一份NAME.json"太麻煩了。工具這東西就是一種函數呼叫，所以要註冊工具，就是註冊函數。我們先前的函數呼叫格式就可以，只是說要添加tool json schema格式。所以我會覺得，X agent tools add <target>，這個target必須符合tooldef介面v0.1.0，這個tooldef介面v0.1.0，就是承繼於函數呼叫，如果是資料夾，那要有X/tooldef.json，如果是檔案，那要能用X tooldef取得相應json。
