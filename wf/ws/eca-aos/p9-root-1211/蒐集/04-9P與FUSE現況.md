蒐集員④（sonnet）：9P、p9ft、FUSE 的程式與規範現況及本機工具，給匯總.md 當底稿（12-11，只讀蒐集）。

# 蒐集員④：9P／p9ft／FUSE 現況（只讀蒐集，不含設計結論；12-11）

## 1. proto9/tool/p9ft/（全在 proto9/tool/p9ft/ 下）
行數與檔頭一句：
- README.md 81：怎麼用、看到什麼、卡住怎麼收
- fuselow.py 244（:1）：純 Python、不用 libfuse 的小型唯讀 FUSE server，經 fusermount3 掛，講 /dev/fuse 協定，從 callback 供應資料夾、連結、小唯讀檔
- tree.py 200（:1）：掛載呈現什麼——一個 aos kernel 的 X/kernel/procs 的檢視；依 --have／--nohave／NAME=IFACE 篩、被篩掉的往上提（hoist）。class Tree（:23）；entries :144、lookup :160、read :173、collect/kids 篩選、ttl 快取（:24）
- rules.py 60（:1）：p9ft 的詞法：介面名、--have/--nohave/--view 值、規則當夾名（have=a,b,nohave=c）；只解析不讀碟（iface_ok :5、parse_ifaces :15、parse_views :24、parse_rule_name :36）
- disk.py 140（:1）：怎麼讀真的 aos 樹——手動逐步跟連結（real() :31），遇到掛載本身就停（防自己等自己）；procs :74、registered :122（讀 .aosm→meta→ext）、fits :132、keep :137；不呼叫任何 proc
- ctl.py 122（:1）：執行中 p9ft 的控制 socket（<掛載點>.ctl）：view／unview 掛著時換頂層夾；一行 JSON 請求／回覆（serve :49、call :108）
- p9ft 182（:2，python 可執行）：主程式；掛上、服務到 SIGTERM／Ctrl-C 後卸；預設兩個 view normals／agents（main :55）；fork 看門行程
- p9ft.sh 59（:2）：背景起停 up／down／status／view／unview；pid／log／ctl 放在掛載點旁；預設 $P9FT_MNT=~/.aos/scratch/p9ft/mnt；用 /proc/self/mounts 看有沒有掛（:12）
- test.sh 174、test-more.sh 103（test.sh source 它）

fuselow.py 實作的 FUSE opcode（常數 :11-14；handle() :134-214）：
INIT :136、LOOKUP :144、GETATTR :151、READLINK :156、OPENDIR :161、READDIR :171、RELEASEDIR :184、STATFS :188、ACCESS :190、OPEN :193、READ :205、RELEASE :209；serve 迴圈另處理 DESTROY（:231）；常數有宣告但 handle 回 ENOSYS：GETXATTR／LISTXATTR（:212-213）、其餘未知 op 一律 ENOSYS（:214）。FORGET／BATCH_FORGET／INTERRUPT／FLUSH 有常數，處理在 serve 迴圈（:216 起；我沒逐行驗證）。
唯讀：是。mount 時以唯讀選項掛（:25 docstring）；WRITE_OPS 集合（:16，14 個 opcode：setattr symlink mknod mkdir unlink rmdir rename link write setxattr removexattr create fallocate rename2）一律回 EROFS（:140-141）；ACCESS 帶寫位元回 EROFS（:192）；OPEN 非 O_RDONLY 回 EROFS（:197-198）。檔案 direct_io，open 時一次讀入、size 即時（:9-10、:203）。entry／attr 有效期 0 秒（:9）；清單快取在 tree.py（預設 1 秒，--cache）。
怎麼掛：subprocess 呼叫 `fusermount3 -o <opts> -- <mnt>`，經 socketpair 收 /dev/fuse fd（fuselow.py:30、:46）；不用 auto_unmount（實測在 WSL fusermount3 3.14 收不掉，:64），改 fork 看門行程 watchdog（:61）；卸用 `fusermount3 -u`，不行再 `-u -z`（:82-85）。
README 寫明的限制：
- 只用 Python 標準庫、不裝；「給人用的，不是 agent 的工具」（README:6）
- 掛載唯讀（mkdir、touch、echo > @state 被拒）；要寫得 `cd @real` 到真位置（README「看到的是什麼」）
- 每個夾清單快取 1 秒（--cache 調，0＝每次讀碟）（README「多久看得到變化」）；全域 --have/--nohave 掛著時不能換
- 節點夾內另有 @state（唯讀副本）、.sock（隱藏、連到真的）、@real；連到掛載本身的連結不列
- 卡住：`p9ft.sh down` 不行就 `fusermount3 -u <mnt>`，有殼站在裡面加 -z；p9ft 與看門行程一起 kill -9 會留 "Transport endpoint is not connected"，用 fusermount3 -u 清（README「卡住或殘留時」）
- 沒有 /dev/fuse 或 fusermount3 的機器，test.sh 印 SKIP 退 0
測試檔（只數 ok 行，沒跑）：test.sh 有 68 個 `ok "` 呼叫、test-more.sh 43 個（實際項數可能因迴圈／條件不同，未驗）。另 proto9/tool/test-files.sh 與 proto9/tool/test.sh 在 p9ft 的上一層；README 說 tool/test.sh 最後會叫 p9ft/test.sh。

