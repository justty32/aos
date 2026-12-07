# 01 蒐集：proto9 規範條文（12-07）

蒐集員：只讀、不改既有檔。「主檔」＝`proto9/user-advice/20261207-aos呼叫格式.md`（下面行號都是它的行號，除非另寫檔名）。「段」＝主檔「二、原話」agent 介面第 N 段（行號＝337＋N，例如第 56 段在 393 行）。

## 1. 結論

- 已定的領域：呼叫格式 v0.0.8、kernel（v0.1.0～0.1.2）、proc v0.1.0、agent 原始碼（v0.1.0～0.1.3）、agent 執行中的本體（v0.1.0～0.1.7）、eca agent v0.1.0、tooldef v0.1.0；另有 `proto9/spec/iface.md`（照呼叫格式改過）、`spec/tool.md`（照 tooldef 改過）。
- kernel 只有六個操作：`exec`、`kill`、`add`、`rm`、`ls`、`procs`；proc 只有 `ctl stop`、`state`（＝`status`）、`src`。
- 明確「先放著」：複合領域盟約（agent ctl／status 與 proc 的怎麼搭）、檢查時准做哪些呼叫、比佈局的常用詞、文字檔依格式自動配程式、隔離、llm kernel／金鑰、`before_shell`、叫醒停掉的 agent（start／wake）、細看 status（工具呼叫中、產字中）、eca 的 context peek、meta。
- 12-07 規範的核心是「一次呼叫＝根基＋argv＋stdin」；`proto9/spec/README.md` 第三、四節（`.aos/kernel/exec` 那套）、`docs/01`（11-25 的 ctl／status 檔案介面）、`spec/obey.md`（12-05 的 `procs_ctl`）都是舊模型，沒看到被標「已取代」（見第 5 節）。

## 2. 已定規範清單

「定」＝使用者說過；「AI」＝主檔「AI 自己加的」段列為 AI 取的（可撤），見第 3 節。

### 2.1 呼叫格式 v0.0.8（主檔 3～27 行）

| 條 | 規定了什麼 | 出處 |
|---|---|---|
| 1 | 一次呼叫＝根基（unix 路徑物件）＋argv（子領域、子指令、參數與修正；寫法以 python argparse 為準）＋stdin；輸出走 stdout/err | 3～8 |
| 2 | 自己執行：N 是可執行檔執行 `N <argv>`；N 是資料夾執行 `N/.exec <argv>` | 9 |
| 3 | 交給對方：a. `.sock`（N 是檔案時 N 本身是 sock；資料夾用 `N/.sock`；連上後第一行寫 argv 以空白分隔，之後 stdin，回覆從同一連線讀）；b. `.in`／`.out` 讀寫分開（根基是檔案 X 時 X 自己是 sock，切不開） | 10～12 |
| 4 | 根基可先含 argv 前面的部分（`N/a`、`b c` 與 `N`、`a b c` 同一呼叫），「可以擺、不保證，各領域寫明」；`N.sock`＝`N/.sock`，`N.in/.out`＝`N/.in/.out`；預設只往下、從淺的開始找，不往上；`.aosm` 可設 `"lookup": "deep"`（鍵名 AI 取）；找到底是叫不動的普通檔＝印出內容 | 13～18 |
| 5 | 一個物件至少提供一種呼叫方式；多種時順序：自己執行 > `.sock` > `.in/.out` | 19 |
| 6 | 返回碼原則上 0＝正常，其他值自由；交給對方執行時返回碼傳不回來（「不會傳回發起端」這句是 AI 推的） | 20 |
| 7 | aos 不管、一律最簡預設：stderr 與 stdout 混在一起、不支援帶空白的參數、env 預設不支援、路徑依執行方的 cwd、`.in` 何時結束與多人同時寫讀自理 | 21～26 |
| 8 | 不照預設擺法時於 meta 說明；meta 位置由 `X/.aosm` 指出；「目前還不需要meta，先預留位置」 | 27 |

### 2.2 kernel（領域 `kernel`；切法 `X kernel <子指令>`、`X/kernel <子指令>`、`X/kernel/<子指令>` 都叫得到）

