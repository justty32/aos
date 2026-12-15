這夾（iface）是 aos 各領域規範現在的全文：這夾本身是領域 aos，底下分子領域，擴充放在各子領域的夾裡；一個介面一夾，每一條的出處在那個介面的夾裡的 `map.md`（agent 的大了，是 `agent/map/`）；裝好的樹裡在 `$AOS_HOME/iface/`（不帶出處）。

← [proto9](../README.md)｜原話：[../spec/](../spec/README.md)

## 規矩

版號與擴充的規則看 [aos 基礎通用規範](other/base/README.md) 的「三、通則：版本號」。這夾自己的規矩：

- 每個檔只放現在的全文與來源段號。以前的樣子、改了什麼，看 git 歷史與 tag，這夾裡不記（只有 `map/history/` 例外：12-12 從 `map/` 搬去的舊對照表，凍結、不再更新）。
- 改條文的那個 commit 連檔頭的版號一起升；拆成分件的系列，版號在入口，改分件時同一個 commit 升入口的版號。commit 訊息寫依據：深聊寫原話段號；決策寫「使用者 MM-DD」並照抄他那句話。
- 條號不重排；拿掉的條留空號（寫「（已拿掉）」），新的條加在後面。
- 出處表（各夾的 `map.md`，大了是 `map/`）只放出處（每一條出自 UA 哪版哪條或原話第幾段、檔頭「需要」列了誰各因為哪一條）與還開著的拿不準；每份以現行條號為鍵，固定四節（現行版本／每條的出處／還開著的／歷史）。新加一條，在那個檔的「每條的出處」加一列；改既有的條，也可以在那裡加一列，記這次依據的原話段號或「使用者 MM-DD」（他的原話與頂層的讀法分開寫），但不記哪天改了什麼這種過程（使用者第 341 段（12-10）選甲）。拿不準的他裁了，就把那一項刪掉。出處表不記各版改了什麼、字動了哪些。
- 使用者的話只放兩處：深聊逐字在 [../spec/aos-原話/](../spec/aos-原話/README.md)，決策與指令在 [../spec/aos-濃縮版原話/](../spec/aos-濃縮版原話/README.md) 各階段的總結；規範檔與出處表不抄他的原文，只寫段號或「使用者 MM-DD「關鍵字」」。
- 引用：系列名英文結尾的空一格（例如「mail 第4條」），中文結尾的不空（例如「agent・執行中的本體第14條」「hook介面第3條」）；指基礎操作寫「基礎通用規範・操作第N條」，指請求寫「請求規範第N條」，指 aos 指令寫「aos指令第N條」；指整個系列寫「<系列>規範」（例如「timer規範」）；同一系列好幾條，系列名只寫一次（例如「proc 第11、14條」）。
- 擴充的短名字只用英文小寫、數字、`-`，整個 iface 夾裡不重複（檔名就是代號，出處表與 speccheck 都拿它認）；取名前先看下面的一覽。
- 有夾就不另放同名的 `.md`：子領域（與子領域的子領域）有夾的，主文就是夾裡的 `README.md`（`agent/README.md`），不再是夾旁邊的 `agent.md`（使用者 12-14 第 696、697 段）。`<名>/` 裡 `0N-` 開頭、沒有自己檔頭的，是那夾 `README.md` 的分件；有自己檔頭的，是子領域或擴充；`map.md` 是出處表，兩樣都不是。

## 一個介面一夾

12-15 起整夾照這套擺（使用者 12-15「xxx/和xxx.md應該要合併。然後一些散亂的小的，也都盡量整合成other/或啥的」）。tooldef 是第一個放了 `.exec` 的：檢查器同時是一支工具，`aos exec ./other/tooldef ./other/tooldef` 自己量自己答 `ok`；用順了再升成一份介面規範，那時 speccheck 就是它的檢查器（使用者 12-14 晚對界面結構六題「都按照推薦。」，設計在 `thinking/2026-12/14/界面結構-1214/`）。

