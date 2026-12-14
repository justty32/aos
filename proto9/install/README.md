aos 的安裝程式：把原型 `proto9/experiments/agent-1207` 那一套加上 `proto9/py` 的檢查器，照安裝佈局（`proto9/spec/aos/home.md`）複製成一棵 `$AOS_HOME`。

# proto9/install：安裝程式

← [proto9](../README.md)｜佈局：[spec/aos/home.md](../spec/aos/home.md)｜原型：[experiments/agent-1207](../experiments/agent-1207/README.md)｜洞：[洞160起-第十四輪-安裝](../../thinking/2026-12/08/洞160起-第十四輪-安裝.md)

12-08 第十四輪之二做的最小一版。12-08 一開始因為 `.gitignore` 的 `install/` 擋著，叫過 `proto9/installer/`；同一天使用者說「把repo的.gitignore改掉」，`.gitignore` 加了例外 `!proto9/install/`，改回 `proto9/install/`。`test.sh` 52 項 PASS、0 FAIL（約 15 秒，不連網）。12-09 第十四輪之三：接上 eca（`aos-mcp`、`eca-llm` 進 `bin/`，`src/eca` 範例）與 `AOS_USER`（假的殼設定測 `aos-user`），修掉洞 162（`iface/tool` 找得到 `lib/checkers/tool_lib.py`）；`test.sh` 增為 62 項 PASS、0 FAIL。`proto9/home` 那兩條連結同一天拿掉了（[home/README](../archive/home/README.md)），要一個 `$AOS_HOME` 就用這支裝。12-09 接手計劃第 6 步（線 p9-step6-1209，[計劃](../../thinking/2026-12/09/proto9接手proto8計劃-1209.md)）：裝進最小工具包（`tool/base`、`lib/aostool`）、eca 的出廠原始碼夾 `src/eca-claude`、給 agent 讀的短文件 `doc/agent.md`、起停指令 `aos9-up`／`aos9-down`；同天使用者第 250、251 段「沒有使用者專區了」，`user-brain`、`aos-user` 與 `AOS_USER` 的提示改成要加 `--user-zone` 才裝（程式還在 `lib/agent-1207/`，下一輪再拿掉）；`test.sh` 102 項 PASS、0 FAIL。12-09 第十五輪（線 proto-r15-1209）：使用者專區整個拿掉（`--user-zone` 沒了）；出廠 `src/llm/llm/conf.json` 改寫相對路徑（llm kernel 第1條，洞 161）；多裝 `src/eca-claude-sub`（不帶筆記的 eca，給下屬用，洞 174）；`aos9-up` 碰到剛起的 kernel 子 sock 還沒綁好時重試（找法改成深的先之後撞到的）；`src/*` 每夾放一份 `.aosm`（使用者第 255 段：定義夾裡跟子指令同名的檔歸實作管；12-11 起沒有往下找，`.aosm` 只剩指 meta 的 `"meta"`）：`S agent llm` 由 `S/.exec` 答（defs 來的那兩夾自己帶）；`test.sh` 106 項 PASS、0 FAIL。**第 7 步（裝到 `~/aos9`）照最後一節「第 7 步照著裝」做。**

## 怎麼裝

```sh
proto9/install/install [--notes 路徑] [--commit 雜湊] ~/某個新夾   # 目的夾要不存在或是空的；不是空的就退 2、什麼都不動
export AOS_HOME=~/某個新夾              # 絕對路徑、不能有空白（home.md 第1條）
export PATH=$AOS_HOME/bin:$PATH
```

這兩行寫進自己的殼設定（例如 `~/.bashrc`）；安裝程式不碰殼設定，裝完只把這兩行印出來。`--notes`：eca 的筆記檔（寫進 `src/eca-claude/notes_path` 與它的 system 最後一行；相對路徑從 eca 工作的夾算），預設 `wf/ws/eca-aos/notes.md`（`wf/tools/compact_reload.sh` 頂層沒有 notes_path 時用的就是這一夾）；`src/eca-claude-sub` 不帶它。

**從哪裡裝的記在 `doc/installed-from`**（12-12 起；第 453、456 段「有成果就換版重起」，換版前要知道退回去的那份是哪一版）：三行 `commit <雜湊>`、`dirty <no|yes|unknown>`、`installed <時間，date -Iseconds>`，裝完也印一行 `from: commit …, dirty …`。`--commit 雜湊`：檔案取自那個 commit（`aos9-switch install` 從 `git archive` 的副本裝時給它，`dirty` 就是 `no`）；沒給就問 git：這支所在的 repo 是 git 工作樹時記 `HEAD`，`proto9` 底下有還沒 commit 的改動（含沒追蹤的檔）記 `dirty yes`；不是 git 工作樹（例如 `git archive` 抄出來的）記 `unknown`。不放在 home 根下，因為佈局第 2～7 條只有六個夾（`test.sh` 2.2 查根下沒別的東西）；不寫 repo 的路徑（2.15 查樹裡沒有指回 repo 的路徑）。

全部用**複製**的；樹裡的連結都是相對的、只指向樹裡面，裝完把 repo 拿掉也能跑。裝完整棵去掉別人的寫入權（`chmod -R go-w`），也先把 Python 模組編好（不然第一次跑會在 `lib/` 寫 `__pycache__`，違反第12條）。**不要裝到 `~/aos-home`**（那是使用者正在用的舊 aos）。

## 裝出來的樹

```
$AOS_HOME/
├── bin/       人會打的指令，全是連到 lib/ 的相對連結：
│              kernel aos layout-check llm-kernel aos-mcp eca-llm webchat webchat-llm aos9-up aos9-down aos9-hire aos9-status aos9-space
│              iface-check（檢查器）
├── lib/
│   ├── agent-1207/   原型的程式與 Python 模組，維持原本的相對位置（agent-src、timerproc、mail-exec、
│   │                 fake-llm、eca-llm、aos-mcp、human-llm、hu、webchat、webchat-llm、builtin/、llm/litellm、*.py；不含 tests、docs、run.sh、run-webchat.sh、real.sh、eca.sh、defs、tools）
│   ├── checkers/     proto9/py 的 iface-check 與它的模組（ifacecall.py、ifacejudge.py、ifacekind.py、ifacelayout.py）、kinds/
│   ├── aostool/      最小工具包的共用模組（proto9/tool/lib/aostool）
│   └── aos9/         aos9-up、aos9-down、aos9-hire、aos9-status、aos9-space（這夾的同名檔；aos9-status 是給人看的現況頁、aos9-space 列誰佔多少空間，都只讀檔）、hire/（起員工用的範本，說明在 hire/README.md）
├── src/
│   ├── alice/        原型的 defs/alice（範例 agent 原始碼夾；.exec、工具、hook 的連結改指到樹裡；擴充全列，第 299 段）
│   ├── eca/          原型的 defs/eca（eca 的範例：llm 是樹裡的 eca-llm claude --model haiku）
│   ├── eca-claude/   要用的 eca（計劃 R4）：.exec、agent/llm（eca-llm claude --dangerously-skip-permissions：功能全開、什麼都不問〔第十七輪〕，模型用 Claude Code 自己的預設、
│   │                 帳號照 env 的 CLAUDE_CONFIG_DIR）、agent/system.md（這夾的 eca-claude-system.md ＋筆記那一行）、
│   │                 agent/tools/（連到 tool/base 十支）、agent/hooks/new_mail/notify/mail_notify、notes_path；
│   │                 每一級一個 .aosm（"meta"）：meta.json（agent、eca；沒有 kernel，第 300、313 段：`aos req X ext add kernel` 當場變成）、agent/meta.json（五個 agent 擴充）、eca/meta.json（eca-a2a）
│   ├── kernel/       原型的 defs/kernel（12-09 第 297 段）：.exec → 樹裡的 kernel、.aosm；`aos req K kernel exec $AOS_HOME/src/kernel` 在 K 底下起一個 kernel（掛在上一層底下，跟著睡、跟著醒）
│   ├── eca-claude-sub/ 同上但沒有 notes_path、system 沒有筆記那一行：eca 派下屬時用它（請管它的 kernel 起，跟它平放；doc/agent.md；洞 174）
│   ├── human/        原型的 defs/human（12-09 第 303、304、307 段）：你自己當一隻 agent。.exec、agent/llm（樹裡的 human-llm --mode ack：沒有模型，ask 馬上回一句固定的英文）、
│   │                 agent/system.md 一句、每一級一個 .aosm（"meta"）：meta.json（agent）、agent/meta.json（ext 只列 llm-self）；不掛新信通知。小幫手 lib/agent-1207/hu（看等著的、答、切模式）
│   ├── llm/          llm kernel 的原始碼夾：.exec → llm-kernel、llm/conf.json（出廠只有示範的假模型 fake，沒有金鑰；路徑是相對的，從 conf.json 所在的夾算）
│   └── webchat-maigpt/ webchat proc 的原始碼夾（12-10，線 p9-wca-1210）：.exec → 樹裡的 webchat、.aosm shallow、webchat/conf.json（`{"port": 41319, "limit": 300000, "running": 1, "gap": 2, "timeout": 240, "token_file": null, "max_sends": null, "features": ["rm"]}`；不含任何網址，網址只在使用者自己那份油猴腳本的 `@match`；埠 41319 不在這台 WSL 的隨機埠範圍裡）。`aos req $K kernel exec $AOS_HOME/src/webchat-maigpt` 起一隻 W；頁面那半見 [maigpt-1209](../experiments/maigpt-1209/README.md)
│   （另外 defs/ 裡的 `webchat-fake`、`wca-fake`〔12-10 的測試用夾，.exec 與工具連結同樣改指到樹裡〕也一起進 src/）
├── tool/demo/        原型的 tools/（echo、fail、notool、add/、sleep/）
├── tool/base/        最小工具包十支：now json_get json_ls index_view mail_send mail_ls mail_show read_file list_dir write_file（proto9/tool/base；後三支 12-10 加，write_file 只寫 cwd 底下）
├── iface/            proto9/iface（tooldef、tools）
└── doc/              README.md（這一頁）、agent.md（給 agent 讀的短文件，這夾的同名檔）、agent-1207.md（原型的 README）、home.md（佈局條文）、
                      installed-from（從哪個 commit 裝的，見「怎麼裝」）
```

