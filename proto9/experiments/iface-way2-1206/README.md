方式 2（手造範例＋描述，再請 AI 完善成介面）第一遍的草稿：照一隻真的、跑起來的 agent 夾擬的範例介面夾 `agent-running/`，加上方式 2 的作業說明草稿與實跑結果。

# 方式 2 第一遍：跑起來的 agent 那個夾（12-06，線 base-way2-1206）

**【草稿・等使用者改】這一夾整份是草稿。** `agent-running/` 是線照真的 agent 夾擬的「範例＋描述」，要先給使用者看、由他改；他改完、先把他改過的原樣 commit，才交給 AI「完善」成介面（原地改）。**這裡沒有做 AI 完善那一步。**

**結論：範例只用了 mkdir、純文字描述葉子、`.aosm`，加一支會被執行的 `state` 檢查腳本（方式 1）。拿 `iface-check` 量真的跑起來的 alice 夾回 0（合）；量 `sleep` 那一格、alice 的原始碼夾都回 1（不合，原因逐行印出）。`iface-ls` 把每個節點怎麼被讀列得出來：5 個描述葉子標 `text`（不執行）、`state` 標 `check`（會被執行）。** 全部在 `./run.sh`（`out.txt`，約 2 秒）。

依據：使用者親手寫的 `proto9/user-advice/20261206-aos核心規範.md`「aos界面實作方式」第 2 種：

> 2.我手動用mkdir等方式造一個範例出來，其中一些節點物件我會在其中做一些描述，然後請AI幫我將其完善成界面。

與同檔「aos界面規範實作規劃v0.1」（純文字＝描述、資料夾先讀 `.aosm`、`$AOS_HOME/tool/`）；細則照 [spec/iface.md](../../spec/iface.md) §4.2、§4.5、§4.6、§6.1；12-06 下午的裁定（第一遍拿方式 2、對象是跑起來的 agent 那個夾、`state` 葉子順便用方式 1；AI 完善＝原地改、先 commit 原樣）見 [照v0.1重想-1206](../../../proto8/thinking/2026-12/06/照v0.1重想-1206.md)。

## 對照的真東西

`proto9/py` 的 kernel 起一隻 `alice`（`K/exec proto9/py/alice`），kernel 開的那一格 `P＝K/procs/alice` 就是「跑起來的 agent 那個夾」。暫存樹起在 `~/.aos/scratch/base-way2-1206/`，沒碰活樹（`~/aos-home`）與 proto8。`run.sh` 第 0 節印出來的樣子：

```
P＝K/procs/alice
├── .agent.sock        socket（say／ask／ctl 找 agent 用的，實作、不是介面）
├── .aos/
│   ├── .exec -> ../ask    執行整個夾＝ask
│   ├── decl  -> 原始碼夾的 .aos/decl（一份 JSON）
│   └── proc  -> /proc/<PID>（kernel 擺的）
├── ask     -> agent-client
├── ctl     -> agent-client
├── llm     -> 原始碼夾的 llm
├── prompts -> agent-client
├── say     -> agent-client
├── state      普通檔：aos_name、aos_pid、stage、queue
└── tools   -> 原始碼夾的 tools/
```

## 範例長怎樣（`agent-running/`）

```
agent-running/
├── .aosm                  {"description": "【草稿・等使用者改】…"}：整夾的介紹，含佈局寫不出來的要求（不算佈局）
├── .aos/                  target 要有 .aos/（資料夾）；介面夾的 .aos 是普通資料夾（12-06 晚）
│   ├── decl               描述（純文字，沒有 x）：target 要有 .aos/decl，是檔
│   └── proc/              target 要有 .aos/proc，是資料夾
│       └── .aosm          {"description": …}：proc 的說明（也讓 git 留得住這個夾）
├── ask                    描述：target 要有 ask，是檔
├── ctl                    描述
├── llm                    描述
├── prompts                描述
├── say                    描述
├── state                  ★ 檢查腳本（方式 1，有 x）：會被執行 `state T/state`
└── tools/                 target 要有 tools/，是資料夾
    └── .aosm              {"description": …}：tools 的說明
```

