這夾是 aos 各領域規範現在的全文：一個系列一個檔，擴充在 `ext/`，「UA 哪版哪條 → 新檔哪條」的對照表在 `map/`。

← [proto9/spec](../README.md)

12-08 照使用者第 197～201 段（規範用 git 管、每個系列一個檔只放現在的全文、主線之外用具名擴充、整組用 tag）與第 206、207 段（主線重整提案兩大題「都按照推薦」、樣本「可以派」）開的夾。這夾的寫法跟上一層 [proto9/spec/README.md](../README.md) 的規矩不同（不逐條附來源、不標定或【擬】），以這份為準。

## 規矩

版號與擴充的規則不在這裡重抄，看 [aos 基礎通用規範](base.md) 的「三、通則：版本號」。這夾自己的規矩只有這幾句（來自主線重整提案 [01](../../../proto8/thinking/2026-12/08/主線重整-1208/01-版號規則.md) 第二節之後的「細節」與 [04](../../../proto8/thinking/2026-12/08/主線重整-1208/04-怎麼動手與邊緣狀況.md) 第四節，使用者第 206 段「都按照推薦」）：

- 每個檔只放現在的全文；以前的樣子看 git 歷史與 tag。
- 不逐條標誰說的；要查出處，看 `map/` 的對照表與 UA。
- 改內容的那個 commit，要連檔頭的版號一起改，不留「字改了、號沒動」的狀態。第一個 tag 之前不升號：各檔維持現在的版號（使用者第 214 段第 7 題）。
- 條號不重排；拿掉的條留空號（寫「（已拿掉）」），新的條加在後面。
- 引用照 [map/refs.md](map/refs.md)「引用的寫法」寫：系列名英文結尾的空一格（例如「mail 第4條」），中文結尾的不空（例如「agent・執行中的本體第14條」「hook介面第3條」）；指基礎通用規範的呼叫格式寫「基礎通用規範・呼叫第N條」。
- 擴充的短名字只用英文小寫、數字、`-`，同一個夾裡不重複；取名前先看下面的一覽。

搬檔時還沒換掉的引用，當時寫成指到 UA 系列名與版號的佔位；12-08 已照 `map/` 的對照表統一換成新條號，每一處換成什麼見 [map/refs.md](map/refs.md)。

## 檔案一覽

使用者對這夾說的話（UA 凍結之後的原話，第 216 段起）記在這夾旁邊的 [../aos-原話.md](../aos-原話.md)。

呼叫格式沒有自己的檔：它併進了 [base.md](base.md)（aos 基礎通用規範）的「二、通則：呼叫」，所有領域都要守。

介面通用規範以本夾的 [iface.md](iface.md) 為準；舊的 [proto9/spec/iface.md](../iface.md) 第 2 節以後的細則是說明、不算規定，沒有搬（使用者第 214 段第 3 題）。

基礎通用規範（12-08 從 `proto9/user-advice/` 搬進來，內容不動、只改了檔裡相對連結的路徑；使用者第 211 段第 2 題，之後在這裡修）：

| 檔 | 系列 | 版號 | 需要 |
|---|---|---|---|
| [base.md](base.md) | aos 基礎通用規範 | 0.4.0 | 不需要別人（所有領域都要遵守的一整份，只分版本、不拆擴充） |

主線（14 個）：

