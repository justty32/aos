使用者 12-02 早上（公司）要 eca-aos 看 fsm agent「每次都要寫檔」，問能不能弄成 FUSE 或其他；被問在意哪一點，答「都有，然後socket也不錯。」。派 opus 只讀實測（`~/.aos/scratch/fsm-writes-1202/`）：**閒著時每拍 0 次寫入**（只有 5 秒一次的 hook 寫 3 檔），閒著的成本是每秒起 2.5 次程式；**處理一封信約 145 個檔案動作**（agent 自己 66、llm kernel 76、回信 3）；閘（第 3 刀）掛上後寫入不減反增。eca-aos 的方向與三條路**【擬】，使用者還沒定；沒動任何程式**。

# fsm agent 寫檔量測與常駐化（12-02 早上，公司）

← [2026-12-02](README.md)｜前情：[三種用法與看用之分-1202](三種用法與看用之分-1202.md)、[v1規範草稿-1201](../01/v1規範草稿-1201.md) 第十則（「現有的aos agent是能用，但是頻繁往資料夾寫檔，我其實一直想改很久了。不過沒關係，可以先用甲」）｜範本 [`agent-fsm`](../../../proto8/templates/agents/agent-fsm/README.md)

## 原話（逐字）

> 去看看fsm agent那塊，他現在是每次都要寫檔，能直接幫我弄成fuse嗎？或是其他的？

eca-aos 問：在意寫檔的哪一點——硬碟一直被寫、慢、資料夾裡東西一直變很吵，還是覺得狀態本來就不該是檔案？

> 都有，然後socket也不錯。

## 量到的（opus 12-02，這台；重跑指令與原始紀錄在 `~/.aos/scratch/fsm-writes-1202/`）

量法：自己寫的 inotify 監看程式，起一棵拋棄式的樹（root daemon、假腦 kernel、一隻範本原樣的 agent-fsm），閒置看 30 秒與 70 秒，再送一封信看到回信寄出。「哪支程式寫的」是對照程式碼推的，沒有 strace。

### 閒著

- **aos-loop、aos-fsm、idle.py 一拍裡都不寫檔。** `state.json`、`state_flux.json`、`stage.txt` 內容沒變就不寫，30 秒一次都沒寫。
- 閒著時會寫的只有 on_clock hook：

| hook | 多久一次 | 每次寫 |
|---|---|---|
| context_wrap | 5 秒 | 3 檔（`hookeds/context_wrap/on_clock.json`、`event.json`、`on_clock_next.json`），都是寫暫存檔再改名 |
| mail_notify | 60 秒 | 2 檔 |
| timer | 300 秒 | 2 檔（看程式推的） |

- **閒著真正的成本是起程式和讀檔**：一拍約 0.4 秒，每拍起一次 aos-fsm 加一支 python3，開約 50 個檔再加約 22 個 `.pyc`。
- 線上的 `mine_paper/procs/main` 看 20 秒，跟上面一致。

### 處理一封信（2 次問腦、1 次工具、寄出回信，約 6.5 秒）

| 哪裡 | 檔案動作數 | 最大的幾項 |
|---|---|---|
| agent 自己的 stack | 66 | `queue/` 收一封信約 17 個；`think/reply/` 每次腦回信建夾、改名、刪；`stage.txt` 7 次；`think/request.json` 每次問腦把整份對話重寫一遍（這次 26 KB，對話越長越大） |
| llm kernel | 76（每次問腦約 38） | 請求信箱、每個請求一個小格（`loop.json`、`proc.json`、`state.json`、`request.json`、`reply.json`… 先寫後刪）、帳本 |
| 回信的信箱 | 3 | |
| **合計** | **約 145** | |

有 fsync 的只有 `letters.json` 與信件本身。

### 誰在讀（要換跑法時會動到的）

別的程式會讀的：`history.jsonl`、`letters.json`、`observed.jsonl`、`stage.txt`、`state.json`、`state_flux.json`、`queue/`、`think/reply/`。讀的人有 `aos-agent` 的 `listen`／`ask`／`state`／`ctl ls`、subagent 工具、aos-daemon（判卡住）、hook、eca。其餘（`think/request.json`、`hookeds/*`、`on_clock_next.json`…）是私用的。

### 閘（idle-polling 第 3 刀）掛上之後

- **寫入不會變少**：閒置 30 秒從 18 次變 24 次（每次放行多寫一次 `idle_gate.json`）。
- 省的是程式：python 從每秒 2.5 次降到 0.2 次。
- **不在 idle 那格時，閘每拍都寫 `idle_gate.json`**：等腦回信時每秒多 2.5 次寫入，這一輪多 14 次。這是第 2 刀（493168e2a）帶進來的，掛範本前該改成沒變就不寫。

### 這台機器

tmpfs 有（`/dev/shm` 7.7G、`/run/user/1000` 1.6G）；`/dev/fuse`、`fusermount3`、`libfuse3.so.3` 有；**libfuse3 標頭與 Python 的 FUSE 套件都沒有**（要裝才能寫 FUSE 程式）。

## 讀成什麼（【擬】）

1. 「每次都要寫檔」精確地說是**每封信**約 145 個檔案動作，不是每一拍。每一拍的毛病是起程式。
2. 兩個毛病是同一個原因：**agent 沒有一支一直活著的程式**。每拍起短命程式，所以狀態、收到的信、問腦的請求與回覆，全都要先落成檔案，下一支程式才接得到。
3. 所以改放 tmpfs、沒變就不寫只能治「硬碟被寫」；使用者四點都在意，要治本就是**讓 agent 變成一支常駐程式**。

## 常駐 agent 的樣子（【擬】）

照[今天早上的概念](../../../spec/concept.md)擺：

| bob 底下 | 是哪一類 | 內容 |
|---|---|---|
| `sock` | 投遞目標 | unix socket；一條連線送一個請求，回覆走同一條連線回來 |
| `say`、`ask`、`state`、`stop` | 工具 | 小程式，在叫的人那邊跑，裡面連 `sock` |
| `history.jsonl` | 給你看的 | 對話紀錄，只附加，有新內容才寫 |
| `.aos/decl/…` | 給你看的 | 說明 |

- **狀態放記憶體**：現在哪一格、等誰回覆、排隊的信，都不落檔。
- **回覆走同一條連線**：`ask` 送出去就在那條連線上等，不用 `letters.json` 配對，也不用輪詢 `history.jsonl`。
- **閒著不花 CPU**：程式睡在 socket 上，有人連進來才醒；不需要每拍起程式，也就不需要閘。
- **要留的只剩對話紀錄**：一輪寫 1～4 次附加。當掉重起時讀回 `history.jsonl`；正在做的那一輪會掉，寄的人那條連線斷掉就知道。要連這個都不掉，就多一份收信的流水帳（每封信多一次附加）。
- **FUSE 是之後可選的一層**：同一支程式，想用 `cat` 看狀態的人再掛；不掛也能用。這台現在缺套件，裝了才能做。
- **問腦**：先經現有的 llm kernel（鑰匙、額度、帳本都在那裡），所以 kernel 那邊每次問腦約 38 個檔案動作**還在**；第二步再給 kernel 開 socket。直接打 API 會繞過帳本，不推薦。

## 三條路（要使用者定）