- 一個介面先是一個檔 `<名>.md`：它的概念，同時是最簡單的規範。變大照上面「有夾就不另放同名的 `.md`」變成 `<名>/README.md`；夾裡長出會跑的東西時，文字不大也變夾。有自己出處表的介面一律是夾；沒有的（goal、compact、tools-call、as-kernel）照舊一個檔，出處併在 `agent/map/`。已拿掉的不算介面，不開夾；拿掉的依據寫在 [other/README.md](other/README.md)。
- 夾裡的位子只用現成的名字：

  | 位子 | 放什麼 |
  |---|---|
  | `README.md` | 入口，一定有：第一行一句話並寫明這夾現在有哪幾樣（概念、規範（文字）、檢查器、實作、出處）；檔頭的版號與需要；概念（是什麼、為什麼）；條文或分件表 |
  | `0N-….md` | `README.md` 的分件（沒有自己的檔頭） |
  | `map.md` | 這個介面的出處，固定四節（見上面「規矩」）；大了照 STRUCTURE 變成 `map/`（`README.md`＋分件），例如 `agent/map/` |
  | `.exec` | 跑它。只有規範時放檢查器：`<夾> <target>`，答法照介面通用規範第1條；一支程式同時是規範與基礎實作時也放這 |
  | `.iface` | `.exec` 放了實作時，檢查器放這（介面通用規範第4條本來就先找它） |
  | `.aosm` | 上面幾樣不在這些位置時才寫，平常不放；也不放 `meta.json` |
  | `<子介面>/`、`<子介面>.md` | 子領域、擴充，各自照這套再長 |

- 走到哪一步看得出來：有文字＝概念；帶一個 target 去跑會照約定答＝規範（會跑的）；夾裡的規範量夾裡的實作答 `ok`＝實作。「實作」這一步這版只要求靜的（工具、原始碼夾）；kernel、agent 這種要先起一隻才量得了的是測試，還沒有約定。
- 文字與檢查器都在時：全文以文字為準；檢查器答 `ok` 只代表「不改東西就量得到的部分合」（介面檢查程式第5條）；兩邊對不上，算這個介面自己的錯。
- 實作小的（一支程式、幾個檔）住夾裡；大的（kernel、agent）留在夾外，`.exec` 用連結指過去。有實作、沒檢查器的夾，不要只放 `.exec`：介面通用規範第4條找不到 `.iface` 就拿 `.exec` 當檢查器。
- 這種夾是放東西的，不是介面通用規範第5條拿去比佈局的那種夾。沒有 `.exec`、`.iface` 的夾不要拿去量 target（會被當成「target 也要有 README.md」）。要用示範資料夾寫規範時，示範的那棵放在夾裡的一個子夾。
- 出處表都在各介面的夾裡；頂層 `map/` 只剩凍結的 `history/`，不搬，裝的時候不裝。

## 檔案一覽

使用者對這夾說的話（UA 凍結之後的原話，第 216 段起）記在 [../spec/aos-原話/](../spec/aos-原話/README.md)（12-14 晚起只收深聊）；他定了什麼、叫做了什麼，在 [../spec/aos-濃縮版原話/](../spec/aos-濃縮版原話/README.md) 各階段的總結。

基礎操作沒有自己的檔：它在 [base/](other/base/README.md)（aos 基礎通用規範）的「二、通則：基礎操作」，所有領域都要守。請求有自己的夾 [other/req/](other/req/README.md)（請求規範，舊的「二、通則：呼叫」搬過去，條號沿用），不是所有領域都要守：條文用到請求的，檔頭才列它。

介面通用規範以本夾的 [other/iface/](other/iface/README.md) 為準；舊的細則 [iface.md](../../archive/spec/iface.md) 12-10 照使用者第 342 段④丙整份進了 `proto9/archive/spec/`，不算規定（舊的 [obey.md](../../archive/spec/obey.md) 已進 `proto9/archive/spec/`）；規定以本夾為準。

分三層（使用者第 683 段「領域/子領域/擴充」，例 `aos/agent/goal`）：

- **第一層＝領域 aos**：就是這夾。全領域共用的通用規範屬於這一層（放在 `other/`）。
- **第二層＝子領域**：檔頭寫「領域爲X」的各成一個（kernel、agent、eca、wca、webchat、llm、iface），proc 是每個東西的底，也算一個（iface、proc 住在 `other/`）。有夾的子領域，主文是夾裡的 `<名>/README.md`，同一夾放它的分件與第三層（12-14 晚改：原本主文是夾旁邊的 `<名>.md`，第 696、697 段「有資料夾，就不需要.md了」）。
- **第三層＝子領域底下的**：擴充（goal、compact…）與子領域的子領域（timer、mail），兩者在概念上是同一種東西（第 420 段）。第三層有分件的（mail、llm-kernel、iface-check）也一樣是 `<名>/README.md`＋同夾的分件。

