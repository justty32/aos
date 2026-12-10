proto9 的最小工具包：十支工具（時間、讀 JSON／md、看 index、寄信收信、讀文字檔、列夾、寫檔），每支照 tooldef 0.2.0 包成一個工具夾，只用 Python 標準庫。

# proto9/tool：最小工具包

← [proto9](../README.md)｜規格：[proto9接手proto8計劃-1209](../../thinking/2026-12/09/proto9接手proto8計劃-1209.md) 的 R2｜規範：[tooldef](../spec/aos/tooldef.md)、[mail](../spec/aos/mail.md)、[agent](../spec/aos/agent.md) 第17條、[安裝佈局](../spec/aos/home.md) 第3、5條

12-09 線 p9-tools-1209 做的（使用者第 225、238、245 段：用 proto8 現成那幾支包成新規範的工具夾，給 agent 讀的越短越好）。

## 有哪幾支

| 工具 | 做什麼 | 從哪來 |
|---|---|---|
| `now` | 現在的 UTC 時間；`{"local": true}` 印本機時間帶時區與星期 | proto8 `peek_now_time` 改名 |
| `json_get` | `檔#/指標` 那一格的值，一行 JSON；太大印 `[too big]`；也讀 .md（標題當鍵） | proto8 `json_get` |
| `json_ls` | 列 `檔#/指標` 底下的鍵或索引，一行一個；`long` 加型別大小、`depth` 往下幾層 | proto8 `json_ls` |
| `index_view` | 透過 index（`_index.json` 等）看一個夾或一格：一行「鍵 TAB 說明」 | proto8 `index_view` |
| `mail_send` | 寄信：`to`（對方 agent 的根，絕對路徑）或 `re`（回信箱裡還在的哪一封）；那封讀完不在了用 `to`＋`re_id`（那封的 id，mail 第7條的退路："re" 放進 -j 的 JSON；12-10 第 360 段）；`status`、`title`、`text`、`keep` | 新寫，接 `$AOS_AGENT_SELF agent mail send … -j` |
| `mail_ls` | 列自己的信（號碼、in/out、new/seen、status、對方、時間、標題）；`new`、`all`、`n`；空的印 `[no letters]` | 新寫，接 `agent mail ls` |
| `mail_show` | 看第 `n` 封；看完就沒，`keep` 留著 | 新寫，接 `agent mail show` |
| `read_file` | 原樣印一個文字檔；`start`（第幾行起）、`lines`（幾行）、`max_bytes`（預設 20000、最多 200000）；印不完最後一行 `[more] … next: "start": N` | 12-10 新寫（使用者第 359 段） |
| `list_dir` | 列一個夾：一行「名字 TAB file／folder／link／fifo… TAB 大小或連結指到哪」；`depth`（最多 10）、`offset`、`limit`（預設 200） | 12-10 新寫 |
| `write_file` | 寫檔，**只准寫在 cwd 底下**；`mode`：`new`（預設，已經有就不寫）、`replace`、`append`；缺的夾自己建 | 12-10 新寫 |

參數一律是 stdin 的一個 JSON 物件（tooldef 第2條），結果印 stdout；失敗印一行 `<工具>: error: <代號> <原因>`、退 1。相對路徑照 cwd 算（agent 叫工具時 cwd 是 agent 的，agent 第28條）。三支 mail 靠 env 的 `AOS_AGENT_SELF` 知道自己是哪隻（agent 第17條：agent 叫工具時會給），要那隻 agent 在跑（mail 第4條）。

## 夾裡有什麼

