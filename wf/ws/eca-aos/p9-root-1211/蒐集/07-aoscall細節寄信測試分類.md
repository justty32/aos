蒐集員⑦（sonnet）：aoscall／aoscaller 要帶進新指令的細節行為、寄信現在的完整流程、E/tests 每支的目標分類、T 與 py 怎麼用自己的往下找，給實作計劃.md 當底稿（12-11，只讀蒐集）。

# fill-3 細節蒐集（只讀，事實＋檔:行；E＝proto9/experiments/agent-1207，T＝proto9/tool）

## 1. aoscall 一次呼叫的細節行為

### 1.1 E/aoscall（118 行）
- 失敗只印一行不印 traceback（quiet_fail）：E/aoscall:9-18；掛在 sys.excepthook（:18）。輸出 `error: aoscall: <例外名>: <一行訊息>` 到 stdout、exit 1；KeyboardInterrupt 直接 `os._exit(130)`（:11-12）。一行化用 `L.one_line`（E/aosargs.py:113）。
- 無參數：stdin、stdout 都是終端機 → `aoscallsh.enter()` 起子 zsh（exec，無 zsh 回 127）（E/aoscall:20-23）；否則印用法、exit 2（:24-25）。
- argv 前處理：`add_from`（:29-50）——AOS_AGENT_SELF 為絕對路徑、且目標是 `agent say|ask|chat`（三種切法）、argv 的 `--` 之前沒有 `--from` 才補 `--from $AOS_AGENT_SELF`。
- `attach_cut`（:53-62）＋終端機分支（:66-84）：`X eca open -a/--attach` 且 stdin、stdout 都是終端機 → 先去掉旗標呼叫 `L.call_capture`（:70），取最後一行當螢幕名，rc==127 多印一句說對方沒跑（:75-77），rc!=0 直接 exit rc（:78-79），名字不是 `aos-eca-` 開頭 exit 1（:81-83），`ecalib.attach(name)` 不返回（:84）。非終端機：旗標照原樣送下去（:85）。
- 找不到可叫的：`L.nothing_to_call(root)` 寫到 stdout，exit 127（:86-89；文字在 E/aosfind.py:135-136）。
- 自我執行（kind=exec）：`os.dup2(1,2)`（stderr 併 stdout，規則 7）後 `os.execv`（E/aoscall:92-95）；execv 失敗（OSError，如有 x 位元但不是程式）印一行英文、exit 126（:96-99）。
- 寫出遇 BrokenPipe：`write()`（:105-114）捕 BrokenPipeError，記進 `closed`，之後的輸出安靜丟掉；返回碼仍是對方的（:106-107、:113-114）。
- stdin 泵不等：結尾 `os._exit(rc)`（:118），不等 stdin 泵執行緒（可能卡在終端機）。
- 起手 `sys.stdout.flush()`（:91）再進呼叫。
- 串流呼叫交給 `L.call_stream(root, argv, sys.stdin.buffer, write, r)`（:117）；stdin 若是終端機，並沒有特別處理——就是照常 `_read1` 讀（E/aoscaller.py:46,74），只有「無參數」與「eca open -a」兩處看 isatty。

### 1.2 E/aoscaller.py（226 行）——逐項
- 返回碼總則（docstring）：E/aoscaller.py:10-13；call_capture 的:119-125。
- 126／127／125／2 各自出現處：
  - 127：沒東西可叫——call_stream :15-17；call_capture :130-131；nostart 模式下「沒東西或是普通檔」也回 127（:127-129）。
  - 126：自我執行起不來 Popen OSError——call_stream :39-41、call_capture :158-161；.sock 連不上——call_stream :66-68、call_capture :203-207；.in/.out 用不了——call_stream :30-32、call_capture :150-153；普通檔讀不了——`_read_file` E/aostrail.py:155-161；aoscall 自己 execv 失敗 E/aoscall:96-99。
  - 125：回覆沒有收尾 `\0exit N\n`——常數 E/aostrail.py:7；`Untrail.end()` :48-56；`untrail_text` :80-86；英文訊息 `no_trailer_text` :67-77（root 本身就是 socket 檔時不編造 log 路徑 :74-75；否則指向 `<root> log`／`<root>/log` :76-77）。
  - 124：逾時（`timed out after N s`）、130：取消（`cancelled`）——call_capture `why()` :138-141；只有 call_capture 有，call_stream 沒有逾時與取消。
  - 2：用法錯——aoscall 無參數非終端機（E/aoscall:24-25）；`BAD_LINE_RC = 2`（第一行不合格，接收端用，E/aosargs.py:40、:99-103）。
