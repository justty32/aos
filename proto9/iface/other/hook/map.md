這份是 [hook.md](README.md) 的出處：以現行條號為鍵，每一條出自 UA 哪版哪條或原話第幾段、檔頭的需要、還開著的拿不準。以前照 UA 版號與切檔前舊條號排的對照表在 [history/hook.md](../../map/history/hook.md)。

## 現行版本

版號與「需要」只寫在 [hook.md](README.md) 的檔頭，這裡不抄。

## 每條的出處

UA＝[proto9/user-advice/20261207-aos呼叫格式.md](../../../user-advice/20261207-aos呼叫格式.md) 條文區。hook.md 是從 UA 的 agent 本體與 llm kernel 兩邊各切出來合成的；一句從兩邊來的，兩邊都列。「UA 本體 v0.1.x」「UA llm kernel v0.1.x」是 UA 裡的舊版號，只指 UA；本體那幾版現在在 agent・執行中的本體哪一條，看 [map/agent.md](../../agent/map/README.md)。歷史裡的「agent舊第N條」「llm舊…」是切檔前（commit `8c4f3e70d`、`a25d00cef` 那時）的 agent.md、llm-kernel.md 的條號，這裡都改寫成 UA 版號。沒進 hook.md、留在 agent 與 llm kernel 的句子，看歷史的「留在各領域的」表。「拿不準第 N 項」指下面「還開著的」。

| 條 | 出處 |
|---|---|
| 檔頭 | 新寫。版號照「新系列從 0.1.0 起」；需要 proc 是因為第12條的警告進 log 要照 proc（拿不準第 2 項）。「承繼基礎通用規範・操作的exec」：第 386 段（跑對方的 .exec 是自己的一部分、寫 .sock 是發請求，兩者分開）、第 394 段③乙（agent 登記的 hook 一律只跑程式；要發請求就登記一支會發請求的程式）。寫法是頂層的讀法（p9-root-1211 設計 2.6 hook介面） |
| 第1條 | 第1行（hook：某件事發生時，去跑一支程式…事件內容JSON走stdin）：agent 那邊 UA 本體 v0.1.5（hook）第1行；llm kernel 那邊 UA llm kernel v0.1.3 開頭第1句。原字照 agent（「去呼叫一個東西。照呼叫格式呼叫」）；llm 那句沒有「照呼叫格式呼叫」，但它寫「hook照agent規範v0.1.5」。「去跑一支程式（基礎通用規範・操作第2條的exec）」：第 386 段、第 394 段③乙，同檔頭。<br>第2行（AOS_HOOK_EVENT）：UA 本體 v0.1.5 第3行；UA llm kernel v0.1.3 開頭第1句後半。括號「（內建事件與emit發的都帶）」講 emit，留在 agent 第19條 |
| 第2條 | 哪個領域採用…被擋之後怎樣；代稱 R、D：agent 那邊沒有；llm kernel 那邊 UA llm kernel v0.1.3 開頭第1句「只是掛在L的llm領域」。調度者任務書要寫明的那層關係；代稱 R、D 與兩個例子是 AI 取的 |
| 第3條 | 事件 id 的規則：UA 本體 v0.1.5 第4行；llm kernel 那邊沒點名（只寫「照agent v0.1.5」）。切法第 210 段列在「進 hook 介面」 |
| 第4條 | 第1行（add、名字取自target的檔名、撞名就失敗、--name、記路徑不複製）：UA 本體 v0.1.5「X agent hook <事件> add」那行；UA llm kernel v0.1.3 開頭第2、3行。llm 點名照的：寫法、名字取自target的檔名、撞名就失敗、記路徑不複製；「--name」沒點名。<br>第2行（<target>只收絕對路徑）：UA 本體 v0.1.5；UA llm kernel v0.1.3 開頭第3行「<target>只收絕對路徑」。原字照 agent。<br>第3行（<target>是要跑的程式…要發請求的，登記一支會發請求的小殼）：第 394 段③乙；小殼的寫法是設計定的（p9-root-1211 設計 5.4） |
| 第5條 | rm：UA 本體 v0.1.5；UA llm kernel v0.1.3 開頭第2行 |
| 第6條 | <事件> ls：UA 本體 v0.1.5；UA llm kernel v0.1.3 開頭第2行；輸出「照agent v0.1.5」 |
| 第7條 | hook ls（所以事件不能叫ls）：UA 本體 v0.1.5；UA llm kernel v0.1.3 開頭第2行「L llm hook ls [-a]」；輸出「照agent v0.1.5」 |
| 第8條 | 第1行（不加-b：只通知）：UA 本體 v0.1.5「不加-b」那行；UA llm kernel v0.1.3 第2條第4行。兩邊同一句，「agent」「L」改成R。<br>第2行（只通知的hook有順序；逾時預設60秒）：UA 本體 v0.1.5「只通知的hook有順序」那行；llm kernel 只點名「逾時預設60秒」。排成一列、照順序，llm kernel 沒點名 |
| 第9條 | 第1行（加-b：等它跑完、非0就擋、只能掛在before_開頭的事件上、逾時60秒）：UA 本體 v0.1.5「加-b」那行；UA llm kernel v0.1.3 第2條第1行；逾時60秒在 llm kernel v0.1.3 開頭第3行。原字照 agent。「只能掛在before_開頭的事件上」llm 沒寫，它只有 before_call 一個事件，碰不到。<br>第2行（-b返回碼0時stdout不看，改不到；領域的規範另寫了要看的除外）：UA 本體 v0.1.14 第2條最後一行「別的before_事件…照v0.1.5：-b返回碼0時stdout不看，改不到」；UA llm kernel v0.1.3 第2條第2行「返回碼0時stdout不看」。後半「領域的規範另寫了要看的除外」是 AI 接的（拿不準第 3 項） |
| 第10條 | 同一個事件上好幾支-b：UA 本體 v0.1.14 第2條「同一個事件上好幾支-b」那行，拿掉中間講 "args" 的半句；UA llm kernel v0.1.3 第2條第3行，字一樣。「後一支拿到的 "args" 是前一支改過的」留在 agent 第22條 |
| 第11條 | 被擋下時，hook的stdout當理由：UA 本體 v0.1.5 最後一行前半；UA llm kernel v0.1.3 第2條第1行「stdout當理由」。後半（擋工具、擋收話、擋問模型各怎樣）留在 agent 第19條 |
| 第12條 | 第1行（hook叫不起來：放行，不算擋）：UA 本體 v0.1.20 第2條第1行；UA llm kernel v0.1.4 第1行。<br>第2行（叫不起來＝根本沒跑起來）：UA 本體 v0.1.20 第2條；UA llm kernel v0.1.4「什麼算叫不起來…照agent v0.1.20第2條」。原本的第3行（可讀檔不當成印出內容那句）第 394 段之後拿掉，見下。<br>第3行（跑起來了、沒好好結束…照第9條算擋）：UA 本體 v0.1.20 第2條；UA llm kernel v0.1.4「什麼算跑了沒好好結束，照agent」；「第16條「hook自己當掉或逾時也算擋」照舊」。<br>第1～3行改寫（叫不起來的清單去掉 sock、.in與.out 與「sock連不上」；拿掉原第3行（可讀檔不當印出內容）；沒好好結束的清單拿掉「連上了卻沒收尾」）：第 394 段③乙（一律只跑程式，沒有 sock 那條路了）；照 p9-root-1211 設計 2.6 hook介面。<br>第4行（hook是發請求的小殼時，對方連不上或不收請求，算那支程式跑了而且失敗：-b的擋下）：第 394 段③乙；行為變化是匯總裁決 24 的註（以前直接登記 sock 時連不上算叫不起來、放行）；這一句的寫法是頂層定的（p9-root-1211 實作計劃定-26），使用者沒裁。<br>第5～7行（叫不起來時往自己的stderr印一行英文警告…例如兩行）：UA 本體 v0.1.20 第2條；UA llm kernel v0.1.4「L往自己的stderr印一行英文警告…例如」。兩個例子各取自一邊，原字。<br>第8行（好幾支-b：叫不起來的那支當成放行，接著跑下一支）：UA 本體 v0.1.20 第2條，拿掉「before_tool的那支當成沒改參數」（留在 agent 第25條）；UA llm kernel v0.1.4「好幾支-b：…後面那支照樣能擋」。<br>第9行（不帶-b的也記同一行警告）：UA 本體 v0.1.20 第2條；UA llm kernel v0.1.4「不帶-b的，叫不起來一樣不影響，也記同一行」 |
| 第13條 | 小節「一個物件同時是 agent 和 llm kernel」：不是 UA 條文區來的，使用者第 214 段補的一句 |

