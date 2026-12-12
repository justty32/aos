這個檔是調查線 alt-dept-1212 的彙總（opus）：把 01、02、03、05 四份蒐集加上彙總員抽查與補查，整理成給設計者 fable 寫「部門與積木」提案用的自足材料；只陳述事實與岔路，不推薦、不排優先。

# 04 彙總（12-12，HEAD `15ec0b74c`）

寫法：「」是原話；`原話/`＝`proto9/spec/aos-原話/`；`E/`＝`proto9/experiments/agent-1207/`；〔核〕＝彙總員回原檔或原指令核過；〔更正〕＝蒐集員寫錯、這裡已改；〔補〕＝蒐集沒涵蓋、彙總員補查；〔推論〕＝沒查證的讀法。01～05 指本夾四份蒐集。`~/aos9` 與 `~/.aos/scratch` 全程只讀。

**給設計者的提醒**：原話檔到第 447 段為止（`原話/第423段起.md` 最後一段，`15ec0b74c` 交），沒有第 448 段以後的。第 445～447 段的段內時間寫「13:1x～13:3x」，但 commit 是 12:53～12:55、彙總員 13:01 量的系統時間還早於那些標時——段內時間與 `wf/ws/alt/notes.md` 的「13:20」等都是事後估的，不能拿來算延遲（第 6 節）。

## 0. 來源

### 0.1 第 443～447 段要點（全在 `原話/第423段起.md` 第 44～53 行〔核〕；都在 main/main 畫面上說，原話檔每段的 → 行都寫「這些是想法、要調查，還不是定案」）

- **443**（12:45 前後）：「目前的分工我覺得太常規了，既然都有AI了，那可以針對這repo/aos進行更特殊的規劃」；repo「主要由thinking, 概念, 規範, 實作, 文檔等，所組成，wf/不算」；「可以各有各的部門，每個部門的agent只需要掌握自己那塊就好」；照種類分的問題是「規範那個部門在修改時，會需要頻繁詢問概念和thinking部門要怎麼改…溝通成本會上升很快」；「其實應該是用領域區分…通用規範/kernel/agent/其他，這四類…領域之間可以互相詢問與分享，這樣或許會比較舒服」。帽子：「如果我沒記錯，那~/aos9/run底下，不管是fsm/eca，我aos9-down後重開機，aos9-up後就是馬上接回，所以這頂帽子可以一直戴着，就是說，員工就是run底下這些跑着的物件，這是持續性的，而repo/aos則是產品」「員工自己要記住的就放run裏面自己那邊」；「大部份員工，他們的cwd不應該直接指定在~/repo/aos，而是他們在run底下起來後，給他們準備worktree或副本，或是只提供他們需要的東西，然後cwd設定在persist或員工自身，用namespace起這樣」。
- **444**：「thinking部門…基本上可以說是窗口的後援團，同時也是通用/kernel/agent/其他這四條開發線條的支援者，應該可以分爲記錄與查詢(笨模型，大量腳本/工具輔助)，還有整理(中等模型)，等之後有需要，再去弄所謂的調查思考團，智庫那樣的」；「應該會是由窗口主導，在跟使用者討論完後，讓thinking部門歸檔，開發部門來做查詢」。
- **445**：「必須有一個聰明模型作爲主導，他負責寫概念和規範，一個普通模型幫忙做概念與規範的整理/記錄/查詢，有需要的話這個普通模型底下會有幾個笨模型幫他」；「實作者…同樣是一個普通模型做主導，和聰明模型對接，確認需求，帶着幾個笨模型寫程式…還會帶測試/文檔」。
- **446**：「在四個開發部門之外的，實際的產品出貨部門，就是確保最終使用者在~/aos9使用的那些，是良好的。目前來說就還是用普通模型帶幾個笨模型就好。」
- **447**：「簡單功能就是笨模型搭配大量腳本/工具輔助，普通任務就是普通模型帶着幾個笨模型(搭配腳本工具)，複雜任務就是聰明模型，底下幾個普通任務架構那樣」。
- 注意：第 445 段 → 行的「每個都這樣」、第 447 段 → 行的「各部門都是這三種積木拼的：thinking 的記錄與查詢是①、整理是②；開發部門整個是③；出貨部門是②」是 main/main 的讀法，不是他的字〔核〕。

### 0.2 只照他的用字分：說得肯定的 vs. 帶「或許／應該／目前來說」的

- 說得肯定（沒加保留字）：分工「太常規」；照種類分溝通成本「上升很快」；員工＝run 底下的物件、repo 是產品（接在「如果我沒記錯」之後）；thinking 是窗口後援團「這不用說」；開發部門「必須有一個聰明模型作爲主導」；實作主導＝普通帶笨、帶測試文檔；出貨部門要確保 `~/aos9` 的東西良好；三種結構「很常出現」（觀察）。
- 帶保留字：照領域分「其實應該是」「或許會比較舒服」；接回「如果我沒記錯」；cwd 三種給法用「或是」並列；thinking 分工「應該可以」、智庫「等之後有需要」；流程「應該會是」；A 底下的笨模型「有需要的話」；出貨編制「目前來說…就好」；整段開頭「我要說一些想法，也讓alt去調查一下」。

