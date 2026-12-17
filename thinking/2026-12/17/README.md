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
| [template-portable-1217](template-portable-1217/README.md) | 快速建樹的藍圖（blueprint）與 portable、updatable：全部已裁；程式在 proto9/tool/blueprint/（aos-blueprint、aos_blueprint*.py），藍圖範例在 proto9/blueprints/example/ |
| [cost-llm-1217](cost-llm-1217/README.md) | llm-proxy 節點擋下或轉送 localhost:4000（13）；它的 agent 是流水線上可偷懶的員工，十二題裁了（19）：停不設上限、停線狀態跨開關機、免打擾自己開、挪前叫 move_to |
| [unmount-1217](unmount-1217/README.md) | aos-unmount 八題已裁（獨立指令、busy 退 1 加 --lazy、沒掛退 0、空夾留著、shutdown 不卸、mntinfo.py、規範不補），補施工步驟 |
| [link-sandbox-1217](link-sandbox-1217/README.md) | 兩樹相連、沙盒、WSL↔Windows：全部已裁；港口傍晚上了公司 WSL 的活樹（peer-setup、eca-peer，每半小時一班，第一封信已推上私人的 aos-hub），家機還沒架（15） |
| [exec-real-1217](exec-real-1217/README.md) | aos exec 認 @real：掛載路徑先換成真路徑，mail send --to 與 kernel add 也換；規範新檔 base/cmd/real.md、替身夾、real_of；已裁（照推薦）、待施工，轉正第 12 批後先做 |
| [ext-register-1217](ext-register-1217/README.md) | 往上指的 import 十四題已裁：1–9 照推薦，新模組 agent_state、agent_plug、eca_ext、eca_claude_compact，登記的一塊叫 plug（PLUG）；第 1 批可開工 |
| [user-butler-1217](user-butler-1217/README.md) | user 當 kernel、底下一隻執事：全裁；程式那半施工了（mail_copy、wrap、translate，eca-butler、eca-translator），真 CLI 未驗；下班前出港做了（第六支工具 leave_set 他准了，19、20），暫存樹驗過、活樹還沒換上；執事與翻譯員都用 claude-alt（20） |
| [user-attention-1217](user-attention-1217/README.md) | 使用者注意力當 kernel 擴充 attention：全裁；第一版施工了（attention、user-state、me，暫存樹驗過）；工具 user_ask 收下了退 0 他准了（23 末），規範兩棵樹照寫 |
| [win-root-1217](win-root-1217/README.md) | Windows 的根：全部已答——一隻他每天自己開關的 kernel（C:/code/aos/run/root），三個信箱與登記一起刪、不接港口；PowerShell 的字他自己弄；待做 |
| [old-ideas-1217](old-ideas-1217/README.md) | 翻舊點子：十月到十二月上半他講過、後來沒做或放著的三份（20、22、24 條）；他挑「資源與標準都是自由的json」與視角／信任，削掉 LLM 會自然發生、不排成工作；state 的差是 proc 的影響、不確定性拆兩份講到一半，未決在 04 |