## 2. 9P 協定實作／客戶端（proto9、proto8、impl_cpp、wf；archive 實為 proto9/archive）
結論：沒有任何 9P 協定（Twalk／Tread／Rversion／9P2000 訊息）的實作或客戶端。impl_cpp 與 proto8 沒有相關命中（proto8 只有 4 處是 "Plan 9" 命名討論或 PNG 位元組誤中：proto8/docs/notes/命名-老慣例查證/02-查證-下.md、03-相關慣例.md；test_mcp_client.py:120、test_mcp_tool.py 是 PNG 魔術字誤中）。repo 根目錄沒有 archive/，歸檔在 proto9/archive/。
命中（只列文字提及，皆為討論／引文）：
- proto9/archive/docs/refs/前例調查-1125.md :104-110、:253（9pfuse 引述）、:264（plan9port 9pserve）、:265（v9fs）、:266（Inferno Styx）、:279（核心有無 9p 模組）
- proto9/archive/docs/02-可以抄的現成做法.md :45、:55（核心會講 9P、這台 /proc/filesystems 有 9p）
- proto9/archive/spec/concept.md :52、:54（使用者 12-01：「inferno先不管，linux本身的v9fs就很夠了」）
- proto9/archive/docs/pages/ideas-1204/brainstorm.html :414、:882（9P／Styx 比較表）；naming-1204/naming.html :78；decide-1206/decide.html :224；decide-1207pm/decide.html :486；interfaces-1203/{00-總覽,01-agent,04-待你定}.html
- proto9/archive/docs/01-aos-proc介面草稿.md :5（連結到 9P proc 談話紀錄）
- proto9/archive/experiments/fuse-proc-1125/（README.md 2、toyproc.py 403 行、toydaemon.py 112、try.py 367、bench.py 21）：11-25 的 FUSE 玩具 aos proc（自講 FUSE 協定、fusermount3 掛，toyproc.py:33-44）；是 FUSE 不是 9P。
- proto9/archive/experiments/pi-sandbox-1127/README.md（1 處）；kernel-exec-1129 的 run-1130-3.txt 命中是路徑字串裡的 "9p" 誤中
- proto9/README.md :25（連結 9P proc 談話紀錄）
- proto9/spec/aos-原話.md :33；proto9/spec/aos-原話/第385段起.md :11（第 388 段：基礎操作傾向直接用 9P 那一層）；第389段起.md :4、:11
- proto9/experiments/agent-1207：tests/02-kernel.sh:18、out.txt:75、docs/洞1到99.md:58、docs/自己定的.md:172——皆為 "9p://x" 當「非 unix 路徑」的測試字串；tests/29-pits.sh 是變數名 K29P 誤中
- wf/：ws/eca-aos/notes/2026-11-25.md（23 處）、2026-11-26.md、2026-11-24.md、2026-11-23.md、2026-12-01.md、2026-12-03.md、notes.md、HANDOFF.md、ws/main/notes.md、p9-thinking-move/move-table.tsv、p9-root-1211/{盤點.md,README.md}、workflows/common/user.md；wf/public/tools/scan/scan.py:50 是 PNG 誤中
thinking/ 討論過 9P／Plan 9 的檔（只列檔名，用 `\b9P\b|9P2000|v9fs|plan9|Plan 9` 比對，約 100 檔；已排除網頁聊天那份）。依日期：
- 2026-10：10/11 restart/03-補充與第二輪口述.md、README.md；10/14 json-entry/03-決定未決.md；10/30 map-review（README／01／02）、README.md
- 2026-11：05 no-pid/README.md；06 lift-to-norms/01-盤點.csv、os-concepts/06-很多核-對照表.md；09 README、clock-and-hot-writes/03、daemon-interrupt/01~04+README；10 two-machines/07、13、assumptions.json、fs_features.json、kb_coupling.json；12 autosave.md；13 any-resource-os/00、01a、02、04；14 aos-brainstorm/01b、release-1114/01-備料(+sol-3)、04-Argon原文/1、sec-1114/08、09；18 aos-compile-1118/02、linux-as-hw-1118/03、05、README；24 aos的目標-1124/README+蒐集/00、01、02、04、07；25 9p-proc-1125.md、README.md、daemon當容器-1125.md、aos-proc介面架構規劃-1125/（00、README、報告/01~07、10、12~18、20、_index.json；其中「報告/07-9P與Plan9原樣.md」專談）；26 aospl循址與元介面、daemon職責、kernel-1126；27 README、pi沙箱-1127；28 aos通用介面兩套、深聊-極致自定義環境；2026-11/README.md
- 2026-12：01 README、proto9-kernel與decl、v1規範草稿、全都選配與三層架構；03 一晚上的想法、五層介面對照1125-1203、五層介面待定、五層介面規劃；04 README、aos底下與元表、三介面方向、介面寫法、介面寫法待定、外面怎麼做、對照1203-1204、物件與元表待定、物件與元表架構；06 README、aos樹即lua-argon、aos樹即lua-neon、kernel-proc規範-fable、照v0.1重想；07 error回報調查-1207/README、複合領域盟約調查-1207/01-蒐集-proto8、01-蒐集-業界；08 proto9日常使用情境-1208/02-輕量型kernel與怎麼輕鬆寫規範、04-以前講過的與實測；09 proto9整夾整理-盤點/03-archive與搬法；10 aos根基-1210/01-藍圖與aoslua視角、02-呼叫規範重做、03-主觀他觀與信任

