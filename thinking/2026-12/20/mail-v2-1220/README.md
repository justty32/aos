這夾是線 mail-v2-1220 的紀錄：信只剩 id、from、to、title 四個必要鍵，status 整個拿掉，其餘鍵想加啥就加啥。

# mail-v2-1220：信的必要鍵減到四個、刪 status

← [12-20](../README.md)

## 他的原話（12-20）

- 「太多了，只留下id,from,to,title作爲必要，剩下全部選填。status刪掉。」
- 「然後因爲是json，所以想加啥就可以加啥」

## 定下的做法（照原話；慣例的選擇寫在這）

- 必要鍵：`id`、`from`、`to`、`title`（title 規則不變）。其餘全選填，讀的一方（put、ls、show、開機收信、notify、各工具）都不要求。
- `at`：選填；`send` 照舊自己填（慣例，不礙事）。`ls` 沒 `at` 的印 `-`。
- `status`：從規範拿掉（六個值、「終局回覆」那段、`send --status`、`ls` 那一欄、各處檢查）。舊信帶 `"status"` 就只是不認得的鍵，照收照留不讀。`send --status` 成了不認得的旗標，退 2。
- 想加啥就加啥：put 與開機收信不擋、不丟不認得的鍵；`send -j` 什麼鍵都照帶，只擋 send 自己填的 `id`、`from`、`at`；`"to"` 寫在 JSON 裡等於 `--to`，兩邊都給就退 2（同 `topic`、`re` 的「不可兩邊都給」）；`ls -j`、`show -j` 原樣印；`show` 不帶 `-j` 時已知鍵之後把其他鍵一行一個印出（值是 JSON）；aos-mcp `mail_send` 收 `extra`（一個物件）照帶。
- 原本讀 status 分輕重的地方改讀標題開頭那個字（拿掉結尾一個 `:`）：attention 轉信（`NEEDS-USER`／`BLOCKED` → ask open、`REQUEST` → ask do、`DONE`／`PROGRESS` 回信算收據）、mail_gate 的例子改用 title glob、管家 prompt。
- 程式自己寄的信：原本固定 `FAILED` 的（peer 退信、attention 的過期/放棄通知、timer_failed 掛鉤）標題開頭加 `FAILED: `；原本固定 `DONE`／`PROGRESS`／`REQUEST` 的直接拿掉，不加字。
- wf 的回報規矩（user.md「被派出去的 agent」第 8 條等）：標題開頭寫 `DONE: …`／`BLOCKED: …`／`NEEDS-USER: …`。

## 地圖（`grep -rn -- '--status\|"status"\|REQUEST\|NEEDS-USER'` 篩過，只留信的）

規範（英文，中文用 spec-zh gen 重產）：

- `proto9/spec/agent/mail/`：readme.md、impl.md（mail_gate 例子）、main/main.md（Letters、status 整段）、main/send.md、main/detail.md（put、send -j、ls 欄、show、mail_notify 例）、main/event.md（new_mail 欄）
- `proto9/spec/agent/attention/as-attention.md`（status 對照表）、main-user.md（過期通知 FAILED、收據）
- `proto9/spec/other/peer/main.md`、main-detail.md（FAILED 退信、給窗口的 PROGRESS）、wire.md（例子）
- `proto9/spec/llm/kernel/impl/notify.md`（llm line 的信 status PROGRESS）

程式：

- 信箱：`proto9/lib/agent/mail/` mailspool.py（MUST、STATUSES、檢查）、agentmail.py（send 旗標、-j 禁鍵、ls 欄、show 鍵序、new_mail 欄）、mail_notify、mail_gate、mailgatetell.py、mailgaterules.py
- 說明：`proto9/lib/agent/agenthelpflags.py`、agenthelpagent.py
- aos-mcp：`proto9/tool/lib/aostool/mail.py`、`proto9/tool/base/mail_send/tooldef.json`、`mail_ls/tooldef.json`
- 寄信的程式：`proto9/lib/agent/agentextllm.py`、`proto9/lib/llm/kernel/llmktell.py`、llmkhost.py、llmknote.py；`proto9/lib/agent/butler/` mailcopy.py、mailtranslate.py、butlersail.py、docs/mailcopy.md；`proto9/lib/agent/attention/` attention_fwd.py、attention_host.py、attention_user.py、me；`proto9/tool/peer/` peernode.py、peertrip.py、peerunload.py、peerload.py、README.md、eca-peer/agent/system.md
- 安裝與手冊：`proto9/install/eca-butler-system.md`、`proto9/install/handbook/mail.md`
- wf 工具：`wf/tools/chores_out.py`
- 測試：新的 `proto9/test/mail/`（原本沒有信的測試）
- aos-private（他的私庫，只改不交）：`tg/tgpoll.py`、`tg/butler-system.md`、`butler/agent/system.md`、`tg/docs/02-routing.md`、`tg/fake/*.sh`