| 版本 | 子指令與規定 | 出處 |
|---|---|---|
| v0.1.0 | `exec <target>`：啟動一個 proc；target 不限 unix 路徑；返回碼 0＝成功，stdout **最後一行**是 proc id；交給對方執行時從發起端寫入起算 1 秒內要讀到 proc id；kernel 直接執行 target（不帶 argv），env 多 `AOS_PROC_SELF=<proc 根基，絕對路徑，kernel 決定>` | 30～35 |
| v0.1.0 | `kill <proc id>`：返回碼 0＝成功，成功時 stdout 不輸出 | 36 |
| v0.1.0 | 可自行加參數；kernel 指令一律不往 stderr 印；失敗時 stdout 第一行 `error: <英文>`（自己執行時返回碼也非 0）；印內容的指令不受限（ask／listen／chat、system／history、可讀檔、kernel procs 的轉回覆）；`exec`／`add` 的 target 只收絕對路徑 | 37～40 |
| v0.1.1 | `add <target>`：把合 aos proc 介面的物件納入管理，stdout 最後一行 proc id；`rm <proc id>`：只移出管理，要一併砍用 `rm --kill <proc id>`；`ls`：一行一個 proc id | 42～44 |
| v0.1.2 | `procs <proc id> <argv...>`：以該 proc 的執行期本體為根基呼叫 argv；`X/kernel/procs/<proc id>` 可直接當根基；本體放 AOS_PROC_SELF，`procs/<id>` 是連結，`rm` 只拿掉連結 | 46～48 |

### 2.3 proc v0.1.0（主檔 49～55 行；「這是一個執行期本體」）

| 項 | 規定 | 出處 |
|---|---|---|
| `ctl stop` | 讓自身停止，返回碼 0＝成功 | 51 |
| `state` | `X/state` 是可讀檔，內容即狀態；`X state` 呼叫＝印出它；`status` 與 `state` 同一個東西；X 是檔案時用 `X state` 呼叫 | 52～54 |
| `src` | stdout 最後一行是原始碼／原始定義位置，可為空，可選（沒實現＝沒原始碼） | 55 |

### 2.4 agent 原始碼（S＝定義，還沒跑）

| 版本 | 規定 | 出處 |
|---|---|---|
| v0.1.0 | 必須能 `kernel exec <S>` 起成一隻；起來的那隻 src 指回 S | 58～59 |
| v0.1.1 | `S agent ask`：臨時起一隻、交一句話、等答案印 stdout、收掉（可選）；定義本身是一支工具 | 60～61 |
| v0.1.2 | 唯讀查預設：`S agent llm`、`S agent system`、`S agent tools ls`／`get <名>`、`S agent hook ls [-a]`／`hook <事件> ls`；沒有 set、add、rm；沒有的項目印空 | 62～68 |
| v0.1.3 | 資料夾擺法：`S/agent/llm`（一行，路徑與參數）、`S/agent/system`、`S/agent/tools/`、`S/agent/hooks/<事件>/notify/`、`hooks/<事件>/blockable/`（逾時一律 60 秒）；找檔規則：名字可帶任意副檔名，順序 N > N.json > N.md > N.txt > 其他；`.json` 自動識別 `{"role","text"}`；`.sock`／`.in`／`.out` 結尾的看檔案種類（真 socket／兩個都是 FIFO 才算呼叫，普通檔當內容讀） | 69～78 |

### 2.5 agent 執行中的本體（領域 `agent`；本身是 proc：`ctl stop`、`state`、`src` 照舊）

