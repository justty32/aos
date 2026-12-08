這份是 [hook.md](../hook.md)（aos hook介面 0.1.0）的對照表：每一條、每一句是從切之前的 agent.md、llm-kernel.md 哪一條來的（＝UA 哪版哪條）、字動了哪些、拿不準的。

UA＝[proto9/user-advice/20261207-aos呼叫格式.md](../../../user-advice/20261207-aos呼叫格式.md) 條文區。12-08 使用者第 209 段「把hook這塊獨立成一套新介面規範。」、第 210 段「好，就照這個切法」：兩邊共通的（hook 是什麼、事件 id 的規則、四個指令的寫法與輸出、掛的規矩、只通知的、加 -b 的、被擋時 stdout 當理由、叫不起來時放行）進這份；各領域自己的（有哪些事件與事件 JSON、被擋之後怎樣、before_tool 的 -b 能改參數、emit、hook 存在哪）留在 [agent.md](../agent.md)、[llm-kernel.md](../llm-kernel.md)。判斷原則：兩邊字面或意思一樣的進這份；只有一邊有、或兩邊不一樣的留在那一邊。

下面「agent舊第N條」「llm舊…」指切之前（commit `8c4f3e70d`、`a25d00cef` 那時）的 agent.md、llm-kernel.md。對應 UA：

- agent舊第19條＝本體 v0.1.5（hook，一版一條）；agent舊第20條＝本體 v0.1.6（emit）；agent舊第22條＝本體 v0.1.14 第2條；agent舊第25條＝本體 v0.1.20 第2條。
- llm舊 hook 節開頭（不編號）＝llm kernel v0.1.3 開頭一段；llm舊第16條＝llm kernel v0.1.3 第2條；llm舊第19條＝llm kernel v0.1.4。

切完之後 agent.md、llm-kernel.md 每一條都還留著自己的內容，兩份的條號都沒變（不必重排）；別的檔指到它們條號的地方不用跟著改。

## 對照表

一句從兩邊來的，兩邊都列。

