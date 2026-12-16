這份是 12-16 把叫法統一（base/call）在 agent 這邊的程式跟上的工作筆記：改了什麼、自己定的、還沒做的、規範哪裡不清楚。

# impl-agent-1216：agent 這邊跟上叫法統一

← [12-16](../README.md)

依據：spec-new/base/call.md、call-detail.md（12-16 commit 32a12cef0）與 agent/eca/main-screen「open -a」、agent/eca/as-eca、agent/mail/main/send、agent/source「Read-only defaults」、proc/main「A proc with a sock also accepts help」（別人同時改的）。範圍是 `proto9/experiments/agent-1207` 的 agent、eca 的畫面那半、mail、ext；kernel 那一級、aos 指令、eca-llm、eca/claude 是別人的。沒 commit、沒裝進活樹。

## 做了什麼

| 檔 | 改了什麼 |
|---|---|
| agenthelp.py（新） | 每一級收的字一張表（X、ctl、cwd、agent、agent ctl／history／system／llm／tools／hook／hook &lt;事件&gt;／goal／timer／mail、eca、wca）；`<級> help` 印「字 TAB 一句話」回 0；封閉的一級打錯字回 2、印這一級收的字。沒帶的（kernel、eca、wca、goal、compact、timer、tools call）不列，但字照收，讓它走原本那句說明。文字用 kernel 那隊新加的共用 `aoshelp.py`（經 aoslib） |
| agentcalls.py、agent.py | `handle1` 一進來先過 `help_check`；`X/agent/.sock` 改成走 `handle(['agent'] + argv)`，兩條路同一套 |
| extdom.py | `ext help`（四個 ext 級與 plain kernel 共用） |
| agentbase.py | 事件不能叫 `help`（base/hook「List the events」） |
| eca-attach | 不是 `open -a` 的字原樣轉成請求 `eca <字>`（stdin 也轉、返回碼照轉），所以 `aos exec X eca help` 等於 `aos req X eca help` |
| agenteca.py | 請求帶 `-a` 一律先回 2（以前 llm 不是 eca-llm 時先回 1），那句改成 `aos exec <根> eca open -a` |
| maildoor.py、mail-exec、mail-put、mailspool.py | 信門的 .sock、投遞程式、mail-put 收 `help`（一行 `put`） |
| agentmail.py、mailspool.py 等 | 印出來的錯誤字句裡的「mail rule 2／3／4」改成 `"Letters"`／`"put" in aos-spec/agent/mail`（只改括號裡的出處） |
| agent-src | `S help`、`S agent help`、`S agent tools help`、`S agent hook help`（agent/source 新加的那句） |
| ecalib.py | 一句 docstring 的 `aos exec X/eca open -a` 改成 `aos exec X eca open -a` |
| README.md | eca-attach 一列改寫、agenthelp 一列 |

順手：碰到的檔第一行超過 200 字的拆短（extdom、agentbase、mailspool、maildoor、mail-exec、mail-put、eca-attach、agent-src）；舊條號、aseca／aswca／askernel、誰哪天說的，在碰到的十一個檔裡改成 spec-new 的標題（十個派一隻 agent 做、agentmail 自己做，只動註解，去掉註解與 docstring 後逐 token 比對過程式沒變）。對不到標題的就寫白話或把版號拿掉；它挑的幾個對應（agent 第 28 條→source「The source has no cwd」、eca 第 6 條→「Blocked while the screen is open」等）沒逐條再核。

## 查過、不用改的

- as-eca「ext rm eca 時畫面開著」：回 0、多一行英文說畫面還開著與怎麼關、之後 `eca close` 回 2，跟規範一樣。
- mail send.md「show and rm」：信箱空的 `show 1`、`rm 1` 回 1，`ls` 回 0，本來就對。

## 測試（~/.aos/scratch/impl-agent-1216，乾淨 env、假模型、替身 claude）

裝一棵在 scratch、lib/agent-1207 連回 repo；起一個 root kernel、兩隻 agent（fake-llm 帶 kernel、goal、compact、tools-call；另一隻宣告 eca）。

- 各級 help 都回 0、行數對；打錯字回 2；`help x` 回 2；`agent say help` 照舊是一句話。
- `X/agent help` 跟 `X agent help` 一樣；信門 sock、`.exec help`、`mail-exec help` 回 0。
- `aos req X eca open -a` 回 2、印 `aos exec <根> eca open -a`；`aos exec X eca help`、`eca bogus`（2）、`eca peek status`（0）、沒終端機的 `open -a`（2）。
- 替身 claude 開了畫面後 `ext rm eca` → 0 加一行提醒；`eca close` → 2；`ext add eca` 再 `eca close` → 0、tmux 伺服器沒了。
- 平常的 ask、mail send／ls／show、timer add／ls／rm、history、goal 都照舊。
- 沒測：真的終端機上 `aos exec X eca open -a` 接畫面（那段程式沒動）。

