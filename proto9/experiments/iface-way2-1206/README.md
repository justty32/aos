方式 2（手造範例＋描述，再請 AI 完善成介面）走完一遍：照一隻真的、跑起來的 agent 夾擬的範例 `agent-running/`，已由 AI 原地完善成真的介面；附作業說明、反例夾具 `fixtures` 與實跑結果。

# 方式 2 第一遍：跑起來的 agent 那個夾（12-06，線 base-way2-1206 擬範例、base-way2b-1206 AI 完善）

**結論：`agent-running/` 現在每個葉子都是一支檢查程式，`tools/` 帶一個入口；範例原本的描述原樣留在各檢查程式開頭的註解裡。拿 `iface-check` 量兩隻真的跑起來的 agent（`py/agent` 的 alice、`try-1205/fsm-agent` 的 bob）都回 0；量 `sleep` 那一格、alice 的原始碼夾、一份 state 壞掉而且已經不在跑的 alice 複本都回 1，原因逐行印出。反例夾具 `fixtures`（3 個好例、29 個壞例）`iface-test` 全過。12-06 晚（線 tool-iface-1206）：`tools/` 的入口改成交給 aos 的 tools 介面（`proto9/iface/tools`：每支工具都合 tool 介面，[spec/tool.md](../../spec/tool.md)）。「target 要有 `.aos/.exec`」仍然寫不出來，留在 `.aosm` 的 description。** 全部在 `./run.sh`（`out.txt`，約 3 秒）。

依據：使用者親手寫的 `proto9/user-advice/20261206-aos核心規範.md`「aos界面實作方式」第 2 種：

> 2.我手動用mkdir等方式造一個範例出來，其中一些節點物件我會在其中做一些描述，然後請AI幫我將其完善成界面。

與同檔「aos界面規範實作規劃v0.1」（純文字＝描述、資料夾先讀 `.aosm`、`$AOS_HOME/tool/`）；細則照 [spec/iface.md](../../spec/iface.md) §4.2、§4.4、§4.5、§4.6、§4.7、§6；12-06 下午的裁定（第一遍拿方式 2、對象是跑起來的 agent 那個夾；AI 完善＝原地改、先 commit 原樣）見 [照v0.1重想-1206](../../../proto8/thinking/2026-12/06/照v0.1重想-1206.md)；12-06 晚「保留字只有 `.aosm`、介面夾的 `.aos/` 是普通資料夾、`.execi`／`.ifacei` 不內建」見 [只留aosm-1206](../../../proto8/thinking/2026-12/06/只留aosm-1206.md)。使用者看過範例草稿說「先這樣就可以」（12-06 晚），範例內容照草稿定案；**完善前的原樣是 commit `ee93d1a4d`**（`git show ee93d1a4d:proto9/experiments/iface-way2-1206/agent-running/ask` 這樣看）。

## 對照的真東西

`proto9/py` 的 kernel 起兩隻 agent，kernel 開的那一格 `P＝K/procs/<名>` 就是「跑起來的 agent 那個夾」：

- `alice`：`K/exec proto9/py/alice`，入口是 `py/agent`（11-06 那個迴圈）。
- `bob`：`K/exec proto9/experiments/try-1205/bob`，入口是 `try-1205/fsm-agent`（走狀態表）。AI 完善時拿它對照：兩種 agent 共同有的才算介面的要求。

暫存樹起在 `~/.aos/scratch/base-way2b-1206/run-*`（新的空夾），沒碰活樹（`~/aos-home`）與 proto8。`run.sh` 第 0 節印出來的樣子：

```
P＝K/procs/alice                          P＝K/procs/bob（只列跟 alice 不同的）
├── .agent.sock     socket（實作、不是介面）  ├── cells    -> 原始碼夾的 cells/
├── .aos/                                    ├── fsm.json -> 原始碼夾的 fsm.json
│   ├── .exec -> ../ask                       └── state    只有 aos_name、aos_pid 兩行
│   ├── decl  -> 原始碼夾的 .aos/decl
│   └── proc  -> /proc/<PID>（kernel 擺的）
├── ask、ctl、prompts、say -> py/agent-client（同一支程式，看叫它的名字做事）
├── llm     -> 原始碼夾的 llm
├── state      普通檔：aos_name、aos_pid、stage、queue
└── tools   -> 原始碼夾的 tools/
```

## 範例完善後長怎樣（`agent-running/`）

