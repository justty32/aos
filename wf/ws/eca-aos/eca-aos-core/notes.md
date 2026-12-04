eca-aos-core 的工作筆記：這個位子是什麼、開工先讀哪幾份，以及做過之後學到、下一個人該照做的事；代班的 Claude 子 agent 也讀這份、收工前寫回。

← [我的地盤](README.md)｜[地盤規矩](../../README.md)

## 這個位子是什麼

- 專管 aos 本體程式庫 `proto8/py/` 與 `proto8/cpp/`。使用者 11-23 答七題：「都按照推薦。但py/cpp可以開了，這是aos本體程式庫，是重要對象。」
- 名字 `eca-aos-core` 是 eca-aos 取的。有活才掛；沒掛時由 eca-aos 派 Claude 子 agent 代班。代班沒有對話記憶，全靠這份筆記。
- 職責、讀寫範圍、交接、模型的正本在角色卡 [wf/org/core](../../../org/core/README.md)，這裡不重抄。

## 開工先讀

1. 角色卡 [wf/org/core](../../../org/core/README.md)。
2. 規矩卡 [rules-card](../../../workflows/common/rules-card.md)（「活樹旁九條硬規則」全部適用）。
3. [conventions](../../../workflows/common/conventions.md)（程式碼慣例）與 [code map](../../../knowledge/code-map.json)（只讀要動的那個夾的逐檔表）。
4. [feature-dev](../../../workflows/feature-dev/README.md)、[testing](../../../workflows/testing.md)。
5. 這份筆記下面「學到的」。

## 學到的（給下一個人）

做過一件之後，把下次要照做的步驟、踩過的坑寫在這裡；使用者直接交代給這個位子的規矩，逐字附日期另開一節。

### 問腦這條路在哪幾個檔（11-23 代班查 index_view「全部必填」）

- agent-fsm 的 think 格 `templates/agent-fsm/brain.py`（約 190～244 行）：`aos-tools ls --json` 取每支工具的 `description`、`parameters`，原樣包成 chat 寫法 `{"type":"function","function":{...}}`，不補 `required`、不帶 `strict`。
- llm kernel 收信後叫包的 `exec`：範本 `templates/kernel/llm-kernel/kernel.json`，gpt 那幾包寫 `"api": "responses"`；`endpoints/litellm/_entry` 是 `aos-exec lib/tools/base/llm_http --key-env LITELLM_KEY`。
- `py/tools/base/llm_http/_entry`（約 90～123 行）組 body、決定打 `/chat/completions` 還是 `/responses`；`responses_api.py` 的 `_tool()`（30～34 行）只把 `function` 那層攤平，`parameters` 不動。
- 之後是 `~/repo/llm_proxy` 起的 LiteLLM 1.87.5（uv 暫存環境，site-packages 在 `~/.cache/uv/archive-v0/<雜湊>/lib/python3.12/site-packages/`，看 `_uv_ephemeral_overlay.pth` 找）；chatgpt 那支是 `litellm/llms/chatgpt/responses/transformation.py`，tools 原樣過。
- 工具入口的參數檢查在 `py/aos/tool_io.py`：`arguments()` 驗型別，`_drop_nulls()` 把有型別的鍵的 `null` 當成沒給（空字串不算）。

### 不叫真模型、把 aos 送出去的請求抓下來

- 做法：抄 `templates/kernel/llm-kernel` 到暫存樹、`kernel.json` 的 `endpoints` 整個換成兩包（一包 `"api": "responses"`、一包不寫），`url` 指到自己起的 Python 假伺服器（`http.server` 綁 `127.0.0.1` 埠 0，存 POST body、回最小合法回應），`exec` 照用 `endpoints/litellm`。`aos-exec --stack T/k T/kdef` 起 kernel，`AOS_LLM_KERNEL=T/k AOS_STACK=T/ws/.stack/ aos-daemon daemon.json` 起 daemon，`aos-agent ctl add`、`llm set model=<包>`、`say`、`listen`。腳本與做法留在 `~/.aos/scratch/idxview-1123/`（`run.sh` 清 `AOS_*` 並 `unset LITELLM_KEY`、`setup.sh`、`ask.sh`、`teardown.sh`、`server.py`）。
- 收工：`aos-daemon-ctl -d <stack> shutdown` 兩次（daemon、kernel），假伺服器 kill 自己記的 pid。
- 工具單叫（不經腦）：`echo '<JSON>' | aos-tools --file $AOS_HOME/templates/agent-fsm/tools.json call <工具>`，設好 `AOS_WS`、`AOS_STACK`（`calltool.sh`）。
- 收尾核對 `pgrep` 時，活樹別的 eca 可能剛好起來（11-23 遇到 eca-aos-kb、eca-aos-templates），用 `readlink /proc/<pid>/cwd` 分清楚是不是自己的，不要動。

