這檔是「proto8 整套搬到 proto9 還要設計哪些介面」的 fable 方案：結論、12 個要設計的介面（各附草樣）、建議不搬的、建議順序、給使用者的 7 題、證據不足。

# 03 fable 方案：proto8 搬 proto9，還要設計哪些介面

依據：[02-匯總](02-匯總.md)、五份 `01-蒐集-*.md`。「主檔」＝`proto9/user-advice/20261207-aos呼叫格式.md`，數字是它的行號；「原型」＝`proto9/experiments/agent-1207/`。
**全部是推薦與草樣，沒有一條已定。** 草樣裡的指令名、旗標名都是我取的，可以換。

## 1. 結論

1. 一隻 agent 自己的事（對話、控制、history、llm、tools、hook、goal）已經定了也做了原型。**還缺的是 12 個介面**，其中 5 個是 P0：停了再起（kernel）、工作夾（agent）、出廠佈局與工具包、`tools call`＋eca 補完、以及 subagent 要用的「proc 怎麼找到 kernel」。
2. 12 個裡**真的要開新領域的只有 3 個**：`timer`（計時）、`user`（使用者專區）、`llm` 的管理面（llm kernel）。其餘都是在 kernel／agent／eca 現有領域上加一兩個子指令或旗標。
3. proto8 很多功能在 proto9 **不用設計介面，用已有的拼得出來**：compact＝hook＋`history summarize`；on_clock＝timer＋`emit`＋hook；一包工具＝一個夾＋迴圈 `tools add`；self_* 工具＝`$AOS_AGENT_SELF agent …`；不進對話的信＝`emit`＋hook；一次性 subagent＝`S agent ask`（主檔 61）。
4. 使用者每天在用的是 eca-claude 那條（Claude Code）加 `aos-user send／verify`；這兩塊 proto9 都還沒有原型。先搬哪條是第 1 題。
5. `error:` 第一行那套可能會換（另一條線：`proto8/thinking/2026-12/07/error回報調查-1207/`）；下面草樣照現行寫，換了只影響「失敗怎麼表示」，不影響要設計哪些介面。

## 2. 要設計的介面清單

每節的「草樣」都照呼叫格式 v0.0.8（主檔 3～27）：根基＋argv＋stdin；失敗時 stdout 第一行 `error: <英文>`（主檔 39、93）；指令裡的路徑只收絕對路徑（主檔 40、120、134、148）。

### I1. 停了再起、本體留著（kernel v0.1.3 草樣）

- **領域**：kernel（附帶 agent 原始碼一條）。
- **要回答的問題**：一隻 proc 停了（`kill`、`ctl stop`、自己退出）之後，名單上還在不在、本體留不留、怎麼再叫起來、起來後接不接著原來的對話。主檔 99 寫「把停掉的叫起來（start／wake）要碰kernel，後續再說」，就是這題。
- **草樣**：
  - `X kernel start <proc id>`：用原來的 target、原來的本體（同一個 `AOS_PROC_SELF`）再起一次；stdout 最後一行是 proc id；已經在跑回 `error: already running`。
  - `X kernel ls -l`：一行 `id TAB running|stopped TAB target`。不帶 `-l` 的 `ls` 照舊（主檔 44）。
  - 停了之後：名單上那一列與本體都留著，狀態變 `stopped`；`rm` 才拿掉那一列（本體照主檔 48 不動）。
  - agent 原始碼多一條：起來時 `AOS_PROC_SELF` 那個夾裡已有上次留下的 history、system、llm、tools、hook、goal，就接著用，不再套 S 的預設。要從頭來＝`rm` 之後重新 `exec`。
  - 以後才加：`exec --restart`（退了自動再起）；kernel 自己重開時把還活著的接回（實作的事，不加子指令）。
- **依賴**：kernel v0.1.0～0.1.2（主檔 29～48）、proc v0.1.0（49～55）、主檔 246（本體夾由 kernel 建）。
- **不動已定條文**，但補了條文沒寫的「停了之後列還在不在」；原型現在的做法是拿掉（原型 README 洞 11），要改。proc 的 `X/state` 不加字：行程死了寫不了檔（洞 12），活不活改看 `kernel ls -l`。
- **靠它搬的**：`ctl start／wake／sleep`、`procs_state.json` 全表、stack 覆蓋層與 `history.jsonl` 持久、adopt、auto_restart、全景頁的樹。proto8 的 sleep＝`X ctl stop`、wake＝`kernel start`，不必另有這兩個名字。
- **大小**：中。**優先**：P0。**方向題**：第 2 題。

### I2. 工作夾（agent 草樣）