```
agent-running/
├── .aosm                  {"description": …}：整夾的介紹、用法，與機器查不了的要求（不算佈局）
├── .aos/                  target 要有 .aos/（介面夾的 .aos 是普通資料夾，12-06 晚）
│   ├── decl               ★ 檢查：能讀、UTF-8、整份是一個 JSON 物件
│   └── proc/              target 要有 .aos/proc，是資料夾（kernel 連到 /proc/<PID>）
│       └── .aosm          說明（也讓 git 留得住這個夾）
├── ask                    ★ 檢查：能執行的普通檔
├── ctl                    ★ 檢查：能執行的普通檔；不給字執行退 2、說得出 stop
├── llm                    ★ 檢查：能執行的普通檔
├── prompts                ★ 檢查：能執行的普通檔；不帶參數執行退 0
├── say                    ★ 檢查：能執行的普通檔
├── state                  ★ 檢查：UTF-8 的「名: 值」清單，有 aos_name 與數字的 aos_pid（改嚴）
└── tools/                 target 要有 tools/，是資料夾
    ├── .aos/.iface        ★ 入口（規則 4）：交給 $AOS_HOME/iface/tools，裡面每支工具都要合 tool 介面（12-06 晚）
    └── .aosm              說明（照舊印在 iface-ls，不改判斷；內容跟入口檔頭重複，見「.aosm」一節）
```

★＝有 x、會被執行。`iface-ls agent-running` 的輸出在 `out.txt` 第 1 節：7 個 `check`、1 個 `entry`、3 個 `aosm`、沒有 `text`、沒有 `WRONG`。

## AI 完善：怎麼做、每一處為什麼

### 做法

1. **先確定原樣在 git**：範例草稿是 `ee93d1a4d` 那版，工作樹乾淨，才原地改（12-06 下午裁定「原地改、先 commit 原樣」）。
2. **每個描述葉子逐條拆成兩類**：機器查得了、而且查的時候不會改變 target 的，寫成檢查；查不了的，或要「真的叫它做事」才查得了的（問模型、交一句話、叫它結束），不查，在檢查程式的註解寫明「不查什麼、為什麼」。
3. **要求的依據只用真的實作**：`py/agent`、`py/agent-client`、`try-1205/fsm-agent`、`py/aos-call` 實際長出來、實際做的事；不自己發明要求。兩種 agent 不一樣的地方（例如 state 的 stage、queue 只有 `py/agent` 寫），不算要求。
4. **一個節點的檢查只看自己那一點**（`葉子 T/同名`，不去看旁邊的東西）。這樣每支檢查拆得開、原因印得清楚；代價見下面「沒做的」第 2 條。
5. **描述的原文留在檢查程式開頭的註解**（`# ---- 原本的描述（範例原樣，給人讀）----` 那一段，逐字），下面接「檢查什麼／不查什麼」。理由：同一個名字只能是一個檔，它要嘛是描述（沒 x、不被執行）、要嘛是檢查（有 x）；要變成檢查就得有 x，描述只能搬進同一個檔的註解，人照樣讀得到、`head` 就看得到。
6. **不用新語法**：只用規則 1（有 x 的葉子）、規則 4（帶入口的子資料夾）、規則 5（佈局）與 `.aosm` 的 `description`。
7. **完善後跑 `iface-ls`、`iface-check` 量真的與反例，寫 `iface-test` 夾具**。

### 每一處改動

