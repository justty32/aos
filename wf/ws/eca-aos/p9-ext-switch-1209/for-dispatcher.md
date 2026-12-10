線 p9-ext-switch-1209 的回報：一隻 agent 帶哪些擴充改由原始碼夾的 meta 寫（使用者 12-09 第 299、300 段），原型做了開關，安裝、指南、文件跟上。

# p9-ext-switch-1209：擴充的開關

← [eca-aos](../README.md)


## 現況（12-10 早上，接手的隊長）

- **第三筆**：commit f9c43f258。
- **第四筆**（X/meta.json、eca 才寫、四個鍵、子領域登記在一處）：commit 1e6c88634。
- **第五筆**（清單是登記的結果、每一級自己的 .aosm、不做舊相容）：跟這段同一個 commit 交。三套在乾淨複本全綠（見最後「第五筆」的「測試」）。
- 這條線交辦的兩筆都交了；手上沒有沒放掉的 claim。頂層的讀法照做的那幾條，等使用者看（「第五筆」的「替使用者定的事」1～3）。

## 結論

- `S/.aosm` 只指路（`"agent": "agent/meta.json"`、`"eca": "eca/meta.json"`），清單寫在 meta 的 `"ext"`；沒寫就不帶。
- **as-kernel、goal、compact、tools-call、llm-self、eca-a2a 六個都有開關**。aos-mcp 只認得名字，沒有開關（理由見下）。
- 現成的原始碼夾照以前的行為全列：`defs/alice`、`defs/eca`（安裝後的 `src/alice`、`src/eca`）。安裝做的 `src/eca-claude`、`src/eca-claude-sub` 照第 300 段**不列 as-kernel**，其他五個照列，eca-a2a 也列。
- 三套測試（乾淨複本、PATH 已拿掉真的 CLI）：見最後「測試」。
- 規範夾 `proto9/spec/` 一個字沒動，`~/aos9` 沒碰。

## 1. 盤點：改之前每個擴充怎麼帶進來

| 擴充 | 改之前 | 開關切在哪 | 拆得乾淨嗎 |
|---|---|---|---|
| as-kernel | `agent.run` 每次都建 `kernlib.Kernel`，接著開 sock、叫醒、停時收掉；`agentcalls` 收 `kernel …`；工具的 `AOS_KERNEL` 一律是自己 | `agentext.kernel_open`／`kernel_serve`／`kernel_wake`／`kernel_down`、`kernel_env` | 乾淨 |
| goal | `agentcalls` 的 `agent goal …`（`agentgoal.py`） | `h_agent` 入口擋 | 乾淨（擋的是呼叫；存著的 goal 照樣存） |
| compact | `agentcalls` 的 `agent compact …`（`agentcompact.py`） | 同上 | 乾淨 |
| tools-call | `agenttools` 的 `agent tools call …` | 同一處擋 | 乾淨 |
| llm-self | `agenttools.llm_env` 一律給 `AOS_AGENT_SELF` | `llm_env` 看清單 | 開關乾淨，但有連帶影響：`eca-llm` 靠這個找到那隻 agent（下面「留著的坑」第 1 條） |
| aos-mcp | 一支外面的程式（`aos-mcp X`），誰都能對任何 agent 跑；`eca-llm` 每輪自己加 `--mcp-config` 接它 | **沒做** | 不算拆不乾淨，是沒有一個「agent 這邊」的開關點：要嘛擋 `eca-llm` 不接它（要再加一個旗標），要嘛讓 `aos-mcp` 自己去讀那隻的原始碼夾。哪個算「不帶」得使用者定，這次只認得名字 |
| eca-a2a | `eca-llm` 自己的旗標（預設開、`--no-a2a` 關）；開畫面時 `agenteca` 照 `ecalib.a2a_of` 寫 `--settings` | agent 叫 `eca-llm` 時，清單沒列就在 CLI 名字後面插原型自己的旗標 `--a2a-unlisted`（`agentext.llm_argv`）；`agenteca.eca_a2a` 經 `ext_a2a` 也當關 | 乾淨 |

## 2. 做好的行為（白話，規範線照寫）

- **meta 的寫法**：`S/.aosm` 的 `"agent"`、`"eca"` 是路徑，相對的從 S 算，絕對的也收。meta 是 JSON 物件，`"ext"` 是一串名字。`"lookup"` 照舊，跟這兩個鍵寫在同一份。
- **沒寫就不帶**：沒有 `.aosm`、`.aosm` 不是 JSON、沒有那個鍵、指到的檔不在、沒有 `"ext"`：一個也不帶，只有主線行為，不警告。
- **寫壞了**：鍵的值不是字串、meta 不是 JSON 或不是物件、`"ext"` 不是一串字串：當作沒帶，`agent status` 一行 warning，起來時也寫進 log。
- **認不得的名字**：照樣起，其他認得的照帶；`agent status` 多一行 `warning: agent extension "<名>" in the source's ext list is not known here (known: …); left out`，`X/log` 裡也有。重複的名字算一個。
- **沒帶的呼叫**：`X kernel …`、`agent goal …`、`agent compact …`、`agent tools call …` 回 2，一行 `error: … does not carry the extension <名> (…); nothing done`。`X/kernel …`、`X/kernel/<子指令>` 因為沒有 `X/kernel/` 夾，`aoscall` 回 127。
- **沒帶 as-kernel**：不建 `X/kernel/`；它的工具拿到的 `AOS_KERNEL` 是起它時拿到的那個（管它的 kernel），沒有就不給；停的時候沒有「停它起的 proc」，起來時也沒有「叫醒它起的 proc」（agent 第21、53條照原樣）。有列的照 `ext/as-kernel.md`，行為跟以前一樣。
- **沒帶 llm-self**：叫 llm 時 env 不給 `AOS_AGENT_SELF`。
- **沒列 eca-a2a 的 eca**：畫面開著時照 eca 第6條擋，原因寫 `eca-a2a is off: the source does not list eca-a2a (…)`；開畫面時不寫 a2a 的設定。`agent llm` 印出來的還是設的那行，旗標只在真的叫的時候插。
- **安裝的 eca-claude 不是 kernel**：`doc/agent.md`（`install/agent.md`）改成先算出管它的 kernel `K=${AOS_AGENT_SELF%/kernel/procs/*}`，再請那個 kernel 起下屬，下屬跟它平放在 `main` 底下。改成算路徑是因為畫面裡的 Claude Code 拿不到 `AOS_KERNEL`：`AOS_KERNEL` 只給工具，CLI 是 llm 那條路起的。