| hook.md | 哪一句 | agent 那邊（UA） | llm kernel 那邊（UA） | 備註 |
|---|---|---|---|---|
| 檔頭 | aos hook介面 0.1.0（需要 基礎通用規範 ≥ 0.1.0、proc ≥ 0.2.0；承繼…） | — | — | 新寫。版號 0.1.0 照「新系列從 0.1.0 起」；需要 proc 是因為第12條的警告進 log 要照 proc（見拿不準第 2 項） |
| 第1條 第1行 | hook：某件事發生時，去呼叫一個東西。照呼叫格式呼叫，事件內容JSON走stdin。 | agent舊第19條第1行（本體 v0.1.5） | llm舊 hook 節開頭第1句（llm kernel v0.1.3 開頭） | 原字照 agent；llm 那句沒有「照呼叫格式呼叫」，但它寫「hook照agent規範v0.1.5」 |
| 第1條 第2行 | 叫hook時env多一個 AOS_HOOK_EVENT=這次的事件名，一支hook掛在好幾個事件上也分得出來。 | agent舊第19條第3行（本體 v0.1.5） | llm舊 hook 節開頭第1句後半（llm kernel v0.1.3 開頭） | 括號「（內建事件與emit發的都帶）」講 emit，留在 agent.md 第19條 |
| 第2條 | 哪個領域採用…被擋之後怎樣。／以下把…寫成R、…寫成D | — | llm舊 hook 節開頭第1句「只是掛在L的llm領域」 | 調度者任務書要寫明的那層關係；代稱 R、D 與兩個例子是 AI 取的（見拿不準第 3 項） |
| 第3條 | 事件：一個id，只有英文、數字、底線、-，沒有空白；必須明確指定，沒有預設。 | agent舊第19條第4行（本體 v0.1.5） | 沒點名（只寫「照agent v0.1.5」） | 切法第 210 段列在「進 hook 介面」 |
| 第4條 第1行 | R D hook <事件> add …：掛上。名字取自target的檔名，同一個事件裡撞名就失敗（要換名用 --name N）。記的是路徑，不複製。 | agent舊第19條「X agent hook <事件> add」那行（本體 v0.1.5） | llm舊 hook 節開頭第2、3行（llm kernel v0.1.3 開頭） | llm 點名照的：寫法、名字取自target的檔名、撞名就失敗、記路徑不複製；「--name」沒點名（見拿不準第 4 項） |
| 第4條 第2行 | <target>只收絕對路徑：… | agent舊第19條（本體 v0.1.5） | llm舊 hook 節開頭第3行「<target>只收絕對路徑」 | 原字照 agent |
| 第5條 | R D hook <事件> rm <名字> | agent舊第19條（本體 v0.1.5） | llm舊 hook 節開頭第2行 | |
| 第6條 | R D hook <事件> ls：一行一個（…） | agent舊第19條（本體 v0.1.5） | llm舊 hook 節開頭第2行；輸出「照agent v0.1.5」 | |
| 第7條 | R D hook ls：…所以事件不能叫ls。 | agent舊第19條（本體 v0.1.5） | llm舊 hook 節開頭第2行「L llm hook ls [-a]」；輸出「照agent v0.1.5」 | |
| 第8條 第1行 | 不加-b（--blockable）：只通知，不看它回什麼，R也不等它做完。 | agent舊第19條「不加-b」那行（本體 v0.1.5） | llm舊第16條第4行（llm kernel v0.1.3 第2條） | 兩邊同一句，「agent」「L」改成R |
| 第8條 第2行 | 只通知的hook有順序：同一個R的notify hook排成一列，…逾時一樣預設60秒、-t改，逾時就收掉、換下一個。 | agent舊第19條「只通知的hook有順序」那行（本體 v0.1.5） | 只點名「逾時預設60秒」 | 排成一列、照順序，llm kernel 沒點名（見拿不準第 5 項） |
| 第9條 第1行 | 加-b（--blockable）：等它跑完；返回碼非0就不做那件事，hook自己當掉或逾時也算擋。只能掛在before_開頭的事件上。逾時預設60秒，用 -t S（--timeout S）改。 | agent舊第19條「加-b」那行（本體 v0.1.5） | llm舊第16條第1行（llm kernel v0.1.3 第2條）；逾時60秒在 llm舊開頭第3行 | 原字照 agent。「只能掛在before_開頭的事件上」llm 沒寫，它只有 before_call 一個事件，碰不到（見拿不準第 6 項） |
| 第9條 第2行 | -b返回碼0時stdout不看，改不到；領域的規範另寫了要看的除外（例如agent的before_tool能改參數）。 | agent舊第22條最後一行「別的before_事件…照v0.1.5：-b返回碼0時stdout不看，改不到」（本體 v0.1.14 第2條） | llm舊第16條第2行「返回碼0時stdout不看」（llm kernel v0.1.3 第2條） | 後半「領域的規範另寫了要看的除外」是 AI 接的（見拿不準第 7 項） |
| 第10條 | 同一個事件上好幾支-b：照ls的順序一支接一支，任何一支擋下就停，後面的不跑。 | agent舊第22條「同一個事件上好幾支-b」那行（本體 v0.1.14 第2條），拿掉中間講 "args" 的半句 | llm舊第16條第3行（llm kernel v0.1.3 第2條），字一樣 | 「後一支拿到的 "args" 是前一支改過的」留在 agent.md 第22條 |
| 第11條 | 被擋下時，hook的stdout當理由。 | agent舊第19條最後一行前半（本體 v0.1.5） | llm舊第16條第1行「stdout當理由」 | 後半（擋工具、擋收話、擋問模型各怎樣）留在 agent.md 第19條 |
| 第12條 第1行 | hook叫不起來：…放行，不算擋。 | agent舊第25條第1行（本體 v0.1.20 第2條） | llm舊第19條第1行（llm kernel v0.1.4） | |
| 第12條 第2、3行 | 叫不起來＝根本沒跑起來：…／叫不動的普通檔… | agent舊第25條（本體 v0.1.20 第2條） | llm舊第19條「什麼算叫不起來…照agent v0.1.20第2條」 | |
| 第12條 第4行 | 跑起來了、沒好好結束…照第9條算擋… | agent舊第25條（本體 v0.1.20 第2條） | llm舊第19條「什麼算跑了沒好好結束，照agent」；「第16條「hook自己當掉或逾時也算擋」照舊」 | |
| 第12條 第5～7行 | 叫不起來時，R往自己的stderr印一行英文警告…例如（兩行） | agent舊第25條（本體 v0.1.20 第2條） | llm舊第19條「L往自己的stderr印一行英文警告…例如」（llm kernel v0.1.4） | 兩個例子各取自一邊，原字 |
| 第12條 第8行 | 同一個事件上好幾支-b：叫不起來的那支當成放行，照ls的順序接著跑下一支（第10條），後面那支照樣能擋。 | agent舊第25條（本體 v0.1.20 第2條），拿掉「before_tool的那支當成沒改參數」 | llm舊第19條「好幾支-b：…後面那支照樣能擋」 | 拿掉的半句留在 agent.md 第25條 |
| 第12條 第9行 | 不帶-b的（只通知）…也記同一行警告。 | agent舊第25條（本體 v0.1.20 第2條） | llm舊第19條「不帶-b的，叫不起來一樣不影響，也記同一行」 | |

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

