← [入口](../07-預設流程與agent-fsm.md)｜涵蓋：sol 走 agent-fsm｜上一份 [01-正統規劃流程](01-正統規劃流程.md)｜下一份 [03-commit](03-commit.md)

## sol 走 agent-fsm

使用者 11-13 晚：「codex這塊幫我改一下，改成走aos體系，也不用eca，就直接loop fsm」。11-14：「不要terra，盡量用sol，把sol作爲sonnet來用」「不要走codex」。

- **是什麼**：在 aos 體系裡開一隻 agent-fsm 身的 agent（aos 自己的四格迴圈 idle、think、wait、act），腦是寄信給 llm kernel。不叫 codex CLI，也不用 eca 身。
- **腦**：家機本地的 LiteLLM proxy `http://127.0.0.1:4000`（OpenAI 相容）。配給包 `kits/gather/` 的 `llm.json` 決定走哪包，`AOS_LLM_KERNEL` 決定寄給哪個 llm kernel：
  - `llm.json` 內容是 `{"model": "sol", "reasoning_effort": "high"}`。`model` 填的是 **endpoint pack 名**，pack 由 llm kernel 擁有（知識庫 `aos/brain.md`）。
  - `AOS_LLM_KERNEL` 由掛的人那邊（上層 daemon 那一列）傳下來，包裡沒有 `.env`（[kits/card](../../kits/card.md) 第 1 步）；上層沒傳的，掛的人在 `subagent add` 的 `envs` 帶，或自己在定義夾放 `.env`（見[換機說明書](../../../dev-env/03-換機.md)）。
- **蒐集和施工不用 terra**，只用 sol；terra 只用在使用者點名的地方（例如全景頁的小幫手）。
- **怎麼掛、怎麼驗收**：步驟在 [kits/card](../../kits/card.md)，包的內容與已知限制在 [kits](../../kits/README.md)，帶 sol 的心得在 [sol-crew](../../../../public/sol-crew.md)。蒐集員、審稿員用「看」包，不抄別線的 system.txt（使用者 11-14「都按照推薦」，[onboard-1114](../../../../../thinking/2026-11/14/onboard-1114.md)）。
- **自己掛 kernel 或 agent 不用先問**（使用者 11-14「然後有需要的，可以自己掛kernel或agent。」）：掛在暫存樹（`~/.aos/scratch/<線名-日期>/`，使用者 11-15 裁「4.a」）的 aos 裡，自己記 pid、收尾收乾淨，活樹照舊不動。
- **隊長的 shell 是 zsh，範例指令要分詞的一律包 `bash -c`**：zsh 的 `$VAR` 不分詞，`for p in "a b"; do set -- $p; …` 切不開、`for f in $(cat list)` 只跑一圈。一次對多隻 agent 下指令、逐行讀清單這類寫法，寫成 `bash -c 'for n in a b c; do …; done'`（清單直接寫在 `in` 後面），或 `bash -c 'mapfile -t F < list; for f in "${F[@]}"; do …; done'`；清 `AOS_*` 的腳本同理要是 bash（[06 硬規則第 2 條](../06-公司WSL活樹與任務書硬規則.md)）。另見 [pitfalls「隊長的 shell」的「zsh 不分詞」](../../../../public/pitfalls.md#隊長的-shellbash-工具)。
- **蒐集員的交件要先想好怎麼落地**：只掛 look、gadgets、json、index 的蒐集員只有 JSON 寫入，寫不出 Markdown。任務書擇一寫明：① 「全文放在最後一則回答裡」，隊長用 `subagent listen`（`last: 1`）或 `aos-agent history -t <名字> ls -j` 取出存檔；② 先替它掛寫檔的包：定義的 `tools.json` 的 `$override` 加 `lib/packs/ws-write.json`（工具 `ws_write`：只能寫進自己的工作區，一次上限 256 KiB，不刪檔），任務書寫明交件檔名。
- **沒掛 shell 包的 sol 沒有 shell**（看包和多數施工定義都是；掛了 shell 包的 sol 有，但有 guard 會擋，見 [sol-crew](../../../../public/sol-crew.md)）：查版本、查環境、跑指令收結果這類事，派工的人自己跑好，把輸出貼進任務書或寫成檔叫它讀，不要讓 sol 靠讀檔去猜。
- **命名**（使用者 11-14「掛fsm sol/astra等agent的時候，那個命名要小心別重合到」）：daemon 表上的名字整台共用，各 eca 掛的 agent 一律叫 `<eca名>-<角色>-<編號>`（例 `ok-kf-sol-1`）。
- **rlimit**（使用者 11-14「eca...建議不要setrlimit，你就跟他們說請他們自行收斂，但是fsm都可。」）：eca 不設，自己收斂用量；agent-fsm 在 `subagent add` 時帶 `limits`。
  - 資源的鍵：`mem_mb`、`cpu_s`、`procs`、`file_mb`、`files`，另有整隻 agent 的總量 `mem_total_mb`、`procs_total`（要 daemon 開 cgroup）與 `user`。開檔數的鍵叫 `files`，不是 `nofile`。
  - sol 預設帶 `{"mem_mb":1024,"files":256}`。
  - `procs` 算的是整個帳號的程序數，別設小（看包的隊員乾脆不設）。
  - `cpu_s` 只按單一程序計時，管不到整隻 agent 的總 CPU。
  - 實測數字與表在 [sol-crew「rlimit 實測與腦額度」](../../../../public/sol-crew.md#rlimit-實測與腦額度)。
- **腦額度每隻 sol 一份**：用光會被拒 `BudgetMissing`：額度窗是 hour／day 時 agent-fsm 不會停，等到窗重置再重試；窗是 `all` 時不重試，停下。兩種都由 `brain_notify` hook 寄一封 BLOCKED 給掛它的人（額度窗見知識庫 `aos/brain.md` 的 `priority`；實測見 [sol-crew](../../../../public/sol-crew.md)）。「看」包目前還沒掛這個 hook（kits「已知限制」），用看包的隊員額度用光時不會來信，隊長要自己看。

還沒確認：公司 WSL 有沒有同樣的 proxy。