## 3. meta 什麼時候讀、改了怎麼生效

- **只在第一次起來時讀**：第一次 `kernel exec`，或 `save.json` 讀不回來時。兩份清單存進 `X/agent/save.json`（鍵 `exts`、`eca_exts`），跟 llm、system 一樣。
- **之後都用存著的**：`kernel kill`／`start`、`sleep`／`wake`、kernel 停了再起，都不重讀 meta（測試 30.10）。舊的 `save.json` 沒有這兩個鍵，就用原始碼夾現在的清單，所以升級後第一次起來會讀到新 meta。
- **改了 meta 要生效**：`kernel rm --kill <id>` 再 `kernel exec`。rm 會刪掉整個 proc 夾，對話、信、timer、goal 都不帶過去。
- **一次性的 `S agent ask`**：每次都讀。

### 第 300 段問的：讓一隻跑著、沒列 as-kernel 的 agent 變成 kernel

**現在要走這幾步：**
1. 改 meta，把 as-kernel 加進 `"ext"`。
2. 重起，有兩條路：
   - **乾淨的做法**：`kernel rm --kill <id>` 再 `kernel exec`。這樣會丟東西：`X` 整夾刪掉，對話、信箱、timer、goal、eca 的對話 id（`X/eca/session.json`）全沒了，是一隻新的。eca 的畫面在停的那一刻跟著關（第 294 段）。
   - **不丟東西的做法**（**沒測過**）：`kernel kill <id>` → 手改 `X/agent/save.json` 的 `"exts"`，加上 `"as-kernel"` → `kernel start <id>`。對話、信、timer 都留著。eca 的畫面在 kill 時關掉，再起不會自己開；`session.json` 還在，下一輪接回同一個 Claude Code 對話。這條是繞過「只在第一次讀」的手動改法，不建議當正式做法。

**要做成「不用重起、當場帶上」，大概要改這幾處：**
- 加一個呼叫，例如 `X agent ext add as-kernel`，寫在 `agentcalls.py`。名字跟要不要做，等使用者定。
- 在 `agentext.py` 補一個方法，依序做：把名字加進 `self.exts`、`kernel_open()`、`kernel_serve()`、`save()`。kernel 那一塊本來就寫成「要時才建、只建一次」（`kernel_open` 在 `self.kernel` 是 None 時才建），跑著的時候叫也行。
- 帶上之後，工具的 `AOS_KERNEL` 從下一次叫工具起變成自己，停與再起照 as-kernel 第2條多那一步。現有的程式都看 `self.kernel` 在不在，不用另外改。
- 已經在跑、之前請上層 kernel 起的下屬不會搬家，照舊掛在上層。
- eca 畫面裡的 Claude Code 照 `doc/agent.md` 算的是上層 kernel，要改成看自己是不是 kernel（例如先試 `aoscall $AOS_AGENT_SELF kernel ls`）。

## 4. 替使用者定的事（逐條）

1. 頂層的讀法：`.aosm` 的 `"agent"`、`"eca"` 指 meta、`"ext"` 列名字；沒寫就不帶；認不得的名字警告、照樣起；`"lookup"` 不動。
2. meta 路徑也收絕對的。
3. 沒有 `.aosm`、不是 JSON、沒有那個鍵、檔不在、沒有 `"ext"`：都不警告。寫壞了（值不是字串、meta 不是 JSON 或不是物件、`"ext"` 不是一串字串）：一行警告、當作沒帶。
4. 重複的名字算一個。eca-a2a 寫進 agent 的清單算認不得（各領域只認自己的）。
5. 沒帶的呼叫回 2，訊息 `does not carry the extension <名>`，什麼都不做。
6. 讀的時機照 llm、system：只在第一次起來時讀，存進 `save.json`，`kernel start`／`wake` 不重讀。
7. 沒帶 as-kernel 時，工具的 `AOS_KERNEL` 給「起它時拿到的那個」；沒有就不給。
8. eca-a2a 的關法：agent 在 `eca-llm` 的 argv 插 `--a2a-unlisted`（原型自己的旗標名）。
9. aos-mcp 不做開關。
10. `defs/alice` 也寫 eca 的 meta（列 eca-a2a），因為以前它的 llm 換成 `eca-llm` 時 a2a 是開的。`defs/kernel` 不是 agent，不寫。
11. `doc/agent.md` 用 `${AOS_AGENT_SELF%/kernel/procs/*}` 算出管它的 kernel，不新加 env。
12. 測試夾：`run.sh` 各節自己做的原始碼夾大多沒寫 meta，現在都不帶擴充；只有 14.5 受影響（看工具的 `AOS_KERNEL`），改成看管它的 kernel。

## 5. 改了哪些檔

- 原型 `proto9/experiments/agent-1207/`：
  - 新檔 `agentext.py`（127 行）、`tests/30-ext.sh`（94 行）。
  - 改的檔：`agent.py`（300 行，沒有變長）、`agentsrc.py`、`agentcalls.py`、`agenttools.py`、`agentround.py`、`agentcompact.py`、`agenteca.py`（300 行，沒有變長）、`ecalib.py`、`eca-llm`（只改檔頭）、`run.sh`、`tests/14-round9.sh`（14.5）。
  - 原始碼夾：`defs/alice/.aosm`、`defs/eca/.aosm`，新的 `defs/{alice,eca}/agent/meta.json`、`defs/{alice,eca}/eca/meta.json`。
  - 文件：`README.md`、`docs/自己定的.md`（新的一節「帶哪些擴充」）。
- 安裝 `proto9/install/`：`install`（eca-claude 兩份的 `.aosm` 與 meta）、`test.sh`（2.26 放寬、新的 2.26b；6.10 下屬改請 main 起、新的 6.10a；6.19 少看一份名冊）、`agent.md`、`README.md`、`guide/aos9-使用指南.html`。
- 使用指南改了這些地方：
  - 第 10 節：新的一段「帶哪些擴充（agent/meta.json）：沒寫就不帶」；「kernel start 不重讀」那句補上「帶哪些擴充也是」。
  - 第 1、2、5、7、9、11 節：「eca 在自己底下起下屬」那些地方照實改成「請 main 起、跟它平放」。
  - Windows 桌面那份（`/mnt/c/Users/WG-Guanyu/Desktop/aos9-使用指南.html`）已經換成新的，`cmp` 相同。
  - 注意：指南現在寫的是**這一版**的行為。`~/aos9` 裡跑著的還是舊版，eca 還是 kernel，要等下次裝新版才對得上。