| 版本 | 子指令／檔 與規定 | 出處 |
|---|---|---|
| v0.1.0 | `say`：話走 stdin 或接在 argv 後；收下就回，返回碼 0，stdout 最後一行是話的 id。`ask`：同 say 但等回答，`-t/--timeout S` 預設 600 秒，逾時退回還沒收進去的、已收進這輪的退不了（兩句英文 stdout 例）。`listen <id>`：拿回答，沒有就等（可選）。插話預設併入下次問模型前、同輪共用回答；`--queue` 改排隊。`chat`：連續 say／listen 到 stdin 結束。成敗：失敗時 stdout 第一行 `error: …` | 81～93 |
| v0.1.1 | `X agent ctl`：`pause`、`resume`、`cancel`（丟掉這一輪、history 寫進的全拿掉含觸發的話；沒有 stop）。`X agent status`（＝`state`）：第一行 `idle`／`busy`／`paused`／`stopping`；警告寫第二行起；agent 指令不往 stderr 印 | 95～102 |
| v0.1.2 | `history`：`ls`（預設最後 20 則；`-a`、`-n K`、範圍 `N`／`A-B`／`A-`；200 字截斷、`-l`、`-j`；`--tools skip\|brief\|full` 預設 brief）、`append`（`--role` 預設 user）、`rm <範圍>`、`set <行號>`、`summarize <範圍>`；換掉的不留；從下次問模型起生效。`system`／`system set`（整份換、stdin） | 104～115 |
| v0.1.3 | `llm`／`llm set <絕對路徑> [參數…]`（後面的參數每次呼叫都帶）；呼叫 llm：stdin `{"system","history":[{role,text,calls?,id?}],"tools":[…]}`，stdout `{"text","calls"}`；`tools` 在 v0.1.4 前為空；沒問成時這輪停下回 idle、觸發的話留在 history；ask 碰到 llm 失敗馬上 `error: llm failed…`，`-k/--keep-waiting` 改成照樣等 | 117～130 |
| v0.1.4 | `tools add <絕對路徑> [--name N] [--desc TEXT]`、`rm <名>`、`ls`（名字 TAB 說明）、`get <名>`；target 要合 tooldef；撞名失敗、記路徑不複製；叫前先用 inputSchema 驗，驗不過回給模型不執行；叫工具 env 多 `AOS_AGENT_SELF` | 132～139 |
| v0.1.5 | `hook <事件> add [-b] [-t S] [--name N] <絕對路徑>`、`hook <事件> rm <名>`、`hook <事件> ls`、`hook ls [-a]`；事件 JSON 走 stdin 且帶 `"agent"`；env 多 `AOS_HOOK_EVENT`；八個內建事件：received、done（多帶 `"tools"`）、tool、llm_failed、status、before_received、before_tool、before_llm；`-b` 只能掛 before_，非 0／當掉／逾時＝擋；notify hook 同一隻 agent 排一列、預設 60 秒；`before_` 開頭保留 | 141～157 |
| v0.1.6 | `emit <事件>`：內容走 stdin 原樣交給 hook；八個內建名與 before_ 開頭不能發；emit 發的都當 notify；沒人掛不算錯；名字撞了不管（「這叫做feature」） | 159～165 |
| v0.1.7 | `goal`（印目前）、`goal set [-n N] [-m M]`、`goal done`、`goal clear`、`goal remind [--tools K]`；是 hook＋tool＋emit 的語法糖（掛 done hook 與 `goal_done` 工具）；發 `goal_set`／`goal_done`／`goal_paused` 三個事件；連續沒進展預設 3 次暫停、`-m` 總上限沒設就無上限 | 167～177 |

### 2.6 eca agent v0.1.0（主檔 179～188 行；疊在執行中的本體上，領域 `eca`）

`open`（開畫面、stdout 最後一行是 tmux 名字、`-a/--attach` 只自己執行能用）、`close`（對話保留、答覆中拒絕）、`watch`（這輪答完結束、可隨時退出）、`peek <指令>`（現有 status、usage；`/` 可省；其他指令返回碼非 0、請改用 `say /xxx`、不自動轉排隊）。

### 2.7 tooldef 介面 v0.1.0（190～194 行）

描述：資料夾讀 `X/tooldef.json`（只認這個名字）、檔案則 `X tooldef` 的 stdout；內容 `{"name","description","inputSchema"}`。呼叫：照呼叫格式、參數 JSON 走 stdin、stdout 是結果、返回碼 0 成功；走 `.sock`／`.in/.out` 時 stdout 第一行 `error:` 是失敗。

### 2.8 設計原則（196～201 行，**不是規範條文**）

