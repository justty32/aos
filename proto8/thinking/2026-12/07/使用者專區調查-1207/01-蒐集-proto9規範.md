這檔是「使用者專區（使用者喬裝成 agent 混進 agent 群）」調查線的第一份蒐集：只整理現行 proto9 規範條文裡，哪些條會限制、哪些能直接用在「人扮成一隻 agent」這件事上。

（行號都是 2026-12-07 當下的；別的 agent 正在改這些檔，行號可能漂。簡稱：【呼】＝`proto9/user-advice/20261207-aos呼叫格式.md`；【介面】＝`proto8/thinking/2026-12/07/agent介面-1207.md`；【搬移】＝`proto8/thinking/2026-12/07/proto8搬proto9調查-1207/`。）

## 0. 一句話結論

- proto9 現行條文裡，**完全沒有「使用者」「人類」「發話者身分」這個概念**：`--from`、sender id、permission 在【呼】、`proto9/spec/` 五份、12-06 兩份規範裡都搜不到（`--from` 只出現在【介面】第 114 段的問題描述與【搬移】的建議甲裡，是 proto8 `aos-user send --from` 的影子，沒有條文）。
- 所以「喬裝」在規範上是**白紙**：不用推翻任何東西，但也沒有任何一條告訴 agent「這句話是誰說的」。這同時是好消息（agent 沒有對人的特例）和缺口（也分不出真人與別的 agent）。
- 真正的硬限制只有三類：(a) 人太慢，碰到 ask 逾時／返回碼 3；(b) kernel exec 一秒內必須回完；(c) 呼叫格式第 9 條要求根基頂層包好。細節在下面各節。

## 1. 三種角色各要答什麼（「人扮的 proc」要做什麼）

「人扮的」＝有一個根基 X，別人（agent、kernel、工具）照呼叫格式叫它。下表只列條文裡有的呼叫。

### 1.1 呼叫格式本身（任何根基都要）【呼】

| 條文 | 要求 | 人扮的根基要做什麼 |
|---|---|---|
| v0.0.8 第 5 條（L19） | 至少提供一種：自己執行／.sock／.in/.out（含「可讀檔＝印出內容」） | 最簡：一支可執行檔或一個 `.sock`；人用 CLI 或網頁在背後接 |
| v0.0.9 第 6 條（L29-35） | 交給對方執行（.sock、.in/.out）時，回覆最後要有收尾 `\0exit N\n`；沒收尾＝失敗、發起端給 125 並叫人看對方 log | 人扮的 sock 後端要自己補收尾；人沒回就斷線＝發起端看到 125，不是「等」 |
| v0.0.10 第 9 條（L37-42） | 頂層只放 `.sock .in .out .exec .iface .aosm` 與 proc 的 `state log src`（含 `status ctl cwd`）；其他放 `X/<領域>/` | 人的信箱、對話等一律放 `X/agent/…`（或 `X/agent/mail/…`），不能散在頂層；`layout-check` 之後會查 |
| 第 7 條（L21-27） | 一律最簡：stderr 混 stdout、不支援帶空白參數、env 不傳、路徑用對方 cwd、.in 何時結束自己處理 | 對人友善的輸入（多行、空白）只能走 stdin；argv 不能放長句（`say` 例外，見下） |

### 1.2 proc 規範（X 是「一個執行期本體」）【呼】L93-109

| 呼叫 | 必須？ | 人扮的 proc 要做什麼 |
|---|---|---|
| `ctl stop`（v0.1.0 第 1 條，L95） | 必須 | 人「下線」：讓這個根基停止、返回 0 |
| `state`／`status`（第 2 條，L96-98） | 必須，是可讀檔 | 寫一個檔，內容反映人現在的狀態（例如 running／stopping）；人離開時不用假裝忙，但檔要在 |
| `src`（第 3 條，L99） | 可選，沒實現＝沒有原始碼 | 人沒有「原始碼」：不實現，或回空（規範明說可為空值，L99） |
| `log`（v0.1.1，L101-102） | 可選 | 有人叫了但沒收尾時，發起端被叫去看這個（L102）；人扮的應提供，記「誰在何時問了什麼、人有沒有回」 |
| `ctl pause`／`ctl resume`（v0.1.2 第 1 條，L104-106） | 可選 | 對人很自然：「勿擾」；pause＝做完手上這步就停住 |
| `cwd`、`cwd set`（v0.1.2 第 2 條，L107-109） | 可選 | 人沒有必要；不實現 |

