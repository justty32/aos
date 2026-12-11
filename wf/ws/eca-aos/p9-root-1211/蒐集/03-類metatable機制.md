蒐集員③（sonnet）：現有類 metatable 機制與 aos 指令雛形的檔:行，給匯總.md 當底稿（12-11，只讀蒐集）。

# 蒐集員③：現有「類 metatable」機制與 aos 指令雛形（只蒐集事實，無設計結論）
範圍：proto9/（不含 archive、user-advice）。路徑前綴：S=proto9/spec/aos，E=proto9/experiments/agent-1207，T=proto9/tool。
版本（讀到的）：基礎通用規範 0.4.1（S/base.md:3）、proc 0.5.0、kernel 0.5.1、iface 0.3.0、ext-common 0.8.0、tooldef 0.4.0、aoscall介面（tool-shell）0.2.0、hook 0.1.0、timer 0.2.1、webchat 0.1.0。

## 1. 現有機制

### 1.1 往下找子指令
- S/base/02-呼叫.md:25-33 第4條：根基可先包含 argv 前面的部分，（N/a, b c）＝（N, a b c）；預設從深的開始，叫不動才退一層，最後才是 N；往下走只認單純名字（:30）；叫不動的普通檔最後才算、呼叫它＝印內容（:33）；N.sock＝N/.sock、N.in/.out＝N/.in、N/.out（:28）。
- S/base/02-呼叫.md:32 `.aosm` 的 `"lookup": "shallow"` 改成從淺的開始；寫 "deep" 或不寫＝預設深。
- E/aosfind.py:94-132 `resolve(root, argv)`：實作規則4，回 (kind, target, rest_argv)，kind＝exec|sock|inout|file。
- E/aosfind.py:73-81 `lookup_mode(root)`：只讀被叫那個根的 .aosm 的 "lookup"。
- E/aosfind.py:84 `_name_ok`（單純名字）；:89 `_there`（N/a.sock 或 N/a.in＋N/a.out 算 N/a 在）；:46 `method(p)`（自己執行＞.sock＞.in/.out）；:68 `is_plain_file`。
- 同一邏輯另有兩份獨立實作：T/lib/aostool/call.py:42 `method`、:76 `resolve`、:67 `_shallow`（工具包用）；proto9/py/ifacecall.py:48-53（iface-check 用）。aoscall 本身 E/aoscall（118 行）＋E/aoscaller.py（226 行）。

### 1.2 `.exec`
- S/base/02-呼叫.md:11 第2條：根基 N 為可執行檔就執行 N <argv>；為資料夾就執行 N/.exec <argv>。S/base/02-呼叫.md:31 `.exec` 不另外算，N/a/.exec 就是 N/a 被叫，照深的先。
- E/aosfind.py:50-52：method() 認 `p/.exec`（可執行檔）為 ('exec', …)。
- kernel exec 起原始碼夾：E/kerncalls.py:38-40（target 的 method 不是 exec 就回 "cannot start … (no executable, no .exec)"）；E/kernlib.py:155-175 `launch`（同樣檢查 :164-166，不帶 argv、env AOS_PROC_SELF、AOS_KERNEL，stdout/stderr 接 PROC/log）。規範：S/kernel/01-exec-kill-add.md（exec 為 kernel 第1～10 條區，:26 第9條只收絕對路徑）。
- agent 擺 `.exec` 的地方：E/agent.py:194-203 `place_mail_exec`（X/agent/mail/.exec 連到 E/mail-exec；E/agentbase.py:28 `MAIL_EXEC`）；E/agent.py:206 起 `run(S, proc)` 是 S/.exec 無 argv 時變成跑著的 agent；E/agentctl.py:25 提到。
- `mail-exec`：E/mail-exec（X/agent/mail/.exec；X 跑著就轉給 X/agent/.sock，停著時 put 進 X/agent/mail/spool/；規範 mail.md 第4條、agent 第57條）。
- 原始碼夾的 .exec：E/agent-src（`defs/alice/.exec` 連到它）、E/llm-kernel:224、E/webchat:147（都是「S/.exec，不跟連結」取 S）；E/real.sh:30,137；E/run-webchat.sh:27（wcsrc 連 .exec 並寫 `{"lookup": "shallow"}`）。
- aoscall 殼不對 .exec 探測：E/aoscallsh.py:8。