函數接上呼叫格式時先把參數整理成 json（不能 json 的放檔案路徑或 base64），json 就是 stdin、頂層可拿來當 argv；argv 遵循 argparse 並考慮人體工學；金鑰規範不管。

### 2.9 proto9/spec 內的規範

| 檔 | 規定了什麼 | 出處 |
|---|---|---|
| `spec/iface.md` | 用 A 描述 target 的規則 1～5（可執行檔跑 `A <target>`、可讀檔 `<程式> <A> <target>`、可寫檔寫 `<target> <result>`、資料夾找 `.iface`→`.exec` 否則比佈局）；答案走 stdout：第一行 `ok`＝合、`error: …`＝判不了、其他＝不合，空時自己執行看返回碼；`.aosm`（認 `description`、`lookup`）、`.aosmi` 跳脫、`.exec` 資料夾被執行、`iface-check`／`iface-ls`／`iface-test`、`schema-check` 檔格式 | iface.md 第 3 行摘要、§3 第 2 條、§4.4、§4.6～4.7、§5～§11 |
| `spec/tool.md` | 收 tooldef 原文與細則：name 1～64 字元、description 不空且 1024 字內、inputSchema 頂層 object；叫工具不帶 argv 只有 stdin；已知洞 6 條 | tool.md 第 1～5 節 |
| `spec/obey.md` | 12-05 的 obey 字（stop／kill／tree／none）與 `procs_ctl add`、`K/exec --obey=` 寫法、退出碼 1／2／125 | obey.md 全文（見第 5 節 #7） |
| `spec/concept.md` | proto9 概念 8 條（沙箱、只剩 kernel、介面＝做得到就是、檔案為主、風險自負、根基是一般腳本、借用 Plan 9、kernel＝機制＋namespace） | concept.md |
| `spec/README.md` | 第 1～44 條（`.aos`、存取、kernel 入口 `.aos/kernel/exec`、kernel pack、根基、daemon／init）；12-07 只改了 `.aos/` 入口那條（33 行） | README.md |

## 3. 「先放著的」與「AI 自己加的（可以撤）」

### 3.1 先放著的（主檔「先放著的」段，312～322 行）

| 項 | 原文摘句 | 行 |
|---|---|---|
| 題單頁 12 題 | 「先等等，我想先把agent介面討論好」 | 313 |
| `before_shell` | 「之後開新版本做 `before_shell` 這種事件」 | 314 |
| llm kernel／金鑰 | 「以後可能有 llm kernel 的實作規範，到時候金鑰只放 llm 那邊才寫成條文」 | 315 |
| 隔離 | 「規範不管，交給執行環境」 | 316 |
| 複合領域盟約 | 「後續有需要再去出一版新規範」 | 317 |
| 檢查時准做的呼叫 | 「現在不規定…『後續再來做另一個版本的規範』」 | 318 |
| 比佈局常用詞 | 「以後另出一版規範」 | 319 |
| 文字檔自動配程式 | 「『以後出一版更聰明的』」 | 320 |
| quad-1206 照新規範改 | 「『先不用派工改』」 | 321 |
| tool.md 的 `NAME.json` | 「要改成 tooldef（還沒動）」（tool.md 現已改，主檔這句已過時） | 322 |
| 另（散在條文） | 叫醒停掉的 agent 要碰 kernel「後續再說」（99）；看工具呼叫中、產字中「後續再說」（101）；`kernel/meta`「現在還不需要」（222～223、27）；eca 的 `context` 之類 peek「以後另開新版本」（188、365 行） | 如左 |

### 3.2 AI 自己加的（可撤）——主檔 231～264、289～310 行

