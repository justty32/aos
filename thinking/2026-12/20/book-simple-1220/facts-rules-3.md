Part 3 of 3 of facts-rules: This file collects, read-only, every rule/doc passage that tells an agent how to do bookkeeping (progress, day/month index, line README, commit message, HANDOFF, next-reinstall, closing a line), with path:line and quotes, for line book-simple-1220.
## 5. Progress entries mentioning next-reinstall / 換版 (wf/progress/*.json, open keys)
Contain the literal `next-reinstall`:
- doing-code.json:`next-reinstall` (itself; status open; since 2026-12-20) — quoted below.
- doing-code.json:`ns-blockers` (mentions next-reinstall once)
- doing-eca.json:`eca-kernel` (line 52, `next`: 「換版後（next-reinstall 帶 85de59327）：…」)
- doing-spec.json:`decl-require` (line 47, `next`: 「等換版（next-reinstall 帶著）：…」)
Contain 換版 only: chores.json:`switch-holes`; doing-code.json:`tg-line`, `status-pictures`; doing-llm.json:`llm-kernel-tails`; doing-spec.json:`aspect-build`; paused.json:`wca-real-page`, `wca-agent-1214`, `maigpt-private-repo`; user-decide.json:`limits-live` (status 等使用者). doing-spec.json:38 also has an entry titled 「.decl v2…在 repo，等換版」 (key not printed here; it is the one whose `next` says 等換版).

**Full `next-reinstall` entry (wf/progress/doing-code.json:57-):**
```
"title": "下次換版要帶進活樹的：共用小工具、ns 連結修正、peek 說實話、attention 數字、llm 兩個邊緣洞、.decl v2、cost 退場、沙盒擋路 1 與 3、eca kernel 寫在 llm 那行、信只剩四個必要鍵（status 拿掉）",
"status": "open", "flow": "",
"what": [
 "12-20 換版（c2710b86d）之後交的程式，都只在 repo：fc13e13fa、cebec6245、99b7a4300（aosfile、aostime、aoslimit，拆了 30 多個檔）；0ae1c48b3、e1c1e3ec0（kernns 拆檔、--ns 的 .exec 是連結也能起）；b62ea40d9（llm 那行叫不起來時 peek 印 a2a: off）；e0c12f81f（attention 拒絕行數字照規範）。",
 "18e9f293a（llm-edge-1220：上游 UTF-16 錯誤內容裡跳脫寫的金鑰不再漏出；hook 只查一次目標、在計數前，第二次卡住不再讓 hook_seal 無限等）；只有測試驗過（proto9/test 的 llm-edge），換完不必另看。",
 "decl-v2-1220：4805c2b82（規範）、27422bfc2（不再寫 X/.decl）、2fdfdeea2（v1 宣告程式退場；bin/aos-decl-check、bin/aos-inst；aos decl 只剩 --check X --spec Y）、15657214b（工具 aos_decl、aos_call 拿掉，eca-claude、fsm-text、fsm-image 少一支 aos_decl）。",
 "ada71a8f8（ns-blockers-1220：--ns 清單可列同一個 kernel 底下別隻的 sock；外層 rest: ro 時裡面還能再 --ns）；只有測試驗過（proto9/test 的 ns-sock、ns-nest-ro），換完不必另看。",
 "cost-rm-1220：db355c0fa（整個宣告成本退場：aos cost 子指令、X/.cost、base/cost 與 cmd/cost 兩頁；aos cost 現在是 unknown subcommand）；換完不必另看，活樹裡若有 .cost 檔只是沒人讀。",
 "eca-slot-1220：85de59327（eca kernel 改寫在 eca 的 llm 那行：eca-llm、aos-eca-run 收 --eca-kernel <K>，AOS_ECA_KERNEL 整個拿掉；那行沒寫的 eca 不問不算）；活樹現在沒有 eca 用 eca-kernel，換完照舊不算；要哪幾隻寫上 K 見進度 eca-kernel，要他說。",
 "mail-v2-1220：c4a0c5a1f（信只剩 id、from、to、title 必要，status 整個拿掉、send --status 退 2，其他鍵照帶；寄信各處不再帶 --status）、938fa9654（wf 回報規矩改成標題開頭寫 DONE: 等）；proto9/test 的 mail 21 項過。chores_out.py 跟 repo 走：交件後到換版前，chores 三個鐘的信會被舊安裝拒收（頁照寫）。"
],
"next": "等換版：換完看四件：（1）spec-translator 的 5 行 python .exec 改回連到 $AOS_HOME/lib/agent/agent-src 的連結，用 --ns 起得來；（2）aos req <main> eca peek status 的 a2a 行；（3）各 agent 照常收信、timer 照常響。eca 那幾條路共用小工具只驗到 import，換完要看 main 與 llm-proxy 照常；（4）aos decl --check <帶 timer 的 agent> --spec $AOS_HOME/iface/agent/timer 是 fits、aos req <agent> help agent timer 照舊。活樹裡 v1 留下的 X/.decl/*.json 不再有人寫、清或讀，留著無害；要清是刪檔，要他說。 mail-v2-1220 換版時要重做：（5）chores 的 timer_failed 掛鉤 argv 帶 --status FAILED，換版後退 2：先 hook timer_failed rm aos，再照 wf/workflows/dev-env/03-換機.md 新寫法加回（標題 FAILED: chores timer failed、不帶 --status）；（6）aos-private 的管家與 tg 改動同時套上（patch 在 mail-v2-1220 線 scratchpad 的 aos-private-mail-v2.patch，12 檔；清單見 thinking/2026-12/20/mail-v2-1220/README.md），換版前別套；（7）alt 信箱那封派工信叫它用 --status DONE 回報，換版後那條指令會退 2；mail_copy、mail_notify 掛鉤指向 $AOS_HOME，自動跟上。",
"see": [notify-miss-1220, llm-edge-1220, decl-v2-1220, ns-blockers-1220, eca-slot-1220, mail-v2-1220 README links],
"since": "2026-12-20"
```
(`see` links are `[name](../thinking/2026-12/20/<name>/README.md)`.) The entry is a single shared key that multiple lines upsert whole (progress_upsert replaces the whole entry), so every line adding to it rewrites all of what/next.
