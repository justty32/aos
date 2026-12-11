蒐集員⑧（sonnet）：mail 規範逐條靠舊呼叫用語的句子、agent 的 sock 收 mail put 的路徑、測試裡直接打 put 的地方、mail-exec 全文摘要，給實作計劃.md 當底稿（12-11，只讀蒐集）。

# fill-4 mail 蒐集（只事實；S=proto9/spec/aos，E=proto9/experiments/agent-1207，T=proto9/tool）

## 1. S/mail 舊呼叫用語逐條

### 1.1 條號範圍與摘要（mail 0.3.0，第1～11條）
- 1 寄件人、收件人都是 agent；寄件人一律是信箱主人（send 不收 --from）；非 agent 要寄經某 agent 的 send；put 不驗寄件人（mail/01:22-25）
- 2 信是一個 JSON 物件：必有 id/from/to/at/status/title，可有 text/re/reply_to，建議 outputs/not_done/decide，其他鍵照留（01:26-30）
- 3 status 只六種，後四種終局，接 REQUEST 要回終局（01:31-32）
- 4 投遞＝呼叫 R agent mail put，整封 JSON 走 stdin；put 的檢查與收下；停著時由 X/agent/mail/.exec 放好（01:36-46）
- 5 put 回 0 就收下；信不叫醒對方；壞信 put 當場拒；已入箱讀不懂的直接刪並寫 log 一行（01:47-52）
- 6 號碼：同一串、接著編、不重用；寄出信的 id＝寄件人信箱號碼（02:58-59）
- 7 send 旗標、stdin 格式、-j、--re、--to、--keep、返回碼與錯誤轉述（02:60-72）
- 8 讀：預設讀完就沒；ls/show/rm；沒有號碼非0；沒信回0（02:73-82）
- 9 事件 new_mail 與預設 mail_notify hook（02:86-90）
- 10 誰能對它 say 誰就能用信箱；信不是授權（02:91-93）
- 11 log 不另開；出錯才往 stderr 印一行；成敗看返回碼，mail 指令一律不往 stderr 印、不用返回碼 3、4（02:94-95）

### 1.2 用到舊用語的句子
- mail.md:3 「需要 基礎通用規範 ≥ 0.1.0…由agent・執行中的本體第56～60條接上」：檔頭依賴
- mail.md:7 「切法：X agent mail <子指令>、X/agent mail <子指令>」：mail 子指令的兩種切法（用「切法」）
- 01:23 「不管是誰叫的send（它的腦經工具、hook、timer、tools call；第10條）」：寄件人是信箱主人，與誰叫無關
- 01:36 「投遞＝呼叫：寄一封信，就是對收件人R叫 R agent mail put，整封信…走stdin」：投遞定義＝呼叫 put
- 01:38 「put：收一封信。是給send叫的；直接叫put的，寄件人照樣要合第1條（put不驗）」：put 可被外面直接叫
- 01:42 「停著、睡著時也收：agent在 X/agent/mail/ 擺一支自己執行的（基礎通用規範・呼叫第2條的.exec）」：.exec 屬呼叫第2條，「自己執行」
- 01:43 「X停著、睡著時，X/.sock、X/agent/.sock 已經拿掉（基礎通用規範・呼叫第3條；被硬收掉的由kernel收，kernel 第30條），X agent mail put 照基礎通用規範・呼叫第4條往下找到它，由叫的人自己執行：照上面檢查，合的就把信放好；等X起來才編號、發new_mail（agent・執行中的本體第58條）」：停著時 .sock 不在→往下找到 .exec→叫的人自己執行放好（舊呼叫第3、4條，「往下找」「自己執行」「.sock」）
- 01:44 「這時返回碼0，stdout印一行英文，例如 X is not running; the letter will be read when it starts.」：停著放好的返回與訊息
- 01:45 「所以put多一種切法 X/agent/mail put。其他子指令要X在跑：落到.exec時返回碼非0，stdout用英文說明X沒在跑」：切法與其他子指令的失敗
- 01:46 「.exec是叫的人自己執行的，不記log（proc 第11條）；出錯照上面寫在stdout」：.exec 自己執行、不記 log
- 01:50 「已經放進信箱的東西後來讀不懂（例如停著時.exec放好的…）」：.exec 放好物後續處理（引用 .exec，未直接用舊條號）
- 02:62 「標題寫在argv後面時，跟旗標怎麼分照agent・執行中的本體第1條」：引 agent 第1條（呼叫格式相關，非舊呼叫條號）
- 02:69 「寄＝對收件人R叫 R agent mail put，整封信當stdin交過去（第4條）」：send 的投遞＝呼叫 put
- 02:71 「返回碼0表示put回了0：對方收下了，或對方停著、由.exec放好了（第4條）」：send 回 0 的兩種意義
- 02:72 「放不進去（叫不動、put回非0）：返回碼非0，stdout用英文說明，put的說明照轉；沒寄出」：「叫不動」用在 send 失敗
- 02:68 「--to只收絕對路徑（照kernel 第9條認）」：非呼叫條，kernel 引用
- 02:86 「事件 new_mail：…用emit發」；02:91 「誰能對它say…（…tools call…timer 第10條）」：非舊呼叫條，僅 say/tools call
- 02:95 「mail的指令一律不往stderr印東西（同agent・執行中的本體第8條…）也不用返回碼3、4」：返回碼慣例
- 「put」字樣另出現：01:38-45、02:69-72、mail.md 無；「呼叫格式」「交給對方執行」「叫得動」在三份 mail 檔中均無字面；「叫不動」只在 02:72。