### Responses 沒帶 strict＝strict true（11-23 線 eca-aos-core-1123 實證、已修）

- 實證：直接打 `http://127.0.0.1:4000/v1/responses`（這台 llm kernel 設定 `~/aos-home/llm/kernel.json` 的包寫 `localhost:4000`；LiteLLM 不用金鑰就收，`LITELLM_KEY` 在我的殼裡沒設），模型 `chatgpt-gpt-6-luna-low`，一支三個選填屬性的假工具、`tool_choice: required`。不帶 strict：回顯 `strict: true`、`required` 列滿三個、`additionalProperties: false`，模型叫 `{"query":"apples","limit":10,"pointer":""}`；帶 `"strict": false`：回顯 false、不加 required，模型只給 `{"query":"apples"}`。腳本 `~/.aos/scratch/eca-aos-core-1123/probe.sh none|false <模型>`（清 `AOS_*`，請求與回覆存在同夾 `req-*.json`、`resp-*.json`）。
- 修法：`responses_api.py` 的 `_tool()` 對沒寫 strict 的 function tool 補 `"strict": false`（寫了的照留）；`_tooldef.json` 與 `--help` 各補一句。chat completions 那條不動（strict 預設本來就是 false）。
- 驗：乾淨複本 `install.py` 後跑 llm_http 48 條、kernel_llm 89 條、`py/tests` 762 條全過；再用複本的 llm_http（`e2e.sh`）真打一次，模型只給 query。
- **還沒 install.py 進活樹**：活樹那份 lib/ 照舊會讓 gpt 腦把選填參數填滿，要等 eca-aos 問使用者裝。
- 坑：`zsh` 下 `grep --include=*.md` 會被 glob 吃掉（no matches found），用 Grep 工具或加引號。
- 坑：`commit-request claim/submit` 的檔名在 zsh 裡用 `$F` 傳不會拆字，整串變成一個「檔名」被 claim 住；用陣列 `"${F[@]}"` 或直接寫開。claim 錯了用 `release --line <線> "<那整串>"` 收掉，`claims` 確認空了。

### json_search 的 key:"" 改成報錯（11-23 線 eca-aos-core-1123 第二件）

- `py/aos/json.py` 的 `do_search` 擋 `key == ""`（ArgumentsBad），json_search 與 jsonx_search 共用這支；`value:""` 照字面用不動。兩支的 `_tooldef.json` 的 key 說明補「not empty」。
- jsonx_* 的工具夾在 `py/tools/aos/`，不在 `base/`。
- 動到工具說明時，順手跑 `templates/tests/agent-fsm`（250 條，約 4～5 分鐘）與 `py/tests`（762 條，約 3 分鐘）。

### 工具經 aos-tools call 時看到的環境（11-23 第三件第 1 項）

- `AOS_STACK`＝叫方 stack 裡的小格 `<stack>/tools/<名>/`（不先建），`AOS_STACK_IN_CALLER`＝`tools/<名>`；`AOS_CD` 被 aos-exec 換成**工具自己的夾**。所以工具裡拿得到叫方的 stack（`tool_io.caller_stack()`，11-23 新增），拿不到叫方的定義夾。
- guard 的 `py/tools/agent/guard/scope.py` 早就處理過同一題：`own_stack()` 照 `<stack>/{tools,hookeds}/<名>` 剝小格，`definition()` 去 daemon 表找 stack 裝著 `AOS_STACK` 的那列取 `def`。要再碰「工具怎麼知道 agent 的定義」先看它。
- ws_write 經 aos-tools 叫的定義夾保護怎麼補，11-23 回 NEEDS-USER（三個做法），還沒定。

### 這次的坑

- 測試的跑法：`py/tests/apps/agent` 232 條約 4 分鐘；`py/tests` 765 條約 3 分鐘。
- `py/tools/agent/user_send/tests` 的 `test_tool_missing` 在複本 `source env.sh` 之後一定失敗（PATH 上有真的 `aos-user`），改之前就這樣，不是新壞的。
- 在 Bash 工具裡（zsh）直接寫 `for v in $(compgen -e …)` 不可靠，清 `AOS_*` 一律寫成 `#!/bin/bash` 腳本再跑。
- 一份文件兩項都要改又要一項一個 commit：先把完整版改在複本，回 repo 時先只套第一項的那幾段交掉，再整份抄回去交第二項。

### 讀 daemon 表找定義夾：py/aos/daemon_table.py（11-23 第四件）

