四合一 agent 第 1～4 刀：三合一（agent＋proc＋kernel）、「agent 當 kernel 管別人」、「定義當 tool」、「跑著的功能當 tool」——`quad-agent` 起來時多起一支 `aos-kernel` 在自己那格，同一個夾同時合 agent、proc、kernel、tool 的介面；第 2 刀管理工具 spawn／ps／stop／kill／run（`quad-tools`）、巢狀、收養、起普通程式；第 3 刀定義夾被當 tool 叫時在呼叫者的 kernel 面起一隻短命的、原始碼夾的 `.aos/kernel/exec` 配方；第 4 刀跑起來的夾多一格 `funcs/`（四個內建＋定義夾自己加的）、mount／unmount、扇出、向上回報；附介面 `kernel-13`、組合介面 `quad-running`、`quad-src` 與夾具、實跑結果（線 quad-1-1206、quad-234-1206）。

# quad-1206：四合一 agent（第 1～4 刀）

← [proto9](../../README.md)｜施工書：[四合一agent-1206](../../../proto8/thinking/2026-12/06/四合一agent-1206.md)（第六節第 1～4 刀）｜介面怎麼判：[spec/iface.md](../../spec/iface.md)

**結論：跑起來的 `quad` 那一格（`P＝K0/procs/quad`）同時合 7 份介面——`agent-running`、`agent-release`、`proc-release`、`kernel-release`、`kernel-ns`、新寫的 `kernel-13` 與組合介面 `quad-running`，全部回 0。** 在 P 裡起 `sleep` 與另一隻 agent（alice）都起得來、合各自的介面、問得到答案；`P/.aos/kernel/exec CMD` 把 CMD 的退出碼原樣傳回。兩種收法都乾淨：外面 `K0/procs_ctl kill quad`、裡面 `P/ctl stop`，agent、它的 kernel、kernel 起的東西全部不見，cgroup 也沒留。`py/aos-kernel` 改了兩行，`py/tests` 六套全部照舊（run.sh 109 項、iface-check 217、iface-ls 30、iface-test 40、schema-check 33、tool 88，輸出跟改之前一字不差）。夾具兩份 22 案全過。模型是假的（`fake-llm`），不連網。

**第 2 刀結論：boss（一隻四合一）用自己的工具管別人，全部走自己的 kernel 面。** 問 boss `use spawn {"def": "worker", "name": "w1"}`，`boss/procs/w1` 就出現、合 `agent-running`、`proc-release`、`quad-running`；`ps` 列名冊（JSON）、`kill` 硬殺、`stop` 客氣收，收完那格當場不見、行程不在。巢狀三層（boss → mid → w）從上面 kill 或 stop mid，w 一起收；收養（`procs_ctl add`）來的照 obey 走：`kill` 殺得動、`none` 殺不動（回 1），boss 自己走了收養來的照活、原本的 K0 照管；`run` 起普通程式，連它在背景生的一起殺。參數不合 schema、定義夾不在、名字被佔都回一行錯給模型。`py/` 沒動。

**第 3 刀結論：定義夾就是一支 tool，也是一份 kernel 配方。** boss 的 `tools/helper` 連到 `defs/helper`，問 boss `use helper {"text": "hi"}` 得 `tools said: answer to: hi`：helper 在 boss 自己的 kernel 面起成一隻短命的（`boss/procs/helper`，跑著時合 `agent-running`、`quad-running`），答完就走、格與行程都不在。參數不合 `helper.json` 時 tool-call 擋下、helper 沒起；呼叫者沒有 kernel 面回 125；深度上限 3、死線到了回 124、整串收乾淨。`defs/quad/.aos/kernel/exec CMD` 臨時起一隻 quad、在它的 kernel 面跑 CMD、跑完全收（退出碼照傳，暫存夾也不留）。四份定義夾都合新的組合介面 `quad-src`（`agent-src-demo`＋`tool`＋`kernel-13`＋`tools/` 合 `tools`），整個 `defs/` 合 `tools`。`py/` 沒動。