- 長路徑 sock：`unix_addr`（E/aosfind.py:7-15，EINTR 重試）＋`addr_once`（:18-25）：路徑 <100 bytes 直接用；否則開上層夾 fd、改走 `/proc/self/fd/<fd>/<檔名>`，finally 關 fd。call_stream :64、call_capture :200 都經 `unix_addr(target, c.connect)`；mail-exec 的 running() 也用（E/mail-exec:21）。
- 連線逾時：`c.settimeout(5)` 連線期（call_stream :63；call_capture :199），連上後 call_stream 改 `settimeout(None)`（:65）、call_capture 改 `0.05` 輪詢（:208）。
- 第一行 argv 寫法（規則 3a）：`argv_line`/`_quoted` E/aosargs.py:44-55（空字串、以 `"` 開頭、含空白者寫成 JSON 字串）；接收端 `read_argv_line` :58-96，壞行 `LineError`。
- 自我執行的 stdin：call_stream 開泵執行緒把 in_file 寫進 p.stdin 後關（E/aoscaller.py:43-57，吞 OSError/ValueError）；stderr 併 stdout（:38）；**不**開新 session、不 killpg。
- .sock 的 stdin：泵執行緒 `c.sendall`，結束 `shutdown(SHUT_WR)`（:71-84）；讀端 `recv(65536)` 餵 `Untrail`（:85-95）；OSError 當讀完（:88-90）。
- Untrail 串流保留最後 `HOLD=16` bytes 直到回覆結束（E/aostrail.py:8、:32-46）；`split_trailer` 只認最後一個、N 0-255、不允許前導 0（:19-29、:9）。
- .in/.out 單次呼叫 `inout_call(base, argv, data, end, cancel)`：E/aostrail.py:93-152。流程：非阻塞開 `base+'in'` 寫，ENXIO（沒人讀）重試至 5 秒，之後 raise OSError（:100-110）；到期/取消 raise TimeoutError（:108-109）；寫 `argv_line+data` 後關（:111-115）；用執行緒阻塞開 `base+'out'`，到期時自己以 O_WRONLY|O_NONBLOCK 開一下 .out 解卡（:116-135）；`select` 讀到對方關閉（:138-152）；回原始回覆（含收尾）。base 是 `N/.` 或 `N.`（:94-96）。
- 「起不來」判斷 `cannot_start_why(root)`：E/aoscaller.py:105-114——不存在 `no such file`／斷鏈 `a broken link`／夾但沒可用 .exec/.sock/.in-.out／其他 `not executable and not a socket`。僅在 `nostart` dict 傳入時用（call_capture :127-129 設 `nostart['why']` 回 127；:151-152、:159-160、:205-206 在 126 路徑設 why，格式 `<target>: <strerror>`）。
- 逾時／取消／killpg：`killpg(p)` E/aoscaller.py:98-102（SIGKILL 整個 process group，OSError 吞掉）；exec 啟動用 `start_new_session=True`（:157）；等待迴圈 `p.wait(timeout=0.03)` 輪詢、到期呼叫 killpg 再 `p.wait()`（:179-191）；`partial=True` 則回已印出的部分而非 `timed out`（:188-190、:213-214）。.sock 路徑到期只 `c.close()`（沒有行程可殺）（:211-215）；.in/.out 到期 TimeoutError → `why()`（:148-149）。

