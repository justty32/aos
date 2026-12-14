蒐集（只列事實）：員工的 cwd 現在怎麼設、worktree／副本／只給需要的東西各做得到什麼、交件怎麼回 main、namespace 與換 cwd 的代價（線 alt-dept-1212，12-12，alt/main 蒐集員）。

# 員工 cwd 與給法——事實蒐集（2026-12-12）

來源標法：「443」＝[原話第 443 段](../../../../proto9/spec/aos-原話/第423段起.md)等；「實測」＝這次在家機唯讀查的；「〔推論〕」＝我的讀法、沒查證。全程唯讀，沒跑 aos 指令、沒碰 `~/aos9` 的內容（只 `readlink`、`find`、`cat` 小檔）。量測時 `~/repo/aos` 在 `9b004bab6`。

## 1. 現況

### 1.1 ~/aos9 佈局（實測）

- `~/aos9/home` → `home-20261212b`（`readlink`）；同層還有 `mnt/`、`persist/`、`run/`。
- `run/` 底下：kernel 三個 `main`、`alt`、`user`；範本夾 `src`、`src-alt`、`src-user`。
  - `run/main/kernel/procs/`：`eca-claude`（保險）、`repo-aos`（kernel，底下再有 `kernel/procs/main`＝成員 main/main）。
  - `run/alt/kernel/procs/`：`eca-claude`、`repo-aos`（同上，成員 alt/main）。
  - `run/user/kernel/procs/`：只有 `main`（董事長信箱，agent，無模型）。
- 一隻 agent 的根（例 `run/alt/kernel/procs/repo-aos/kernel/procs/main`）第一層：`agent/`、`eca/`、`ext/`、`log/`、`state`、`meta.json`、`.aosm`、`.sock`。
  - 第二層：`agent/` 有 `mail`、`media`、`timer`、`save.json`、`status` 等；`eca/` 有 `a2a`、`mcp.json`、`session.json`、`.exec`；`ext/` 只有 `.sock`。根裡沒有放工作檔案的夾（實測）。
- `persist/`：兩夾 `persist/{main,alt}/repo-aos/`，各只有一個 `ledger.json`（成本帳；欄名英文，`source` 寫 `wf/company/hats/finance.md`）。誰建的：董事長第 440 段③「放~/aos9/persist底下，main和alt各佔一塊地方，比如~/aos9/persist/main/repo-aos/」；`wf/company/README.md` 第 0 節「資產庫（12-12 建）」；`ledger.json` 檔案時間 12-12 12:08、屬主 lorkhan；`wf/company/hats/finance.md:72` 寫「12-12 建好兩份帳」（財務帽，main/main 與 alt/main 各補一行）。`proto9/install/README.md` 沒提 `persist`（grep 無）。`persist` 在規矩卡硬規則 1 屬於「活樹不碰」（任務書點名的帳檔除外）。
- `mnt/`：p9ft 的掛載點。`mnt/agents` 是 FUSE 掛載（`mount` 顯示 `p9ft on …/aos9/mnt/agents type fuse.p9ft (ro…)`，另有一個在 `~/.aos/scratch/p9ft/mnt`），`mnt/agents/tree/` 底下是 `main`、`alt`、`user`、`@real`；`mnt/root/kernel/procs/` 放兩個連結 `main`、`alt` 當共同的根（`wf/company/README.md` 第 0 節；原話第 435 段 main/main 的做法）；`agents.pid/.log/.ctl` 是它的 pid、log、控制 socket。`agents.log` 一行：11:12:29 掛上，`views: tree`，root `mnt/root`，cache 1 s。

### 1.2 agent 的 cwd 現在怎麼設

