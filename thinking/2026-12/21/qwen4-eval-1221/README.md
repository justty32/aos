qwen4-eval-1221：測公司區網 qwen4（llm-local）能做到哪、先調它當 fsm agent 的 system／tools／compact；做到一半他叫停（「那就先停下來，以同事的為主」），已測的寫在這，能力測與 sol 比較沒做。

# qwen4-eval-1221

他 12-21：「第一目標是測試他的能力到哪」，中途改優先「先去優化system, tools, auto compact那些東西」，11:55 叫停。opus 帶隊；測試題由 sol6 寫（[raw/prompts.json](raw/prompts.json)，我驗過 asserts 與埋的 bug，對），還沒拿去考。

## 結論（到叫停為止）

- **當 fsm agent 做檔案小工作可以用。** 多檔收集、改兩個檔、在 2400 行檔裡找一行，五種設定 16 次裡內容全對 15 次，工具呼叫格式幾乎都對，會一次平行叫好幾個工具。
- **最大的風險是 context。** 32K 很快滿：它愛整檔讀（自己要 `max_bytes` 200000）、愛反覆驗證；compact_at 沒設時預設 100000，等於不壓，超過 32768 就 HTTP 400、那輪停住。
- **任務不清楚時它不停、會一直探索**：只給 `goal set` 再說「Work on your goal now」，它看不到目標內容，就把整棵樹 list_dir、讀 AGENTS.md，38 次呼叫後爆 context。
- 速度：產生約 52 token/s，讀入約 1450 token/s；短問答 1～3 秒，2000 token 的輸出約 40 秒。

## 速度（直連伺服器量，raw/speed-*.json）

| 測項 | 讀入 token | 輸出 token（含思考） | 牆鐘 | 產生速度 |
|---|---|---|---|---|
| 一句算術 | 38 | 16 | 1.2 s | 52/s |
| 小謎題（預設） | 55 | 130 | 2.8 s | 52/s |
| 小謎題（`reasoning_effort: low`） | 68 | 44 | 1.0 s | 54/s |
| 700 字英文說明 | 34 | 1979（思考約 3.9K 字） | 38.6 s | 52/s |
| 讀 16.8 KB 程式寫三句摘要 | 4284（1452/s） | 557 | 14.4 s | 52/s |

- 思考量看題目：簡單題很短；agent 裡最重的一步輸出 3668 token、77 秒。沒遇到「思考吃光、content 空」的情形，但也還沒測輸出撞 ctx。
- 伺服器的 chat template 收 `reasoning_effort`（low／high／xhigh），`low` 實際有效；llm-local conf 的 `"flags": []` 讓 `--effort` 傳不進去。要不要開，由他決定。
- 只有一個 slot：別人（他自己跟 live qwen4 聊）在用時，我的呼叫排隊，幾秒的步驟變 30～70 秒。

## agent 設定比較（scratch 樹，經 live llm-local；raw/agent-runs.jsonl、raw/agent-calls.jsonl）

三題：todo（notes 裡三個 .txt 收 TODO 行、排序寫 todo.md，有縮排與 .md 陷阱）、edit（兩檔 8080→9090、18080 不能動、debug 改 true）、line（31 KB、2402 行的 big.py 裡找 `def find_me_please` 的行號）。

| 設定 | system | 工具 | 首次讀入 | todo | edit | line |
|---|---|---|---|---|---|---|
| A | 空（fsm-text 原樣） | 10 個 | 2231 | 對，16 s | 內容對、檔尾換行掉了、寫完又讀回 | 對兩次：170 s／11 次；74 s 但一口氣讀整檔 16.9K |
| B | 短（486 字） | 5 個 | 1421 | 對，12 s | 對，14 s | 對，32 s（也讀整檔） |
| C | 長（1808 字，同樣規矩） | 10 個 | 2668 | 對，沒照格式 | 對，但先回「No mail to answer」 | 對，129 s／15 次 |
| D | 短 | 5 個、描述縮短 | 929 | 對，14 s | **錯**：檔尾換行，鑽牛角尖 122 s、6.1K token，出一次壞的工具呼叫 | 對，143 s，自己要 20000 bytes |
| E | 短＋換行一條 | 5 個、read_file 上限 12000 | 1434 | 對，20 s | 對（換行那條有用），DONE 在最後一行 | 對，213 s（排隊） |
| E＋goal | 同 E | 同 E | — | — | — | **錯**：見上「任務不清楚時」，爆 32K |
| E＋compact_at 5000 | — | — | — | — | — | 伺服器 11:50 不回，被我中止 |

