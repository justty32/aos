這夾是 aos 各領域規範現在的全文：一個系列一個檔，擴充在 `ext/`，每一條的出處在 `map/`。

← [proto9/spec](../README.md)

## 規矩

版號與擴充的規則看 [aos 基礎通用規範](base.md) 的「三、通則：版本號」。這夾自己的規矩：

- 每個檔只放現在的全文與來源段號。以前的樣子、改了什麼，看 git 歷史與 tag，這夾裡不記（只有 `map/history/` 例外：12-12 從 `map/` 搬去的舊對照表，凍結、不再更新）。
- 改條文的那個 commit 連檔頭的版號一起升；拆成分件的系列，版號在入口，改分件時同一個 commit 升入口的版號。commit 訊息寫依據的原話段號。
- 條號不重排；拿掉的條留空號（寫「（已拿掉）」），新的條加在後面。
- `map/` 只放出處（每一條出自 UA 哪版哪條或原話第幾段、檔頭「需要」列了誰各因為哪一條）與還開著的拿不準；每份以現行條號為鍵，固定四節（現行版本／每條的出處／還開著的／歷史）。新加一條，在那個檔的「每條的出處」加一列；改既有的條，也可以在那裡加一列，記這次依據的原話段號（他的原話與頂層的讀法分開寫），但不記哪天改了什麼這種過程（使用者第 341 段（12-10）選甲）。拿不準的他裁了，就把那一項刪掉。`map/` 不記各版改了什麼、字動了哪些。
- 使用者的原話只放原話那一處（[../aos-原話.md](../aos-原話.md) 與它的分件）；規範檔與 `map/` 不抄他的原文，只寫段號。
- 引用：系列名英文結尾的空一格（例如「mail 第4條」），中文結尾的不空（例如「agent・執行中的本體第14條」「hook介面第3條」）；指基礎操作寫「基礎通用規範・操作第N條」，指請求寫「請求規範第N條」，指 aos 指令寫「aos指令第N條」；指整個系列寫「<系列>規範」（例如「timer規範」）；同一系列好幾條，系列名只寫一次（例如「proc 第11、14條」）。
- 擴充的短名字只用英文小寫、數字、`-`，同一個夾裡不重複；取名前先看下面的一覽。

## 檔案一覽

使用者對這夾說的話（UA 凍結之後的原話，第 216 段起）記在這夾旁邊的 [../aos-原話.md](../aos-原話.md)。

基礎操作沒有自己的檔：它在 [base.md](base.md)（aos 基礎通用規範）的「二、通則：基礎操作」，所有領域都要守。請求有自己的檔 [req.md](req.md)（請求規範，舊的「二、通則：呼叫」搬過去，條號沿用），不是所有領域都要守：條文用到請求的，檔頭才列它。

介面通用規範以本夾的 [iface.md](iface.md) 為準；舊的細則 [iface.md](../../archive/spec/iface.md) 12-10 照使用者第 342 段④丙整份進了 `proto9/archive/spec/`，不算規定（舊的 [obey.md](../../archive/spec/obey.md) 已進 `proto9/archive/spec/`）；規定以本夾為準。

基礎通用規範：

| 檔 | 系列 | 版號 | 需要 |
|---|---|---|---|
| [base.md](base.md) | aos 基礎通用規範 | 0.5.0 | 不需要別人（所有領域都要遵守的一整份，只分版本、不拆擴充） |

主線（18 個）：