- cwd 記在 kernel 的登記表：`run/{main,alt}/kernel/procs/repo-aos/kernel/registry.json` 的成員條目 `cwd` 都是 `/home/lorkhan/repo/aos`；kernel `main`、`alt` 底下的保險 `eca-claude` 也是 `/home/lorkhan/repo/aos`；`run/user/kernel/registry.json` 的是 `/home/lorkhan`（實測）。
- 設法：`kernel exec --cwd <絕對路徑> <範本夾>`（`proto9/install/agent.md:30`；`install/guide` 說「`--cwd` 給它工作夾；不給就是它自己的本體夾」，原始碼夾與 `--cwd` 都只收絕對路徑）。
- `aos9-up`（`proto9/install/aos9-up:8–14,24–25,76`）：kernel 第一次起（沒跑過任何 proc）時 `kernel exec --cwd $AOS9_CWD $AOS_HOME/src/eca-claude`；`AOS9_CWD` 沒設＝`$HOME`（12-14 起改成沒設＝執行 `aos9-up` 時的夾，9016877）；之後不再讀。`aos9-switch` 的重起腳本把 `AOS9_CWD` 寫進腳本（`aos9-switch:25,49,201`；預設是 repo）。
- 現有成員是 main/main 12-12 手動 `kernel exec` 掛上的（原話第 433、434、436 段），範本在 `run/src/main`、`run/src-alt/main`（抄自 `home/src/eca-claude`；`wf/company/README.md` 第 0 節）。
- 範本 `src/eca-claude`（`proto9/install/install:125–148` 的 `mkeca`）：`agent/llm` 第一個字經 `lib/.../eca-llm claude --dangerously-skip-permissions`；十支 base 工具；new_mail hook；`agent/system.md`；有筆記路徑時另有 `notes_path`。工具：`write_file` 只寫 cwd 底下，`read_file`／`list_dir` 不限地方，`json_get` 等相對路徑從 cwd 算（`install/eca-claude-system.md:2`、`install/test.sh:220`）。
- 「Your notes: …」那句：`install/install:143` 把 `eca-claude-system.md` 加上 `Your notes: $2 (from the folder you work in, unless absolute); read them first, keep them current.`，`$2` 是安裝時的筆記路徑參數（同時寫進 `notes_path`，`wf/tools/compact_reload.sh` 壓縮後讀它，見 install 檔頭註解）；範本夾旁的 `<範本>.from` 第二行 `notes <路徑>`，`aos9-switch templates` 重抄時照它改 `notes_path` 與那一行（`aos9-switch:12,135`；`install/README.md` 「範本怎麼記」）。路徑是相對的（`wf/ws/main/notes.md`），相對於 agent 的 cwd。
- 現行定案：兩個窗口 cwd 就是 `~/repo/aos`（原話第 437 段「你和alt/main，工作目錄都在~/repo/aos，小心並行存取」；`wf/company/README.md` 第 0 節「公司 cwd 現在就是 `~/repo/aos`…repo 副本不開」）。

## 2. 已有的調查與定案

### 2.1 `wf/ws/eca-aos/公司repo副本-調查-1212.md`（alt 的 eca-claude 寫，12-12，`0170cfd1d` 時量）

- 結論：做得到、很便宜；貴的是同步；worktree 與「只有一個 main」直接衝突。沒實測 worktree、副本內交件、兩份真衝突。
- 五種做法與數字（該文實測）：A 完整 clone 174 MB、0.26 秒（物件硬連結，長期趨近各自一份）；B `--no-hardlinks` 174 MB、0.18 秒；C `clone --shared`／`--reference` 72 MB（自己的 `.git` 900 KB）、0.15 秒，來源清掉物件會讓借用的壞，`--dissociate` 可斷開；D worktree 約 70 MB（推測，沒實測），共用分支與 hooks，同分支不能兩處簽出；E 本機 bare 當中繼（約 100 MB，各副本是 A 或 C），bare 沒工作樹所以不會被 `receive.denyCurrentBranch` 拒。新副本不帶 `wf/temp/`（760 MB）與建置產物。
- 同步：經 origin 或本機中繼都是 fetch → rebase／merge → push 三步；公司那台只能經 origin；每次同步都 push 超出常設授權（常設只有每晚 23:00／公司 17:00）。分成副本後 claim 互看不到、撞檔到同步才發生；`commit-request` 在完整 clone 內照跑（自己位置往上算 repo 根）、clone 不帶 pre-commit hook；在 worktree 內推測會失效（`commit_queue_base.py:67` 把 `.git` 當資料夾）。寫死 `~/repo/aos` 的字 618 行 215 檔，活的規矩與筆記約 126 行。
- 它列的待裁四題：①副本哪一種（A～E）；②家機兩間走 origin 還是本機中繼（走 origin 則 push 算不算授權）；③`dev-env.md`「這一棵工作樹」與寫死路徑要不要改；④撞檔誰解、rebase 還是 merge。