看得出的事：

- **短 system 比長的好**：格式規矩（第一行 `DONE:`）短的 9 次照做 7 次，長的 3 次 1 次；長的還會照 system 裡的寄信句子回「沒信可回」。每次呼叫還省約 1.2K token。
- **工具 5 個就夠**，10 個沒有幫助，多花約 800 token；縮短描述再省約 500，但沒看出更準，D 那次反而最亂。
- **read_file 一定要包一層限量**：光寫在描述裡沒用（它照樣要 20000、200000），要在工具裡夾住。
- **工具輸出會吃掉檔尾換行**（`proto9/lib/agent/agenttools.py` 136、197 行 `out.rstrip('\n')`），整檔重寫的模型看不到原檔有換行。這是 aos 的事，所有 fsm agent 都會碰到，不只 qwen4；我沒改，交窗口判斷。
- 壞的工具呼叫：D 鑽牛角尖時把 `</parameter><parameter=mode>` 這種 Qwen 自己的標記寫進了 content，一次。

## 建議設定（[src/fsm-qwen4/](src/fsm-qwen4/)，可直接 `kernel exec`）

- system：[src/fsm-qwen4/agent/system](src/fsm-qwen4/agent/system)，短規矩 8 行；比 E 多兩句「待在 cwd、不清楚就回 BLOCKED 別探索」（叫停後補的，**沒測**）。
- 工具：read_file（包一層：預設 8000、最多 12000 bytes）、list_dir、write_file、mail_show、mail_send。
- llm：`$AOS_HOME/bin/aos req …/llm-local llm call --model qwen4-35B-A3B`；`llm-timeout` 600（最重一步 77 秒，排隊時更久）。
- compact：只掛 compact_auto；**compact_at 16000**（要在 exec 後寫進 `X/agent/compact_at`，來源夾帶不進去）。算法：一步最多加約 4K 輸出＋工具結果（12000 bytes 程式約 5.5K token，平行讀兩三個更多），16000＋一步約 25K，再留摘要那次的回覆約 4K，還在 32768 內；1.5 倍保險線 24000。**實際壓縮與摘要品質沒測到**。
- 不掛 compact_idle：閒置壓縮會佔同事的 slot，換來的不多。
- 派工：goal 要用，就 `goal set` 之後把**同一段任務**再 `ask`／`say` 一次；目標內容要等第一次提醒才進對話。

套到 live qwen4（窗口做；他正在跟它聊，挑他不在用的時候）：

```
Q=~/aos/run/root/kernel/procs/repo-aos/kernel/procs/qwen4
F=~/repo/aos/thinking/2026-12/21/qwen4-eval-1221/src/fsm-qwen4/agent
aos req $Q agent system set < $F/system
for t in index_view json_get json_ls mail_ls now read_file; do aos req $Q agent tools rm $t; done
aos req $Q agent tools add --name read_file $F/tools/read_file
echo 16000 > $Q/agent/compact_at
aos req $Q agent hook done rm compact_idle
```
```

## 沒做的

- 能力測（寫作、程式、照規範、長 context 8K／16K／28K、看圖）與 sol 比較：題目已備好（raw/prompts.json），一題都沒考。
- compact 實測、摘要品質；輸出撞 ctx 時的樣子；goal 正確用法下是否幫忙、會不會多測。
- 進度 llm-local 加了一段 doing（同類），等他說可以再用時接著做。

## 檔

| 檔 | 是什麼 |
|---|---|
| [src/fsm-qwen4/](src/fsm-qwen4/) | 建議的 agent 來源夾 |
| [raw/prompts.json](raw/prompts.json) | sol6 寫的 10 題能力測（含評分要點），未用 |
| [raw/agent-runs.jsonl](raw/agent-runs.jsonl) | 每次 agent 測一列（A 的 edit、line 兩列數字混到前一次，以上表為準） |
| [raw/agent-calls.jsonl](raw/agent-calls.jsonl) | 每次模型呼叫一列：秒數、usage、叫了哪些工具、回話 |
| raw/speed-*.json | 直連量速度的原始回覆（含思考） |
| raw/system-short.md、system-long.md | B、C 用的兩份 system |
| raw/run.py、mkwork.sh、llmtap、direct.py、speed.py | 測試用的腳本（路徑寫死在 scratchpad，要重跑得改） |