| 檔 | 系列 | 版號 | 需要 |
|---|---|---|---|
| [req.md](req.md) | 請求規範 | 0.1.0 | 基礎通用規範 ≥ 0.5.0、proc ≥ 0.2.0（承襲自基礎通用規範 0.4.1 的二、通則：呼叫） |
| [kernel.md](kernel.md) | kernel | 0.10.0 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、proc ≥ 0.2.0 |
| [proc.md](proc.md) | proc | 0.6.0 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、kernel ≥ 0.2.0、agent・原始碼 ≥ 0.2.0 |
| [agent-src.md](agent-src.md) | agent・原始碼 | 0.6.0 | 基礎通用規範 ≥ 0.5.0、擴充通用規範 ≥ 0.7.0、kernel ≥ 0.2.0、tooldef ≥ 0.2.0、agent・執行中的本體 ≥ 0.2.0 |
| [agent.md](agent.md) | agent・執行中的本體 | 0.12.0 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、擴充通用規範 ≥ 0.10.0、proc ≥ 0.2.0、kernel ≥ 0.2.0、tooldef ≥ 0.2.0、hook介面 ≥ 0.1.0、llm介面 ≥ 0.3.0、agent・原始碼 ≥ 0.6.0、timer ≥ 0.2.0、mail ≥ 0.5.0 |
| [timer.md](timer.md) | agent 的子領域 timer | 0.3.0 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、proc ≥ 0.2.0、agent・執行中的本體 ≥ 0.2.0、kernel ≥ 0.2.0、hook介面 ≥ 0.1.0 |
| [mail.md](mail.md) | mail | 0.7.0 | 基礎通用規範 ≥ 0.5.0、proc ≥ 0.2.0、agent・執行中的本體 ≥ 0.7.0、kernel ≥ 0.2.0 |
| [tooldef.md](tooldef.md) | tooldef | 0.5.0 | 基礎通用規範 ≥ 0.5.0 |
| [hook.md](hook.md) | hook介面 | 0.2.0 | 基礎通用規範 ≥ 0.5.0、proc ≥ 0.2.0 |
| [llm.md](llm.md) | llm介面 | 0.3.0 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、tooldef ≥ 0.2.0 |
| [eca.md](eca.md) | eca agent | 0.20.0 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、擴充通用規範 ≥ 0.10.0、agent・執行中的本體 ≥ 0.12.0、llm介面 ≥ 0.3.0；擴充 goal、compact、tools-call、llm-self、aos-mcp 各 ≥ 0.1.0 |
| [webchat.md](webchat.md) | webchat介面 | 0.1.1 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、proc ≥ 0.2.0、hook介面 ≥ 0.1.0 |
| [wca.md](wca.md) | wca agent | 0.3.0 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、擴充通用規範 ≥ 0.10.0、agent・執行中的本體 ≥ 0.2.0、proc ≥ 0.2.0、llm介面 ≥ 0.3.0、webchat介面 ≥ 0.1.0；擴充 compact、llm-self 各 ≥ 0.1.0 |
| [llm-kernel.md](llm-kernel.md) | llm kernel | 0.5.0 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、proc ≥ 0.2.0、hook介面 ≥ 0.1.0、llm介面 ≥ 0.3.0、kernel ≥ 0.2.0 |
| [iface.md](iface.md) | 介面通用規範 | 0.3.1 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0 |
| [ext-common.md](ext-common.md) | 擴充通用規範 | 0.10.0 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0 |
| [iface-check.md](iface-check.md) | 介面檢查程式 | 0.4.0 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、介面通用規範 ≥ 0.3.0、擴充通用規範 ≥ 0.6.0、proc ≥ 0.2.0、kernel ≥ 0.2.0 |
| [home.md](home.md) | 安裝佈局（$AOS_HOME） | 0.3.2 | kernel ≥ 0.2.0、tooldef ≥ 0.2.0（不是基礎操作或請求上的規範） |

工具包（1 個；給人用的，不是基礎操作或請求本身，別的實作可以自己寫一支）：

| 檔 | 系列 | 版號 | 需要 |
|---|---|---|---|
| [aos-cmd.md](aos-cmd.md) | aos指令 | 0.1.0 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0 |

已拿掉的（檔留著，裡面只寫拿掉了；拿掉前的全文看 git 歷史）：