用字上的落差：444 說整理用「中等模型」，445～447 說「普通模型」，他沒說兩者是不是同一級。

### 0.3 跟這套想法有關、他以前定過或否決過的

| 事 | 他的話與出處 | 跟新想法的出入 |
|---|---|---|
| 帽子有活才派、不常開 | 第 438 段 Q1「B 帽子 (Recommended)」〔核〕；`hats/README.md`「做完回報就散」、升常設要問他 | 443「可以一直戴着」 |
| 輪流改 repo | 第 429 段「盡量讓大家輪流改repo」、第 438 段 Q3「a 輪流」〔核〕 | 部門內同時改沒談過 |
| cwd＝repo、不開副本 | 第 437 段「工作目錄都在~/repo/aos，小心並行存取」、第 432 段「repo副本這塊就隨意」、手冊第 0 節〔核〕 | 443 要 cwd 不在 repo |
| 原本想要副本 | 第 428 段「每間公司都有自己的repo副本，乃至於公司內部部門也有這樣」〔核〕 | 同方向 |
| 只有一個 main | 11-03「都只有一個main分支」；規矩寫成不開 worktree 分支（`user.md:10`、`dev-env.md:57`〔核〕） | 443 提 worktree |
| co-main／co-alt 撤掉 | 第 433 段「co-main/co-alt都拿掉吧」 | 公司層撤過一次 |
| 部長制撤掉 | 11-23 第 6 題「沒有部長」（`wf/org/README.md:37,44`〔核〕） | 部門有沒有「長」沒談 |
| 太早規劃 | 11-14「你太早開始規劃了」（06 §2.4）；11-23「公司體制這塊放著…當參考」 | 這次是他自己要規劃 |
| 窗口轉派算授權 | 第 441 段；push、刪檔仍要他本人說〔核〕 | 部門往下派算不算沒談 |
| 只有兩個窗口能寄他信箱 | 第 440 段「剩下的就是要靠namespace或prompt讓他們別寄」〔核〕 | 部門成員不能直接問他 |
| 想改用 aos 體系傳話 | 第 393 段「得找時間把aos體系弄起來了，然後直接用那邊的。然後opus帶隊指揮sonnet這塊，就直接讓他用claude subagent就好」〔核〕 | 第 10 節上下層通訊 |
| fsm 不給跑指令的工具 | 第 359 段「2.不給。3.都不要步數上限。」〔核〕 | 「大量腳本」怎麼給 |

## 1. 照領域分四個開發部門

**事實**
- 規範 27 份（`proto9/spec/aos/` 根 20 份＋`ext/` 7 份；另 `tool-shell.md`、`user.md` 是已拿掉的空殼）〔核〕。檔頭寫「領域爲X」的只有 8 份（agent、agent-src、eca、wca、kernel、llm-kernel、iface-check、webchat）〔核〕。**沒有現成的「通用／kernel／agent／其他」清單**，四領域歸法是 01 蒐集員定的：通用 8（base、req、iface、iface-check、ext-common、tooldef、hook、llm）、kernel 4（kernel、proc、llm-kernel、ext/as-kernel）、agent 12（agent、agent-src、timer、mail、eca、wca、ext 六份）、其他 3（home、aos-cmd、webchat）。抽 13 份回檔頭核都對，只有〔更正〕：hook.md 首行只寫「agent・執行中的本體與 llm kernel 都照它」，沒有 01 說的 eca、wca。
- **proto9 沒有獨立的「概念」檔**：概念在 `base/01-概念.md`，算在規範裡；`proto8/docs/CONCEPTS*` 是上一代（01 §1）。thinking 12-10 起幾乎不寫（12-10 4 檔、12-11 2 檔），他的話改記進原話檔（05 §1.2）。

**數字與核對**
- 12 條線（12-08 起）：照種類平均碰 2.25 種（中位 2），照領域 2.83 個（中位 4），8 條四個領域全碰（01 §4）。彙總員用 `git log -E --grep` 重抓 4 條（p9-wca-1210 22 commit／78 檔、base-art9-1209 13／32、alt-fix-1212 2／9、p9-shell-spec-1209 24／38），與 01 相同；base-art9-1209 逐檔重歸（通用 5／kernel 7／agent 13／其他 4／歸不了 3）也相同〔核〕。
- 單一 commit：228 個裡 148 個只碰 1 個種類、93 個只碰 1 個領域（01 §4）。彙總員重算底數：12-08 起到 `9b004bab6` 606 commit，扣只動 `wf/` 的剩 449，其中 220 個只動原話檔或 `proto9/archive`，449−220≈228——**228 不含只記原話的 commit**〔核〕。領域分佈 0 個 49、1 個 93、2 個 45、3 個 34、4 個 7：**49 個產品檔全歸不了領域的 commit 仍在分母裡**；扣掉後只碰 1 領域是 93／179＝52%，只碰 1 種類是 148／228＝65%。

