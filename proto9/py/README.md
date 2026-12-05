proto9 的乾淨實作（Python）：照 `experiments/iface-modules-1205/` 的 9 塊介面重寫，現在做到 demo。

# proto9/py：照介面重寫的實作（demo 階段）

**結論：demo 4 塊都合。** 一個 kernel（起、看名冊、kill）、一支 agent 程式、一個 agent 原始碼夾範例 `alice/`。`tests/run.sh` 31 項照預期（`tests/out.txt`）：kernel 合 kernel-demo、名冊上的 `sleep` 合 proc-demo、`alice/` 合 agent-src-demo、kernel 裡跑起來的 alice 合 agent-demo；kill 後那格當場不見；跑完沒有殘留行程、cgroup、暫存夾。模型是假的（`fake-llm`），不連網。

- 依據：使用者 12-05 第 30 段（逐字）「有了介面，實作也可以開始了吧」；第 31 段選 b＝新開一份乾淨的實作，照 9 塊介面重寫，用 python，demo → 測試版 → 正式版，舊實驗能用的程式碼直接拿，每過一階段用 aos-fits 量。原話在 `../../proto8/thinking/2026-12/05/介面表示規範-1205.md`。
- 驗收標準：`../experiments/iface-modules-1205/`（介面在 `iface/`，量的程式是那裡的 `fits`）。

## 現在到哪

| 階段 | 介面 | 狀態 |
|---|---|---|
| demo | proc-demo、kernel-demo、agent-src-demo、agent-demo | **做完，4 塊都合** |
| 測試版 | proc-test、agent-test | 沒做（量過，不合在哪見「下一步」） |
| 正式版 | proc-release、kernel-release、agent-release | 沒做（同上） |

## 怎麼起

```sh
cd proto9/py
K=$(mktemp -d)/K
./aos-kernel $K &                    # 起 kernel：K 裡擺 exec、procs/、procs_ctl、.aos/proc
$K/exec sleep 60 &                   # 起一支普通程式；K/procs/sleep 出現（合 proc-demo）
$K/exec $PWD/alice 2>/dev/null &     # call 原始碼夾＝在 K 裡起一隻 agent；K/procs/alice 出現
cat $K/procs/alice/state             # aos_name: alice / aos_pid / stage / queue
$K/procs/alice/say hello             # 收下就回（印編號）
$K/procs/alice/ask "use echo abc"    # 等回答：answer to: use echo abc ; tools said: abc
$K/procs/alice/prompts               # 印到目前為止的對話
$K/procs_ctl kill alice              # 0，回的時候那格已經不見
kill %1                              # 停 kernel：收掉它起的、刪掉自己擺的
```

一鍵驗收：`tests/run.sh > tests/out.txt 2>&1`（約 3 秒；暫存放 `~/.aos/scratch/impl-demo-1205/run-*`，跑完刪掉；開頭 unset 所有 `AOS_*`）。

## 夾裡有什麼

```
py/
├── aos-kernel     kernel：exec、procs/、procs_ctl（kill、add）；每隻放進自己的 cgroup，kill 連它起的一起收
├── aos-kclient    K/exec 與 K/procs_ctl 背後的程式（kernel 抄兩份唯讀的擺進 K）
├── aos-call       call 的分派：普通執行檔直接跑；資料夾跑它的 .aos/.meta/call
├── agent          agent 程式（原始碼夾的 .aos/.meta/call 連到這）：11-06 的 agent(llm, prompts, tools) 迴圈
├── agent-client   跑起來那隻的 say、ask、prompts（同一支，看叫的名字）
├── fake-llm       假模型：「use 工具 參數」就叫工具，「LLMFAIL」就失敗，其餘回 answer to: …
├── alice/         原始碼夾範例：.aos/.meta/call -> ../../../agent、llm -> ../fake-llm、prompts/、tools/（echo、upper、slow）、.aos/decl
└── tests/         run.sh（一鍵驗收）、out.txt（上一次的結果）
```

跑起來那隻的夾 `P`＝kernel 開的格 `K/procs/<名>`：`.aos/proc`（kernel 擺的）、`llm`、`tools`、`.aos/decl`（連回原始碼夾）、`prompts`、`say`、`ask`、`.aos/.meta/call -> ../../ask`、`state`、`.agent.sock`（say／ask 找它用的，實作不是介面）。`say` 最後擺：在＝準備好了。