- 231～243：呼叫格式第 4 條寫法（232）；第 6 條後半（233）；「原型小洞」8 條（234～242）：say 收下＝過 before_received、pause 等真停才回、`--` 隔開、`--desc -`、tools 撞名取第一個、起來時清掉繼承的 `AOS_*`、ask 逾時時 hook 還在跑算沒收進、人叫 `goal remind` 在一輪中不催。
- 243：`--keep-waiting` 長旗標名 AI 取、`-k` 他配。
- 244～250：第四輪洞：「是 unix 路徑」判定（245）、`AOS_PROC_SELF` 夾由 kernel 建、cwd 即該夾、target 輸出 kernel 不收（246）、log 不算 stderr（247）、一次性 ask 無 status（248）、停著的話只能 `ctl cancel`（249）、最小格式由各 llm 補（250）。
- 251～258：第五輪「AI 擬定」8 條：`.aosm` 只讀給的根基（252）、`.in/.out` 兩 FIFO 才算、關 `.in`＝輸入結束、開 `.in` 5 秒沒人讀算連不上（253）、done 的 `"tools"` 只數真執行的（254）、`ctl pause -t S`（255）、proc 的 `X/state` 寫 `running`／`stopping`、paused 不反映到 proc（256）、kill 的失敗改照成敗條（257）、走 `.sock` 的工具／hook／llm 看第一行 `error: `（258）。
- 259～264：`"lookup"`／`"deep"` 鍵名（259）；`error: ` 寫法與 stderr 一律不印（260）；kernel `add`／`ls` 的輸出形狀（261）；`AOS_PROC_SELF` 值與 `procs/<id>` 連結、`rm` 只拿連結（262）；`X/kernel/procs/<id>` 寫法（263）；proc 第 2 條「X 是檔案時用 X state」（264）。
- 289～310（agent 那幾段）：各旗標名 `--queue`、`--tools`、`--role`、`--name`（290）；say 的 argv 接回、id、listen 可選（291）；history 小細節（292）；llm 形狀（293）；tooldef 內容、tools add 細節（294）；原始碼 v0.1.0 src 指回 S（295）；原始碼 v0.1.2／0.1.3 骨架與找檔規則的讀法（296）；chat 結束條件（297）；ctl 動作名、status 四字（298）；hook 細節與八個事件名（299）；hook 逾時 60 秒與三種被擋處理（300）；system／system set（301）；eca 骨架、open／close／watch／peek 細節（302）；ask `-t` 與兩句英文（303）；hook 事件 JSON 的 `"agent"`（304）；emit 細節（305）；`AOS_AGENT_SELF`（306）；goal 的 `remind`、`--tools`（307）；notify 順序細節（308）；goal 細節、三個事件（309）；peek 歸 eca（310）。
- 另：呼叫格式開頭（1 行）寫明整份是 AI 照口述擬的草稿，「還不是他親手寫的定稿」。

## 4. 規範明說「X 怎麼辦」或「之後再定」