| | 做法 | 大小【估，沒做過】 | 代價 |
|---|---|---|---|
| **A（推薦）** | 在 proto9 **新做一隻最小的常駐 agent**，就是上面那個樣子，當「第一個 bob」。現有 fsm agent 不動、照跑 | Python 400～700 行＋測試；只有收話、問腦、跑工具、回話 | 一開始沒有現有 agent 的 compact、goal、hook、subagent 那些，用到再加；12-01 定的「第一個 bob 先用甲（現有 agent 補 decl）」會被這條換掉 |
| B | 把現有 proto8 fsm agent 改成常駐 | 很大：四格狀態、hook、`aos-agent` 指令、daemon 判卡住都要跟著改，測試五百多條 | 所有在跑的 agent 一起受影響；跟 11-25 定的「新 proc 介面在 proto9 做，proto8 不為它改」相反 |
| C | 不換跑法，只砍最大的幾項：問腦改走 socket、`request.json` 不整份重寫、hook 的檔搬 tmpfs | 中 | 治不了「狀態不該是檔案」與每拍起程式 |

推薦 A 的理由：四點都治得到；不碰在跑的樹；跟 11-25 的決定同方向；也正好是 v1 清單裡要做的 bob。

## 跟著要處理的

- **idle-polling 第 3 刀**：走 A 的話，新 agent 用不到閘。第 3 刀繼續擱著；若之後還是要掛，先修「不在 idle 時每拍寫 `idle_gate.json`」。core 還沒被告知這個發現。
- eca-claude 這種 agent（包著 `claude -p` 的）也用 `queue/`、`letters.json`、`history.jsonl`，這次沒量、沒談。

## 問使用者的

1. 走 A、B 還是 C？（推薦 A）
2. 小的兩條（附推薦）：回覆走同一條連線回來（推薦要）；問腦先經現有 llm kernel、之後再給 kernel 開 socket（推薦要）。

## 使用者的回答（12-02 早上）

> 好，都按推薦

記成（照 `proto9/spec` 的標法：他自己挑的路是定，跟著推薦的細項標【擬】）：

- **定：走 A**——在 proto9 新做一隻最小的常駐 agent，socket 當底；現有 proto8 fsm agent 不動。12-01 的「第一個 bob 先用甲（現有 aos agent 補 decl）」被這條換掉。
- 【擬】回覆走同一條連線回來。
- 【擬】問腦先經現有的 llm kernel（`aos-llm ask`），之後再給 kernel 開 socket。

接著：派 opus 做 `proto9/experiments/agent-sock-1202/`（暫存 `~/.aos/scratch/agent-sock-1202/`，不 commit），回來 eca-aos 看 diff 交件，再派 fable 只讀審。

## 使用者補一句：預設都不寫檔（12-02 近中午）

> 我是希望都先不要寫檔啦，就是我在ctl下save/dump指令後，他才把一些東西弄出來，或是設定auto save/dump，他才定期做保存

記成：

- **定：預設什麼檔都不寫**，對話紀錄也放記憶體。上面「`history.jsonl` 只附加」那格被這條換掉。
- **定：對 ctl 下 `save`／`dump` 才把東西弄出來；設了 auto save／dump 才定期保存。**

細項（【擬】，eca-aos 的讀法，還沒問）：

1. `save`＝agent 把能還原的東西寫成檔（對話紀錄與設定），重起時有這個檔就讀回來。
2. `dump`＝把現在的東西印在那條連線上，不落檔；要存哪裡由叫的人自己導（`bob/ctl dump > x.jsonl`）。
3. 自動保存只在有新內容時寫；閒著不寫，也不留計時器。
4. `ctl` 做成一支工具，收 `save`、`dump`、`autosave <秒>|off`、`state`、`stop`。
5. 後果：沒 `save` 過就當掉，整段對話都沒了。

做的那隻（`agent-sock-1202`）是照「`history.jsonl` 只附加」出發的，這句到的時候它已經在跑；回來後再派一輪改。

eca-aos 把上面細項 1～4 與後果（第 5 點）講給使用者，使用者回：

> 對，就是要這樣

→ 細項 1～5 **定**：`save` 寫成能還原的檔、重起讀回；`dump` 印在連線上不落檔；自動保存只在有新內容時寫；`ctl` 一支工具收 `save`、`dump`、`autosave <秒>|off`、`state`、`stop`；沒 `save` 過就當掉，整段對話都沒了。

## `ctl` 能執行還是能寫（12-02 近中午）

> 話說ctl是可執行和可寫入的？

eca-aos 答：照計畫 `ctl` 只能執行（工具，裡面連 `sock`），普通檔做不到同一個名字兩種都收。想用 `echo` 寫，就另開只能寫的具名管道 `ctl.in`、`say.in`（只送不回；要看結果的 `dump`、`state` 還是用工具；agent 當掉時寫的人會卡住）。同一個名字兩種都收要 FUSE。`sock` 的權限設成只有讀寫、不帶執行。打算第二輪一起加具名管道。

> 好，這不錯

→ **定**：第二輪加 `ctl.in`、`say.in` 兩個具名管道；`ctl` 這個名字維持只能執行。

## `.out`（12-02 近中午）

> 歐歐，那這樣的話，.out感覺就可以bob/history.out >> history.jsonl

讀成（【擬】）：

- 名字的尾巴說方向：**`X.in` 是往裡寫的（只能寫），`X.out` 是往外拿的**。
- 照原話的寫法，`bob/history.out` 是被執行的那個（後面直接接 `>>`），所以 `history.out` 是一支只能執行的工具，執行它就把對話紀錄印出來，要存哪裡由叫的人自己導。跟 `ctl dump` 是同一件事的另一個名字。
- 另一種做法是讀的具名管道（`cat bob/history.out >> history.jsonl`），照第 2 條那是「只能讀」。原話沒寫 `cat`，先照「執行」做。
- 第二輪一起加 `history.out`、`state.out`；`ctl dump`、`ctl state` 照留。

eca-aos 問 `.out` 是被執行的那種、還是用 `cat` 讀的那種，使用者回：

> 對，就是執行的那種。

→ **定**：`X.out` 是執行它就把東西印出來的工具（只能執行）；`X.in` 是往裡寫的（只能寫）。

## `.in`／`.out` 做成 decl（12-02 中午）

> .in,.out這塊，幫我弄成decl，我想想...就用.aos/decl/util/dots/in還有/out吧

> 副檔名感覺用dots不太對

讀成：

- **定**：`.in`、`.out` 這套名字的約定做成介面宣告，放 `util/` 底下，`in`、`out` 各一個宣告。`X` 有那個宣告，就是 `X` 說自己底下 `名字.in` 是往裡寫的、`名字.out` 是執行就印出來的。
- **沒定**：中間那一段的名字。`dots` 使用者自己說不太對。eca-aos 推薦 `suffix`（`.aos/decl/util/suffix/in`、`/out`；`ext` 較短，但容易讀成 external）。
- 名字定了才寫進 `proto9/spec`（預計第 44 條，放第一節第 9 條後面），並在 `agent-sock-1202` 擺這兩個宣告。`util/` 是 `aos/` 以外第一個出現的名字空間。

eca-aos 推薦 `suffix`（Unix 自己就把檔名尾巴叫 suffix；`ext` 易讀成 external、`tail` 撞指令名、`io` 沒說出是靠檔名尾巴認的），使用者回：