### 1.3 call_capture／call_stream 參數與回傳（E/aoscaller.py）
- `call_stream(root, argv, in_file, write, r=None)` :9——in_file 讀 stdin（可 None）、write(bytes) 收輸出、r＝已解析好的 (kind,target,rest)。回傳 int 返回碼（只回碼，內容走 write）。
- `call_capture(root, argv, data=b'', timeout=None, cancel=None, env=None, procs=None, cwd=None, nostart=None, partial=False, stderr=subprocess.STDOUT)` :117-118。
  - data：整份 stdin（bytes）；timeout：秒，None＝不限（`end = time.time()+timeout if timeout`，:133）；cancel：有 `.is_set()` 的物件（threading.Event）（:136）；env/cwd：只對自我執行（:157）；procs：集合，Popen 後 add、finally discard（:162-163、:194-195），供外面殺；nostart：dict，見上；partial：逾時/取消回已輸出部分；stderr：自我執行的 stderr 去向（預設併 stdout；tooldef 用 DEVNULL 之類 :125 註解）。
  - 回傳 `(int 返回碼, str 文字)`，文字 utf-8 `replace` 解碼（:144、:196）；收尾已剝掉（`untrail_text`）。
- 同檔使用端：agentmail 寄信 E/agentmail.py:260-261（timeout=30, procs, cwd）。

## 2. 寄信現在的完整流程

### 2.1 寄件人
- 信的 `from` ＝ `self.proc`（E/agentmail.py:258；self.proc 於 E/agent.py:29 為 AOS_PROC_SELF 的 proc 根絕對路徑）。信的欄位：`id`（寄件端編號）、`from`、`to`、`at`（L.now_ts()）、`status`、`title`、再併 extra（text、re…）（:258-259）。
- 收件端 `to`：`--to` 取 `os.path.normpath`，或 `--re N` 時取被回覆信的 `reply_to` 或 `from`（必須 `/` 開頭）（:241-254 一帶）。
- 編號 `mail_alloc()` 取號，即使最後沒寄成也用掉（E/agentmail.py:22-26、:257）。
- 這裡是 agent 內部（self.mail_send，E/agentmail.py:190）；工具側 mail_send 另走 T/lib/aostool/mail.py:51（呼叫 `$AOS_AGENT_SELF agent mail <argv>`）。

### 2.2 投遞
- 寄出＝`L.call_capture(to, ['agent','mail','put'], <信 JSON bytes>, timeout=PUT_TIMEOUT, procs=self.children, cwd=self.cwd)`（E/agentmail.py:260-261）；`PUT_TIMEOUT = 30`（:7）。所以走規則 4 往下找：`to/agent/mail/.exec`（mail-exec）會先於 `to/agent/.sock` 被找到（E/mail-exec:1 註解；E/agent.py:195-203 `place_mail_exec`）。
- mail-exec 跑著時（E/mail-exec:29-35）：`running()`（:14-26）＝ `X/agent/.sock` 是 socket 且 `connect`（timeout 2 秒、經 `L.unix_addr`）成功；成功則 `L.call_stream(ASOCK, ['mail']+argv, sys.stdin.buffer, write)`，`os._exit(rc)`（注釋：不等 stdin 泵，否則 python abort 134）。X 的收尾被剝掉、N 當自己的返回碼。
- 收件 agent 內處理 `put`：E/agentmail.py:78-90——有多餘參數 UsageError；`check_letter` 不合格回 1 `mail put: not taken: <why>`；先 `mail_take_spool()`、再入箱、`save()`、發 `new_mail` 事件、回 0。
- 停著／睡著時（E/mail-exec:36-47）：只有 `put`——argv 長度必須為 1（否則 exit 2 `usage: mail put ...`）；`M.check_letter(stdin)` 失敗 exit 1 `mail put: not taken: <why>`；通過則 `M.spool_put(X, json)` 寫進 `X/agent/mail/spool/`（E/mailspool.py:98-108：先寫 `.<名>.tmp` 再 `os.replace`，名為 `time_ns:020d-pid.json`），印 `<X> is not running; the letter will be read when it starts.`（E/mailspool.py:119-120）exit 0。
- 停著時其他 mail 指令：不在 (`put`,`send`,`ls`,`show`,`rm`) 之內 → exit 2 `unknown call "mail ..." (nothing done); usage: ...`（E/mail-exec:48-51）；在其內 → exit 1 `<X> is not running, so "mail <cmd>" cannot be done now (only put works ...). Start it first ...`（:52-55）。
- 起來後收信：`mail_take_spool`（E/agentmail.py:28-50）——按檔名排序；讀不了的跳過、檢查不過的刪掉並寫一行 log（只寫原因）；成功的取號入箱；啟動時 E/agent.py:253 呼叫，每個 mail 指令前也呼叫（E/agentmail.py:84、:91）。`spool_files` 跳過 `.` 開頭（E/mailspool.py:111-116）。
- 信格式檢查 `check_letter`：E/mailspool.py:71-95（JSON 物件、必有 id/from/to/at/status/title、status 六種之一、title 單行非空；`MUST`、`STATUSES` :63-64）。