**第 4 刀結論：跑著的四合一多一格 `funcs/`，別的 agent 把它掛成自己的工具就能叫。** `w1/funcs` 有四個內建（`ask` 問並等、`say` 交代不等、`prompts` 看對話、`state` 看狀態）加定義夾自己的（worker 的 `greet`），每支旁邊一份 `NAME.json`，整格合 `tools` 介面（`quad-running` 現在也量這格）。boss `use mount {"name": "w1"}` 後工具清單多了 `w1-ask`…`w1-state`，叫得到 w1 的回話；w1 被殺，`w1-*` 從清單消失、硬叫回 127、boss 照跑，`unmount` 後 boss 又合 `agent-running`。扇出：boss 同一輪叫 w1、w2、w3 三支 `*-ask`，答案都回來；殺 w2 後清單少一組、其他照用。向上回報：spawn 時 `"give": ["say"]`，w4 的工具多一支 `boss-say`，w4 說「job done」，boss 的對話裡看得到。`py/` 沒動。

一鍵重現：`./run.sh > out.txt 2>&1`（約 75 秒；整支 400 秒上限、每個指令 60 秒上限，不會掛住；暫存在 `~/.aos/scratch/quad-1206/run-*`，新的空夾，不刪；開頭 unset 所有 `AOS_*`；起的行程跑完全收）。連跑兩次 `out.txt` 一字不差。

依據：使用者 12-06 晚（逐字）「對了，可以試試看，關於一個同時實作了agent,proc,tool,kernel等介面的agent，包括原始碼和執行時都實作了這四種。然後以此做搭配組合，agent當kernel管理agent，agent呼叫作為tool的agent定義與執行中的agent提供的特定功能」，稍後「可以嘗試更多組合」；另「.aosm不要濫用」「善用json和json schema」。第 1 刀只做施工書第 1 刀。施工書第七節三題使用者 12-06 晚答（逐字）「都先按照推薦，我還在外面玩，等我回家再來修整」：1 甲（原始碼夾放 `.aos/kernel/exec` 配方，執行它臨時起一隻自己、跑完收；proc 面不另擺）、2 甲（定義當 tool 叫一次＝起短命的、答完就走）、3 甲（跑起來多一格 `funcs/`，先放四個內建，定義夾也能自己加）。第 2～4 刀照這三題做（線 quad-234-1206），第 5 刀（邊緣）還沒做。

## 夾裡有什麼

```
quad-1206/
├── quad-agent           py/agent 抄過來（HEAD 9700431cb）加 kernel 那面：起來時另起 aos-kernel P 當子行程、擺 P/.aos/kernel/exec；收攤先收 kernel。
│                        第 2 刀：P/tools 是自己的資料夾（逐支連回 S/tools）；叫工具時環境多 QUAD_SRC；工具 30 秒上限
├── quad-tools           第 2 刀：管理工具 spawn、ps、stop、kill、run（一支程式，看被叫的名字做哪件）；第 3 刀加 nap；第 4 刀加 mount、unmount 與 spawn 的 mount／give
├── defs/boss/           第 2 刀：會管別人的四合一（tools：spawn ps stop kill run echo，各帶 NAME.json）
├── defs/worker/         第 2 刀：被管的四合一（tools：echo upper）；第 4 刀加 funcs/greet（定義夾自己的功能）
├── func-client          第 4 刀：P/funcs 四個內建背後的程式（一包 JSON 進、agent 的回答出）
├── quad_lib.py          第 3 刀：quad-agent 拆出來的一半（入口三種叫法、深度與死線、kernel 面、自己的 tools/）
├── quad-recipe          第 3 刀：定義夾的 kernel 配方（S/.aos/kernel/exec 連到它）
├── defs/helper/         第 3 刀：被當 tool 叫的四合一（tools：nap）；defs/NAME.json 每份定義一份描述，defs/ 整夾合 tools
├── defs/quad/           原始碼夾 S：.aos/.exec -> ../../../quad-agent、.aos/decl（JSON）、llm -> py/fake-llm、prompts/0000-system、tools/（echo、upper 連到 py/alice/tools，各帶 NAME.json）
├── iface/
│   ├── kernel-13/       介面（資料夾寫法，只有一個葉子 .aos/kernel/exec＝檢查程式）：target 要有能執行的 .aos/kernel/exec（spec 第 13、14 條）
│   ├── kernel-13-cases  kernel-13 的 iface-test 夾具（腳本；4 好例、8 壞例）
│   ├── quad-running/    組合介面（只有入口 .aos/.iface）：逐份叫 iface-check，5 份全合才合
│   ├── quad-running-cases  quad-running 的夾具（腳本；3 好例、11 壞例；第 2 刀加「名冊裡有收養來的連結」，第 4 刀加 funcs/ 三種壞法）
│   ├── quad-src/        第 3 刀：組合介面（只有入口）：原始碼夾合 agent-src-demo、tool（量真身）、kernel-13，S/tools 合 tools
│   └── quad-src-cases   quad-src 的夾具（腳本；4 好例＝連到真的四份定義、7 壞例；第 4 刀加「funcs 裡缺描述」）
├── run.sh、out.txt      一鍵驗收與上一次的結果
└── README.md
```