## 字動了哪些

種類：〔代稱〕＝「X agent」「L llm」「agent」「L」改成 R、D；〔拿掉一邊的〕＝只講某一邊的半句拿掉（留在那一邊）；〔改寫引用〕＝條號、佔位改成這份的；〔新寫〕＝原本兩邊都沒有的字。

- 第1條 第2行〔拿掉一邊的〕：「叫hook時env多一個 AOS_HOOK_EVENT=這次的事件名（內建事件與emit發的都帶），一支hook掛在好幾個事件上也分得出來。」→「叫hook時env多一個 AOS_HOOK_EVENT=這次的事件名，一支hook掛在好幾個事件上也分得出來。」
- 第2條〔新寫〕：「哪個領域採用hook介面，就在自己的規範裡寫：掛在哪個領域名底下、有哪些事件、事件JSON、被擋之後怎樣。」「以下把掛hook的那一隻的根基寫成R、掛在的領域名寫成D：R D hook …。例如agent是 X agent hook …，llm kernel是 L llm hook …。」（意思取自 llm kernel v0.1.3 開頭「hook照agent規範v0.1.5…只是掛在L的llm領域」）
- 第4條〔代稱〕：「X agent hook <事件> add」→「R D hook <事件> add」
- 第5、6、7條〔代稱〕：「X agent hook <事件> rm」「X agent hook <事件> ls」「X agent hook ls」→「R D hook …」；這三行在 UA 是 v0.1.5 一條裡的三行，這裡各成一條
- 第8條 第1行〔代稱〕：「agent也不等它做完」→「R也不等它做完」
- 第8條 第2行〔代稱〕：「同一隻agent的notify hook排成一列」→「同一個R的notify hook排成一列」
- 第9條 第2行〔改寫引用〕＋〔新寫〕：「別的before_事件（before_received、before_llm）照v0.1.5：-b返回碼0時stdout不看，改不到。」（UA 本體 v0.1.14 第2條；agent舊第22條是「照第19條」）→「-b返回碼0時stdout不看，改不到；領域的規範另寫了要看的除外（例如agent的before_tool能改參數）。」
- 第10條〔拿掉一邊的〕：「同一個事件上好幾支-b：照ls的順序一支接一支，後一支拿到的 "args" 是前一支改過的；任何一支擋下就停，後面的不跑。」→「同一個事件上好幾支-b：照ls的順序一支接一支，任何一支擋下就停，後面的不跑。」（＝llm kernel v0.1.3 第2條原字）
- 第11條〔拿掉一邊的〕：「被擋下時，hook的stdout當理由：擋工具時，…；擋收話時，…；擋問模型時，…。」→「被擋下時，hook的stdout當理由。」
- 第12條〔改寫引用〕：「叫不動的普通檔在這裡不照呼叫格式第4條當成「印出內容」」（UA 本體 v0.1.20 第2條）→「…不照基礎通用規範・呼叫第4條當成「印出內容」」（agent舊第25條已經這樣改）
- 第12條〔改寫引用〕：「照v0.1.5算擋；跑完回非0照v0.1.5算擋。v0.1.5「hook自己當掉或逾時也算擋」照舊」（UA；agent舊第25條是「第19條」）→「照第9條算擋；跑完回非0照第9條算擋。第9條「hook自己當掉或逾時也算擋」照舊」
- 第12條〔代稱〕＋〔改寫引用〕：「叫不起來時，agent往自己的stderr印一行英文警告（照proc v0.1.4第2、5條進 X/log），例如」（UA；agent舊第25條已把 proc 改成佔位）→「叫不起來時，R往自己的stderr印一行英文警告（照〔→proc：proc v0.1.4 第2、5條〕進 R/log），例如（前一行是agent的，後一行是llm kernel的）」
- 第12條〔新寫〕：例子多一行 llm kernel 的「<時間> llm: before_call hook quota could not be started (/home/u/quota: no such file); let the call through」（原字取自 llm kernel v0.1.4）
- 第12條〔拿掉一邊的〕＋〔改寫引用〕：「同一個事件上好幾支-b：叫不起來的那支當成放行，照ls的順序接著跑下一支（v0.1.14第2條），後面那支照樣能擋；before_tool的那支當成沒改參數。」（UA；agent舊第25條是「第22條」）→「…照ls的順序接著跑下一支（第10條），後面那支照樣能擋。」
- 第12條〔改寫引用〕：「本來就不看它回什麼（v0.1.5）」（UA；agent舊第25條是「第19條」）→「本來就不看它回什麼（第8條）」