跑起來的東西（kernel 的根、agent 的本體、log）一律放在 `$AOS_HOME` 外面（第11條），例如 `~/.aos/`。

## 起停：aos9-up、aos9-down

給人看的圖解操作指南（起停、進畫面、交代工作、換版、出狀況；第十七輪；12-09 第 11 節「你自己當一隻 agent」）：[guide/aos9-使用指南.html](guide/aos9-使用指南.html)。

安裝程式附的兩支小腳本（不進規範），`--help` 有全文：

- `aos9-up`：照 `$AOS9_ROOT/conf/<名>.env` 起 kernel，一份起一個、根在 `$AOS9_RUN/<名>`；**沒有那份 `.env` 的不起，`main` 也一樣**（12-14 使用者選「改 aos9-up 直接不起 main」：只要 root、不要 main），一份都沒有就退 2；`run/<名>` 跑過 kernel 卻沒有 `<名>.env` 時印一行 note、不起它（舊根要 `main` 照舊起，先 `: > conf/main.env`）。以下原文是 12-13 的（當時 `main` 一定起：根在 `$AOS9_RUN/main`；`AOS9_ROOT` 沒設＝`$AOS_HOME` 所在的夾，例如 `~/aos9/home` → `~/aos9`；`AOS9_RUN` 沒設＝`$AOS9_ROOT/run`）。kernel 第一次起（還沒跑過任何東西）時順便 `kernel exec --cwd $AOS9_CWD $AOS_HOME/src/eca-claude`（`AOS9_CWD`：12-14 起，沒設或空＝執行 `aos9-up` 時所在的夾；以 `.` 或 `..` 開頭的（`.`、`./x`、`..`、`../x`）以那個夾為基準轉成絕對路徑，`.`、`..` 去掉、symlink 不解開（保留看到的名字）；其他相對路徑如 `foo/bar` 不收、退 2；轉完不是資料夾也退 2；這些都在起任何 kernel 之前查完，不合就什麼都不起；印的 `(cwd …)` 是轉完的絕對路徑）。**這個工作夾 Claude Code 還沒信任過的話**，eca 的畫面第一次開會停在「信任這個資料夾？」：進畫面（`eca open -a`）答一次；在那之前，外面問話、寄信都進不去。`$AOS9_ROOT/conf/<名>.env` 每有一份就多起一個 kernel `<名>`，檔裡的 `NAME=value` 原樣放進那個 kernel 的 env（例如 `CLAUDE_CONFIG_DIR=…/.claude-alt`，第二個帳號）；值不印。不寫 pid 檔：kernel 的行程從命令列認（`<某份 home>/bin/kernel <它的根>`，根要完全相同）。`run` 夾只放各 kernel 的根（12-13 晚的排法，下面「aos9 根的排法」）；`run` 底下還有以前排法的 `<名>.env`、`<名>.pid`、`src`、`src-*`，或根底下還有 `src`、`var` 時不起、退 2，叫你先 `aos9-switch migrate`（或換版時讓換版腳本搬）。kernel 的 env：拿掉 `AOS_HOME` 以外的 `AOS_*`、`$AOS_HOME/bin` 放 PATH 最前面。**直接關機（或 `kill -9`）之後**：kernel 自己在起來時把名單上還記著 running 的起回來（跟 sleeping 的一起叫醒；每隻 agent 當 kernel 也一樣，下屬跟著回來；12-09 使用者第 295 段，`aos9-up` 原本那段補救拿掉了）；人自己 kill 的（記 stopped）不動；舊的還活著（只有 kernel 死、機器沒關）就不起第二隻、也不殺它，名單記 sleeping。已經起著的 kernel 不碰，所以重複叫不會出事。
- **接畫面**：`aos exec <根基>/eca open -a`（特殊模式 zsh 裡直接打 `exec <根基>/eca open -a`；`aos req <根基> eca open` 只開畫面、不接）——沒開就開、開著就不重開，然後把這個終端機接上去（12-09 使用者第 289、290 段）。人在 tmux 外直接接；已經在 tmux 裡就自動畫中畫，不用自己加 `TMUX=`。接上前印一行 `attaching to <名>; detach: Ctrl-] d`。畫面那台伺服器的前綴鍵是 **Ctrl-]**（第 292 段由 Ctrl-a 改；開畫面時就設好，手貼 `tmux -L <名> attach -t <名>` 也一樣；狀態列右邊寫著 `detach: Ctrl-] d`；要送一個 Ctrl-] 給裡面的 CLI 按兩次），你平常那台的 Ctrl-b 不撞。不是在終端機上叫（腳本、管線、別的 agent）：回 2、一行英文說明，畫面不開。
- `aos9-down`：每個 kernel `ctl stop`（kernel 把手上的都改記 sleeping，下次 `aos9-up` 會叫醒），等它真的停；每隻 eca 停的時候自己把畫面關掉（12-09 使用者第 294 段；印 `the screen … closed with its eca`）；還開著的（被 `kill -9` 切斷沒來得及關的）`aos9-down` 另外收掉、等裡面的 CLI 結束（印 `closed a screen left over: …`；每個畫面開在它自己的一台 tmux 伺服器上：`tmux -L aos-eca-…`，整台收掉，你平常的 tmux 不碰，第 287 段）；最後看還有沒有那個 kernel 的行程還活著，有就列出、退 1（不替你殺）：命令列帶著 kernel 根的一行；環境變數 `AOS_PROC_SELF` 是那個根或它底下、命令列卻沒有它的另一行（例如 kernel 被 `kill -9` 之後還活著的 eca，它的命令列是 `$AOS_HOME/src/eca-claude/.exec`；aos9-down 自己和叫它的殼不算）。已經停了的不碰。

在終端機直接打 `aos`（不帶參數）會進特殊模式：一個還是你自己的 zsh（先讀你的 zshrc），再蓋上 `ls rm mv mkdir touch stat exec` 的 alias（目標那一夾有 metatable 才交給 `aos`，沒有就照你原本的）與一個字 `req`；提示字前面多 `[aos …]`，這一夾有 metatable 時是 `[aos* …]`。要對一夾發請求打 `req . agent say hi`，不認得的字照 zsh 原本的 command not found；說明在 [aos指令・特殊模式](../spec/aos/aos-cmd.md)。

## 誰佔多少：aos9-space