## 跑起來那一格長怎樣

```
P＝K0/procs/quad
├── .aos/proc -> /proc/<PID>   proc   （外面的 K0 擺的；P 的 kernel 不擺、收攤也不刪）
├── .aos/.exec -> ../ask       agent  （執行整夾＝ask）
├── .aos/decl                  agent
├── .aos/kernel/exec           kernel （第 13、14 條）：兩行 sh，exec <P 的絕對路徑>/exec "$@"
├── state、ctl                 proc 與 agent 共用
├── say、ask、prompts、llm   agent
├── tools/                     agent：我能用的（第 2 刀起是自己的資料夾；mount 掛進來的 w1-* 也在這）
├── funcs/                     tool：我提供的（第 4 刀）：ask say prompts state ＋ 定義夾的，各帶 NAME.json
├── exec、procs/、procs_ctl、ns     kernel（P 的 aos-kernel 擺的）
└── .agent.sock、.sock         實作，不是介面（agent 的、kernel 的，不撞名）
```

`P/exec sleep 60` → `P/procs/sleep`（合 `proc-demo`）；`P/exec py/alice` → `P/procs/alice`（合 `agent-running`，問得到）。kernel 是 agent 的子行程、跟 agent 住同一個 cgroup，P 裡起的東西各有一個 cgroup 開在它底下，所以 K0 殺 quad 時整串一起收。

## 實測（`out.txt` 各節）

| 節 | 做什麼 | 結果 |
|---|---|---|
| 0 | K0 起 quad 與一隻普通的 alice；列 P 的樹 | 上面那棵；kernel 的父行程就是 agent |
| 1 | 7 份介面量 P；對照組 | 全 0。對照：普通 alice 不合 `quad-running`（缺 kernel 那三份，逐行印原因）；普通 kernel K0 合 `kernel-release`、不合 `kernel-13`；原始碼夾 `defs/quad` 合 `agent-src-demo`；第 3 刀起也合 `kernel-13`（第 1 刀時不合） |
| 2 | agent 那面照舊 | `ask 'use echo {"text": "hi"}'` 得 `tools said: hi`；`ctl` 不給字退 2、列出 `stop` |
| 3 | kernel 那面 | `P/exec sleep`、`P/exec alice` 都起來、各合介面；`.aos/kernel/exec true`＝0、`sh -c 'exit 3'`＝3、`--obey=frob`＝125；`procs_ctl kill sleep`＝0、格當場不見；`ns` 空檔；直接拿 `aos-kernel P` 去搶這格（它不是 P 的上一層）照舊拒絕 |
| 4 | 外面殺：`K0/procs_ctl kill quad` | 0；格不見；agent、kernel、裡面的 sleep 與 alice 4 支全不在 |
| 5 | 裡面停：`P/ctl stop` | 0（回來時已經結束）；格不見；4 支全不在；log 順序 kernel up → stopped |
| 6 | `aos-kernel` 那兩行單獨試 | 一支 bash 在自己的夾擺好 `.aos/proc`、起 `aos-kernel` 當子行程：起得來（擺了 exec、procs/、procs_ctl、ns）；SIGTERM 後退 143，`.aos/proc` 還在、還指著那支 bash |
| 7 | 夾具 | `kernel-13` 12/12、`quad-running` 14/14、`quad-src` 11/11 |
| 8～12 | 第 2 刀（見下節） | |
| 13～15 | 第 3 刀（見下節） | |
| 16～18 | 第 4 刀（見下節） | |
| 19 | 收 K0 | 前面記下的 44 支全不在；K0 底下 `aos-<PID>-*` cgroup 0 個；命令列帶暫存夾的行程 0 支；K0 那夾不見 |