**這套數字能支持的、不能支持的**
- 能：在 01 的歸法下，近五天的改動「一個 commit 只碰一個種類」比「只碰一個領域」多；以整條線算，照領域切也沒有比較少碰邊界。
- 不能：(1) 歸類規則是蒐集員定的，換一套（例如 webchat 歸 agent、hook 歸 agent）數字就變；(2)「碰到」是檔名聯集，不等於要跨部門詢問；(3) 他擔心的「規範部門要一直問概念與 thinking」在這五天量不到——proto9 沒有獨立概念檔、thinking 幾乎沒寫、原話 commit 被排除；(4) 樣本小、只有五天，且這段期間正好是整批規範掃過（call-format 235 commit、base-art9、shell-spec），一條線本來就是跨領域的大改；(5) `wf/ws/` 的往來沒算。

**岔路**：照種類切／照領域切；兩種切法下，01 §3 列的 12 處（eca、llm kernel、mail、hook、as-kernel、`E/run.sh` 測試總表、install／home 等）都要另定歸屬或共管。

**沒查到**：proto8 `py/`、`cpp/` 內部有沒有照 kernel／agent 分；01 §2.3 原話第 380～443 段的領域分佈（彙總員沒核）。

## 2. 員工＝run 底下持續跑的物件

**事實（02 實測，暫存根 `~/.aos/scratch/dept-1212/`，程式 `9b004bab6`〔核 commit.txt〕）**
- 正常 `aos9-down`／`aos9-up` 與 `kill -9` 後 `aos9-up`，fsm、eca、巢狀 kernel 都回來、自己醒、**pid 全換**〔核 `out-p2.txt`：F 1126350→1138518、kernel main 1126026→1138482；`out-p3.txt` kill -9 後 log 四行「was running when this kernel was cut off」〕。對話 history、cwd、信箱、timer、goal、ext、hook、工具、根裡自己的檔都接回；eca 的 session id 不變，下次帶 `--resume <同一個 id>`；但 Claude Code 的對話本體在 `~/.claude*/projects/…/<id>.jsonl`，不在 run 裡（存法見 02 §「靠什麼接回」）。
- 但書（02 §「但書」）：①**沒人會自動跑 `aos9-up`**〔核：repo 無 systemd／cron；README:144 是人手跑；user units 只有 proto8 的〕。②eca 畫面不自己開（沒畫面照收信答話）。③**kill -9／斷電那一刻正在答的話變成沒人答**〔核：`E/agent.py:97～111` `save()` 只存停著的輪，正在跑的 `self.round` 不存；`out-p3.txt`〕。④做到一半的工具不重跑、沒結果。⑤**停之前沒看的信不再提醒**〔核：agent 第 58 條（`agent/05-…:70～72`）只寫停機期間放好的信起來時合成一次 new_mail，沒寫重提舊的；02 的說法是讀法〕。⑥timer 停機期間不叫。
- 〔更正 02 總表第 8 項〕02 說「eca 沒有 kernel 領域，不能掛下屬」：出廠 `eca-claude` 的清單確實不列 kernel（`proto9/install/install:162～163`：第 300 段），但同處寫「an eca is no kernel until "X ext add kernel"」，`~/aos9/home/doc/agent.md`「An agent under you」也教 `ext add kernel`。**預設不是，執行中可以加。**
- 出入：02 的副本上 `run.sh` 2071 過 3 錯（24.2～24.4，`eca open -a` 接終端機）〔核 `out/qa-summary.txt`〕，同日品管帽另一副本 2074／0。沒重跑、沒查原因；看得到的差別〔推論〕：02 的 `qa.sh` PATH 只有連結夾（品管帽是連結夾＋原 PATH）、版本 `9b004bab6` vs `50beed97b` 之後、跑的同時還有 p4 實測；第 24 節在自開的 pty 裡 `tmux attach`（`E/tests/24-attach.sh:13～49`）。

**岔路（帽子能不能一直戴）**：甲 照第 438 段的帽子（子 agent 戴、做完就散，不在 run 裡、沒信箱）；乙 帽子變成 run 底下常駐的 eca／fsm（會接回，但有上面六條但書，且開機要有人跑 `aos9-up`）；兩者之間有「常駐但閒著」的代價沒量過（第 7 節）。

**沒查到／沒測**：真的重開機（只用 kill -9 模擬）；真 Claude Code 的 `--resume` 畫面；只有 kernel 死、agent 還活著（`run.sh` 26.3 有測）。

## 3. 員工 cwd 不在 ~/repo/aos

**現況**〔核〕：`~/aos9/run` 下七筆 exec 的 cwd：兩個保險 `eca-claude`、兩個 `repo-aos` kernel、兩隻成員 `main` 都是 `/home/lorkhan/repo/aos`，董事長信箱是 `/home/lorkhan`（讀 registry 的 cwd 欄）。cwd 由 `kernel exec --cwd <絕對路徑>` 給，不給就是本體夾（`E/kerncalls.py:40～50`）；kernel exec 只有 `--cwd` 一個選項，id 取範本夾名、撞名加 `-2`（`E/kernlib.py:155～161`）。`write_file` 只寫 cwd 底下、`read_file` 不限（03 §1.2）。

