# proto8 討論紀錄：2026-12-20

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [verify-1220](verify-1220/README.md) | 換版後驗 decl-v1（活樹唯讀）、eca-override、eca-interject（暫存樹真 haiku），三條都過，拿掉等換版 |
| [decl-require-1220](decl-require-1220/README.md) | 他要把 .decl 改成像 C++ requires 的 {envs, requires, use}（原話第 727、728 段）：收料、fable 與 astra 各想、opus 審成 review.md；他裁了 v1 calls 整個退、會動東西的檢查放 spec 夾 test/、只看退出碼是硬條件、變數 AOS_DECL_CHECKER 與 AOS_DECL_BUSY；中午玩過原型再裁：盡量寫 ["sh","-c",[…]]、加 use_way（shell 法）。原型在 proto/；之後線 decl-v2-1220 寫進 proto9 |
| [stale-progress-1220](stale-progress-1220/README.md) | 換版後重查 27 條 open 進度：17 條有過時的字、10 條沒問題；他選照表全改，stale-fix-1220 改 16 條、刪 install-sync（659dc47bb） |
| [notify-miss-1220](notify-miss-1220/README.md) | main 的信沒跳進畫面：agent llm 那行還指著已拿掉的 lib/agent-1207/eca-llm，從 12-17 起每輪叫不起來；peek status 的 a2a 行改成說實話並加測試（等換版）；窗口已 llm set 改回、清掉卡住的 18 則，自測信跳進畫面了 |
| [doc-tails-1220](../../../proto9/spec/agent/ext.md) | 兩個文件小尾巴：規範 agent/ext.md 補「同名子夾就是 X 的面向夾」一句（llm/kernel/main.md:28 早已改好，中文 agent/ext.md 手寫、沒跟上）；testing/01、02 與 dev-env/01 刪「由窗口寄他的信箱」半句，同樣的半句還有十一份，記在 doc-drift-1212；面向只剩替身夾 |
| [res-kernel-1220](res-kernel-1220/README.md) | 他說 kernel 一族「不限制怎麼找，但建議少用環境變數」：收料後 fable 規劃、opus 審；約 13:45 他「一整套計劃都太蠢了」整套作廢，隨後自己給 eca kernel 的設計（原話記在 README 最上面），由 eca-slot-1220 做 |
| [ideas-plan-1220](ideas-plan-1220/README.md) | 點子清單十三條派正規流程規劃：收料、fable 排成 A～E 五波與第 5 條（畫圖）的小計畫、opus 審：三處等錯、漏 decl-all、動活樹要他說；他約 13:45「點子清單能派就派，剩下都按推薦，portable就用檢查。」：雜事乙、attention 現在上、limits 再問上限、portable 用檢查、畫圖甲、先後 portable→updatable→藍圖→沙盒 kernel，四個新名字照批、mask 不要；拆成九條進度（ideas-book-1220 記） |
| [llm-edge-1220](llm-edge-1220/README.md) | llm kernel 第七審剩的兩個邊緣洞補上：UTF-16 錯誤內容裡跳脫寫的金鑰不再漏出（flat 後含反斜線又非 JSON 就整段不顯示）；hook 只查一次目標且在計數前，第二次卡住不再讓 hook_seal 無限等；新 harness llm-edge，等換版 |
| [decl-all-1220](decl-all-1220/README.md) | 他要把目前的 spec 通通轉成新 decl 形式：收料交 fable。約 4460 條規則只有 17% 只讀能驗、39% 要放 test/、31% 從外面驗不了，散文留著（他裁：說明與檢查共存，查不了看說明；全 0 才過）；fable 規劃分 0～3 波七條線，opus 審（review.md）可行、修六處、AOS_DECL_AT 拿掉、沒有新名字要批；第 0 波（fixture＋harness）可派 |
| [decl-v2-1220](decl-v2-1220/README.md) | 把 .decl v2（含 use_way）寫進 proto9：規範重寫、先停寫 X/.decl、v1 calls／include／at／--claims 與 aos_decl、aos_call 退場、timer 的 usage 另放一表、檢查器裝成 aos-decl-check 與 aos-inst、新測試 39 條；test/run 53 過，scratch 裡帶 timer 的 agent fits；等換版 |
| [tree-draw-1220](tree-draw-1220/README.md) | 點子 #5 甲案兩步：wf/tools/tree-draw 只發讀的請求把樹畫成純 ASCII（種類、running/stopped、狀態、鐘），--html 另寫一頁 SVG；handbook 加給 agent 的畫圖規則 pictures.md，haiku、sonnet、opus 照它畫的三張框都對齊；pictures.md 等換版 |
| [ns-blockers-1220](ns-blockers-1220/README.md) | 沙盒擋路 1、3 修好（ada71a8f8）：--ns 清單可列同一個 kernel 底下別隻的 sock（整個本體、FIFO 照舊拒）；外層 rest: ro 時 /proc 照外面可寫，裡面能再 --ns；新測試 ns-sock、ns-nest-ro，test/run 58 過；等換版 |
| [chores-quiet-1220](chores-quiet-1220/README.md) | 他選乙：雜事三支腳本加 -o 把那一頁寫進 wf/temp/chores/，--mail-to 只在有發現（壞了、違規）時寄一封短信，乾淨的一天零回合；窗口開場讀 morning.txt；暫存樹乾淨／埋問題各跑一次與真鐘驗過；等窗口在家機掛鐘，-o 這個新旗標待他點頭 |
| [cost-rm-1220](cost-rm-1220/README.md) | 他說「1.收掉。2.cost先不管，整個cost體系都刪掉。」：進度 call-abi-rest 刪；宣告成本整套退場（aos cost、X/.cost、base/cost 與 cmd/cost 兩頁、eca 宣告段、limit/ways 宣告段、handbook 三處），量測的成本（limits.json、llm 帳本、attention）照留；test/run 58 過；等換版（db355c0fa） |
| [newcomer-run-1220](newcomer-run-1220/README.md) | 新人從零裝起第一輪：兩隻 sonnet 都走到第 6 站，擋住兩個（信任框 K1、eca 不讀手冊不知 ext add kernel K7），站表正本搬進 testing/04 |
| [eca-slot-1220](eca-slot-1220/README.md) | 他丟掉 kernel 一族計劃、自己給設計：eca kernel 寫在 eca 的 llm 那行，像普通 llm 往 llm kernel 扔請求；eca-llm 與 aos-eca-run 收 --eca-kernel <K>，AOS_ECA_KERNEL 整個拿掉，沒寫的不算（85de59327）；新測試 eca-kernel-line 14 過、test/run 101 過；等換版，活樹哪幾隻寫上 K 要他說 |
| [chores-home-1220](chores-home-1220/README.md) | 他說 11-14 那句忽略：chores 三頁改寫進 chores 自己的根 logs/timer/（照 proc log 的 X/logs/<domain>/），窗口只讀；03-換機、AGENTS.md 開場、ws/main 改了，aos-teams 那則 wf/temp 當工作區的 11-14 原話刪了；活樹三個鐘等窗口 rm 再帶新 -o 重掛 |
| [decl-fit0-1220](decl-fit0-1220/README.md) | decl-all 第 0 波：proto9/test/fit/ 的 fit（spec×物件交叉表，八格並跑）、fit-test（--test），builder 與表照檔名撿、後面的線不改 harness；核心 fixture 六個物件（假模型）；規範加 decl/ 列與 writing-decl.md；test/run 101 過；交叉表遠低於 2 分鐘，預設跑全表；第 1 波七條線任務書寫好（wave1.md） |
| [decl-base-1220](decl-base-1220/README.md) | decl-all 第 1 波 base：新規範 base 與 base/home、req 與 ext 旁加 decl/，41 條唯讀 require（約 35 條規則），fixture 加 home；home bin/ 別名不合規範、線路層要原始客戶端才查得了，交窗口 |
| [decl-proc-1220](decl-proc-1220/README.md) | decl-all 第 1 波：proc、proc/kernel、proc/hook、proc/ns、other/peer 的唯讀 decl（散文旁），52 條 require、約 89 條規則；fixture 四檔 tree-proc-*（假模型、真 --ns）；實作不合 2 條（proclib 不寫 X/state、prochook 的 -b 沒擋）、hook 的 X 讀成面向夾 R/D 等散文沒說清的待窗口；test/run 除 mail-v2 未交的 mail 外全過 |
| [mail-v2-1220](mail-v2-1220/README.md) | 他說信「只留下id,from,to,title作爲必要，剩下全部選填。status刪掉」、「想加啥就可以加啥」：規範與中文 12 頁、信箱、aos-mcp、寄信各處、管家 prompt、wf 回報規矩（標題開頭寫 DONE: 等）一起改（c4a0c5a1f、938fa9654）；新測試 mail 21 過、test/run 433 過；aos-private 改動做成 patch 等換版套；換版後 chores 的 timer_failed 掛鉤要重登記 |
| [decl-cmd-1220](decl-cmd-1220/README.md) | decl-all 第 1 波第一批之一：base/cmd（X＝aos 執行檔，decl/ 五檔 55 條唯讀）與 spec/spec（自己的 .exec 一條）的 decl，fixture 加 aos-cmd、樣本規範夾；fit 289 過；實作不合 aos stat 不給路徑、散文沒說清 7 處、要裁暫存 metatable 樣本 |
| [timer-src-1220](timer-src-1220/README.md) | 他說 timer「直接在src那邊添加也挺好」：source folder 的 S/agent/timer/timers.json（鍵＝名，必要只有 run 與排程，其他隨便寫）每次起來照名字套，同定義不動、改了換、沒了移、手加的留；新測試 15 條、test/run 463 過；chores 改帶三個鐘的提案（chores.md，夾名與三個 AOS_CHORES_ 變數要他點頭）；等換版 |
| [size-rule-1220](size-rule-1220/README.md) | 大小上限看誰讀：給人看的（中文、thinking、規範）README 4 KB、其他 8 KB 不退讓；人不看的三倍（程式檔 900 行、24 KB）；end-check、hand-in 照類查；要他裁 thinking README 算 4 還是 8 KB |
| [book-simple-1220](book-simple-1220/README.md) | 進度條目想寫啥就寫啥（任何 JSON、日期可省），progress.json 分 categories 與 freeze，新工具 progress-view／progress-view freeze，commit-request 多了不互蓋的 progress_set／progress_append（可只動一欄），日索引與月份表那列改由線 README 第一行自動寫；舊格式交件時自動遷移，38 條一條不少。 |
| [llm-from-1220](llm-from-1220/README.md) | llm-from-1220 線的紀錄：agent 的 llm 那行不必再寫 `--from <自己>`，agent 把自己的根放進 stdin 的 `"agent"`，llm kernel 拿它當呼叫者。 |
| [spec-zh-out-1220](spec-zh-out-1220/README.md) | spec-zh-out-1220：thinking/ 底下的 README（線、日索引、月索引）改算一般頁 8 KB；中文規範頁 proto9/spec-zh/ 出 repo（不追蹤、忽略，硬碟上的留著），要時 `wf/tools/spec-zh sync` 產生與同步；剩幾份超大小的舊檔沒拆。 |
| [alt-audit-1220](alt-audit-1220/README.md) | Index of the alt-audit-1220 audit of proto9 (code vs spec, spec consistency, test gaps, security, quality, newcomer docs): one row per findings file, then the findings that matter most. |
| [decl-agent-1220](decl-agent-1220/README.md) | 線 decl-agent-1220（decl-all 第 1 波第二批）把 agent、agent/mail、agent/goal 三夾的唯讀 decl 寫在散文旁（70 條 require）、fixture 加四檔 tree-agent-*；實作不合 1 處（mail show 先印 n、dir）與散文沒說清的幾處留給窗口。 |
| [decl-llm-1220](decl-llm-1220/README.md) | llm/kernel 與 webchat 交了唯讀 decl 與 fixture；llm/ 介面頁（含 tooldef）沒有能把關的唯讀探針，沒寫，留給窗口裁。 |
| [fix-mismatch-1220](fix-mismatch-1220/README.md) | 線 fix-mismatch-1220 把 decl 各線查到的實作不合規範的地方改成合規範（bin 別名、X/state、-b、stat、mail show、--from 空白、深 stdin、scratch down），llm 介面加唯讀的 help、tooldef 搬進自己的夾；hold/go 的 `-` 與 eca kernel 兩個怪處照規範本來就對，沒改。 |
| [decl-eca-1220](decl-eca-1220/README.md) | 線 decl-eca-1220（decl-all 第 1 波第三批）把 agent/eca、eca-a2a、claude、eca kernel 四夾的唯讀 decl 寫在散文旁（34 條 require），fixture 加四檔 tree-eca*（假 claude，不碰真 CLI）；實作不合 1 處（aos-eca-usage 錯誤訊息兩行）、散文沒說清的幾處留給窗口。 |
| [decl-agentext-1220](decl-agentext-1220/README.md) | 線 decl-agentext-1220（decl-all 第 1 波第三批）把 attention、compact、tools-call、image、llm-self、aos-mcp、wca 七夾的唯讀 decl 寫在散文旁（50 條）、fixture 加五檔 tree-agentext*；實作不合 0 處；這些檔被 decl-eca 的 b4197fc54 誤交，eca 物件那幾列還沒交。 |
| [newcomer-fix-1220](newcomer-fix-1220/README.md) | 修了新人第一輪的卡點 K1、K3～K8、K10（文件、安裝印的字、系統提示、錯誤訊息；K1 另讓 eca 認出信任框），還沒做的：第二輪（窗口定、用真模型）驗 K1、K7「一次就過」，K2 等他的大審大修。 |
| [wave1-tails-1220](wave1-tails-1220/README.md) | 線 wave1-tails-1220 收 decl 第 1 波留下的五個尾巴：timer fixture 的競態、重複的 kinds 表、aos-eca-usage 的兩行錯誤、eca 散文兩處都修了；fit 全表的時間量過，沒有便宜的改法，設計提案留在本檔。 |
| [portable-1220](portable-1220/README.md) | portable 規範（proto9/spec/proc/portable/，散文＋decl v2）寫好，程式跟上：存檔路徑寫成 $AOS_HOME/…、指進安裝的 .exec 改成 mapping＋小程式、出廠原始碼夾 cp -r 出去就能跑（新人擋路 3）；搬家測試 portable-move 過；updatable 還沒開始。 |
| [portable-tails-1220](portable-tails-1220/README.md) | portable-1220 的尾巴收完：scratch `--overlay-changed` 碰到「連結改成檔」不再放錯地方；lualib 造的 agent 夾、peer 的港口與 stub、幾份文件都改成可搬的寫法（小程式＋mapping，不連進安裝）；quotes 工具不在安裝裡，照舊連 repo。 |
| [audit-fix-sec-1220](audit-fix-sec-1220/README.md) | audit-fix-sec-1220：修 alt-audit-1220 的安全項；已做 24（eca 護欄 $TMPDIR 沒設、連結）、25（usage.jsonl 遮被拒呼叫）、2（ns 箱子不能靠連結或改清單放寬自己）、3 與 1（hidden 自帶 pid namespace、setsid 殺得掉、規範直說只有 hidden＋net off 才算關住、ro 蓋 session bus）、18（blueprint 不經連結寫到 --src 外）、10（peer 不跟 hub 來的連結）、11 的 HTTP 半（webchat 查 Host、連線上限與逾時）；29 的預設模式與「unsure 照放」待他裁。 |
| [audit-fix-core-1220](audit-fix-core-1220/README.md) | audit-fix-core-1220：top.md 第 6、27、7、26、5、15、23 項已修並交；21 除 timer 名與來源端 tools get 外已交；22 由 updatable-1220 做；本線四個 harness 已登記進 test/run。 |
| [updatable-1220](updatable-1220/README.md) | updatable 規範（proto9/spec/proc/updatable/，散文＋decl v2）寫好，程式跟上：agent 留一份「當初從原始碼夾拿的」當底、`src diff`／`src merge` 照 Debian conffile 三方比對、存檔讀不懂就不起且不覆寫；kernel、llm kernel、eca kernel、webchat 也合；兩個字名（`src diff`、`src merge`）等他點頭，llm kernel 幾個存檔讀不懂時還會蓋掉沒修。 |
| [audit-fix-misc-1220](audit-fix-misc-1220/README.md) | audit-fix-misc-1220：修 alt-audit 的小項 8、9、13、30、17、31、32、16、28、4、12；還開著的：pycache 剩 aospath 自己那個 .pyc、timer 輸出不設上限、json_get 讀檔不設大小上限（要數字）、compact 與回合同時叫兩個 CLI（要方向）。 |
| [newcomer-r2-1220](newcomer-r2-1220/README.md) | 新人從零裝 aos 第二輪（釘 50b167853、兩隻全新 haiku）跑完：K1 一次就過，K7 沒過（知道怎麼做，卻不肯在 ask 的話下替自己加 kernel 領域，新的 K11 要他裁），另有七個小刺、一個試法，都沒修。 |
| [small-fix-b-1220](small-fix-b-1220/README.md) | 一批小修：aos-shutdown／aos-boot 不再把 CLI 起的剪貼簿小程式（wl-copy）算進樹、停樹前樹裡有 webchat 在送話就在 stderr 警告一行照停、替身夾規範寫進 base/real.md、tool/ 與 lualib 的舊條號換成節名、新人第二輪 K12～K16 的字修掉；這條線沒有開著的。 |
| [audit-tails-1220](audit-tails-1220/README.md) | audit-tails-1220：他 12-20 傍晚五個裁決都做了（json_get 等 1 MiB 上限、compact 與回合一次一個、llm kernel 壞 tools 退 2、example 守 portable、webchat 自產 W/webchat/token），llm kernel outbox.json 讀不懂不起；另把 usage ledger 每個被拒輸入限 4096 bytes；還開著：分頁腳本要帶 token、N4、abstract socket、setsid 子行程、aospath .pyc、timer 輸出上限、webchat 內部 3、mail decl .exec、preset 說明欄。 |
| [mnt-eca-1220](mnt-eca-1220/README.md) | mnt-eca-1220：從 aos-mount 掛載的夾（只有 .exec 連到 stub、沒有 meta.json）打 aos call eca 會找錯 agent，已修（obj_of_self 認 stub）、補了測試；待窗口換版後在掛載裡再試一次。 |
| [decl-trust-view-1220](decl-trust-view-1220/README.md) | 他 12-20 晚講清 decl 是降低適配成本、信任與視角是以後的 kernel 與標準、招牌改成「基於unix哲學的，AI agent時代的奇異作業系統框架」，又談 v1.0（想 2027/01/01 發佈）、注意力網路、使用者當 agent、管家當門口；深夜又問發佈時機、算不算作業系統、獨創性，並提 kernel 管資源的通用框架（各另一檔）；招牌改字與原話搬進 quotes 還沒做。 |