### 2.2 `wf/company/README.md`

- 第 0 節現況：兩間公司 cwd 都是 `~/repo/aos`，「repo 副本不開」；第 8 節 Q1（公司 cwd 放 `run/<公司>/` 底下另開一夾）隨 `co-*` 拿掉而作廢。
- 第 5 節「輪流改 repo」：盡量輪流、不同時改（429）；交棒四點（輪到誰由老闆說；開工前讀交棒單、拿最新 `main`、確認沒人沒放掉的 claim；收工經 commit-request 交完、放 claim、寫交棒單；交棒單內容）；一張「副本選法對交棒步驟的影響」表（不開副本／各一份經本機中繼／各一份經 origin／worktree 各多做什麼，worktree 一欄標「要先改『不開 worktree』那條定案」）；公司那台只能經 origin，家機與公司之間一天最多交棒一次〔文中標為推論〕；撞檔五步（自己解→不行問人，430）。
- 董事長怎麼答：第 432 段「成員和保險確實要放不同kernel。repo副本這塊就隨意。」（頂層讀成：先不開副本，兩間共用 `~/repo/aos`、輪流改）；第 429 段「我會盡量讓大家輪流改repo，不然同時改，公司間的交流也要成本。」；第 428 段原本想要「每間公司都有自己的repo副本，乃至於公司內部部門也有」；第 437 段兩窗口共用 `~/repo/aos`、「小心並行存取」。第 443 段（這次的來源）改說員工 cwd 不該是 `~/repo/aos`，給「worktree或副本，或是只提供他們需要的東西，然後cwd設定在persist或員工自身，用namespace起」，標為想法、要調查、非定案。

## 3. 三種給法在這個 repo 做得到什麼

### 3a. git worktree

- 規矩原話與出處：`wf/workflows/common/user.md:10`「分支慣例」——「本地與遠端都只有一個 `main` 分支」（使用者 2026-11-03 晚：「我希望不管是遠端或本地，都只有一個main分支。寫進記憶吧」），「直接 commit `main`，不開分支、不開 worktree 分支、不 push 別的分支」；`wf/workflows/dev-env.md:53,57`（節名「只有一個 `main`、不開 worktree 分支」；「所有線直接在 `~/repo/aos` 這一棵工作樹的 `main` 上做…不開 worktree 分支（派子 agent 時不用 `isolation: worktree`／EnterWorktree）」）、`:59`（多條線靠 `commit-request claim`、不靠 worktree）、`:60`（不准自己刪 worktree 或分支，看到殘留的回報）；規矩卡「只有一個 `main`」一條；`wf/workflows/dispatch/README.md:65`（收線時 `git worktree list` 必須為空）。（行號是今天重查的，與調查檔 §4 引的 `dev-env.md:33–40` 不同。）
- 現況：`git worktree list` 只有 `/home/lorkhan/repo/aos 9b004bab6 [main]` 一行（實測）。
- git 的事實：同一個分支不能在兩棵工作樹同時簽出（除非 `--force`）；`git worktree add --detach <路徑> [<commit>]` 可建游離 HEAD、不開新分支；游離 HEAD 上的 commit 沒有分支指著（Codex 的 worktree 預設游離 HEAD，調查 §2）；worktree 共用同一個 `.git`（物件、設定、hooks、分支）。這幾句是 git 手冊的行為，這次沒執行。
- `commit-request` 在 worktree：`head()` 要求 `symbolic-ref HEAD == refs/heads/main`（`wf/tools/commit_queue_core.py:31–33`），游離 HEAD 或別的分支會被拒（`FAILED RepoState`）。
- 大小（實測）：`.git` 108 MB（pack 97.12 MiB、散物件 3.43 MiB、4 個 pack、6697 個 commit）；工作樹排除 `.git` 共 951 MB，其中版控內的 6566 個檔合計 71 MB，其餘是被忽略的（`wf/temp/` 760 MB 等，調查 §1）；worktree 只會有那 71 MB 左右的版控檔（推論自「只簽出追蹤的檔」）。

### 3b. 副本（clone）