**三種給法（03 §3）**
- worktree：規矩禁「worktree 分支」（`user.md:10`、`dev-env.md:57,59,60`〔核〕）；`git worktree add --detach` 可不開分支，但 `commit-request` 的 `head()` 要求 `symbolic-ref HEAD == refs/heads/main`，游離 HEAD 會被拒（`wf/tools/commit_queue_core.py:31～34`〔核〕）；`commit_queue_base.py:67` 把 `<repo>/.git` 當資料夾，worktree 的 `.git` 是檔〔核；在 worktree 跑會怎樣是 03 的推論〕。
- 副本：本機 clone 約 174～180 MB、0.15～0.26 秒（`wf/ws/eca-aos/公司repo副本-調查-1212.md`）；`--repo` 預設＝`commit_queue.py` 所在位置往上兩層（`commit_queue.py:38,43`〔核〕），所以副本裡的 `commit-request` 交進副本自己的 main；**交回 `~/repo/aos` 沒有現成程式**，只有文件 `wf/public/patch-and-commit.md`（diff → `git apply --check` → 主 repo 重測 → commit-request）。同步要 fetch／rebase 或 merge／push，push 超出常設授權。
- 只給需要的：sparse-checkout、`git archive <commit> <路徑>`（品管帽已在用，沒有 `.git`、只讀）；p9ft 只能露 proc 樹、不能露 repo 檔案（`proto9/tool/p9ft/README.md`）。
- cwd 放哪：`~/aos9/persist/{main,alt}/repo-aos/` 現在只有 `ledger.json`〔核 find〕；agent 本體夾裡沒有放工作檔的夾（03 §1.1）。
- 換 cwd 的代價（03 §6）：Claude Code 按絕對路徑記信任、對話（`--resume` 找不到舊的）與記憶；沒信任過的夾 eca 畫面停在信任那一問（洞 176）；repo 的 `CLAUDE.md`、`.claude/settings.json`（壓縮後重讀 hook〔核〕）靠 cwd 在 repo 才載入〔推論〕；成員筆記路徑是相對 cwd 的（`run/src/main/notes_path`＝`wf/ws/main/notes.md`〔核〕）。

**namespace**：規範與實作都沒有（03 §5）。探路 `wf/ws/eca-aos/p9-ns-probe-1209/for-dispatcher.md`：bwrap、`unshare -Ur`、Landlock 不用 root 可用；三個坑：看得到上層 `K/.sock` 或 tmux socket 就能叫外面起沒隔離的 proc、bwrap 不轉 SIGTERM、清單漏東西時錯誤難認且 cwd 默默變 `/`。〔更正〕03 寫「這台」，探路檔寫的是「這台公司 WSL2…核心 6.6」，家機沒探過。他的話：第 268 段「之後我們會做namespace kernel」、第 308 段「不急」、第 440 段「靠namespace或prompt」。

**岔路**：cwd＝repo（現況）／副本（A～E 五種，同步與交回要另做）／worktree（先改定案；commit-request 要改）／只給需要的（archive 或 sparse，只讀或要另做交回）；cwd 夾放 persist 或本體夾；namespace 現在只能靠規矩與 prompt，或先做 bwrap 那一套。

**沒查到**：cwd 不在 repo 時 agent 怎麼讀到規矩（沒有任何文件記載）；namespace「七件事」的逐條。

## 4. 待他定的題目——事實上有岔路的地方（設計者寫題目，這裡只標位置）

1 節：種類／領域／混合；邊界上 12 處的歸屬。2 節：帽子照 438 散掉或常駐；開機誰跑 `aos9-up`。3 節：給法四種、cwd 放哪、交回怎麼走（現在沒有程式）、worktree 定案改不改。5 節：「笨模型」指哪個實際模型（第 7 節表）；fsm 沒有 grep／shell。6 節：誰記原話（現在是窗口自己）。7 節：常駐幾隻、哪個帳號。8 節：品管帽放部門內或部門外。9 節：出貨碰活樹的例外範圍。10 節：積木用 eca 還是 fsm、範本要不要能帶參數。

## 5. thinking 部門

**記錄現況（05 §1）**：原話由窗口逐字記進 `原話/`（12-12 是 main/main，`git log` 線名 `main-main-1212`）；現有 233 段（216～447）〔核 grep〕；分件規則 >10240 bytes 開新檔，但 `第423段起.md` 已 29162 bytes 沒切〔核〕。〔更正〕05 的「分件 260540 bytes」其實已含入口（重算：當時分件 254926＋入口 5614），再加入口成「約 266 KB」是重複算。`thinking/` 2364 檔 25 MB，12-10 起幾乎不用。「先逐字記再做」沒有明文規矩（05 §1.1）。

**查詢工具（05 §2）**：aos 工具（proto9）只有 `proto9/tool/base/` 十支（index_view、json_get、json_ls、list_dir、mail_ls／send／show、now、read_file、write_file）〔核〕；**沒有 grep、glob、shell、git、tabledb**（第 359 段「不給」跑指令的工具）。proto8 的 grep、json_search 等沒搬。`wf/tools/` 的腳本 fsm 叫不到（要另做成工具夾，沒人做過）。全文、向量、段號、主題索引都沒有；原話索引只到分件。

**整理與智庫的前例（05 §3、§4）**：原話→規範由規範線做（升版號、`map/` 加出處）；tidy 工作流；管家帽。正規流程產出如 `thinking/2026-11/19/aos-gdb-1119/`（15 檔約 175 KB）；Argon（Gemini 系）當第二意見。

