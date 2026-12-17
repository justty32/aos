# proto8 討論紀錄：2026-12-17

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [wca-1217](wca-1217/README.md) | wca 的系統提示與工具規劃：跟 fsm 一樣十支、通用那份改三處加 wca 一段共 243 words；六題待裁 |
| [promote-1217](promote-1217/README.md) | experiments 轉正的可執行計畫：134 支分 25 夾（對照表 moves.tsv）、十二批與每批的比對、65 個呼叫的整套驗法實跑過、活樹靠舊名連結照正規那一行換；十四題待裁 |
| [handbook-1217](handbook-1217/README.md) | 給 agent 的 aos 手冊規劃：四層（對象 → what／req／exec／works → 標題 → 答案），答案照 tldr 的樣子（兩句這是啥、最多四個「做某事：一行」、幾步流程），每條落在規範的指標上；吸收 doc/agent.md 兩份地圖、放 doc/handbook/、十三個對象、英文正本；題目都已裁；附施工順序 |
| [newcomer-user-1217](newcomer-user-1217/README.md) | 新人從零裝起的試法（兩種新來的、四級環境、站表、卡點表）與「使用者相關」六種可能的意思；兩個卡點已修、第 4 站照 argon 審查拆三段；十題待裁 |
| [chores-1217](chores-1217/README.md) | 讓樹自己跑日常雜事：照 alt 軌跡挑五支不用模型的腳本（hand-in、tree-check、repo-check、push-main、scratch-sweep）加一隻用 human 範本起、掛鐘的 chores；早上只看不拉、push 要工作樹全乾淨；照 argon 兩輪審查改 |
| [short-addr-1217](short-addr-1217/README.md) | 通知裡長路徑的簡化（使用者中途給的方向：可選的 AOS_MNT_NORMAL、aos-boot --mnt）：印的時候換成掛載路徑，mail send --to 收到掛載路徑先換回真的，跟 exec-real 共用 aosmnt.py；照 argon 審查改三處；九題待裁 |
| [template-portable-1217](template-portable-1217/README.md) | 快速建樹範本（python、有經驗的人在全新電腦 clone 後幾步搭起整棵樹含原始碼夾；看、做原始碼夾、建、讀回）與 portable、updatable（八題已裁：兩塊都是、接得上加跟得上、宣稱型、proc/ 底下、範本先）；三題新待裁（lib 放哪、名字、原始碼夾寫到哪） |
| [cost-llm-1217](cost-llm-1217/README.md) | 特殊成本、不同 llm 與 llm preset：三條共用第一步是活樹起一隻 llm kernel（不改程式，同時調 agent llm timeout 600），之後補上限表與 preset 串；照 argon 審查改；十二題待裁 |
| [unmount-1217](unmount-1217/README.md) | aos-unmount 指令規劃：獨立指令、不設預設掛點、叫法跟 aos-mount 一樣，底下用 fusermount3 -u；有人在裡面先不卸；aos-shutdown 不順便卸（跟 short-addr 對齊）；照 argon 審查改；八題待裁 |
| [link-sandbox-1217](link-sandbox-1217/README.md) | 兩樹相連與沙盒，加 WSL 與 Windows 本機互通：同台跨樹本來就通，建議先只過信、走另開私人 git repo、pump 把 from／to／reply_to 換成收件那台的寫法；WSL↔Windows 只差 Windows 叫 WSL；沙盒三個擋路；照 argon 審查改；十五題待裁 |
| [exec-real-1217](exec-real-1217/README.md) | aos exec 認 @real：掛載路徑 exec 不通、req 通；推薦 X 落在掛載裡時先換成 @real 指的真路徑（含路徑中已有 @real 的一併消掉），real_of 放 _plan_exec，mail send --to 與 kernel add 存前也換；跟 short-addr 共用 aosmnt.py；照 argon 審查改；十二題待裁 |
| [ext-register-1217](ext-register-1217/README.md) | 往上指的 import 的提案：擴充在自己模組寫常數 PART 登記，本體只在十二個固定點照表叫，不再寫死擴充名；圖算本體下一層、mail 自己登記 help、mail_gate 傳函式；七批施工；十四題待裁 |