| 出處 | 原文摘句 | 對 proto8 搬遷的意思 |
|---|---|---|
| 99 | 「把停掉的叫起來（start／wake）要碰kernel，後續再說。」 | proto8 的 start／wake／retry 類 ctl 尚無 |
| 101 | 「要細看它正在呼叫工具、正在產字等，後續再說。」 | 細 status 尚無 |
| 351（第 14 段） | 「peek應該也是eca？」「open/close/watch得是另外開一個版本」；同段列出 proto8 aos-agent 還沒搬的：status／ctl、chat、open／close／watch、peek、hook、system、goal | 這七項之後都已進規範（見 2.5、2.6） |
| 343、344（第 6、7 段） | history 照搬 proto8 `aos-agent history` 並加 append；tools 的 `ls／get／add／rm／reset`、llm 的 `ls／set／rm／reset` 在第 6 段列過；第 7 段「proto8 的 -n／--keep／reset 等小細節…實作時再刪補」 | proto9 的 `tools`、`llm` 沒有 `reset`，`llm` 沒有 `ls`／`rm`（規範沒寫，不是明說不要） |
| 338（第 1 段） | 12-04 還開著兩題：「插話時 ask 拿回誰的回答、執行 agent 的資料夾是什麼意思〔大半被呼叫格式答掉〕」 | 前一題已答（v0.1.0 插話規則），後一題大半被呼叫格式答掉 |
| 315、377 | 金鑰「以後可能有llm kernel的實作規範」 | proto8 的 llm 金鑰與代理處理待後 |
| 316、398 | 隔離「規範不管，隔離交給執行環境（mini-sandbox、pi-sandbox 那類）」 | proto8 的沙箱／隔離不在 aos 規範內 |
| 317、397（第 60 段） | 「後續有需要再去出一版新規範，用於這種複合領域的盟約」 | agent 的 `ctl`／`status` 與 proc 的怎麼合 |
| 321 | `quad-1206`「先不用派工改」；quad 第 3 刀「定義當 tool」對到原始碼 v0.1.1 | quad 系列未改 |
| 380～381（第 43～45 段）、`spec/tool.md` §7 | `iface-way2-1206` 整夾退場；quad 的 `run.sh` 暫時跑不完 | 舊範例已退場 |
| 375（第 38 段） | 能執行任意指令的工具「之後可以開新版本，做before_shell這種」 | proto8 的 run／shell 類工具的擋法目前只靠 `before_tool` 的 `-b` hook |
| 379（第 42 段） | 「a4用乙，後續再來做另一個版本的規範」 | 檢查階段的唯讀限制 |
| 413～414（第 76、77 段） | 文字檔驗法「以後出一版更聰明的」 | `.json`→JSON Schema、`.py`→lint |
| 411（第 74 段） | 比佈局常用詞「這版先陽春」 | 可有可無、不准多、要叫得動 |
| 218（結論） | exec 失敗與成功分不出來「自己處理」；「愈用愈熟，就自然會長出規範」 | 見第 5 節 #1 |
| 27 | meta「目前還不需要meta，先預留位置」 | `.aosm` 指路的 meta 內容未定 |
| 321~322 之 tool.md 7 節 | `proto9/iface/tool`、`py/tool-ls`、`py/tool-call`、`py/agent` 等「只列，還沒改」 | 舊程式與新規範不一致 |

## 5. 矛盾與新舊並存