**能直接當「笨模型＋腳本」的實例〔補〕**：第 359 段的語境——「接上 luna 的普通 agent 交 5 件雜活全做對，但 3 件靠臨時加的工具」（`82eb6a38c`）。

**一天花多少**：沒有數字（第 7 節）。

**岔路**：記錄員是 fsm（luna，叫不到 grep／腳本，除非把腳本做成工具夾）、eca（haiku 或 sonnet，Claude Code 自帶 Bash／Grep）、或窗口照舊自己記；查詢是加工具（段號、主題）還是靠 grep。

## 6. 流程：窗口談完 → thinking 歸檔 → 開發部門查詢

**事實**
- 誰記：現在是窗口自己在同一個畫面上記（05 §1.1）；commit 訊息寫線名，`git log` 作者都是共用的 `justty32`。
- 多久記好：05 比對第 428～444 段的段內時間與 commit，差 −10～+4 分；〔補〕今天 445～447 段的段內標時（13:1x～13:3x）晚於 commit（12:53～12:55），彙總員 13:01 量的系統時間也還沒到 13:20——**段內時間是窗口事後估的、偏晚，延遲量不出來**；能用的只有 commit 時間（443、444 一起 12:49；445 12:53；446 12:54；447 12:55〔核 `git log`〕）。
- 怎麼轉給別人：今天是 main/main 每段寄一封信給 alt/main（信箱編號 10～14，`wf/ws/alt/notes.md`）；alt 再把要點寫進自己的筆記。
- 開發部門怎麼查：正規流程裡由 sonnet 蒐集員手翻原話分件寫「原話與裁決」（p9-extrm 03 檔 14 KB），沒有工具（05 §5）。三條線引用原話段：p9-extrm-1211 27 段／73 次、p9-media-1211 38／90、p9-root-1211 23／117（05）；彙總員重數 25／65、36／82、20／103，量級一致〔核〕。
- 窗口等不等：現在窗口記完才回話給他（同一隻做）；沒有「交給別人記」的先例。

**岔路**：窗口記（現況，最快）／交 thinking 部門記（多一次轉手，窗口記事後估的時間就是一例）／兩者都記。

**沒查到**：各線蒐集員實際花多少 token 與時間。

## 7. 一個開發部門的編制、模型、額度

**他用過的詞〔補，grep 原話檔、`user.md`、thinking〕**：「聰明／普通／笨／中等模型」在原話檔只出現在第 444～447 段，都沒指名。更早：`user.md:24`（10-20）「普通工作交給opus，簡單工作交給sonnet，需要高難度思考&規劃的交給fable(盡量少用)」；11-07「從gpt-sol降到terra…把困難的地方先用聰明的模型搞定，笨模型就可以玩流水線了」（`thinking/2026-11/07/kb-ideas/README.md:11`，那時聰明＝sol、笨＝terra）；同檔:104「聰明如fable」。

**分級表**（`wf/workflows/team-model/grades.md`，他定的總分）：S Fable；A Opus（軟工）、gpt-sol、gpt-6.1-sol、gpt-6-astra；B Opus（非軟工）、gpt-6-sol；C Sonnet、gpt-terra、gpt-reserve、gpt-5.5；D Haiku、gpt-luna、gpt-6-luna。Claude 的消耗與聰明度成正比；GPT 整體往下移兩級。現用 Fable 5.2／Opus 5.5／Sonnet 5.5。

**現在實際能用的〔補〕**：Claude 兩個帳號 `~/.claude`（main）、`~/.claude-alt`（alt）〔核 ls -d〕；Claude Code 子 agent 可指定 sonnet／opus／haiku／fable。GPT：第 355 段「只有gpt luna能用。因為gpt訂閱到期了我沒續訂」〔核〕；`codex`、`pi` 在 PATH 上〔核 command -v〕。第 406 段「可以隨意叫真claude，只要使用haiku就好，那個消耗很小，上限就給你設一百次吧」〔核〕——語境是驗 `AOS_KERNEL` 真 claude 那一側，**是給測試用的額度**，不是常態編制；`wf/ws/eca-aos/notes.md:49` 記 10／100。

**今天的實際花費（全部原始數字）**
| 來源 | 數字 |
|---|---|
| `~/.claude` 週額度 | 10:35 88%（Fable 83%）；12:05 89%（Fable 84%）；16:00 重置；五小時窗兩次都沒出現（`eca-aos/notes.md:49,72`、`main/notes.md:15`、ledger） |
| `~/.claude-alt` | 一次都沒量到（保險畫面沒開，ledger 兩行） |
| main ledger | 1 行：開公司第一天，開工沒量、「算不出」、問人 6 次 |
| alt ledger | 2 行：公司提案（子 agent 約 65 萬 token，5 sonnet＋1 opus）；修 27.6（子 agent 約 20 萬 token，1 opus＋1 sonnet）；used 都「算不出」 |
| 11-14 | 主帳號約 62% 用在 aos 外（手冊第 4 節） |

〔更正〕05 §6 說 alt「第二件（修 27.6）…token 沒記」：ledger 的 note 記了「子 agent 約 20 萬 token；1 opus 施工＋1 sonnet 品管帽」〔核〕。

**閒著的常駐 eca 花不花額度**：沒查到量測。機制上〔推論，讀程式〕eca 只在收到話或信時才叫 CLI（`-p` 或畫面），沒有自己定時醒的東西；但每封信會觸發 new_mail 一輪。