- **領域**：agent（原始碼＋執行中的本體）。
- **要回答的問題**：工具收到相對路徑時從哪裡算；agent 在哪個專案夾做事。現在工具的 cwd 就是本體夾（主檔 246；原型叫工具時沒另給 cwd），所以檔案工具摸不到專案。
- **草樣**：
  - `X agent ws`：印出現在的工作夾。`X agent ws set <絕對路徑>`：換一個，從下一次叫工具起生效。
  - `S/agent/ws`：一行，預設的工作夾（唯讀查：`S agent ws`）。
  - 叫工具時 cwd＝工作夾；沒設就是本體夾（現況）。hook、llm 的 cwd 不變。
- **依賴**：呼叫格式第 7 條「誰執行就依誰的cwd」（主檔 25）、agent 原始碼 v0.1.2～0.1.3 的「同一組名字、擺在 `S/agent/`」（62～78）。
- **靠它搬的**：`AOS_WS`、全部檔案工具（look／change／delete／shell）、eca 的專案夾、知識庫第 4 條規則「路徑相對 ws」。
- **大小**：小。**優先**：P0。**方向題**：第 4 題。

### I3. 出廠佈局與工具包（tooldef 補一條＋`$AOS_HOME` 擺法）

- **領域**：tooldef／agent tools；佈局本身不屬哪個領域。
- **要回答的問題**：aos 附的標準東西放哪；proto8 那 80 多支工具哪些照 tooldef 出廠；怎麼一次掛一包；工具的逾時誰定。
- **草樣**：
  - 佈局：`$AOS_HOME/tool/`（已有：schema-check、iface-check）、`$AOS_HOME/iface/`（已有）、`$AOS_HOME/tools/<包>/<工具>/`（每支一夾：`tooldef.json`＋`.exec`）、`$AOS_HOME/llm/<名>`、`$AOS_HOME/kernel`、`$AOS_HOME/agent`（標準 agent 實作，原始碼夾的 `.exec` 連過去）。
  - 一包＝一個夾，裡面每個成員都合 tooldef。**不開新指令**：原始碼在 `S/agent/tools/` 放連結（主檔 73），跑著的用迴圈逐支 `X agent tools add <絕對路徑>`。要省事以後再加 `tools add --all <夾>`。
  - `X agent tools add -t S <target>`：這支工具的逾時（跟 hook 的 `-t` 同一個寫法，主檔 147）。現在原型自己定 300 秒，規範沒有。
  - self_* 七支不照搬：有 shell 工具的直接叫 `$AOS_AGENT_SELF agent …`（主檔 138）；沒 shell 的給一支薄工具，參數是 argv 陣列。
  - 根 kernel 怎麼起：就是一行 `$AOS_HOME/kernel <K> &`（原型現況），不設計 `aos-boot` 介面；起手包是一支腳本。
- **依賴**：tooldef v0.1.0（主檔 190～194、`proto9/spec/tool.md` 第 2、3 節）、agent v0.1.4（132～139）、`proto9/spec/iface.md` §7 第 2 條（`$AOS_HOME/tool/`，使用者 12-06「我們這套是用來徹底替代proto8的，所以可以用AOS_HOME」）。
- **靠它搬的**：look(6)、change(5)、delete(2)、shell(2)、json(9)、index(1)、gadgets、todo、goal 這幾包；packs、kits；install.py 與 `bin/ lib/ py/` 三層；starts 起手包。
- **大小**：介面小、工作量大（幾十支工具要改成 tooldef：參數走 stdin、錯誤改 `error:`）。**優先**：P0。**方向題**：無（哪幾包先出廠照 proto8 agent-fsm 預設的 11 包即可，不必拍板）。

### I4. 經 agent 叫它的工具：`tools call`（agent v0.1.4 補一個子指令）

- **領域**：agent。
- **要回答的問題**：外面（人、eca 的 CLI、測試）怎麼叫「這隻 agent 的某支工具」，而且照樣過 inputSchema 檢查、before_tool hook、帶 `AOS_AGENT_SELF`。現在只有模型叫得到。
- **草樣**：`X agent tools call <名字>`：參數 JSON 走 stdin，stdout 是結果；驗不過、被 hook 擋、工具失敗，都是 stdout 第一行 `error: …`。算不算進 history：不算。
- **依賴**：agent v0.1.4（132～139）、v0.1.5 的 before_tool（156～157）。
- **靠它搬的**：`aos-tools call`、aos-mcp（把 aos 工具給 Claude Code，見 I5）、eca 的 before_tool／after_tool「只對經 aos-mcp 叫的 aos 工具」。
- **大小**：小。**優先**：P0（I5 要用）。**方向題**：無。

### I5. eca 補完（eca v0.1.1 草樣）

