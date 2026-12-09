aos 的安裝程式：把原型 `proto9/experiments/agent-1207` 那一套加上 `proto9/py` 的檢查器，照安裝佈局（`proto9/spec/aos/home.md` 0.2.0）複製成一棵 `$AOS_HOME`。

# proto9/install：安裝程式

← [proto9](../README.md)｜佈局：[spec/aos/home.md](../spec/aos/home.md)｜原型：[experiments/agent-1207](../experiments/agent-1207/README.md)｜洞：[洞160起-第十四輪-安裝](../../proto8/thinking/2026-12/08/洞160起-第十四輪-安裝.md)

12-08 第十四輪之二做的最小一版。12-08 一開始因為 `.gitignore` 的 `install/` 擋著，叫過 `proto9/installer/`；同一天使用者說「把repo的.gitignore改掉」，`.gitignore` 加了例外 `!proto9/install/`，改回 `proto9/install/`。`test.sh` 52 項 PASS、0 FAIL（約 15 秒，不連網）。12-09 第十四輪之三：接上 eca（`aos-mcp`、`eca-llm` 進 `bin/`，`src/eca` 範例）與 `AOS_USER`（假的殼設定測 `aos-user`），修掉洞 162（`iface/tool` 找得到 `lib/checkers/tool_lib.py`）；`test.sh` 增為 62 項 PASS、0 FAIL。`proto9/home` 那兩條連結同一天拿掉了（[home/README](../home/README.md)），要一個 `$AOS_HOME` 就用這支裝。

## 怎麼裝

```sh
proto9/install/install ~/某個新夾      # 目的夾要不存在或是空的；不是空的就退 2、什麼都不動（舊的自己刪掉再裝）
export AOS_HOME=~/某個新夾              # 絕對路徑、不能有空白（home.md 第1條）
export PATH=$AOS_HOME/bin:$PATH
```

這兩行寫進自己的殼設定（例如 `~/.bashrc`）；安裝程式不碰殼設定，裝完只把這兩行印出來。人腦 B 起來以後（下面「怎麼起」），再在殼設定加 `export AOS_USER=<K>/kernel/procs/<B>`（使用者專區檔頭：絕對路徑，跟 AOS_HOME 一樣設在殼設定裡），之後 `aos-user <子指令>` 就是對 B 叫 `user <子指令>`。B 的位置要起了才知道、kernel 換了會變（洞 169）。

全部用**複製**的；樹裡的連結都是相對的、只指向樹裡面，裝完把 repo 拿掉也能跑。裝完整棵去掉別人的寫入權（`chmod -R go-w`），也先把 Python 模組編好（不然第一次跑會在 `lib/` 寫 `__pycache__`，違反第12條）。**不要裝到 `~/aos-home`**（那是使用者正在用的舊 aos）。

## 裝出來的樹

```
$AOS_HOME/
├── bin/       人會打的指令，全是連到 lib/ 的相對連結：
│              kernel aoscall layout-check llm-kernel user-brain aos-user aos-mcp eca-llm
│              schema-check iface-check iface-ls iface-test（檢查器）aos-directive（有的話）
├── lib/
│   ├── agent-1207/   原型的程式與 Python 模組，維持原本的相對位置（agent-src、timerproc、mail-exec、
│   │                 fake-llm、eca-llm、aos-mcp、builtin/、llm/litellm、*.py；不含 tests、docs、run.sh、real.sh、eca.sh、defs、tools）
│   └── checkers/     proto9/py 的 schema-check、iface-check、iface-ls、iface-test、iface_lib.py、tool_lib.py、
│                     proto8 編出來的 aos-directive（有的話）
├── src/
│   ├── alice/        原型的 defs/alice（範例 agent 原始碼夾；.exec、工具、hook 的連結改指到樹裡）
│   ├── eca/          原型的 defs/eca（eca 的範例：llm 是樹裡的 eca-llm claude --model haiku）
│   └── llm/          llm kernel 的原始碼夾：.exec → llm-kernel、llm/conf.json（出廠只有示範的假模型 fake，沒有金鑰）
├── tool/demo/        原型的 tools/（echo、fail、notool、add/、sleep/）
├── iface/            proto9/iface（tool、tools、tools-cases）
└── doc/              README.md（這一頁）、agent-1207.md（原型的 README）、home.md（佈局條文）
```