> 好，那就suffix

→ **定**：`.aos/decl/util/suffix/in`、`.aos/decl/util/suffix/out`。寫進 [`proto9/spec` 第 44 條](../../../proto9/spec/README.md)。`agent-sock-1202` 還沒擺這兩個宣告，下一輪加。

## 做出來的結果（`proto9/experiments/agent-sock-1202/`）

| | fsm agent | 第一輪 9a6c6c6b3 | 第二輪 737df56d4 |
|---|---|---|---|
| 一輪（2 次問腦＋1 次工具）在 agent 自己夾的檔案動作 | 66 | 4 | **0** |
| 同一輪在 llm kernel 那邊 | 76 | 94 | 約 93（每次問腦約 47） |
| 閒著時起程式 | 每秒 2.5 支 | 0 | 0 |
| 閒著 30 秒寫入／CPU | 18／沒量 | 0／0 | 0／0（自動保存開著也是） |
| 一次 `ctl save` | — | — | 1 個動作（寫暫存檔、fsync、改名） |

- 直接連 socket 問一次 0.5～0.8 ms；經 `ask` 工具約 50 ms（起 python3 的時間）；經 `aos-llm`＋假腦 kernel 約 1.3 秒（慢在 kernel）。
- 單元測試 30 項（eca-aos 重跑過）；經真的 `aos-llm` 的端到端是 opus 跑的。**沒接過真的模型**；fable 只讀審查中。
- kernel 那邊比 fsm 多，是因為 `aos-llm ask` 的回信信箱在 kernel 的夾裡，fsm 的在 agent 自己夾（算在 66 裡）。

## 做出來後回頭看規範（opus 兩輪回報的卡點＋eca-aos 的想法，【擬】，還沒跟使用者談完）

1. **看權限的順序要寫明**：腳本要讀得到才跑得起來，所以能執行的一定也能讀；socket 是能讀也能寫。建議第 2 條補：有執行就看執行，沒有就看寫，兩樣都沒有才是給你看的。
2. **socket 的「寫」是連上去送請求**：`echo >> bob/sock` 會失敗。第 3 條「用附加」只管普通檔（條文已經這樣寫），第 2 條補一句「投遞」包括連上去再寫。
3. **投遞目標不在時，`>`、`>>` 會自己造出一個普通檔**：agent 正常停會刪掉管道，之後有人 `echo x > bob/say.in` 就在 bob 夾生出一個沒人讀的檔，下次 agent 還起不來。想法：bob 夾擺好之後改成不能寫（存檔另放子夾），這時 `echo` 會直接報錯；規範可以說「投遞目標不在時，寫的人不該自己造出來」。
4. **同一個帳號時，權限是擺給人看的**：agent 跟叫的人同帳號，管道 0200 連 agent 自己都讀不到，要先開好再改權限。所以「照叫的人看到的權限算」實際上是照 agent 擺出來的算。
5. **`.out` 用 `cat` 看到的是工具的原始碼**，不是對話紀錄。第 44 條已寫明 `.out` 是執行的。
6. **概念裡的例子 `echo "hello" >> bob/say`** 跟做出來的不一樣（做出來是工具 `say`＋投遞目標 `say.in`）。
7. **預設不寫檔之後，「給你看的」幾乎只剩 `.aos/decl`**：要看對話得執行 `history.out`，「看」大多變成「用工具看」。
8. 寫管道會改管道的修改時間（核心做的），所以「一輪 0 個檔案動作」對 `ask`、`say`、socket 成立，對 `say.in` 不算。

## 宣告的位置改到 `aos/` 底下（12-02 午後）

> 等等，還是放X/.aos/decl/aos/util/suffix/in, out吧

→ **定**：`X/.aos/decl/aos/util/suffix/in`、`X/.aos/decl/aos/util/suffix/out`（前面「`.aos/decl/util/suffix/…`」被這條換掉）。`proto9/spec` 第 44 條跟著改。

## 使用者：有 litellm proxy、三處都先用推薦（12-02 午後）

> 我開了local litellm proxy，可以用localhost:4000訪問，用gpt系列的。可以都先用推薦

記成：

- 【擬】規範三處照推薦，寫進頂層 `spec/README.md`：第 2 條補「看的順序」與「投遞包括連上去再寫」；第 3 條補「投遞目標不在時，寫的人不該自己造出來」。
- 【擬】程式：bob 夾擺好後改成不能寫，存檔另放子夾。
- **接真的模型用 `localhost:4000` 的 litellm proxy，gpt 系列。** eca-aos 試過：不用鑰匙，OpenAI 的 chat completions 形狀，`chatgpt-gpt-6-luna` 回得來。
- eca-aos 的做法【擬】：agent 加第三種腦——直接對這種 HTTP 位址問（標準庫就能做）。proxy 自己管鑰匙與用量，等於已經開了 socket 的 kernel，所以每次問腦在 llm kernel 那邊的約 47 個檔案動作也跟著沒了。`aos-llm ask` 那種腦照留。

## 設計頁（12-02 午後）

> 可以弄個artifact，講解這個新的fsm agent的設計，包括他的使用方法、檔案布局，可訪問/產出的東西的格式、吃的環境變數之類。這東西不需要適應proto8那些

- 頁：https://claude.ai/artifact/UtYaPuuNVevjbD6yfKLkLq（源檔 `~/.aos/scratch/agent-sock-1202/design/agent-sock.html`；tmux `alt-agent-sock` 的另一個 claude 發佈，要改版就改源檔、請它對同一網址重發）。
- 頁上寫的是設計的樣子；還沒做進程式的標「下一輪」。
- **定**：這隻不用配合 proto8。
- 頁上 eca-aos 自己定的（【擬】，等使用者看）：
  1. 環境變數只有三個：`OPENAI_BASE_URL`、`OPENAI_API_KEY`（沿用大家已在用的名字）、`AOS_AGENT_MODEL`；選項 `--llm-url`、`--model` 蓋過；工具不讀任何環境變數。
  2. 腦的位址沒有預設值，沒給就不起。
  3. proto8 那條問腦的路（`aos-llm`、`AOS_LLM_KERNEL`）整個拿掉（上午的【擬】「問腦先經現有 llm kernel」被「不需要適應proto8那些」換掉）。
  4. 存檔搬進子夾 `save/`，bob 夾本身改成不能寫。

## fable 只讀審 737df56d4（12-02 午後；腳本與 log 在 `~/.aos/scratch/review-agent-sock-1202/`）

- **「預設不寫檔」成立**：另用 audit hook＋inotify 看 bob 夾、cwd、`/tmp`、家目錄，9 輪 0 個事件；閒置 20 秒 0 CPU、沒有計時器；寫到別處的只有 stderr 的紀錄。單元 30 項跑 4 次＋壓著跑都過。
- **接真模型前要修的三件（都跑過證實）**：
  1. 模型在想時按 Ctrl-C，收尾常卡死（真 `aos-llm` 15 次卡 5 次；`sock` 與管道已刪、程式還活著佔著鎖）。
  2. 帶孤立代理字元（半個 emoji）的訊息或模型回覆，讓 `dump`、`save` 不回，開著自動保存時停不了。
  3. stderr 壞掉（關掉終端機、`tee` 那頭死了）就停不了、也不再做事。
  - 共同原因：收尾那段中途出任何錯，就永遠收不完。