```
proto9/tool/
├── base/<工具>/     一支一夾：.exec（入口）＋ tooldef.json
├── lib/aostool/     共用的 Python 模組（.exec 往上找第一個有 lib/aostool/ 的夾）
│   ├── toolio.py    讀參數、照 tooldef.json 驗、印錯誤行（從 proto8 tool_io.py 刪減）
│   ├── jsondoc.py   讀 JSON／md 的一格、get、ls（proto8 是叫 C++ 的 aos-json，這裡照它的輸出改寫成 Python）
│   ├── index.py     index_view（從 proto8 index.py 抄，只改讀檔那幾處）；12-10 照 300 行上限拆出兩個：
│   │                indexmd.py（讀 md 的那幾支）、indexline.py（一項印成一行、解 $ref）
│   ├── mdpath.py、refpath.py   照抄 proto8，程式沒改；12-10 mdpath.py 把一行一行的小零件（圍欄、標題、清單、表格）拆到 mdblock.py
│   ├── fsguard.py   read_file、list_dir、write_file 共用：限時 15 秒、錯誤、種類名、找不到時指最近一個在的夾
│   ├── readfile.py、listdir.py、writefile.py   那三支的本體
│   ├── call.py      照基礎通用規範 0.3.0・呼叫第4條找（預設深的先）、叫一次、拆收尾（自己執行、.sock、.in/.out；長路徑走 /proc/self/fd）
│   └── mail.py      三支 mail 的參數 → `agent mail …` 的 argv
├── p9ft/            給人用的掛樹（見下面「給人用的：p9ft/ 掛樹」；不是 agent 的工具、不裝）
├── test.sh
└── test-files.sh    test.sh 第 4f 節（那三支），由 test.sh 讀進來跑
```

跟 proto8 那幾支不一樣的地方：參數只走 stdin（沒有旗標、`--help`）；錯誤行只印 stdout；沒有 `$AOS_WS`（相對路徑照 cwd）；上限只看參數（不看 `AOS_JSON_MAX_*`）；`json_get`／`json_ls` 不再叫 `aos-json`。不依賴原型、`proto9/py`、`proto9/iface`、proto8 的任何東西。

## 讀檔、列夾、寫檔三支（12-10，線 p9-tools-1210）

使用者 12-10 第 359 段答打雜工探路的三題：「1.補。2.不給。3.都不要步數上限。」——補這三支；**不給跑指令的工具、一輪不設步數上限**。

- **寫的範圍**：只准寫在 cwd 底下。agent 的工作夾就是它這個 proc 的 cwd（agent・執行中的本體第28條：proto8 的工作夾不搬，用 proc 的 cwd；工具在 proc 的 cwd 跑）。不比字串前綴：從 cwd 開夾的 fd 一段段往下走，每段 `O_NOFOLLOW`，遇到連結自己讀出指向、接回去再走，每一跳都檢查；`..` 退到 cwd 上面、絕對路徑不在 cwd 底下、連結指出去（相對、絕對、連結套連結、最後一段本身是連結）都擋。先空走一遍全過了才真的建夾寫檔，被擋的那次什麼都不留。另外**不寫進 agent 自己的本體夾**（`AOS_AGENT_SELF`）：沒給 `--cwd` 起的 agent，cwd 就是本體夾（kernel 第5條），那裡是它的狀態——這時寫檔一律回 `OwnBody`，叫它要一個工作夾。
- **讀與列的範圍不限**（使用者只限了寫）；只防卡住：碰檔案系統的事最多等 15 秒（FUSE 掛載不回、特殊檔），超過回 `TimedOut`；`read_file` 只開一般檔（fifo、裝置不開，所以不會等寫的人、不會讀 `/dev/zero` 讀不完）。
- **錯誤**（一行 `<工具>: error: <代號> <原因>`、退 1；原因都說下一步怎麼做）：`FileMissing`（指最近一個在的夾叫它 list_dir）、`IsFolder`（讀檔給了夾 → 叫它用 list_dir）、`NotAFolder`（列夾給了檔 → 叫它用 read_file）、`NotText`（前 8192 bytes 有 NUL）、`NotAFile`（fifo 等）、`StartPastEnd`（說檔有幾行）、`NoPermission`、`TimedOut`；寫檔另有 `OutsideCwd`、`LinkOutside`、`LinkLoop`、`OwnBody`、`Exists`（叫它改 `replace` 或 `append`）、`HardLinked`（append 到有別的硬連結的檔；`replace` 是寫新檔再 rename，不改到別處那份）。不是合法 UTF-8 的照印、壞 byte 換 U+FFFD、多一行 `[note]`。

## 怎麼加進一隻 agent

兩種都行（agent 第17條、agent・原始碼第4條）：

```sh
aoscall X agent tools add "$(realpath proto9/tool/base/now)"     # 跑著的 agent，一支一支加（只收絕對路徑）
ln -s /…/tool/base/now S/agent/tools/now                         # 寫進原始碼夾，起來就有
```

