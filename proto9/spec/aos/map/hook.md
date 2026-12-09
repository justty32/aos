這份是 [hook.md](../hook.md) 的出處：UA 哪版哪條到新檔哪條、檔頭的需要、還開著的拿不準。

UA＝[proto9/user-advice/20261207-aos呼叫格式.md](../../../user-advice/20261207-aos呼叫格式.md) 條文區。

下面「agent舊第N條」「llm舊…」指切之前（commit `8c4f3e70d`、`a25d00cef` 那時）的 agent.md、llm-kernel.md。對應 UA：

- agent舊第19條＝本體 v0.1.5（hook，一版一條）；agent舊第20條＝本體 v0.1.6（emit）；agent舊第22條＝本體 v0.1.14 第2條；agent舊第25條＝本體 v0.1.20 第2條。
- llm舊 hook 節開頭（不編號）＝llm kernel v0.1.3 開頭一段；llm舊第16條＝llm kernel v0.1.3 第2條；llm舊第19條＝llm kernel v0.1.4。

## 對照表

一句從兩邊來的，兩邊都列。

| hook.md | 哪一句 | agent 那邊（UA） | llm kernel 那邊（UA） | 備註 |
|---|---|---|---|---|
| 檔頭 | aos hook介面 0.1.0（需要 基礎通用規範 ≥ 0.1.0、proc ≥ 0.2.0；承繼…） | — | — | 新寫。版號 0.1.0 照「新系列從 0.1.0 起」；需要 proc 是因為第12條的警告進 log 要照 proc（見拿不準第 2 項） |
| 第1條 第1行 | hook：某件事發生時，去呼叫一個東西。照呼叫格式呼叫，事件內容JSON走stdin。 | agent舊第19條第1行（本體 v0.1.5） | llm舊 hook 節開頭第1句（llm kernel v0.1.3 開頭） | 原字照 agent；llm 那句沒有「照呼叫格式呼叫」，但它寫「hook照agent規範v0.1.5」 |
| 第1條 第2行 | 叫hook時env多一個 AOS_HOOK_EVENT=這次的事件名，一支hook掛在好幾個事件上也分得出來。 | agent舊第19條第3行（本體 v0.1.5） | llm舊 hook 節開頭第1句後半（llm kernel v0.1.3 開頭） | 括號「（內建事件與emit發的都帶）」講 emit，留在 agent.md 第19條 |
| 第2條 | 哪個領域採用…被擋之後怎樣。／以下把…寫成R、…寫成D | — | llm舊 hook 節開頭第1句「只是掛在L的llm領域」 | 調度者任務書要寫明的那層關係；代稱 R、D 與兩個例子是 AI 取的 |
| 第3條 | 事件：一個id，只有英文、數字、底線、-，沒有空白；必須明確指定，沒有預設。 | agent舊第19條第4行（本體 v0.1.5） | 沒點名（只寫「照agent v0.1.5」） | 切法第 210 段列在「進 hook 介面」 |
| 第4條 第1行 | R D hook <事件> add …：掛上。名字取自target的檔名，同一個事件裡撞名就失敗（要換名用 --name N）。記的是路徑，不複製。 | agent舊第19條「X agent hook <事件> add」那行（本體 v0.1.5） | llm舊 hook 節開頭第2、3行（llm kernel v0.1.3 開頭） | llm 點名照的：寫法、名字取自target的檔名、撞名就失敗、記路徑不複製；「--name」沒點名 |
| 第4條 第2行 | <target>只收絕對路徑：… | agent舊第19條（本體 v0.1.5） | llm舊 hook 節開頭第3行「<target>只收絕對路徑」 | 原字照 agent |
| 第5條 | R D hook <事件> rm <名字> | agent舊第19條（本體 v0.1.5） | llm舊 hook 節開頭第2行 | |
| 第6條 | R D hook <事件> ls：一行一個（…） | agent舊第19條（本體 v0.1.5） | llm舊 hook 節開頭第2行；輸出「照agent v0.1.5」 | |
| 第7條 | R D hook ls：…所以事件不能叫ls。 | agent舊第19條（本體 v0.1.5） | llm舊 hook 節開頭第2行「L llm hook ls [-a]」；輸出「照agent v0.1.5」 | |
| 第8條 第1行 | 不加-b（--blockable）：只通知，不看它回什麼，R也不等它做完。 | agent舊第19條「不加-b」那行（本體 v0.1.5） | llm舊第16條第4行（llm kernel v0.1.3 第2條） | 兩邊同一句，「agent」「L」改成R |
| 第8條 第2行 | 只通知的hook有順序：同一個R的notify hook排成一列，…逾時一樣預設60秒、-t改，逾時就收掉、換下一個。 | agent舊第19條「只通知的hook有順序」那行（本體 v0.1.5） | 只點名「逾時預設60秒」 | 排成一列、照順序，llm kernel 沒點名 |
| 第9條 第1行 | 加-b（--blockable）：等它跑完；返回碼非0就不做那件事，hook自己當掉或逾時也算擋。只能掛在before_開頭的事件上。逾時預設60秒，用 -t S（--timeout S）改。 | agent舊第19條「加-b」那行（本體 v0.1.5） | llm舊第16條第1行（llm kernel v0.1.3 第2條）；逾時60秒在 llm舊開頭第3行 | 原字照 agent。「只能掛在before_開頭的事件上」llm 沒寫，它只有 before_call 一個事件，碰不到 |
| 第9條 第2行 | -b返回碼0時stdout不看，改不到；領域的規範另寫了要看的除外（例如agent的before_tool能改參數）。 | agent舊第22條最後一行「別的before_事件…照v0.1.5：-b返回碼0時stdout不看，改不到」（本體 v0.1.14 第2條） | llm舊第16條第2行「返回碼0時stdout不看」（llm kernel v0.1.3 第2條） | 後半「領域的規範另寫了要看的除外」是 AI 接的（見拿不準第 3 項） |
| 第10條 | 同一個事件上好幾支-b：照ls的順序一支接一支，任何一支擋下就停，後面的不跑。 | agent舊第22條「同一個事件上好幾支-b」那行（本體 v0.1.14 第2條），拿掉中間講 "args" 的半句 | llm舊第16條第3行（llm kernel v0.1.3 第2條），字一樣 | 「後一支拿到的 "args" 是前一支改過的」留在 agent.md 第22條 |
| 第11條 | 被擋下時，hook的stdout當理由。 | agent舊第19條最後一行前半（本體 v0.1.5） | llm舊第16條第1行「stdout當理由」 | 後半（擋工具、擋收話、擋問模型各怎樣）留在 agent.md 第19條 |
| 第12條 第1行 | hook叫不起來：…放行，不算擋。 | agent舊第25條第1行（本體 v0.1.20 第2條） | llm舊第19條第1行（llm kernel v0.1.4） | |
| 第12條 第2、3行 | 叫不起來＝根本沒跑起來：…／叫不動的普通檔… | agent舊第25條（本體 v0.1.20 第2條） | llm舊第19條「什麼算叫不起來…照agent v0.1.20第2條」 | |
| 第12條 第4行 | 跑起來了、沒好好結束…照第9條算擋… | agent舊第25條（本體 v0.1.20 第2條） | llm舊第19條「什麼算跑了沒好好結束，照agent」；「第16條「hook自己當掉或逾時也算擋」照舊」 | |
| 第12條 第5～7行 | 叫不起來時，R往自己的stderr印一行英文警告…例如（兩行） | agent舊第25條（本體 v0.1.20 第2條） | llm舊第19條「L往自己的stderr印一行英文警告…例如」（llm kernel v0.1.4） | 兩個例子各取自一邊，原字 |
| 第12條 第8行 | 同一個事件上好幾支-b：叫不起來的那支當成放行，照ls的順序接著跑下一支（第10條），後面那支照樣能擋。 | agent舊第25條（本體 v0.1.20 第2條），拿掉「before_tool的那支當成沒改參數」 | llm舊第19條「好幾支-b：…後面那支照樣能擋」 | 拿掉的半句留在 agent.md 第25條 |
| 第12條 第9行 | 不帶-b的（只通知）…也記同一行警告。 | agent舊第25條（本體 v0.1.20 第2條） | llm舊第19條「不帶-b的，叫不起來一樣不影響，也記同一行」 | |
| 第13條（小節「一個物件同時是 agent 和 llm kernel」） | 如果一個物件同時是agent和llm kernel，那他們用的是同個hook介面，撞名的風險必須自己承擔。 | — | — | 不是 UA 條文區來的：使用者第 214 段補的一句 |