### 2.3 轉的時候對方沒回完（125／斷線）
- mail-exec 轉發用 `call_stream`，其 `.sock` 路徑：recv 遇 OSError 當讀完（E/aoscaller.py:88-90），`Untrail.end()` 沒收尾 → 回 125 並把 `no_trailer_text` 英文（`error: the reply from <target> ended without its closing "exit N" ... see its log`）寫進 stdout（E/aostrail.py:48-56、:67-77）。mail-exec 沒有另外處理，直接 `os._exit(125)`（E/mail-exec:35）。
- 寄件端看到 rc=125：`call_capture` 的 .exec 分支只拿 `p.returncode` 與輸出（E/aoscaller.py:196）；`mail_send` 的 `rc != 0` 分支（E/agentmail.py:262-269）：記 log `letter N to <to> was not taken (exit rc)`（不含標題與內文，:263）；去掉輸出開頭的 `error: `（:264-266）；`rc` 為 3 或 4 改成 1，其餘（含 124、125、126、127）原樣回（:267）；訊息 `mail send: <to> did not take the letter (its put exited <rc>); not sent, nothing kept here (send it again if you want):\n<對方訊息>`（:268-269）。沒有重試，也不留副本、不判斷「其實可能已入箱」。
- 逾時（30 秒）：call_capture 殺 mail-exec 行程組並回 124 `timed out after 30 s`（E/aoscaller.py:186-191），再走同一個 rc != 0 分支。
- 收件端不存在或連不上：126／127 同樣原樣回（nothing to call 訊息見 E/aosfind.py:135-136）。

### 2.4 回給寄件人的返回碼與訊息（E/agentmail.py）
- 成功：`<put 的輸出（若有）>\n<n>\n`，回 0（`said` :273、`out.write` :274、`return 0` :275）；`--keep` 時另存一份 `dir:'out'`（:270-272）。若對方停著，put 的輸出是 `<X> is not running; the letter will be read when it starts.`，會出現在編號前面。
- 失敗各例（rc=1，`mail_reply` 在 rc≠0 時加 `error: ` 前綴，:146-148）：`mail send: no title ...; nothing sent`；`--re N` 查無收到的信 `mail send --re N: no received letter N (...)`；`--re` 的信沒有 reply_to／from；`mail send -j: "re" twice ...`；`"text" must be a string`。
- 工具側改寫：T/lib/aostool/mail.py:56-58（send 失敗且帶 re 且輸出含 `no received letter` 時加提示）、:59-60（ls 空輸出補 `[no letters]`）。

## 3. 測試分類（E/tests/*.sh）