`py/tests` 全套：在 `git archive` 抄出的乾淨複本上先跑一次（改之前），換上新的 `aos-kernel` 再跑一次，六套結果都是 0 個不合、輸出逐字相同（施工書寫「原 98 項」是舊數字，現在 run.sh 是 109 項）。

## `py/aos-kernel` 改的兩行（施工書第二節衝突 7）

1. 夾裡已有活行程時，**那個活行程是我的上一層（`getppid`）就照起**（原本只認「就是我自己」）。四合一的 agent 先被 K0 起在格裡、`.aos/proc` 指著 agent，再由 agent 起 kernel，所以要這一條。
2. 收攤時 **`.aos/proc` 不是我擺的就不刪**（原本一律刪）。順帶影響舊情形「外面的 kernel 直接起 aos-kernel」：那時 `.aos/proc` 也不是它擺的，現在也不刪——反正外面的 kernel 收格時整夾拿掉，測試照過。

檔頭說明那句跟著改了。

## 【擬】（這刀自己定的，使用者看到可以撤）

- **kernel 那面是子行程，不寫進 agent 的迴圈**（施工書原話照做）：agent 叫工具時整隻停住，工具裡若用 `P/exec` 起東西，kernel 在同一條執行緒就會自己等自己。
- **kernel 5 秒內沒起來，agent 記一行、退 1**；`say` 等 kernel 好了才擺（`say` 在＝整隻好了，連 kernel 那面）。
- **收攤順序**：`ctl stop` 或 SIGTERM → 先 SIGTERM 自己的 kernel、等 5 秒（不走就 SIGKILL）→ 再結束。所以 `ctl stop` 回來時，P 裡起的東西都已經收了。
- **`P/.aos/kernel/exec` 是兩行 sh、P 的絕對路徑寫在裡面**（不靠 `$0` 推），別人從別處連過來叫也找得到 P（施工書衝突 5 同一個想法）。
- **`kernel-13` 只看「`.aos/kernel/exec` 是能執行的普通檔」，不執行它**：執行＝真的起東西。所以「給 CMD 真的會起來」只在 `run.sh` 第 3 節實測，介面量不到。
- **`quad-running` 是只有入口的組合介面**，量 5 份：`agent-running`、`proc-release`、`kernel-release`、`kernel-ns`、`kernel-13`（`agent-release` 跟 `agent-running` 重疊，沒放進組合，run.sh 另外量）。它找 `iface-check` 走 `$AOS_HOME/tool/`（使用者 12-06 定的標準實作位置），沒有 `$AOS_HOME` 回 2。
- `.aosm` 只在兩個介面夾頂層各一份（介紹），其他地方沒有（「.aosm不要濫用」）；`defs/quad/.aos/decl` 是 JSON。
- `defs/quad/tools` 這刀沿用 `py/agent` 的做法（P/tools 連回原始碼夾）；第 2 刀已改成真的資料夾（衝突 6）。
- 夾具做成腳本（像 `iface/tools-cases`）：`quad-running` 的好例要空資料夾與 x 以外的權限，git 存不了。