- **領域**：eca（疊在 agent 上）。
- **要回答的問題**：eca 的原始碼怎麼寫；CLI 怎麼接；agent 的 tools 怎麼交給 CLI；agent 規範各條 eca 做到哪。現在只有執行期的 open／close／watch／peek（主檔 179～188），原型沒做 eca。
- **草樣**：
  - 原始碼：`S/eca/cli`，一行，CLI 的路徑與旗標（寫法同 `S/agent/llm`，主檔 71）；`S agent system`、`S agent tools …` 照用。
  - tools 給 CLI：出廠一支 `$AOS_HOME/tool/aos-mcp <X 的絕對路徑>`，是 stdio 的 MCP server；列工具＝`X agent tools ls`＋`get`，叫工具＝`X agent tools call`（I4）。tooldef 本來就是 MCP 形狀（主檔 294），這支只轉接，不是新機制。
  - 一張「eca 做到哪」的表（要寫進 eca 規範）：say／ask／listen／chat／status／ctl 必做；`llm set`＝換 CLI 的 model 旗標；history 只保證 `ls`（對話在 CLI 手上）；hook 的 before_tool／tool 只管經 MCP 叫的 aos 工具，CLI 自己的 Bash／Write 管不到。
  - `peek context`、compact：主檔 188「以後另開新版本」；compact 照主檔 187 用 `X agent say /compact`。
- **依賴**：eca v0.1.0（179～188）、agent 執行中的本體全部、I2（專案夾）、I4。
- **靠它搬的**：eca-claude、eca-pi、`cli.json`、aos-mcp、`tools_sub`、slash 信、screen。
- **大小**：大（要 tmux 與真的 CLI，沒有原型可抄）。**優先**：P0 或 P1，看第 1 題。**方向題**：第 1 題。

### I6. proc 怎麼找到 kernel（subagent 用）

- **領域**：kernel。
- **要回答的問題**：agent 的工具要起一隻子 agent 時，去叫哪個 kernel。kernel 現在只給 `AOS_PROC_SELF`（主檔 34），proc 不知道誰管它。
- **草樣（兩種，選一）**：
  - 甲：`kernel exec` 時 env 再多一個 `AOS_KERNEL=<管它的 kernel 的根基，絕對路徑>`。subagent 工具叫 `$AOS_KERNEL kernel exec <S>`。**這會動到主檔 34～35**（多一個 env）。子 agent 跟自己同一層。
  - 乙：agent 的本體自己也合 kernel 規範：`X kernel exec <S>`、`X kernel ls`、`X/kernel/procs/<id> agent ask …`（主檔 30、47 的切法）。subagent 工具叫 `$AOS_AGENT_SELF kernel exec <S>`。子 agent 掛在自己底下，`X ctl stop` 時一起收。不加 env、不動條文；`quad-1206` 第 1、2 刀做過這個形狀（舊介面）。
  - 兩種都不需要的情形：一次性的子 agent＝把定義當工具，`S agent ask`（主檔 61）已經有；fork＝起同一份 S 再用 `history ls -a -j`、`history append` 把對話抄過去。
- **依賴**：kernel v0.1.0（29～40）、主檔 316（隔離交給執行環境，第 61 段選乙）、agent v0.1.4 的 `AOS_AGENT_SELF`（138）。
- **靠它搬的**：subagent、fork、agents_ctl、`AOS_PARENT_STACK`、`max_subagents`、kernel 串鏈。
- **大小**：甲小、乙中。**優先**：P0（wf 的隊伍靠派子 agent）。**方向題**：第 3 題。

### I7. 用量、問完模型的事件、compact（agent v0.1.x 草樣）

- **領域**：agent（llm 的回覆格式加一個可選鍵）。
- **要回答的問題**：agent 用了多少 context、花了多少 token；對話太長時怎麼收；每次問模型、叫工具的帳怎麼留。
- **草樣**：
  - llm 的回覆可多帶 `"usage": {"input": N, "output": N}`（可選）。**這會動到主檔 125**（加一個可選鍵）。
  - `X agent usage`：第一行是最近一次問模型的 input token 數，之後幾行是累計；llm 沒回 usage 就印空。
  - 新事件 `llm`：問完一次模型（JSON 帶 usage、花了幾毫秒）；`tool` 事件多帶花了幾毫秒。主檔 146「之後要加再加」。
  - compact **不開新機制**：出廠一支 notify hook 掛在 `done`，看 `X agent usage` 過門檻就 `ctl pause` → `history ls -a -j` → 叫 llm 寫摘要 → `history summarize <範圍>`（主檔 111）→ `ctl resume`。要的話以後加 `X agent compact` 當語法糖（像 goal，主檔 167）。
  - 帳：出廠一支 notify hook 掛 `llm`、`tool`，自己寫 jsonl。格式不進規範。