分三層是條文裡的關係（檔頭「領域爲X」；擴充住在它擴充的那個夾）。夾只分兩塊：第一層是節點會符合的介面（agent、eca、kernel、llm、wca、webchat），其餘的——通用規範、proc、aos指令、安裝佈局、兩份已拿掉的——收在 `other/`（使用者 12-15「盡量整合成other/或啥的」「對，盡量整合」）。`other/` 本身不是介面、沒有檔頭。

```
iface/  agent/    agent-src/  timer/  mail/  llm-self/  aos-mcp/  goal  compact  tools-call  map/
        eca/      eca-a2a/
        kernel/   as-kernel
        llm/      llm-kernel/
        wca/  webchat/
        other/    base/  iface/（iface-check/）  req/  ext-common/  hook/  tooldef/  proc/  aos-cmd/  home/  user  tool-shell
        map/      history/（凍結，不裝）
```

具名擴充是不需要納入主線的東西：一個擴充一個檔，有短名字與自己的版號，檔頭寫需要哪個系列幾版以上、換掉主線的哪一句，放在它擴充的那個子領域的夾裡。一個跑著的東西每一級實際帶了哪幾個、怎麼看、怎麼當場帶上與拿掉、原始碼夾裡怎麼寫，看[擴充通用規範](other/ext-common/README.md)；agent的見[agent・原始碼第7條](agent/agent-src/README.md)，eca的（eca-a2a）見[eca 第11條](eca/README.md)，wca的（這版還沒有）見[wca 第17條](wca/README.md)。as-kernel 是X這一級多帶的kernel領域，不算agent的擴充（第 314 段），放在 `kernel/`。

基礎通用規範：

| 檔 | 系列 | 版號 | 需要 |
|---|---|---|---|
| [other/base/](other/base/README.md) | aos 基礎通用規範 | 0.6.0 | 不需要別人（所有領域都要遵守的一整份，只分版本、不拆擴充） |

通用規範與介面（4 個；好幾個子領域都要，屬於 aos 這一層、住在 `other/`；iface、llm 的主文也是，列在下面它們的子領域）：

| 檔 | 系列 | 版號 | 需要 |
|---|---|---|---|
| [other/req/](other/req/README.md) | 請求規範 | 0.2.0 | 基礎通用規範 ≥ 0.6.0、proc ≥ 0.2.0（承襲自基礎通用規範 0.4.1 的二、通則：呼叫） |
| [other/ext-common/](other/ext-common/README.md) | 擴充通用規範 | 0.11.1 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0 |
| [other/tooldef/](other/tooldef/README.md) | tooldef | 0.5.0 | 基礎通用規範 ≥ 0.5.0 |
| [other/hook/](other/hook/README.md) | hook介面 | 0.2.0 | 基礎通用規範 ≥ 0.5.0、proc ≥ 0.2.0 |

子領域（主文在前，底下的子領域、擴充跟在後面，路徑看第一欄）：