- **中**：`edit` 碰到非 UTF-8 檔整輪失敗；工具把話裡的 `-h`、`-v` 吃掉（`bob/say what does -h mean` 印用法、退 0、話沒送）；管道收過超長一段後，下一則正常的話被無聲丟掉；沒接 SIGHUP；`shell` 跑 `server &` 會卡滿時限；模型回空內容被當成功；存檔別的帳號讀得到；既有的夾不查主人、暫存檔會跟著 symlink 寫。
- **要使用者定的（只讀程式）**：問腦沒有時限；一輪失敗整輪不留（工具已經改了檔，模型卻不記得）；對話只長不短，超過模型上限後每輪都失敗；模型回覆只留內容與工具呼叫。
- 低的與 README 對不上的幾處見第三輪的派工。

**第三輪（opus，背景，不 commit）**：照設計頁做「下一輪」那些（直接問 OpenAI 形狀的 HTTP 位址、拿掉 proto8 的 `aos-llm`、三個環境變數、`aos/util/suffix` 兩個宣告、bob 夾不能寫＋存檔搬 `save/`、全部只給主人）＋修審查的高與中＋用 `localhost:4000` 的 `chatgpt-gpt-6-luna` 跑約 10 次真的模型。eca-aos 先定的【擬】：問腦時限預設 300 秒；失敗的輪保留到失敗為止、加一句說明；加 `ctl cancel`（中斷這一輪、排隊的留著）；連上不送話的連線 30 秒後關。

eca-aos 把審查要定的四件與設計頁的四條【擬】講給使用者，使用者回：

> 都先按照推薦

→ 照做、仍標【擬】（可以撤）：問腦時限預設 300 秒；失敗的輪保留到失敗為止、加一句說明；加 `ctl cancel`；對話壓縮這輪不做；環境變數 `OPENAI_BASE_URL`／`OPENAI_API_KEY`／`AOS_AGENT_MODEL`；位址沒有預設值；拿掉 `aos-llm` 那條路；存檔搬 `save/`、bob 夾不能寫。

## 第三輪結果（44b466a9a）

- **真的模型接上了**：`localhost:4000` 的 `chatgpt-gpt-6-luna`。opus 的 `real.py` 六步全過（純問答、跑 `shell`、寫檔讀檔、存檔後 kill -9 再重起接著聊、做到一半 `ctl cancel`、`ctl stop`；共 9 次問腦）。eca-aos 另親手走過一遍：`ask`（模型用 `write` 建檔並回報大小）、`say.in`、`state.out`、`ctl save`、`ctl stop`、停後 `echo x > bob/say.in` 被擋（Permission denied）。
- **不再靠 proto8**：腦直接連 OpenAI 形狀的位址，agent 自己那條執行緒做；只讀 `OPENAI_BASE_URL`、`OPENAI_API_KEY`、`AOS_AGENT_MODEL`。
- **一輪（2 次問腦＋1 次工具）整條路 0 個檔案動作**（第二輪 kernel 那邊還有 93）。
- 審查的高 3、中 8 都修了，修前修後都跑過探針（例：問腦時 Ctrl-C，修前 20 次卡 15 次，修後 40 次 0 次）。單元測試 39 項（eca-aos 重跑過）。
- 佈局照設計頁：bob 夾 0500、`save/saved.jsonl`、全部只給主人、`aos/util/suffix` 兩個宣告。
- 沒驗到的：https 與要鑰匙的端點；這一輪本身沒審；只在公司這台跑過。
- 設計頁更新到第三輪，重發在同一個網址。

第三輪回報的規範卡點（沒談）：頂層第 2 條沒說資料夾（資料夾的執行位元是「能進去」，不算工具）；全部只給主人之後，別的帳號連說明都讀不到；`.out`「只能執行」字面像 `--x`，腳本其實是 `r-x`。

使用者對第一個卡點（資料夾照第 2 條會被讀成工具）回：

> 資料夾的話自然不適用於這些。

→ **定**：頂層第 2 條（能怎麼用看權限）不適用於資料夾。已寫進 `spec/README.md` 第 2 條。另兩個卡點（只給主人時別的帳號讀不到說明、`.out` 的字面）沒談。

使用者對另兩個卡點回：

> 另外兩個也都按照推薦

這兩個我當時只列了問題、沒寫推薦，推薦是這時補上的，照做並標【擬】：

1. **全部只給主人，別的帳號讀不到說明**：維持只給主人當預設（現在所有 agent 同一個帳號，不受影響；安全優先）。要給別的帳號用，之後加一個起 agent 時的選項來開放（說明可讀、工具可執行、`sock` 可寫一起開）。規範不用改。
2. **第 44 條 `.out`「只能執行」的字面**：條文改成「拿來執行的」，加一句「照頂層第 2 條的順序看；腳本的權限常是能讀也能執行」。已改 `proto9/spec/README.md`。

## fable 審第三輪 44b466a9a（腳本與輸出在 `~/.aos/scratch/review2-agent-sock-1202/`）

- **沒有高**，不擋日用。上一輪的高 3、中 8 它自己重打一遍都修好了：收尾 96 次全退 0（最慢 0.12 秒）；失敗、取消、到上限、工具出錯、存檔讀回之後送給模型的對話都合法；不寫檔成立（8 輪 0 個事件）；HTTP 用戶端的各種回覆形狀、逾時、取消、https 驗證都對。
- **日用前建議先修的三件中（都跑過）**：
  1. `--dir` 指到既有的夾會蓋掉裡面的檔（例如把 `--dir` 當成 `--ws` 打），夾還留成 0500。
  2. `shell` 工具殺不到離開行程組的程式（最常見是 `timeout N 指令`），卻跟模型說「killed」；agent 被 kill -9 後它們也還活著。
  3. 鑰匙會傳給模型跑的每個指令；端點回的錯若帶鑰匙，會進對話與存檔。現在沒設鑰匙不會發生。
- 低：指令裡 SIGINT 被忽略、`timeout_s` 給字串被忽略、重複工具 id 加取消少補一則、名字非 UTF-8 時 traceback、HTTP 小地方（轉址、gzip、位址結尾）、舊存檔的退路、存檔失敗無限重試、幾個看時間的測試、測試會留行程。
- 第三輪的單元測試留了一支 `setsid sleep`（pid 2692762，跑了 40 分鐘），eca-aos 確認是測試留的、已停掉。

**第四輪（opus，背景，不 commit）**：修三件中＋上面的低＋測試的毛病＋README 不實的幾行；`--max-rounds` 預設 8 改 30【擬】；改完再跑一次真的模型。

## 沒有 ws、一輪不設限（12-02 13 點）

> 應該就沒有ws了，cwd就是他的目標。一輪不要設限

→ **定**：
- 拿掉 `--ws`。agent 起來時所在的資料夾（cwd）就是模型的工具做事的地方。
- 一輪問腦幾次不設上限（拿掉 `--max-rounds` 與 `round_cap`；第四輪派工時寫的「預設改 30」作廢）。要停一輪用 `ctl cancel`。

第四輪已經出發，這兩件等它回來後再派一小輪改，設計頁跟著改。

## save／load 可以指定資料夾（12-02 13 點）