## 第 2 刀：agent 當 kernel（劇本 a，加 d 巢狀、e 收養、l 起普通程式）

boss 的模型用這五支工具，全部只是包一層自己的 `P/exec`、`P/procs_ctl`（找 P 靠 `$AOS_SELF`：工具拿的是叫它那隻 agent 的環境）：

| 工具 | 參數（inputSchema） | 做什麼 |
|---|---|---|
| `spawn` | `{"def", "name"}` | 起一隻常駐的 agent，等它的 `say` 出現才回。`def` 是自己定義夾旁邊的名字（`QUAD_SRC/..`）或絕對路徑；起之前先拿 `agent-src-demo` 量（不執行它） |
| `ps` | `{}` | 名冊，一份 JSON：`name`、`pid`、`added`（收養來的）、`agent`、`stage` |
| `stop` | `{"name"}` | 客氣：`它/ctl stop`，等那格不見才回；沒有 `ctl` 的（普通程式）回錯，叫你用 kill |
| `kill` | `{"name"}` | 硬：`P/procs_ctl kill`，退出碼照傳 |
| `run` | `{"argv", "name"?}` | 起普通程式。**等於給模型一支 shell，只在假模型下試** |

格名怎麼指定：kernel 用目標的檔名當格名，所以工具先做連結 `P/.spawn/<name> -> 目標`、再 `P/exec 那個連結`（kernel 沒改）；起出來的東西印的字寫進 `P/.spawn/<name>.log`。

| 節 | 劇本 | 結果 |
|---|---|---|
| 8 | a：spawn w1、w2 → ps → kill w1、stop w2；拒絕的三種 | `boss/procs/w1` 合 `agent-running`、`proc-release`、`quad-running`；boss 自己也照合；kill 與 stop 後那格不見、w 與它的 kernel 都不在。名字 `../x` → `ArgumentsBad`（schema 的 pattern）；`def` 不在 → 1；名字被佔 → 1 |
| 9 | d：boss spawn mid（boss 的定義再用一次）、mid spawn w | 三層各合 `quad-running`；從 boss kill mid → mid、它的 kernel、w、w 的 kernel 4 支全不在；重來一次改 stop mid，一樣 4 支全不在 |
| 10 | l：`run` sleep、`sh -c 'sleep 70 & exec sleep 71'` | `boss/procs/sleep` 合 `proc-demo`；kill pair 連它在背景生的 sleep 一起收（cgroup）；stop 普通程式回錯；程式不在 → 1 |
| 11 | e：K0 起 wa、wb；boss `procs_ctl add`（wa 帶 kill、wb 帶 none） | boss 的名冊裡是連結，量得到 `proc-release`、`agent-running`，boss 照合 `quad-running`；kill wa → 兩邊的格都不見；kill wb → 回 1（不聽 kill）；K0 殺掉 boss 後 wb 照活、照答，K0 收得掉它 |
| 12 | aos-daemon 那套目錄（aos-boot-1130 的 `root/`，配方） | `kernel-13` 合、`kernel-demo` 不合（缺 `exec`、`procs/`、`procs_ctl`）：兩套 kernel 佈局只交在 `.aos/kernel/exec` |

**誰收屍**（收養，施工書劇本 e）：行程是 K0 起的、是 K0 的子行程，K0 等它、清它的格；boss 那邊靠 pidfd 知道它沒了，只拿掉自己名冊上的連結。boss 走了不收收養來的。

### 第 2 刀的【擬】