- 工具包 `proto9/tool/test.sh`：它自己做的 alice、bob 兩夾加 `.aosm`＋meta 列 tools-call（它從外面叫工具；沒加的話 4.7 起 22 項回 2）。
- 三百行：新增或改到的程式檔都 ≤300 行（`agent.py`、`agenteca.py` 剛好 300）。`install/test.sh` 288 行。

## 6. 沒做的、留著的坑

1. **llm-self 跟 eca 綁在一起**：沒列 llm-self 的 eca，`eca-llm` 拿不到 `AOS_AGENT_SELF`，就當成一次性的（自己的對話、不留、沒有工具、看不到畫面）。現成的 eca 都列了 llm-self，所以沒事；規範的 eca 有沒有「需要 llm-self」這句要規範線看。
2. **aos-mcp 沒有開關**，見盤點表。
3. **跑著時改清單沒有呼叫**，見第 3 節。
4. **eca-a2a 沒列時「開畫面不寫 a2a 設定」與 `peek status` 的 a2a 行**：只照程式路徑推（`eca_a2a` → `ext_a2a`），沒有專門的測試。測試 30.11 只驗到 `eca-llm` 收旗標與 agent 插旗標這兩段。真的 Claude Code 沒跑（`eca.sh` 照規定不跑）。
5. **goal 存著、清單又拿掉時**：存著的 goal 照樣存在，但 `agent goal` 叫不到。goal 自己掛的 hook 照樣會叫 `agent goal remind`，然後失敗。要等「拿掉 goal」真的發生（rm＋exec 是新的一隻，不會碰到）才算數，現在碰不到。
6. 沒有要刪的檔。

## 測試（乾淨複本：`git archive HEAD` 再蓋上這次改的檔，PATH 已拿掉真的 CLI）

| 套 | 基準（HEAD 66cdbd749） | 這次 |
|---|---|---|
| `experiments/agent-1207/run.sh` | 1689／0 | **1734／0**：新的第 30 節 45 項；14.5 改了一項的期望 |
| `install/test.sh` | 113／0 | **115／0**：新的 2.26b、6.10a |
| `tool/test.sh` | 113／0 | **113／0** |

- 中間有一次 run.sh 紅了 30.5「log 有 kernel 那行」。原因是測試讀 log 時那一行還沒寫進去（單獨起一隻看，那行是有的）。已改成輪詢等，再跑一次全綠。
- 另一次跟 tool/test.sh 同時跑，25.7、13.2 紅了。這兩項以前就記過偶發紅；分開跑之後全綠。
- 最後一輪：run.sh 用的複本含最後版的 `tests/30-ext.sh`。install/test.sh、tool/test.sh 用的複本只差在 `tests/30-ext.sh` 那一處輪詢，這兩套用不到那個檔。

## 第二筆：ext 每一級都有、跑著時當場帶上（使用者第 309～314 段）

### 結論

- **ext 每一級都有一份，管它底下那一級帶了什麼**：
  - `X ext`：X 身上有哪些平級的領域（agent、eca、kernel）。
  - `X agent ext`：agent 自己的擴充（goal、compact、tools-call、llm-self、aos-mcp）。
  - `X eca ext`：eca 的擴充（eca-a2a）。
  - 子指令都是 `ls`、`add <名字>`。
- **「成為 kernel」就是 `X ext add kernel`**：當場生效、不重起，eca 的畫面不關、對話不丟。原本 agent 清單裡的 as-kernel 搬到 X 這一級，改名 kernel。
- **程式**：新的 `extdom.py`（不依賴 agent），一份清單（`ExtList`）是一個單位。agent 把三份清單接上去，各級的入口只是分派裡的一行。單純的 kernel 也接上了：`K ext ls` 印 `kernel`。
- 三套測試結果見最後一節。

### 實際行為（白話，給規範線照寫）

- **原始碼夾怎麼寫**：
  - X 這一級的清單：`.aosm` 寫 `"meta": "meta.json"`，那份裡 `{"ext": ["kernel"]}`。〔頂層的讀法：鍵名 `meta` 是頂層取的，接基礎通用規範・呼叫第8條「meta的位置由X/.aosm指出」〕
  - agent 的照舊：`"agent": "agent/meta.json"`。eca 的照舊：`"eca": "eca/meta.json"`。
  - 最上層的清單只寫額外多帶的平級領域：原始碼夾本身就是 agent，不用寫 agent。〔頂層的讀法〕
  - 沒寫就不帶。
- **`ls`**：
  - 一行一個名字；那一級認不得的，後面加 TAB `not-known`。
  - `X ext ls` 先列本來就有的：agent，llm 是 `eca-llm` 的再列 eca。接著列清單裡的（kernel）。
- **`add`**（四種結果）：
  - 已經有的：回 0，印 `it carries <名> already`。
  - 這一級認得、能當場帶上的：回 0，印 `carries <名> now`。存進 `save.json`（鍵 `doms`、`exts`、`eca_exts`），停了再起還在，**原始碼夾不改**。
  - 認得但不能當場帶上的（X 那一級的 agent、eca）：回 1，印 `cannot be taken on while running`。
  - 認不得的、agent 正在停的：回 1，什麼都不做。
  - X 那一級能當場帶上的只有 kernel。
- **切法**：
  - `X ext …`、`X/ext …`（新開 `X/ext/.sock`，所以 X 的頂層多一個 `ext/` 夾）。
  - `X agent ext …`、`X/agent ext …`。
  - `X eca ext …`：只有 eca 收，不是 eca 的回 2 `no eca`。`X/eca ext …` 這種切法沒做，因為 `X/eca/` 底下沒有 sock。
- **`X ext add kernel` 當場做的事**：
  - 同一個行程裡建 `X/kernel/procs/`、開 `X/kernel/` 的 sock，log 寫一行 `ext add: kernel`。
  - 之後叫的工具拿到的 `AOS_KERNEL` 是它自己；`X kernel …` 三種切法都通；停與再起多了「它起的 proc」那一步。
  - **拿到舊值的**：開著的畫面裡的 Claude Code 本來就沒有 `AOS_KERNEL`，`doc/agent.md` 改成問 `ext ls`；已經起了、還沒結束的工具行程是舊的；之前請上層起的下屬照舊掛在上層，不會搬過來。