判法：用 `grep` 取每個 `"$C"` 後的第一個詞，依變數定義分：
(a) 有 sock 的本體：`$K`、`$K<數字>`（kernel 根，run.sh:17、各測試 `K20=$W/K20` 等）、`$WC`/`$W<數字>`（webchat 根，39-webchat-llm-conv.sh:43）、`newagent` 設的 `$P`（E/tests/fixtures.sh:224）與各測試 `PX=$P`／`X..=$K/kernel/procs/$ID`／`A18..`／`E19`／`L17`（kernel exec 起的 proc 根）、`$W/io*`、`$W/both`（.sock/.in-.out 固定件，fixtures.sh:195-199）。
(b) 原始碼夾：`$S`（run.sh:11＝defs/alice）、`$SX/$SN/$SF/$SD/$F/$F2`（測試裡 mkdir＋`ln -s $ME/agent-src $X/.exec`，如 04-agent-source.sh:26,38,56；09-tools.sh:63；08-llm.sh:52）、`$S/agent`、`$W/src-*`、`$W/s40a`。
(c) 普通檔／程式檔：`$ME/tools/...`、`$W/text*`、`$W/no/such/...`。
(d) 看不出來：`$W/look`、`$W/deep`、`$W/shallow`、`$W/solo*`、`$W/badaosm`（01 測往下找用的臨時樹，內容混合）、`$R17/*`、`$1`、`$r`、`$(...)`。
一律標「約」：只算以 `"$C"`（有引號）開頭的呼叫；未帶引號的 `$C`、在 `bash -c` 內以 `$0` 呼叫的、以 helper（x/xt/tc）包的未被算入；變數若被重設（如 PC、PB 在不同檔意義不同）按名稱歸 a。