agent.md、llm-kernel.md 這次怎麼改的，各在 [map/agent.md](agent.md)、[map/llm-kernel.md](llm-kernel.md) 的「12-08 切出 hook」那節。

這節寫的〔→…〕佔位已於 12-08 統一換成新條號，見 [refs.md](refs.md)。

## 拿不準的

1. **系列名寫「hook介面」**：檔頭照任務書寫「aos hook介面 0.1.0」，所以別的檔的「需要」寫「hook介面 ≥ 0.1.0」、引用寫「hook介面第N條」（任務書「需要」那句寫的是 `hook ≥ 0.1.0`，為了跟引用一致沒照那個寫）。要改成短的「hook」只是換字。
2. **檔頭「需要 proc ≥ 0.2.0」**：第12條的警告「照〔→proc：proc v0.1.4 第2、5條〕進 R/log」用到 proc 的 log；兩個採用它的領域（agent、llm kernel）本來都需要 proc。只寫 基礎通用規範 也說得通（把 log 那句當成「R是proc時」），這裡照引用到的列。
3. **第2條是新寫的**：任務書要寫明「哪個領域採用它，就在自己的規範裡寫：掛在哪個領域名底下、有哪些事件、事件 JSON、被擋之後怎樣」；UA 只有 llm kernel v0.1.3「只是掛在L的llm領域」這個意思。代稱 R（根基）、D（領域名）是 AI 取的，全檔一致；「掛的hook存在哪」兩邊都各自寫了，沒列進第2條那串（任務書列的是四樣）。
4. **--name**：llm kernel v0.1.3 點名照 agent 的是「寫法、輸出、名字取自target的檔名、同一個事件裡撞名就失敗、記路徑不複製、<target>只收絕對路徑、逾時預設60秒」，沒點名「要換名用 --name N」。它自己列的指令也沒寫 --name。這裡把它算進「寫法」（第 210 段切法的「四個指令的寫法」），llm kernel 因此也有 --name。要是不算，就把第4條括號搬回 agent.md 第19條。
5. **只通知的排成一列、照順序跑（第8條第2行）**：llm kernel 只點名「逾時預設60秒」，沒點名排成一列、一個跑完才跑下一個。第 210 段切法把「只通知的：…排成一列照順序跑、逾時預設 60 秒」列進 hook 介面，llm kernel v0.1.3 版頭也寫「照agent規範・執行中的本體的hook那套」，所以照切法放進來；結果 llm kernel 的 notify hook 多了「同一個L排成一列、照順序」這句明文（L 只有 before_call 一個事件，原本沒寫怎麼排）。要是不算，第8條第2行改成「只通知的hook怎麼排由領域定」、原句搬回 agent.md。
6. **「只能掛在before_開頭的事件上」（第9條）**：agent 有、llm kernel 沒寫；llm kernel 只有 before_call，-b 只會掛在它上面，放進共通的不會讓 llm kernel 多出什麼。「before_開頭的事件名保留給內建」與「掛在不存在的事件上怎麼回」兩邊不一樣（agent：不存在的 before_ 事件才回非0，其他事件 id 都能掛；llm kernel：before_call 以外都回非0），留在各自那邊。「hook可以掛在任何事件id上」只有 agent 有（它在 v0.1.6 emit 那條），留在 agent.md 第20條。
7. **「-b返回碼0時stdout不看」與 before_tool**：兩邊都有「返回碼0時stdout不看」（agent 是 v0.1.14 第2條講「別的before_事件照v0.1.5」，意思是 v0.1.5 本來就不看），所以放進第9條當共通的；agent 的 before_tool 另外看 stdout（agent.md 第22條）。為了讓 agent 第22條不跟第9條打架，第9條接了半句「領域的規範另寫了要看的除外（例如agent的before_tool能改參數）」——這半句是 AI 接的，不是哪一邊的原字。
8. **「照呼叫格式呼叫」**：沒改成「照基礎通用規範・呼叫」——原句沒有版號，agent.md 那時也照原字留著。
9. **第5～7條各成一條**：UA v0.1.5 是一條裡的三行；新系列從第1條連續編，給 rm、<事件> ls、hook ls 各一條，方便引用（llm-kernel.md 寫「hook介面第4～7條」）。
10. **agent.md、llm-kernel.md 的版號沒動**：這夾 README 規矩寫「改內容的那個 commit，要連檔頭的版號一起改」。這次是把句子搬到另一份、意思不變，又還沒打第一個 tag，兩份照舊 0.2.0；要照規矩升號，就把 agent・執行中的本體、llm kernel 各升一號，別的檔頭「≥ 0.2.0」不用動。