- **agent 那一級當場帶上**：goal、compact、tools-call 的呼叫每次都查清單，加了之後下一個呼叫就算。llm-self 從下一次叫 llm 起給 env。
- **eca-a2a 當場帶上**：
  - 下一次叫 `eca-llm` 起，不再插 `--a2a-unlisted`。
  - `peek status` 的 a2a 那行馬上變 on。
  - 已經開著的畫面當初沒寫 a2a 的設定（hook 與收件口），要關掉重開才投得進去。
- **eca-a2a 經這套接得上，判斷是好做**：它只是 eca 那一級的一份清單，`agenteca` 與 agent 叫 llm 時本來就是每次查。
- **單純的 kernel**：`K ext ls` 印 `kernel`，`K/ext ls` 也通。`add kernel` 回 0（已帶），`add agent` 等回 1。
- **安裝帶的 `doc/agent.md`**：
  - 先用 `ext ls | grep -qx kernel` 看自己是不是 kernel：是就在自己底下起下屬，不是就請管它的 kernel 起。
  - 寫了一句「使用者叫你成為 kernel 時，跑 `aoscall "$AOS_AGENT_SELF" ext add kernel`」。
- **現成的原始碼夾**：
  - `defs/alice`、`defs/eca`：最上層 `meta.json` 列 kernel；agent 清單照舊全列，但不再有 as-kernel。
  - `eca-claude`、`eca-claude-sub`：沒有 `"meta"`，所以不是 kernel。
  - `defs/human`（另一條線新加的）不用改：它的 agent 清單 `["llm-self"]` 本來就有效，沒寫 `"meta"`，所以不是 kernel。
- **`rm` 沒做**（第 311 段）。要做的話難在哪：
  - **kernel**：底下還有它起的 proc，要先決定這些怎麼辦（一起停、搬給上層、還是拒絕）；sock 收掉之後，正在叫的要斷。
  - **goal**：存著的 goal 與它自己掛的 hook、工具要一起拿掉，否則 hook 會叫到不存在的呼叫。
  - **compact**：正在壓的那一次要先等它做完，或放棄。
  - **tools-call**：外面正在叫的那幾支工具要收掉。
  - **llm-self**：只是下次不給 env，簡單。
  - **eca-a2a**：已經開著的畫面裡的設定還在，要關掉重開。

### 順手修的

- `run.sh` 的 25.7 原本就記過偶發紅，這一筆的改動下連紅三次。原因：kernel 停的那一刻，剛起來的 agent 已經在回呼叫（例如 `eca open`），但 SIGTERM 的處理還沒掛上，於是被預設行為直接殺掉，畫面沒跟著關。現在 `agent.run` 改成先掛 SIGTERM／SIGINT 的處理、再開 sock。

### 替使用者定的事（這一筆）

1. `ls` 的輸出：一行一個名字，認不得的加 TAB `not-known`；X 那一級先列本來就有的領域，再列清單。
2. `add` 的返回碼與字：已經有的回 0（`it carries … already`）、帶上回 0（`carries … now`）、不能當場的回 1（`cannot be taken on while running`）、認不得的回 1；都是英文一行。
3. 存檔的鍵名：`doms`、`exts`、`eca_exts`。
4. X 那一級的清單裡寫了 agent、eca：不警告，也沒有作用。
5. agent 那一級的清單裡寫 as-kernel：算認不得，照現有的警告。
6. `X eca ext` 只有 eca 收；`X/eca ext` 這種切法沒做。
7. 新開 `X/ext/.sock` 和 `K/ext/.sock`，所以 agent 與 kernel 的頂層都多一個 `ext/` 夾；測試 14.8 跟著改。
8. 沒帶 kernel 時叫 `X kernel …`，訊息改成 `this agent is no kernel ("X ext ls" has no kernel; "X ext add kernel" makes it one)`。

### 改了哪些檔（這一筆）

- 新檔：`experiments/agent-1207/extdom.py`、`tests/31-ext-domain.sh`、`defs/alice/meta.json`、`defs/eca/meta.json`。
- 改的檔：
  - 原型：`agent.py`（300 行，沒有變長）、`agentext.py`、`agentcalls.py`、`agentsrc.py`、`kernel`、`defs/{alice,eca}/.aosm`、`defs/{alice,eca}/agent/meta.json`、`run.sh`、`tests/14-round9.sh`（14.8）、`tests/30-ext.sh`、`README.md`、`docs/自己定的.md`。
  - 安裝：`install/install`（只改註解）、`install/test.sh`（只改 2.26b 那一行，293 行）、`install/agent.md`、`install/README.md`、`install/guide/aos9-使用指南.html`（第 1、10 節與 eca-claude 下的那幾行）。
- 使用指南：桌面那份換新，兩份 `cmp` 相同。
- 每檔 ≤300 行。

### 測試（第二筆；從 HEAD d43e37cae 解的乾淨複本套上 patch，三套分開依序跑，PATH 已拿掉真的 CLI）

| 套 | 基準 | 這次 |
|---|---|---|
| `run.sh` | 1734／0 | **1776／0**：第 31 節新的 39 項；第 30 節改了幾項 |
| `install/test.sh` | 136／0 | **136／0** |
| `tool/test.sh` | 113／0 | **113／0** |

- patch 在 `~/.aos/scratch/p9ex2/ext-levels.patch`，是套上新 HEAD 之前的那一版。套上去時 README 兩處有衝突，手動解了。之後又改了 `agent.py` 的訊號順序與使用指南，都在 `~/.aos/scratch/p9ex2/n` 裡。
- 真的 Claude Code 沒跑，所以「開著的畫面要重開，eca-a2a 才投得進去」這點只照程式推，沒實測。

## 第三筆：ext 清單存在本體自己的 meta.json（使用者第 321～323 段，擴充通用規範 0.2.0 第6條）

### 結論

- 清單不再放 `save.json`。每一級在跑著的本體裡一份 meta.json，一個檔三個鍵：
  - `"ext"`：一開始有的，第一次起來時從原始碼夾那一級抄進來。
  - `"ext-added"`：後來 `ext add` 的。
  - `"ext-deleted"`：被移除掉的。