| 節點 | 原樣（`ee93d1a4d`） | 完善後 | 為什麼、依據 |
|---|---|---|---|
| `ask` | 描述（沒 x） | 檢查：能執行的普通檔 | 描述寫「要能執行」；`P/ask` 是連到 `agent-client` 的程式。**退出碼不查**：要真的問一句才知道，會叫模型。「執行整個夾＝ask」不查（見「沒做的」）。 |
| `say` | 描述 | 檢查：能執行的普通檔 | 同上。退出碼不查：拿空的 stdin 試「用法錯＝2」對 `agent-client` 是安全的，但碰到不守規矩的 target 會真的收下一句話，所以不試。 |
| `llm` | 描述 | 檢查：能執行的普通檔 | 描述寫「要能執行」；叫法不查（要真的問模型）。 |
| `prompts` | 描述 | 檢查：能執行的普通檔；`T/prompts` 不帶參數退 0 | 描述寫「用法 `P/prompts`，不帶參數」；這只是讀對話，agent 什麼都不改（`py/agent` 的 `mouth`）。agent 沒在跑時 `agent-client` 退 3，所以順便查到「它在跑」。格式還沒定，不查。 |
| `ctl` | 描述 | 檢查：能執行的普通檔；`T/ctl` 不給字退 2、印出的字裡有 `stop` | 描述寫「不給字：它回答自己認得哪些字（退 2）」與「至少認 `stop`」；兩隻 agent 的 `CTL` 都有 `stop`（fsm-agent 另有 `state`）。只是問它認得哪些字，agent 不做事。`stop` 真的會不會結束不試（一試它就結束了）。 |
| `.aos/decl` | 描述 | 檢查：普通檔、能讀、1 MiB 內、UTF-8、整份是 JSON 物件 | 描述寫「要能讀、內容是一份 JSON 物件；有哪些鍵還沒定」。UTF-8 照 spec §7 第 6 條「所有文字都必須是 UTF-8」。鍵不查。 |
| `state` | 檢查（sh） | 檢查（改寫成 python、改嚴） | 原本：每行「名: 值」、有 `aos_name` 與數字的 `aos_pid`。加上：UTF-8、不是空的、1 MiB 內、沒有空行、名不含空白、名字不重複、`aos_name` 的值不是空的、`aos_pid` 是正整數。依據：兩隻 agent 都是一行一個名、不空行、不重複；`stage`、`queue` 只有 `py/agent` 寫，**不算要求**（fsm-agent 只寫兩行，12-05 使用者選的 a）。改用 python 是因為 sh 查不了 UTF-8。 |
| `tools/` | 資料夾＋`.aosm` | 資料夾＋**入口 `tools/.aos/.iface`**＋`.aosm` | 原本「每個工具要能執行」只寫在 `.aosm`。工具名字不固定，佈局寫不出來，照 spec §4.5 第 7 條最後一點放入口。查的是「`aos-call` 叫得動」：能執行的普通檔，或資料夾（`.aos` 在就要是資料夾；`.aos/.exec`、沒有才 `.exec`，第一個在的要是能執行的檔）——兩隻 agent 都是 `aos-call T/tools/<名>` 叫工具（`py/aos-call` 檔頭）。點開頭的名字不算工具（`py/agent` 回「no such tool」）。空的 `tools/` 也合。入口在 `.aos/.iface` 不在 `.aos/.exec`：它是「當介面用時跑的」（§4.4 第 1 條）。 |
| `tools/.aosm` | 「一個工具一個檔」 | 改成「一個名字一個工具；檔或帶入口的資料夾都行；點開頭不算；由入口檢查」 | 照 `aos-call` 的實際能力；原句說「檔」會誤導。 |
| `.aosm`（最上層） | 草稿標記＋「佈局寫不出來的要求」 | 拿掉草稿標記；寫用法、每個葉子都是檢查、描述在註解；剩下機器查不了的列出來 | 使用者「先這樣就可以」，不再是草稿。 |
| `.aos/proc/` | 資料夾＋`.aosm` | 不變 | 佈局（要有、是資料夾）就是全部要求；連結斷了＝不在，iface-check 本來就算缺。 |

### 沒做的（照現況，要使用者看）

1. **「target 要有 `.aos/.exec`（執行整個夾＝ask）」仍寫不出來。** 在介面夾放 `agent-running/.aos/.exec`，規則 4 會先判：它成了**整個介面**的入口，只跑它、佈局全不比（spec §4.5 第 3 條「入口照舊」）；`.execi` 不內建（§4.7 第 5 條）。所以照現況留在最上層 `.aosm` 的 description，不發明新語法。兩條現有路可走，**都沒做、等使用者選**：
   - 甲：讓 `ask` 的檢查順便看旁邊的 `T/.aos/.exec`（它的位置從 `T/ask` 推得出來）。不用新語法，但破了上面「一支檢查只看自己那一點」。
   - 乙：等 `.aosm` 的設定（§4.7 第 6 條「替換、忽略、mapping」）定出來再補。