| 檔 | 系列 | 版號 | 需要 |
|---|---|---|---|
| [kernel.md](kernel.md) | kernel | 0.3.1 | 基礎通用規範 ≥ 0.1.0、proc ≥ 0.2.0 |
| [proc.md](proc.md) | proc | 0.4.1 | 基礎通用規範 ≥ 0.1.0、kernel ≥ 0.2.0、agent・原始碼 ≥ 0.2.0 |
| [agent-src.md](agent-src.md) | agent・原始碼 | 0.2.1 | 基礎通用規範 ≥ 0.1.0、kernel ≥ 0.2.0、tooldef ≥ 0.2.0、agent・執行中的本體 ≥ 0.2.0 |
| [agent.md](agent.md) | agent・執行中的本體 | 0.4.1 | 基礎通用規範 ≥ 0.1.0、proc ≥ 0.2.0、kernel ≥ 0.2.0、tooldef ≥ 0.2.0、hook介面 ≥ 0.1.0、llm介面 ≥ 0.1.0、agent・原始碼 ≥ 0.2.0、timer ≥ 0.2.0、mail ≥ 0.2.0 |
| [timer.md](timer.md) | agent 的子領域 timer | 0.2.1 | 基礎通用規範 ≥ 0.1.0、proc ≥ 0.2.0、agent・執行中的本體 ≥ 0.2.0、kernel ≥ 0.2.0、hook介面 ≥ 0.1.0 |
| [mail.md](mail.md) | agent 的子領域 mail | 0.3.0 | 基礎通用規範 ≥ 0.1.0、proc ≥ 0.2.0、agent・執行中的本體 ≥ 0.4.0、kernel ≥ 0.2.0 |
| [tooldef.md](tooldef.md) | tooldef | 0.4.0 | 基礎通用規範 ≥ 0.1.0 |
| [hook.md](hook.md) | hook介面 | 0.1.0 | 基礎通用規範 ≥ 0.1.0、proc ≥ 0.2.0 |
| [llm.md](llm.md) | llm介面 | 0.1.1 | 基礎通用規範 ≥ 0.1.0、tooldef ≥ 0.2.0 |
| [eca.md](eca.md) | eca agent | 0.6.0 | 基礎通用規範 ≥ 0.1.0、agent・執行中的本體 ≥ 0.2.0、llm介面 ≥ 0.1.0；擴充 goal、compact、tools-call、llm-self、aos-mcp 各 ≥ 0.1.0 |
| [llm-kernel.md](llm-kernel.md) | llm kernel | 0.3.2 | 基礎通用規範 ≥ 0.1.0、proc ≥ 0.2.0、hook介面 ≥ 0.1.0、llm介面 ≥ 0.1.0、kernel ≥ 0.2.0 |
| [iface.md](iface.md) | 介面通用規範 | 0.3.0 | 基礎通用規範 ≥ 0.1.0 |
| [iface-check.md](iface-check.md) | 介面檢查程式 | 0.2.1 | 基礎通用規範 ≥ 0.1.0、介面通用規範 ≥ 0.3.0、proc ≥ 0.2.0、kernel ≥ 0.2.0 |
| [home.md](home.md) | 安裝佈局（$AOS_HOME） | 0.3.0 | kernel ≥ 0.2.0、tooldef ≥ 0.2.0（不是呼叫格式上的規範） |

已拿掉的（檔留著，裡面只寫拿掉了；拿掉前的全文看 git 歷史）：

| 檔 | 系列 | 最後一版 | 拿掉 |
|---|---|---|---|
| [user.md](user.md) | 使用者專區 | 0.2.2 | 2026-12-09，第 251 段（沒有使用者專區了，人類就當成一隻普通的 agent） |

擴充（7 個，在 [ext/](ext/README.md)；eca-a2a 是 eca agent 的擴充（12-09 第 256 段定稿；使用者照推薦先不列成 eca 的必備，eca 檔頭沒列它），其他都是 agent 執行中的本體的擴充；aos-mcp 需要 tools-call，其他彼此不需要）：

| 檔 | 擴充 | 版號 | 需要 |
|---|---|---|---|
| [ext/goal.md](ext/goal.md) | goal | 0.2.0 | agent・執行中的本體 ≥ 0.4.0 |
| [ext/compact.md](ext/compact.md) | compact | 0.2.0 | agent・執行中的本體 ≥ 0.4.0、proc ≥ 0.2.0 |
| [ext/tools-call.md](ext/tools-call.md) | tools-call | 0.1.0 | agent・執行中的本體 ≥ 0.2.0、proc ≥ 0.2.0；在 agent・執行中的本體第5條加一個返回碼4，那條「其他非0」換成指3、4以外 |
| [ext/llm-self.md](ext/llm-self.md) | llm-self | 0.1.0 | agent・執行中的本體 ≥ 0.2.0；換掉agent・執行中的本體第36條裡「hook、llm、人的殼沒有AOS_AGENT_SELF，不會自動帶」那一句 |
| [ext/as-kernel.md](ext/as-kernel.md) | as-kernel | 0.1.0 | agent・執行中的本體 ≥ 0.3.0、kernel ≥ 0.2.0、proc ≥ 0.2.0；在agent・執行中的本體第21、53條的停與再起順序裡各加一步 |
| [ext/aos-mcp.md](ext/aos-mcp.md) | aos-mcp | 0.1.0 | agent・執行中的本體 ≥ 0.2.0、擴充tools-call ≥ 0.1.0 |
| [ext/eca-a2a.md](ext/eca-a2a.md) | eca-a2a | 0.3.1 | eca agent ≥ 0.6.0、agent・執行中的本體 ≥ 0.2.0、llm介面 ≥ 0.1.0；在eca 第6條「畫面開著時，llm那條路直接擋掉」前面加一步（先投進畫面，投不進去才擋） |