### 1.3 kernel 規範（若人扮的「是 kernel 底下的一個 proc」）【呼】L44-92

| 呼叫 | 條文 | 對人扮 proc 的影響 |
|---|---|---|
| `kernel exec <target>` | v0.1.0 第 1 條 L46-50；一秒內回完 L48 | kernel 直接執行 target、env 多 `AOS_PROC_SELF`（L49）。**一秒內要有 proc id＋收尾**——這是 kernel 對 exec 的限制，不是對人的；人扮的 target 起來時不能等人 |
| `kernel add <target>` | v0.1.1 L58-59 | **更貼人**：人已經在跑（終端機、網頁），用 add 把「符合 proc 介面的物件」納入管理，不用 exec 起；add 進來的不歸 kernel 起停（L85） |
| `kernel ls`、`ls -l` | L60、L79 | 人扮的 proc 會出現在名單；`ls -l` 有 running／stopped／sleeping 三態；add 進來的那一欄（`target`）還沒定（【介面】L309 底下「還沒問」） |
| `kernel procs <id> <argv…>` | v0.1.2 L62-64；v0.1.3 L66 | 別人用 `K/kernel/procs/<id>` 當根基叫它；exec 起的本體住在這（L66），add 進來的是連結（L64、L70） |
| `start`／`sleep`／`wake` | v0.1.4 L75-86 | **只管 exec 起的**；add 進來的回非 0（L85）。人若是 exec 起的，kernel 停時被記 sleeping、再起自動叫醒（L83） |
| `AOS_KERNEL`、`exec --cwd` | v0.1.5 L87-92 | env 帶管它的 kernel 根基；人扮的要起子 agent 就用它 |
| kernel 指令一律不往 stderr 印 | L53 | 同理人扮的 agent 指令也不印 stderr（agent 見 L166） |
| log | v0.1.3 第 3 條 L71-73 | exec 起的 proc，kernel 先開好 `X/log` 接 target 的輸出；一起來就結束＝exec 失敗並附 log 最後 20 行 |

### 1.4 agent 執行中的本體【呼】L138-266（本身是 proc，另加以下）

| 呼叫 | 條文行 | 必須？ | 人扮的 agent 要做什麼 |
|---|---|---|---|
| `say`（stdin 為話；argv 後面也可直接寫） | L139-140 | 核心 | 「收下就回、不等做完」：把話放進人的收件匣，回 0、最後一行印這句話的 id。**這是最容易的一條**：人不在也能收下 |
| `ask`（同 say 但等回答） | L141-147 | 核心 | 阻塞等人回；預設 600 秒上限；見 §3 |
| `listen <id>` | L148 | 可選 | 人回的話對應 id；沒有就等。不實現則 ask 逾時後無法取回 |
| `chat` | L151-153 | 人用的前端，非人被呼叫的 | 對「人扮的」沒意義；對「人去叫別的 agent」才是：連續 say／listen |
| `agent ctl pause／resume／cancel [id]` | L158-163、L245-249 | 跑著時才有 | 人扮的可以只實作 pause（勿擾）；cancel 丟掉停著的話＝「收回信」 |
| `agent status`（＝state）第一行 idle／busy／paused／stopping | L164-166 | 核心 | 對人：idle＝有空、busy＝在處理、paused＝勿擾；警告寫第二行起 |
| `history ls／append／rm／set／summarize` | L168-176 | 核心之一 | 就是人的對話紀錄；`append --role` 預設 user（L173） |
| `system`／`llm`／`tools`／`hook`／`emit`／`goal` | L177-243 | agent 才有意義 | 人沒有「系統提示」「模型」；見 §7「要補」。其中 hook 的 `received` 事件（L211）對人是「新信通知」的現成機制 |
| 本體也合 kernel 規範 | v0.1.10 L257-261 | 可選 | 人若要「帶一票 agent」，可在自己的 `X/kernel/procs/` 起子 agent |
| 停了再起（接續 history） | v0.1.9 L251-256 | 規範要求 agent 存檔 | 人扮的下線再上線，話的 id 接著編（L254）、停時沒答完的留著（L255） |
| 話的 id | L140、L146 | — | say／ask 的回覆最後一行是 id；人扮的必須發得出穩定、不重複的 id |