**估不出來的**：一隻常駐 agent 一天／一週吃多少百分比（沒有任何一隻量過開工與收工兩頭）；token 換百分比（第 430 段也說不換算）；alt 帳號的基準；四個部門同開的總量。

**模型怎麼指定〔補〕**：fsm 的模型寫在範本 `agent/llm`，執行中 `agent llm set <程式> --model …` 換，存進 `save.json`；接真模型用 `E/llm/litellm --model chatgpt-gpt-6-luna`（`E/README.md:73`）。〔更正 05 §7〕「只准 gpt／chatgpt 系」是 `E/real.sh` 的限制（README:66），不是 `llm/litellm` 的；proxy 實際接得到哪些模型沒查。eca 的 `agent/llm` 是 `eca-llm claude --dangerously-skip-permissions`，**不帶 `--model`**〔核 `run/src/main/agent/llm`；`install:125`「the model is Claude Code's own default」〕，`eca-llm` 檔頭寫可帶 CLI 旗標「e.g. --model haiku」，`doc/agent.md` 教 `agent llm set <那行, --model ...>`；`E/eca.sh` 測真 CLI 時 Claude Code 預設用 haiku。

**岔路**：每部門三隻（聰明＋普通 A＋普通 B）常駐 vs 有活才起；常駐的用 eca（Claude 帳號額度）或 fsm（只有 luna）；放哪個帳號（兩個帳號，main 已 89%）。

## 8. 部門裡的交接

**現成樣本〔補〕**：`wf/ws/eca-aos/p9-extrm-1211/`（規劃線）＋`p9-extrm-impl-1212/`（實作線）
| 檔 | 大小 | 誰 |
|---|---|---|
| 蒐集/01 規範現況、02 程式現況、03 原話與裁決 | 9.8、10.0、14.2 KB | sonnet |
| 匯總.md | 10.4 KB | opus（「事實＋設計題，不推薦」） |
| 設計.md | 16.5 KB | fable |
| 實作計劃.md | 15.1 KB | opus 細化（含「替使用者定的事」「給使用者的題目」兩題） |
| 審查紀錄.md | 2.4 KB | fable 審 2 輪（第 1 輪必改 1、小改 6；第 2 輪「可以照做」） |
| 進度.md（impl） | 4.9 KB | 實作帶隊 opus |

- 任務書：**夾裡沒有存**（Claude 子 agent 的 prompt 沒留檔）〔核 grep〕。
- 驗收條件：沒有叫「驗收條件」的段落〔核 grep〕；實作計劃第 4 步把測試 13 項逐項寫出期望（返回碼、輸出），各步寫「驗：…」，就是驗收的樣子。
- 測試誰寫誰跑：ext rm——規範、程式由帶隊 opus 親手；**測試 `34c`、`34d`（114 項）由 sonnet 寫、帶隊讀過**；帶隊在 `git archive` 乾淨副本跑全套（`run.sh` 2030／1，1 是舊的 27.6）。p9-media 另一樣本：14 檔，蒐集 8 份、審查 2 輪＋補遺一輪；實作由 sonnet 寫程式與測試（如 `34b-media.sh` 58 項）、帶隊 opus 在乾淨副本重跑（`p9-media-impl-1211/進度.md`）。品管帽（另一隻重跑）是 12-12 才有的，這兩條沒經過。
- 文檔：extrm 由 sonnet 改、帶隊審，`install/agent.md` 帶隊親手（3 KB 上限）。
- 普通模型 A 與 thinking 部門的重疊：現在「原話與裁決」是每條線的 sonnet 蒐集員從原話檔手翻（05 §5），沒有共用的查詢結果。

**岔路**：品管帽在部門內（同部門另一隻）／在出貨部門／照現在由窗口派；測試由實作的笨模型寫、普通模型 B 跑，或由 A／品管寫。

## 9. 出貨部門

**使用者實際在用的〔補，只讀〕**：`~/aos9/home` → `home-20261212b`（**同層只剩這一個 home**）；`home/bin`：`aos aos9-down aos9-up aos-mcp eca-llm iface-check kernel layout-check llm-kernel webchat webchat-llm`（沒有 `eca-usage`、`aos9-switch`、p9ft）；`run/` 三個 kernel `main`、`alt`（`alt.env` 第二帳號）、`user`，範本 `src/{main,repo-aos}`、`src-alt/main`、`src-user/main`，換版紀錄 `switch-1212{,b}.{sh,log}`；`mnt/agents`（p9ft 唯讀）、`mnt/root/kernel/procs/{main,alt,user}`；`persist/{main,alt}/repo-aos/ledger.json`。

**四支指令（`proto9/install/README.md`）**：`install` 裝成 `$AOS_HOME`；`aos9-up` 起 kernel main 與每個 `<名>.env` 的 kernel，第一次時 exec 一隻 eca，叫醒交給 kernel；`aos9-down` 每個 kernel `ctl stop`、收畫面、列（不殺）剩下的，沒停乾淨退 1；`aos9-switch`（在 repo、不在 home）install／mark／templates／restart／all，`--go` 才停東西，`aos9-down` 退非 0 就不換（第 441 段）。

