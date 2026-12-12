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
| `mail_send` | 寄信：`to`（對方 agent 的根，絕對路徑）或 `re`（回信箱裡還在的哪一封）；那封讀完不在了用 `to`＋`re_id`（那封的 id，mail 第7條的退路："re" 放進 -j 的 JSON；12-10 第 360 段）；`status`、`title`（一行，不含 TAB 與其他控制字元，mail 0.7.0）、`text`、`keep`；`topic`（哪一件事，短標記；用 `re` 回信不給就沿用那封的，mail 0.5.0；不含 TAB 與其他控制字元，0.6.0） | 新寫，接 `$AOS_AGENT_SELF agent mail send … -j` |
| `mail_ls` | 列自己的信（號碼、in/out、new/seen、status、對方、時間、標題，有 topic 的多一欄）；`new`、`all`、`n`、`topic`（只列這件事的）；空的印 `[no letters]` | 新寫，接 `agent mail ls` |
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
│   └── mail.py      三支 mail 的參數 → `agent mail …` 的 argv
├── p9ft/            給人用的掛樹（見下面「給人用的：p9ft/ 掛樹」；不是 agent 的工具、不裝）
├── lualib/          lua 表 → aos 資料夾的 lib（aos.lua、aos-lua；見 [lualib/README.md](lualib/README.md)；給人與腳本用、不裝）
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
aos req X agent tools add "$(realpath proto9/tool/base/now)"     # 跑著的 agent，一支一支加（只收絕對路徑）
ln -s /…/tool/base/now S/agent/tools/now                         # 寫進原始碼夾，起來就有
```

裝進 `$AOS_HOME` 時（安裝佈局第3、5條）：`base/` → `$AOS_HOME/tool/base/`、`lib/aostool/` → `$AOS_HOME/lib/aostool/`。工具會往上找到 `$AOS_HOME/lib/aostool/`，搬到哪都不用改程式。

## 怎麼測

```sh
P=~/.aos/scratch/<線名>/src; mkdir -p "$P"
git archive HEAD proto9/experiments/agent-1207 | tar -x -C "$P"      # 原型的乾淨複本（不要用別人正在改的工作樹）
proto9/tool/test.sh "$P/proto9/experiments/agent-1207" proto9/tool ~/.aos/scratch/<線名> > out.txt 2>&1
```

第一個參數是原型夾（要有 `kernel`、`agent-src`、`fake-llm`；`aos` 指令用工具包旁邊的 `proto9/aos/`）；第二個是工具包（預設＝腳本所在的夾）；第三個是暫存放哪（預設 `~/.aos/scratch/tool`，留著不刪）。不連網、用假模型；整支 300 秒上限；只收自己起的 kernel。最後一行 `TOTAL: N PASS, M FAIL`。第 7 節叫 `lualib/test.sh`（印在縮排裡，它的 PASS／FAIL 加進這個 TOTAL；12-12 線 alt-lua-1212）。

它做的：把工具包抄到暫存夾、從那份跑（確認不指回 repo）；十個 tooldef.json 的格式；每支直接跑（含錯誤）；照安裝佈局擺一次看找不找得到 lib；起一個 kernel 和兩隻 agent（根基故意超過 108 bytes），一隻用原始碼夾的 `agent/tools/`、一隻用 `tools add`，`tools ls -j`、每支 `tools call`、假模型叫 `now`／`json_get`／`mail_send`、兩隻互寄信回信；第 4f 節（`test-files.sh`）是讀檔、列夾、寫檔三支：每種讀法與錯誤、寫檔被擋的每一種逃法（並確認外面什麼都沒多）、限時、經 alice／bob／假模型叫；最後沒留行程、工具包那份沒被寫東西。12-10 加三支後在 `6b709ddc9` 的原型複本上跑：189 PASS、0 FAIL（第 4f 節 67 項）。12-09 在 `964a23cea` 的原型複本上跑：91 PASS、0 FAIL，約 3 秒；第十五輪加 2.9～2.14 與 4.33～4.37 後在 `b65c826a9` 的原型複本上跑：113 PASS、0 FAIL。

## 給人用的：`aos` 特殊模式（12-11，取代 12-09 的舊介面；規範見 [aos-cmd 第 12～16 條](../spec/aos/aos-cmd.md)）

在終端機直接打 `aos`（不帶參數）會進一個**還是你自己的 zsh**；`exit` 或 Ctrl-D 出來。提示字前面多一段 `[aos <最後兩層>]`，這一夾有任何 metatable 時是 `[aos* …]`。

```sh
cd ~/aos9/run/main/kernel/procs/eca-claude   # 一隻跑著的 agent 的根（aos9-up 起的 eca）
aos                                    # 進去
req . agent say "hello world"          # = aos req . agent say "hello world"
exec . eca open -a                     # = aos exec . eca open -a（接畫面）
ls; git status; cd ..                  # 這一夾沒有 metatable，照你原本的
exit
```

- **你的 zsh 設定照樣讀**：先讀你的 `.zshenv`、`.zshrc`，再加 aos 的東西；你的檔沒被改，暫時夾在讀你的 `.zshrc` 之前就刪掉。
- **蓋掉的字**：`ls rm mv mkdir touch stat exec` 七個，多一個 `req`（＝`aos req`）。打這些字時先看這一次會不會經過 metatable（`aos which`）：會就是 `aos <字> …`，不會就跑你原本的那個字（你的 alias、函式或外部指令）。同名時沒有開關：經過 metatable 時固定 aos 贏。只蓋在指令列打的字，你的 zshrc、外掛裡的函式照舊用原本的。要用原本的：`command ls`、`builtin exec`。
- **不蓋的**：`cat`、`read`、`write`、`cd`、`which`。
- **不認得的字**：不轉給資料夾，照 zsh 原本的 `command not found`（含 Ubuntu 的 command-not-found）。要對這一夾發請求打 `req . agent say hi`，要跑它打 `exec . …`。
- **Tab**：zsh 原本的補全，不對 sock 送東西、不跑任何人的程式。
- 在裡面再打一次不帶參數的 `aos`：不會再進一層，印一行 `aos: already inside (exit or Ctrl-D leaves)`、退 0。不是在終端機上（腳本、管線、`< /dev/null`）不帶參數：印用法、退 2。沒裝 zsh：印 `aos: zsh not found …`、退 127。
- 程式在 `proto9/aos/`（`aos`、`aosshell.py`、`aos-shell.zsh`，安裝後在 `$AOS_HOME/lib/aos/`）；測試 `proto9/aos/tests/shell.sh`、`shell_pty.py`（自己開 pty、不用終端機；沒有 zsh 就跳過，由 `proto9/aos/test.sh` 結尾跑）。不支援 bash。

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
- `call.py` 原本只連 `X/.sock`、不往下找；改成當時（12-09）規範的找法（12-11 起沒有往下找、`.aosm` 沒有 `"lookup"`，這一條只是歷史）。當時：三支 mail 叫 `X agent mail …` 時，X 跑著的話由 `X/agent/mail/.exec`（mail 第4條那支）接、它再轉給 X；X 停著時那支會說 X 沒在跑（exit 1，它的英文原樣印出）；什麼都沒有才是 `AgentDown`。長出來的領域（例如 `X/llm/call`）也叫得到（`test.sh` 4.33～4.37）。
- `test.sh` 第 2 節加 tooldef 0.3.0 那幾句（2.9～2.14：name 只收英數與 `_-`、1～64 字；description 可以空；沒有執行權的純文字檔不算；`X tooldef` 只讀 stdout），`proto9/iface/tooldef` 跟著改。