另有 `tooldef`（L279-283）：人扮的若要「被當成工具叫」（例如 `ask_user`），只要一個合 tooldef 的檔案，參數 JSON 走 stdin、stdout 是結果給模型看。這條不要求 agent 狀態，是人最簡單的入口。

## 2. 身分：誰在說話

規範現況（全部都是「沒有」）：

| 問題 | 現行條文 | 出處 |
|---|---|---|
| say／ask 有沒有 `--from`／sender | **沒有**。say 的參數只有話（stdin 或 argv 尾）、`--queue`；ask 多 `-t -k` | L139-146、L149-150 |
| 話收進 history 時角色欄 | `role` 只有 `user｜assistant｜tool`；`history append --role` 預設 user | L173、L187 |
| 事件 JSON 裡有沒有發話者 | `received`（一句話收下）的 JSON 內容**沒寫欄位**；一定有的只有 `"agent"`＝**收話那隻**的根基（絕對路徑）；before_received 也是 | L208、L211 |
| 誰是「自己」 | `AOS_AGENT_SELF`（叫工具時給）、`AOS_PROC_SELF`（kernel exec 給）、`AOS_KERNEL`；全是「**我是誰／我屬於誰**」，不是「**對方是誰**」。agent／proc 起來時還會把繼承來的這三個＋`AOS_HOOK_EVENT` 拿掉、只給自己該給的 | L49、L88、L204、L339 |
| 發信者驗證／權限 | 沒有。`before_received` 的 blockable hook 可以擋收話（返回碼非 0＝擋，say／ask 返回碼非 0、理由在 stdout；L217、L223），**但 hook 拿到的 JSON 沒有發話者，所以想擋「不是某某的話」現在沒資料可看** | L217、L223 |
| 全域的信任模型 | 「aos 只提醒、只提供工具；照著用出了事，是使用者自己承擔的風險」`spec/concept.md:37`（也見 `spec/README.md:285`「daemon 提供資訊與工具、給身分、上鎖，判斷交給 kernel」） | spec |
| proto8 怎麼做（參考，非 proto9 條文） | 專區回信用 `aos-user verify` 驗過才算「使用者本人的話」；同 Linux 帳號下擋不住會開 shell 造假的 agent | 【搬移】04-細化.md L47（引 proto8 `AGENTS.md:39`）；01-蒐集-前端與部署.md L31、L34 |

重點：proto9 目前**沒有任何地方能把「這話來自使用者本人」跟「來自某隻 agent」區分開**。要喬裝成功，其實規範面不需要補（人就是一個根基）；要「驗真」（proto8 鐵律 2 的授權來源）才需要補。這兩件事可能要分開談。

## 3. 同步／阻塞／逾時：人很慢