> save/load應該要可以指定從哪個資料夾讀取/保存

→ **定**：存與讀都能指定資料夾（單位是資料夾，不是檔）。

細項（【擬】，eca-aos 的讀法）：

1. `ctl save [資料夾]`：沒給就存到預設的 `bob/save/`；有給就存到那個資料夾（沒有就建，只給主人）。這次存到別處，不改自動保存寫的地方。
2. 新增 `ctl load [資料夾]`：把記憶體裡的對話換成那個資料夾裡存的。正在做一輪時不收（回「正在忙」）；還沒存的內容會被換掉。
3. 起來時 `--load 資料夾` 指定讀哪一份；沒給就讀預設的。`--save-dir 資料夾` 改預設存的地方（自動保存也寫那裡）。
4. 相對路徑：用 `ctl` 工具時照叫的人所在的資料夾算（工具先換成絕對路徑再送）；直接走 socket 或 `ctl.in` 時照 agent 的 cwd 算。

跟「沒有 ws、一輪不設限」一起，等第四輪回來後派一小輪做。

## 第四輪結果（4d7ede95a）與第五輪

- 第四輪：審查的中 3 都修了，修前修後跑過探針。`--dir` 要是新的或空的，擺過的留記號 `.aos/agentd`【擬】；`shell` 改由 `shellguard.py` 守門，把指令開出來的所有後代都殺掉，殺不到的（交給 systemd／tmux／at 起的、指令自己把守門殺掉的）照實回報；鑰匙讀完就從環境拿掉、錯誤訊息裡遮掉。單元測試 39→53 項（eca-aos 重跑過）；真的模型六步全過。這輪本身未審。
- 副作用：第三輪以前建的 bob 夾沒有記號，現在起不來，要用新的夾。
- 第五輪（opus，背景，不 commit）：拿掉 `--ws`、拿掉輪數上限、`ctl save [夾]`／`ctl load [夾]`／`--load`／`--save-dir`。

## 預設存讀的地方：`./.aos/agent/`（12-02 13 點半）

> save的時候，沒指定的話應該就是./.aos/agent/吧？load的時候也是？

eca-aos 的讀法（【擬】，回覆時跟使用者確認）：

- `./` 是 **agent 的 cwd**（上一則「cwd就是他的目標」）。沒指定時，`ctl save`、`ctl load`、起來時自動讀、自動保存，都用 `<agent 的 cwd>/.aos/agent/`。
- 合頂層第 1 條：`X/.aos` 是 `X` 的 aos 描述；agent 在 `X` 做事，它存下來的東西就放 `X/.aos/agent/`，跟著那個工作的資料夾走。
- 連帶：bob 夾裡不再有 `save/`，整個 bob 夾只剩執行時的東西（`sock`、管道、工具、decl）。
- 邊緣：同一個資料夾起兩隻 agent 會存到同一份、互相蓋。先照使用者說的不分名字；要分可以之後改成 `.aos/agent/<名>/`。

第五輪是照 `bob/save/` 出發的，回來後再改這一處。

> 啟動的時候如果沒指定定義，那或許就是接著試試看load？

eca-aos 的讀法（【擬】，回覆時跟使用者確認）：

- 起來時的順序：**有指定定義就照定義起；沒指定就試著從 `./.aos/agent/` 讀；那裡也沒有，就用內建的預設值起一隻新的。**
- 這隻現在沒有「定義夾」，定義就是起的時候給的那幾樣：系統提示、模型、腦的位址、名字。要讓「接著讀」讀回同一隻 agent，存檔得把這幾樣也記下來（鑰匙不存）。
- 同一樣東西幾個地方都有時，誰蓋誰：指令列選項 ＞ 存檔裡的 ＞ 環境變數 ＞ 內建預設。
- 沒問的：要不要像 proto8 那樣有一個定義夾（`--def 資料夾`）。先不加。

## 定義是任何循址得到的東西；同夾多隻用 `./.aos/agents/xxx`（12-02 13 點半）

eca-aos 問要不要加定義夾（`--def 資料夾`）、推薦先不加，使用者回：

> 定義夾...未必要定義夾，可以是定義檔，反正就是一個可以被unix路徑循址的，然後他會走一些decl去做。如果有多個agent在同個資料夾，那可能就是後啟動的發現到./.aos/agent裡面有標示，他就會提示已經有agent在這邊做事了，問說是否要開./.aos/agents/xxx

記成：

- **定**：定義不限資料夾，可以是檔；只要 unix 路徑循址得到。agent 照那個東西的 decl 決定怎麼用它。
- **定**：同一個資料夾有多隻時——後起的那隻看到 `./.aos/agent/` 裡有標示，就提示「已經有 agent 在這裡做事」，問要不要改開 `./.aos/agents/xxx`。
- 前兩則的讀法（`./` 是 agent 的 cwd；沒指定定義就試讀 `./.aos/agent/`）使用者沒有反對，接著往下講，照做、仍標【擬】。

細項（【擬】，eca-aos 的讀法）：

1. 起的時候用 `--def 路徑` 指定定義。
   - 路徑是**檔**：它本身就是定義檔（JSON：系統提示、模型、腦的位址、名字、自動保存秒數；都可省）。
   - 路徑是**資料夾** `D`：看 `D/.aos/decl/aos/agent/def/path`，裡面寫定義檔在哪（相對於 `D`；比照 daemon 的 `aos/ctl/file/path`「宣告說東西在哪」）。沒有這個宣告就不認、報錯。
2. 標示：agent 起來時在 `./.aos/agent/` 放一個檔 `running`（誰、行程號、bob 夾在哪、何時起的），活著時鎖著它；正常停時刪掉。強制殺掉後留下的標示沒人鎖著，下一隻當它是過期的、直接接手。
   - 這是起來時的一次寫入（跟擺 `sock`、工具同一類），不算「做事時寫檔」。
3. 後起的那隻看到有人鎖著：
   - 在終端機上：印出已經在這裡的是誰，問要不要改用 `./.aos/agents/<自己的名字>/`；答是就用那裡當預設存讀的地方，答否就不起。
   - 不在終端機上（沒人可問）：不起，訊息裡說可以加 `--save-dir ./.aos/agents/<名字>` 再起。
4. 存檔多記定義那幾樣（鑰匙不存）。同一樣幾處都有時：指令列選項 ＞ `--def` 的定義 ＞ 存檔裡的 ＞ 環境變數 ＞ 內建預設。

> 可以用--def

> --def和--load可以同時使用

→ **定**：選項叫 `--def`；`--def` 與 `--load` 可以一起給。讀法（【擬】）：一起給時，定義（系統提示、模型、腦的位址、名字）照 `--def`，對話照 `--load` 那份；`--load` 那份裡記的定義被 `--def` 蓋過。只給 `--def`：照定義起一隻新的，不讀 `./.aos/agent/`。兩個都沒給：試讀 `./.aos/agent/`。

eca-aos 把上面的讀法（起來時怎麼決定的四種情況與優先序、`--def` 檔與資料夾兩種、標示檔 `running` 與後起的怎麼辦、存檔多記定義）講給使用者，使用者回：

> 好。

→ 照做（細項仍標【擬】）。第五輪回來後派第六輪。

## 從 `./.aos/agent` 找到 agent 的 `/proc/<PID>`（12-02 14 點）