跑起來的東西（kernel 的根、agent 的本體、log）一律放在 `$AOS_HOME` 外面（第11條），例如 `~/.aos/`。

## 怎麼起 kernel 與一隻 agent

```sh
mkdir -p ~/.aos/run && K=~/.aos/run/K
kernel $K &                                            # 起一個 kernel
aoscall $K kernel exec $AOS_HOME/src/alice             # 印 alice
aoscall $K/kernel/procs/alice agent ask 'use add {"a": 2, "b": 3}'   # tool results: 5（假模型）
aoscall $K kernel exec $AOS_HOME/src/llm               # 起 llm kernel（印它的名字）；llm models 會列出 fake
aoscall $K kernel exec $AOS_HOME/bin/user-brain        # 起人腦 B；AOS_USER=$K/kernel/procs/<它> aos-user ls
aoscall $K kernel exec $AOS_HOME/src/eca              # 一隻 eca（要裝好、登入好的 Claude Code；換 CLI：agent llm set $AOS_HOME/bin/eca-llm codex --model …）
aoscall $K/kernel/procs/eca eca open                   # 開畫面，最後一行是名字：tmux attach -t <名字>
aoscall $K kernel kill alice; kill %1                  # 停
```

`aos-mcp`：一支 stdio 的 MCP 伺服器，`aos-mcp <agent 的根>`（或 env `AOS_AGENT_SELF`）列那隻 agent 的工具、叫它的工具；eca 的 `eca-llm` 每次叫 CLI 時自己接上它，別的 MCP client 也可以接。

要接真模型、加自己的模型：把 `src/llm` 整夾複製到 `$AOS_HOME` 外面再改 `llm/conf.json`（金鑰檔也放外面，第13條）；或照原型 README 用 `agent llm set $AOS_HOME/lib/agent-1207/llm/litellm --model …`。

## 驗收

`proto9/install/test.sh > out.txt 2>&1`：裝到 `~/.aos/scratch/install/test-<時間>-XXXX/home`（不刪）→ 照 home.md 對各夾、`bin/` 只有指令、連結不出樹、沒有金鑰、樹裡沒有 repo 的路徑 → `AOS_HOME` 指過去、只用裝出來的那一份起 kernel、alice、llm kernel、user-brain，假模型問兩題 ；`$AOS_HOME/iface/tool`、`iface/tools` 量一支合的與一支不合的工具（洞 162）；暫存夾裡一份假的殼設定（`AOS_HOME`、`PATH`、`AOS_USER`）給一個乾淨的 bash 讀，`aos-user ls` 回 0；`bin/aos-mcp` 當 MCP 伺服器列 alice 的工具、叫 add；`src/eca` 起得來、`eca peek status`（不起 CLI、不叫模型）→ 停掉 → 比對整棵樹跑前跑後（路徑、型別、權限、大小、修改時間、連結）一樣（第12條）→ 確認沒留行程。最後一行 `TOTAL: N PASS, M FAIL`。不連網、不花額度；等待一律輪詢。

## 還沒做的

- ~~`iface/tool` 找不到 `tool_lib.py`（洞 162）~~：12-09 修了，照自己的位置先找 `../lib/checkers/`、再找 `../py/`。
- 真的 CLI（Claude Code、codex、pi）不在 `test.sh` 裡測；要測用原型的 `eca.sh`（在 repo 裡跑）。
- `aos-directive` 是 proto8 編出來的執行檔，有就複製、沒有就只印一句提醒（`schema-check` 的 `$ref`、`$env` 會改去 `PATH` 找）。
- `src/llm/llm/conf.json` 寫的是裝的時候的絕對路徑（conf.json 收絕對路徑）：整棵搬走後只有這個示範模型會壞（洞 161）。
- 沒有「升級」：目的夾不是空的就拒絕；要換就整棵刪掉重裝（第12條允許整棵換掉）。
- 沒有 `--uninstall`、沒有裝進系統（`/usr/local`）的選項。