`aos9-space`（12-12 使用者：「關於各員工/部門，存放於各地方的東西，要記錄一下其占用的空間。/tmp吃mem，其他吃硬碟。這個算是成本。」）只讀檔，印 aos9 根底下誰佔了多少：`run`、`conf`（12-13 晚起範本與 `<kernel>.env` 放這；還沒搬的樹讀 `src`）、`persist`、`scratch`（硬碟）與 `/tmp` 裡名字以 `aos9-` 開頭的夾（記憶體；`/tmp` 不是 tmpfs 時標題會說它其實在硬碟上）各一段，每段先一行總量，再一行一個主人（kernel、每個 proc 根、工位〔`run/<kernel>/desks/<部門>/<名字>/` 與舊的 `persist/<kernel>/<部門>/<名字>/` 都認〕、部門公用櫃、範本〔`conf/<kernel>/<名>`，還沒搬的樹在 `src/<kernel>/`、`run/src*/`；`.old-*` 標 old〕、公司手冊、每件任務、每個 kernel 的帳、scratch 第一層每夾；`/tmp/aos9-switch/` 標 switch，是換版工具的、不歸誰）；另列各 `home-*`（標出 `home` 指哪個）、還沒搬的樹的 `var` 與舊暫存 `~/.aos/scratch`；最後依部門、依員工各一行 disk／mem，歸不到的算 `(other)`。大小是實際佔用（像 du 的 block）並給 apparent size 與檔案數；不跟連結、不跨檔案系統；讀不到的夾記一行 unreadable。`--json` 給機器讀、`--long` 不截斷、`--top N` 每段只列最大的 N 個（預設 10）；`--append FILE` 把這次的彙總加一行 JSON 進 FILE（帶時間，給之後畫趨勢），只有給了它才寫檔。全文看 `aos9-space --help`。

## 怎麼起 kernel 與一隻 agent（手動）

```sh
mkdir -p ~/.aos/run && K=~/.aos/run/K
kernel $K &                                            # 起一個 kernel
aos req $K kernel exec $AOS_HOME/src/alice             # 印 alice
aos req $K/kernel/procs/alice agent ask 'use add {"a": 2, "b": 3}'   # tool results: 5（假模型）
aos req $K kernel exec $AOS_HOME/src/llm               # 起 llm kernel（印它的名字）；llm models 會列出 fake
aos req $K kernel exec $AOS_HOME/src/eca              # 一隻 eca（要裝好、登入好的 Claude Code；換 CLI：agent llm set $AOS_HOME/bin/eca-llm codex --model …）
aos req $K/kernel/procs/eca eca open                   # 開畫面，最後一行是名字，前一行是接法：tmux -L <名字> attach -t <名字>（開完直接接上：eca open -a）
aos req $K kernel kill alice; kill %1                  # 停
```

**你自己當一隻 agent**（12-09 第 303、304、307 段）：`aos req $K kernel exec $AOS_HOME/src/human` 起一隻叫 `human` 的 agent，裡面沒有模型，由你本人用寄信處理（`X=$K/kernel/procs/human`）。

```sh
aos req $X agent mail ls --new                      # 看新信；mail show --keep <n> 讀
echo 內文 | aos req $X agent mail send --re 1 --status DONE 標題      # 回信（寄件人一律是信箱的主人 human，send 不收 --from）
echo 內文 | aos req $X agent mail send --to $A --status REQUEST 標題  # 主動寄
aos req $A agent ask --from $X 話                   # 以 human 的身分對別的 agent 說話（--from 自己寫）
alias hu=$AOS_HOME/lib/agent-1207/hu; export X      # 小幫手
hu mode park                                        # 別人 ask 你時擱著等你答（預設 ack：馬上回一句固定的英文）
hu wait; hu answer m2 答案                          # 看等著的、答（問的人 agent listen m2 拿到）；hu cancel m2 不答；hu mode ack 切回
```

不會主動提醒有新信（第 304、307 段：不需要）；不掛新信通知 hook。停了再起（`kernel kill`／`start human`）信、對話、模式、擱著的話都在。圖解在指南第 11 節。

**用另一個 Claude 帳號起一個 kernel 與它底下的 eca**（12-14，kernel 第36條 `exec --env`）：在 root（或任何 kernel）底下起一個 env 多了 `CLAUDE_CONFIG_DIR` 的 kernel，再往裡面起 eca；它底下起的每一隻都從它的 env 拿到這個值，一層層往下。`~/.claude-alt` 要先用那個帳號登入好。

```sh
R=~/aos9/run/root                                  # 上一層 kernel 的根
aos req $R kernel exec --name alt --env CLAUDE_CONFIG_DIR=$HOME/.claude-alt $AOS_HOME/src/kernel   # 印 alt
aos req $R/kernel/procs/alt kernel exec --cwd ~/repo/aos $AOS_HOME/src/eca-claude                 # 這隻 eca 用 alt 帳號
```

`--env 名字=值` 可以給好幾個；跟著這隻 proc，`start`、`wake`、kernel 停了再起都帶同一組，起了之後不能改。值不進 log、錯誤說明與 `ls`，名冊 `K/kernel/registry.json` 只有自己讀得到（0600）。不收的：名字不是英數與 `_`（或以數字開頭）、沒有 `=`、值有換行、`AOS_PROC_SELF` 等 kernel 自己給的五個。沒有「拿掉一個變數」的寫法（`--env X=` 是設成空的）。**現有的 proc 換不了帳號**：要換只能 `rm --kill` 再 `exec`，對話與信會沒有；就算換了，eca 的舊對話在原帳號的夾裡，新帳號找不到。關在 namespace 裡的（`S/kernel/ns`）只看得到清單裡的夾：`--env` 指到的夾沒列進清單，裡面看不到。

**改名**（12-14，kernel 第37條 `rename`）：三步——先停、改名、再起。在跑的不收。

```sh
aos req $R kernel sleep eca-claude                 # 或 kill
aos req $R kernel rename eca-claude helper         # 成功什麼都不印；之後本體在 $R/kernel/procs/helper
aos req $R kernel wake helper                      # kill 的用 start
```

本體整個搬過去（log、信、對話、它底下的 proc 都在）；target、`--cwd`、`--env`、狀態照舊，睡著的改名後 kernel 再起照新名字叫醒。add 進來的只改連結的名字。不收的時候什麼都沒改：找不到、名字不合（同 `--name`）、撞名或新舊同名、在跑、對它的 exec／start／wake／kill／sleep 還沒回完、**舊本體底下還有活著的**（沒收乾淨的、被 `kill -9` 的 kernel 底下還在跑的、當掉留下的 eca 畫面裡的 Claude Code：env 指著舊本體的行程）——先收掉再改。做到一半 kernel 死掉，再起時補完或退回。最上層的 kernel（例如 root 自己）沒有上一層可以叫，不能改名。

改名後要注意（kernel 只改自己這一層，下面這些它不管）：

- **只用 `kernel rename`**：直接搬 `K/kernel/procs/` 底下的夾（`aos mv`、`mv`）名冊不會跟著。
- **別處記著舊路徑的不會改**：別人信裡的回信地址、掛載、筆記；別隻的 `S/kernel/ns` 裡寫 `mail <舊根>` 的，那隻再起時會起不來，要自己改那一行。
- **本體裡記著自己舊路徑的**：mcp.json、a2a 設定、timer 的根再起時照新路徑重寫；`agent/save.json` 的 tools、hooks、llm、cwd_set、system 是讀回來照用的，寫著自己本體路徑的會留舊的；timer 清單裡指向自己的目標也是。
- **eca 沒給 `--cwd` 的**：它的 cwd 就是本體，Claude Code 的對話夾跟 cwd 走，改名後會不出聲地用同一個 id 開一段新對話（舊的找不回來）。有給 `--cwd` 的接得回。
- **aos9-hire 雇來的員工**：桌子的 `occupant.json` 與帳上記的是本體路徑，改名後 `reseat` 找不到；user kernel 的 `main` 是寫進每個員工系統文字的信箱，不要改。

`aos-mcp`：一支 stdio 的 MCP 伺服器，`aos-mcp <agent 的根>`（或 env `AOS_AGENT_SELF`）列那隻 agent 的工具、叫它的工具；eca 的 `eca-llm` 每次叫 CLI 時自己接上它，別的 MCP client 也可以接。

要接真模型、加自己的模型：把 `src/llm` 整夾複製到 `$AOS_HOME` 外面再改 `llm/conf.json`（金鑰檔也放外面，第13條）；或照原型 README 用 `agent llm set $AOS_HOME/lib/agent-1207/llm/litellm --model …`。