| 檔 | 系列 | 版號 | 需要 |
|---|---|---|---|
| [other/proc/](other/proc/README.md) | proc | 0.7.0 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、kernel ≥ 0.11.0、agent・原始碼 ≥ 0.2.0 |
| [kernel/](kernel/README.md) | kernel | 0.12.0 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、proc ≥ 0.2.0 |
| [kernel/as-kernel.md](kernel/as-kernel.md) | as-kernel（X這一級的kernel領域，不算agent的擴充） | 0.3.1 | 請求規範 ≥ 0.1.0、擴充通用規範 ≥ 0.10.0、agent・執行中的本體 ≥ 0.3.0、kernel ≥ 0.11.0、proc ≥ 0.2.0；在agent・執行中的本體第21、53條的停與再起順序裡各加一步 |
| [agent/](agent/README.md) | agent・執行中的本體 | 0.12.0 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、擴充通用規範 ≥ 0.10.0、proc ≥ 0.2.0、kernel ≥ 0.2.0、tooldef ≥ 0.2.0、hook介面 ≥ 0.1.0、llm介面 ≥ 0.3.0、agent・原始碼 ≥ 0.6.0、timer ≥ 0.2.0、mail ≥ 0.5.0 |
| [agent/agent-src/](agent/agent-src/README.md) | agent・原始碼 | 0.6.1 | 基礎通用規範 ≥ 0.5.0、擴充通用規範 ≥ 0.11.0、kernel ≥ 0.2.0、tooldef ≥ 0.2.0、agent・執行中的本體 ≥ 0.2.0 |
| [agent/timer/](agent/timer/README.md) | agent 的子領域 timer | 0.3.0 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、proc ≥ 0.2.0、agent・執行中的本體 ≥ 0.2.0、kernel ≥ 0.2.0、hook介面 ≥ 0.1.0 |
| [agent/mail/](agent/mail/README.md) | mail（agent 的子領域） | 0.7.0 | 基礎通用規範 ≥ 0.5.0、proc ≥ 0.2.0、agent・執行中的本體 ≥ 0.7.0、kernel ≥ 0.2.0 |
| [agent/goal.md](agent/goal.md) | 擴充 goal | 0.2.0 | agent・執行中的本體 ≥ 0.4.0 |
| [agent/compact.md](agent/compact.md) | 擴充 compact | 0.2.3 | agent・執行中的本體 ≥ 0.11.0、proc ≥ 0.2.0 |
| [agent/tools-call.md](agent/tools-call.md) | 擴充 tools-call | 0.1.0 | agent・執行中的本體 ≥ 0.2.0、proc ≥ 0.2.0；在 agent・執行中的本體第5條加一個返回碼4，那條「其他非0」換成指3、4以外 |
| [agent/llm-self/](agent/llm-self/README.md) | 擴充 llm-self | 0.3.0 | agent・執行中的本體 ≥ 0.2.0、kernel ≥ 0.2.0 |
| [agent/aos-mcp/](agent/aos-mcp/README.md) | 擴充 aos-mcp | 0.1.1 | agent・執行中的本體 ≥ 0.2.0、擴充tools-call ≥ 0.1.0 |
| [eca/](eca/README.md) | eca agent | 0.20.1 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、擴充通用規範 ≥ 0.11.0、agent・執行中的本體 ≥ 0.12.0、llm介面 ≥ 0.3.0；擴充 goal、compact、tools-call、llm-self、aos-mcp 各 ≥ 0.1.0 |
| [eca/eca-a2a/](eca/eca-a2a/README.md) | 擴充 eca-a2a（eca agent 的擴充，不是 eca 的必備，eca 檔頭沒列它） | 0.4.0 | eca agent ≥ 0.16.0、agent・執行中的本體 ≥ 0.2.0、llm介面 ≥ 0.3.0；在eca 第6條「畫面開著時，llm那條路直接擋掉」前面加一步（先投進畫面，投不進去才擋） |
| [wca/](wca/README.md) | wca agent | 0.4.0 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、擴充通用規範 ≥ 0.11.0、agent・執行中的本體 ≥ 0.2.0、proc ≥ 0.2.0、llm介面 ≥ 0.3.0、webchat介面 ≥ 0.2.0；擴充 compact、llm-self 各 ≥ 0.1.0 |
| [webchat/](webchat/README.md) | webchat介面 | 0.2.0 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、proc ≥ 0.2.0、hook介面 ≥ 0.1.0 |
| [llm/](llm/README.md) | llm介面 | 0.3.0 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、tooldef ≥ 0.2.0 |
| [llm/llm-kernel/](llm/llm-kernel/README.md) | llm kernel | 0.5.0 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、proc ≥ 0.2.0、hook介面 ≥ 0.1.0、llm介面 ≥ 0.3.0、kernel ≥ 0.2.0 |
| [other/iface/](other/iface/README.md) | 介面通用規範 | 0.3.2 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0 |
| [other/iface/iface-check/](other/iface/iface-check/README.md) | 介面檢查程式 | 0.4.0 | 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、介面通用規範 ≥ 0.3.0、擴充通用規範 ≥ 0.6.0、proc ≥ 0.2.0、kernel ≥ 0.2.0 |

擴充 7 個裡，aos-mcp 需要 tools-call，其他彼此不需要。

不屬於哪個子領域的：

| 檔 | 系列 | 版號 | 需要 |
|---|---|---|---|
| [other/home/](other/home/README.md) | 安裝佈局（$AOS_HOME） | 0.4.0 | kernel ≥ 0.2.0、tooldef ≥ 0.2.0（不是基礎操作或請求上的規範） |

工具包（1 個；給人用的，不是基礎操作或請求本身，別的實作可以自己寫一支）：