每個檔的對照表在 [map/](map/README.md)，檔名同名；擴充 goal、compact、tools-call、as-kernel 是從 agent・執行中的本體切出來的，對照表併在 [map/agent.md](map/agent.md)，llm-self 的在 [map/ext-llm-self.md](map/ext-llm-self.md)，aos-mcp 的在 [map/ext-aos-mcp.md](map/ext-aos-mcp.md)。hook介面是 12-08 從 agent・執行中的本體與 llm kernel 切出來的（第 209、210 段），對照表在 [map/hook.md](map/hook.md)。llm介面（呼叫 llm 的格式）是同一天從 agent・執行中的本體切出來的（第 211、212 段），對照表在 [map/llm.md](map/llm.md)。

## 誰需要誰

箭頭左邊是被需要的（照主線重整提案 [03](../../../proto8/thinking/2026-12/08/主線重整-1208/03-整理後的樣子.md) 第四節；呼叫格式改叫基礎通用規範，eca 那行照第 207 段改，hook介面那幾行照第 209、210 段加，llm介面那幾行照第 211、212 段加；12-08 檢查後照各檔現在的檔頭補齊漏畫的；同一天照使用者第 214 段第 1 題，各檔頭補上條文裡直接用到的，這張圖跟著改）。一行一個檔，左邊就是那個檔頭「需要」列的全部。

```
基礎通用規範 ← tooldef、介面通用規範
基礎通用規範、kernel、agent・原始碼 ← proc
基礎通用規範、proc ← kernel
基礎通用規範、kernel、tooldef、agent 本體主線 ← agent・原始碼
基礎通用規範、proc ← hook介面
基礎通用規範、tooldef ← llm介面
基礎通用規範、proc、kernel、tooldef、hook介面、llm介面、agent・原始碼、timer、mail ← agent 本體主線
agent 本體主線 ← 擴充 goal、llm-self
agent 本體主線、proc ← 擴充 compact、tools-call
agent 本體主線、kernel、proc ← 擴充 as-kernel
agent 本體主線、擴充 tools-call ← 擴充 aos-mcp（除了這行，擴充彼此不需要）
eca、agent 本體主線、llm介面 ← 擴充 eca-a2a
基礎通用規範、proc、agent 本體主線、kernel、hook介面 ← timer（子領域）
基礎通用規範、proc、agent 本體主線、kernel ← mail（子領域）
基礎通用規範、agent 本體主線、llm介面＋擴充 goal、compact、tools-call、llm-self、aos-mcp ← eca
基礎通用規範、proc、hook介面、llm介面、kernel ← llm kernel
基礎通用規範、介面通用規範、proc、kernel ← 介面檢查程式
kernel、tooldef ← 安裝佈局
```

有幾對是互相需要的：proc 與 kernel、agent 本體主線與 agent・原始碼、agent 本體主線與 timer、agent 本體主線與 mail（另外 proc → agent・原始碼 → kernel → proc 繞成一圈）。這是照條文實際用到的照實列的，沒有為了不成圈而少列（使用者第 214 段第 1 題）。「需要」只列條文裡直接用到的；只是舉例、拿來比、提醒、說明出處的引用不列，每個檔列了誰、沒列誰各因為哪一條，在 `map/` 那個檔的「檔頭的需要」一節。

## 跟 UA 的關係

[UA](../../user-advice/20261207-aos呼叫格式.md)（`proto9/user-advice/20261207-aos呼叫格式.md`）是這批全文的來源：條文區各系列的每一版，併成這裡的一份全文；被後面的版換掉或撤掉的不搬，列在 `map/` 的對照表裡。誰說的、哪句是 AI 取的，查 UA 的結論區與原話區。

**UA 已於 2026-12-08 凍結**（記到第 215 段為止，檔頭有凍結說明；使用者第 208 段同意大檔凍結、第 215 段收尾）：整份不再改。UA 裡的舊號碼（`v0.1.x` 這種）只指 UA，不回頭照新的版號規則解讀；新檔的號碼從 0.2.0（介面通用規範 0.3.0、擴充 0.1.0）起，不跟舊號撞；hook介面、llm介面是 12-08 新切出來的系列，從 0.1.0 起；基礎通用規範從 0.1.0 起。

之後的原話記在 [../aos-原話.md](../aos-原話.md)（`proto9/spec/aos-原話.md`），段號從第 216 段接下去；UA 結論區「先放著的」還沒結掉的項目也抄到那份檔尾、之後在那裡更新。凍結之後沒有結論區：一句話讓這夾哪個檔哪一條怎麼改了，記在原話檔那段後面的「→」、commit 訊息與 `map/`。