- 管理工具放一支程式 `quad-tools`，看被叫的名字分派；描述是 `defs/boss/tools/NAME.json`（不放 `.aosm`）。
- `def` 只認「自己定義夾旁邊的名字」或絕對路徑；`quad-agent` 叫工具時在環境裡多給 `QUAD_SRC`（自己的定義夾，解開連結後），只給工具，不給 kernel 起的東西。
- spawn 之前只量原始碼夾（`agent-src-demo`，不執行對方），跑起來之後的量測只在 `run.sh` 做，boss 自己不量（施工書第四節）。
- spawn 在背景叫 `P/exec`（自己的 session，工具逾時殺不到它），等 `say` 最多 10 秒；stop 等 `ctl stop` 最多 30 秒。
- 工具上限 30 秒（`QUAD_TOOL_TIMEOUT` 可調）：到了殺那支工具連它的行程組，模型看到 `exited 124 … timed out`。施工書排在第 5 刀，這刀先放進來，因為管理工具會等別人。
- 收養沒做成工具，`run.sh` 直接用 `P/procs_ctl add`（kernel 面本來就有）；boss 的模型看得到（ps）、殺得動（照 obey）。
- aos-daemon 對照量的是 `aos-boot-1130/root`（daemon 的配方夾，不用起 daemon）；沒去起活的 daemon。

## 第 3 刀：定義當 tool（劇本 b，加 h 原始碼夾當 kernel 配方）

入口 `quad-agent` 一支、三種叫法，用「我是不是在自己的格裡」（`AOS_NAME_PID` 等於自己的 PID）分，不猜參數：

| 怎麼被叫 | 做什麼 |
|---|---|
| `K/exec S` | 常駐（跟前兩刀一樣） |
| `K/exec S --once --depth=N --deadline=T '{"text": …}'` | 短命：照常駐起來，那句話當第一句，答案印到 stdout 就結束（0；模型失敗 1；死線到了 124，連自己的 kernel 一起收；深度超過 3 回 125） |
| `aos-call S '{"text": …}'`（不在格裡＝被當 tool 叫） | 轉給呼叫者的 kernel 面：`exec $AOS_SELF/exec S --once --depth=N+1 --deadline=T …`；呼叫者沒有 kernel 面回 125；參數不是帶 `text` 的 JSON 物件回 2 |

| 節 | 劇本 | 結果 |
|---|---|---|
| 13 | b：boss `use helper {"text": "hi"}`；放慢（helper 去 nap 2 秒）時量它；參數不合；呼叫者不是 kernel；深度；死線；helper 還在跑時 boss 收到 stop | 答案 `tools said: answer to: hi`、boss 的名冊答完就空；跑著的 helper 合 `agent-running`、`quad-running`，答完它與它的 kernel 都不在；`{"txt": …}` → `ArgumentsBad`；拿 alice 的環境叫、沒有 `AOS_SELF` → 125；不是 JSON → 2；`QUAD_DEPTH=3` → 125 不起、`=2` → 在深度 3 起來照答；死線已過 → 124 立刻、1.5 秒後（helper 要 nap 5 秒）→ 124、4 秒內回來、boss 名冊空；stop 等手上那步（helper）做完才收，手上那句的 ask 拿到「ended before answering」（退 4），4 支全不在 |
| 14 | h：同一個 `defs/quad` | 合 `kernel-13`、`tool`；`defs/` 合 `tools`；四份定義都合 `quad-src`、`py/alice` 不合（缺 `alice.json`、缺 kernel 入口）。用 `tool-call defs quad …` 叫它（呼叫者是 K0：任何 kernel 都能接）照答、答完 K0 名冊只剩原本的 alice。配方 `.aos/kernel/exec sh -c …`：CMD 說「I am sh, in the kernel side of quad」、退 3 照傳；配方的 kernel、那隻 quad、quad 的 kernel 3 支全不在，暫存夾空；`true` → 0、程式不在 → 127、不給 CMD → 2 |
| 15 | 工具超時：另一棵 K1（環境帶 `QUAD_TOOL_TIMEOUT=2`）裡的 helper `use nap {"s": 5}` | 模型看到 `error: nap exited 124: timed out after 2 s`；它照活、下一句照答 |

### 第 3 刀的【擬】