### 留在各領域的（沒進 hook.md）

| 句子 | 留在哪 | UA |
|---|---|---|
| 事件JSON裡一定有 "agent"…工具被叫時不帶 | agent.md 第19條 | 本體 v0.1.5 |
| AOS_HOOK_EVENT「內建事件與emit發的都帶」 | agent.md 第19條 | 本體 v0.1.5 |
| 現有的八個事件 | agent.md 第19條 | 本體 v0.1.5 |
| before_開頭的事件名保留給內建、掛在不存在的before_事件上怎麼回 | agent.md 第19條 | 本體 v0.1.5（llm kernel 是「掛在before_call以外的事件上」，不一樣） |
| 能執行任意指令的工具…要擋就在before_tool掛-b | agent.md 第19條 | 本體 v0.1.5 |
| 被擋下時擋工具、擋收話、擋問模型各怎樣 | agent.md 第19條 | 本體 v0.1.5 |
| emit；「hook可以掛在任何事件id上，不必是現有的那八個」 | agent.md 第20條 | 本體 v0.1.6（llm kernel 寫明沒有 emit、掛在別的事件上回非0，不一樣） |
| before_tool 的 -b 能改參數（整條，除了第10條那半句） | agent.md 第22條 | 本體 v0.1.14 第2條 |
| before_tool 的 -b 叫不起來時當成沒改參數 | agent.md 第25條 | 本體 v0.1.20 第2條 |
| 掛的hook存在哪 | agent.md 第26條（存進本體）；llm-kernel.md hook 節開頭（存在 L/llm/ 底下） | 本體 v0.1.9；llm kernel v0.1.3 開頭 |
| before_call、事件JSON、沒有emit、掛在before_call以外回非0 | llm-kernel.md 第15條 | llm kernel v0.1.3 第1條 |
| L的hook只擋、不改參數 | llm-kernel.md 第16條 | llm kernel v0.1.3 第2條 |
| 被擋下回5、擋額度、放行的那次照常進隊伍記流水帳、後果 | llm-kernel.md 第17～19條 | llm kernel v0.1.3 第3、4條、v0.1.4 |