### 1.3 tooldef
- S/tooldef.md:8-11 第1條：X 為資料夾讀 X/tooldef.json（只認這名）；X 為檔案則 `X tooldef` 的 stdout 就是那份 JSON；沒執行權的純文字檔不算工具。:13 第2條：參數 JSON 走 stdin，stdout 為結果。
- E/aosdata.py:114-143 `read_tooldef`（資料夾讀 tooldef.json 並要求 X 叫得動；檔案則 call_capture(target, ['tooldef'])，stderr 丟掉）；:119 錯誤字樣 "folder has no .exec or .sock"；:145 `TOOL_NAME`。
- 用處：E/agentsrc.py:45,100,116,129；T/lib/aostool/toolio.py:58（工具包自己讀 tooldef.json）。T/base/<工具>/ 每支一夾：.exec＋tooldef.json（T/README.md:30）。

### 1.4 `.aosm` 的 "meta"
- S/ext-common.md:19-23 第5條：.aosm 用 "meta" 鍵（字串路徑）指向這一級的 meta.json；meta 是 JSON 物件、"ext" 是名字串；.aosm 只指路、上一層不替下層指路。:27-36 第6條：跑起來的本體 X/meta.json（四個鍵）。
- S/base/02-呼叫.md:36-37 第8條：不照預設擺法時於 meta 說明；meta 位置由 X/.aosm 指出；「目前還不需要meta，先預留位置」。
- S/iface.md:16-22：介面夾每層 .aosm 可寫 `"meta": {"iface": "<路徑>"}`（"meta" 是物件，鍵為領域名）；:53,57 壞格式與判斷。
- E/extdom.py:7 `AOSM = {'meta': 'meta.json'}`；:11-23 讀 d/.aosm→"meta"→"ext"；:117-128 寫 meta.json 與 .aosm。
- proto9/py/ifacekind.py:64-73 `registered`（"meta" 當字串路徑，否則 False）；proto9/py/ifacelayout.py:118-126（"meta" 當物件、取 "iface"）、:148-150；proto9/py/ifacejudge.py:14,187。
- p9ft：T/p9ft/disk.py:8-11,122-130（"meta" 字串，meta 的 "ext" 有列才算符合）；T/p9ft/README.md:41。

### 1.5 proc 的可讀檔
- S/proc/01-stop-pause.md:7 第2條：X/state 是可讀檔，直接讀；`X state` 依基礎第4條就是印出它。:14 第4條：X 本身叫得動的 proc（有 .sock、.exec 或 .in/.out）自己也要收 `X state`（status）與 `X log` 兩個呼叫，stdout 就是對應檔內容。:20 第6條：不認得的呼叫非 0 並說英文。
- S/proc/02-log與歸proc.md:8-9 第9條 X/log 可讀檔；:27 第16條 `X log` 印最後 20 行（超過 1KB 只印最後 1KB）；:44 第19條 ctl 與 state（含 status）屬 proc 規範，別的領域不往裡面放。
- S/base/02-呼叫.md:38 第9條：根基頂層建議只放呼叫格式的（.sock .in .out .exec .iface .aosm）與 proc 的（state log src）。
- 程式：E/kernlib.py:158-175（log 由 kernel 開）；state 的寫／停了不留：E/README.md:49。

### 1.6 p9ft（T/p9ft/）
- `--have`／`--nohave`／`--view`：T/p9ft/p9ft:9-27（USAGE）、:58-84（參數解析）；T/p9ft/rules.py:5-60（`parse_ifaces`、--view 值、頂層夾名 `have=a,b;nohave=c` 的解析 :37-60）；T/p9ft/ctl.py:16-33（have／nohave 的顯示與衝突檢查）；T/p9ft/README.md:19-35。
- 「符不符合介面不發呼叫」：先看登記（.aosm "meta"→"ext"），沒登記才按資料夾看：T/p9ft/disk.py:8-11,122；README.md:41。
- `@real`、`@state`、`.sock`：T/p9ft/tree.py:20 `META = ('@real','@state','.sock')`；:134-140 `meta()`（@real＝連到真的位置；@state＝真的 X/state 的唯讀副本，停了沒有）；T/p9ft/README.md:42-43（掛載唯讀，寫要 cd @real）。