- 本機 clone 的量級：`.git` 108 MB、版控檔 71 MB → 完整 clone 約 180 MB（與調查檔 174 MB 同量級）；`git count-objects -vH` 顯示 546 個散物件＋ 133908 個 pack 內物件；調查檔實測本機路徑 clone 0.15～0.26 秒。這次沒 clone。
- git 的事實（手冊，沒在這次執行）：本機路徑 `git clone` 預設用硬連結共用物件檔；`--shared` 只在 `.git/objects/info/alternates` 記來源路徑、不抄物件（來源清理物件會讓副本壞）；`--reference <repo>` 類似但仍從遠端抓、借本機物件，`--dissociate` 之後抄進來斷開；`sparse-checkout`（見 3c）限制簽出的路徑。`--depth` 淺 clone 也是一種，調查檔沒列。
- repo 裡已有的「副本」用法：`wf/company/hats/qa.md` 的 `git archive <雜湊> proto9 | tar -x -C ~/.aos/scratch/qa-<日期>/c`（沒有 `.git` 的乾淨副本，只讀測試用，規矩卡硬規則 6）；`wf/public/patch-and-commit.md`「暫存樹的改動搬到已經往前走的 main」。

### 3c. 只給需要的東西

- sparse-checkout（git 手冊，沒在這次執行）：`git sparse-checkout set <夾>…` 讓工作樹只簽出指定路徑，其餘檔仍在 `.git` 裡；可與 clone、worktree 併用。repo 頂層夾：`.claude docs impl_cpp proto8 proto9 spec thinking .vscode wf`；版控檔大小：`thinking/` 30 MB、`proto9/` 18 MB（其中 `proto9/archive/` 13 MB、`spec/` 948 KB、`tool/` 348 KB、`aos/` 100 KB）、`proto8/` 18 MB、`wf/` 6.9 MB、`docs/` 236 KB。repo 沒有任何 sparse-checkout 設定或用法（grep `wf/`、`proto9/install` 無）〔沒查到〕。
- `git archive <commit> <路徑>` 已是現成做法（見 3b qa 帽），沒有 `.git`、可只抄某個夾。
- p9ft（`proto9/tool/p9ft/README.md`）：把一個 kernel 底下的 proc 掛成**唯讀**資料夾樹（FUSE），「給人用的，不是 agent 的工具」；看到的是 proc 的樹（節點夾裡有子節點、`@state` 唯讀副本、`.sock`、`@real` 連到真位置），規則 `--have`／`--nohave`／`--view` 篩的是 proc 的介面（agent、kernel、eca…），不是檔案夾；`@real` 讓你過去真的位置、在那裡寫就是真的寫。README 沒有「把某個檔案夾只露給某個 agent」的功能；它不能露 repo 檔案。

## 4. 交件怎麼回 main