| 條文 | 內容 | 對「人在背後」的意義 |
|---|---|---|
| ask 預設逾時（L142） | `-t S`，預設 **600 秒**；逾時返回非 0 | 人 10 分鐘內沒回，就逾時；要等小時級，叫的人要 `-t` 設大，或改用 say＋listen |
| ask 逾時分兩種（L143-147） | (甲) 還沒被「收進這一輪」：自動退回、等於沒說過、返回碼**不是 3**；(乙) 已收進這一輪：退不了、照樣會答、返回碼 **3**、stdout 最後一行是 id，之後 `listen <id>` | 人扮的 agent 要定義「收進這一輪」＝人看到了？人按了「接」？這是人版必須新定的語意 |
| 返回碼 3（L155） | 「已收下，只是還沒做完，不要重送」；只用在 ask（沒問成／被擋／逾時退不了）、chat（最後一句停在沒問成的那輪）、`ctl pause -t` 逾時 | 對人天然合用：寫信給人，3＝「對方收到了，別催」 |
| 其他非 0（L156） | 沒收下或沒做，可以重送 | 人勿擾（pause）時，say 該回非 0 還是 0（收下留著）？未定 |
| say 不等（L140） | 收下就回，返回碼 0＋id；「收下」＝過了 before_received 的 hook（L334） | **人扮的最安全面**：say 立刻回、人慢慢看 |
| listen（L148） | 沒有回答就一直等，無上限 | 發話的 agent 可以放手去做別的，之後再 listen |
| ask 的 `-k`（L193） | llm 失敗時也不馬上結束，照等到答案或 `-t` | 人版沒有「llm 沒問成」；`-k` 的意義要重想 |
| `ctl pause -t S`（L160） | 最多等 S 秒，不給不設上限；逾時返回 3 | 叫人「勿擾」不需要人真的回，立即生效最合理 |
| 收尾缺（L32） | 回覆沒收尾＝失敗，發起端給 125 | 人網頁當掉、sock 斷了，發起端會得到 125 而不是「等」 |
| hook 的 `-t` 預設 60 秒（L216-217） | blockable hook 逾時也算擋；notify hook 逾時就收掉 | **衝突**：若「問使用者」走 before_tool 的 blockable hook（等人批准），60 秒不夠、逾時＝擋下；要設大 `-t`，且 hook 能不能設到小時級沒寫上限 |
| 工具／llm 逾時各 300 秒、不能改（L385） | 原型「自己定的」，不是規範；hook 的 60 秒才是規範 | 若 `ask_user` 做成**工具**，人在 300 秒內沒回，工具被殺（124）；要等人就得讓工具 say 後立即回、答案以事件／信回來 |
| kernel exec 一秒內回完（L48） | 從發起端寫入算起；最後一行 proc id＋收尾 | 若「起人」用 exec，一秒內不能等人；用 add 就沒這限制 |
| 人用 `nc -U` 看回覆多一行（L372） | 收尾在回覆末，`cat -v` 看是 `^@exit N`；接管線要用 `aoscall` | 人手直接連 sock 的體驗要補工具；是說明不是條文 |

## 4. mail 領域與 timer 領域

已定（只有定位，沒有條文）：

- **mail**：「另開mail領域」，使用者 agent 第 114 段（【呼】L438、L480、L608）；第 115 段「mail領域和timer領域我覺得是agent的子領域」（L609）。位置：【呼】L438（「`mail` 與 `timer` 都是 agent 的子領域」）。
- **timer**：第 115 段選甲：`timer` 是 agent 的子領域；agent 自己開一隻 timer proc、**不登記在 kernel**、算 agent 自身的一部分（「這個timer proc就和kernel無關」，【呼】L439、L609）。
- 依第 9 條（L37-41），這些會放在 `X/agent/mail/`、`X/agent/timer/`（子領域放 `X/<領域>/`，agent 的是 `X/agent/`，L38）。注意：「agent 的子領域」嚴格說是 `X agent mail …`（agent 領域底下），而不是頂層 `X/mail`；【呼】L38 的寫法是「agent的放 X/agent/」，字面推得到 `X/agent/mail/`。

**未定**（【呼】L479-480、【介面】L306；【搬移】README 第 6 題）：