- guard 的 scope.py 與 ws_write 共用 `aos.daemon_table`（`table_rows`、`definition(env, stack=)`、`TableError`）。scope.py 用兩支薄包裝把 `TableError` 轉成 `ScopeError`，guard 的測試照舊改 `scope.time.sleep`、看 `scope.TABLE_RETRY_S`。
- scope.py 找 aos 套件時自己插 `sys.path`、import 完自己拿掉：guard.py 與 test_scope 都是「插第 0 格、import scope、pop(0)」，插在第 0 格不拿掉會被它們 pop 錯格。
- 真 daemon 的暫存樹做法：`AOS_STACK=$T/d/ aos-daemon daemon.json &`、等 `$T/d/state.json`、`AOS_DAEMON=$T/d aos-agent ctl add --name me <定義>`（不用 llm kernel，agent 起來閒著），收工 `aos-daemon-ctl -d $T/d shutdown`。腳本 `~/.aos/scratch/eca-aos-core-1123/repro4.sh`。
- 讀表一次約 0.2 ms（一列）；經 aos-tools 整次呼叫 125～155 ms，差異在雜訊裡。
- user_send 的 `test_tool_missing` 11-23 修好（PATH 去掉放著 aos-user 的夾），上一節那條坑已不成立。

### arbitrary_exec 怎麼標（11-23 晚線 arbexec-1123，d20cc7d34、19d8ef838）

- 判準在 C-22：工具本身直接執行、或登記叫的人給的東西才標 true；經由寫檔間接達成的不算（write、edit、json_set 這類不標；使用者 11-23 晚「可以」）。讀這旗標的只有 `py/tools/aos/shell_report/report.py`（`arbitrary_exec is True`、沒 `sandbox`＝open）。
- 標 true 的現在有：shell、run_python、self_tools、self_hook、tools_def、agents_ctl、subagent、agent_def、measure、review_round、promote；fork、screen_linger、do_task、self_llm、self_system 是 false。`py/tools/aos/` 那幾支的 `_metainfo.json` 是單行緊湊寫法，照原樣接在 `"parallel":false` 後面。
- 跑法：`~/.aos/scratch/arbexec-1123/setup.sh`（git archive HEAD＋改動、複本 install.py）、`test.sh`（清 `AOS_*`，六支工具測試＋`py/tests/apps/tools` 124＋`py/tests` 768，全部約 3 分鐘）。

### 11-24 三件只讀調查（線 eca-aos-core-1124）

- 報告在 [report-1124.md](report-1124.md)。要再量閒置輪詢就照抄 `~/.aos/scratch/eca-aos-core-1124/` 的 `sample.py`（60 秒）、`names.py`（daemon 表的 pid 對名字）、`analyze.py sample.json names.json`。
- 量法的坑：aos-loop 的 cwd 是**定義夾**不是 stack；表上那列的 pid 有時是包在外面的 aos-daemon，aos-loop 是它的子行程（看 ppid）。忙著跑長一輪的 eca，`cutime` 一直是 0（子行程還沒收），不能當成「不花錢」。剛 fork 還沒 exec 的行程 cmdline 會是父行程的（`aos-loop loop.json`），別當成它在做事。
- 這台沒有 perf、pidstat、bpftrace；`/proc/<pid>/stat` 的 cutime/cstime 已經夠算每隻的格子 CPU。
- claude 的 MCP：local 範圍存在 `$CLAUDE_CONFIG_DIR/.claude.json` 的 `projects[cwd].mcpServers`，只認完全相同的 cwd；`--strict-mcp-config` 擋掉它，多給一個 `--mcp-config` 就帶得進去。MCP 在檢查登入之前就起，暫存的沒登入設定資料夾就能測，不會叫到模型。

## 交接（11-24 壓縮前寫）

- **做完的**：11-23 第一～四件（a30197e52、733a5fecc、8e14a5e38、a69d96ae7、4226bd3a5、259e8afa9、0093988b0、9ce053bfa、07f639035，都已回 DONE；eca-aos 說都裝過了，最後兩個要它裝）。11-24 三件只讀調查做完：報告 [report-1124.md](report-1124.md)（5d9081236），已回 DONE。
- **還沒開的信**：信箱裡一封 eca-aos 的 REQUEST `01795486423393288569.1105429.695740`「（排在三件調查之後）三件小程式：aos-llm ls 印通道與排隊、列出表外留下的 stack、ctl ls --deep」——還沒 mailbox_read，壓縮後先讀它。
- **要記得的限制**：eca-aos 11-24 說 templates 三分切換延到 11-25 早上，**在那之前 proto8/ 底下一個檔都不能改、不能交**；寫程式的活要先確認這條解了沒（問 eca-aos 或看 wf/progress.json）。不碰 `~/.aos/scratch/tri-split-1124/`。
- 暫存：`~/.aos/scratch/eca-aos-core-1123/`（乾淨複本 clean～clean4、重現腳本）、`~/.aos/scratch/eca-aos-core-1124/`（量測腳本與數據）；沒有留下行程。

