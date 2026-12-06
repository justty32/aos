四合一 agent 第 1 刀：三合一（agent＋proc＋kernel）——`quad-agent` 起來時多起一支 `aos-kernel` 在自己那格，同一個夾同時合 agent、proc、kernel 的介面；附介面 `kernel-13`、組合介面 `quad-running` 與夾具、實跑結果（線 quad-1-1206）。

# quad-1206：四合一 agent，第 1 刀（agent＋proc＋kernel）

← [proto9](../../README.md)｜施工書：[四合一agent-1206](../../../proto8/thinking/2026-12/06/四合一agent-1206.md)（第六節第 1 刀）｜介面怎麼判：[spec/iface.md](../../spec/iface.md)

**結論：跑起來的 `quad` 那一格（`P＝K0/procs/quad`）同時合 7 份介面——`agent-running`、`agent-release`、`proc-release`、`kernel-release`、`kernel-ns`、新寫的 `kernel-13` 與組合介面 `quad-running`，全部回 0。** 在 P 裡起 `sleep` 與另一隻 agent（alice）都起得來、合各自的介面、問得到答案；`P/.aos/kernel/exec CMD` 把 CMD 的退出碼原樣傳回。兩種收法都乾淨：外面 `K0/procs_ctl kill quad`、裡面 `P/ctl stop`，agent、它的 kernel、kernel 起的東西全部不見，cgroup 也沒留。`py/aos-kernel` 改了兩行，`py/tests` 六套全部照舊（run.sh 109 項、iface-check 217、iface-ls 30、iface-test 40、schema-check 33、tool 88，輸出跟改之前一字不差）。夾具兩份 22 案全過。模型是假的（`fake-llm`），不連網。

一鍵重現：`./run.sh > out.txt 2>&1`（約 9 秒；暫存在 `~/.aos/scratch/quad-1206/run-*`，新的空夾，不刪；開頭 unset 所有 `AOS_*`；起的行程跑完全收）。連跑兩次 `out.txt` 一字不差。

依據：使用者 12-06 晚（逐字）「對了，可以試試看，關於一個同時實作了agent,proc,tool,kernel等介面的agent，包括原始碼和執行時都實作了這四種。然後以此做搭配組合，agent當kernel管理agent，agent呼叫作為tool的agent定義與執行中的agent提供的特定功能」，稍後「可以嘗試更多組合」；另「.aosm不要濫用」「善用json和json schema」。這刀只做施工書第 1 刀；第 2～5 刀（管理工具、定義當 tool、`funcs/`、邊緣）等使用者答施工書第七節三題。

## 夾裡有什麼

```
quad-1206/
├── quad-agent           py/agent 抄過來（HEAD 9700431cb）加 kernel 那面：起來時另起 aos-kernel P 當子行程、擺 P/.aos/kernel/exec；收攤先收 kernel
├── defs/quad/           原始碼夾 S：.aos/.exec -> ../../../quad-agent、.aos/decl（JSON）、llm -> py/fake-llm、prompts/0000-system、tools/（echo、upper 連到 py/alice/tools，各帶 NAME.json）
├── iface/
│   ├── kernel-13/       介面（資料夾寫法，只有一個葉子 .aos/kernel/exec＝檢查程式）：target 要有能執行的 .aos/kernel/exec（spec 第 13、14 條）
│   ├── kernel-13-cases  kernel-13 的 iface-test 夾具（腳本；4 好例、8 壞例）
│   ├── quad-running/    組合介面（只有入口 .aos/.iface）：逐份叫 iface-check，5 份全合才合
│   └── quad-running-cases  quad-running 的夾具（腳本；2 好例、8 壞例）
├── run.sh、out.txt      一鍵驗收與上一次的結果
└── README.md
```

## 跑起來那一格長怎樣

```
P＝K0/procs/quad
├── .aos/proc -> /proc/<PID>   proc   （外面的 K0 擺的；P 的 kernel 不擺、收攤也不刪）
├── .aos/.exec -> ../ask       agent  （執行整夾＝ask）
├── .aos/decl                  agent
├── .aos/kernel/exec           kernel （第 13、14 條）：兩行 sh，exec <P 的絕對路徑>/exec "$@"
├── state、ctl                 proc 與 agent 共用
├── say、ask、prompts、llm、tools   agent
├── exec、procs/、procs_ctl、ns     kernel（P 的 aos-kernel 擺的）
└── .agent.sock、.sock         實作，不是介面（agent 的、kernel 的，不撞名）
```

`P/exec sleep 60` → `P/procs/sleep`（合 `proc-demo`）；`P/exec py/alice` → `P/procs/alice`（合 `agent-running`，問得到）。kernel 是 agent 的子行程、跟 agent 住同一個 cgroup，P 裡起的東西各有一個 cgroup 開在它底下，所以 K0 殺 quad 時整串一起收。

## 實測（`out.txt` 各節）