- **依賴**：agent v0.1.1～0.1.3、v0.1.5（95～157）。
- **靠它搬的**：context_wrap、slash `/compact`、`/usage`、observed.jsonl、before／after_compact（變成 hook 腳本自己的事）。
- **大小**：小。**優先**：P1。**方向題**：無。

### I8. 計時（timer 領域，新）

- **領域**：timer。
- **要回答的問題**：到某個時間、或每隔多久，去叫誰、叫什麼。
- **草樣**：T 是一隻 proc（合 proc 規範）。
  - `T timer add [--name N] (--every S | --after S | --at <時刻>) <target 絕對路徑> [argv...]`：stdin 存起來，每次到點當 stdin 交過去；stdout 最後一行是名字。
  - `T timer rm <名字>`；`T timer ls`：一行 `名字 TAB 何時 TAB target 與 argv`。
  - 到點＝照呼叫格式叫一次，不看回覆（失敗記 T 自己的 log）。
  - cron 寫法含空白，呼叫格式第 7 條不支援帶空白的參數（主檔 23），先不做。
- **拼法**：定時叫醒＝`T timer add --every 600 /abs/X agent say`（話走 stdin）；proto8 的 on_clock＝`T timer add --every 60 /abs/X agent emit tick`，再在 `tick` 上掛 hook（主檔 159～165）。agent 這邊不用加東西。
- **依賴**：呼叫格式、proc v0.1.0、agent v0.1.6 emit。
- **靠它搬的**：aos-clock、clock_register、on_clock、peek_clock、mail_notify、goal 的定時版。proto8 的「用格算期限」（兩鐘規則）不搬，一律用秒。
- **大小**：小。**優先**：P1。**方向題**：第 7 題。

### I9. 使用者專區與 agent 間的信（user 領域，新；say 加一個旗標）

- **領域**：user；agent。
- **要回答的問題**：agent 要問人一題，題目放哪、人怎麼答、答案怎麼回到 agent、agent 怎麼確認答案真的是人答的；agent 之間的「要求／完成／卡住」怎麼傳。
- **草樣**：U 是一隻 proc。
  - `U user send [--kind decide|verify|trial|chore|fyi] [--reply <根基>]`：信的 JSON 走 stdin；stdout 最後一行是信的 id。
  - `U user ls`；`U user show <id>`；`U user answer <id>`（答案走 stdin，人用）。
  - 人答了之後：U 對 `--reply` 的根基叫 `agent say`，內容是答案與信的 id。
  - `U user verify <id>`：印出這封信留底的答案；沒有就 `error: no answer for <id>`。
  - agent 之間：先不開 mail 領域。要求與回答＝`B agent ask`，或 `say`＋`listen <id>`（主檔 81～89）；`say`、`ask` 加 `--from <絕對路徑>` 讓對方知道是誰。不進對話的信＝`B agent emit mail`，B 自己掛 hook 決定怎麼處理（主檔 159～165）。六種 status（REQUEST／DONE…）當成文字慣例，不進規範。
- **依賴**：agent v0.1.0（81～93）、v0.1.6、proc v0.1.0。`--from` 是在主檔 81 的 say 上加旗標。
- **靠它搬的**：`aos-user send／verify／answer`、`~/.aos/user/`、letter.json、門與公告、mailbox_send／peek／read、mail_notify、brain_notify。AGENTS.md 鐵律 2 把「專區回信、verify 驗過」當授權來源，所以 verify 一定要有對應。
- **大小**：中。**優先**：P1。**方向題**：第 5 題。

### I10. llm kernel（llm 領域的管理面）

- **領域**：llm。
- **要回答的問題**：很多 agent 共用模型時，排隊、同時幾個、額度、金鑰放哪。主檔 201、315：「以後可能有llm kernel的實作規範」。
- **草樣**：L 是一隻常駐 proc，開 `.sock`。
  - 問模型：照 agent v0.1.3 直接呼叫 L，不加東西；argv 是 `llm set` 記下的參數（例如 `--model xxx --effort high`）。agent 端就是 `X agent llm set /abs/L --model xxx`。
  - 管理：`L llm ls`（一行一個：名字 TAB 說明）、`L llm usage`（額度與已用）。
  - 排隊、同時幾個、金鑰：L 自己裡面的事；超額就回 `error: budget exhausted …`，agent 那邊照主檔 127 當「沒問成」。