- mail 的條文（信箱、信格式、status「六種」、每隻一個信箱）——「條文照搬移順序第 6、7 步再設計」。【搬移】把甲（`user` 領域＋`--from`）、乙（mail 領域、六種 status）、丙（先用 proto8 `aos-user`）列出，使用者選「乙」＋專區先放著（README L110）。
- 信與 say／ask 的關係：mail 是 say 的非同步版？還是另一條路？沒寫。
- 使用者專區本身：「以後另出一版規範」，過渡期 proto8 `aos-user` 照用（L479）。
- timer 的條文：`timer add／rm／ls`、「到點照呼叫格式叫一次」是【搬移】建議甲，未入條文（【呼】L439、L609）。對人扮的意義：人的「提醒我」「超時代答」（proto8 的 `default_if_silent`、`deadline`，01-蒐集-前端與部署.md L30）可能落在 timer。
- 另：proto8 信件種類 decide／verify／trial／chore／fyi 與 `--kind` 是否搬，沒查到（【搬移】04-細化.md L56、L265）。

## 5. `$AOS_HOME` 與執行資料

【呼】L285-293「aos安裝佈局（$AOS_HOME）v0.1.0」（非呼叫格式上的規範）：

| 目錄 | 內容 | 和使用者的關係 |
|---|---|---|
| `$AOS_HOME/bin/` | 「人會打的指令」，含 schema-check、iface-check、iface-ls、iface-test（L286） | **直接可用**：給人的 CLI（如 `aos-user`、`aoscall`）該放這 |
| `lib/`、`src/`、`tool/`、`iface/`、`doc/` | 程式庫／出廠原始碼 `src/kernel`、`src/agent`／出廠工具包 `tool/<包>/<工具>/`（每支合 tooldef）／介面定義／文件（L287-291） | 可出一個 `src/user`（人扮的 agent 的出廠定義）；可出 `tool/` 下的 `ask_user` 之類工具包 |
| 執行中的東西 | 「跑起來的kernel、agent的本體、log不放 $AOS_HOME，放別處（例如 ~/.aos/）」（L292） | 使用者的「root」自然放 `~/.aos/` 底下（例如 `~/.aos/user`＝proto8 專區原位，proto8 專區是 `~/.aos/user/`，01-蒐集-前端與部署.md L29）；沒有條文指定，「例如」而已 |
| 安裝佈局性質 | 「照 sudo apt 裝完的樣子；不是呼叫格式上的規範」（L285） | 沒有約束力；`~/.aos` 只是舉例 |

與使用者專區有關的其他規範面：

- kernel 的本體住 `X/kernel/procs/<id>`（L66、L76）；人扮的 proc 若 exec 起，其本體（信箱、對話、狀態）就在 kernel 的資料夾內，不是 `~/.aos/user`；若 add 進來，本體在別處、`procs/<id>` 是連結（L64）。**使用者「root」的放法有兩種，條文都允許，且不衝突。**
- 起來時 cwd：`exec --cwd`、沒給＝本體夾（L90-91）；agent 再加原始碼預設（L264）。人扮的 cwd 不重要。
- 「proto8 的工作夾（ws、AOS_WS）不搬，用cwd就好」（L266）。

## 6. 條文裡已經提到「人」的地方

| 位置 | 內容 | 意義 |
|---|---|---|
| L139 | say：「人用的時候也可以直接寫在argv後面」 | 人是 say 的一種使用者，條文已預期；且不特別標身分 |
| L240 | goal remind：「這是給hook叫的，人也能叫」 | 人叫 agent 的指令與 hook 叫是同一套 |
| L299 | 「人體工學——人要用的話，一定主要是用argv，不是stdin」 | 設計原則（非條文） |
| L286 | `$AOS_HOME/bin/`：「人會打的指令」 | 人的指令與機器的指令放一起 |
| L372 | `nc -U` 看回覆多一行，要用 `aoscall` | 人手連 sock 的已知痛點 |
| L154-156 | 失敗時 stdout 用英文說明原因 | 對人與模型都可讀 |
| L275-277（eca） | `X agent say /xxx`、`peek`、`open／watch` | eca 是「有畫面」的 agent；是**人操作的另一種形狀**：人看畫面、agent 的對話在 tmux 裡的 CLI——與「人扮成 agent」是兩條不同的路 |
| L479-480、L608-609 | 使用者專區：先放著、新版規範、題目是「使用者如何喬裝打扮混入 agent 群中」 | 本調查線的由來 |
| 12-06 兩份規範 | 搜不到「使用者／人／身分／權限」（只有 `spec/README.md:285` 的「給身分」是 daemon 給 proc 的 uid，`spec/concept.md:30` 的「權限給標準套件」） | 12-06 沒有碰人 |