| 測試檔 | 行數 | a | b | c | d | 備註 |
|---|---|---|---|---|---|---|
| 01-call-format | 81 | 25 | 6 | 2 | 17 | 約；整支在測往下找／規則 4／3a，d 多為臨時樹（look/deep/shallow/badaosm）；`$SK=$W/sk/fix` 的 sock 固定件算 a |
| 02-kernel | 84 | 38 | 0 | 0 | 1 | |
| 03-proc | 29 | 20 | 0 | 0 | 0 | |
| 04-agent-source | 91 | 11 | 35 | 0 | 0 | 測來源夾（.exec 連 agent-src） |
| 05-talk | 49 | 35 | 0 | 0 | 0 | |
| 06-ctl-status | 55 | 37 | 0 | 0 | 0 | |
| 07-history-system | 41 | 31 | 0 | 0 | 0 | |
| 08-llm | 57 | 33 | 2 | 0 | 0 | |
| 08a-ask-no-wait | 45 | 30 | 0 | 0 | 0 | |
| 08b-litellm | 25 | 6 | 0 | 0 | 0 | |
| 08c-chat-no-wait | 38 | 18 | 0 | 0 | 0 | |
| 09-tools | 81 | 56 | 1 | 3 | 0 | |
| 10-hooks | 117 | 74 | 2 | 0 | 0 | |
| 11-emit | 28 | 19 | 1 | 0 | 0 | |
| 12-goal | 107 | 80 | 0 | 1 | 0 | |
| 13-end | 16 | 1 | 0 | 0 | 0 | |
| 14-round9 | 213 | 98 | 1 | 0 | 0 | |
| 15-round11 | 118 | 32 | 0 | 0 | 6 | d 為 `$W/solo15`（單一 sock 的臨時夾，含 `/.sock`）；整段部分在測往下找（15.x solo） |
| 15b-round11-agent | 233 | 129 | 6 | 0 | 0 | |
| 16-round12 | 162 | 83 | 0 | 0 | 1 | |
| 16b-round12-timer-mail | 213 | 130 | 0 | 0 | 1 | 信件寄送測試（MA/MB/MC） |
| 17-round13 | 250 | 110 | 0 | 0 | 0 | |
| 18-round14 | 25 | 7 | 2 | 0 | 0 | |
| 19-aos-mcp | 136 | 12 | 0 | 0 | 0 | 多數呼叫在 aos-mcp 內 `$C`（未帶引號，grep 數到 12 次 `$C`） |
| 20-round15 | 153 | 63 | 0 | 0 | 0 | 規則 4 deep first，用 X/A/E/L 的 proc 根 |
| 21-round16 | 276 | 68 | 2 | 0 | 0 | |
| 22-round17 | 186 | 41 | 1 | 0 | 4 | 規則 3a；d 為 `$R17/{ex,srv,io,tree}` 臨時樹，整支在測 sock／.in-.out 的引號 |
| 23-catchup | 37 | 6 | 0 | 0 | 0 | |
| 24-attach | 72 | 5 | 0 | 0 | 0 | 測 eca open -a（aoscall 終端機分支） |
| 25-stopclose | 59 | 18 | 0 | 0 | 0 | |
| 26-revive | 42 | 12 | 0 | 0 | 0 | |
| 27-nocli | 29 | 0 | 0 | 0 | 0 | 不呼叫 aoscall |
| 28-kernkern | 61 | 22 | 0 | 0 | 0 | |
| 29-pits | 45 | 14 | 0 | 1 | 0 | 含「aoscall 對有 x 的文字檔」 |
| 30-ext | 98 | 41 | 0 | 0 | 0 | |
| 31-ext-domain | 56 | 34 | 0 | 0 | 0 | |
| 32-ext-meta | 56 | 17 | 0 | 0 | 0 | |
| 33-ext-subdomain | 36 | 13 | 0 | 0 | 0 | |
| 34-ext-register | 38 | 20 | 0 | 0 | 0 | |
| 35-webchat-core | 76 | 42 | 0 | 0 | 0 | 目標為 `$WC` |
| 36-webchat-more | 160 | 69 | 0 | 0 | 1 | |
| 37-webchat-hook | 120 | 56 | 0 | 0 | 0 | |
| 38-webchat-llm-once | 99 | 0 | 0 | 0 | 0 | 沒有 `$C` 字樣，走 webchat 自己的 helper |
| 39-webchat-llm-conv | 130 | 2 | 0 | 0 | 0 | 多走 helper（w39 等） |
| 40-wca | 91 | 35 | 0 | 0 | 2 | d 為 `$W/s40a`（其實是 mk40 造的來源夾，應歸 b） |
| fixtures.sh | 224 | 1 | 0 | 0 | 0 | 非測試，newagent 定義於 :224 |
| lib.sh | 33 | 0 | 0 | 0 | 2 | 非測試，`ast()`（:12）內 `"$C" "$1" agent status`（目標為參數） |
| nocli.sh | 40 | 0 | 0 | 0 | 0 | 守衛 |
| shell.sh | 207 | 0 | 0 | 0 | 0 | 測 aoscallsh（zsh），不以 `"$C"` 呼叫 |

另：run.sh 69 行（E/run.sh:11 `C=$ME/aoscall; S=$ME/defs/alice`；:27-65 依序 source 各段；13-end 最後）。tests 全部（含非測試檔）合計 5952 行（含 aoscall 等 14 支主檔，見 wc 總行數）。

## 4. T/test.sh 200-240 與 T/lib/aostool/mail.py

- T/test.sh:217-230 測 `aostool.call`（往下找）：`pc()` 以 `python3 -B -c` 載入 `$TP/lib` 的 `aostool.call`，呼叫 `call.call(root, argv)`，捕 `call.NotRunning` 印 `NotRunning: ...` 並 exit 99（:219-224）。
  - 4.33（:226）`call(A, llm call hi)` 找到 `$A/llm/call`（deep first）；4.34（:227）`call(A/llm, call hi)` 同；4.35（:228）`..` 不走；4.36（:229）`call(A, state)` 讀 `A/state` 普通檔最後；4.37（:230）`call($W/nobody, agent mail ls)` → NotRunning（exit 99，訊息 `nothing to call`）。
  - 前置：A 為 kernel exec 起的 proc 根（T/test.sh:167），:218 為造 `$A/llm/call` 的夾（:225）。
  - 其餘 4.1-4.32 與 4.38-4.45（:195-215、:232-245）走 mail 工具（`tc` helper）。