### 1.3 S/agent/05 第56～60條（agent/05-用量-被停-timer-mail.md:65-71 以後；60 在 :72 附近，已讀到 :70，下列 58～60 為 sed 輸出）
- 56 有 mail 子領域：X agent mail <子指令>、X/agent mail <子指令>；put 另多 X/agent/mail put（mail 第4條）
- 57 X/agent/mail/.exec（mail 第4條）：停著、睡著時要在；擺放時機與放信方式是實作，只有 .exec 位置寫死，因呼叫第4條要往下找得到；X 跑著時落到 .exec 的呼叫（如 X/agent/mail put），.exec 把它交給 X，兩種切法跑著時結果一樣
- 58 信箱列入第26條「接著的設定」；停著時 .exec 放好的信，起來時能收話後先收進編號，發 started 後合成一次 new_mail；起來到該次 new_mail 發完前 mail 子指令等著；之後每次叫 mail 子指令也順便收一次
- 59 預設通知 hook 是 S/agent/hooks/new_mail/notify/mail_notify
- 60 停的時候（proc 第5條、kernel 第3條最多5秒）：呼叫第3條要拿掉的 X/.sock、X/agent/.sock 開始停時先拿掉，不等回完；之後來的 put 照 mail 第4條落到 .exec；手上的 send、put 回完才停

### 1.4 S/map/mail.md（實為 mail 出處對照）與上述相關的列
- map/mail.md:20 v0.1.1 第4條（投遞＝呼叫、put、停著落到.exec）→ 第4條「引用改寫」
- :22 第5條 → 引用改寫；:25 第7條 → 一處引用改寫；:27-30 第9、10、11條與「成敗」→ 引用改寫
- :11、:13 檔頭下開頭三行第三行一處引用改寫、第1條第二行一處引用改寫；:12 「切法」原字
- :36 拿不準1：第7條標題後 `-` 開頭算旗標；:37 拿不準2：檔頭下限本體 ≥ 0.4.0
- :41-47 檔頭的需要：基礎通用規範第4條（呼叫第2、3、4條）；:42 proc .exec 不記 log（proc 第11條）；:44 agent 第56～60、58；:47 沒列的引用：kernel 第30條說明 .sock 為何不在；kernel 第22、23條；擴充 goal 第1條等

## 2. 原型：X 跑著時 `X agent mail put` 走到哪
- 呼叫 X（根）+ argv `agent mail put`：解析規則 aosfind.py:94-120（resolve 往下走 argv，從最深起找可呼叫者）；X/.sock 收全部 argv，X 內部 h_argv → head=='agent' → `h_agent`（agentcalls.py:72-73）→ sub=='mail' → `h_mail`（agentcalls.py:204-205）。
- `h_mail`（agentmail.py:70）先 `while not self.up.wait(1) and not self.stopping`（:76-77，等起來的 new_mail 合成發完）；sub=='put'（:78）：有多餘參數→UsageError（:79-80）；`check_letter(stdin.read())`（:81，mailspool.py:12-35）不合→`mail_reply(out,1,'mail put: not taken: …')`（:82-83）；合→先 `mail_event(mail_take_spool())`（:84），再 `mail_alloc` 給號碼、加入 `self.mail['box']`、`save()`、`mail_event([row])` 發 new_mail（:85-89），回 0 且無輸出。
- 結論（事實）：agent 的 sock 收外面直接發的 `agent mail put`，與 send 內部叫的是同一路徑。send 本身也是用 `L.call_capture(to,['agent','mail','put'],…)`（agentmail.py:258-259）對收件人根叫。
- 切法 `X/agent/mail put`：跑著時由 X/agent/mail/.exec（mail-exec）接，mail-exec:30-35 轉給 X/agent/.sock（argv 前補 'mail'）。X/agent/.sock 收「agent」之後的 argv（agent.py:1 檔頭說明）。
- `.exec` 位置擺放：agent.py:194-197（place_mail_exec）、agent.py:237 呼叫；agentbase.py:28 MAIL_EXEC。