## 7. 要補的與已經能用的

### 7.1 「使用者喬裝成 agent」直接衝突或要補的條文

| # | 條文／缺口 | 問題 | 嚴重度 |
|---|---|---|---|
| A | 沒有發話者欄位（§2）：say／ask 無 `--from`；`received`／`before_received` 事件 JSON 沒寫發話者（L208、L211） | 收件的 agent（或人）分不出誰說的；blockable hook 沒資料決定擋誰。要補，但屬「身分」的新條文 | 高（缺口） |
| B | ask 預設 600 秒（L142）、hook 60 秒（L216）、工具／llm 300 秒（L385） | 小時級的人撐不住；要在條文寫清「問人」該走 say＋listen（或 ask 傳大 `-t`），不要走工具 | 高 |
| C | 「收進這一輪」（L143-146）是以 agent 的「問模型」為單位定義的 | 人扮的沒有「一輪」「問模型」，返回碼 3 的語意要重寫成人版（看到？按了接受？） | 高 |
| D | agent 必有 `llm／system／tools／hook／goal`（L177-243）；原始碼規範要求「必須能用 kernel exec <S> 起成一隻」且 `S agent llm／system` 等（L113-122） | 人扮的沒有這些；**不是每項必須**（唯讀查預設「沒有的項目就印空」L122），但「agent 必須答的清單」沒有明列哪些是必須，需要補「最小 agent 介面」＝跟 proc 一樣，只明列必備 | 中 |
| E | agent 規範沒寫「最小必備」是哪幾個呼叫（§1.4 的「必須？」欄是我讀出來的） | 人扮的只想實作 say、status、history、ctl pause；規範沒說這夠不夠算「是 agent」。要決定「agent 介面」可否裁剪（呼應 `spec/concept.md:24`：「提供該有的檔案佈局…你就是那個東西」，這條是用介面描述（iface）判定，12-06 起） | 中 |
| F | `AOS_AGENT_SELF` 只在「叫工具時」給（L204）、hook 用事件 JSON 的 `"agent"`（L208） | 人從終端機叫別的 agent 時，env 沒有任何「我是誰」；而「回信地址」要靠發話者提供 | 中 |
| G | 沒有「驗真」條文（§2）；proto8 的 verify 是鐵律 2 | 若要讓 agent 認「這是使用者本人的話」才做危險的事，需要新條文（簽章／專用 sock 的檔案權限等）。且 proto8 自己承認同帳號擋不住會造假的 agent | 中（看要不要） |
| H | kernel `exec` 一秒內回完（L48）；`start／wake` 同（L80） | 只影響「用 kernel 起人」；用 `add` 繞過 | 低 |
| I | 呼叫格式第 9 條（L37-42）：頂層只放呼叫格式與 proc 的 | 專區的信箱等不能放 `X/mailbox`；要放 `X/agent/mail/…`，並過 `layout-check` | 低（約束，非衝突） |
| J | `ctl stop`（L95）是「讓自身停止」 | 人「下線」要不要讓 kernel 記 stopped、列在 `ls -l`？add 進來的不受 kernel 起停管（L85）；人扮的離線／上線與 kernel 狀態三態（running／stopped／sleeping）怎麼對應 | 低 |
| K | 「複合領域的盟約」（agent 的 ctl／status 與 proc 的怎麼搭）沒出（【介面】L305 底下的「還沒談的」，第 60 段） | 人扮的 pause 在 proc 層還是 agent 層，原型現況是 agent 的 paused 不反映到 proc state（L355） | 低 |
| L | 「log 專門規範」沒出（第 89 段） | 人扮的 log 檔名內容無定；proc 的 `X/log` 只是可選（L101） | 低 |