裝進 `$AOS_HOME` 時（安裝佈局第3、5條）：`base/` → `$AOS_HOME/tool/base/`、`lib/aostool/` → `$AOS_HOME/lib/aostool/`。工具會往上找到 `$AOS_HOME/lib/aostool/`，搬到哪都不用改程式。

## 怎麼測

```sh
P=~/.aos/scratch/<線名>/src; mkdir -p "$P"
git archive HEAD proto9/experiments/agent-1207 | tar -x -C "$P"      # 原型的乾淨複本（不要用別人正在改的工作樹）
proto9/tool/test.sh "$P/proto9/experiments/agent-1207" proto9/tool ~/.aos/scratch/<線名> > out.txt 2>&1
```

第一個參數是原型夾（要有 `kernel`、`aoscall`、`agent-src`、`fake-llm`）；第二個是工具包（預設＝腳本所在的夾）；第三個是暫存放哪（預設 `~/.aos/scratch/tool`，留著不刪）。不連網、用假模型；整支 300 秒上限；只收自己起的 kernel。最後一行 `TOTAL: N PASS, M FAIL`。

它做的：把工具包抄到暫存夾、從那份跑（確認不指回 repo）；十個 tooldef.json 的格式；每支直接跑（含錯誤）；照安裝佈局擺一次看找不找得到 lib；起一個 kernel 和兩隻 agent（根基故意超過 108 bytes），一隻用原始碼夾的 `agent/tools/`、一隻用 `tools add`，`tools ls -j`、每支 `tools call`、假模型叫 `now`／`json_get`／`mail_send`、兩隻互寄信回信；第 4f 節（`test-files.sh`）是讀檔、列夾、寫檔三支：每種讀法與錯誤、寫檔被擋的每一種逃法（並確認外面什麼都沒多）、限時、經 alice／bob／假模型叫；最後沒留行程、工具包那份沒被寫東西。12-10 加三支後在 `6b709ddc9` 的原型複本上跑：189 PASS、0 FAIL（第 4f 節 67 項）。12-09 在 `964a23cea` 的原型複本上跑：91 PASS、0 FAIL，約 3 秒；第十五輪加 2.9～2.14 與 4.33～4.37 後在 `b65c826a9` 的原型複本上跑：113 PASS、0 FAIL。

## 給人用的：`aoscall` 介面（12-09，使用者第 282、283 段）

在終端機直接打 `aoscall`（不帶參數）會進一個**還是 zsh** 的介面，像 ssh 進去一樣；`exit` 或 Ctrl-D 出來。目標＝現在所在的資料夾，`cd` 到哪目標就跟到哪，提示字前面多一段 `[aos <最後兩層>]`。

```sh
cd ~/aos9/run/main/kernel/procs/eca-claude   # 一隻跑著的 agent 的根（aos9-up 起的 eca）
aoscall                                # 進去
agent say "hello world"                # = aoscall $PWD agent say "hello world"
agent <Tab>                            # 列出 say ask chat … mail
ls; git status; cd ..                  # 平常的指令照舊
exit
```