2. **跨節點的對照也沒做**，理由同上：例如 state 的 `aos_pid` 跟 kernel 擺的 `.aos/proc -> /proc/<PID>` 是同一個數（兩隻 agent 都檢查 `AOS_NAME_PID == 自己的 PID`），state 的 `aos_name` 跟格子名字一樣。查得了，但要看旁邊的東西。
3. **要真的叫它做事才知道的不查**：`ask`、`say` 的退出碼、`llm` 的叫法、`ctl stop` 真的會結束、工具跑起來做什麼。
4. **`llm` 只收檔**：`aos-call` 也叫得動帶入口的資料夾，但範例放的是檔，照範例（規則 5 檔對檔）。現在兩隻 agent 的 llm 都是檔。
5. **`.aos/decl` 是必要的**：兩隻 agent 都只在原始碼夾有 decl 時才連過來；範例要它，照範例。
6. 任務書裡舉的例「prompts 是資料夾」對的是**原始碼夾**（`S/prompts/` 放開頭的對話）；跑起來的夾 `P/prompts` 是程式（連到 `agent-client`），所以這裡照實作要求是能執行的檔。原始碼夾量起來因此不合（`out.txt` 第 2 節）。

## 方式 2 作業說明

給「手造範例的人」（使用者）與「接手完善的 AI」兩邊看。這一遍照著走完了。

### 手造範例的人

1. **照一個真的、做對了的東西造**：先 `ls -la` 那個東西，看有哪些名字、哪些是夾哪些是檔。
2. **用 mkdir 造夾，用一般的文字檔當葉子**。名字跟真的一樣；夾對夾、檔對檔（target 那邊是連結的，看它最後指到的是檔還是夾）。
3. **target 必須有的才放**：範例裡每一個名字都等於「target 也要有」；target 可以多出範例沒有的東西，範例管不到。
4. **target 的 `.aos/` 裡要有的東西，就放在範例的 `.aos/` 底下**，跟別的資料夾一樣（12-06 晚：介面夾裡的 `.aos` 是普通資料夾）。只有 `.aos/.iface`、`.aos/.exec` 例外：它們是入口（見第 8 條）。
5. **描述寫在葉子的內容裡**（markdown、txt、json 都行）：這個東西是幹嘛的、怎麼用、要能讀／要能執行、退出碼…，想到什麼寫什麼，給 AI 讀。**能看出「怎麼查」的寫法最好**（例如「不給字執行退 2」），AI 才查得出來；只能真的叫它做事才知道的，AI 會留著不查。
6. **資料夾要描述，就在那一層放一份 `.aosm`**，內容 `{"description": "…"}`。不會寫 JSON 也沒關係，壞掉只會被標 `AOSM-BAD`、不影響判斷（spec §4.6 第 3 條），AI 完善時會整理。
7. **要 target 那層有 `.aosm`，就在範例那層放一個 `.aosmi`**：空檔＝要有、而且是檔；想管內容就寫成有 x 的檢查腳本（會被執行成 `.aosmi T/.aosm`）。
8. **寫死的兩條**：
   - **範例裡不用 `chmod +x` 表達要求。** 「target 的這個要能執行」寫在描述裡。範例裡一個檔有 x＝它是檢查程式、會被執行；不是「target 要有 x」的意思。
   - **範例裡別放叫 `.exec`／`.iface` 的描述檔**（任何一層、`.aos/` 裡外都一樣）。這兩個名字一出現，那一層就變成「帶入口的資料夾」，只執行它、裡面別的都不算；描述檔沒有 x，還會變成介面寫錯（`iface-check` 回 2）。「target 要有 `.exec`」寫在描述裡（現在機器查不了，見上面「沒做的」第 1 條）。
9. 想順手寫一支真的檢查腳本（方式 1）也可以，像原樣裡的 `state`：腳本收一個參數（target 那一點的路徑），0＝合；**記得 `chmod +x`**（見坑 1）。
10. 造完跑一次 `iface-ls 範例夾`（不執行任何東西），看每一行的字對不對：描述是 `text`、檢查腳本是 `check`、夾是 `folder`，不該出現 `WRONG`。有真的東西就再跑 `iface-check 範例夾 真的東西`，應該回 0。
11. 改完，**先把原樣 commit**，再交給 AI 完善。

### 接手完善的 AI