## 驗收

`proto9/install/test.sh > out.txt 2>&1`：裝到 `~/.aos/scratch/install/test-<時間>-XXXX/home`（不刪；另裝一份帶 `--notes` 的 `home2`，看筆記路徑寫進去、`src/eca-claude-sub` 沒有）→ 照 home.md 對各夾、`bin/` 只有指令、連結不出樹、沒有金鑰、樹裡沒有 repo 的路徑 → `AOS_HOME` 指過去、只用裝出來的那一份起 kernel、alice、llm kernel，假模型問兩題；整棵複製到別處後那份的 llm kernel 照樣叫得到 fake（洞 161）；`bin/iface-check` 列種類、拿 `iface/tooldef`、`iface/tools` 量工具，alice 起來後照種類判 agent、eca、kernel；`bin/aos-mcp` 當 MCP 伺服器列 alice 的工具、叫 add；`src/eca` 起得來、`eca peek status`（不起 CLI、不叫模型）→ 停掉 → 比對整棵樹跑前跑後（路徑、型別、權限、大小、修改時間、連結）一樣（第12條）→ 確認沒留行程；第 6 節（第 6 步）：`tool/base` 十支各過 `iface/tooldef`、`src/eca-claude` 的連結與 notes_path、system＋`doc/agent.md` ≤ 3 KB，`aos9-up` 起 kernel 與 eca、`tools ls` 十支、叫 now／json_get／mail_ls、`aos-mcp` 列十支、重複 `aos9-up`、`alt.env` 起第二個 kernel（env 傳得到工具）、eca 底下用 `src/eca-claude-sub` 派一隻（它的 `src` 沒有 notes_path）、`kill -9` 整群＋停機時寄一封信 → `aos9-up` 三隻都回來、信收到了、log 沒 Traceback → `aos9-down` 沒留行程、名單都記 sleeping → 再 up 叫醒、再 down；第 7 節（`test-human.sh`，12-09 第 303、304、307 段）：`src/human` 起得來、alice 寄信它 `mail ls`／`show` 讀得到、沒掛通知（對話是空的）、它回信與主動寄信 alice 收得到、別人 ask 拿到那句固定的話、`hu mode park` 後 ask 回 3、`hu wait` 看得到、`hu answer` 後 `listen` 拿到答案、`ctl cancel` 掉的下次 `hu wait` 清掉、停了再起信與模式與擱著的都在、`hu mode ack` 切回。最後一行 `TOTAL: N PASS, M FAIL`。不連網、不花額度；等待一律輪詢。

`proto9/install/test-down.sh`（另跑，`test.sh` 已到 300 行沒放進去）：假的 run 夾＋幾支帶 `AOS_PROC_SELF` 的 `sleep` 當替身，不起 kernel、不叫模型，看 `aos9-down` 把命令列沒有 kernel 根、環境變數在它底下的行程列出來（不列別的 kernel 的、不重複列、不列自己和叫它的殼），收掉後退 0。暫存夾 `${INSTALL_TEST_SCRATCH:-~/.aos/scratch/install}/down-<時間>-XXXX`。

`proto9/install/test-space.sh`（另跑）：在 `${INSTALL_TEST_SCRATCH:-~/.aos/scratch/install}/sp-<時間>-XXXX/` 自己做假的 aos9 根、假的 `/tmp`（`--tmp`）與假的舊暫存（`--old-scratch`），不碰 `~/aos9`、不起 kernel：每類地方都有一份（kernel、成員 kernel 底下的 proc、兩種位置的工位、公用櫃、範本與 `.old-*`、任務、帳、scratch、`aos9-` 夾、home），各段總量對 `du -sx -B1` 與 `find`、誰的歸誰、連結不跟、硬連結只算一次、讀不到的夾、`--json` 欄位、`--top`／`--long`、沒選項不寫檔、`--append` 一次只多一行。12-12 跑 29 項 PASS、0 FAIL；12-13 加 `src` 段（12-13 排法的範本、`.old-last`、`<kernel>.env`；舊排法的 `run/src*` 也留著測）30／0。

## 第 7 步照著裝（使用者在 `~/aos9` 裝真的；第 6 步沒有做這些）

**先知道（第十七輪，使用者第 266、267 段）**：`src/eca-claude`（與 `eca-claude-sub`）裡的 Claude Code 跟你平常直接開的一樣，各種功能都有（內建工具全開、你帳號上的 MCP 與 claude.ai 連接器照樣在、子 agent、SendMessage），而且帶 `--dangerously-skip-permissions`：**這隻 agent 做任何事都不會問人，連沒人看著時也是**（從 `agent ask`、mail、別的 agent 投進來的話也一樣）。不要的話，把 `agent/llm` 那行的 `--dangerously-skip-permissions` 換成你要的權限旗標（`aos req $X agent llm set …`）。

他本人要做的（原型不替你做，因為要寫你的 `~/.claude*`）：
- 第一次在某個夾開畫面時，Claude Code 會問信不信任這個夾（洞 185）；第一次用 `--dangerously-skip-permissions` 的帳號可能另跳一個要你確認的警告。兩種都是 `aos exec <根基>/eca open -a`（下面第 3 步的 `aos exec $X/eca open -a`）接上畫面自己按一次，按完 `Ctrl-]` 再按 `d` 離開，畫面不關；沒按之前畫面裡的 hook 不跑，從外面問的話投不進去，照 eca 第6條擋下（關掉畫面後那輪會自己重跑）。12-09 第十七輪在這台機器上用預設帳號實測：沒跳這個警告，也沒被政策擋（洞 199）。
- 公司的機器若用政策關掉這個模式，Claude Code 會拒絕或不理這個旗標；原型不會自己換別的權限做法，看到的訊息請帶回來定。

先做：殼設定裡 proto8 那段（`~/.zshrc` 第 120～126 行、`~/.bashrc` 第 127～133 行）已經拿掉——不然 eca 裡 Claude Code 的 Bash 讀殼設定時 PATH 會被換成 proto8 的（計劃第八節第 3、4 條）。

```sh
# 1. 第一次裝（帶日期的夾＋連結；之後換版一律用 aos9-switch，見「換版」）
mkdir -p ~/aos9 && cd ~/repo/aos
proto9/install/install ~/aos9/home-$(date +%Y%m%d)
ln -sfn home-$(date +%Y%m%d) ~/aos9/home
```

```sh
# 2. 殼設定（~/.zshrc 與 ~/.bashrc 各加這兩行；自己加）
export AOS_HOME="$HOME/aos9/home"
export PATH="$AOS_HOME/bin:$PATH"
```

```sh
# 3. 開一個新視窗，起（eca 在 ~/repo/aos 工作；AOS9_CWD 只有第一次起用得到）
mkdir -p ~/aos9/conf && : > ~/aos9/conf/main.env   # 12-14 起：沒有 conf/<名>.env 的 kernel 不起（名字自己取，例如 root）
AOS9_CWD=~/repo/aos aos9-up          # 印 kernel main is up、started the eca、kernel ls -l 一行 running
X=~/aos9/run/main/kernel/procs/eca-claude
aos req $X agent tools ls            # 十支
aos req $X eca open                  # 最後一行是畫面名字，前一行 attach: tmux -L <名字> attach -t <名字>（整行貼上就接上；更簡單：aos exec $X/eca open -a，開完直接接上）；第一次會問信不信任這個夾，答了 /mcp 才看得到 aos
aos req $X agent ask '一句話'         # 不開畫面也答，跟畫面是同一段對話
# 畫面開著時也答：話投進畫面裡的 Claude Code（擴充 eca-a2a，第十七輪起預設開著）；不要的話在 agent/llm 的 claude 後面寫 --no-a2a
# 換模型（預設是 Claude Code 自己的預設）：aos req $X agent llm set $(aos req $X agent llm) --model opus
# 第二個帳號（R8）：mkdir -p ~/aos9/conf; echo "CLAUDE_CONFIG_DIR=$HOME/.claude-alt" > ~/aos9/conf/alt.env; aos9-up   # 多一個 kernel alt 與它的 eca
```

```sh
# 4. 停、確認
aos9-down                            # 每個 kernel 印 stopped、畫面印 closed；退 0
pgrep -af "$HOME/aos9"               # 沒東西（每個畫面自己一台 tmux 伺服器，aos9-down 整台收掉；洞 171 那種留著的情形沒了）
# 隔天開機（或 17:00 直接關機後）：aos9-up 就好，被關機收掉的會叫回來
```

