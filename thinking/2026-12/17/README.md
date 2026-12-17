# proto8 討論紀錄：2026-12-17

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [wca-1217](wca-1217/README.md) | wca 的系統提示與工具規劃：跟 fsm 一樣十支、通用那份改三處加 wca 一段共 243 words；六題待裁 |
| [promote-1217](promote-1217/README.md) | experiments 轉正的可執行計畫：134 支分 25 夾（對照表 moves.tsv）、十二批與每批的比對、65 個呼叫的整套驗法實跑過、活樹靠舊名連結照正規那一行換；十四題待裁 |
| [handbook-1217](handbook-1217/README.md) | 給 agent 的 aos 手冊：規劃定案並已施工——proto9/install/handbook/ 入口加十三頁英文（tldr 樣子）、裝成 doc/handbook/、doc/agent.md 改連結、系統提示指過去；中文審閱譯本在 譯本/ |
| [newcomer-user-1217](newcomer-user-1217/README.md) | 新人與使用者相關：甲小實驗三條路做完（信 4 行、當面問 2 行、Desktop 一句話 15 秒但 pump 壞了卡住），結果在 11；包裝 me 已加進 zshrc；pump 交 comp-wsl 修 |
| [chores-1217](chores-1217/README.md) | 讓樹自己跑日常雜事：規劃定案並施工——wf/tools 五支（hand-in、tree-check、repo-check、push-main、scratch-sweep）加 aos-clean，在暫存樹與假遠端驗過；活樹的 chores agent 與鐘待窗口上 |
| [short-addr-1217](short-addr-1217/README.md) | 通知裡長路徑的簡化（使用者中途給的方向：可選的 AOS_MNT_NORMAL、aos-boot --mnt）：印的時候換成掛載路徑，mail send --to 收到掛載路徑先換回真的，跟 exec-real 共用 aosmnt.py；照 argon 審查改三處；九題待裁 |
| [template-portable-1217](template-portable-1217/README.md) | 快速建樹的藍圖（blueprint）與 portable、updatable：全部已裁、名字全定（aos-blueprint、proto9/blueprints/、examples/、aos_blueprint*.py、blueprint()） |
| [cost-llm-1217](cost-llm-1217/README.md) | 特殊成本、不同 llm 與 llm preset：三條共用第一步是活樹起一隻 llm kernel（不改程式，同時調 agent llm timeout 600），之後補上限表與 preset 串；照 argon 審查改；十二題待裁 |
| [unmount-1217](unmount-1217/README.md) | aos-unmount 八題已裁（獨立指令、busy 退 1 加 --lazy、沒掛退 0、空夾留著、shutdown 不卸、mntinfo.py、規範不補），補施工步驟 |
| [link-sandbox-1217](link-sandbox-1217/README.md) | 兩樹相連與沙盒，加 WSL 與 Windows 本機互通：同台跨樹本來就通，建議先只過信、走另開私人 git repo、pump 把 from／to／reply_to 換成收件那台的寫法；WSL↔Windows 只差 Windows 叫 WSL；沙盒三個擋路；照 argon 審查改；十五題待裁 |
| [exec-real-1217](exec-real-1217/README.md) | aos exec 認 @real：掛載路徑 exec 不通、req 通；推薦 X 落在掛載裡時先換成 @real 指的真路徑（含路徑中已有 @real 的一併消掉），real_of 放 _plan_exec，mail send --to 與 kernel add 存前也換；跟 short-addr 共用 aosmnt.py；照 argon 審查改；十二題待裁 |
| [ext-register-1217](ext-register-1217/README.md) | 往上指的 import 十四題已裁：1–9 照推薦，新模組 agent_state、agent_plug、eca_ext、eca_claude_compact，登記的一塊叫 plug（PLUG）；第 1 批可開工 |
| [user-butler-1217](user-butler-1217/README.md) | user 變 kernel、底下掛 eca 管家初篩信件的規劃；待裁七題加六個名字 |
| [user-attention-1217](user-attention-1217/README.md) | 使用者注意力、理解力、空閒時間當資源分配的領域（user ask/notify 等呼叫、給使用者的格式標準）；待裁十四題 |
