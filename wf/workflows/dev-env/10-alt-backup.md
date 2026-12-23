這份講公司 WSL 上 alt 的備援 `alt-backup`：平時睡著，收「alt 出事」的信，能做什麼、怎麼叫它、怎麼停（12-23 準備好，由 alt 照 runbook 掛上）。

← [入口](../dev-env.md)｜涵蓋：alt-backup｜上一份 [09-整理活樹](09-整理活樹.md)

- **是什麼**：kernel repo-aos 底下、跟 alt 並排的一個 eca（`~/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt-backup`）。他 12-23：「掛一個alt-backup。就是一個平時是休眠狀態不太占cpu的，你的備援」。
- **平時**：沒有畫面、沒有 claude 在跑，只有兩支小的 python（暫存樹量到合計約 43 MB，一分鐘用 0.03 秒 CPU）。來一封信才跑一輪 `claude -p`，答完就結束。每封信開新對話（`--fresh`，畫面開著時除外），所以不會越用越貴；它記得的事都在 `~/aos/scratch/alt-backup/log.md`。
- **收什麼信**：看門狗講 alt 的信（政策檔 `~/aos/watch/alt.json`，換版後才放）；講 alt-backup 自己的信寄給 alt。見 [08-看門狗](08-看門狗.md)。
- **收到信做什麼**：先用唯讀的請求看 alt 現在怎樣，再照系統文字裡的表做：
  - 沒事（他正在 alt 的畫面上做事、回合還沒到期限）：只記一行。
  - 有事：放一則通知到 `user` 的待看清單（`me` 看得到），附一行他能打的指令；alt 不能用的時候也寄信請 ops、comp-wsl 先別寄東西給 alt。
  - alt 當掉（自己停、退出碼不是 0）：`kernel start` 一次，一小時內不起第二次。
- **不做**：不停、不重起活著的 alt，不寫程式、不派工、不 push、不刪、不碰安裝，不替他裁決。alt 沒好之前不寄信給 alt，因為新的信會讓停住的那一輪重跑。
- **要它頂上**：`aos exec ~/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt-backup eca open -a --wait`，在畫面上跟它說。alt 還活著時它會先問一次。用完 `aos req <它的根> eca close`，不關就有一個 claude 一直開著。
- **看不到的**：
  - 他直接在 alt 的畫面上打字時：agent 的狀態是 `idle`，額度用完或 claude 卡住都不會有信。信放進畫面的那一輪卡住，要到回合期限（約三小時）過了才寄。
  - kernel repo-aos 整個沒了：alt 與 alt-backup 一起沒了，沒有人寄信。
  - 他沒開 `me` 也沒在 ops 的畫面上：通知只是躺著。
- **系統文字**：`~/repo/aos-comp-wsl/alt-backup/system.md`；改了要再 `agent system set < 檔`。模型、帳號與每步指令見 [runbook](../../../thinking/2026-12/23/alt-backup-1223/runbook.md)。