### 檔頭的需要

- 列了誰、因為哪一條：基礎通用規範（檔頭「承繼基礎通用規範・操作的exec」、第1條（操作第2條）、第4、12條（操作第5條找exec的metatable））；proc（第12條「照proc 第11、14條進 R/log」，見下面拿不準第 2 項）。
- 沒列的引用：第4、12條的「發請求的小殼」「exec aos req …」是舉例，請求規範、aos指令不列。agent、llm kernel（第2條「例如agent是 X agent hook …，llm kernel是 L llm hook …」、第9條「例如agent的before_tool能改參數」、第12條兩行例子、第13條講的情形）都是舉例或採用它的人，hook介面本身不需要它們。

## 還開著的

### 拿不準的

1. **系列名寫「hook介面」**：檔頭照任務書寫「aos hook介面」（當時 0.1.0），所以別的檔的「需要」寫「hook介面 ≥ 0.1.0」、引用寫「hook介面第N條」（任務書「需要」那句寫的是 `hook ≥ 0.1.0`，為了跟引用一致沒照那個寫）。要改成短的「hook」只是換字。
2. **檔頭「需要 proc ≥ 0.2.0」**：第12條的警告「照〔→proc：proc v0.1.4 第2、5條〕進 R/log」用到 proc 的 log；兩個採用它的領域（agent、llm kernel）本來都需要 proc。只寫 基礎通用規範 也說得通（把 log 那句當成「R是proc時」），這裡照引用到的列。
3. **「-b返回碼0時stdout不看」與 before_tool**：兩邊都有「返回碼0時stdout不看」（agent 是 v0.1.14 第2條講「別的before_事件照v0.1.5」，意思是 v0.1.5 本來就不看），所以放進第9條當共通的；agent 的 before_tool 另外看 stdout（agent.md 第22條）。為了讓 agent 第22條不跟第9條打架，第9條接了半句「領域的規範另寫了要看的除外（例如agent的before_tool能改參數）」——這半句是 AI 接的，不是哪一邊的原字。

## 歷史

以前的對照表（以切檔前的「agent舊第N條」「llm舊第N條」與 UA 版號為軸）與「留在各領域的（沒進 hook.md）」表，原文搬到 [history/hook.md](../../map/history/hook.md)，凍結不再更新。