1. **原地改**；改之前確認原樣已 commit、工作樹乾淨，回報裡寫那個 commit。
2. **讀真的實作**：範例照哪個真東西造，就讀做出那個東西的程式；同一類有兩種以上的實作，就都讀，只把共同的算要求。
3. **每個描述葉子逐條分**：查得了而且查的時候不改變 target 的 → 寫成檢查；要真的叫它做事才知道的 → 不查。
4. **葉子 → 同名的檢查程式（有 x）**，第 1 行 `#!`、第 2 行一句話；描述原文逐字搬進開頭註解，下面寫「查什麼、不查什麼」。只看自己那一點；不合時 stdout 一行一個原因（`T/x: 原因`，英文），退 1。
5. **名字不固定的要求（「每個成員都…」）→ 那個子資料夾加入口 `.aos/.iface`**；它裡面原本的 `.aosm` 照舊是說明。
6. **`.aosm` 的 description 更新**：用法、哪些已是檢查、哪些仍查不了。拿掉草稿標記。
7. **不發明新語法**；寫不出來的要求留在 description，回報裡列給人裁。
8. **量**：`iface-ls`（沒有 `text`、沒有 `WRONG`，除非故意留描述）；`iface-check` 量真的東西要 0、量不合的要 1；寫 `iface-test` 夾具：每個壞例只壞一處、`why/` 寫該印的那一行；全過。
9. 「AI 完善」一節寫做法與每一處改動的理由（本節就是）。

## tools/ 改用 tool 介面（12-06 晚，線 tool-iface-1206）

- 使用者 12-06 晚（逐字）：「都先按照推薦，我人還在外面玩。對了，.aosm不要濫用，以及可以去做結構化參數了，善用json和json schema」。
- `tools/.aos/.iface` 從「自己查每支叫得動」改成一行 `exec $AOS_HOME/iface/tools T/tools`（沒設 `AOS_HOME` 時找這個 repo 的 `proto9/iface/tools`；找不到退 2）。要求變嚴：每支工具旁邊要有一份好的 `NAME.json`。
- `run.sh` 開頭多做一個暫存的 `AOS_HOME`（`py/tests/aos-home.sh`，`tool`、`iface` 連到 proto9），入口照它找；所以第 5 節的複本也量得到。
- 量真的 alice、bob 照舊回 0（兩邊的工具都補了 `NAME.json`）。
- **`.aosm` 的檢查**（使用者「.aosm不要濫用」）：這個範例裡的三份：最上層 `.aosm`＝整夾的介紹與機器查不了的要求，是它該放的；`.aos/proc/.aosm`＝讓空夾留在 git 裡、順便寫說明，換不掉（介面夾裡除了 `.aosm` 每個名字都算佈局，放 `.gitkeep` 就變成「target 要有 `.gitkeep`」）；`tools/.aosm` 只是說明、內容跟入口檔頭重複，可以拿掉，但拿掉是刪檔，這次沒刪、只更新內容，等使用者點頭。

## 已知的坑

1. **忘了 `chmod +x` 的檢查腳本，會悄悄變成描述**：介面照樣回 0，等於這一點沒在檢查；只有 `iface-ls` 看得出（那一行是 `text`，第一行是 `#!` 的另註「without x that does not count」）。`run.sh` 第 5 節：同一個 state 壞掉的夾具，`state` 有 x 時回 1，拿掉 x 回 0。git 有記 x 位元，但從別處複製、解壓時可能掉。完善後的介面每個葉子都有 x，這個坑面更大，**交出去之前一定跑一次 `iface-ls` 看有沒有 `text`**。
2. **`.aosmi` 只在比佈局的那層有效**：放在帶入口的資料夾裡不算，`iface-ls` 標 `skip`。
3. **「target 要有 `.exec`／`.iface`」寫不出來**（見「沒做的」第 1 條）。
4. **檢查腳本只能檢查 target 的「檔」**：範例裡的檔對 target 那邊也要是檔。想檢查 target 的某個資料夾，得把它做成帶入口的子資料夾（這裡的 `tools/.aos/.iface`），那樣它裡面的其他東西就不算了。
5. **空資料夾 git 留不住**：範例裡只為了「target 要有這個夾」的空夾（像 `.aos/proc/`），放一份 `.aosm` 就留得住；`.aosm` 不算要求。夾具同理，所以 `fixtures` 是一支造夾具的腳本，不是一個夾。
6. **介面夾裡有 x 的檔一定會被執行**。完善後 `ctl`、`prompts` 兩支檢查會去**執行 target 的** `ctl`（不給字）與 `prompts`：對真的 agent 只是查詢，但 target 是什麼由量的人給，等於信任 target 的這兩支程式。不想執行任何東西，加 `--run=no`（只比佈局），或先用 `iface-ls` 看。
7. **量已經停掉的 agent**：kernel 把格子收掉了（`run.sh` 第 6 節），所以是「不在」；如果格子還在、只是 agent 死了，`ctl`、`prompts` 會退 3，檢查印「exited 3」（`out.txt` 第 2 節的 `broken`，那是一份 socket 沒人聽的複本）。