**home 跟 repo 對不對得上**〔補〕：home 裡**沒有記 commit 的檔**〔核〕；`aos9-switch install` 只把 hash 印在螢幕上（`aos9-switch:84`〔核〕）；現在要靠筆記：`wf/ws/eca-aos/notes.md:59`「裝 `home-20261212b`（從 `437a49fbb`）」。範本旁的 `.from` 小檔一份都還沒做〔核：`run/src*/` 沒有 `*.from`〕，所以 `aos9-switch templates` 現在什麼都不會重抄。成員範本是抄來的、不跟新版走；保險 `eca-claude` 的 target 是 `~/aos9/home/src/eca-claude`，跟著連結走〔核 registry〕。

**退回**：`aos9-switch restart home-<舊版> --go`（`release.md` 第 5 步）；筆記寫的退回是 `ln -sfn home-20261212`——**但 `home-20261212` 現在不在**〔核 `command ls ~/aos9`〕，誰刪的沒查到；家機現在沒有可退回的舊 home。

**硬規則 1 全文（規矩卡，12-12 改過）**：「活樹不碰（不寫、不下令、不寄信）：`~/aos9`——`run`（main、alt、user 三個 kernel 與底下的 agent）、`home` 連結與各 `home-<日期>`、`persist`（任務書點名的帳檔除外）、`mnt`；proto8 那一代的 …。例外（第 440、441 段）：戴財務帽量額度時，可以用 `eca-usage` 對任務書點名的那隻閒著的 eca 畫面下 `/usage`，別的不做。」硬規則 5：「裝、換連結、重起各要董事長本人說」；`release.md`：祕書轉述不算。

**活樹直接吃 repo 工作樹的地方〔補；`pgrep -af repo/aos` 與讀設定〕**：①p9ft 兩組行程從 `~/repo/aos/proto9/tool/p9ft/p9ft` 跑；②`eca-usage` 從 `~/repo/aos/proto9/experiments/agent-1207/` 跑（`finance.md`）；③`aos9-switch` 在 repo 裡；④所有 eca 的 cwd 是 `~/repo/aos`，成員與保險的筆記是 repo 裡的相對路徑（`wf/ws/{main,alt,eca-aos}/notes.md`）；⑤壓縮後重讀 hook 是 repo 的 `.claude/settings.json` → `wf/tools/compact_reload.sh`；⑥交件的 `commit-request` 在 repo。repo 工作樹改了（含沒交的），這幾處當下就變。

**記過的出事**（調查-1212/04 §6、06 §4「維運」）：12-04 `install.py` 原地寫壞 skyrim 樹；公司 WSL `killpg` 弄掛 WSL；12-12 08:30 `/clear` 後 session 接錯（`437a49fbb` 修）；最外層 kernel `main` 停了成員與保險一起停。

**交貨門檻的現成材料**：品管帽的八套（`run.sh`、`run-webchat.sh`、`aos/test.sh`、`tool/test.sh`含 p9ft、`install/test.sh`、`test-down.sh`、`test-switch.sh`、`py/test.sh`），最新基準 `run.sh` 2074／0、webchat 294／0、aos 108／0、tool 197／0、install 147／0、down 7／0、switch 41／0、py 120／0（`wf/ws/alt/notes.md`）。沒有 CI（06 §4）。

**岔路**：四頂帽子併進出貨／留在窗口／分到開發部門；硬規則 1 對出貨開例外的範圍（只讀看健康、能下 `aos9-up`、能換版）；哪些仍要他本人說（現在：裝、換連結、重起）。

## 10. 三種積木

**run 底下怎麼起一組〔補〕**
- 一個範本夾＝一隻：`.exec`（連到 `home/lib/agent-1207/agent-src` 或 `.../kernel`）、`.aosm`（`{"meta": "meta.json"}`）、`meta.json`（`{"ext": ["agent","eca"]}`；kernel 範本只有 `.exec` 與空 `.aosm`）、`agent/`（`llm`、`system.md`、`tools/`、`hooks/`、`meta.json` 列擴充）、`eca/`、`notes_path`〔核 `~/aos9/run/src/main`、`src/repo-aos`、`src-user/main`〕。
- 起法：`aos req <kernel> kernel exec [--cwd 絕對路徑] <範本夾絕對路徑>`；**沒有傳參數的方法**（只有 `--cwd`），id＝範本夾名、撞名加 `-2`（第 3 節）。同一範本起多隻，模型、工具、system 要起來後用 `agent llm set`、`agent tools add` 等改，改了存進 `save.json`、重起照舊（`release.md` 第 2 步：「已經跑過的成員重起時 `save.json` 會蓋過範本的 llm、system、tools、hooks」）。
- kernel 掛 kernel（第 433 段）：範本 `~/aos9/run/src/repo-aos` 的 `.exec` 連到 kernel 程式，在 kernel `main` 底下 exec 它，再對它 exec 成員範本 `run/src/main`〔核 registry 的 target〕；當時的逐字指令沒記在筆記裡（`eca-aos/notes.md:77` 只記「10:49 掛 `repo-aos`（kernel）與它底下的 `main`（eca）」）。另一法：agent 自己 `ext add kernel` 變 kernel（`doc/agent.md`）。
- 出廠範本（`~/aos9/home/src/`）：`alice`（fsm，假模型）、`eca`、`eca-claude`、`eca-claude-sub`（給下屬、不帶筆記）、`human`、`kernel`、`llm`（只登記假模型）、`wca-fake`、`webchat-fake`、`webchat-maigpt`。
- 派活與回報的現有管道：`agent say`（交一句不等）、`agent ask`（等答案）、`agent listen <id>`（agent 規範第 1～13 條）；信 `mail_send`／`mail_ls`／`mail_show`（mail 規範，信不進對話、對方自己決定）；起下屬 `kernel exec`、停 `kernel kill`（`doc/agent.md`「An agent under you」）。

