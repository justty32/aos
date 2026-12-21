線 decl-loosen-1221：放寬 decl——刪 `aos decl --check`（指令、規範頁、手冊、help 列，不再裝 bin/aos-decl-check、bin/aos-inst），檢查器搬進 proto9/test/decl/checker/ 當內部工具；require 可帶 `"optional": true`，必要的全過就算符合，選用的不過只列出。

# decl-loosen-1221

← [12-21](../README.md)｜上游 [decl-wave2-1221](../decl-wave2-1221/README.md)（plan.md §7）

## 他的原話（12-21）

「你看別人寫的C lib，你拿到了一個.h和一個.c，你也不會自己去測試全部的函數宣告是否行為都有正確吧。所以這塊其實就不用太較真。decl可以寫很多，那，具體要跑啥，就讓其他使用者自己選擇…所以decl這塊就是隨便寫，重點是說明。」

「我們有說：你一定要全部0，才算是完全符合規範…好像太嚴格了。我覺得就放寬吧」；選「分成必要與選用」，附註「把aos decl --check這個功能刪掉。」；名字 `"optional": true` 他核可，沒帶的算必要。

## 做了什麼

- 指令：`aos decl` 從 lib/base/cmd 拿掉（變成未知子指令，退 2）；install-bin 不再連 decl-check、aos-inst；規範 base/cmd/decl.md 刪掉，cmd 的 readme、main、decl/main.json 的子指令清單跟著改；手冊 decl.md 去掉「aos decl」段，home.md 的 decl 段刪，readme.md 那列改寫。
- 檢查器：lib/base 的 decl-check、declref.py、declrun.py、aos-inst 原樣搬到 proto9/test/decl/checker/（不裝、不給新名字）；test/decl/lib.sh 給 `DECL_CHECK`，fit、fit-test、check、p-decl、p-pycache 改用它；tree-cmd.sh 的 inst-cmd 指向搬過去的 aos-inst。
- 選用：inst 法的 require 物件帶 `"optional": true` 就是選用（字串、陣列一律必要；shell 法要選用就寫成 inst 法的 `{"argv": ["sh","-c",…], "optional": true}`，不另起鍵名）。檢查器：選用的不過印 `optional` 行，summary 多「O optional failed」，必要的全過、沒壞檔就退 0。fit-test 另要求 0 個選用不過（夾具就是做來全過的）。
- 規範：base/decl.md、decl-detail.md、impl.md、main.md、spec/writing-decl.md（「All requires exit 0」改「Required and optional」）、structure.md、readme 列，都改成「decl 主要是說明、讀的人挑要跑哪些；必要的全過才算完全符合」。
- 第 2 波留下的：agent 的 test/ 十檔（ext 除外）、llm/kernel 的 test/ 五檔（main-detail 除外）裡會叫模型（含夾具的假模型）的腳本那條標成選用，_note 註明；探針仍必要；attention 的四檔不叫模型，沒動。TL_、KB_、AM_、AT2_、AB_ 這些夾具變數留著：它們同時是「這檔只在自己的夾具上跑」的閘和 fit-test 分格，拿掉要改很多腳本，不值；eca、claude、eca-a2a、other/peer 四檔 _note 的「wave 3」改成 not checked。cmd-shell/ 不搬回：一格超過 10 s，又沒有第 3 波的慢跑，留在 decl-wave2 線筆記當參考，base/cmd/readme 改說留散文。

## 怎麼驗

暫存複本（git archive＋疊上本線的檔）：`test/run --only check audit-misc fit fit-test llm-help`：check 38、llm-help 29、fit-test 294、audit-misc 245 全過；fit 在負載 20 下 51 格不過，全是已知的 2000 ms 逾時；負載 8 時重跑 19 格、負載 4–7 時再跑 14 格，不過的格子全在 agent 這夾，原因只有 decl/hook.json#0（子檢查）與 decl/source.json#1 的 2000 ms 逾時，跟 wave2、image-gen 記的同一批；其他不合的格子都是該不合的（exit 1/2/126/127）。裝好的 home 裡 `aos decl --check x --spec y` 退 2（未知子指令）、`aos -h` 沒有 decl、bin/ 沒有 aos-decl-check、aos-inst。end-check 只剩 proto9/README.md 超 4 KB（本來就超，這次 +3 bytes）。

檢查器另補一處（sol7 自己提出）：shell 法的 require 就算寫成物件帶 optional 也算必要。

收件時退回 sol7 順手改的無關字：base/cmd/main.md 一列（write 改成 remove, rm）、base/main.md 兩句標點、structure.md 幾列命名表；base/cmd/decl/main.json 的 _note 行號跟著刪掉的那列減一。

## 誰做的

sol7 寫（A 程式與測試、B 規範與手冊；B 另替 hook、hook-tool、park、timeout 四檔補一條必要的 agent status 探針，不然腳本改選用後整檔都是選用）；opus 帶隊、搬檔、審、退回無關改動、跑測試、補 test/README.md 兩處。
