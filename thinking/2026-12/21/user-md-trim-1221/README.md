線 user-md-trim-1221：user.md 從 10272 精簡到 8055 位元組，sol 那條改成已移除；細節搬到 aos-teams/08。

# user-md-trim-1221

依據：他 12-21「收工吧，把那些sol摘掉」（選整個移除）；chores 報 `wf/workflows/common/user.md` 超過 8 KB 上限。

改了什麼：
- 「派工的模型」裡的 sol 條改成一句已移除；不再教人呼叫 sol、不寫 sol3～sol9 與 aos-clean ask 的做法。沒有新增取代 sol 的政策，預設仍是 opus 帶隊、sonnet 做事。
- 設計三方（fable／astra／argon）、qwen4 指令與限制、調查流程、舊 sol 政策原話，細節搬到 `wf/workflows/dispatch/aos-teams/08-誰做什麼.md` 最後一條；user.md 只留規則、原話與連結。
- 活樹表改成清單、scratch 步驟壓成一條（細節本來就在 AGENTS.md 與 aos-teams/06）、其他處去掉重複用詞；「從窗口自動記憶搬來的」標題改「其他偏好」。opus 審稿時補回第一行原樣、到 aos-teams/06 的連結、「人看的」文件 8 KB 與 context 30% 的原意。

怎麼驗：`wc -c` user.md 8055、08 7557，都在 8192 以下；原 user.md 的所有「」原話逐條比對，只有舊 sol 政策那句離開 user.md、且已進 08；`wf/tools/end-check` 對這三個檔沒有問題；user.md 只在移除那一句提到 sol。