1. **kernel exec 失敗訊息**：218 行「交給對方執行時 `exec` 失敗跟成功分不出來（失敗訊息的最後一行會被當成 proc id）」（第 5 段「自己處理」）；39 行成敗條卻規定失敗時 stdout 第一行是 `error:`。兩者可以並存（成功最後一行 proc id、失敗第一行 error），但 218 行沒更新。
2. **kill 的失敗輸出**：227 行「失敗才在 stderr 輸出東西」（第 4 段）；38 行「kernel的指令一律不往stderr印東西」；257 行明寫「已被第 51、56 段蓋過」。227 行是舊文字。
3. **成功時第一行**：主檔 39、93 行「成功時 stdout 第一行不以 `error:` 開頭」；`iface.md` §3 第 2 條要求合時第一行是 `ok`（空時再看返回碼）。同一個 `error:` 前綴在 iface 裡的意思是「判不了」，在 kernel／agent 裡是「指令失敗」。`iface.md` §0 第 12 條說 `iface-check` 合時印 `ok`；kernel 的 `kill` 成功則 stdout 空。
4. **版本號對不上**：`agent介面-1207.md` 的「每一條是哪段定的」表裡有舊編號（例如第 14 段「v0.1.5 goal、v0.1.6 hook」、第 16 段「五個事件」、第 30 段「10 次」），已被後面的段落改掉；以主檔 2.5 的編號為準。
5. **`proto9/spec/README.md` 第 13～25 條 vs kernel v0.1.0**：前者寫 kernel＝有 `.aos/kernel`、入口 `K/.aos/kernel/exec CMD`、`decl/cmd`；後者是 `X kernel exec <target>`、`AOS_PROC_SELF`。README 33 行只標了「`.aos/` 入口那層退場」，第 13～25 條沒看到「已取代」標記。
6. **`spec/README.md` 第 5～7 行 vs tooldef**：該檔第 7 行段落仍寫「`tools/` 裡每支工具旁邊一份 MCP 形狀的 `NAME.json`」；`tool.md` §7 自己也列這一行「只列，還沒改」。`proto9/README.md` 的 `iface/` 列也還寫「旁邊一份 MCP 形狀的 `NAME.json`」。
7. **`spec/obey.md`（12-05）vs kernel v0.1.1**：obey 用 `procs_ctl add 名 路徑 [字]`、`K/exec --obey=字`、`kill`／`tree` 殺整棵、退出碼 1／2／125、stderr 訊息；12-07 kernel 是 `kernel add`／`rm [--kill]`／`kill`、失敗寫 stdout 第一行 `error:`、返回碼不保證。12-07 規範沒提 obey，obey.md 沒標狀態。
8. **`docs/01-aos-proc介面草稿.md`（11-25 第 1 版）vs proc v0.1.0**：草稿的 proc＝活行程加一個目錄，檔有 `ctl`（只寫，純文字一行一道，回饋放 `status` 的 `aos_ctl_*` 行）、`status`、`settings`、`attrs`、daemon 的 `procs_ctl`／`procs_status`、信箱 `mailbox/`、FUSE；proc v0.1.0 是 `ctl stop` 呼叫＋`X/state` 可讀檔＋`src`。草稿全檔（367 行）搜「12-07／取代／過時／呼叫格式」沒有命中，檔頭也沒標廢；`proto9/README.md` 只把它列為「草稿第 1 版」。狀態：未標廢，但內容多半被新模型取代（不確定哪些仍有效）。
9. **`proto9/README.md` 描述過時**：開頭寫「還沒有 agent」，表內 `py/` 列已寫跑起來的 agent；`spec/` 列仍寫 kernel＝`.aos/kernel`。
10. **`iface.md` vs 呼叫格式（刻意不同，iface.md 自己標【擬・12-07】）**：§2 第 7 條判斷時不用「叫不動的普通檔＝印出內容」、不照第 4 條往下找；§4.3 第 6、8 條 sock 與 `.in/.out` 不當介面、規則 3（寫 `<target> <result>`）不併進呼叫格式第 3 條 b；§4.1 第 2 條 stdin 空；§4.4 資料夾的 `.sock`／`.in/.out` 不當入口。
11. **`.aosm` 角色**：12-06 的 `description` 說明用途 vs 12-07「只指路、不管零散」；已由第 73 段選甲協調（`description` 留著）；但 `lookup` 與 meta 鍵名在規範裡的地位仍只靠 AI 取名（259 行、iface.md §4.6）。
12. **呼叫格式第 4 條版本**：3 行起的現文（13 行「但不保證」）已吸收第 81 段；232 行「AI 自己加的」那條仍寫「kernel 那句『三種切法都叫得到』是照原型寫的」，兩處語意一致但 232 行沒標已更新。
13. **tool.md 對 `.sock` 失敗的寫法**：tool.md §3 第 5 條標【擬・12-07】，主檔 194 行 tooldef 本身已寫 `error:`；258 行說這是 AI 取的寫法。屬規範內自洽，但不是使用者親說。

## 6. 不確定的地方

- 主檔是 AI 擬、使用者說「我之後整理」的草稿（1 行）；它列為「定」的條文，嚴格說只有使用者原話逐段能證明的部分（二、原話段），其餘見第 3 節。
- `docs/01` 與 `spec/README.md` 第三～六節哪些條文在 12-07 後仍有效，我沒有逐條核對，只能說「沒看到標註」。
- `spec/README.md` 第 5～7 行節錄與 `iface.md`／`tool.md` §13、§7 的「未改」清單，只確認文字存在，沒確認各程式現況。
- kernel 是否還有 proto8 有的功能（例如 log／status 類子指令）：我在規範裡只看到 exec／kill／add／rm／ls／procs，沒看到其他；「沒寫」不等於「不要」。
- tools 的 `reset`、llm 的 `ls`／`rm`、`history --keep` 在 proto9 規範沒出現，但原話（343～345 行）沒有明說「不要」，只說「小細節…實作時再刪補」與第 8 段（345 行）「tools 和 llm 先別動」。
- `concept.md`、`spec/README.md` 第 26～44 條（kernel pack、daemon／init、AOS_ROOT）只掃標題，沒比對 12-07 規範。
- 「關於 `error:` 第一行有沒有更優雅做法」：另有 `error回報調查-1207/`，本檔不查。