- **依賴**：agent v0.1.3（117～130）、設計原則 3（201）。
- **靠它搬的**：kernel_llm、能力包、budget／ledger、slots／queue、llm-team、aos-llm ls。`aos-llm send／recv／regret` 不搬（撤回＝`agent ctl cancel`，主檔 98）。
- **大小**：中。**優先**：P2（原型的 `llm/litellm` 直接打本機 proxy，金鑰本來就不在 agent 這邊）。**方向題**：第 6 題。

### I11. 一棵樹裡誰是什麼（介面檔）

- **領域**：iface（`proto9/spec/iface.md` 那套）。
- **要回答的問題**：拿到 `kernel ls` 的一串 id，怎麼知道哪隻是 agent、哪隻是 eca、哪隻自己又是 kernel。
- **草樣**：`$AOS_HOME/iface/{proc,kernel,agent,eca,tooldef}` 各一份介面檔；`iface-check <介面> <X>` 的 stdout 第一行 `ok` 就是合（iface.md §3 第 2 條）。全景頁＝`kernel ls -l`（I1）＋逐隻量＋`X agent status`。
- **卡在**：量 agent 介面要對它做呼叫，「檢查時准做哪些呼叫」使用者說「後續再來做另一個版本的規範」（主檔 318）。這題先解才寫得出 agent 的介面檔。
- **依賴**：iface.md §3、§4、§7；I1。
- **靠它搬的**：全景頁 `/api/tree`、`ctl ls --deep`、`ctl who`、wf 的 agent 名單。
- **大小**：中。**優先**：P1。**方向題**：無（主檔 318 已是使用者自己留的題）。

### I12. hook 補事件與改寫

- **領域**：agent。
- **要回答的問題**：要不要 proc 起來／要停時的事件；hook 能不能改參數或內容（proto8 是「退 0＋stdout 一個 JSON＝換掉那幾鍵」）。
- **草樣**：事件 `started`、`stopping`（notify）；改寫用 `hook <事件> add -r|--rewrite`，只能掛 before_ 開頭的，stdout 的 JSON 換掉事件裡同名的鍵。
- **依賴**：agent v0.1.5（141～157）。`-r` 要在主檔 147～151 多一種掛法。
- **靠它搬的**：loop 的 after_start／after_stop（screen_linger 用）、before_tool 改 arguments、after_tool 改 content。
- **大小**：小。**優先**：P2（蒐集裡出廠的 handler 沒看到有用改寫的，等真的有人要再做）。**方向題**：無。

### 總表

| 介面 | 領域 | 一句話 | 大小 | 優先 | 方向題 |
|---|---|---|---|---|---|
| I1 停了再起、本體留著 | kernel | `kernel start`、`ls -l`、停了列與本體留著、agent 接著原本體 | 中 | P0 | 2 |
| I2 工作夾 | agent | `agent ws`／`ws set`、`S/agent/ws`，叫工具的 cwd | 小 | P0 | 4 |
| I3 出廠佈局與工具包 | tooldef | `$AOS_HOME/tools/<包>/<工具>/`、`tools add -t`，一包不開新指令 | 介面小、工作大 | P0 | — |
| I4 `tools call` | agent | 外面經 agent 叫它的工具，照樣過檢查與 hook | 小 | P0 | — |
| I5 eca 補完 | eca | `S/eca/cli`、aos-mcp 轉接、eca 做到哪的表 | 大 | P0／P1 | 1 |
| I6 proc 找 kernel | kernel | subagent 去叫哪個 kernel：env 或 agent 自己合 kernel | 小～中 | P0 | 3 |
| I7 用量與 compact | agent | llm 回 usage、`agent usage`、事件 `llm`；compact 用 hook 拼 | 小 | P1 | — |
| I8 計時 | timer（新） | `timer add／rm／ls`，到點照呼叫格式叫一次 | 小 | P1 | 7 |
| I9 使用者專區與信 | user（新）、agent | `user send／answer／verify`；agent 間用 ask／say＋`--from` | 中 | P1 | 5 |
| I10 llm kernel | llm | L 是一支 `.sock` 的 llm，加 `llm ls`、`llm usage` | 中 | P2 | 6 |
| I11 誰是什麼 | iface | 五份介面檔＋`iface-check`，給全景頁用 | 中 | P1 | —（主檔 318） |
| I12 hook 補事件與改寫 | agent | `started`／`stopping`、`-r` 改寫 | 小 | P2 | — |

### 跟 02 不一樣的地方

