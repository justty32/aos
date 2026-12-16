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