- 現在帶的＝`ext`＋`ext-added`－`ext-deleted`。起來之後只看本體這份，不回寫原始碼夾。
- 停著時手改本體那份，再起就算數（有測試，32.4）。
- 對話歷史、goal、信箱等照舊留在 `save.json`；只搬了 `doms`、`exts`、`eca_exts` 三個鍵。
- `X/eca ext` 照第 321 段不做。

### 實際行為（白話，給規範線照寫）

- 放哪（第6條「另定」，原型定）：
  - X 這一級（kernel 這類平級領域）：`X/ext/meta.json`
  - agent 那一級：`X/agent/meta.json`
  - eca 那一級：`X/eca/meta.json`
- 例：`X/agent/meta.json` ＝ `{"ext": ["compact"], "ext-added": ["goal"]}`。
- 第一次起來（那一級還沒有檔）：
  - 原始碼夾那一級的清單寫成 `{"ext": [...]}`。
  - 三份每隻都寫。不是 eca 的也有 `X/eca/meta.json`，因為 llm 換成 `eca-llm` 就是 eca。
- `add <名字>`：
  - 名字加進 `"ext-added"`，當場寫檔。
  - 名字原本在 `"ext-deleted"` 裡的，先從那裡拿掉；原本在 `"ext"` 裡的，就不再加進 `"ext-added"`。
- `"ext-deleted"`：`rm` 還沒有，沒有指令寫它；只會讀、算數。
- 舊的本體搬家：
  - `save.json` 裡有 `doms`／`exts`／`eca_exts`、但沒有那一級 meta.json 的，起來時整串搬進 `"ext"`。舊的分不出哪些是後來 add 的，所以全放 `"ext"`。
  - log 記一行 `moved the <級> ext list from save.json to <檔>`；`save.json` 下次寫時就沒有這三個鍵。
  - 更舊、連這三個鍵都沒有的，照原始碼夾現在的清單，跟以前一樣。
- meta.json 寫壞（不是 JSON、不是物件）：
  - `agent status` 一行 warning，log 也記一行。
  - 這次照沒有它時的清單跑（舊 `save.json` 的，否則原始碼夾的）。
  - 不覆寫那個檔；這次 `add` 的只留在記憶裡。修好再起。
- 認不得的名字：warning 從 `in the source's <級> ext list` 改成 `in the <級> ext list`，因為現在可能是本體那份手改的。
- 單純的 kernel 不存檔，`K ext ls` 固定 `kernel`。
- 一次性的 `S agent ask` 沒有本體，照舊每次讀原始碼夾。

### 替使用者定的事（這一筆）

1. X 這一級放 `X/ext/meta.json`，不放 `X/meta.json`。理由：基礎通用規範呼叫第9條建議頂層只放呼叫格式與 proc 的東西，而 `X/ext/` 本來就是 `X ext` 的夾。
2. 本體不放 `.aosm`：位置固定，不用指路，也不會動到 aoscall 的找法（`.aosm` 有 `lookup`）。
3. 三份每隻都寫，所以不是 eca 的本體頂層也多一個 `eca/` 夾。測試 14.8 跟著改：agent 的頂層從 `.sock agent ext kernel log state` 變成 `.sock agent eca ext kernel log state`。
4. 舊 `save.json` 搬家時整串進 `"ext"`，不猜哪些是 add 的。
5. 寫壞的 meta.json 不覆寫、只警告。
6. 單純的 kernel 不存檔。
7. 頂層的讀法照做：
   - 「現在帶的」＝ext＋ext-added－ext-deleted。
   - 手改的 `ext-deleted` 算數，但沒有指令寫它。
   - 只搬清單，其餘留 `save.json`。

### 改了哪些檔（這一筆）

- 新檔：`experiments/agent-1207/tests/32-ext-meta.sh`（第 32 節，26 項）。
- 原型：
  - `extdom.py`：本體 meta 的讀、寫、算，`ExtList` 的 add 寫進 `ext-added`。
  - `agentext.py`：`ext_load` 取代 `ext_warn_unknown`。
  - `agent.py`：`SAVED` 拿掉三個鍵，起來時叫 `ext_load`。仍是 299 行。
  - `run.sh`
  - 測試：`tests/14-round9.sh`（14.8）、`tests/30-ext.sh`（30.7 warning 文字、30.10 註解）、`tests/31-ext-domain.sh`（31.5 標題）。
- 文件：`README.md`、`docs/自己定的.md`（新小節「續之二」）、`install/guide/aos9-使用指南.html`（第 10 節加一點「它自己那份在哪」）。
- 使用指南：桌面那份換新，兩份 `cmp` 相同。
- `install/agent.md`（doc/agent.md）、`install/README.md` 沒有講清單存哪，所以沒改。
- 每檔 ≤300 行。

### 順手修的（這一筆）

- `aosfind.py`（拆檔線 p9-split-1209 剛拆出來的）`unix_addr`：bind 時收到訊號（EINTR），Python 不會自己重試，所以現在會再試一次。
  - 新 HEAD 上跑 `run.sh` 時，第 26 節碰到一次：測試對一隻剛起的 agent 送 SIGTERM，正好在它開 `X/kernel` 的 sock 時，log 留下一段 Traceback，13.3 因此 FAIL。
  - 起因是第二筆把 SIGTERM 的處理裝到開 sock 之前；以前在那個時候收到 SIGTERM 是直接死，不留 Traceback。
  - 修好後重跑全綠。

### 測試（第三筆；從 HEAD 5dc5aab90，含拆檔，解的乾淨複本，三套分開依序跑，PATH 已拿掉真的 CLI）

| 套 | 第二筆 | 這次 |
|---|---|---|
| `run.sh` | 1776／0 | **1802／0**：第 32 節新的 26 項 |
| `install/test.sh` | 136／0 | **136／0** |
| `tool/test.sh` | 113／0 | **113／0** |

- 複本在 `~/.aos/scratch/p9ex3/b`。舊 HEAD 的複本 `~/.aos/scratch/p9ex3/c` 也跑過一次 run.sh，1802／0。
- 交件時 HEAD 是 bb941b4dd；5dc5aab90 之後的提交沒有動到 `proto9/experiments`、`proto9/install`、`proto9/tool`。
- 工作樹裡 `proto9/spec/aos-原話/第316段起.md` 有一筆不是這條線改的，沒帶進這次提交。