| 檔 | 系列 | 最後一版 | 拿掉 |
|---|---|---|---|
| [user.md](user.md) | 使用者專區 | 0.2.2 | 2026-12-09，第 251 段（沒有使用者專區了，人類就當成一隻普通的 agent） |
| [tool-shell.md](tool-shell.md) | aoscall介面 | 0.2.0 | 2026-12-11，第 386、389 段（aoscall 拿掉；給人用的指令與只打一個字進的殼改成 aos指令） |

擴充（7 個，在 [ext/](ext/README.md)；eca-a2a 是 eca agent 的擴充（不是 eca 的必備，eca 檔頭沒列它），其他都是 agent 執行中的本體的擴充；aos-mcp 需要 tools-call，其他彼此不需要）：

| 檔 | 擴充 | 版號 | 需要 |
|---|---|---|---|
| [ext/goal.md](ext/goal.md) | goal | 0.2.0 | agent・執行中的本體 ≥ 0.4.0 |
| [ext/compact.md](ext/compact.md) | compact | 0.2.3 | agent・執行中的本體 ≥ 0.11.0、proc ≥ 0.2.0 |
| [ext/tools-call.md](ext/tools-call.md) | tools-call | 0.1.0 | agent・執行中的本體 ≥ 0.2.0、proc ≥ 0.2.0；在 agent・執行中的本體第5條加一個返回碼4，那條「其他非0」換成指3、4以外 |
| [ext/llm-self.md](ext/llm-self.md) | llm-self | 0.3.0 | agent・執行中的本體 ≥ 0.2.0、kernel ≥ 0.2.0 |
| [ext/as-kernel.md](ext/as-kernel.md) | as-kernel（X這一級的kernel領域，不算agent的擴充） | 0.3.0 | 請求規範 ≥ 0.1.0、擴充通用規範 ≥ 0.10.0、agent・執行中的本體 ≥ 0.3.0、kernel ≥ 0.2.0、proc ≥ 0.2.0；在agent・執行中的本體第21、53條的停與再起順序裡各加一步 |
| [ext/aos-mcp.md](ext/aos-mcp.md) | aos-mcp | 0.1.1 | agent・執行中的本體 ≥ 0.2.0、擴充tools-call ≥ 0.1.0 |
| [ext/eca-a2a.md](ext/eca-a2a.md) | eca-a2a | 0.4.0 | eca agent ≥ 0.16.0、agent・執行中的本體 ≥ 0.2.0、llm介面 ≥ 0.3.0；在eca 第6條「畫面開著時，llm那條路直接擋掉」前面加一步（先投進畫面，投不進去才擋） |

每個檔的出處在 [map/](map/README.md)，檔名同名；擴充 goal、compact、tools-call、as-kernel 的併在 `map/agent.md`（它是入口，內容照條號分在 `map/agent/` 四檔，這四個擴充在 `map/agent/04-出處-擴充.md`），其他擴充的叫 `map/ext-<短名字>.md`。

## 誰需要誰

箭頭左邊是被需要的。一行一個檔，左邊就是那個檔頭「需要」列的全部。

```
基礎通用規範 ← tooldef
基礎通用規範、proc ← 請求規範
基礎通用規範、請求規範 ← 介面通用規範、擴充通用規範
基礎通用規範、請求規範、kernel、agent・原始碼 ← proc
基礎通用規範、請求規範、proc ← kernel
基礎通用規範、擴充通用規範、kernel、tooldef、agent 本體主線 ← agent・原始碼
基礎通用規範、proc ← hook介面
基礎通用規範、請求規範、tooldef ← llm介面
基礎通用規範、請求規範、擴充通用規範、proc、kernel、tooldef、hook介面、llm介面、agent・原始碼、timer、mail ← agent 本體主線
agent 本體主線 ← 擴充 goal
agent 本體主線、kernel ← 擴充 llm-self
agent 本體主線、proc ← 擴充 compact、tools-call
請求規範、擴充通用規範、agent 本體主線、kernel、proc ← as-kernel（X這一級的kernel領域）
agent 本體主線、擴充 tools-call ← 擴充 aos-mcp（除了這行，擴充彼此不需要）
eca、agent 本體主線、llm介面 ← 擴充 eca-a2a
基礎通用規範、請求規範、proc、agent 本體主線、kernel、hook介面 ← timer（子領域）
基礎通用規範、proc、agent 本體主線、kernel ← mail
基礎通用規範、請求規範、擴充通用規範、agent 本體主線、llm介面＋擴充 goal、compact、tools-call、llm-self、aos-mcp ← eca
基礎通用規範、請求規範、proc、hook介面 ← webchat介面
基礎通用規範、請求規範、擴充通用規範、agent 本體主線、proc、llm介面、webchat介面＋擴充 compact、llm-self ← wca
基礎通用規範、請求規範、proc、hook介面、llm介面、kernel ← llm kernel
基礎通用規範、請求規範、介面通用規範、擴充通用規範、proc、kernel ← 介面檢查程式
kernel、tooldef ← 安裝佈局
基礎通用規範、請求規範 ← aos指令（工具包）
```