**Claude Code 子 agent 與 run 常駐物件的差別〔補〕**
| | Claude 子 agent（eca 畫面裡 Agent 工具開的） | run 底下的 proc |
|---|---|---|
| 持續 | 做完回報就結束（帽子就是這樣用） | 停了記 sleeping，`aos9-up` 叫醒，history 接回 |
| 信箱 | 沒有 | 有（`X/agent/mail`） |
| kernel 名單 | 不在 | 在 `registry.json` |
| 額度 | 算在開它的那個帳號 | eca 算在自己的 `CLAUDE_CONFIG_DIR` 帳號；fsm 走 llm 端（luna） |
| 模型 | 開時指定 sonnet／opus／haiku／fable | eca 預設 Claude Code 的預設模型，可 `--model`；fsm 由 `agent/llm` 定 |

**現有東西哪些已經像某種積木〔只列事實〕**：正規流程＝一隻 opus 帶 sonnet（第 391 段），規劃段另有 fable；帽子＝一份任務書派一隻子 agent；第 359 段的 luna 打雜 agent＝一隻 fsm＋工具；`agent-fsm 身 gpt 腦` 的打雜工位子是 proto8 那代（`wf/org`）。fsm 沒有 grep、shell（第 5 節），要「大量腳本」就得把腳本做成工具夾（tooldef，`proto9/tool/README.md`「怎麼加進一隻 agent」）。

**岔路**：積木做成 Claude 子 agent（不持續、沒信箱，第 393 段說過想換掉）／run 底下的 eca（持續、花 Claude 額度）／fsm（持續、只有 luna、要另做工具）；同一範本起多隻靠事後設定，或每種一個範本夾。

**沒查到**：litellm proxy 現在開沒開、接得到哪些模型；fsm＋luna 長時間常駐的穩定度。

## 11. 核對紀錄

| # | 抽查 | 結果 |
|---|---|---|
| 1 | 01 規範 27 份 | 根 20＋ext 7〔核〕 |
| 2 | 01 歸類依據（13 份檔頭） | hook.md 首行只寫 agent 與 llm kernel〔更正〕，其餘對 |
| 3 | 01 四條線重抓 | 相同〔核〕 |
| 4 | 01 base-art9 逐檔重歸 | 相同〔核〕 |
| 5 | 01 的 228 | ≈449−220〔核〕；49 個 0 領域在分母 |
| 6 | 02 pid 全換、物件回來 | `out-p2/p3.txt`〔核〕 |
| 7 | 02 kill -9 那句沒人答 | `agent.py:97～111`〔核〕 |
| 8 | 02 舊未讀信不提醒 | agent 第 58 條；是讀法〔核〕 |
| 9 | 02 沒人自動 aos9-up | 〔核〕 |
| 10 | 02 run.sh 2071／3 | 〔核〕；出入原因未查 |
| 11 | 02 eca 不能掛下屬 | 可 `ext add kernel`〔更正〕 |
| 12 | 03 `--repo` 預設、HEAD 要 main | 〔核〕 |
| 13 | 03 禁 worktree 分支出處 | 〔核〕 |
| 14 | 03 bwrap 探路 | 在公司 WSL，不是家機〔更正〕 |
| 15 | 05 十支工具、沒 grep／shell | 〔核〕 |
| 16 | 05 原話檔大小 | 入口重複算〔更正〕；段數 233 |
| 17 | 05 三條線引用段數 | 25／36／20，量級同〔核〕 |
| 18 | 05 alt 第二件 token | ledger 記約 20 萬〔更正〕 |
| 19 | 05「只准 gpt 系」 | 是 real.sh 的〔更正〕 |
| 20 | 445、447 段 → 行 | 部分是 main/main 的讀法〔核〕 |

## 12. 仍不確定的

- 02 與品管帽 `run.sh` 2071／3 vs 2074／0 的原因（只列了看得到的差別）。
- `home-20261212` 誰刪的、何時刪；家機現在沒有可退回的舊 home。
- 閒著的常駐 eca 一天吃多少額度；alt 帳號用量；一週四部門同開的總量——都沒有量測。
- 「中等模型」與「普通模型」是不是同一級；「笨模型」指 haiku、luna 還是別的（他沒指名）。
- cwd 不在 repo 時，Claude Code 會不會載入 repo 的 `CLAUDE.md` 與 hook（CLI 行為，沒實測）。
- litellm proxy 的模型清單與現況；第 433 段掛 kernel 的逐字指令。
- 01 的原話第 380～443 段與 thinking 12 月的領域分佈（沒核）。