- T/lib/aostool/mail.py 用 call.py：只有 `from aostool import call, toolio`（:12）。`main(op, here)`（:42）：
  - `toolio.start/arguments/die` 為 toolio；取 `AOS_AGENT_SELF`，非 `/` 開頭 → `toolio.die("SelfMissing", ...)`（:47-49）。
  - `call.call(me, ["agent","mail"] + argv, data)`（:51）——只用這一個函式，叫「自己的 agent mail」；捕 `call.NotRunning` → `die("AgentDown")`（:52-53）、`OSError` → `die("CallFailed")`（:54-55）。回傳 `(rc, out_bytes)`，輸出直接 `sys.stdout.buffer.write`，`sys.exit(rc)`（:61-63）。
  - T/lib/aostool/call.py：`call(root, argv, data=b"", timeout=120)` :173；`NotRunning` :22；`resolve` :76；`_sock` :109、`_inout` :132、`argv_line` :163、`_strip` :101；exec 分支 `subprocess.run(..., timeout)`，逾時回 124（:182-186）；rc 超出 0-255 改 1（:187）；T/ 內只有 mail.py 用到它（grep）。

## 5. proto9/py/ifacekind.py 與 ifacecall

- ifacekind.py:15 `import ifacecall`；使用處 :89-102（`tell(name, k, target, judge, readonly)` 起於 :76）：
  - 先看 target 存在（:78-80）；若 kind 有 ext 且 target 是夾且 meta 的 `ext` 登記了 → FIT（:81，`registered` 在其上）。
  - 其餘 calls 必須都在 readonly 白名單，否則 `Broken`（:82-85）；沒有 calls 又沒登記 → NOFIT（:86-88）。
  - 對 `k["calls"]` 逐一 `ifacecall.call(target, c.split(" "), judge)`（:90）：回 None → NOFIT「nothing there answers」（:91-93）；`(rc,out)` 的 rc!=0 → NOFIT 並引第一行（:96-98）；最後一個 call 且 kind 有 `first` 清單時，輸出第一行不在清單內 → NOFIT（:99-102）。
  - 用來判斷「target 是不是某 kind（agent/kernel/eca...）」，即未登記時以真正的唯讀呼叫（如 `agent status`、`kernel ls`、`eca ext ls`）判。
- ifacecall.py（py/ifacecall.py）：自帶一份 resolve（:52）、`method`（:22）、`argv_line`（:77）、`connect`（:84）、`untrail`（:91）、`call(root, words, judge)`（:100-130 後）。exec 走 `judge.run`（py/ifacejudge.py:58，stdin DEVNULL、stderr 丟掉、start_new_session、逾時殺整組、期限由 judge 管）；.sock 連線 timeout 取 judge.deadline（:115-121）；.in/.out 一律 `Broken`（:110）；普通檔有 rest 引數時回 None（:105）。
- 測 ifacecall 的找法：py/ 下沒有單獨測 ifacecall 的檔（grep 只有 ifacekind.py 引用）；間接由 `py/test-kind.sh`（section 10，經 `ic iface check <kind> <target>`）涵蓋：
  - 10.1-10.6（:7-12）夾內 .exec 假 agent 回 `agent status`／`kernel ls`／`eca ext ls`；10.15（:24）普通檔回 None；10.16（:25）`X/agent/status` 普通檔；10.17（:26）target 不在；10.21（:32-33）逾時；10.22-10.24（:34-56）.sock 有／沒有收尾（無收尾→ exit 2 `without its trailer`）；10.6 驗證呼叫時不洩漏 AOS_PROC_SELF／AOS_AGENT_SELF。
  - py/test.sh:145 的 8.2 只驗 readonly 預設清單。