出事退回：`aos9-down`（停不乾淨就照它列的 pid 看）→ 殼設定那兩行拿掉 → 開新視窗；`~/aos9` 整夾要不要刪你自己定（裡面 `run/` 是對話與信，Claude 的對話本身在 `~/.claude/projects/-home-guanyu-repo-aos/`）。換新版、退回舊版：用 `aos9-switch`（下一節）；不要再手動 `ln -sfn`＋另起日期夾（會長出 `home-<日期>b`、`c`…，12-13 起不用這種名字）。

## aos9 根的排法（12-13 晚）

使用者 12-13：「~/aos9/run底下感覺有點亂，不該在那邊亂放東西吧。然後~/aos9/底下應該是home,home-20261213, home-backup這樣。」同日晚（第 581、582 段）：`src` 這個詞是 source，跟「人決定的設定」南轅北轍，改叫 `conf`；`var` 拆掉（換版腳本與 log 放進 `persist/company/switch/`，pid 檔不要了，舊版本夾收尾時刪掉）。

12-14 改：換版腳本與 log 不放 `persist`，改放 `/tmp/aos9-switch/`（第 659 段：「這個算是scratch吧」；第 660 段：「等等，換版工具產出的...直接放到/tmp吧」）。`/tmp` 重開機就清掉，所以這些紀錄只留到下次重開機；啟動那一行與退回那一行照舊印在畫面上。`persist/company/switch/` 裡以前的，下一次換版（或 `migrate`）照原名搬去 `/tmp/aos9-switch/`，搬完 `persist/company/switch`、`persist/company`、`persist` 三層是空的才收掉（`rmdir`），裡面有別的就原樣留著。

```
~/aos9/
├── home -> home-<YYYYMMDD>   AOS_HOME 指這個連結
├── home-<YYYYMMDD>/          現在跑的那版；日期是它裝的那天（doc/installed-from 的 installed）
├── home-backup/              上一版，換版時留著好退回（只留一份；再換版時它被刪）
├── home-new/                 已裝、還沒換過去的新版（aos9-switch install 裝在這，換版時改名；平常沒有）
├── run/<kernel>/             只放各 kernel 的根（main、alt、user…），別的都不放這裡
├── conf/<kernel>.env         kernel 的 env（一份起一個 kernel；12-14 起沒有就不起，main 也一樣）
├── conf/<kernel>/<範本>       成員範本，旁邊 <範本>.from、<範本>.hire、一份舊的 <範本>.old-last
├── persist/ scratch/ mnt/    其他不動
```

換版腳本 `switch-<YYYYMMDD-HHMMSS>.sh` 與它的 `.log` 不在 `~/aos9` 裡：在 `/tmp/aos9-switch/`（夾的權限 700；12-14 起，重開機就沒了）。

沒有 pid 檔：`aos9-up`、`aos9-down`、`aos9-status`、`aos9-switch` 從命令列認 kernel——`/proc/<pid>/cmdline` 最後兩個是 `<某份 home>/bin/kernel` 與那個根（完全相同，或真路徑相同），不是只要命令列裡帶著根的路徑就算（`run/main` 不會配到 `run/main2`，也不會配到命令列裡只是提到它的別的行程）。kernel 的根依規範只放 aos 的東西（請求規範第 9 條；kernel 第 26 條名單與狀態放 `K/kernel/`），所以 pid 不放進根裡，乾脆不記。

| 東西 | 12-12 以前（最舊） | 12-13 白天～晚上（src-var） | 12-13 晚起（conf） |
|---|---|---|---|
| kernel 的 env | `run/<k>.env` | `src/<k>.env` | `conf/<k>.env` |
| kernel 的 pid | `run/<k>.pid` | `var/<k>.pid` | 不記（從命令列認） |
| 成員範本（main 的） | `run/src/<名>`＋`.from`／`.hire` | `src/main/<名>` | `conf/main/<名>` |
| 成員範本（其他 kernel） | `run/src-<k>/<名>` | `src/<k>/<名>` | `conf/<k>/<名>` |
| 範本的舊副本 | `run/src*/<名>.old-<時間>`（每次多一份） | 搬過去的照原名留著；之後只留一份 `<名>.old-last` | 同左 |
| 換版腳本與 log | `run/switch-<MMDD><字母>.sh／.log` | `var/log/switch-<YYYYMMDD-HHMMSS>.sh／.log` | 12-13 晚～12-14：`persist/company/switch/`；12-14 起：`/tmp/aos9-switch/`（以前的照原名搬進來，不搬回去；重開機就清掉） |
| 舊版本夾 | `home-<日期>`、`b`、`c`、`d`… | 其他的搬進 `var/old-homes/` | 只有 `home-<日期>`、`home-backup`、`home-new`；`var/old-homes/` 那幾份換版時整夾刪掉（先列出）；別的 `home-*` 只列出、不刪 |

home 自己說它認哪種：`aos9-up` 裡有一行 `# layout: conf` 是 conf、`# layout: src-var` 是 src-var、都沒有是最舊。

**換版腳本自己搬排法**（`aos9-down` 之後、`aos9-up` 之前，`aos9-switch flip`）：把根搬成「要換到的那份 home」認的排法，往前往後都一樣：`<k>.env` 與範本夾搬到那個排法的位置（同一個 kernel 的範本在兩處都有就合併、名字不變）；`ROOT/src`、`ROOT/conf` 裡的其他檔跟著搬；**kernel 的名單與 agent 的 save.json 裡指到範本舊位置的路徑一起改**（下面）；`run/src`、`run/src-<k>` 是剛好指到那個 kernel 範本夾的連結（12-13 晚手做的相容連結）就拿掉；pid 檔：往 conf 搬就刪、往 src-var 搬放回 `var/`；換版腳本與 log（`run/switch-*`、`var/log/*`、`persist/company/switch/*`）一律照原名搬進 `/tmp/aos9-switch/`（跨檔案系統也行：`mv` 會先抄再刪；正在跑這次 flip 的那支腳本與它正在寫的 `.log` 若在舊夾裡就不搬、印一行說留著），搬完 `persist/company/switch`、`persist/company`、`persist` 是空的才收掉（`rmdir`，`--dry-run` 只列）；`var/old-homes/` 整夾刪掉（裡面只准有 `home-2*` 夾，先列出，`--dry-run` 只列）；根底下其他不是現在跑的、`home-backup`、`home-new` 的 `home-*`，一個一行列出、說明沒刪，不動；空了的 `var`、`src`／`conf` 收掉。**退回到最舊排法的 home 不做了**：要換到的那份沒有 `# layout:` 那行就拒絕、退 2、什麼都沒停（要用舊版就裝一份新一點的 commit 再換）。

**名單裡的路徑**（12-13 第一次換版出的事：範本搬走了，`run/*/kernel/registry.json` 的 `target` 還指著 `run/src/…`，kernel 起不回成員，全記成 stopped）：搬完之後，`run/` 底下每個 kernel 的根裡（往下每一層，agent 當 kernel 的 `procs/<x>/kernel/registry.json` 也算）每份 `registry.json` 的 `target`、`cwd`、`ns`，與每份 `agent/save.json` 的 `tools`、`hooks`、`llm`、`cwd_set`，凡是在範本舊位置（`run/src`、`run/src-<k>`、`ROOT/src/<k>`、`ROOT/conf/<k>`，連真路徑寫法）底下的，改成新位置——只在新位置真的有東西時才改。save.json 一定要改：kernel 重起 agent 時 save.json 蓋過原始碼夾的預設，工具與鉤子的路徑是照範本路徑記的。`history` 等其他欄位不動。原檔先照它在 ROOT 底下的路徑留一份在 `ROOT/.switch-undo-<pid>/`（不寫進 kernel 或 agent 的夾；要刪的東西也先移進這裡），全部成了、驗過才整夾刪，失敗就從這裡放回。改了什麼一行一行印出來（`--dry-run` 印 `would change …`）。名單以外記著路徑的地方查過：`.hire`（`home`、`job`、`root`、`under`、`boss`、`cwd`、`notes`，沒有範本路徑）、`.from`（只有 src 名與筆記路徑）、`conf/<k>.env`（`CLAUDE_CONFIG_DIR`）、proc 根裡的連結（`eca/.exec`、`agent/mail/.exec` 指 home 的真路徑，起來時重做）都不用改；log 與 `eca/steps/events.jsonl` 是過去的紀錄，不改。