- **你的 zsh 設定照樣讀**：alias、提示字、外掛、歷史都在（暫時換一個 `ZDOTDIR`，裡面先讀你原本的再加我們的；你的 `~/.zshrc` 沒被改，暫時夾一進去就刪掉）。
- **zsh 不認得的第一個字**：這個資料夾的 aos 那邊有這個入口（底下有這個名字，或跑著的 agent 的用法裡有這個字）才整行轉給 `aoscall $PWD …`，引號、stdin、管線、返回碼都原樣；沒有就交回你原本的 `command_not_found_handler`（Ubuntu 的 command-not-found 也照舊），都沒有就是平常的 `zsh: command not found`。資料夾本身是一支 `.exec`（或問不到用法）時照轉，失敗會多印一行 `aoscall: "X" is not a command; the line went to the aos target …`。
- **Tab**：第一個字多補這個資料夾的入口；入口後面補它下一層（資料夾底下的名字，加上跑著的 agent 用法裡的字）。沒在跑的 agent 補不出 `say`、`ask`（子指令只有跑著的 agent 自己知道）。
- **同名誰贏**：預設真的指令贏（資料夾裡有 `ls` 也還是平常的 `ls`）。在介面裡打 `AOSCALL_PREFER=target`，下一行起這個資料夾的入口贏（zsh 內建指令、`cd`、`exit` 這些永遠不蓋）；改回 `AOSCALL_PREFER=command` 或 `unset AOSCALL_PREFER` 就回來。要每次都是 target 就在 `~/.zshrc` 寫 `export AOSCALL_PREFER=target`：名字不帶 `AOS_` 前綴（12-09 使用者第 287 段改名，原名 `AOS_CALL_PREFER` 不再認），export 了測試也照跑。
- 在介面裡再打一次 `aoscall`：不會再進一層，印一行 `already inside`。不是在終端機上（腳本、管線、`< /dev/null`）不帶參數：照舊印用法、退 2。沒裝 zsh：印 `zsh not found`、退 127。
- 程式在原型夾（`aoscall`、`aoscallsh.py`、`aoscall-shell.zsh`，安裝後在 `$AOS_HOME/lib/agent-1207/`）；測試 `proto9/experiments/agent-1207/tests/shell.sh`（自己一支，單獨跑得動；`run.sh` 第 23 節也跑它、數字算進總數；要 zsh，不用終端機）。不支援 bash；powerlevel10k 的 instant prompt 這類自己管提示字的沒專門測過。

## 給人用的：`p9ft/` 掛樹（12-09，使用者第 317～332 段；12-10 第 354 段修）

`p9ft/` 把一個 kernel 底下的 proc 掛成一棵唯讀的資料夾樹（FUSE），用普通的 `cd`、`ls` 逛。給人用的，不包 tooldef，安裝程式也不裝；只用 Python 標準庫，要有 `/dev/fuse` 與 `fusermount3`。

```sh
P=~/repo/aos/proto9/tool/p9ft
$P/p9ft.sh up                        # 掛 ~/aos9/run/main 到 ~/.aos/scratch/p9ft/mnt；夾 normals（不篩）、agents（只留 agent）
cd ~/.aos/scratch/p9ft/mnt/have=agent,nohave=kernel   # 規則當夾名，逗號寫法不用引號
cd @real                             # 節點夾裡：@real 過去就是真的本體（在那寫就是真的寫）；@state 是唯讀副本
$P/p9ft.sh down
```

卡住時：`fusermount3 -u ~/.aos/scratch/p9ft/mnt`（有殼站在裡面加 `-z`）。測試 `p9ft/test.sh` 單獨跑，起暫存 kernel、假模型，107 PASS、0 FAIL，約 20 秒；`proto9/tool/test.sh` 最後也會叫它，數字分開印、不進前面的 113；沒有 `/dev/fuse` 或 `fusermount3` 的機器印 `SKIP` 退 0。全部用法（選項、`view` 換頂層夾、快取、殘留的掛載）見 [`p9ft/README.md`](p9ft/README.md)。

## 還沒做的

- ~~沒過 `iface-check`~~：12-09 已有 `proto9/iface/tooldef`，`test.sh` 第 2 節用 `iface-check` 拿它量（2.4～2.14）。

## 12-09 第十五輪改的

- 安裝程式已經裝它（`proto9/install/install`：`base/` → `$AOS_HOME/tool/base/`、`lib/aostool/` → `$AOS_HOME/lib/aostool/`，接手計劃第 6 步）。
- `call.py` 原本只連 `X/.sock`、不往下找；改成照基礎通用規範 0.3.0・呼叫第4條找：預設從深的開始、只走單純的名字、叫不動的普通檔最後才算、`X/.aosm` 寫 `"lookup": "shallow"` 的改回淺的先。所以三支 mail 叫 `X agent mail …` 時，X 跑著的話由 `X/agent/mail/.exec`（mail 第4條那支）接、它再轉給 X；X 停著時那支會說 X 沒在跑（exit 1，它的英文原樣印出）；什麼都沒有才是 `AgentDown`。長出來的領域（例如 `X/llm/call`）也叫得到（`test.sh` 4.33～4.37）。
- `test.sh` 第 2 節加 tooldef 0.3.0 那幾句（2.9～2.14：name 只收英數與 `_-`、1～64 字；description 可以空；沒有執行權的純文字檔不算；`X tooldef` 只讀 stdout），`proto9/iface/tooldef` 跟著改。