- 入口：`wf/tools/commit-request`（薄殼）→ `commit_queue.py`；規矩卡「交件」；`wf/workflows/dispatch/aos-teams/07-預設流程與agent-fsm.md`「commit」節（只有這一條路；各線不自己 `git commit`、不 `git add`、不自己跑 `index_gen`；用 `claim`／`submit`／`--op`；生成物由排隊在 repo 外的乾淨副本重生；直接 `git commit` 被 `.git/hooks/pre-commit` 擋）。
- 預設對哪個 repo：`--repo` 預設＝`commit_queue.py` 所在位置往上兩層（`os.path.dirname(os.path.dirname(HERE))`，`HERE` 是 `realpath`）；`~/repo/aos` 沒寫死在程式裡，只寫在文件與 hook 提示文字。所以用哪份副本裡的 `commit-request`、就交進那份副本。`--repo R` 可指別的 repo，`--cache C` 指快取夾（鎖、claim、日誌放這裡；兩者都可寫在子指令後面）。
- claim 記在：`<快取夾>/claims.json`，快取夾預設 `${XDG_CACHE_HOME:-~/.cache}/aos-commit-queue/<repo 絕對路徑 sha1 前 10 碼>/`（`commit_queue_base.py:122–124`；`commit_queue_core.py:24`）。現在只有一夾 `dae088635d`、79 MB（實測）。路徑 `--files`、`--rm` 相對路徑從 repo 根算（不管 cwd）；`--msg-file`、`--ops-file` 從 cwd 算。
- 生成器在哪跑：快取夾裡的 `tree/`（`GIT_DIR` 指 repo 的 `.git`、`GIT_WORK_TREE` 指快取樹、`GIT_INDEX_FILE` 指快取 index），`index_gen` 在那跑，commit 後 CAS 推進 `refs/heads/main`，再補回共用工作樹與共用 index（`commit_queue_base.py:63–72`、`commit_queue.py` 檔頭）。
- 從另一個工作樹或副本交：交進「那份 repo 的 main」可以（要用那份副本自己的 `wf/tools/commit-request`，或對它指 `--repo`，副本的 `.git` 要是資料夾）；交進 `~/repo/aos` 的 main 沒有現成路——`--files` 的路徑必須落在 `--repo` 裡（`commit_queue_core.py` `norm()`：不在 repo 內報 `PathBad`），檔案內容是讀 repo 工作樹裡的，不是從別的 repo 讀。〔推論：從副本把改動送進主工作樹，要先自己把內容放進 `~/repo/aos` 的工作樹，再 `claim`＋`submit`。〕
- 「從副本把改動送回主工作樹」現成的路（只查到文件，沒有程式）：
  - `wf/public/patch-and-commit.md`：補丁——`git diff` 匯出（`git add -N` 新檔、排除 `__pycache__`、生成的 `_index.json` 不放進 patch）→ 主 repo 先 `git apply --check`，拿到准許才 `git apply`，主 repo 再跑一次測試，再走 commit-request；舊 base 的複本落後時用 `patch -p1`、`git merge-file`、/tmp 小三方合併搬到新 main。
  - `wf/workflows/dispatch/driving-cli-agents.md:84`（線不能 commit 的環境）：「不得 clone 到暫存目錄、不得另設 git-dir、不得用 `git apply` 把 diff 搬進副本」——那是對沙箱線的限制，方向是搬進副本。
  - fetch／cherry-pick／bundle：`wf/` 內沒有針對「副本→主」寫的流程（grep `cherry-pick|git fetch|format-patch|bundle` 只在每晚 push 說明、fsm-guard 禁令清單與無關檔出現）〔沒有現成的〕。調查檔 §3 與 `README.md` 第 5 節只是列同步選項（fetch→rebase／merge→push），並說 `commit-request` 沒有同步這一段。
  - 品管帽：副本是 `git archive` 抄的、只寫 `~/.aos/scratch/qa-*/`，回報數字、不回改動。

## 5. namespace

- 規範：`proto9/spec/aos/` 全夾 grep「namespace」**零筆**（唯一命中是 `experiments/maigpt-1209/maigpt.user.js` 的 userscript 標頭，無關）；`先放著的-2.md:17`（原話夾）記著舊 `proto9/spec/README.md` 第 26～43 條（kernel pack、根基、daemon 與 init、namespace、`AOS_ROOT`）「不算現行規範、也不算作廢」，要用再寫進 `aos/`（第 220 段題 2、3）。〔沒有現行規範條文〕
- 董事長原話（`proto9/spec/aos-原話/`）：
  - 第 268 段（12-09，第 260 段起）「總之全開。反正之後我們會做namespace kernel」。
  - 第 300 段「namespace這塊，先甲然後乙」＝先擋檔案、之後檔案／網路／行程都擋；第 301 段「都可能想要。先從全都看不到開始做吧」；第 302 段「這個是最常用的」；第 308 段「namespace那個可以慢慢探索，不急」。
  - 第 386 段（12-10，第 385 段起）：proc 看到的世界＝namespace，設 bwrap 就是它的主觀（很長一段時間用不到）；第 389 段：主觀客觀他觀 cut；「namespace的實現有大有小，大的可以被稱作kernel，小的就只是普通的只針對特定做事」。
  - 第 428 段（12-12）：「工作地方的指定通常都是在公司的手冊內寫着而已，然後可能namespace會開放存取...」
  - 第 440 段（12-12）：「信箱這塊我覺得我會限制存取，目前就是允許你和alt兩個窗口可以寄信，剩下的就是要靠namespace或prompt讓他們別寄」；main/main 的記錄：「namespace 還沒有做，現在只靠規矩與 prompt 擋」。
  - 「之後再排」：grep `之後再排` 於 `aos-原話/` 沒有命中〔沒查到這句原話〕；最接近的是第 308 段「不急」、第 268 段「之後我們會做」。