## tag

一個 tag 指這夾（連同基礎通用規範）某一刻的一整組版本；實作用它說自己照的是哪一組（基礎通用規範・版本號第5條）。

| tag | 日期 | 那時各檔的版號 | 說明 |
|---|---|---|---|
| `spec-1208` | 2026-12-08 | 基礎通用規範 0.1.0；主線：kernel 0.2.0、proc 0.2.0、agent・原始碼 0.2.0、agent・執行中的本體 0.2.0、timer 0.2.0、mail 0.2.0、tooldef 0.2.0、hook介面 0.1.0、llm介面 0.1.0、eca agent 0.2.0、使用者專區 0.2.0、llm kernel 0.2.0、介面通用規範 0.3.0、介面檢查程式 0.2.0、安裝佈局 0.2.0；擴充：goal 0.1.0、compact 0.1.0、tools-call 0.1.0、llm-self 0.1.0 | 第一個 tag（名字是使用者第 211 段第 3 題同意的）。等於 UA 凍結時（第 215 段）各系列的意思，加上當天從 agent・執行中的本體與 llm kernel 切出來的 hook介面、llm介面，與第一次寫成條文的擴充 llm-self |

tag 之後改過的——mail 0.2.1（2026-12-08，第 216 段）；kernel 0.3.0、agent・執行中的本體 0.2.1（2026-12-08，第 217 段）；timer 0.2.1、mail 0.2.2、agent・執行中的本體 0.2.2、擴充 compact 0.1.1（2026-12-08，第 221 段）；llm kernel 0.2.1、使用者專區 0.2.1（2026-12-08，第 223 段）；proc 0.2.1（2026-12-08，第 224 段）；基礎通用規範 0.1.1（2026-12-09，第 238 段）；基礎通用規範 0.2.0（2026-12-09，第 240 段）；llm kernel 0.3.0（2026-12-09，第 240、241 段）；proc 0.3.0（2026-12-09，第 243 段）；agent・執行中的本體 0.3.0、kernel 0.3.1、擴充 as-kernel 0.1.0（2026-12-09，第 239、244、245 段）；proc 0.4.0、llm kernel 0.3.1、使用者專區 0.2.2（2026-12-09，第 245 段）；eca agent 0.3.0、擴充 aos-mcp 0.1.0、安裝佈局 0.3.0、llm kernel 0.3.2、tooldef 0.3.0（2026-12-09，第 250 段）；使用者專區拿掉（最後一版 0.2.2）、llm介面 0.1.1、擴充 compact 0.1.2（2026-12-09，第 251 段）；基礎通用規範 0.3.0（找法改成預設從深的開始）、proc 0.4.1、eca agent 0.3.1（2026-12-09，第 252 段）；eca agent 0.4.0（2026-12-09，第 254 段）；agent・原始碼 0.2.1（2026-12-09，第 255 段）；擴充 eca-a2a 0.1.0（擬稿）、eca agent 0.4.1（2026-12-09，第 254、255 段）；擴充 eca-a2a 0.2.0（定稿：沒有寄件人時寫 aos-notify，其餘照推薦；2026-12-09，第 256 段）；eca agent 0.5.0（關畫面時自動重跑被擋下的輪，洞 180）、tooldef 0.4.0（工具結果只算 stdout，洞 181）、基礎通用規範 0.3.1（建議先開深的入口，洞 178）（2026-12-09，第 259 段）；agent・執行中的本體 0.4.0（argv 後面的話跟旗標怎麼分，洞 179；2026-12-09，第 259、261 段）；基礎通用規範 0.4.0（走 .sock、.in/.out 時帶空白的參數加雙引號）、agent・執行中的本體 0.4.1、介面檢查程式 0.2.1（2026-12-09，第 262 段）；eca agent 0.6.0（畫面不是 close 關的也自動重跑，洞 187）、擴充 eca-a2a 0.3.0（預設開著；第6條的輪也重跑）、擴充 goal 0.2.0、擴充 compact 0.2.0、mail 0.3.0（argv 後面的話跟旗標照agent・執行中的本體第1條，洞 190）（2026-12-09，第 263 段）；擴充 eca-a2a 0.3.1（第8條的提示改成關掉畫面就會自己重跑；2026-12-09，第 263 段洞 187 的後果）。

## 還沒定的放哪

還在談、還沒定的（想法草稿、題目、提案）照舊放 `proto8/thinking/`；使用者定了才寫進這夾。這夾裡不放【擬】的整檔。