## 第四筆：X/meta.json、eca 才寫、四個鍵、子領域登記在一處（使用者第 333、335、336 段）

### 結論

1. **X 這一級的清單放 `X/meta.json`**（第 333 段）。`X/agent/meta.json`、`X/eca/meta.json` 不動；`X/ext/` 夾與 `X ext …`、`X/ext …` 的叫法照舊。
   - `X/ext/meta.json` 不相容，程式裡沒有讀舊位置的分支。
   - 原型裡沒有別的程式會用到或寫 `X/meta.json`，所以不必共用，但寫法已照共用做：寫之前先讀檔，只換四個 ext 鍵，別的鍵原樣留著（測試 32.9）。
   - 檔在、但四個鍵都沒有的，當作第一次起來。
   - 暫存檔寫在 `X/agent/`，頂層連一下子都不會多出東西。
   - **改了 `layout-check`**：頂層的 `meta.json` 算進建議的擺法。基礎通用規範呼叫第9條原本沒列它，不改的話 14.8 會多一行 note。規範線可能要跟著補。
2. **eca 那一級在才寫 `X/eca/meta.json`**（第 335 段，甲）。
   - 不是 eca 的本體沒有 `X/eca/` 夾，14.8 改回沒有 eca 的頂層列表。
   - 本來不是 eca、之後 llm 換成 `eca-llm` 再起來的：那時才從原始碼夾抄（32.10）。
   - 跑著時換成 eca 再 `X eca ext add`：在 add 時第一次寫，`"ext-original"` 是原始碼夾那份（31.4）。
3. **四個鍵**（第 335 段）。
   - `"ext"` 是現在帶的全部，`"ext-original"` 是第一次起來抄進來的，`"ext-added"`、`"ext-deleted"` 的意思照舊。
   - 原始碼夾那份的鍵照舊叫 `"ext"`。
   - `X … ext ls` 印的就是 `"ext"`。
4. **子領域登記在一處**（第 336 段）。
   - 登記的地方是 `agentext.py` 的 `register(名字, 認得的擴充, here=那一級在不在, old=舊 save.json 的鍵)`，現在兩筆：
     - agent：一直在，舊鍵 `exts`。
     - eca：llm 是 `eca-llm` 才在，舊鍵 `eca_exts`。
   - 照登記表走的：
     - `X ext ls` 列哪些子領域，在的才列。
     - `X ext add <子領域>` 回 1。
     - `X <領域> ext …` 的分派：`agentcalls` 裡不再有 `head == 'eca'` 的判斷，改成 `ext_here(head)`。
     - 原始碼夾 `.aosm` 的讀法：`read_levels` 照登記的名字迴圈。
     - meta.json 的位置、那一級在才寫、搬舊 `save.json`、認不得名字的警告。
   - 清單在記憶裡是 `self.extl = {"X": [...], "agent": [...], "eca": [...]}`，不再是 `doms`、`exts`、`eca_exts` 三個屬性。
   - 驗收：`tests/33-ext-subdomain.sh`。測試的原始碼夾用自己的 `.exec` 先 `agentext.register('fake', ('f1', 'f2'))` 再跑 `agent-src`；extdom.py 與分派都沒為它改，下面這些都成立：
     - `X ext ls` 列出 fake。
     - `X fake ext ls|add` 都通，認不得的有標記。
     - `X/fake/meta.json` 寫對。
     - 停了再起還在。
     - 沒登記的 agent 叫 `X fake ext ls` 回 2。

### 以後要加一個子領域，改哪裡

- **一定要改的，只有一處**：在 `agentext.py` 的 `register('agent', …)` 那兩行下面加一行 `register('<名字>', ('<擴充>', …), here=lambda a: <那一級在不在>)`。一直都在的就不用寫 `here`；`old` 只有舊三個需要。
- **擴充本身要有作用的話**：例如帶了某個名字就多給一個 env、多收一個呼叫，那是那個領域自己的程式。開關寫在用到它的地方，跟 goal、eca-a2a 現在一樣。
- **要有自己的 `X/<領域>/.sock`、`X/<領域> ext …` 那種切法的話**：要自己開 sock，像 agent 的 `X/agent/.sock`。登記表不管這個；只登記的話，叫法是 `X <領域> ext …`，經 `X/.sock`。

### 沒收進登記表的（照實）

- 單純的 kernel 程式（`kernel`）的 `K ext ls` 裡，不能當場帶上的名單仍寫 `agent`、`eca`。它不 import agent 那邊的程式；要收的話得讓 kernel 也 import agentext。
- `X/agent/.sock` 收 `ext …` 那條（`h_agent`）是 agent 領域自己的 sock，寫的是 `ext_call('agent', …)`。
- 各擴充的開關讀自己那一級的清單：eca-a2a 讀 `extl['eca']`，goal 等走 `has_ext`。這是各領域自己的行為。

### 替使用者定的事（這一筆，都算暫定）

1. 起來時以 `"ext"` 為準；另外三個是記錄。
2. 程式寫檔時四個鍵一致：ext＝ext-original＋ext-added－ext-deleted。
3. 手改後對不上，不替它湊另外三個（32.4）。
4. `add` 的寫法：
   - 名字加進 `"ext"`。
   - 名字在 `"ext-deleted"` 裡的，從那裡拿掉。調度說 add 只更新 `ext` 與 `ext-added`；我多拿掉這一步，好讓四個鍵保持一致。
   - 名字不在 `"ext-original"`、`"ext-added"` 裡的，加進 `"ext-added"`。
5. 沒有 `"ext"` 鍵的，用另外三個算（32.6）。第三筆那種三鍵的舊檔不特別認：沒裝進任何版本夾，外面沒有。
6. 舊 `save.json` 搬家時，整串進 `"ext"` 與 `"ext-original"`。
7. `X/meta.json` 共用的規則：只動四個鍵；四個鍵都沒有的，當第一次起來。
8. `layout-check` 認得頂層的 `meta.json`。
9. 不在的那一級，起來時清單照原始碼夾（或舊 `save.json`）放在記憶裡、不寫檔。
   - 舊 `save.json` 有 `eca_exts`、但現在不是 eca 的，那份不搬：這種本體的 eca 清單本來就只會是原始碼夾那份，因為不是 eca 時沒法 add。
10. 子領域登記的樣子：`register(name, known, here, old)`，`here` 收那隻 agent 當參數。