| 檔 | 系列 | 版號 | 需要 |
|---|---|---|---|
| [other/aos-cmd/](other/aos-cmd/README.md) | aos指令 | 0.2.0 | 基礎通用規範 ≥ 0.6.0、請求規範 ≥ 0.2.0 |

已拿掉的（檔留著，裡面只寫拿掉了；拿掉前的全文看 git 歷史）：

| 檔 | 系列 | 最後一版 | 拿掉 |
|---|---|---|---|
| [other/user.md](other/user.md) | 使用者專區 | 0.2.2 | 2026-12-09，第 251 段（沒有使用者專區了，人類就當成一隻普通的 agent） |
| [other/tool-shell.md](other/tool-shell.md) | aoscall介面 | 0.2.0 | 2026-12-11，第 386、389 段（aoscall 拿掉；給人用的指令與只打一個字進的殼改成 aos指令） |

每一份的出處在它自己夾裡的 `map.md`（12-15 起，見「一個介面一夾」）；agent 的大了，是 [agent/map/](agent/map/README.md)（照條號分在同夾四檔），擴充 goal、compact、tools-call、as-kernel 沒有自己的夾，出處併在 `agent/map/04-出處-擴充.md`；user、tool-shell 已拿掉，依據在 [other/README.md](other/README.md)。頂層 [map/](map/README.md) 只剩凍結的 `history/`。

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

有幾對是互相需要的：請求規範與 proc、proc 與 kernel、agent 本體主線與 agent・原始碼、agent 本體主線與 timer、agent 本體主線與 mail（另外 proc → agent・原始碼 → kernel → proc 繞成一圈）。這是照條文實際用到的照實列的，沒有為了不成圈而少列（使用者第 214 段第 1 題）。「需要」只列條文裡直接用到的；只是舉例、拿來比、提醒、說明出處的引用不列，每個檔列了誰、沒列誰各因為哪一條，在那個介面的出處表（`map.md`）的「檔頭的需要」一節。

## 跟 UA 的關係

[UA](../user-advice/20261207-aos呼叫格式.md)（`proto9/user-advice/20261207-aos呼叫格式.md`）是這批全文的來源，已凍結（到第 215 段），整份不再改。UA 裡的舊號碼（`v0.1.x`）只指 UA，不照新的版號規則解讀。

之後的原話記在 [../spec/aos-原話/](../spec/aos-原話/README.md)，段號從第 216 段接下去。一句話讓哪一條怎麼改了：深聊記在原話檔那段後面的「→」與 commit 訊息；決策寫進 commit 訊息（照抄他的話），收工時進濃縮版那一則總結。

## tag

一個 tag 指這夾（連同基礎通用規範）某一刻的一整組版本；實作用它說自己照的是哪一組（基礎通用規範・版本號第5條）。

| tag | 日期 | 那時各檔的版號 | 說明 |
|---|---|---|---|
| `spec-1208` | 2026-12-08 | 基礎通用規範 0.1.0；主線：kernel 0.2.0、proc 0.2.0、agent・原始碼 0.2.0、agent・執行中的本體 0.2.0、timer 0.2.0、mail 0.2.0、tooldef 0.2.0、hook介面 0.1.0、llm介面 0.1.0、eca agent 0.2.0、使用者專區 0.2.0、llm kernel 0.2.0、介面通用規範 0.3.0、介面檢查程式 0.2.0、安裝佈局 0.2.0；擴充：goal 0.1.0、compact 0.1.0、tools-call 0.1.0、llm-self 0.1.0 | 第一個 tag |
| `spec-1209` | 2026-12-09 | 基礎通用規範 0.4.0；主線：kernel 0.3.1、proc 0.4.1、agent・原始碼 0.2.1、agent・執行中的本體 0.4.1、timer 0.2.1、mail 0.3.0、tooldef 0.4.0、hook介面 0.1.0、llm介面 0.1.1、eca agent 0.6.0、llm kernel 0.3.2、介面通用規範 0.3.0、介面檢查程式 0.2.1、安裝佈局 0.3.0；擴充：goal 0.2.0、compact 0.2.0、tools-call 0.1.0、llm-self 0.1.0、as-kernel 0.1.0、aos-mcp 0.1.0、eca-a2a 0.3.1；使用者專區已拿掉（最後一版 0.2.2） | 第二個 tag（拆檔前打的） |

## 還沒定的放哪

還在談、還沒定的（想法草稿、題目、提案）照舊放 `thinking/`；使用者定了才寫進這夾。這夾裡不放【擬】的整檔。