### 11-24 三件小程式（線 eca-aos-core-1124；proto8 限制已解，使用者「今天照常改 proto8」）

- 第 1 件 aos-llm ls 整台那行：506cfe678（cpp/aos-llm＋kernel_llm 寫新窗 `slots.json`）。NORMS 附錄4 沒動（範圍外），回信附一句給 eca-aos。
- 第 2 件 `aos-daemon-ctl leftovers`：6ca662af3（只列不刪、沒寫標記檔）。坑：main.py 的 `CTRL` 連 TAB 都換成空白，要逐欄換再用 TAB 接。
- 第 3 件 `aos-agent ctl ls --deep`：db97bc983。三件已回 DONE（附給 kb 的句子、NORMS 附錄4 slots.json 一列請 eca-aos 轉）。
- kernel-chain-check／image-move-check：b914c016f，已回 DONE。三個原因：subagent 沒 AOS_DAEMON 也給 `$env AOS_DAEMON` 指示詞（139d8dd2b 回歸，ctl add 會先在這裡解）；check 把 hook 寫在 kernel.json 的 `hooks`（11-21 起只讀 interfaces.json 的 hookeds＝kernel_hookeds.json，舊鍵被安靜忽略）；image-move-check 連 AOS_HOME 一起清掉（agent-fsm HomeMissing）。等 eca-aos 定：kernel.json 留舊 hooks 鍵要不要報錯。
- 跑 templates 的 check：`bin/chain.sh 名 kernel/tests/kernel-chain-check/check.py`（從複本根跑，log 在複本根）。check 失敗會把暫存樹收掉，要看細節就只在複本的 check.py 加印。
- 要 eca-aos 裝：506cfe678（含 C++ aos-llm）、6ca662af3、db97bc983、b914c016f。
- 乾淨複本腳本：`~/.aos/scratch/eca-aos-core-1124/bin/mk.sh 名 檔…`（git archive HEAD＋疊檔＋複本 install.py）、`run.sh 名 測試夾…`。複本的 lib/ 是抄的不是連結，改了 py/ 要一起抄進 lib/。

### 11-24 下午的四件（eca-aos 來信，線 eca-aos-core-1124；每件一個 commit、不跑 install.py、回 DONE 附 kb 句子）