**搬完自己驗**（後置檢查，`flip` 與 `migrate` 都做）：`run/` 底下只剩 kernel 的根；每份名單的每個 `exec` 成員，`target` 在、是有 `.exec` 的夾（或可執行檔）、不經過 `run/` 底下不是 kernel 根的東西；每份 save.json 裡在根底下的工具與鉤子路徑都在；那個排法沒有的夾（conf 時 `src`、`var`；src-var 時 `conf`）都不在。有一項不對就印 `error: aos9-switch: check after the moves: …`、整個放回、退 1，換版腳本照舊把原來那版起回來。

**換版前就拒絕**（退 2，什麼都沒停、沒寫）：`run/` 底下有既不是 kernel 根、也不是以前排法的東西（例如 `run/README`），或 `var/` 裡有 pid 檔、`log/`、`old-homes/home-2*` 以外的東西（搬完會留在那個排法沒有的地方）；`run/src`、`run/src-<k>` 不是剛好指到那個 kernel 範本夾的連結（指到別處、是檔案）。`aos9-switch migrate` 也能單獨搬（kernel 全停；`home` 指的是 conf 或 src-var 那版才准，搬成它認的排法）。

**一個 proc 沒在換版時起回來**（例如記 stopped 的），它根裡用 home 真路徑做的連結（`eca/.exec`、`agent/mail/.exec`，kernel 起 proc 時照它自己所在的真路徑做）會指到改了名的舊夾，到它下次起來之前寄給它的信會失敗；換版腳本最後列出 `run/` 底下這種指到不存在的 home 的連結（最多 20 條）。跑著被停、又被叫醒的都會重做，不受影響。`aos9-hire` 記在 `.hire` 的職務檔路徑若在某個 home 裡（例如 `home-20261212e/lib/aos9/hire/job-dev-lead.md`），重做範本時改從要抄的那份 home 的同一相對路徑讀；新雇的則記成經 `ROOT/home` 的路徑。

## 換版：aos9-switch

12-12 發佈帽子的第一件活（`~/aos9/persist/company/handbook/hats/release.md`「現在的做法」第 1～5 步）：把換版寫成一支腳本，一步一步分開做，`--help` 有全文。根 `ROOT`（`AOS9_ROOT` 或 `--root`，預設 `~/aos9`）、run 夾（`AOS9_RUN`／`--run`，預設 `ROOT/run`）、repo（`AOS9_REPO`／`--repo`，預設這支所在的 repo）、暫存夾 TMP（`AOS9_TMP`／`--tmp`，預設 `/tmp`；換版腳本與 log 放 `TMP/aos9-switch/`，測試指到自己的暫存夾）都換得掉；`--dry-run` 只說會做什麼，什麼都不寫、不起。

```sh
aos9-switch install [--commit C] [--notes 路徑]     # git archive C（預設 HEAD）的 proto9 到暫存夾，跑它的 install --commit <雜湊> 裝成 ROOT/home-new，再查一次（bin/aos9-up、aos9-down、kernel、aos、doc/installed-from）；裝壞或查不過就把它拿掉、退 1；home-new 已經在（裝了還沒換）就拒絕、退 1
aos9-switch mark <範本夾> <src 名> [<筆記路徑>]      # 每份範本只做一次：在 ROOT/conf/<kernel>/<名> 旁邊寫 <名>.from（home 還是 src-var 那版時寫在 ROOT/src/…）
aos9-switch templates [--from-home 夾]              # 照每個 .from 從 夾/src/<src 名>（預設 ROOT/home）重抄範本，被換掉的那份留成 <名>.old-last（只留一份）；新抄的跟現有一樣就不動；有 .exec 卻沒 .from 的範本夾印 error、退 1；旁邊有 .hire 的（aos9-hire 起的員工）改叫 夾 的 aos9-hire remake 照記錄重做（hire/README.md），做不了就原樣留著、印一行 warning
aos9-switch restart [--write|--go]                  # 換到 home-new 的分離腳本（停 → flip new → 起 → 查成員）：預設只印出來；--write 寫成 /tmp/aos9-switch/switch-<YYYYMMDD-HHMMSS>.sh；--go 寫好並用 setsid 分離啟動，輸出進同名 .log
aos9-switch back [--write|--go] [--no-templates]    # 退回 home-backup：先 templates --from-home ROOT/home-backup，再同一套腳本（停 → flip back → 起）；兩份對調名字
aos9-switch all [--commit C] [--write|--go]          # install → templates（從 home-new）→ restart
aos9-switch migrate                                 # 只搬排法、不換版（kernel 全停；搬成 home 那版認的排法）
aos9-switch flip new|back                           # 換版腳本在停與起之間叫的那一步（kernel 要全停）：搬排法、改名單路徑、改名、換連結、後置檢查；失敗就全部放回原樣
```

**各步實際做的事**（kernel 都停了以後，`flip`；每一步記下來，任何一步失敗就倒著全部放回去，連結也指回原來那份，換版腳本接著把原來那版照原樣起回來；放不回去〔退 3〕就什麼都不起，log 裡每一步都列著）：

- **換版（restart／all，flip new）**：① 搬成 home-new 認的排法（上一節，含名單路徑；舊版本夾刪）② 有 `home-backup` 就先移到 `ROOT/.switch-undo-<pid>/`（還能放回；這是輪替本身：排法只有 home、home-日期、home-backup）③ 現在跑的 `home-<日期>` → `home-backup` ④ `home-new` → `home-<它裝的那天>` ⑤ `home` 指過去 ⑥ 後置檢查 ⑦ 都成了才把 `.switch-undo-<pid>` 整夾刪掉（兩版前的 home、pid 檔、`var/old-homes`，每個印一行 `deleted …`；名單的留底）。
- **同一天換第二次**：③ 先把現在的 `home-<今天>` 改成 `home-backup`，名字空出來，④ 新的照樣叫 `home-<今天>`。不再有 b、c。
- **退回（back，flip back）**：兩份對調：現在的先改成暫名 `.home-swap-<pid>`、`home-backup` → `home-<它裝的那天>`、暫名 → `home-backup`、`home` 指過去；排法搬成 home-backup 認的（conf → src-var：`conf/` 搬回 `src/`、名單改回 `src/<k>/…`；相容連結不再做；pid 檔由那版的 `aos9-up` 自己寫；換版 log 也放 `/tmp/aos9-switch/`，舊夾的照樣搬過去）。兩份同一天裝的也一樣（名字互換）。再下一次 `back` 就是往前換回來。要換到的名字被別的夾佔著（不是現在跑的那份）→ 寫腳本前就拒絕、退 2，什麼都沒停。退回前先照 `home-backup` 重抄範本（`--no-templates` 不抄），範本跟著版本走。
- **退回到最舊排法的那版**：不做了（上一節），拒絕、退 2。