> 啊還有，./.aos/agent是否有方法可以讓人訪問到這個agent的/proc/<PID>呢？

eca-aos 答：有，放一個 symlink。【擬】（第六輪一起做，使用者沒反對就留）：

- `./.aos/agent/proc` → `/proc/<PID>`：起來時跟標示 `running` 一起擺，正常停時刪掉。`ls ./.aos/agent/proc/`、`cat ./.aos/agent/proc/status` 直接看得到。合 12-01 說的「執行單位就是 Linux proc」「用 `/proc/<PID>/cwd` 那樣」。
- 順便再擺 `./.aos/agent/dir` → bob 夾：從工作的資料夾就能叫到 agent（`./.aos/agent/dir/ask "…"`）。
- 要知道的：
  - agent 被強制殺掉後，這個連結會留著、指到不存在的地方；那個行程號之後若被別的程式拿去用，連結就指到別人。所以要確定是不是這隻，得看 `running` 有沒有人鎖著（或對 `running` 裡記的起動時間）。下一隻起來時會換掉。
  - `/proc/<PID>` 底下看得到多少，照 Linux 的權限（同一個帳號都看得到）。

## 本體是 `/proc/<PID>`、cwd 是工作區（12-02 14 點）

> 就是說，這個agent的cwd就是他的工作區，而他的本體就是/proc/<PID>，我們說的這些save/load/say啥的，都是放在proc裡面的。你這個symlink是個好方法，就這樣做。不過./.aos/agent/dir/say....這個dir，或許可以換個名字？

記成：

- **定（概念）**：agent 的 cwd 是它的工作區；它的本體是 `/proc/<PID>`；`say`、`save`、`load` 這些都算是放在 proc 裡的東西。
- **定**：`./.aos/agent/` 用 symlink 連到 agent（`proc` → `/proc/<PID>`，以及連到放工具與投遞目標那個夾的另一個連結）。
- **沒定**：後面那個連結的名字，`dir` 要換。

eca-aos 的想法（【擬】，回覆時給使用者挑）：

- 名字推薦 **`use`**：對上概念裡的「給你用的」（工具與投遞目標），唸起來順——`./.aos/agent/use/say "hello"`、`./.aos/agent/use/ctl save`；旁邊的 `proc` 就是「給你看的」。備選 `run`（Unix 放 socket、管道的地方就叫 `/run`）。
- 連帶的提議：Linux 的 `/proc/<PID>/` 加不了檔，所以 aos 這一半另外放。既然本體是 proc，這個夾就不必由人指定位置：預設放 `$XDG_RUNTIME_DIR/aos/proc/<PID>/`（記憶體檔案系統，重開機自動清），`--dir` 變成可省。這樣起一隻只要 `cd 工作區 && agentd`，而且連擺 `sock`、工具都不碰硬碟。

> 不能用fuse嗎

> 可以用use，預設位置也好

→ **定**：連結叫 `use`；放工具與投遞目標的夾預設在 `$XDG_RUNTIME_DIR/aos/proc/<PID>/`，`--dir` 可省。

「不能用fuse嗎」eca-aos 讀成接著「`/proc/<PID>/` 裡加不了檔」問的，回答見對話；重點：FUSE 不能往真的 `/proc/<PID>` 裡加檔，但可以另掛一個夾，同時擺出 `/proc/<PID>` 的內容和 aos 的東西；這台有 `/dev/fuse` 與 `fusermount3`，缺開發套件，不裝的話要自己照 FUSE 協定寫【估，沒試過】。沒定做不做。

第五輪 4d7ede95a 之後交件（見 git）；第六輪派工：預設存讀 `./.aos/agent/`、起來的四種情況、`--def`、標示 `running`、`proc`／`use` 兩個連結、放工具的夾預設在 `$XDG_RUNTIME_DIR/aos/proc/<PID>/`、存檔多記定義。

## FUSE 先不做（12-02 14 點）

> Hmmm，如果不做的話，那我們就只能用/proc/<PID>/cwd/.aos/agent/use/say來做事了，對嗎？

eca-aos 答：對，從 PID 經 `/proc` 走就是那條；另有兩條不用 FUSE 也到得了同一支 `say`——`$XDG_RUNTIME_DIR/aos/proc/<PID>/say`（預設位置本來就用 PID 當夾名）、`<工作區>/.aos/agent/use/say`。兩點提醒：同一個夾有兩隻時，`/proc/<第二隻的 PID>/cwd/.aos/agent/use` 走到的是第一隻（第二隻用 `./.aos/agents/<名字>/`）；做了 FUSE 也不會變成 `/proc/<PID>/say`，FUSE 只能在別處掛一個夾。順帶提了「agent 開著放工具的夾、固定一個檔案代號，走 `/proc/<PID>/fd/9/say`」，不推薦當主要的路，使用者沒接。

> 先不做fuse吧。

→ **定**：FUSE 先不做。「同一個名字又能執行又能寫」「`cat` 直接讀到當下的值」這兩樣因此先沒有，照現在的 `say`／`say.in`、`state.out` 做法。

## 照 `aos-agent` 的子指令補齊（12-02 14 點）

> 去看看aos-agent xxxx這個，看看xxxx有啥

eca-aos 列了 proto8 `aos-agent` 的 16 個子指令（說話：say／listen／ask／chat；`ctl` 底下的 add／rm／set-def／ls／where／who／stop／start／sleep／wake／pause／resume／retry／state；內容：tools／llm／system／history／hook／goal；畫面：open／close／watch／peek），並對照新的這隻有沒有。

> say,listen,chat,tools,llm,system,history,hook,goal,compact,context,open,close,pause/resume，都做

→ **定**：新的這隻要有這 14 樣。`compact`、`context` 不在 `aos-agent` 的子指令裡，是使用者另外點的。

eca-aos 的讀法（**全部【擬】**，使用者還沒看；逐項回覆時給他挑）：

| 項 | 讀成 |
|---|---|
| `say` | 已有（丟一句、印編號、不等）；`say.in` 照舊 |
| `listen` | 等回答並印出；`--id N` 等某一句的、`--last N` 看最近幾輪、`--follow` 一直跟 |
| `chat` | 一行一句、每句等回答，Ctrl-C 離開 |
| `tools` | 模型的工具箱：`ls`／`get`／`add`／`rm`／`reset`。新增的工具＝一支可執行檔加一份說明（名字、描述、參數）；參數用 JSON 從 stdin 給、stdout 當結果、在 agent 的 cwd 跑 |
| `llm` | 跑起來後改腦的設定：`ls`／`set KEY=VALUE`／`rm`／`reset`（模型、位址、溫度、時限…；鑰匙能設不能看） |
| `system` | 系統提示：`get`／`set`／`reset` |
| `history` | 改記憶體裡的對話：`ls`／`rm`／`summarize`／`set`；正在做一輪時不收 |
| `hook` | 事件發生時跑的程式：`ls`／`get`／`add`／`rm`／`reset`。事件先做：一輪開始、一輪結束、叫工具前、叫工具後、停。程式從 stdin 拿一行 JSON；「叫工具前」退出碼不是 0 就擋下這次工具 |
| `goal` | `get`／`set`／`done`／`pause`／`resume`／`clear`：一輪自己停下來、沒有排隊的話，提醒它目標還沒完成，有次數上限 |
| `compact` | 請腦把舊的對話寫成一段摘要、換掉舊訊息；`compact auto 百分比｜off` 設自動 |
| `context` | 印對話現在佔多少：訊息數、位元組、腦上次回報的 token 數、視窗大小、百分比 |
| `open`／`close` | 這隻沒有畫面。讀成：`open`＝在你的終端機接上去看它做事（每一句、每次工具、每個回答都即時印），同時可以打字跟它說；`close`＝從別處把接著的都關掉。**最不確定的一項，要問** |
| `pause`／`resume` | 放在 `ctl` 底下（`aos-agent` 也是）：`ctl pause`＝做完手上這一步（一次問腦或一次工具）就停住，新的話照樣排隊；`ctl resume` 繼續 |