### 測試（第四筆；從 HEAD 725ef6cd8 解的乾淨複本 `~/.aos/scratch/p9ex4/b`，三套分開依序跑，跑前清掉 `AOS_*`，PATH 已拿掉真的 CLI）

| 套 | 第三筆 | 這次 |
|---|---|---|
| `run.sh` | 1802／0 | **1822／0**：第 33 節新的 11 項，第 32 節多 7 項，其他是第 14、30、31 節改了期望或多一兩項 |
| `install/test.sh` | 136／0 | **136／0** |
| `tool/test.sh` | 113／0 | **113／0** |

- 12-10 早上接手時先重跑 run.sh：1821／1，紅的是 33.2。原因在測試自己：期待的字是 ERE，`(known: f1, f2)` 的括號沒跳脫，被當成分組，對不上輸出裡的括號。改成 `\(known: f1, f2\)` 後三套依序重跑，全綠（上表）。
- 725ef6cd8 之後的提交（到交件時的 HEAD）沒有動到 `proto9/experiments`、`proto9/install`、`proto9/tool`；動到這個回報檔的只有前一隻記的「下班時的現況」，這次換掉了。
- 使用指南的 Windows 桌面那份這次沒有換（不在交辦範圍裡）；repo 裡那份第 10 節改了一處。
- 每檔 ≤300 行：`agent.py` 298、`agentcalls.py` 295、`agentext.py` 190、`extdom.py` 190、`agentsrc.py` 135、`layout-check` 46。


## 第五筆：清單是登記的結果、每一級自己的 .aosm、不做舊相容（使用者第 337～340 段）

### 結論

1. **每一級自己一個 `.aosm`，用 `"meta"` 指那一級的 meta**（第 338、339 段）。原始碼夾與本體同一個樣子：
   - 原始碼夾：`S/.aosm` 是 `{"lookup": "shallow", "meta": "meta.json"}`，`S/meta.json` 寫這一級有哪些領域（例 `{"ext": ["agent", "eca", "kernel"]}`）；`S/agent/.aosm` 是 `{"meta": "meta.json"}`，`S/agent/meta.json` 寫 agent 那一級；eca 那一級同樣。
   - 本體：`X/.aosm`、`X/agent/.aosm`（是 eca 才有 `X/eca/.aosm`）都是 `{"meta": "meta.json"}`。沒有 `"lookup"`，所以 aoscall 的找法照預設，跟沒有 `.aosm` 時一樣。`X/.aosm` 已有別的鍵時只補 `"meta"`，別的原樣留著。
   - 最上層的 `.aosm` 不再替下面各級指路：舊的 `"agent"`、`"eca"` 鍵不讀了。
2. **「原始碼夾有 `S/agent/` 就算有 agent 領域」拿掉**（第 337 段）：程式本來就沒這樣認，沒有東西要拿。
3. **不做舊相容**（第 340 段）：第三筆加的 `save.json` 清單搬家（`doms`／`exts`／`eca_exts`）整段拿掉，沒有相容程式、沒有提示；舊寫法的原始碼夾直接不認，那一級一個也不帶。
4. **meta.json 是登記的結果**（第 340 段）：
   - 有沒有某個領域看實際、不讀 meta.json：agent 一直在；eca 看 llm 是不是 `eca-llm`；kernel 看 kernel 那一塊起來了沒有。`X ext ls`、`X kernel …`、`X eca …` 都照這個；跑著時手改 `X/meta.json` 不改變任何事（34.3、34.4）。
   - 起來時照清單帶，帶上了才登記：清單是本體那一級的 `"ext"`，那一級第一次起來時用原始碼夾的。登記的跟實際一樣就不動檔；不一樣就照實際改，四個鍵一起改成一致。
   - `ExtList.add` 先帶上、成功了才寫檔：帶上失敗回 1、`ext add: <原因>; nothing registered`，檔不動（34.2：`X/kernel` 是個檔時 kernel 建不起來）。
5. **子領域不寫死**：照舊只有 `agentext.register` 一處；多一個參數 `absent`（不在時警告裡的原因），拿掉 `old`（舊 `save.json` 的鍵）。
6. **repo 裡的原始碼夾全改新寫法**：`defs/alice`（最上層 `["agent", "kernel"]`）、`defs/eca`（`["agent", "eca", "kernel"]`）、`defs/human`（`["agent"]`）、`install/install` 生的 `eca-claude`／`eca-claude-sub`（`["agent", "eca"]`）、測試的 `mk30`、`tool/test.sh` 的 alice／bob；`defs/kernel` 不動。`tests/fixtures.sh` 沒有寫清單的原始碼夾，不用改。

### 替使用者定的事（這一筆，都算暫定）

頂層的讀法（任務書交代照做，使用者還沒確認）：

1. 起來時以 `"ext"` 為準，另外三個鍵是記錄。
2. 原始碼夾的清單＝起來時要帶哪些；本體的清單＝登記。
3. 清單寫了 eca、llm 卻不是 `eca-llm`：不登記，`agent status` 與 `X/log` 各一行 `warning: "eca" is in the top-level ext list but it is not there (its llm is not eca-llm); not registered`。反過來（llm 是 `eca-llm`、清單沒寫 eca）照實際登記，不警告。

程式線自己定的：

4. 認不得的名字不帶、不登記；`ls` 的 TAB `not-known` 標記拿掉（`ls` 列的就是實際帶上的）。警告尾巴從 `left out` 改成 `not taken on`。
5. `"ext-original"` 記第一次起來時實際帶上的，不是原始碼夾寫的那串（認不得的不進去）。
6. 起來時實際帶上的跟登記的一樣就不寫檔（手改的 `"ext"` 全帶上了，檔原樣留著，32.4）。
7. 程式寫檔時一律讓四個鍵一致（起來時、`add` 時都一樣）：不見了、原本在 `"ext-original"` 或 `"ext-added"` 裡的進 `"ext-deleted"`；新出現的進 `"ext-added"`，並從 `"ext-deleted"` 拿掉（32.5、32.7、34.6）。
8. 跑著時 llm 換了（例：`agent llm set` 換成 `eca-llm`）：`ls` 馬上照實際，登記等下一次起來或下一次 `add` 才跟上。
9. 不在的子領域那一級（例：不是 eca 的）照舊不寫檔，也不寫那一級的 `.aosm`。
10. 原始碼夾某一級沒有 `.aosm`、沒有 `"meta"`、指到的檔不在、沒有 `"ext"`：那一級一個也不帶，不警告（照舊）；寫壞的一行 warning。
11. `defs/alice` 最上層不寫 eca（它的 llm 不是 `eca-llm`，寫了每次起來都警告）；eca 那一級的 `.aosm`、`meta.json` 照留，llm 換成 `eca-llm` 時讀得到。
12. 單純的 kernel 程式（`kernel`）的 `K ext add` 不能當場帶上的名單仍寫死 `agent`、`eca`（它不 import agent 那邊），是唯一沒照登記表走的地方。
13. `X/.aosm` 寫的時候，原本有的別的鍵（例如人手加的 `"lookup"`）原樣留著，只補 `"meta"`。

