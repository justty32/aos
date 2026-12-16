# agent／eca／wca 搬完後要使用者定的（12-16 公司，compact 前整理）

← [spec-en-1216](04-agent-plan.md)

agent 的那批他已「照建議」（見 04 最後一節）。下面是之後才出來、還沒問的。

## eca、wca 的新名字

- 檔名：eca 的 `main-screen`、`aseca`、`ledger`、`fresh`、`timeout`、`events`；eca-a2a 的 `events`（夾名沿用擴充名 `eca-a2a`）；wca 的 `main-session`、`aswca`、`long`、`exit`、`scope`。
- 標題中英對照在 01-glossary.md 最後一節。

## 搬 eca、wca 時拆開或搬動的（沒併條）

- eca 舊 11 條「拿掉 eca-a2a」、12 條「投進畫面也加提醒」、13 條「投進畫面的不記用量」搬到 eca-a2a；eca 裡改成不點名（「eca 的擴充可以先把話接進畫面」）。

## 推出來的答案（舊文沒寫）

- eca、wca 跑著時不能 `X ext add／rm`（依 agent 的「X 這一級能帶上、拿掉的」：當場只有 kernel）。
- eca-a2a：誰能帶沒有別的前提；不收請求；停與再起沒有要接著的。

## 缺口（舊文沒寫，沒補）

- eca 跑著時 `llm set` 換成不是 CLI 轉接：還算不算 eca、`X/eca/` 留不留。
- wca 跑著時換 llm 或拿掉 llm-self：`X/wca/` 留不留；再帶回會不會回到 wca。
- `X/eca/` 底下實作放的 `session.json`、`busy`，規範沒提。
- 「誰能帶」只寫到 agent 的 X 這一級。

## sol／sol2 列的含糊句（原文就含糊）

- agent/hook-tool.md：放行時「印了字或 stderr 有東西」改寫就不算數，但 stderr 與 stdout 接在一起，分不出來。
- agent/source.md：「一個名字一份內容的，像 llm」照找檔規則：哪些名字算。
- agent/mail/main-send.md：「沒有信不算錯，返回碼 0」只管 ls，還是 show／rm 也算。
- agent/timeout.md：設的與原始碼給的都優先，兩個都有時聽誰的。
- agent/eca/eca-a2a/main.md：「CLI 閒著，T 秒內沒收進去」T 從投入算還是從變閒算；「投進去後 CLI 連答好幾輪就依序接起來」接到哪裡為止。
- （已修）mail 短名：取第一個 `kernel/procs` 緊鄰前面那一段。

## 其他

- webchat 還沒搬，eca／wca 引用寫成 `proto9/iface/webchat`。
- wca 舊文裡「暫定，洞 NNN」標記拿掉了，句子照留；要追看 `proto9/iface/wca`。
- agent/readme.md 簡介還沒提 eca、wca 子領域。

## 使用者裁定（12-16 下午 compact 後，選項框）

- 新檔名：照建議，只有 eca 的 `fresh` 改 `restart`（已改名，glossary 跟著改）。
- 推出來的答案：照推的寫；但「X 這一級能帶上、拿掉的」改掉，見下一條。
- 算不算 eca／wca：**自己宣告**。清單寫了就算、跑著時可以 `X ext add／rm eca／wca`；不檢查 llm 是不是 CLI／webchat 轉接、有沒有 llm-self；跑著時換 llm、拿掉 llm-self 還算、`X/eca/`、`X/wca/` 留著，功能可能失效、自己承擔。原話：「還算eca，但是eca的功能可能失效，要自己承擔風險」「都隨意。以後會有相關規範。但目前來說就是隨意，風險自己承擔，要不要相信對方、自己如何宣稱，都隨意。」→ agent/ext.md「X 這一級能帶上、拿掉的」改成什麼都隨它、只有 agent 本身拿不掉；base「物件具備領域」補一句「登記隨物件自己、沒人檢查、信不信由看的那方、以後另有規範」。wca 同款（「跟 eca 一樣」）。
- 其餘缺口（session.json、busy、「誰能帶」只到 X 這一級）：之後再說。
- hook-tool stderr：接起來的輸出除了改寫還有任何字就算「別的」、改寫不算數（意思不變，講清楚）。
- source 找檔規則：`S/agent/` 底下單一檔的設定都照，`tools/`、`hooks/` 這種夾不算。
- mail「沒有信不算錯」：只管 `ls`。
- timeout：兩個都有時聽 `X agent llm timeout` 的。
- eca-a2a T：從投入那刻算起，不管 CLI 忙不忙（使用者選的；CLI 正忙很久時會算投不進去，T 可調）。
- eca-a2a 接連幾輪：接到 CLI 閒下來為止，中間人在畫面上問的也接。
- agent/readme 簡介補一句 eca、wca。

### 實作還沒跟上（proto9/experiments/agent-1207）

- 現在照 llm 自動判斷是不是 eca／wca、跑著時擋 `X ext add／rm eca／wca`、清單寫了但 llm 不對就不登記：要改成照宣告。
- eca-a2a 的 T 現在怎麼算、接幾輪接到哪，沒對過。
- 要不要改、何時改，等使用者說。

### 實作已跟上（12-16 公司，opus 改、選項框裁定）

- 照宣告判斷 eca／wca、跑著時可 ext add／rm、T 從投入算、接連幾輪接到閒下來；timeout、mail 本來就對。拆檔：agentsave、agentscreen、agenttimeout、ecaa2arun 新檔。
- spec 殘留兩句「以實際為準」（eca/aseca、eca/timeout）已改成照宣告。
- 使用者裁定：跑著時 `ext rm eca` 畫面開著不關、印一行提醒；「閒下來」= 一輪答完 1 秒內沒新一輪；補宣告 eca 時 eca 那一級照「沒寫就不帶」；裝。
- 待辦：人在畫面按 Esc 中斷一輪時 Claude Code 不跑 Stop hook，busy 留著，那次 a2a 會等到時限（eca 三小時）或畫面沒了；之後想怎麼偵測。
- 沒動：沒宣告 eca 但 llm 用 eca-llm 時，eca-llm 自己還是建 `X/eca/`；kernel 程式 `fixed=('agent','eca')`；README 114 KB、docs/自己定的.md 83 KB 超過文件上限沒拆。