- **拿掉 02 第 8 項（複合領域盟約）**：使用者說「後續有需要再去出一版新規範」（主檔 317）。搬 proto8 用不到它：活不活看 `kernel ls -l`，agent 的狀態看 `X agent status`。
- **拿掉 02 第 12 項（資源限制）當介面**：主檔 316 已選「交給執行環境」。要限資源＝換一個會限資源的 kernel 實作；`exec` 的 target 不限 unix 路徑、可自行加參數（主檔 31、37），不必改規範。
- **02 第 14 項（boot）、第 15 項（帳與 log）不獨立**：併進 I3、I7。
- **02 第 4 項的「`tools add <夾>` 是包時全加」不做**：迴圈就拼得出來。
- **02 漏的**：`tools call`（I4）、工具逾時（I3）、agent 起來時接著原本體（I1）、llm 回覆沒有 usage（I7）、`say --from`（I9）、eca 做到哪的表（I5）、一次性 subagent 已經有（I6）。

## 3. 建議不搬（或換做法）

| 東西 | 理由 |
|---|---|
| aos-loop、aos-fsm、aos-idle、`stage.txt` | agent 裡面怎麼跑，規範不管；原型一支常駐行程就做完 |
| procs_requests 信箱、poke、`ctl.json`／`seq`、`state_flux` | kernel 的 `.sock` 當場回覆 |
| aos-post 當全部 IPC 的底層、aos-llm send／recv／regret | 呼叫格式取代；撤回＝`agent ctl cancel` |
| aos-lock、aos-sweeper、prune、leftovers、stuck 判定 | kernel 實作裡面的事，不是對外介面 |
| aos-directive（`$ref`／`$env`）、jsonx 那 8 支 | proto9 的原始碼是普通檔與連結；`.aosm` 只指路（主檔 222） |
| `agent.py` 編譯、`defs.load`、kits、agent_def、tools_def | `S/agent/` 直接擺檔；kits＝另一份原始碼夾 |
| stack 覆蓋層（只存差異、`null` 關掉） | 本體就是它自己那一份（I1）；要關一支工具就 `tools rm` |
| self_* 七支、agents_ctl | 改成 `$AOS_AGENT_SELF agent …`（I3）；管別人＝拿到對方根基直接叫 |
| cooldown／retry／quiet | 主檔 127：沒問成就回 idle，下次有人說話再送 |
| slash 信 `/clear`、`/status` | `history rm`、`agent status` 已有；eca 的走 `say /xxx`、`peek`（主檔 185～187） |
| 兩鐘規則（期限用格算）、peek_clock | 一律用秒；時間直接問系統 |
| 三套沙箱（aos-sandbox、limits／subuid、mini-sandbox）、kernel 白名單、kernel_gate | 主檔 316 交給執行環境；做成「另一種 kernel 實作」 |
| board／comm、guard、claude／codex 工具、reviewer 換版線、eca-claude-alt | 出廠定義沒掛（`knowledge/aos/packs.md`「in no stock definition」）或只差一個參數 |
| aos-gdb | `agent ctl pause`、`history`、before_tool 的 `-b` hook 蓋掉大半；等有人要再說 |
| 全景頁的 aide、captain 子命令、`/classic`、`/api/compact`、`ui/v1` | 已失效或相容保留（`01-蒐集-前端與部署.md` 第 4 節） |
| 錯誤代號（`BodyBad`、`CtlRejected`…） | 現行只有 `error: <英文>`；要不要分種類看 error 回報那條線 |
| 知識庫格式（`_index.json`、`_description.md`） | 不用搬：跟呼叫格式不衝突，可讀檔本來就是呼叫目標（主檔 18）；內容要重寫是另一件事 |

## 4. 建議順序

照「一版疊一版」排；每一步都能在原型上用假模型驗。第 1 題選乙的話，第 5 步提到第 2 步之後。

| 步 | 做什麼 | 做完之後 proto8 的哪些用法能在 proto9 跑 |
|---|---|---|
| 0 | 原型對齊已定的：`goal set -m`、`ctl pause -t`（原型 `agent.py` 只有 `-n`） | 不是新介面；先讓原型等於規範 |
| 1 | I2 工作夾＋I3 佈局與第一批工具（look、change、delete、shell、json、index）＋I4 `tools call` | 一隻 API 模型的 agent 在某個專案夾讀檔、改檔、跑指令（proto8 start-api 的那隻，少了 llm kernel） |
| 2 | I1 停了再起 | 停掉、隔天叫起來接著做；`ctl ls` 看全表；重開機後對話還在 |
| 3 | I7 用量與 compact | 長對話自己收尾壓縮；每次問模型與叫工具有帳 |
| 4 | I6 proc 找 kernel | subagent、fork、派一隊子 agent 再收回答 |
| 5 | I5 eca 補完 | eca-claude、eca-pi：Claude Code 當 agent 的身體，用得到 aos 工具 |
| 6 | I8 計時 | 定時叫醒、每 N 秒發事件、到期提醒 |
| 7 | I9 使用者專區與信 | wf 隊伍問使用者一題、等答案、驗過才動手；agent 互相交辦 |
| 8 | I11 誰是什麼 | 全景頁改讀 proto9 的樹 |
| 9 | I10 llm kernel、I12 hook 補 | 多隻共用額度與排隊；改寫參數的 hook |