## 夾具 `fixtures`（`iface-test agent-running fixtures`）

一支腳本，在給它的空夾裡造 `ok/`、`bad/`、`why/`：先造一個「像 alice 的假 agent 夾」（程式都是小 stub，`ctl` 照 `agent-client` 的樣子不給字退 2 並列出 `stop`），每個壞例從它複製、只壞一處，`why/` 寫 `iface-check` 該印的那一行。

- **好例（3）**：`alice-like`；`fsm-like`（state 只有兩行、`tools/` 只有點開頭的檔）；`extra`（多了 `.agent.sock`、`cells/`、`fsm.json` 與一個連結工具）。
- **壞例（29）**：佈局 5 個（缺 decl、缺 `.aos/proc`、缺 say、prompts 是夾、tools 是檔）；葉子檢查 8 個（ask 沒 x、say 是 FIFO、llm 沒 x、prompts 退 3、ctl 退 3、ctl 不認 stop、decl 不是 JSON、decl 是陣列）；state 8 個（沒 pid、pid 不是數字、name 空、壞行、空行、名字重複、不是 UTF-8、空檔）；tools 8 個（工具沒 x、資料夾工具沒入口、斷掉的連結；12-06 晚加：沒有 `NAME.json`、`name` 跟檔名不同、`inputSchema` 不是合法 JSON Schema、沒有工具的描述、名字不能用）。每個好例、壞例裡的工具都帶 `NAME.json`。

## 跑的結果（`./run.sh > out.txt 2>&1`）

| 量什麼 | 結果 |
|---|---|
| `iface-ls agent-running` | 回 0、沒有 `WRONG`、沒有 `text`；7 個 `check`、1 個 `entry`（tools）、3 個 `aosm` |
| `iface-check agent-running K/procs/alice`（py/agent，跑著） | **0（合）** |
| `iface-check agent-running K/procs/bob`（fsm-agent，跑著） | **0（合）** |
| 同 alice 加 `--run=no` | 0；stderr 8 行「skipped」 |
| `K/procs/sleep`（普通程式那一格） | 1：缺 `.aos/decl`、`ask`、`ctl`、`llm`、`prompts`、`say`、`state`、`tools` |
| `proto9/py/alice`（原始碼夾） | 1：缺 `.aos/proc`、`ask`、`ctl`、`say`、`state`；`prompts` 是夾不是檔 |
| alice 夾的複本、state 改壞（socket 沒人聽） | 1：`ctl` 退 3、`prompts` 退 3、state 第 2 行壞、沒有 aos_pid |
| `state` 單獨量：沒有 `aos_pid`、一個資料夾、alice 真的 state | 1、1、0 |
| `iface-test agent-running fixtures` | **0：32 案（3 好、29 壞）全 PASS** |
| 坑 1：同一個 state 壞的夾具，`state` 有 x／拿掉 x | 1／**0** |
| `ctl stop` 兩隻 | 都 0；之後 `K/procs/alice` 不在了 |

暫存在 `~/.aos/scratch/base-way2b-1206/run-*`（照規矩不刪）；跑完行程都收掉（alice、bob 用 `ctl stop`，kernel、sleep 用記下的 pid，`run.sh` 結尾的 trap）。

## 要使用者看的重點

1. **「要有 `.aos/.exec`」怎麼辦**：照現況留在說明（不查），或甲「讓 ask 的檢查順便看旁邊」、乙「等 `.aosm` 設定」（「沒做的」第 1 條）。
2. **描述搬進檢查程式的註解**：原樣的純文字葉子都變成有 x 的程式，描述原文逐字在檔頭。這個「描述留哪」的做法可不可以。
3. **檢查會去執行 target 的 `ctl`（不給字）與 `prompts`**：只是查詢，但等於信任 target（坑 6）。可以接受嗎。
4. **state 改嚴的那幾條**（不准空行、名字不重複、不含空白、UTF-8）：都是照兩隻真的 agent 的樣子，有沒有太嚴。