## 拿不準的

1. **系列名寫「hook介面」**：檔頭照任務書寫「aos hook介面 0.1.0」，所以別的檔的「需要」寫「hook介面 ≥ 0.1.0」、引用寫「hook介面第N條」（任務書「需要」那句寫的是 `hook ≥ 0.1.0`，為了跟引用一致沒照那個寫）。要改成短的「hook」只是換字。
2. **檔頭「需要 proc ≥ 0.2.0」**：第12條的警告「照〔→proc：proc v0.1.4 第2、5條〕進 R/log」用到 proc 的 log；兩個採用它的領域（agent、llm kernel）本來都需要 proc。只寫 基礎通用規範 也說得通（把 log 那句當成「R是proc時」），這裡照引用到的列。
3. **「-b返回碼0時stdout不看」與 before_tool**：兩邊都有「返回碼0時stdout不看」（agent 是 v0.1.14 第2條講「別的before_事件照v0.1.5」，意思是 v0.1.5 本來就不看），所以放進第9條當共通的；agent 的 before_tool 另外看 stdout（agent.md 第22條）。為了讓 agent 第22條不跟第9條打架，第9條接了半句「領域的規範另寫了要看的除外（例如agent的before_tool能改參數）」——這半句是 AI 接的，不是哪一邊的原字。

## 檔頭的需要

- 列了誰、因為哪一條：基礎通用規範（檔頭「承繼基礎通用規範的呼叫」、第1條「照呼叫格式呼叫」、第12條「不照基礎通用規範・呼叫第4條當成印出內容」）；proc（第12條「照proc 第11、14條進 R/log」，見上面拿不準第 2 項）。
- 沒列的引用：agent、llm kernel（第2條「例如agent是 X agent hook …，llm kernel是 L llm hook …」、第9條「例如agent的before_tool能改參數」、第12條兩行例子、第13條講的情形）都是舉例或採用它的人，hook介面本身不需要它們。