- **A 兩件已交已回 DONE**：retry＝80d2ee043（`aos-agent ctl retry`）、MCP＝a7f58e07a（cli.json `claude_mcp`，cli_mcp.claude_own；e2e 腳本 `~/.aos/scratch/eca-aos-core-1124/mcp/e2e.sh`）。
- A 信 01795489723948427180.1462868.987190 第 1 件：腦失敗「立刻重試」＝現有指令的子指令（不做工具），清 cooldown、印清之前的狀態；少碰 templates/agent-fsm/*.py（16:00 三分重做會搬去 py/aos/apps/agent_fsm/）。
- A 信第 2 件：eca 帶得到使用者／專案的 MCP（--strict-mcp-config 是主因）；准跨範圍改三份 cli.json（eca-claude、eca-claude-alt、start-eca/agents/ann）＋README＋test_cli_settings；查 git log 當初為什麼加 strict。
- B 信 01795490438622181769.1555798.1056236：self_tools add 加「叫過 N 次自己拿掉」（once／twice 一般化）；fsm 與 eca 兩條路都要；self_tools ls／self_state 看得到剩幾次。
- C 信 01795490534907782473.1569415.1065508：tools.json 的 "$override" 疊的 pack 檔不在或壞 JSON＝只跳過那份、其餘照疊、讓 agent 看得到；agent 自己那層壞了至少保住信箱等基本工具（判斷並說明）。
- **B 已交已回 DONE（2a1a259e7）**：`aos-tools add --uses N`（registry.finish 驗、use_once 倒數／到 0 刪格、flock `.<檔>.uses.lock`；main.cmd_call 有 uses＝counted_call 子行程跑、退 0 才倒數；uses 寫在底檔＝RegistryBad；tooldef.describe 在 description 後接一句＋`uses` 欄；ls 行尾 ` [uses left: N]`）；aos-agent tools add 轉 `--uses`；self_tools 收 `"uses"`（_tooldef 加 integer）。測試 py/tests/apps/tools/test_uses.py 四條、test_self_tools 一條；複本 l7。aos-mcp 實測（`~/.aos/scratch/eca-aos-core-1124/uses/mcp.sh`）：說明帶剩幾次、用完送 list_changed、清單變空。等 py/tests＋apps/mcp＋apps/agent 跑完就交。
- **C 已交已回 DONE（a551bba03）**：registry.read_bases／layers 壞的底檔記進 SKIPPED（_skip）跳過；main.tools_of 印 warning、ls 多「!檔<TAB>broken pack」行；cmd_override 寫新指標時照舊嚴格；aos-mcp --own 壞＝warning 改用 REGISTRY（OWN_BAD 只說一次）；test_override 五條改成 skipped、新 test_pack_skip；重現腳本 `~/.aos/scratch/eca-aos-core-1124/packrepro/run.sh`。fsm 那邊 own 壞的保底沒做（cell_common.tools_file 在 templates/agent-fsm，三分會搬）。原計畫：registry.layers 的底檔（`$override` 陣列每一份）讀不到／壞 JSON／形狀不對＝跳過那份、warning、其餘照疊；agent 自己那份（頂層）壞仍整份報錯，但想想保住信箱。看 read_layer、read_bases、layers（py/aos/apps/tools/registry.py 34～128 行）。
- **D 已交已回 DONE（3812eed62，kernel/hooks.old_key；坑：kernel/hooks.py 自己定義了 open()，要用 io.open）**：kernel.json 留舊 `hooks` 鍵＝不報錯、印一行警告（使用者「1.不報錯。」），別每拍洗版（kernel 每拍新行程：例 mtime 變了才印、或記窗檔）；py/tools/aos/kernel/round.py 讀設定那段（約 41 行 `cfg["hooks"] = hooks.load(...)`）。回 DONE 附 kb 一句。
- **E 三條已交已回 DONE**：② 57baee653（brain_notify）、⑤ cfa726273（aos-agent state）、③ 7ebe15b7e（say 前綴 `[say from 名]`，只在寄件人是 agent 或 --from；sender 回 Who(str).tagged）。原信：ops 三條，每條一個 commit：② brain_notify（py/tools/agent/brain_notify/_entry 約 141～153 行）端點沒在聽／連線失敗／逾時改寫成「端點沒回應，要有人處理」、附下次重試本地時刻（事件 extra 帶 wait_s）、提 `aos-agent ctl retry <名>`；③ say 進對方 history 帶來源（例 `[say from ops]`；終端打的沒身分寫 user／shell 你定），eca 與 fsm 都要、ask 同路也一起；⑤ `aos-agent state` 子命令＝ctl state 的別名（CommandUnknown 時提示）。

### 11-24 下午收尾狀態

- 今天交的（都已回 DONE；05:46 eca-aos 第八次 install 已裝到 7ebe15b7e，033671bc0 還要裝）：506cfe678、6ca662af3、db97bc983、b914c016f、80d2ee043、a7f58e07a、2a1a259e7、a551bba03、3812eed62、57baee653、cfa726273、7ebe15b7e、033671bc0。
- 還開著：fsm 那條「自己那份 tools.json 壞」的保底（等三分把 cell_common 搬進 py/aos/apps/agent_fsm 再補）；retry 沒做真 agent 整段實跑。
- 暫存複本 l1～l12、各重現腳本在 `~/.aos/scratch/eca-aos-core-1124/`；/tmp 有 image-move-check 留的證據夾（沒刪）。
- **F 已交已回 DONE（033671bc0）**：aos-comm own_root（py/aos/comm/root.py:17～22）只在 `<root>/mailbox` 在時才把 `<root>/tools/<名>` 認回 root；lazy 小格＋mailbox 還沒建＝board_set StackMissing。打算：多認 `<root>/stderr.txt`（daemon 起每個 proc 前在 stack 建；apps/agent/common.py 的 MARK 也用它），mailbox 照舊也算；test_comm.py:157 test_agent_root_from_tool_folder 的 bob（兩個都沒有）行為不變；補一條真 lazy 小格（agent stack 有 stderr.txt、沒 mailbox、沒 tools/board_set）。別處同類判斷：mail_notify/_entry:103 是「沒信箱＝沒信」，不是認 root，不用改。報告：wf/ws/eca-aos/temp/eca-aos-sol-3/report.md。
- 11-24 05:11 eca-aos 要我交完 hooks 那件就停手等它 install；我讀到時 ops 三條已交完，已回 PROGRESS 說明、工作樹乾淨。

### 11-24 晚（三分切完 e3edcb02d 之後；我的 stack 搬到 ~/aos-home/.stack/procs/repo-aos/procs/eca-aos-core，舊路徑 symlink；install.py 由 eca-aos 跑）

- 信 01795508350523352210.26746.2827974 四件：(a) 畫面 socket 搬家題已回 PROGRESS（舊 767f… 已無 server，新 9db3… 在跑，不用重開；搬家前沒關畫面＝新 loop 看不到、會 claude -p --resume 撞同一段對話）。(1) templates/agents/agent-fsm/tests 的 test_fork copied[5] 不是 "[aos] fork: you are a fork"；(2) py/tools/aos/defs/tests 的 test_check_tool_path_with_an_unset_variable_is_a_warning 2→1 條 warning；(3) progress eca-bg-mail-1124：背景 Bash 時 new_mail 送不進互動畫面，只查不改、報告放地盤、給選項。
- socket 雜湊：cli_cell.tty_socket＝sha256(realpath(小格))[:16]；socket 資料夾 /run/user/1000/aos-tty-1000/。
- 晚上那封四件：(1) test_fork＝0fae77536（say 前綴不疊在 "[aos] " 開頭的通知上）；(2) defs＝c769fada6（catalog.tools_ls 也看 aos-tools 的「pack … skipped」那行，是 a551bba03 帶進來的）；(3) 背景 Bash 擋新信＝報告 [report-1124-bgmail.md](report-1124-bgmail.md)（只查不改：live_a2a 在 busy.txt 在時無限等、timeout_ms 0；-p 讀到 EOF 才收；過期通知＝mail_notify 寄出不重驗）。坑：在 py/aos 夾裡跑 python3 會被 aos/json.py 蓋掉標準庫，要 cd /tmp 或 -I。
- ③ 查完（bdcef2272，已回 DONE）：claude -p 會等背景 Bash 結束才退出、還自己多開一輪；aos 讀到 EOF 才收＝lock 卡住；main 時間對得上 sleep 7000。等 eca-aos 定 ⑦（-p 第一個 result 就收）⑧（回答取第一個 result）。haiku 額度用了 1/3，腳本 ~/.aos/scratch/eca-aos-core-1124/bgtest/run.sh。

## 交接（11-24 收工）

- **今天全部已交、已回、已裝**（最後一次 install 含 0fae77536、c769fada6；033671bc0 也已在那之前裝）。手上沒有開著的信。
- **下次開工會派的**：progress `eca-p-first-result-1124`——使用者答「好，但是先記著」＝修 ⑦⑧、收工時背景任務跟著收掉。做法：`py/aos/agentlib/cli_print.py` 的 `run_claude_stream`／`print_claude` 讀到第一個 `result` 就當這一輪答完、回答取第一個 result、放掉 lock，然後收掉 `claude -p` 行程（連它的背景任務）。**在 eca-aos 派之前不要動 cli_print.py。** 依據：[report-1124-bgmail.md](report-1124-bgmail.md) 第 7 節；重現腳本 `~/.aos/scratch/eca-aos-core-1124/bgtest/run.sh`（haiku，額度剩兩輪，eca-aos 叫先留著）。
- **之後再排的**：fsm 那條「自己那份 tools.json 壞」的保底（cell_common 已搬進 py/aos/apps/agent_fsm，跟 reply-check 一起排）；tty_socket 搬家後認不得舊畫面（選項待給）；過期 new_mail 通知（報告選項 ④）。
- 新規矩：三分後 stack 在 ~/aos-home/.stack/procs/repo-aos/procs/eca-aos-core（舊路徑 symlink）；py/cpp 改完 install.py 一律由 eca-aos 跑。

### 11-24 晚（家機）home-gitignore-1124

- main 信 01795526183223735704.609696.867477：.gitignore 的 /.stack/、/_stack/ 規則留著，只改註解（stack 現在兩台都在 ~/aos-home/.stack/procs/repo-aos，規則防誤收）。交 4b17a8341，git check-ignore 確認兩條照樣忽略；repo 根已無 .stack／_stack。已回 DONE。

### 11-24 晚（家機）home-listen-1124（main 信 01795526309613972480.627214.880116；narr-amber 回報②②b③）

- ② aa8bd9cef：aos-mcp 以前讀一行做完才讀下一行（main.py 主迴圈），長 listen 擋住同時叫的別的工具。改成 tools/call 各一條執行緒（新 py/aos/apps/mcp/serve.py：Server.send 拿鎖、gate＝_metainfo parallel false 同名排隊、notifications/cancelled 收行程群不回、stdin 讀完 join）；hook 一次一個（HOOK_TURN；同 hook 小格 event.json 的 .tmp 會撞，test_hooks 約 1/8 抓到）；回覆與 list_changed 連著寫。test_list_changed 改一則一則講（converse）。
- ②b bc8938198：aos-agent listen／ask 加 --mailbox DIR（看 new/、cur/ 的 letter.json，in_reply_to 是那封＝印 `[aos] listen: …` 退 0，信留著）；subagent 的 listen／ask 帶 ME["stack"]/mailbox；NOTE_KINDS 加 listen（docs/NORMS N-43 續那份列種類，不在我範圍，請 kb）。subagent 帳加 flock、parallel 改 true（不然 state 仍排在 listen 後面）。
- ③ 255d6da30：agent_fsm/wait.py observed think 列加 reasoning_effort（sent.json 也記），templates/tests/agent-fsm/test_cells 加一條。
- 測：乾淨複本 `~/.aos/scratch/core-listen-1124/`（bin/mk.sh、run.sh、suite.sh；l0＝HEAD 基準、l5＝全部改動）：apps/agent、apps/mcp、subagent tests、apps/tools、apps/eca、templates/tests/agent-fsm（253）、py/tests 頂層、defs 全綠，跟基準比沒新紅。repo 跑過 install.py（main 准）。
- 沒做：claude 真 session 端到端（Claude Code 實際並發叫兩個 aos 工具）沒跑；並發 add 搶配額沒寫測試（鎖有、測不到窗）。已在跑的 aos-mcp 要 session 重開才吃到新碼。
- kb 跟上（11-24 晚收到）：知識庫 37a101e9a（mcp.md、talk_settings.md、subagent.md、me.md 的 observed 三種列），NORMS 種類表加 listen e7a73061f（main 准）；對過 me.md 的句子與程式一致。這件收完。

### 11-25（線 eca-aos-core-1125a／b）

- -p 第一個 result 就收：6f8fd99a6（cli_print.run_claude_stream：RESULT_GRACE_S 3、stop_group 收群組＋子孫、回答取第一個）；live_mail 那條沒動（等 eca-aos 定）。haiku 三輪額度用完。
- idle-polling 第 0 刀 5e79d6f0b（install.py compile_lib；py/scripts/idle_cost.py 常備量測）、第 1 刀 c2eb8f3fe（gate 鍵：Loop::ask_gate，aos-loop 在 before_point 前、aos-daemon 在 run_body 前，poke --all 不問）。repo install.py 跑過（exit 0），我現在可以自己跑 install.py（eca-aos 11-25 兩封都這樣說）。
- **第 0 刀的教訓**：一拍 CPU 降一半（eca 170～200→80 ms），但 interval_ms 從一拍結束算，拍變短就拍得更勤（每秒 1.2～1.7→2.0），閒置總核數沒降。要省核數得靠閘不起 Python（第 3 刀）。規劃 06 的「4.3→2.6」估法不成立。
- 量法：`python3 -I proto8/py/scripts/idle_cost.py --seconds 60 --json …`；每拍 CPU 用 `~/.aos/scratch/eca-aos-core-1124/sample.py`＋`analyze.py`（取樣器自己約 0.2 核）。數字在 `~/.aos/scratch/idle-1125/`。
- 坑：Bash 工具是 zsh，沒有 mapfile；多檔 commit 一律 `bash -c '…mapfile…'`，不然 claim 到 "."（要 release）。
- 等 eca-aos：第 2 刀以後再派；閘失敗照跑或收工；live_mail 要不要也改。
- live_mail（cli_stream.run_claude_stream_mid）沒改（eca-aos 11-25）：若之後有人開 live_mail，背景任務在跑時的行為照舊（照樣投信、等背景做完才收）。
- 11-25 後來的決定（eca-aos 信）：閘失敗＝照跑（維持）；**閒置輪詢做到第 3 刀就停**（第 4～6 刀不做）；新 proc 介面在 proto9 做，proto8 不為它改。第 3 刀掛範本前先回 PROGRESS 等一句。
- 排隊中（11-25 收到、還沒開工）：1125f＝eca /compact 後 history 換成上一次的摘要（cli_hook.compact_summary 讀 transcript 時新摘要還沒落檔；方向：用 compact_hook post 的 PostCompact payload 換，先實測有沒有叫）＋人先開口就不補送前情（follow_session 先寫了 session.txt）；compact 第 3 刀 aos-agent history clear-tools（1125c）。

### 12-01（線 eca-aos-core-1201）

- 11-25 下午 session 斷了，第 2 刀沒交；eca-aos 12-01 叫我收尾交件、回數字與第 3 刀要做什麼。工作樹的 aos-idle 等檔原封不動；家機 11-27～30 沒動 proto8/py、cpp。乾淨複本 i3 重跑全套。
- 12-01 17:05 機器下班關機，py/tests 跑一半、這一輪也斷了（教訓：**-p 模式別丟背景等通知，一律前景＋timeout**）。

### 12-02（線 eca-aos-core-1202）

- **第 2 刀已交 493168e2a**（信 01796170722041924801.197629.145266）。重跑時抓到 templates/tests/agent-fsm 的 test_no_clock_hook_costs_nothing：摘要原放 hookeds/on_clock_next.json，沒 on_clock hook 也會建 hookeds/；改放 stack 根 `$AOS_STACK/on_clock_next.json`（hook_clock、idle.hpp、test_parity、test_agent_hooks、README、stack.gitignore 一起改，沒動 templates）。
- 交件被 index_gen 擋：cpp/ 多了 aos-idle 變 16 項＞15，要建 cpp/_index.json，third_party 沒一句話 → 補 cpp/third_party/README.md（首標題就是那句話）。之後 cpp/ 再加夾也一樣要有 README。
- 數字：乾淨複本 i5（`~/.aos/scratch/eca-aos-core-1124/i5`）aos-idle 32、aos-loop 58、py/tests 780、apps/agent 248、apps/eca 229 全過；agent-fsm 266 高負載（load 13～23）下每跑一次有 1 條「wait 退 11≠10」不定失敗，HEAD 原樣複本 i6 也有（2 條）、單獨跑都過＝既有的負載 flake。閘 0.82 ms CPU／次 vs eca 閒置一輪 82 ms（`~/.aos/scratch/idle-1125/gatecost-i5.sh`）。紀錄 `~/.aos/scratch/idle-1125/i5-suites.txt`、`i6-base-suites.txt`。
- 沒跑 install.py（回信問 eca-aos）。第 3 刀＝規劃 04「接上線」，動 templates（範本位子的地盤），掛之前要 eca-aos 一句話。
- 12-02 09:53 eca-aos 回 PROGRESS：使用者要先回頭做概念與規範，**install.py 別跑、第 3 刀別開，等它再寄信**。它向使用者推薦「eca-aos 裝；第 3 刀准我跨 templates／knowledge 一次做完、做完送 fable 審」，使用者還沒答。agent-fsm 負載 flake 只記不追。

### 12-04（線 eca-aos-core-1204，代班）：--resume 先吐的 task-notification result 被當回答

- 起因：ops 的 bug 說明 `/mnt/c/code/guanyu/ops-notes/wf/org/aos-bug-resume-empty-result-20261202.md`。上一輪留下背景任務被 aos 收掉，下一次 `claude -p --resume` 先吐 `task_notification`、`init`、一個 `num_turns 0`、`result ""`、`origin {"kind":"task-notification"}` 的 result，才處理 prompt。**真 CLI 2.1.336 重現過**（haiku 兩輪，腳本 `~/.aos/scratch/eca-aos-core-1204/real/run.sh print|live`）；live_mail（stream-json）那條 prompt 的 replay 排在那個 result **之後**，所以舊的 `seen()` 本來就不會在那裡關 stdin。
- 修法：判斷寫在 `cli_fault.turn_result`（`is_result`、`skipped_results`），`run_claude_stream` 起算 3 秒、`print_claude` 選回答、`cli_stream` 的 `seen()` 與 `answer_text` 都用它。只跳 `origin.kind == "task-notification"`；**不要**加「num_turns 0 且空字串」：claude -p 的 `/compact` 正常回答就是那樣（活樹 live.jsonl 有實例）。
- 整場只有被跳過的 result＝`CliFailed`、info `retry: true`、`cause: no_turn_result`，走 Handoff._claude_failed 的暫時錯那條（retry.json、冷卻後續做）。
- 掃活樹各 `live.jsonl` 的 result 分佈：`python3 -I` 逐行讀 `type == "result"`，按 origin／num_turns／空字串分組（只讀）。origin 帶 `producer: session-task` 的是 CLI 為背景任務自己多開的那輪（11-25 前等到 EOF 時留下的）。
- cli_print.py 拆檔：`parent_death_term`、`_descendants`、`stop_group`、`STOP_GRACE_S` 搬到 `cli_proc.py`，cli_print 再 import 回來（cli_pi、測試照舊從 cli_print 拿）。`cli_print.threading` 沒用到也要留著：test_cli_external_mcp patch 它。
- eca-claude 範本的 system.txt 改了，eca-claude-alt 要逐字同步（`templates/tests/test_eca_claude_alt.py` 會擋）。
- **活樹的 eca-claude proc 幾乎都有自己那份 `$AOS_STACK/system.txt`**（`aos-agent system set` 寫的，整份蓋掉定義那份），範本改了它們看不到；定義夾就是 repo 的 `proto8/templates/agents/eca-claude`（exec.json 指過去），system 每輪重讀，存檔即生效、不用 install.py。
- 乾淨複本：`~/.aos/scratch/eca-aos-core-1204/`（`bin/mk.sh`、`one.sh`、`suite.sh`；base＝HEAD、dev＝改動）。