- **描述葉子**（`ask`、`ctl`、`llm`、`prompts`、`say`、`.aos/decl`）：沒有執行權限的純文字，第一行一句話講它是什麼，下面條列用法、要能執行與否、退出碼。內容照 `proto9/py/agent-client` 的說明與 [iface-modules-1205](../iface-modules-1205/README.md) 的 agent-release、proc-release 寫。對 target 只說了「要有、而且是檔」；描述裡寫的「要能執行」「退出碼」現在**不被檢查**，那是等 AI 完善時變成檢查的部分。
- **資料夾的描述**放那一層的 `.aosm`（`{"description": "…"}`）。它不算佈局要求，`iface-ls` 會把 `description` 印出來。
- **`state`**：一支 `#!/bin/sh` 腳本、有 x，是唯一會被執行的檔。檢查 `T/state` 是能讀的普通檔、每行都是「名: 值」、至少有 `aos_name` 與數字的 `aos_pid`（照 iface-modules-1205 的 DLC proc-state）。
- **沒放的**：`.agent.sock`（實作不是介面）；`.aos/.exec`（寫不出來，見下面坑 3，先寫進最上層 `.aosm` 的 description）；`.aosmi`（alice 的夾沒有 `.aosm`，放了就不合）。也沒用 `.aosm`／`.aosmi` 以外的特別名字。

## 方式 2 作業說明（草稿）

給「手造範例的人」（使用者）與「接手完善的 AI」兩邊看。

### 手造範例的人

1. **照一個真的、做對了的東西造**：先 `ls -la` 那個東西，看有哪些名字、哪些是夾哪些是檔。
2. **用 mkdir 造夾，用一般的文字檔當葉子**。名字跟真的一樣；夾對夾、檔對檔（target 那邊是連結的，看它最後指到的是檔還是夾）。
3. **target 必須有的才放**：範例裡每一個名字都等於「target 也要有」；target 可以多出範例沒有的東西，範例管不到。
4. **target 的 `.aos/` 裡要有的東西，就放在範例的 `.aos/` 底下**，跟別的資料夾一樣（12-06 晚使用者裁定：介面夾裡的 `.aos` 是普通資料夾，以前的「疊兩次」退場）。只有 `.aos/.iface`、`.aos/.exec` 例外：它們是入口（見第 8 條）。
5. **描述寫在葉子的內容裡**（markdown、txt、json 都行）：這個東西是幹嘛的、怎麼用、要能讀／要能執行、退出碼…，想到什麼寫什麼，給 AI 讀。
6. **資料夾要描述，就在那一層放一份 `.aosm`**，內容 `{"description": "…"}`。不會寫 JSON 也沒關係，壞掉只會被標 `AOSM-BAD`、不影響判斷（[spec/iface.md](../../spec/iface.md) §4.6 第 3 條），AI 完善時會整理。
7. **要 target 那層有 `.aosm`，就在範例那層放一個 `.aosmi`**：空檔＝要有、而且是檔；想管內容就寫成有 x 的檢查腳本（會被執行成 `.aosmi T/.aosm`）。
8. **寫死的兩條**：
   - **範例裡不用 `chmod +x` 表達要求。** 「target 的這個要能執行」寫在描述裡。範例裡一個檔有 x＝它是檢查程式、會被執行；不是「target 要有 x」的意思。
   - **範例裡別放叫 `.exec`／`.iface` 的描述檔**（任何一層、`.aos/` 裡外都一樣）。這兩個名字一出現，那一層就變成「帶入口的資料夾」，只執行它、裡面別的都不算；描述檔沒有 x，還會變成介面寫錯（`iface-check` 回 2）。
9. 想順手寫一支真的檢查腳本（方式 1）也可以，像這裡的 `state`：腳本收一個參數（target 那一點的路徑），0＝合；**記得 `chmod +x`**（見坑 1）。
10. 造完跑一次 `iface-ls 範例夾`（不執行任何東西），看每一行的字對不對：描述是 `text`、檢查腳本是 `check`、夾是 `folder`，不該出現 `WRONG`。有真的東西就再跑 `iface-check 範例夾 真的東西`，應該回 0。
11. 改完，**先把原樣 commit**，再交給 AI 完善。

### 接手完善的 AI（這一夾還沒做，等使用者改過範例）

- 原地改；改之前那個 commit 就是使用者的原樣。
- 把描述裡「佈局說不出來」的要求（要能執行、退出碼、內容格式）變成檢查：葉子改成有 x 的檢查程式，或資料夾加入口。描述的原文怎麼留（留在腳本註解、搬進 `.aosm`、或兩者），那時再定。
- 完善後照樣跑 `iface-ls`、`iface-check`，並用 `iface-test` 補反例夾具。