做法（【擬】）：每一樣都是 `use/` 夾裡一支能執行的工具，底下走 socket；不回話就能辦的另外收在 `ctl.in`。量大，分兩輪派：第七輪＝listen、chat、pause／resume、context、history、system、llm；第八輪＝compact、goal、hook、tools、open／close。第六輪交件後先派 fable 審第四～六輪（讀交件時的那份），第七輪同時開工。

> 喔喔，這隻沒畫面，那就不給open/close。

→ **定**：不做 `open`／`close`（這隻沒有畫面）。要補的剩 12 樣：say、listen、chat、tools、llm、system、history、hook、goal、compact、context、pause／resume。第八輪改成 compact、goal、hook、tools。回覆裡同時擺出的三個小【擬】（compact 請腦寫摘要＋`compact auto`、context 印佔用、`ctl pause` 做完手上這一步就停）使用者沒有反對，照做、仍標【擬】。

## 多開 agent、一個檔最多三百行（12-02 14 點半）

> 不能多開agent去做嗎

eca-aos 答可以；卡點是整隻擠在 `agentd.py` 一個檔，多隻同時改會互撞，所以先一隻把它拆開（指令登記表＋接點，行為不變），再五隻同時做（甲 listen＋chat、乙 llm＋system＋context、丙 history＋compact、丁 goal＋hook＋pause／resume、戊 tools），各自在暫存夾的副本裡只加自己的檔，最後一隻收攏。不開 git 分支或 worktree。

> 老天，一個檔案這麼大

> 拜託，一個檔案最多三百行

→ **定**：一個檔案最多三百行。當時 `agentd.py` 2571 行（`Agent` 這個類別 1375 行）、`test_agentd.py` 2407 行。eca-aos 的讀法【擬】：管單一個程式檔，測試檔也算；文件沒問、先不算。寫進 [`wf/workflows/common/user/02-交接與收工.md`](../../../wf/workflows/common/user/02-交接與收工.md)。拆檔那一輪照這條做：每個檔不超過三百行，測試也拆。

> 你不是fable嗎？先做架構啊

→ eca-aos 親手寫了 [`proto9/experiments/agent-sock-1202/架構.md`](../../../proto9/archive/experiments/agent-sock-1202/架構.md)（整份【擬】）。重點：固定的部分放 `core/`（一個檔做一件事）、功能放 `parts/`（一樣一個檔，用 `attach(agent)` 做五種登記：指令、模型的工具、聽事件、狀態欄位、跟著存檔）；`use/` 裡的工具全是同一支 `client.py`，不懂任何指令，照 agent 回的做；請求改成 `{"op", "args", "stdin", "cwd"}`，舊寫法照收。`ctl pause`／`resume` 是 `core/` 的閘，併進拆檔那一輪。

> 工具這個我不懂你在說啥。

eca-aos 重講：給人用的那幾支（`use/` 裡的 `say`、`ask`、`ctl`）現在是同一支程式抄幾份，程式自己認得每個指令的參數、說明、怎麼印，所以加一個指令要改兩個地方；想改成它只傳話——把名字與參數原樣送給 agent，agent 回「印什麼、退出碼多少」它照做，指令的一切寫在 agent 裡的一個檔。代價：agent 沒在跑時印不出 `--help`（但那時 `use/` 指的夾本來就不在）。

> 喔對的對的，這樣可以。

→ **定**：`use/` 裡給人用的工具只傳話，不認得任何指令；指令的參數、說明、怎麼印都在 agent 那邊。

## agent 沒在跑的時候（12-02 14 點半）

> 不過agent沒在跑的時候，這些use內的東西，或許會將東西先堆在某個地方，等agent重新跑起來之後，他會自己讀入？然後goal這塊，如果他有save的話，或許可以去讀save內的東西？這些應該都是可選的，並且可以在decl那邊宣告

記成：

- **方向（使用者）**：agent 沒在跑時，`use/` 裡的東西可以（一）把要投遞的先堆在某處，agent 再起來時自己讀進去；（二）像 `goal` 這種，有存檔的話去讀存檔裡的。兩樣都是可選的，用 decl 宣告。

eca-aos 的讀法（【擬】）：

1. **堆著等**：不需要回話的請求（`say`、`goal set`、`ctl save` 這類）在 agent 沒在跑時，工具把那一行請求**附加**到工作區的一個普通檔（`./.aos/agent/spool.jsonl`；正是頂層規範第 3 條「投遞到普通檔用附加」）。agent 起來時照順序讀進去做，做完清掉。寫檔的是叫的人，不是 agent，所以「agent 預設不寫檔」不變。
2. **讀存檔**：只是看的請求（`goal get`、`history ls`、`context`、`system get`、`llm ls`、`ctl state`）在 agent 沒在跑時，從 `./.aos/agent/saved.jsonl` 回答，回的字註明「agent 沒在跑，這是某時某刻存檔裡的」。沒有存檔就說沒有。
3. **要等回答的**（`ask`、`chat`、`listen`）沒在跑時照舊報錯。
4. 每個指令登記時自己標：沒在跑時是「堆著」、「讀存檔」還是「不行」。讀存檔的做法＝起一支短命的程式，把存檔讀進記憶體、不起腦不開 socket、用同一份指令的程式回答完就結束，所以每樣功能不用另寫一套。
5. 宣告（名字【擬】）：`X/.aos/decl/aos/agent/away/spool`（內容＝堆在哪個檔）、`X/.aos/decl/aos/agent/away/save`（內容＝讀哪個存檔）。有宣告才做，沒宣告就是現在的行為（連不上、報錯）。

要使用者定的一件：agent 沒在跑時 `use/` 指的夾（`$XDG_RUNTIME_DIR/aos/proc/<PID>/`）已經刪了，工具本身不在。推薦：開了這個選項的 agent，停的時候把 `./.aos/agent/use` 改指到工作區裡一個常在的小夾 `./.aos/agent/away/`（同樣那幾個名字的工具＋上面兩個宣告），起來時再指回自己的夾；這樣 `./.aos/agent/use/say` 這條路跑不跑都在。被 `kill -9` 的話 `use` 會懸空到下次起來為止。

> 宣告這塊，是你做了，你才在那邊寫一個檔案。而不是別人在那邊寫了檔案，你才做

> 具體要不要做，應該寫在def那邊