### 7.2 已經能直接用的條文

| 條文 | 怎麼用 |
|---|---|
| 呼叫格式第 1～5 條（L3-19） | 人只要有一個可執行檔、或一個 `.sock`、或 `.in/.out`，就是一個根基；agent 叫它與叫別的 agent **同一個呼叫格式**——「agent 不必為人開特例」在呼叫層已成立 |
| 第 6 條收尾（L29-35） | 人的後端（網頁、CLI）能照樣回 `\0exit N\n`；也能用返回碼 3 表達「已收下，別重送」 |
| 第 4 條「可讀檔＝印出內容」（L18） | 人的 `state`、`status`、`log` 可以只是檔案 |
| proc 最小集 `ctl stop`、`state`（L95-98） | 人扮的 proc 只要這兩個＋呼叫格式就是 proc；`src／log／ctl pause／cwd` 可選 |
| `kernel add`（L58-59、L85） | 人已在跑時納入 kernel 管理；`ls`、`procs <id>` 可用；不受起停管 |
| `say` 語意（L139-140） | 「收下就回、不等做完、回 id」＝天然的非同步信；不要求回答 |
| `ask`＋`-t`＋返回碼 3＋`listen`（L141-155） | 已是為「回答可能很久」設計的；人版只要重定義「收進這一輪」（§7.1 C） |
| `history`（L168-176）、`status`（L164） | 人的對話與狀態直接有形狀 |
| hook 的 `received`（L211）＋notify（L215-216） | 新話來了通知人（桌面通知、網頁）：不用新機制 |
| `emit`（L225-231） | 外面能發自訂事件；`user_asked`、`user_replied` 之類不用改規範（名字別撞八個保留名） |
| tooldef（L279-283） | 「問使用者」可做成合 tooldef 的工具 `ask_user`：呼叫在 agent 看來和任何工具一樣（但要注意 §3 的 300 秒） |
| agent 可當 kernel（v0.1.10，L257-261）＋`AOS_KERNEL`（L88） | 人扮的 agent 可以帶一群子 agent，拿到自己的 kernel |
| `mail`、`timer` 是 agent 子領域（【呼】L438-439、L609） | 位置已定；mail 條文是「使用者專區」最近的落點 |
| `$AOS_HOME/bin/`（L286） | 人的 CLI 擺這 |
| 「agent之間的指令人也能叫」（L240、L139） | 規範的設計方向本來就是「人與程式用同一套」 |

## 8. 還沒有答案的問題（給匯總用）

1. 人扮的 agent 要不要有 `X/kernel/`？是 exec 起（kernel 管、一秒內回、sleeping 自動叫醒）還是 add 進來（不受起停管）？（§1.3、§7.1 J）
2. 發話者放哪：`--from` 旗標、`received` 事件 JSON 欄位、`history` 的 `role` 擴充，還是 mail 領域的信頭？（§2）
3. 人類版的「一輪」「收進」怎麼定，返回碼 3 在這裡指什麼？（§7.1 C）
4. 人慢（小時）時，`ask` 該不該是主要路徑，還是 `say`＋`mail`＋`listen`？超時由誰（timer）代答？（§3、§4）
5. 驗真要不要做、做到什麼程度？（proto8 鐵律 2 的授權來源；同帳號擋不住造假，§2）
6. 使用者的 root（人扮的根基）放 `~/.aos/user` 還是 kernel 的 `procs/<id>`？（§5，兩者規範上都允許）
7. 規範是否要有「最小 agent 介面」——哪些是必須、哪些可選——讓人扮的合格？（§7.1 D、E）