- **短命的 agent 照常駐的全套起來**（有 kernel 面、`say`／`ask`），只是第一句是參數、答完就走。所以它自己也能再叫 tool、再起東西（巢狀的 g 是第 5 刀）。
- **短命時不印 log**：它的 stderr 是呼叫者的工具的 stderr，會變成呼叫者模型看到的字；它的 kernel 的 stderr 丟掉。錯誤（死線、深度）照印一行 `quad: error: …`。
- **深度與死線**：常駐的深度 0；叫工具時環境給 `QUAD_DEPTH`、`QUAD_DEADLINE`（只有短命的有死線），工具（也就是被叫的定義夾入口）讀它們、改成參數傳給 `K/exec`（K/exec 起的東西拿的是 kernel 的環境，不是叫的人的）。沒有死線的呼叫者（常駐）給「現在＋工具上限−1 秒」：helper 先到點自己收，不靠呼叫者殺工具（殺工具只殺到 `K/exec` 那頭，helper 在 kernel 裡照跑）。
- **配方是「起一個私用的根 kernel、在裡面起一隻自己」**：暫存夾在 `$TMPDIR`（run.sh 指到暫存區），跑完 kernel 收掉自己擺的、配方再移掉空的暫存夾。不給 CMD 回 2，不提供常駐的開機（`aos-boot-1130` 那種）。配方靠被叫的路徑認 S，從別處連過去叫會認錯（回 2）。
- **`quad-src` 的 tool 那份量 S 的真身**（`readlink -f`）：描述放在定義夾真身旁邊（`defs/NAME.json`），所以夾具的好例可以是連到真定義的連結；做出來的壞例旁邊放不了 `NAME.json`（夾具裡每個名字都是一案），所以壞例一律也不合 tool，why 檔另外寫它要測的那一條。
- 「呼叫者不是 kernel」用 `env AOS_SELF=alice 的格` 直接叫入口來演（工具拿的就是叫它那隻的環境）；`py/alice` 沒動、沒給它掛 helper。
- `quad-agent` 超過 300 行，拆出 `quad_lib.py`（入口三種叫法、kernel 面、自己的 tools/）。

## 第 4 刀：跑著的功能當 tool（劇本 c，加 f 扇出、k 向上回報的 say 那半）

| 功能 | 參數 | 做什麼 |
|---|---|---|
| `funcs/ask` | `{"text"}` | 問這隻一句、等答案 |
| `funcs/say` | `{"text"}` | 交代一句、不等（印 `handed over to <名>`；答案進它自己的對話） |
| `funcs/prompts` | `{}` | 看它到目前為止的對話 |
| `funcs/state` | `{}` | 看它的狀態 |
| `funcs/<自訂>` | 定義夾的 `funcs/<名>.json` 說了算 | 定義夾自己加的；跑的時候環境有 `QUAD_FUNC_OF=<P>` 認得是哪一隻 |

boss 這邊多兩支工具：`mount {"name"}`（把它的 `funcs/F` 掛成我的 `tools/<名>-F`：執行檔是連結、描述另寫一份改了 `name` 的）、`unmount {"name"}`；`spawn` 多兩個選填參數 `"mount": true`、`"give": ["say", …]`（把**我的**功能放進**它的** tools，叫 `<我的名>-F`）。

| 節 | 劇本 | 結果 |
|---|---|---|
| 16 | c：spawn w1 → mount → `use w1-ask`、`w1-state`、`w1-greet`、`w1-say`、`w1-prompts`；拒絕兩種；kill w1；unmount | `w1/funcs` 合 `tools`、w1 與 boss 合 `quad-running`；五支都叫得到（`greet` 答「hello boss, from w1 (idle)」）；mount 不在名冊的、普通程式（沒有 funcs/）→ 1；w1 死後清單剩 boss 自己的 9 支、`tool-ls` 藏 5 支、`w1-ask` → 127、boss 不合 `agent-running`（斷掉的連結）、unmount 後又合 |
| 17 | f：spawn w1、w2（帶 mount）；boss 正在 spawn w3 時送進三句 `use w1-ask`、`w2-ask`、`w3-ask` | 同一輪依序做完，第一個與最後一個問的人拿到同一個答案（`… ; tools said: spawned w3 …; mounted w3-* | answer to: one | answer to: two | answer to: three`）；kill w2 → 清單少 `w2-*`、`w2-ask` → 127、`w3-ask` 照答 |
| 18 | k：spawn w4 帶 `"give": ["say"]`；w4 `use boss-say {"text": "w4: job done"}` | w4 的 tools 合 `tools`；boss 的對話裡多了 `user: w4: job done` 與它的回答；`give` 給不存在的功能 → 1、而且是起之前就擋（w5 沒起） |