- **範本怎麼記**：成員範本（12-12 在 `run/src/main`、`run/src-alt/main`、`run/src-user/main`、`run/src/repo-aos`，12-13 在 `src/main/main`…、12-13 晚起在 `conf/main/main`、`conf/alt/main`、`conf/user/main`、`conf/main/repo-aos`）是從 `home/src/<某夾>` 抄來再改幾處的。12-12 實際 diff 過，只差三種：`notes_path` 與 `agent/system.md` 那行「Your notes: …」換成各自的筆記路徑；`agent/llm` 第一個字與所有連結改成經 `ROOT/home` 的絕對路徑（換連結時跟著走）。所以每份範本旁邊放一個小檔 `<範本夾>.from`（兩行：`from <src 名>`、`notes <筆記路徑>`，沒有筆記就只有第一行），`templates` 掃 `ROOT/conf/*/*.from`（還沒搬的樹也掃 `ROOT/src/*/*.from`、`RUN/src*/*.from`），不寫死名單。小檔放旁邊、不放範本夾裡面：舊的那份改名後不會被當成範本再抄一次，也不在 agent 的原始碼夾裡多放東西。
- **換版前對每份成員範本 `mark` 一次**（提案第 9 節：12-12 一份都沒做）。`templates` 只認 `.from`，沒 mark 的範本**不會被重抄**，新版的 system、工具清單、擴充清單都不會進到它。為了不默默跳過：範本夾所在的那層（`ROOT/conf/<kernel>/`）裡的 `<名>` 有 `.exec`（能被 kernel exec 起的原始碼夾）卻沒有旁邊的 `<名>.from`，`templates` 對它印一行 `error: aos9-switch: <範本夾> has no <範本夾>.from: not copied again …; mark it once: aos9-switch mark <範本夾> <src> [<notes>]`、不動它，有 mark 的照抄，最後退 1；所以 `all` 會在重起前停下（`templates failed; nothing restarted`），新 home 留著。舊的那份（`<名>.old-*`）與抄到一半的（`<名>.new-*`）不算。一份都沒 mark、也沒有像範本的夾時只說一行 `no template is marked`、退 0。12-12 家機的四份，照 release.md 與 `wf/ws/eca-aos/notes.md` 是（`<src>`／筆記）：`run/src/main`（`eca-claude`／`wf/ws/main/notes.md`）、`run/src/alt` 或 `run/src-alt/main`（`eca-claude`／`wf/ws/alt/notes.md`，兩處文件寫的不一樣，mark 前 `ls` 對一下）、`run/src-user/main`（`human`）、`run/src/repo-aos`（`kernel`）；由 main/main 照董事長的話做，這一頁不替它做。
- **重抄時**：整夾 `cp -a`，指進那份 home 的連結與 llm 路徑改經 `ROOT/home`，給了筆記就改 `notes_path` 與那一行；連結在那份 home 裡找不到東西就印 warning；跟現有的一樣就丟掉新抄的、什麼都不動；不一樣才換上去，被換掉的那份成為 `<名>.old-last`（前一份 `.old-last` 這時刪掉；12-13 以前留的 `.old-<時間>` 不動），並印出差在哪（`diff -r`）。
- **重起腳本**：寫在 `/tmp/aos9-switch/switch-<YYYYMMDD-HHMMSS>.sh`（夾的權限 700；那個名字是連結、或不是自己的夾就拒絕、退 1；重開機就沒了，所以啟動與退回那兩行一定印在畫面上）：清掉 `AOS_HOME` 以外的 `AOS_*`、`cd /`、`sleep 3`，用現在的版本 `aos9-down`，`aos9-switch flip new`（或 `back`；上面「各步實際做的事」；失敗就全部放回、照舊的起回來），`aos9-up`，最後列每個 kernel 與往下一層每個成員 kernel 的 `kernel ls -l`（還在 sleeping 的最多等 30 秒）與 `run/` 底下指到不存在 home 的連結；有成員不是 running（也不是只 add 的）就印 `error: NOT RUNNING after the switch, under <kernel>:` 與那幾行，最後再印一行 `error: the switch is done, but not every member is running …`。印出啟動那一行與退回那一行（退回＝`aos9-switch back --go`）。**沒給 `--go` 不停任何東西。** 開頭兩行 `now: ROOT/home -> <現在的版> (commit …, dirty …, installed …)`、`to:  home-new (…), named home-<日期> when switched to; <現在的版> becomes home-backup` 照兩份 home 的 `doc/installed-from` 說各是哪一版（12-12 以前裝的沒有這檔，說 `commit not known`）；腳本換好連結後把新版的 `doc/installed-from` 縮排印進 log。腳本的退出碼：換成了、`aos9-up` 退 0、每個成員都 running 才是 0。
- **寫腳本之前先看有沒有停不掉的行程**（`restart`、`back`、`all` 的 `--write`／`--go` 與只印都做，只讀；p9ft 掛載不算，見下一條）：命令列或環境變數 `AOS_PROC_SELF` 帶著 `run/` 底下某個 kernel 根、又不是 kernel 本身（`<home>/bin/kernel <根>`）、不是那些根底下 agent 的 eca 畫面（`tmux -L aos-eca-…`，命令列帶著根）、也不在它們底下跑的行程，一個一行列出（pid、命令列前 100 字），一律不殺：`aos9-down` 停不掉它們，會退 1，換版腳本就停在「stopped, not switched」。`--go` 碰到就拒絕、退 1、什麼都沒寫、什麼都沒停，叫人先停掉它們；沒有硬跑的旗標（硬跑也只是把 kernel 白停一次）。flip 自己在 kernel 停了之後還會再查一次，還有那種行程就不搬、照舊起回來。
- **p9ft 掛載換版工具自己卸、自己掛回**（12-14，使用者：「讓換版工具自己處理掛載」，原話第 652 段）：命令列是 p9ft、`--root` 在 `run/` 底下某個 kernel 的根（或根底下的 proc）、那隻 p9ft 旁邊有 `p9ft.sh` 的行程算一個掛載（同一個掛載點的兩隻行程，p9ft 與它的看門行程，算一個；可以同時好幾個）。寫腳本之前每個印一行：pid、`--root`、之後掛回用的整行指令（`--dry-run` 與只印也印，什麼都不做），不再因為它們拒絕 `--go`；別的殘留行程照舊拒絕（旁邊沒有 `p9ft.sh` 的 p9ft 也算別的）。換版腳本在 `aos9-down` 之前用那隻 p9ft 同一個夾的 `p9ft.sh down` 卸（`P9FT_MNT=<掛載點>`），kernel 起回來之後——換成了、或 flip 失敗把原來那版起回來——照原來的選項 `p9ft.sh up` 掛回去。
  - **卸不掉**：已經卸掉的掛回去，印一行 `error: aos9-switch: cannot unmount the p9ft mount <掛載點> (…): nothing stopped, nothing switched; unmount it yourself (…), then run the switch again: …`，什麼都沒停、退 1。有殼的工作夾在掛載點裡時 p9ft 自己會改用 lazy unmount 卸掉（`p9ft.sh down` 本來就這樣），所以這種不擋；那個殼之後要重新 `cd` 一次。
  - **掛不回去**：印 `error: aos9-switch: cannot mount the p9ft mount <掛載點> again (…); mount it yourself: <整行指令>`，腳本最後退 1（跟成員 NOT RUNNING 同一級），換版本身不倒回。
  - **什麼都沒起回來**（`aos9-down` 沒停乾淨、flip 放不回去）：不掛，每個印一行 `… is not mounted again …; once they are up, mount it yourself: <整行指令>`，之後自己貼。
  - 不讀那隻 p9ft 的環境變數：掛載點在命令列上，`P9FT_MNT`（`p9ft.sh` 只讀這一個）從它來。程式在 `aos9-switch-p9ft`（跟 `aos9-switch` 同一夾，從 repo 跑，不裝進 home）。`migrate`、單獨的 `aos9-down` 不管掛載（掛著時照舊會被擋、列出來）。
- **退路**：換版時現在跑的那份變成 `home-backup`，只留這一份；退回就是照印出的那行 `aos9-switch back --go`（先照 `home-backup` 重抄範本，再停、對調名字、換連結、起）。要裝回某個舊 commit 也行（`install --commit <舊的>` 裝成 `home-new` 再 `restart`）；12-12 以前的 commit 的 install 不認 `--commit`、也不寫 `doc/installed-from`，`aos9-switch` 看它的 usage 沒有 `--commit HASH` 就不給、裝完自己補寫這檔（這條路沒有測）；那種舊版的 `aos9-up` 沒有 `# layout:` 那行，換過去會被拒絕（上一節）。
- **沒停乾淨就停下**（董事長 12-12 第 441 段「都按照推薦。」，推薦是「`aos9-down` 沒停乾淨就停下不換」）：`aos9-down` 退非 0（它列出還活著的行程）時，重起腳本停在那裡：不換連結、新版舊版都不起，印一行 `error: aos9-down did not stop everything …`（連結現在指哪），下面幾行寫怎麼收拾（自己停掉它列的、再跑 `aos9-down` 到退 0；然後 `aos9-up` 起回原來那版，或再跑一次 `restart <新版> --go`），退 1。不把舊版自動起回來：沒停掉的還在跑，旁邊再起 kernel 可能同一隻 agent 跑兩份；停掉的都記成 sleeping，人看過之後一次 `aos9-up` 就全回來。代價：這段期間兩個祕書都停著，要人從普通的殼看 log。這時什麼都還沒搬、沒改名。