## 3. 直接打 mail put / mail/.exec 的測試處
E/tests/16b-round12-timer-mail.sh（C=呼叫程式，MB=收件人根；除註明外 MB 都跑著）
- :125 檢查 X/agent/mail/.exec 是連到 ./mail-exec 的 symlink
- :129 對 MB 打 `agent mail put`（合法信 LET）→ 預期 0、stdout 空
- :134 `not json` → 預期 1，訊息含 'not taken: not JSON'
- :135 `[1]` → 1，'not a JSON object'
- :136 缺 title → 1，'no "title"'（註「規範沒寫…洞122」）
- :137 status MAYBE → 1，'not one of the six'
- :140 對 `$MB/agent/mail` 打 `put`（X/agent/mail put 切法，跑著）→ 0、無輸出；:141 再 ls 見第2封
- :188 起「stopped」段：:189-193 停著時 put（對 MB，.exec 路徑）→ 0 且 spool 一個檔；:194 停著打 `agent mail ls` → 1，'is not running, so "mail ls" cannot be done now'；:195 停著對 `$MB/agent/mail` put 壞信 `[2]` → 1，'not a JSON object'；:196 迴圈 5 封停著 put；:197 spool 塞壞檔 junk；起來後 6 封入箱、壞檔刪並 log 一行
- :208 起（rule 60）：ctl stop 後 .sock 先沒；:210 停止中打 put → 0，'is not running; the letter will be read when it starts'；:212 起來後 ls -n 1 見 late one
E/tests/20-round15.sh:121 對 E20（agent，eca 螢幕開著）打 `agent mail put` → 0、空
E/tests/21-round16.sh:196 對 X21E 打 `agent mail put` → 0、空（通知併入停著的輪）
install/test-human.sh:14 以 `agent mail send --to`（不是直接 put）、:16-21 對人類 agent 打 mail ls/show，無直接 put
T/test.sh:190,199,206 只經 mail_send 工具；T/lib/aostool/mail.py:51 `call.call(me,["agent","mail"]+argv,data)` 是 send/ls/show，無 put；T/lib/aostool/call.py:6 註解說 X 跑著時 `X agent mail send` 由 mail/.exec 接、再轉 X
其他 install/test*.sh、tests/ 其餘檔未見 `mail put` 或 `mail/.exec`（grep 結果）

## 4. E/mail-exec（59 行）
- :2 檔頭註：說明它是 X/agent/mail/.exec（symlink）；跑著則呼叫往 X/agent/.sock；停著時 put 檢查後放進 spool 回 0 加一行英文；其他子指令回 1 說 X 沒在跑；不記 log；失敗在 stdout 前綴 "error: "；不印 stderr
- :9-11 HERE 不跟 symlink，推 X＝上三層，ASOCK＝X/agent/.sock
- :14-26 `running()`：L.is_sock(ASOCK) 否→False；是則 socket connect（timeout 2）成功→True，OSError→False（即「socket 拒絕＝沒人」）
- :29-35 跑著：`L.call_stream(ASOCK, ['mail']+argv, sys.stdin.buffer, write)`（argv 前補 'mail'），`os._exit(rc)`（不等 stdin pump，因 stdin 開著會 abort 134）。call_stream 見 aoscaller.py:9-100：連不上回 126，訊息 `error: cannot connect to <target>: …`（:81-85）；回覆沒帶結尾 exit N（對方沒回完／斷線）→ 回 125，並寫 `error: the reply from <target> ended without its closing "exit N" (base spec, call rule 6), so this call counts as failed (exit 125). The other side may have crashed or cut the reply short; see its log ("<root> log", …)`（aostrail.py:7、:48-56、:67-77）。mail-exec 對此沒另外處理（直接把 rc 當退出碼）。
- :36-47 停著 put：有多餘參數→訊息 `error: mail put … usage: mail put   (the letter, a JSON object, on stdin)` 回 2；`M.check_letter(stdin)` 不合→`error: mail put: not taken: <why>` 回 1；合→`M.spool_put(X, JSON)` 放進 X/agent/mail/spool，印 `<X> is not running; the letter will be read when it starts.`（mailspool.py:60 not_running_text），回 0
- :48-51 子指令不是 put/send/ls/show/rm 或空→`error: unknown call "mail …" (nothing done); usage: mail put | send | ls | show | rm ...` 回 2
- :52-55 其餘（send/ls/show/rm）停著→`error: <X> is not running, so "mail <sub>" cannot be done now (only put works while it is stopped or asleep: the letter waits for it). Start it first ("kernel start" or "kernel wake" on the kernel that runs it).` 回 1
- 判斷「在跑」只看 X/agent/.sock 能否 connect；沒有看 X/.sock，也沒檢查 state 檔。
- 停著與起來交接：agent.py:253 `mail_take_spool()`、:257 `mail_event(rows)`；agentmail.py:28-50 take_spool（壞檔刪並 log `deleted a letter it could not read (…)`，:44）。