### 第 4 刀的【擬】

- **`funcs/` 裡每支是 agent 起來時寫的兩行 sh**，P 的絕對路徑寫在裡面（施工書衝突 5）：從別處連過去叫也認得是哪一隻。描述是寫出來的 `NAME.json`（內建）或連回定義夾的（自訂）。`funcs/` 在 `say` 之前擺好（`say` 在＝整隻好了）。
- **自訂功能要有 `NAME.json` 才帶過來**；跟內建同名的不帶（內建的留著）。
- **mount 的連結指向沒解開的 `P/procs/<名>/funcs/F`**：那隻一死、格被拿掉，連結就斷，`tool-ls` 自然藏起來、`tool-call` 回 127，不用另外通知 boss。代價：斷掉的連結留在 boss 的 tools 裡，boss 量 `agent-running` 不合，要 `unmount` 才乾淨（沒做自動清）。
- **掛進來的描述照抄對方寫的**（只改 `name`）：被管的可以在描述裡對老闆的模型下指令（施工書第四節），只記下。
- **mount 拒絕掛自己**（自己問自己必卡）；名字拼出來不是合法工具名的那支跳過、stderr 一行。
- **give 只在 spawn 時給、只給四合一**（它的 tools 是自己的資料夾；連到定義夾的不給，免得改到定義）。`give ask` 能做但會互等（boss 等 w、w 等 boss），施工書排在第 5 刀當卡死案例，這刀只驗 `say`。
- 扇出的「同一輪」靠時機：boss 正在跑 spawn（`state` 寫 `tool spawn`）時送進後三句，它們排進同一輪；連跑兩次 `out.txt` 一字不差。

## 已知、還沒做

- **P 的 kernel 子行程自己死掉**，agent 現在不知道（照樣回答，`P/exec` 回 125「no kernel answering」）：施工書排在第 5 刀。
- 被管的拿到 agent 的整份環境、被管的往上兩層就摸得到 `P/exec`：施工書第四節，第 5 刀才印出來。
- 量跑起來的夾會執行它的 `ctl`、`prompts`（`agent-running` 要的），`quad-running` 也一樣；別拿它量不認識的東西。
- 第 4 刀：互問（兄弟互掛 `ask`、`give ask` 回頭問老闆）會互等，只有工具上限（30 秒）解得開——第 5 刀的卡死案例；mount 進來的斷連結不會自動清。
- 第 3 刀：常駐的被問到一半、問的人逾時走了，它照樣做完、答案沒人收（現有行為）；死線傳下去只到「被當 tool 叫的定義夾」這條路，`spawn` 起的常駐不帶死線。
- 第 2 刀：被管的往上兩層就是 boss 的 `exec`、`procs_ctl`，能起兄弟、殺兄弟（施工書第四節，第 5 刀印出來）；`run` 等於給模型 shell；名字被佔時不會自動改名（直接回 1）；「換老闆」（施工書 n）不做。

## 現成的輪子（施工書第五節，12-06 上網查一次）

都只借概念、不抄程式，授權不影響：A2A（agent card 的想法；a2aproject/A2A 是 Apache-2.0）、MCP（tool 描述的形狀，已經在用；規格原本 MIT、正在轉 Apache-2.0，文件 CC BY 4.0）；OpenAI Agents SDK（「agent 當 tool」）與 Erlang/OTP supervisor 這次的搜尋沒查到授權頁，憑記憶分別是 MIT 與 Apache-2.0，只借名字與想法，不相依。