- 實作：`proto9/experiments`、`install`、`tool` grep `namespace|unshare|bwrap|chroot|bubblewrap`——只有 maigpt userscript 一處無關命中；沒有 namespace kernel 的實作。`mount` 字樣出現在 p9ft（FUSE 掛載，不是隔離）。
- 探路（不在 proto9 裡）：`wf/ws/eca-aos/p9-ns-probe-1209/for-dispatcher.md`（12-09 實測，`a3a029e5b`）：這台不用 root 可做，bwrap 0.9.0、`unshare -Ur`、Landlock ABI 3；「全都看不到」用 bwrap；三個坑：unix socket 是後門（隔離裡看得到上層 `K/.sock` 就能叫外面 kernel 起未隔離的 proc，tmux socket 同）、bwrap 不轉 SIGTERM、清單漏東西時錯誤難認且 cwd 不在清單裡默默變 `/`。
- 「七件事」：`wf/ws/eca-aos/notes.md:47`「等他談（不追問）：…namespace 七件事…」；`wf/progress.json:65`「namespace kernel（七件事等他談）」；`wf/HANDOFF.md:123` 列「不急、不追問」。七件的逐條清單沒在這幾個檔找到〔沒查到逐條〕。

## 6. 換 cwd 的代價（repo 裡記過的）

- `wf/ws/eca-aos/公司repo副本-調查-1212.md` §4：Claude Code 按資料夾絕對路徑記三樣，新路徑從零開始——信任（`.claude.json` 的 `projects[<絕對路徑>]`，`~/.claude.json` 與 `~/.claude-alt/.claude.json` 各一筆；新夾第一次停在信任那一問、每個帳號各答一次）；對話紀錄（`<設定夾>/projects/-home-lorkhan-repo-aos/`，換夾後 `--resume` 找不到舊對話）；自動記憶（同夾底下 `memory/`；同 repo 的 worktree 共用、不同 clone 各一份；本專案不用自動記憶）。`.claude/settings.local.json` 不進版控、不跟到副本。
- `proto9/install/aos9-up:9–10,81`、`install/README.md`「起停」節：工作夾 Claude Code 沒信任過，eca 畫面第一次會停在「信任這個資料夾？」，要進畫面（`eca open -a`）答一次，在那之前外面問話、寄信都進不去（洞 176）。
- `wf/company/README.md` 第 8 節 Q1、草稿 `一人公司手冊-草稿-1212.md:148`：選 a、b（公司 cwd 換地方）的代價寫「每個帳號第一次開要答一次 Claude Code 信任，舊對話 `--resume` 找不到」。
- `wf/company/README.md:93`（及草稿 `:72`）：11-14 電表原型讀 `~/.claude*/projects` 的紀錄、按 cwd 算 token；兩間 cwd 相同就分不出哪間用的。
- `CLAUDE.md`／`AGENTS.md` 靠 cwd 找到：repo 根 `CLAUDE.md` 只有一行「去讀 AGENTS.md」（實測）。cwd 不在 repo 時 agent 怎麼讀到規矩——`wf/company/`、`wf/ws/eca-aos/` 的 12-12 文件、`install/README.md` 都沒有記載〔沒查到〕。已記的相關事實：規矩卡首句說派工時讀「知識庫入口＋本卡＋任務書」，並註明「跑在 `~/aos9` 的 home 裡沒有 `knowledge/`，改讀 repo 的 `proto8/knowledge/`」（即規矩靠派工時給路徑，不靠 cwd 自動載入）；`eca-claude-system.md` 的 system 文字不含 repo 規矩，只指向 `$AOS_HOME/doc/agent.md`；`write_file` 只寫 cwd 底下、`read_file` 不限。〔推論：Claude Code 自己按 cwd 往上找 `CLAUDE.md`，cwd 在 repo 外就不會自動載入 repo 的那份；這是 CLI 行為、repo 裡沒記，沒實測。〕`.claude/settings.json`（repo 內，含 hook，調查 §4 稱第 9 行自己算 repo 根）同樣按 cwd 所在專案載入〔推論〕。

