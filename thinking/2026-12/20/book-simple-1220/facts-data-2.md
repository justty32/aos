Part 2 of 4 of facts-data: This file is a facts-only snapshot (taken 2026-12-20) of the data shape of wf/progress*.json and of the day-index / line-README files in ~/repo/aos, for line book-simple-1220.
## Representative entries
Small — frozen/arknights-kb (320 B):
```
{"title":"arknights-kb","status":"凍結","flow":"",
 "what":["原說到至少 2026-12-14 `~/code/playground-ak5` 不刪。","12-20 查：家機那個夾已不在，公司那台沒查。"],
 "next":"公司那台若還在，問他要不要刪。","see":["[user](workflows/common/user.md)"],"since":"2026-11-17"}
```
Typical — user-decide/aos-public (1383 B): title「公開 aos：先查合約，再開乾淨的新 repo」, status 等使用者, flow "", what = 2 strings (~500 and ~200 chars; first begins「他 12-18 問要不要把 aos 公開…」, second「12-15（第 710 段）他先說過方向：…」, carry dated user quotes in 「」), next = 1 str「等他回報合約與公司的答覆；可以了再派 agent 清理、做發布用的新 repo，名字與授權他定。」, see = 1 link `[原話入口](../thinking/quotes/aos-原話/README.md)`, since 2026-12-15.

Big — doing-spec/decl-all (3405 B): title「spec 通通轉成 decl（散文旁）：第 0 波做完，第 1 波第一批（cmd、base、proc）交齊」, status open, what = list of 8 paragraph-length strings (one per wave/line delivered, each ending "見 decl-<x>-1220"; each ~150–330 chars, first begins「他 12-20：「decl那塊可以直接開始走正規方法…」), next = one str「窗口對第一批的英文頁跑一次 spec-zh gen；派第 1 波第二批：decl-agent-1220、decl-llm-1220（任務書 wave1.md）。之後第三批、第 2 波 test/，第 3 波另出計畫。」, see = 6 links, since 2026-12-20.

`next-reinstall` (doing-code, full, 4026 B; the largest entry):
```
title: 下次換版要帶進活樹的：共用小工具、ns 連結修正、peek 說實話、attention 數字、llm 兩個邊緣洞、.decl v2、cost 退場、沙盒擋路 1 與 3、eca kernel 寫在 llm 那行、信只剩四個必要鍵（status 拿掉）
status: open   flow: ""   since: 2026-12-20
what (7 strings):
 1 12-20 換版（c2710b86d）之後交的程式，都只在 repo：fc13e13fa、cebec6245、99b7a4300（aosfile、aostime、aoslimit，拆了 30 多個檔）；0ae1c48b3、e1c1e3ec0（kernns 拆檔、--ns 的 .exec 是連結也能起）；b62ea40d9（llm 那行叫不起來時 peek 印 a2a: off）；e0c12f81f（attention 拒絕行數字照規範）。
 2 18e9f293a（llm-edge-1220：上游 UTF-16 錯誤內容裡跳脫寫的金鑰不再漏出；hook 只查一次目標、在計數前，第二次卡住不再讓 hook_seal 無限等）；只有測試驗過（proto9/test 的 llm-edge），換完不必另看。
 3 decl-v2-1220：4805c2b82（規範）、27422bfc2（不再寫 X/.decl）、2fdfdeea2（v1 宣告程式退場；bin/aos-decl-check、bin/aos-inst；aos decl 只剩 --check X --spec Y）、15657214b（工具 aos_decl、aos_call 拿掉，eca-claude、fsm-text、fsm-image 少一支 aos_decl）。
 4 ada71a8f8（ns-blockers-1220：--ns 清單可列同一個 kernel 底下別隻的 sock；外層 rest: ro 時裡面還能再 --ns）；只有測試驗過（proto9/test 的 ns-sock、ns-nest-ro），換完不必另看。
 5 cost-rm-1220：db355c0fa（整個宣告成本退場：aos cost 子指令、X/.cost、base/cost 與 cmd/cost 兩頁；aos cost 現在是 unknown subcommand）；換完不必另看，活樹裡若有 .cost 檔只是沒人讀。
 6 eca-slot-1220：85de59327（eca kernel 改寫在 eca 的 llm 那行：eca-llm、aos-eca-run 收 --eca-kernel <K>，AOS_ECA_KERNEL 整個拿掉；那行沒寫的 eca 不問不算）；活樹現在沒有 eca 用 eca-kernel，換完照舊不算；要哪幾隻寫上 K 見進度 eca-kernel，要他說。
 7 mail-v2-1220：c4a0c5a1f（信只剩 id、from、to、title 必要，status 整個拿掉、send --status 退 2，其他鍵照帶；寄信各處不再帶 --status）、938fa9654（wf 回報規矩改成標題開頭寫 DONE: 等）；proto9/test 的 mail 21 項過。chores_out.py 跟 repo 走：交件後到換版前，chores 三個鐘的信會被舊安裝拒收（頁照寫）。
next (one str, ~900 chars, numbered inline (1)…(7)): 等換版：換完看四件：（1）spec-translator 的 5 行 python .exec 改回連到 $AOS_HOME/lib/agent/agent-src 的連結，用 --ns 起得來；（2）aos req <main> eca peek status 的 a2a 行；（3）各 agent 照常收信、timer 照常響。eca 那幾條路共用小工具只驗到 import，換完要看 main 與 llm-proxy 照常；（4）aos decl --check <帶 timer 的 agent> --spec $AOS_HOME/iface/agent/timer 是 fits、aos req <agent> help agent timer 照舊。活樹裡 v1 留下的 X/.decl/*.json 不再有人寫、清或讀，留著無害；要清是刪檔，要他說。 mail-v2-1220 換版時要重做：（5）chores 的 timer_failed 掛鉤 argv 帶 --status FAILED，換版後退 2：先 hook timer_failed rm aos，再照 wf/workflows/dev-env/03-換機.md 新寫法加回（標題 FAILED: chores timer failed、不帶 --status）；（6）aos-private 的管家與 tg 改動同時套上（patch 在 mail-v2-1220 線 scratchpad 的 aos-private-mail-v2.patch，12 檔；清單見 thinking/2026-12/20/mail-v2-1220/README.md），換版前別套；（7）alt 信箱那封派工信叫它用 --status DONE 回報，換版後那條指令會退 2；mail_copy、mail_notify 掛鉤指向 $AOS_HOME，自動跟上。
see (6 links): notify-miss-1220, llm-edge-1220, decl-v2-1220, ns-blockers-1220, eca-slot-1220, mail-v2-1220 (each ../thinking/2026-12/20/<name>/README.md)
```
(The `next` text above is as stored, verbatim; `what` items shown are verbatim.)

## Change frequency
`git log --oneline -15 -- wf/progress.json wf/progress/` (newest first): 7966f5149 decl-cmd-1220; 27b248b0e mail-v2-1220; 7fa690a7b decl-proc-1220; d3b7b4525 decl-base-1220; d2f4fbc15 eca-slot-1220; 01360727d decl-fit0-1220; 31a818a61 chores-home-1220; f88969a94 eca-slot-1220; 94171f7c4 newcomer-r1-1220; 19bb6de16 cost-rm-1220; bcd5d7061 chores-quiet-1220; a73cb6a2e ns-blockers-1220; ce9c7125c tree-draw-1220; dfb356d82 ideas-book-1220; bf3013eea decl-v2-1220. All 15 are on 12-20 lines. Last 2 days: 52 commits touched wf/progress/ out of 184 commits in the repo in that window.

# Part B — day index and line READMEs