做到第 7 步，使用者現在每天的用法（eca 隊伍＋wf＋專區）才整個離得開 proto8。

## 5. 給使用者拍板的題目

一次一題，照這個順序問。推薦只是推薦。

### 第 1 題：先搬哪一條

- **為什麼要問**：決定第 4 節的順序，也決定下一個原型做什麼。
- 甲：先搬 API 模型那條（第 1～4 步），eca 排第 5 步。現有原型接得上，每步都能用假模型驗。
- 乙：第 2 步之後先做 eca（要 tmux 與真的 Claude Code），工具與 subagent 往後。你每天用的那條先到位。
- 丙：兩條同時開兩條線。
- **推薦甲**：eca 要靠工作夾、`tools call`、停了再起（I2、I4、I1），這三樣不管選哪個都得先做；做完再開 eca，eca 那條不必回頭改。代價是真的能離開 proto8 的日子比乙晚。

### 第 2 題：停掉的 proc，本體與對話留不留

- **為什麼要問**：主檔 99 留的題；決定 kernel 要不要加 `start`，也決定 agent 重起後是不是同一隻。
- 甲：停了就沒了，名單上拿掉（原型現況）。要接著做＝自己先把 history 存出來，再起新的、用 `history append` 塞回去。
- 乙：停了列與本體都留著，`kernel start <id>` 用原本體再起，agent 接著原來的 history 與設定（I1 的草樣）。
- 丙：kernel 不加 `start`；本體留著，由 `kernel exec` 加一個旗標指定「用這個舊本體起」。
- **推薦乙**：proto8 的 sleep／wake、重開機接續都靠它，一個子指令就夠；甲會讓「agent 自己改過的工具與 hook」一停就不見。

### 第 3 題：subagent 去叫哪個 kernel

- **為什麼要問**：proc 現在不知道誰管它（主檔 34 只有 `AOS_PROC_SELF`）；選法決定子 agent 掛在樹的哪裡。
- 甲：kernel 起 proc 時多給 env `AOS_KERNEL`。最小，但動到主檔 34～35；子 agent 跟自己同層，自己停了它們還在。
- 乙：agent 的本體自己也合 kernel 規範，子 agent 掛在自己底下（`X/kernel/procs/<id>`），自己停了一起收。不加 env；每隻要帶子 agent 的 agent 多做一份 kernel 的事。
- 丙：規範不定，工具自己想辦法（起 agent 的人把 kernel 路徑寫進工具）。
- **推薦乙**：父子關係直接看得到，也不用讓下屬知道老闆的 kernel 在哪（第 61 段那個隔離的洞不會變大）；12-06 你提過「agent當kernel管理agent」，quad-1206 試過走得通。乙比甲多的是實作量。

### 第 4 題：工作夾放哪一層

- **為什麼要問**：所有檔案工具與 eca 都靠它；現在工具的 cwd 是本體夾（主檔 246），摸不到專案。
- 甲：agent 領域：`X agent ws`、`ws set`、`S/agent/ws`；叫工具時 cwd＝工作夾（I2 的草樣）。
- 乙：kernel 領域：`kernel exec --cwd <絕對路徑> <target>`，整隻 proc 的 cwd 就是專案夾。要改主檔 246 那句「cwd 就是那個資料夾」（那句是 AI 定的）。
- 丙：不設計：工具一律只收絕對路徑，專案在哪寫在系統提示裡。
- **推薦甲**：跟 llm、system 同一個模式（原始碼有預設、跑著能換），不碰 kernel；丙最省規範，但模型每次都要打整條路徑，shell 工具還是需要一個 cwd。名字用 `ws` 還是 `cwd` 請你定。

### 第 5 題：使用者專區與 agent 之間的信

- **為什麼要問**：wf 隊伍每天用 `aos-user send／verify`；AGENTS.md 把「專區回信、驗過」當授權來源。proto9 現在只有 say 與 emit。
- 甲：專區做成一隻 proc，新領域 `user`（send／ls／show／answer／verify），答案用 `agent say` 送回；agent 之間不開新領域，用 ask／say＋`--from`，不進對話的用 emit（I9 的草樣）。
- 乙：另開 `mail` 領域：每隻 agent 有信箱（`X mail send／peek／read`、六種 status），使用者專區是其中一個信箱。最像 proto8。
- 丙：先不設計，proto8 的 `aos-user` 原樣留著用，等其他都搬完再說。
- **推薦甲**：agent 之間的要求與回答，ask／listen 已經對得上（id 就是回信對得上的那個號碼），再開信箱是第二套投遞；人不是 agent，才需要一個放題目的地方。丙可以當過渡。