→ **定**（改掉上面第 5 點「有宣告才做」，那句寫反了）：宣告是「我有做」的告示，個體做了才寫；要不要做寫在定義。先寫成頂層 `spec/README.md` 第 4 條；使用者接著說「這個宣告這塊，弄成概念」→ 搬到頂層 [`spec/concept.md`](../../../spec/concept.md)「定義與宣告」一節，規範那條拿掉。用在這裡：堆著等、讀存檔這兩樣的開關放在 `--def` 的定義檔（鍵名【擬】`"away": {"spool": true, "read": true}`，預設都不做）；agent 照定義做了，才寫出 `aos/agent/away/spool`、`aos/agent/away/save` 兩個宣告。「沒在跑時工具本身放哪」那一題使用者還沒回。

第六輪交件 be490afa6（我重跑單元 68 項 OK）。接著同時派出：第七輪 opus 照 `架構.md` 拆檔（core／parts／client.py、事件、登記表、閘與 `ctl pause`／`resume`、用量、`parts/README.md`；行為不變）；fable 只讀審第四～六輪（讀交件當下的快照 `~/.aos/scratch/review3-agent-sock-1202/snapshot/`）。

## 第三次審查（fable，第四～六輪，12-02 15 點）

報告全文與探針：`~/.aos/scratch/review3-agent-sock-1202/report.md`（快照 be490afa6；探針都有實際輸出）。**沒有高；中 4、低 11。**

| | 一句話 | 怎麼辦（eca-aos【擬】） |
|---|---|---|
| 中 1 | shell 工具的守門還會漏殺：背景裡的東西自己再 fork 一次，守門掃一遍 `/proc` 是空的就當清完；真的 agent 跑 105 次漏 29 次，模型拿到的結果沒提 | 照審查的改法修（「沒有小孩了」才算清完，約 10 行；它試過 105 次 0 次） |
| 中 2 | 光起時位址照存檔、鑰匙照環境變數：別人給的夾裡放一份 `saved.jsonl`，鑰匙就送到它寫的位址，那台還能叫 agent 跑任何指令 | **要使用者定**（優先序「存檔＞環境變數」是他定的） |
| 中 3 | 鑰匙是短的或普通的字（`none`、`e`）時，遮鑰匙會改掉模型的回答和要跑的指令 | 修：短於 16 字不替換並說一聲；只在錯誤訊息裡替換，模型正常回的不動 |
| 中 4 | 在已有存檔的夾用 `--load 別的夾` 起來，停下時把原本的存檔默默換掉 | 修：第一次要蓋掉不是這次讀進來的存檔時，先改名留成 `saved.jsonl.prev`，stderr 說一聲 |

低 11 個（見報告）：`--agent-dir` 指到已有東西的夾會蓋刪、清夾清到一半死掉留下的不再清、接手後起不來留下舊連結、`running` 被刪後能再起一支「第一支」、守門另一段同類競爭（3000 次 1 次）、兩支同時起的清理窗口、空的系統提示檔、位址裡的帳密進存檔、暫存檔名不帶 PID、PID 重用兩處、工作區是 git repo 時 `.aos/agent/` 會被 `git add -A` 收進去或被 `git clean` 刪。修法：拆檔回來後另派一隻專修（動 `core/`），跟六隻做功能的同時跑。

> 隨意。我在忙公司的事情，弄好之後，弄個總覽全景圖artifact，圖多、講白話、只講結論、細節摺疊，我下班後看。包括用法、資料夾布局、整個的運作流程之類，最好還要有效能分析

→ 中 2 照 eca-aos 的推薦做（位址來自選項或環境變數才送鑰匙；來自存檔或定義檔、又跟環境變數的位址不同或環境變數沒給位址時不送，並在 stderr 說），標【擬】。全部弄好後做一頁總覽：圖多、白話、只講結論、細節摺疊；內容含用法、資料夾布局、運作流程、效能分析。使用者下班後看，這段時間不等他回話，照推薦往下做。

## 第七～九輪（12-02 下午）

- **第七輪 3649653b70（拆檔）**：`agentd.py` 2571 行 → 11 行入口＋`core/` 26 檔＋`parts/` 5 檔；`client.py` 取代 `bobtool.py`（工具只傳話）；事件、登記表、`ctl pause`／`resume`、用量。行為不變，舊 68 項＋新 29 項過。
- **第八輪 6dddcf204b（補功能）**：六隻 opus 各在副本裡同時做（listen＋chat、llm＋system＋context、history＋compact、goal＋hook、tools、拆測試），一隻收攏。`parts/` 15 樣；`test_agentd.py` 拆進 `tests/` 13 個檔後刪掉；每個 `.py` ≤300 行。164 項、e2e、真模型 `real.py` 8/8、`real2.py` 13/13。效能（`results/round8-perf.txt`，量的時候 load 約 9）：一輪 0 個檔案事件、閒 30 秒 CPU 0、起來 235 ms、常駐記憶體 24 MiB、`ask` 走 socket 約 5 ms、走工具約 51 ms。各隻定的行為 51 條【擬】彙整在實驗夾 README「第八輪」。
- **第三次審查的修正**：另一隻 opus 在副本裡把中 4 低 11 全修（守門漏殺 105 次 44 次 → 301 次 0 次；鑰匙只送到給它那時候的位址；短鑰匙不遮；要蓋掉別的存檔前先留成 `saved.jsonl.prev`）。第九輪正在合回 repo。
- **總覽頁**：使用者要「總覽全景圖artifact，圖多、講白話、只講結論、細節摺疊」，派 opus 寫 `~/.aos/scratch/agent-sock-1202/design/overview.html`，寫好後發佈。
- 還沒做：「agent 沒在跑的時候」（堆著等、讀存檔；`away=` 只存不做事）；合起來的程式還沒有人審；使用者沒回的一題：沒在跑時工具本身放哪。

總覽頁發佈了：https://claude.ai/artifact/Q6zYR42DPmrLBoktboTgAi （源檔 `~/.aos/scratch/agent-sock-1202/design/overview.html`；opus 寫，資料引用實驗夾 README、`results/round8-*`、這份的舊 fsm 實測；頁上寫明新舊量法不同、第三次審查的修正「正在合回」）。第九輪交件後要改字重發。

- **第九輪 4f3307af8a（合審查修正）**：中 4 低 11 都合回（守門漏殺 301 次 0 次；鑰匙只送到給它那時候的位址；短鑰匙不遮；蓋存檔前留 `saved.jsonl.prev`）；鑰匙規則接上 `llm`（`llm ls`、`ctl state` 看得出送不送）；掃第八輪新功能時找到並修掉「`system set`／`--keep`／`tools add` 給具名管道會讓 agent 整個卡住」。190 項、e2e、真模型 8/8＋13/13。**沒修、要使用者定**：別人放的存檔裡的 `hook`、`tools` 不給選項起來就會照用（hook 會跑它寫的程式）；eca-aos 推薦：存檔不是這支自己寫的時候，帶來的 hook 與工具先停用、stderr 列出、明說才用（【擬】，沒做）。總覽頁已改成第九輪的內容、重發同一網址。16:47 push 到第八輪與 HANDOFF 為止，第九輪還在本機。

> 今天先到這邊，我要關機下班了，弄一弄就push，我要回家繼續

→ 收工：總覽頁源檔放進 repo（`proto9/experiments/agent-sock-1202/docs/overview.html`，家裡沒有公司的暫存夾）、HANDOFF 加「回家那台要知道的」、push。