## 已知的坑

1. **忘了 `chmod +x` 的檢查腳本，會悄悄變成描述**：介面照樣回 0，等於這一點沒在檢查；只有 `iface-ls` 看得出（那一行是 `text`，第一行是 `#!` 的另註「without x that does not count」）。`run.sh` 第 4 節：同一個壞的 `state`，`state` 有 x 時回 1，拿掉 x 回 0。git 有記 x 位元，但從別處複製、解壓時可能掉。
2. **`.aosmi` 只在比佈局的那層有效**：放在帶入口（有 `.aos/.iface`、`.aos/.exec`、`.iface`、`.exec`）的資料夾裡不算，`iface-ls` 標 ignored。
3. **「target 要有 `.exec`／`.iface`」目前寫不出來**：範例裡放這兩個名字（在 `.aos/` 裡外都一樣）都會變成入口，不會變成「target 要有」。12-06 晚使用者定了 `.execi`／`.ifacei` 不內建，以後用 `.aosm` 的設定講（[spec/iface.md](../../spec/iface.md) §4.7）。跑起來的 agent 一定有 `.aos/.exec`（執行整個夾＝ask），這份範例只能先寫進最上層 `.aosm` 的 description；要真的檢查，得等 AI 完善時寫入口程式或 schema-check 介面檔。
4. **檢查腳本只能檢查 target 的「檔」**：範例裡的檔對 target 那邊也要是檔（種類要一樣）。想檢查 target 的某個資料夾（例如「`tools/` 裡每個工具都要能執行」），不能在那個位置放一支腳本，得把它做成帶入口的子資料夾（`tools/.aos/.iface`），而那樣 `tools/` 裡的其他東西就不算了（坑 2 同理）。
5. **空資料夾 git 留不住**：範例裡只為了「target 要有這個夾」的空夾（像 `.aos/proc/`），commit 後會不見。放一份 `.aosm`（順便寫說明）就留得住；`.aosm` 不算要求。
6. **範例裡有 x 的檔一定會被執行**（`iface-check` 會 `檔 T/對應點`）。不想執行任何東西，加 `--run=no`（只比佈局），或先用 `iface-ls` 看。

## 跑的結果（`./run.sh > out.txt 2>&1`）

| 量什麼 | 結果 |
|---|---|
| `iface-ls agent-running` | 回 0、沒有 `WRONG`；6 個 `text`（含 `.aos/decl`）、1 個 `check`（state）、3 個 `aosm`；target 要有的夾 3 個（`.aos/`、`.aos/proc/`、`tools/`） |
| `iface-check agent-running K/procs/alice`（真的跑起來的 agent） | **0（合）** |
| 同上加 `--run=no` | 0；stderr 一行「state skipped」 |
| `iface-check agent-running K/procs/sleep`（普通程式那一格） | 1：缺 `.aos/decl`、`ask`、`ctl`、`llm`、`prompts`、`say`、`state`、`tools` |
| `iface-check agent-running proto9/py/alice`（原始碼夾，還沒跑） | 1：缺 `.aos/proc`、`ask`、`ctl`、`say`、`state`；`prompts` 是夾不是檔 |
| `agent-running/state` 單獨量：沒有 `aos_pid` 的 state、一個資料夾 | 都 1，各印一行原因 |
| 坑 1：同一個壞 state，`state` 有 x／拿掉 x | 1／**0** |

暫存在 `~/.aos/scratch/base-way2-1206/run-*`（照規矩不刪）；跑完行程都收掉（alice 用 `ctl stop`，kernel、sleep 用記下的 pid）。

## 要使用者看的重點

1. **範例本身**：名字對不對、要不要拿掉或加什麼（例如 `llm`、`tools`、`.aos/decl` 是從原始碼夾帶過來的，要不要算「跑起來的 agent」的要求）。
2. **描述的寫法**：葉子裡的條列是線照程式說明寫的，用你的話改、刪、加都行；`.aosm` 的 description 也是。
3. **`.aos/.exec` 寫不出來**（坑 3）：先放在 description，可以接受嗎。
4. **作業說明的兩條寫死規則**與 6 個坑，有沒有說錯或要補的。