`proto9/install/test-switch.sh`（另跑）：自己做一個暫存 git repo（兩個 commit 加一個沒 commit 的改動）、在 `${INSTALL_TEST_SCRATCH:-~/.aos/scratch/install}/sw-<時間>-XXXX/a` 當假的 aos9 根，不碰 `~/aos9`：裝兩次取名往後排（第一份從 HEAD、第二份 `--commit HEAD~1`，各自的 `doc/installed-from` 記對 commit、`dirty no`）、只裝進 commit 的東西、`--dry-run` 的取名；直接從工作樹跑 install 記 `dirty yes`、從不是 git 的副本跑記 `unknown`；`mark`／`templates` 做出來的範本只差那三種、改過的地方留著、舊的那份留著且不被當範本；有 `.exec` 卻沒 `.from` 的範本：印 error、不動它、別的照抄、退 1，`all` 停在重起前，mark 之後就照抄；`--dry-run` 什麼都沒寫；用暫存根真的 `aos9-up` 起 kernel 與一個從範本起的成員（kernel 的夾不被當成沒 mark 的範本），`restart` 印出兩份 home 各是哪個 commit、印出與 `--write` 都沒停東西，`--go` 真的換到另一版（另一個 commit）、成員回來、`home/doc/installed-from` 與 log 是那一版的 commit，印出的退回那行再換回第一版、commit 也回來，最後 `aos9-down` 沒留行程；再用兩份假 home（`aos9-down` 退幾由一個小檔定）測 `aos9-down` 退 1 時重起腳本退 1、印 error、連結沒換、沒跑 `aos9-up`，退 0 時照舊換、起。12-12 跑 41 項 PASS、0 FAIL；同日加上退路（來源 commit、沒 mark 的範本）後 50 項 PASS、0 FAIL（約 20 秒，不連網、不叫模型；`test.sh` 149／0、`test-down.sh` 7／0）。12-12 晚加 aos9-hire 起的範本照 `.hire` 重做（不變回通用的）、重做不了原樣留著兩項：52／0。家機跑之前照 [qa 帽子](../../wf/company/hats/qa.md) 用拿掉 codex 的連結夾當 PATH、`LC_ALL=C`。

12-13（線 main-layout-1213，使用者：「~/aos9/run底下感覺有點亂，不該在那邊亂放東西吧。然後~/aos9/底下應該是home,home-20261213, home-backup這樣。」）`test-switch.sh` 改寫成新排法：`install` 裝到 `home-new`（第二次拒絕、裝壞的收掉）、範本在 `ROOT/src/<kernel>/`、`.old-last` 只留一份、`.hire` 的職務檔換位置；真的 kernel 同一天換兩次（`home-<今天>` → `home-backup`、`home-new` → `home-<今天>`）、`flip` 遇到 kernel 開著拒絕、換完 `run/` 底下的連結都指得到、`back` 對調；照家機 12-13 的樣子做一棵舊排法的樹（`home-20261212`、b…e、`run/*.env`、`run/src*`、`run/switch-1212*`），測從舊排法換過去、退回舊排法、再往前、同一天換第二次與退回；搬到一半失敗（第 3、第 16 個 move，與一次真的權限失敗）都整棵放回、連結指回、舊版起回來；單獨 `migrate`（拒絕的情況、`--delete-old-homes`、名字被占、`home` 指著 `home-backup`）；`aos9-up` 碰到舊排法拒絕。87／0（`test.sh` 155／0、`test-hire.sh` 90／0、`test-status.sh` 56／0、`test-space.sh` 30／0、`test-down.sh` 7／0）。

12-13 晚（線 main-switchfix-1213；董事長第 581、582 段與 coordinator 的範圍）：`src` 改叫 `conf`、拆掉 `var`、不用 pid 檔；換版時名單與 save.json 的路徑一起改（12-13 第一次換版後成員全停的原因）、搬完自己驗、成員沒起來換版腳本退 1、`--go` 前列出停不掉的行程。`test-switch.sh` 照四條路各測一次（最舊 → conf、src-var 加三條相容連結 → conf、conf → src-var、conf → conf），再加最舊 → src-var（12-13 那次的樣子；舊的 `aos9-switch` 在這項紅：名單還指 `run/src…`）、退回最舊拒絕、搬到一半失敗與後置檢查失敗都放回、成員沒 running 退 1、拒絕的情況、`migrate`、預檢（`--go` 拒絕；沒有硬跑的旗標）、多出來的 `home-*` 只列不刪、從命令列認 kernel（`run/main2`、只帶路徑的行程都不算）；第 7 節用真的 kernel：一棵 12-13 晚樣子的根（src-var 的 home、`ROOT/src`、`run/src` 連結、經它起的下一層 kernel 與成員）換到 conf 再退回 src-var，每次成員都真的 running、名單與 save.json 不再提舊位置。

12-14（換版自己處理 p9ft 掛載，原話第 651、652 段）：`proto9/install/test-switch-p9ft.sh`（另跑）在 `${INSTALL_TEST_SCRATCH:-~/.aos/scratch/install}/swp-<時間>-XXXX/` 做假根、假 home 與假的 `p9ft`／`p9ft.sh`（命令列跟真的一樣、一個掛載兩隻行程，`up`／`down` 可以設成失敗；不靠 FUSE）：寫腳本前印出來、不拒絕；`--dry-run` 與只印什麼都不做；別的殘留行程照舊拒絕；`--go` 真的換、換前卸換後照原樣掛回；卸不掉（什麼都沒停、已卸的掛回）、`aos9-down` 沒停乾淨（印出的指令貼了就掛回）、flip 失敗（舊版起回來後掛回）、掛不回去（退 1、照樣換了）、`back`、沒掛載時什麼都不說；那隻 p9ft 的環境變數不出現在任何輸出。19／0（`test-switch.sh` 106／0、`test.sh` 155／0）。另在暫存根上用真的 p9ft 手測過卸、掛回與有殼站在裡面（lazy 卸，殼的工作夾變成 Transport endpoint is not connected）。

12-14（換版紀錄改放 `/tmp/aos9-switch/`，原話第 659、660 段）：`proto9/install/test-switch-tmp.sh`（另跑）在 `${INSTALL_TEST_SCRATCH:-~/.aos/scratch/install}/swt-<時間>-XXXX/` 做假根與假 home，TMP 指到自己的暫存夾（不碰真的 `/tmp/aos9-switch/`）：腳本寫在 `TMP/aos9-switch/`、權限 700、啟動與退回那兩行印出來；`persist/company/switch/` 的舊檔照原名搬過去、三層空夾收掉；裡面還有別的（手冊、別的夾、連結）就不收；正在跑的那支腳本與它的 log 在舊夾裡就不搬；`back`、`migrate` 也搬；`TMP/aos9-switch` 是連結就拒絕；搬到一半失敗全部放回；TMP 在另一個檔案系統（`/dev/shm`）也搬得過去、放得回來。`test-switch.sh`、`test-switch-p9ft.sh` 改指 TMP 到自己的暫存夾。

## 還沒做的

- 第 6 步自己定的與留著的洞：[洞170起-第6步](../../thinking/2026-12/09/洞170起-第6步.md)（171 tmux 伺服器會留著、172 關機後由 `aos9-up` 叫回來、173 話裡有 `--` 要先加 `--`（第十五輪原型改成話照原樣收）、174 下屬拿到頂層的筆記路徑（第十五輪多裝 `src/eca-claude-sub`）、175 eca 的模型與權限旗標、176 畫面第一次要答信任、177 收信提醒的字）。
- ~~`iface/tool` 找不到 `tool_lib.py`（洞 162）~~：12-09 修了，照自己的位置先找 `../lib/checkers/`、再找 `../py/`。
- 真的 CLI（Claude Code、codex、pi）不在 `test.sh` 裡測；要測用原型的 `eca.sh`（在 repo 裡跑）。
- 12-10 起只裝 `iface-check`：`schema-check`、`iface-ls`、`iface-test` 與 `iface/tool` 照使用者第 342 段③甲進了 `proto9/archive/`，只有 schema-check 用的 proto8 `aos-directive` 也不再抄。
- ~~`src/llm/llm/conf.json` 寫的是裝的時候的絕對路徑，整棵搬走後這個示範模型會壞（洞 161）~~：第十五輪 llm kernel 照 0.3.2 第1條收相對路徑，出廠的改寫相對的，`test.sh` 4.10 測整棵複製到別處。
- 沒有「升級」：目的夾不是空的就拒絕；要換就整棵刪掉重裝（第12條允許整棵換掉）。
- 沒有 `--uninstall`、沒有裝進系統（`/usr/local`）的選項。