| 節 | 做什麼 | 結果 |
|---|---|---|
| 0 | K0 起 quad 與一隻普通的 alice；列 P 的樹 | 上面那棵；kernel 的父行程就是 agent |
| 1 | 7 份介面量 P；對照組 | 全 0。對照：普通 alice 不合 `quad-running`（缺 kernel 那三份，逐行印原因）；普通 kernel K0 合 `kernel-release`、不合 `kernel-13`；原始碼夾 `defs/quad` 合 `agent-src-demo`、不合 `kernel-13`（原始碼夾的 kernel 面等第七節第 1 題） |
| 2 | agent 那面照舊 | `ask 'use echo {"text": "hi"}'` 得 `tools said: hi`；`ctl` 不給字退 2、列出 `stop` |
| 3 | kernel 那面 | `P/exec sleep`、`P/exec alice` 都起來、各合介面；`.aos/kernel/exec true`＝0、`sh -c 'exit 3'`＝3、`--obey=frob`＝125；`procs_ctl kill sleep`＝0、格當場不見；`ns` 空檔；直接拿 `aos-kernel P` 去搶這格（它不是 P 的上一層）照舊拒絕 |
| 4 | 外面殺：`K0/procs_ctl kill quad` | 0；格不見；agent、kernel、裡面的 sleep 與 alice 4 支全不在 |
| 5 | 裡面停：`P/ctl stop` | 0（回來時已經結束）；格不見；4 支全不在；log 順序 kernel up → stopped |
| 6 | `aos-kernel` 那兩行單獨試 | 一支 bash 在自己的夾擺好 `.aos/proc`、起 `aos-kernel` 當子行程：起得來（擺了 exec、procs/、procs_ctl、ns）；SIGTERM 後退 143，`.aos/proc` 還在、還指著那支 bash |
| 7 | 夾具 | `kernel-13` 12/12、`quad-running` 10/10 |
| 8 | 收 K0 | 第 4、5 節記下的 8 支全不在；K0 底下 `aos-<PID>-*` cgroup 0 個；K0 那夾不見 |

`py/tests` 全套：在 `git archive` 抄出的乾淨複本上先跑一次（改之前），換上新的 `aos-kernel` 再跑一次，六套結果都是 0 個不合、輸出逐字相同（施工書寫「原 98 項」是舊數字，現在 run.sh 是 109 項）。

## `py/aos-kernel` 改的兩行（施工書第二節衝突 7）

1. 夾裡已有活行程時，**那個活行程是我的上一層（`getppid`）就照起**（原本只認「就是我自己」）。四合一的 agent 先被 K0 起在格裡、`.aos/proc` 指著 agent，再由 agent 起 kernel，所以要這一條。
2. 收攤時 **`.aos/proc` 不是我擺的就不刪**（原本一律刪）。順帶影響舊情形「外面的 kernel 直接起 aos-kernel」：那時 `.aos/proc` 也不是它擺的，現在也不刪——反正外面的 kernel 收格時整夾拿掉，測試照過。

檔頭說明那句跟著改了。

## 【擬】（這刀自己定的，使用者看到可以撤）

- **kernel 那面是子行程，不寫進 agent 的迴圈**（施工書原話照做）：agent 叫工具時整隻停住，工具裡若用 `P/exec` 起東西，kernel 在同一條執行緒就會自己等自己。
- **kernel 5 秒內沒起來，agent 記一行、退 1**；`say` 等 kernel 好了才擺（`say` 在＝整隻好了，連 kernel 那面）。
- **收攤順序**：`ctl stop` 或 SIGTERM → 先 SIGTERM 自己的 kernel、等 5 秒（不走就 SIGKILL）→ 再結束。所以 `ctl stop` 回來時，P 裡起的東西都已經收了。
- **`P/.aos/kernel/exec` 是兩行 sh、P 的絕對路徑寫在裡面**（不靠 `$0` 推），別人從別處連過來叫也找得到 P（施工書衝突 5 同一個想法）。
- **`kernel-13` 只看「`.aos/kernel/exec` 是能執行的普通檔」，不執行它**：執行＝真的起東西。所以「給 CMD 真的會起來」只在 `run.sh` 第 3 節實測，介面量不到。
- **`quad-running` 是只有入口的組合介面**，量 5 份：`agent-running`、`proc-release`、`kernel-release`、`kernel-ns`、`kernel-13`（`agent-release` 跟 `agent-running` 重疊，沒放進組合，run.sh 另外量）。它找 `iface-check` 走 `$AOS_HOME/tool/`（使用者 12-06 定的標準實作位置），沒有 `$AOS_HOME` 回 2。
- `.aosm` 只在兩個介面夾頂層各一份（介紹），其他地方沒有（「.aosm不要濫用」）；`defs/quad/.aos/decl` 是 JSON。
- `defs/quad/tools` 這刀沿用 `py/agent` 的做法（P/tools 連回原始碼夾）；改成真的資料夾是第 2 刀（衝突 6）。
- 夾具做成腳本（像 `iface/tools-cases`）：`quad-running` 的好例要空資料夾與 x 以外的權限，git 存不了。

## 已知、這刀不做

- **`kernel-13` 量原始碼夾不合**：`defs/quad` 沒有 `.aos/kernel/exec`。原始碼夾的 kernel 面要長怎樣是施工書第七節第 1 題，等使用者裁。
- **P 的 kernel 子行程自己死掉**，agent 現在不知道（照樣回答，`P/exec` 回 125「no kernel answering」）：施工書排在第 5 刀。
- 被管的拿到 agent 的整份環境、被管的往上兩層就摸得到 `P/exec`：施工書第四節，第 5 刀才印出來。
- 量跑起來的夾會執行它的 `ctl`、`prompts`（`agent-running` 要的），`quad-running` 也一樣；別拿它量不認識的東西。

## 現成的輪子（施工書第五節，12-06 上網查一次）

都只借概念、不抄程式，授權不影響：A2A（agent card 的想法；a2aproject/A2A 是 Apache-2.0）、MCP（tool 描述的形狀，已經在用；規格原本 MIT、正在轉 Apache-2.0，文件 CC BY 4.0）；OpenAI Agents SDK（「agent 當 tool」）與 Erlang/OTP supervisor 這次的搜尋沒查到授權頁，憑記憶分別是 MIT 與 Apache-2.0，只借名字與想法，不相依。
