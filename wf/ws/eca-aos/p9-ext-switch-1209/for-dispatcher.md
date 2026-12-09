線 p9-ext-switch-1209 的回報：一隻 agent 帶哪些擴充改由原始碼夾的 meta 寫（使用者 12-09 第 299、300 段），原型做了開關，安裝、指南、文件跟上。

# p9-ext-switch-1209：擴充的開關

← [eca-aos](../README.md)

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