### 第 6 題：llm kernel 現在要不要做

- **為什麼要問**：主檔 315 你說「以後可能有」；proto8 的排隊、額度、能力包都在它身上。
- 甲：現在不做。llm 就是 `$AOS_HOME/llm/<名>` 一支可執行檔，直接打本機的 proxy（原型現況）；排隊與額度交給 proxy。
- 乙：做一支 `.sock` 的 L，問模型照 v0.1.3 不變，多 `llm ls`、`llm usage`（I10 的草樣）。
- 丙：照 proto8 做成收信排隊的站。
- **推薦甲，乙排在後面**：金鑰現在就不在 agent 這邊；等真的有多隻搶額度再做乙，那時它只是「換一個 llm 的路徑」，agent 規範不用改。丙要把信箱搬回來，不推薦。

### 第 7 題：計時放哪

- **為什麼要問**：proto8 的定時叫醒、on_clock、信到了通知都靠時鐘；proto9 完全沒有。
- 甲：新領域 `timer`，一隻 proc，`timer add／rm／ls`，到點照呼叫格式叫一次（I8 的草樣）。
- 乙：不做，用系統的 cron、systemd timer 去叫 `agent say`／`emit`。
- 丙：做進 agent：加一個內建事件（例如每 N 秒發 `tick`），hook 掛上去。
- **推薦甲**：agent 要能自己登記「十分鐘後叫我」，乙在沙箱裡多半用不了、agent 也不好自己改 crontab；丙讓每隻 agent 都多一個計時器，而且叫不到 agent 以外的東西。

## 6. 證據不足／風險

- **主檔是 AI 擬的草稿**（主檔第 1 行：「還不是他親手寫的定稿」）。上面引的行號裡，246、252～258、261～264 是「AI 自己加的或改的（可以撤）」；I1、I2 有踩到 246，使用者若撤掉要跟著改。
- **`error:` 那套可能換**：另一條線推薦改成回覆最後附收尾。換了的話，草樣裡「stdout 第一行 `error:`」要全部跟著改，介面清單不變。
- **走 `.sock` 的工具拿不到 env**（原型 README 洞 43，沒測）：I3 的 `AOS_AGENT_SELF`、I6 甲的 `AOS_KERNEL` 都靠 env，對方執行時用的是對方的 env（主檔 24）。出廠工具都做成自己執行的可以避開，但沒驗過。
- **呼叫格式不帶「誰在叫」**：I9 的 `--from`、I10 的每人額度都只能自報。proto8 也是自報不驗（`letter.json` 的 `sender`），所以不算退步；但 `user verify` 擋不擋得住假答案，跟 proto8 一樣只到「同一個 Linux 帳號」的程度（AGENTS.md 鐵律 2 的說明）。
- **I5 沒有任何原型**：tmux、Claude Code 的 session、MCP 轉接、CLI 自己的工具擋不擋得住，全是照 proto8 的做法推的，沒在 proto9 的介面上試過。大小「大」是估的。
- **I6 乙的依據是舊介面的實驗**：quad-1206 用的是 12-06 的 `.aos/kernel/exec`，它的 `run.sh` 現在跑不完（README 12-07 註）；照 12-07 規範做「agent 自己合 kernel」沒人試過。
- **空白參數**：呼叫格式不支援帶空白的參數（主檔 23）。I8 的 cron、I9 的標題、I5 的 CLI 旗標都會碰到；草樣一律把這類內容放 stdin，但沒逐個驗。
- **proto8 工具逐支的 stdin 欄位沒驗**（`01-蒐集-agent-tools.md` 第 4 節）；I3「工作大」是照支數估的。「出廠 handler 沒有用改寫的」（I12）是從蒐集的描述看的，沒逐支讀程式。
- **`proto9/spec/README.md`、`spec/obey.md`、`docs/01`** 是 12-07 之前的模型，沒標哪些已被取代（`01-蒐集-proto9規範.md` 第 5 節）。I1、I3 寫成規範時會跟它們撞，要先標舊。
- **沒查到**：全景頁、aos-share、aos-grow、aos-gdb 現在有沒有人在用；I11 排 P1、gdb 列不搬，是在「沒有使用紀錄」的前提下排的。
- **原型第 7 輪之後有沒有再改**：只確認 `agent.py` 沒有 `goal set -m`、`ctl pause -t`（第 4 節第 0 步），其他條沒逐條核。