### 原話與讀法的出入

- 第 339 段他答「2.對」的題目是「eca 要不要也寫進最上層清單才算有」；第 340 段又說「一個物件具備哪些領域，不是純看meta.json」。頂層的讀法把第 339 段改成「要它起來就帶，寫進原始碼夾的最上層清單」，有沒有以實際為準。照這個讀法，一隻 llm 是 `eca-llm`、原始碼夾最上層沒寫 eca 的 agent，也算有 eca 並登記（34.5）；照第 339 段的字面，這隻就不該算 eca。我照頂層的讀法做（第 340 段較晚、直接講「有沒有」不看清單），但字面有出入，要他看一下。

### 以後要加一個子領域，改哪裡

- `agentext.py` 加一行 `register('<名字>', (<認得的擴充>, …), here=lambda a: <這隻現在有沒有>, absent='<不在時的原因>')`。
- 原始碼夾加 `S/<名字>/.aosm`（`{"meta": "meta.json"}`）與 `S/<名字>/meta.json`，最上層清單寫進 `<名字>`。
- 那些擴充各自的行為寫在那個領域自己的程式裡（例如 eca-a2a 在 `agenteca.py`、`ecalib.py`）。
- 讀清單、`X ext ls`、`X <名字> ext ls|add` 的分派、本體的 `X/<名字>/meta.json` 與 `.aosm`、警告都不用改（第 33 節的假子領域 fake 驗過）。
- 例外：單純的 kernel 程式寫死的 `agent`、`eca`（上面第 12 條）。

### 改了哪些檔（這一筆）

- 新檔：`experiments/agent-1207/tests/34-ext-register.sh`（第 34 節）、`defs/{alice,eca}/{agent,eca}/.aosm`、`defs/human/agent/.aosm`、`defs/human/meta.json`。
- 原型：`extdom.py`、`agentext.py`、`agent.py`、`ecalib.py`（沒列 eca-a2a 時的原因字）、`defs/{alice,eca,human}/.aosm`、`defs/{alice,eca}/meta.json`、`run.sh`。
- 測試：`tests/14-round9.sh`（14.8：agent 頂層多 `.aosm`）、`tests/30-ext.sh`、`tests/31-ext-domain.sh`、`tests/32-ext-meta.sh`（整檔重寫：拿掉搬家、加認不得的不登記）、`tests/33-ext-subdomain.sh`。
- 安裝：`install/install`、`install/test.sh`（2.26b 照新樣子驗；6.15 改比 status 第一行，見下）、`install/README.md`、`install/guide/aos9-使用指南.html`（第 10 節「帶哪些擴充」與「.aosm 要不要寫」）。
- 工具：`tool/test.sh`（alice／bob 原始碼夾新寫法）。
- 文件：`README.md`、`docs/自己定的.md`（新小節「續之三」，前面幾節的舊說法跟著改）。
- 沒有刪 repo 裡的檔。使用指南的 Windows 桌面那份沒換（不在交辦範圍裡）。
- 規範線要跟的（我沒動 `proto9/spec/`）：`map/ext-common.md` 洞 226 還寫 `ls` 有 `not-known` 標記；`map/agent-src.md` 第 338 段那列寫「程式還是舊寫法」，這筆之後已是新寫法。

### 測試（第五筆；從 HEAD 1e6c88634 解的乾淨複本 `~/.aos/scratch/p9ex5/b`，三套分開依序跑，跑前清掉 `AOS_*`，PATH 已拿掉真的 CLI）

| 套 | 第四筆 | 這次 |
|---|---|---|
| `run.sh` | 1822／0 | **1844／0**：第 34 節新的；第 30～33 節照新樣子改 |
| `install/test.sh` | 136／0 | **136／0** |
| `tool/test.sh` | 113／0 | **113／0** |

- 第一次跑 run.sh 1843／1：紅的是 32.5，測試自己寫錯了四個鍵的順序（`write_meta` 照 ext、ext-original、ext-added、ext-deleted 的順序寫）；改了期望。
- 第二次三套：run.sh 1843／1，紅的是 2.1（kernel exec 要在 1 秒內回完，跟這筆無關的計時；重跑就過）；install 135／1，紅的是 6.15：
  - 那一節把 eca-claude 的 llm 換成假的 fake-llm 再斷電重起，起來時它的清單有 eca、llm 卻不是 `eca-llm`，照上面第 3 條多一行 warning；warning 照原本的做法存在 `save.json`、重起後還在 `agent status`，測試比的是整個 status 等於 `idle`，所以不過。
  - 改成比 status 的第一行（行數不變，293 行）。這是這筆的行為造成的，不是測試壞了；要不要讓這種 warning 在登記改好之後消掉，見「拿不準的」。
- 第三次三套全綠（上表）。
- 1e6c88634 之後的提交（到交件時的 HEAD）沒有動到 `proto9/experiments`、`proto9/install`、`proto9/tool` 與這個回報檔。
- 每檔 ≤300 行：`agent.py` 297、`agenteca.py` 300（沒動）、`agentcalls.py` 295（沒動）、`ecalib.py` 261、`extdom.py` 203、`agentext.py` 196、`install/install` 195、`install/test.sh` 293、`tool/test.sh` 243。

### 拿不準的

- warning 存在 `save.json`、重起後還留在 `agent status`（原本的做法，最多留 `MAX_WARNINGS` 條）。「清單寫了 eca 但不在」這條在登記改好之後、下次起來就不會再發，但舊的那行還留著。要不要起來時清掉上一次的 ext warning，沒動。
- `X/.aosm` 沒有 `"lookup"`（預設 deep）。如果以後本體的子指令跟某個夾裡的檔同名，要不要也寫 shallow，沒定。