有幾對是互相需要的：請求規範與 proc、proc 與 kernel、agent 本體主線與 agent・原始碼、agent 本體主線與 timer、agent 本體主線與 mail（另外 proc → agent・原始碼 → kernel → proc 繞成一圈）。這是照條文實際用到的照實列的，沒有為了不成圈而少列（使用者第 214 段第 1 題）。「需要」只列條文裡直接用到的；只是舉例、拿來比、提醒、說明出處的引用不列，每個檔列了誰、沒列誰各因為哪一條，在 `map/` 那個檔的「檔頭的需要」一節。

## 跟 UA 的關係

[UA](../../user-advice/20261207-aos呼叫格式.md)（`proto9/user-advice/20261207-aos呼叫格式.md`）是這批全文的來源，已凍結（到第 215 段），整份不再改。UA 裡的舊號碼（`v0.1.x`）只指 UA，不照新的版號規則解讀。

之後的原話記在 [../aos-原話.md](../aos-原話.md)，段號從第 216 段接下去。一句話讓哪一條怎麼改了，記在原話檔那段後面的「→」與 commit 訊息。

## tag

一個 tag 指這夾（連同基礎通用規範）某一刻的一整組版本；實作用它說自己照的是哪一組（基礎通用規範・版本號第5條）。

| tag | 日期 | 那時各檔的版號 | 說明 |
|---|---|---|---|
| `spec-1208` | 2026-12-08 | 基礎通用規範 0.1.0；主線：kernel 0.2.0、proc 0.2.0、agent・原始碼 0.2.0、agent・執行中的本體 0.2.0、timer 0.2.0、mail 0.2.0、tooldef 0.2.0、hook介面 0.1.0、llm介面 0.1.0、eca agent 0.2.0、使用者專區 0.2.0、llm kernel 0.2.0、介面通用規範 0.3.0、介面檢查程式 0.2.0、安裝佈局 0.2.0；擴充：goal 0.1.0、compact 0.1.0、tools-call 0.1.0、llm-self 0.1.0 | 第一個 tag |
| `spec-1209` | 2026-12-09 | 基礎通用規範 0.4.0；主線：kernel 0.3.1、proc 0.4.1、agent・原始碼 0.2.1、agent・執行中的本體 0.4.1、timer 0.2.1、mail 0.3.0、tooldef 0.4.0、hook介面 0.1.0、llm介面 0.1.1、eca agent 0.6.0、llm kernel 0.3.2、介面通用規範 0.3.0、介面檢查程式 0.2.1、安裝佈局 0.3.0；擴充：goal 0.2.0、compact 0.2.0、tools-call 0.1.0、llm-self 0.1.0、as-kernel 0.1.0、aos-mcp 0.1.0、eca-a2a 0.3.1；使用者專區已拿掉（最後一版 0.2.2） | 第二個 tag（拆檔前打的） |

## 還沒定的放哪

還在談、還沒定的（想法草稿、題目、提案）照舊放 `thinking/`；使用者定了才寫進這夾。這夾裡不放【擬】的整檔。