## 3. proto9/spec/aos/ 提到 9P／plan9／FUSE／p9ft 的地方
- 只有一處：proto9/spec/aos/kernel/01-exec-kill-add.md:39「底下實際放在哪是實作，規範不綁死（原型直接住在這個資料夾；以後有FUSE，可以直接接到 /proc/<PID>）」
- 9P、plan9、p9ft 在 spec/aos/ 下：0 處。
- （參考，不在 spec/aos/ 內：spec/aos-原話/ 第385段起.md:11、第389段起.md:4,:11 記了「基礎操作傾向直接用 9P」的裁決原話與紀錄。）

## 4. 這台機器（唯讀查）
- command -v：fusermount3=/usr/bin/fusermount3；fusermount=/usr/bin/fusermount；zsh=/usr/bin/zsh；gcc=/usr/bin/gcc；9pfuse、9p、diod、u9fs、go＝都沒有
- /proc/filesystems：有 9p（nodev 9p）、有 fuse（nodev fuse）
- /dev/fuse 存在（crw-rw-rw-）
- python3 find_spec：py9p=False、pyfuse3=False、fuse=False、llfuse=False

## 5. proto9/experiments/agent-1207/ 有沒有檔案操作的「統一入口」
沒有單一統一入口（沒有一個函式包住 stat／read／write／create／remove／rename 全部）。現況是各檔各自 os.* ，且有幾份重複的小函式：
- 寫（暫存檔＋os.replace）：agentbase.py:168 write_file（:175 replace）；proclib.py:9 write_file（:13，重複實作）；extdom.py:109 write_json、:116 write_meta（:113 replace）；ecalib.py:37 write_session（:43 replace）；mailspool.py:43-48；ecaa2a.py:50-53；wcllmconv.py:49-53；kernlib.py:92-94
- 讀：agentbase.py:178 read_file（失敗回 ''）；extdom.py:10 read_ext、:62 read_meta；ecalib.py:25 read_session；aosdata.py:30 read_named
- 刪：agentbase.py:185 drop_files；其餘直接 os.unlink／os.remove（aosserve.py:42,103,123；agentmail.py:40；kerncalls.py:173；kernlib.py:29,203；proclib.py:129；wcllmconv.py:57；ecaa2a.py:37）
- stat：aosfind.py:30、:37（S_ISSOCK／S_ISFIFO，屬呼叫找法）；kernlib.py:24 lstat；llmkconf.py:72；ecaa2a.py:84
- 建／連結：os.makedirs、os.symlink 散在 kerncalls.py:43,76、agent.py:197-224、kernlib.py:66 等
- 沒有 rename 的專用包裝（只有 os.replace 配暫存檔）。aosfind.py（136 行，檔頭:1 說是「基礎規範呼叫第 2-5 條的找法」）管的是「怎麼呼叫一個根」，不是檔案操作入口。

## 6. 順手看到的（對不上／過時）
- proto9/tool/p9ft/README.md 測試段說測「兩種檢視」，與 test.sh 實際 ok 項（68＋43）無直接衝突，但 README 沒寫項數。
- fuselow.py:17 常數行宣告 FORGET／FLUSH／INTERRUPT／BATCH_FORGET 等，handle() 內沒有這些分支（可能在 serve 迴圈處理；未逐行驗）。
- fuselow.py:213 的 `if op in (GETXATTR, LISTXATTR): ENOSYS` 與 :214 最後的 ENOSYS 重複。
- spec/aos/kernel/01-exec-kill-add.md:39 寫「以後有FUSE」，現況 p9ft 已有唯讀 FUSE 掛樹（但是檢視用，不是 /proc/<PID> 直接接）。
- proto9/README.md:25、archive/docs/01-aos-proc介面草稿.md:5 的連結 thinking/2026-11/25/9p-proc-1125.md 在 thinking/ 下存在（已確認列於上面名單）。
- proto9/archive/ 內 fuse-proc-1125 是 11-25 的 FUSE 試驗（可寫的 /dev/fuse 玩具，toyproc.py）；與 p9ft（唯讀）兩者的 fuselow.py／toyproc.py 各有一份自己講 FUSE 協定的實作，互不引用（沒有 import 關係；沒逐一驗證）。
- proto9/spec/aos-原話.md:33 目錄表寫第389段起「還在寫」，與 HANDOFF／近期 commit 狀態是否同步未查。
- 蒐集範圍外：proto8、impl_cpp 內沒有任何 9P／FUSE 程式。