## 從舊實驗搬了什麼

- **kernel-first-1204**：`aos-kernel`、`aos-kclient`、`aos-call` 三支原樣抄過來（沒改）。cgroup 圈法、pidfd、`procs_ctl` 的退出碼（0／1／2／125）都照舊，細節看那邊的 README。
- **agent-first-1204**：`lib/agent.py`、`inbox.py`、`msgs.py`、`place.py` 併成一支 `agent`；`client.py` → `agent-client`；`fake_llm.py` → `fake-llm`；`alice/` 的 tools 與 prompts。
  - 精簡掉的：三道題的開關（`--q1`～`--q3`）只留各題的 a；`aos-here`（依 cwd 找）、`--use-link`；prompts 存檔那種（q2=b）；fake-llm 的 `what tools`、`how many`；不經 kernel、自己擺夾那條路（見「拿不準」第 1 條）。
- 沒有 import 實驗夾；`tests/run.sh` 只借 `../experiments/iface-modules-1205/fits` 來量。

## 下一步：測試版、正式版差什麼

`tests/run.sh` 第 4 節量過，7 項都不合，照預期：

| 量的 | 介面 | 缺 |
|---|---|---|
| `K/procs/sleep` | proc-test、proc-release | `ctl`、`state` |
| `K/procs/alice` | proc-test、agent-test、proc-release、agent-release | 只缺 `ctl` |
| `K` | kernel-release | `ns` |

要做的：

1. **測試版**：agent 加 `ctl`（可執行；`ctl <字>`，認哪些字由它自己定）。這樣 alice 就合 proc-test、agent-test（`state` 與 `.aos/decl` 已經有）。
2. **正式版**：
   - kernel 擺一個能讀的 `K/ns`（這版沒換世界，空檔就行）→ 合 kernel-release。
   - agent 的 `ctl` 不認得的字退 2、stderr 印一行；`state` 已經有 `aos_name`、`aos_pid`；`.aos/decl` 已經是一份能讀的 JSON 檔。所以補完 `ctl` 就合 proc-release、agent-release（內容 aos-fits 量不到，要另外看）。
3. **`sleep` 這種普通程式怎麼辦**：它不會自己擺 `ctl`、`state`，永遠只合 proc-demo。介面 README 第 2 節說 kernel-release 的名冊每格只要 proc-demo，所以不影響 kernel 合正式版；要它合 proc-test，得 kernel 替它擺，還沒定（見「拿不準」第 6 條）。

## 拿不準（照最單純的做，介面與規範沒改）

1. **不經 kernel 直接 call 原始碼夾，這版拒絕**（退 1，說要用 `K/exec`）。agent-src-demo 的說明是「call 這個夾就起一隻」，但沒說沒有 kernel 時跑起來的夾放哪；agent-first 的做法是放 `$XDG_RUNTIME_DIR/aos/proc/<PID>`，這次沒搬。
2. **規範 `spec/iface.md` §8 第 2 條說「`.aos/proc` 現在不管，proc 直接用 `X/ctl`、`X/state`」，但 proc-demo 只要 `.aos/proc`**（12-05 第 29 段定 a）。照介面做：kernel 擺 `.aos/proc`。
3. **agent-first 的三道題（插話、prompts 怎麼露、call 活著的夾）照 a 做**，開關拿掉了。三題當時是「預設推薦 a、不替使用者定」，這裡等於先定了 a；要換再改。
4. **`procs_ctl add` 留著但沒量**：kernel-demo 的說明寫了 `add`，程式照搬，`run.sh` 只測 kill。
5. **alice 原始碼夾也擺了 `.aos/decl`**（一個 JSON 物件），demo 不要求；擺了是為了測試版、正式版直接合。
6. 名冊上的普通程式要不要由 kernel 替它擺 `ctl`、`state`，介面沒說（介面 README 題 1 的代價那句）；這版不擺。
7. aos-fits 的 `x`、`r` 只看擁有者那一位，「叫的人能不能執行」量不到（介面 README 第 5 節第 2 條）；這版都是同一個帳號，沒差。
8. 找不到能寫的 cgroup 時，`procs_ctl kill` 一律回 1（kernel-first 的【擬】照搬）。家機有，所以 `run.sh` 沒遇到。