wf 文件：`wf/workflows/common/user.md` 第 8 條、`inbox.json`、`dispatch/README.md`、`driving-cli-agents.md`、`aos-teams/07…/03-commit.md`、`aos-teams/09`、`dev-env/03-換機.md`（timer_failed 掛鉤）、`testing/03-整套驗法.md`、`team-model/02`、`TEMPLATE.handoff.md`、`wf/public/recipes.md`、`gate與鎖.md`。

不相干、不動：`agent status`、eca peek status、`proc/kernel ls` 的 `"status"`、peer 的 `status` 指令、commit-request 與 hand-in 的 `"status"`、`wf/progress*`、ecakbase 的 BLOCKED、`wf/inbox/done/` 舊信。

## 做完的樣子

- 規範英文 12 頁改完；中文 12 頁全用 `spec-zh gen --out` 產、`adopt` 收（含原本不在 `.gen` 的手寫頁，現在都在 `.gen` 裡）。
- 新測試 `proto9/test/mail/mail.sh`（21 項，登記進 `test/run`）：四鍵的信收得下、`ls` 的 at 欄印 `-`、`show` 看得到；帶 `status` 的舊信照收、`show -j` 原樣；`send` 不帶 `--status` 可寄；`send --status` 退 2；巢狀物件與陣列的鍵經 `send -j` → `show -j` 原樣；`-j` 給 id/from/at 被擋、JSON 的 `"to"` 可代 `--to`、兩邊都給被擋；少 title 或 to 的信 put 拒收。
- 全套 `proto9/test/run`（暫存 home）：433 過、0 不過。
- mail_gate 規則檔若還有 `"status"` 欄：整份規則檔被當成讀不了（照舊的「不認得的欄」處理），全部信 hold，log 一次。活樹目前沒有登記 mail_gate、也沒有 mail-gate.json。
- aos-private（他的私庫）：改動做成 patch 後已還原（活的管家、tg 直接跑那些檔，而舊安裝的 `mail send` 還要求 `--status`，先改會壞）。patch 在 `/tmp/claude-1000/s/532139953046/scratchpad/aos-private-mail-v2.patch`（重開機會清），12 檔：`butler/agent/system.md`、`tg/butler-system.md`、`tg/butler-system-hands.md`、`tg/docs/02-routing.md`、`tg/tgpoll.py`、`tg/tgletter.py`、`tg/tg-words.json`、`tg/fake/` 五支；套上後 tg 的 fake 測試 149 項全過。

## 換版後活樹要重做的（唯讀查過，沒動）

- chores 的 `timer_failed` 掛鉤（`repo-aos/kernel/procs/chores`）：argv 帶 `--status FAILED`，換版後會退 2。改成 `X agent hook timer_failed add -- '$AOS_HOME/bin/aos' req <chores> agent mail send --to <main> --topic chores FAILED: chores timer failed`（照 `wf/workflows/dev-env/03-換機.md` 新寫法）。
- chores 的三個鐘（morning、wrapup、scratch）跑 repo 裡的 `wf/tools/repo-check`、`scratch-sweep`，寄信走 `wf/tools/chores_out.py`：本線交件後它不帶 `--status`，**換版前**舊安裝會拒收（退 2），頁面照寫、只是那封信寄不出；換版後自動好。不用重登記。
- 使用者的 `mail_copy` 掛鉤（`user`）：指向 `$AOS_HOME/lib/agent/butler/mail_copy`，argv 沒有 `--status`，換版後自動用新版，不必重做。
- 各 agent 的 `mail_notify` 掛鉤都連到 `$AOS_HOME/lib/agent/mail/mail_notify`，換版自動跟上。
- 管家與 tg：換版同時套 aos-private 那份 patch（上面）。tg 的 `.decl/tg.json` 沒有 status。
- `X/.decl/agent.json`（v1 留下的、列著 `--status` 的 enum）沒人讀，不用管。
- alt 信箱裡 12-20 那封派工信叫它用 `--status DONE` 回報：換版前照舊可用；換版後同樣的指令會退 2。

## 要重建什麼

舊信不用動：帶 status 的照讀。活樹裡登記了 `--status` 的掛鉤、鐘、設定，重裝後要改（清單見交件回報與 next-reinstall）。