### 1.7 aoscall 殼
- S/tool-shell.md:20-29 第4條 轉送（zsh 找不到的指令，目標有這入口就等同 `aoscall $PWD <字>`；入口＝照基礎第4條往下走找得到，或目標自己交給對方執行、其空 argv 用法裡有這個字）；:31-40 第5條 補全；:42 起第6條 同名（變數 AOSCALL_PREFER）；:8 第1條 不帶參數＋終端機 → 子 zsh；:15 第3條 目標＝$PWD。
- E/aoscallsh.py：:50 `enter`（起 zsh -i）；:77 `parse_usage`（"usage: a|b ..."）；:99 `probe`（對 .sock、.in/.out 送空 argv 或入口一字；不對 .exec 送）；:117 `fs_children`；:140 `words`（Tab 候選）；:166 `has`（exit 0＝入口、1＝不是、3＝目標自己吃任何字）。E/aoscall-shell.zsh。E/aoscall:21 判斷終端機走殼。
- layout-check：S/base/02-呼叫.md:41（第9條末，「先寫進規範，程式之後做」——文字已過時，程式已在）；E/layout-check:5-7（CALL、PROC、EXT 名單）、:14 `check`；只印 note、返回 0。

### 1.8 各領域的「列、加、拿掉」
- kernel：S/kernel/01-exec-kill-add.md:32 第11條 add、:34 第12條 ls、:40 第17條 rm（exec 起的不帶 --kill 一律拒絕）；S/kernel/02-再起-log-sock.md:9 第20條 ls -l、:10 第21條（added 欄）、:20 第25條。
- agent tools：S/agent/02-llm-tools.md:27 第17條（add <target>／rm <名字>／ls／get <名字> 都在 :28-32）；:35 第18條 tools ls -j。S/agent-src.md:18（S agent tools ls／get）。
- hook：S/hook.md:15 第4條 add、:17 第5條 rm、:18 第6條 `hook <事件> ls`、:19 第7條 `hook ls`／`ls -a`。agent 掛法：S/agent/03-hook與事件.md:6 第19條。
- timer：S/timer.md:15 第2條 add、:25 第3條 rm、:26 ls（接在第2條區塊內，未單獨編號）。
- history：S/agent/01-對話-ctl-history.md:56 第13條（:57 ls、:61 append、:62 rm、:63 set、:64 summarize）；ls 的 from：S/agent/04-再起-擱著-發話者.md:49-50 第37條。
- webchat：S/webchat.md:24 第3條 ls、:26 第4條 rm。
- ext：S/ext-common.md:11 第2條 ls、:12 第3條 add（當場帶上、記進 meta）、:15 第4條「拿掉（rm）這版沒有」。
- 其他：mail ls／show（T/base 的 mail_ls、mail_show；S/mail/02-號碼寄讀與事件.md）；`X agent tools ls` 被 aos-mcp 用（S/ext/aos-mcp.md:7）。

## 2. `aos` 指令、AOS_MTPP、metatable、__index、__newindex、.ls 的雛形
- 程式（proto9/、wf/、thinking/ 的 .py/.sh/.zsh/.lua/可執行檔）：全 repo 沒有。`which aos` 找不到。沒有 `aos ls／exec／rm` 的程式、沒有 AOS_MTPP、沒有 `X/.ls`、沒有 `__index`／`__newindex` 的實作。proto9 裡 grep 到的 `.ls`、`__index` 字樣僅是 Python 的 `mdpath.ls`／tool 的 `ls` 子指令等無關命中（T/lib/aostool/indexmd.py:50、jsondoc.py:158,193；E/timercmds.py:79）。
- 最接近的程式是 `aoscall`（E/aoscall、E/aoscaller.py、E/aosfind.py）：`aoscall ROOT argv…` 照規則4往下找再叫；`aoscall` 殼（E/aoscallsh.py）把 zsh 找不到的指令轉成 `aoscall $PWD …`。它不先找 metatable，也沒有「找不到就跑普通的」分支。`bin/aos-mcp`（E/aos-mcp、proto9/install）名字含 aos 但是 MCP 伺服器。
- 規範：proto9/spec/aos/ 沒有 `aos` 指令、AOS_MTPP、metatable 的條文（grep 無）。
- 紀錄型文件（原話）：proto9/spec/aos-原話/第385段起.md:4-10（第 386、387 段把現有機制對到 metatable：往下找≈__index、.exec≈__call、X tooldef…、`aos ls X` 找被操作物件的 metatable、`./.ls`）；proto9/spec/aos-原話/第389段起.md:4,11；wf/ws/eca-aos/p9-root-1211/盤點.md；wf/HANDOFF.md；wf/ws/eca-aos/notes.md。
- thinking/ 裡討論過的檔（只列檔）：
  - 2026-12：03/一晚上的想法-1203.md、03/五層介面待定-1203.md、03/五層介面對照1125-1203.md、03/五層介面規劃-1203.md；04/README.md、04/三介面方向-1204.md、04/介面寫法-1204.md、04/對照1203-1204.md、04/物件與元表架構-1204.md、04/物件與元表待定-1204.md、04/家機重看-1204.md、04/外面怎麼做-1204.md；06/aos樹即lua-1206.md、06/aos樹即lua-argon-1206.md；10/aos根基-1210/01-藍圖與aoslua視角.md、02-呼叫規範重做.md、03-主觀他觀與信任.md。
  - 2026-11：25/9p-proc-1125.md、26/aospl循址與元介面-1126.md、26/daemon職責-1126.md、24/aos的目標-1124/蒐集/02-entry與aos-exec.md、13/any-resource-os/02-給fable的備料.md、28/深聊-極致自定義環境-1128.md、27/pi沙箱-1127.md、04/README.md、04/think-as-function/README.md、04/aos-agent/06-衝突與方向題/03-新題-tools-llm.md、14/quiet-1114.md、14/aos-brainstorm/01b-蒐集-metainfo-index-與三處佔比.md、14/skyrim-agentctl/01j-蒐集-派線事故與場次.md、06/lift-to-norms/01-盤點.csv。
  - 更早（2026-10 等，命中字樣多為較舊的 metatable／aos 語意）：10/31/aos-var/01-使用者原文-10-31-逐字.md、10/25/top-down/03-甲隊-galtxt-galtxt-a.md、10/22/ideas/01、02、10/19/ideas/01-原話.md、10/31/parts-round/02-題A-parts.md、10/16/agent-inherit/02-四-使用者決定.md、10/16/agent-inherit/README.md。
  - 另 repo 內 proto8/docs 多處（NORMS/10、CONVENTION/02、CONCEPTS/01、CONCEPTS/附錄1 等）與 docs/zh/why.html 也有 metatable 字樣（舊代）。