## 自己定的

- help 不列 `help` 自己，也不列別名（agent 那一級的 `state`、X `ctl` 的 pause／resume 照收不列）；X 那一級照 proc 新條列 `state`、`status` 兩個。
- 哪些算「一級」：有子字的都給 help（含 `ctl`、`cwd`、`agent llm`、`agent system`），動作字底下的參數（`agent say help`）不算。
- 封閉的級：打錯字由 agenthelp 統一回 2；原本各處的 unknown command 那幾句留著沒刪（到不了，但不想在這次動）。
- eca-attach 轉請求時連 stdin 一起轉（跟 `aos req` 一樣）。

## 還沒做 / 交給別人的

- `X kernel help` 是 kernlib 的（kernel 那隊）。
- webchat（交件只查不改）：沒有一級收 `help`（`help` 現在回 2）；其餘見下。
- proto9/install/README.md 第 36 行還寫 `aos exec …/eca-claude/eca open -a`（舊的擺法，現在也還能跑），不在我的範圍。
- 各處留著到不了的 unknown command 字句，之後可以收掉。

## 追加：接上 eca/claude（12-16 協調者交辦）

- agentext：eca 這級可帶 `claude`；agentcalls：`eca claude …` 轉 `ecaclaude.ext_call`（沒帶 claude 一律回它的「does not carry claude」，2）；agenthelp：`eca` 下列 `claude`、新增 `eca claude` 一級（只在帶了才列）。
- agentcompact：帶 compact 項目時 `-k` 回 2 不做事；不留最後 K 條（只留沒答的）；畫面開著回 1（`SCREEN_COMPACT`）；沒對話回 0「nothing to compact」不發事件。`-k` 預設改成「沒給」，沒給才用 6。
- agenteca.screen_make：`ecaclaude.Blocked` → 1、不開；新 `ecaclaudellm.screen_session` 在開畫面前判斷：存過又沒了 → 換新 id、寫 session.json、log、lost.json（由 hook 發 eca_session lost）、recap.json（下一輪補前情）；從沒存過照用原 id；system 變了加 `--system-prompt-snapshot off`。ecalib 已 300 行沒動，邏輯放 ecaclaudellm。
- 動了 eca-claude 的檔：`ecaclaude.screen_merge` 拿掉 `CL.screen_lost`、刪掉 `screen_lost`（原本只記 lost 不換 id，跟 session.md 不合）。
- 測（替身 claude 取自 eca-claude-1216）：上面各條都跑過；兩輪後 compact 送出 `/compact <說明>`、歷史換成摘要；hooks.json 壞 tmux 沒起；help 舊測全過。
- 疑點：C.warn 只寫進已存在的 log，scratch 裡沒看到那行 log（不是我的檔）；compact 項目時「不留 K」是我照 compact.md 讀的，CLI 自己決定留多少。

## webchat 跟 spec-new/webchat 對不上的（只列、沒改；派一隻 agent 讀的，沒實跑）

- 沒有 `help`（W、`webchat`、`webchat hook` 各級）。
- `send -t` 從建 job 才起算，`before_send` hook 的時間沒算進去。
- W 斷線時佇列裡等著的 send 被收掉（回 5 或 1），規範沒這條。
- 「忙」的判法 `ls` 跟 `rm`／`forget` 不一樣（排隊中的算不算）。
- `webchat queue` 也列 rm、reload-page 的 job；跑著那列的秒數從分頁接手算起。
- stopping 時 status 少了 rm-by-hand、max_sessions 兩行。
- 停時還沒送進去的 send 回 1（規範寫 3）。
- 轉接器一次性模式沒帶 `--from`。
- 自己多的：`max_sends`、`reload-page`（回 5 的理由不在規範的表裡）。
- hook 登記不認得的事件回 1（call.md 會要 2）。

## 規範不清楚或可能不對的

- webchat 的 3（送進去了、沒拿到完整回答）跟 base/call 共通的 3（收下了、還沒做完）意思不完全一樣，call.md 不准各領域改 0／2／3 的意思。
- call.md「每一級收 help」的「級」：`ctl`、`cwd`、`agent llm` 這種動作字底下有子字的算不算一級沒寫；我當成算。
- `aos exec X eca open -a`：轉給附的程式時 AOS_OBJ 是 X 還是 X/eca 沒寫（eca-attach 兩種都認得）。
- 信門 `X/agent/mail/door/.sock` 規範沒寫（是我們自己的），也給了 help。
