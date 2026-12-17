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
| [short-addr-1217](short-addr-1217/README.md) | 通知裡長路徑的簡化：印的時候換成掛載路徑（AOS_MNT_NORMAL、aos-boot --mnt），mail send --to 收到掛載路徑先換回真的，跟 exec-real 共用 aos_mnt.py；已裁（照推薦）、待施工，排在 exec-real 之後 |
| [template-portable-1217](template-portable-1217/README.md) | 快速建樹的藍圖（blueprint）與 portable、updatable：全部已裁、名字全定（aos-blueprint、proto9/blueprints/、examples/、aos_blueprint*.py、blueprint()） |
| [cost-llm-1217](cost-llm-1217/README.md) | 特殊成本、不同 llm 與 llm preset：三條共用第一步是活樹起一隻 llm kernel（不改程式，同時調 agent llm timeout 600），之後補上限表與 preset 串；照 argon 審查改；十二題待裁 |
| [unmount-1217](unmount-1217/README.md) | aos-unmount 八題已裁（獨立指令、busy 退 1 加 --lazy、沒掛退 0、空夾留著、shutdown 不卸、mntinfo.py、規範不補），補施工步驟 |
| [link-sandbox-1217](link-sandbox-1217/README.md) | 兩樹相連與沙盒，加 WSL 與 Windows 本機互通：同台跨樹本來就通，建議先只過信、走另開私人 git repo、pump 把 from／to／reply_to 換成收件那台的寫法；WSL↔Windows 只差 Windows 叫 WSL；沙盒三個擋路；照 argon 審查改；十五題待裁 |
| [exec-real-1217](exec-real-1217/README.md) | aos exec 認 @real：掛載路徑先換成真路徑，mail send --to 與 kernel add 也換；規範新檔 base/cmd/real.md、替身夾、real_of；已裁（照推薦）、待施工，轉正第 12 批後先做 |
| [ext-register-1217](ext-register-1217/README.md) | 往上指的 import 十四題已裁：1–9 照推薦，新模組 agent_state、agent_plug、eca_ext、eca_claude_compact，登記的一塊叫 plug（PLUG）；第 1 批可開工 |
| [user-butler-1217](user-butler-1217/README.md) | 執事（英文 butler）：user 原地加掛 kernel、執事篩信寫條子給他；已裁，授權先乙加再確認的頭尾字、事實題可代回（opus 以上、要謹慎）、me ls；七個新待裁 |
| [user-attention-1217](user-attention-1217/README.md) | attention：user kernel 的擴充，有人找他先轉給它；格式標準、上限、afk/back 狀態；已裁，標準正本出廠放 proto9、個人放 aos-comp-wsl；七個新待裁 |
| [link-decide](link-decide/README.md) | x |