## 3. proto9/tool/base/ 十支怎麼讀寫檔
- 十支（index_view json_get json_ls list_dir mail_ls mail_send mail_show now read_file write_file）各是一夾：`.exec`（小 Python 入口，往上找第一個有 lib/aostool/ 的夾、載入 T/lib/aostool/<模組>.py）＋tooldef.json。
- read_file 在 T/lib/aostool/readfile.py:55 直接 `open(path,"rb")`；list_dir 用 `os.listdir`（listdir.py:41）；write_file 用 `os.open(… O_NOFOLLOW, dir_fd=…)` 逐層開目錄（writefile.py:33,86,112,119,129,136；寫入後 os.replace）；三支共用 fsguard.py（開頭註解：實際碰檔案的事放另一條執行緒、限時，卡住就 os._exit(1)）。都是直接碰檔案系統，沒有經過 aoscall 或 aos；mail 系列才用 call.py（T/lib/aostool/call.py）去叫別的根基。

## 4. 順手看到的（對不上／過時）
- S/base/02-呼叫.md:41：layout-check「先寫進規範，程式之後做」——程式 E/layout-check 已存在。
- S/base/02-呼叫.md:36-37 第8條「目前還不需要meta，先預留位置」——ext-common、iface、p9ft、iface-check 已在用 "meta"。
- "meta" 的型別兩種寫法：S/ext-common.md:22 與 E/extdom.py:7、proto9/py/ifacekind.py:67、T/p9ft/disk.py:127 都把它當「字串路徑」；S/iface.md:17-18 與 proto9/py/ifacelayout.py:124-126 當「物件 {領域名: 路徑}」。同一個 .aosm 兩者並用時，ifacekind.py:68-69 遇到物件會判成沒登記（回 False）。
- E/aosdata.py:112 小節標題寫「tooldef v0.1.0」，:115、:128、:140、:145 寫 tooldef 0.3.0，規範現為 0.4.0。
- E/aosfind.py:1,75,96 與 E/aoscall:2 寫「base spec 0.3.0」（規則4）；規範現為 0.4.1（行為未必不同，字樣舊）。
- 舊名：「基礎通用規範・呼叫第N條」在 S/ 下的引用（tool-shell.md:4,5、proc、tooldef.md:13 等）用的是將被改名的條號系列；盤點.md 已列。
- 同一套規則4 有三份獨立程式（E/aosfind.py、T/lib/aostool/call.py、proto9/py/ifacecall.py），各有自己的 lookup_mode／_shallow 讀 .aosm。
- T/README.md:120 說 call.py 照 0.3.0 規則4；與規範 0.4.1 字樣不一致（同上）。
