# iface-tree-1204：介面是一棵有名字的樹（第三版）

**結論：照 fable 12-04 晚的重新設計做的第三版，表的名字已照使用者第 31 段改成「介面自己在 `.aos` 裡說」，能跑。** 介面＝一棵有名字的樹（資料夾、Lua table、JSON 檔都行），樹上有的成員物件就要有；葉子檔名結尾 `.aif`＝給人看的說明，讀介面時當這四個字不存在；`.aos` 是跳脫，疊兩次＝字面。普通資料夾硬要當 kernel，表擺在 `X/.aos/kernel/`——`kernel` 這個名字是 `iface/kernel-a01/.aos/table` 裡寫的。檢查 `fits.lua` 40 行（含 5 行檔頭、3 行空行）、只看「找不找得到」；`aos-fits` 168 行接三種載體。`tests/run.sh` 兩批全過：不用 kernel 的 115 項、接真 kernel 的 32 項（家機 12-04 晚）。

**地位。** 設計在 [介面寫法-1204](../../../proto8/thinking/2026-12/04/介面寫法-1204.md)，兩題在 [介面寫法待定-1204](../../../proto8/thinking/2026-12/04/介面寫法待定-1204.md)（兩份檔頭有 main 的補記）。main 21:00 跟使用者講了整套與兩題，他回（第 30 段，逐字）：

> 1. 不要用xxx/.aos/kernel-01，這太醜了，想辦法。2.好

- **題 2 定了**：樹取代 `schema.json`，東西叫回「介面」，位置與變數 `spec/iface/<名>/`、`AOS_IFACE`，JSON Schema 退成葉子內容的格式之一。（「可選的 `check` 換成介面可以被 call」那一項轉述時漏了，仍是【擬】。）這個原型的夾名本來就叫 `iface/`，沒動。
- **題 1：全名（`X/.aos/kernel-a01/`）被否決。** main 接著提「表還是 `X/.aos/kernel/`，表名＝介面名去掉最後那段編號；`.aos/proc` 撞名用『介面自己疊兩次要求的位置不當表』處理」，使用者再回（第 31 段，逐字）：

  > 還是太醜...就不能kernel-a01的定義那邊，kernel-a01/.aos內說，他要用kernel當那個嗎

  main 答可以。**這版照第 31 段做：方向是使用者的；`table` 這個字與下面的細節是 main 擬的【擬】**（`table` 已跟使用者說可以換，他還沒回）。上一輪的「去掉編號」與「疊兩次的位置不當表」都拿掉了。
- 其餘（`.aif`、`.aos/description`、decl、三種載體…）仍是 fable 的【擬】。
- **第 33 段之後（12-04 22:4x）**：使用者說 aos 體系整個建立在 plan9 的檔案體系之上，json、Lua table、C++ class 通用「現在就先不管了」（原話第 32、33 段）。所以這個原型的 **Lua table、JSON 兩種載體先擱著、不再往下做**（`iface.lua`、`iface.json`、`aos-fits` 裡那兩段、相關測試都還在，下面的說明也沒改）；要不要拿掉（會刪檔）main 已問他，還沒回。資料夾的部分不變。

使用者 12-04 的原話在 [aos底下與元表-1204](../../../proto8/thinking/2026-12/04/aos底下與元表-1204.md) 第 24～31 段（第 28 段「好，就疊兩次」、第 30 段題 2 是定的）。小原型，丟掉也不可惜。

## 怎麼寫一個介面

```
iface/
├── kernel-a01/
│   ├── .aos/table                         一行 kernel：我的表叫 kernel（物件那邊是 X/.aos/kernel/）
│   └── exec.aif                           說明 exec（檢查不讀內容）
├── kernel-a02/
│   ├── .aos/description                   這個夾自己的說明（.aos 是跳脫，不算成員）
│   ├── .aos/table                         一行 kernel：跟 a01 同一張表
│   ├── exec.aif -> ../kernel-a01/exec.aif 「先滿足 a01」：把 a01 的葉子連進來，機器就一起查
│   ├── procs -> ../procs-a01              名字不固定的名冊＝另外一個介面
│   └── procs_ctl.aif
├── procs-a01/                             樹是空的；規矩寫在 .aos/description
│   └── .aos/.meta/call                    可選：這個介面自己的檢查（給它一個名冊，回 0／1）
├── proc-a01/.aos/.aos/proc.aif            疊兩次＝物件自己的 .aos/proc 一定要有（沒寫 table：沒有表）
├── agent-a01/.aos/.aos/.meta/call.aif     物件自己的 .aos/.meta/call 一定要有（沒寫 table）
└── iface/aif-01.aif                       「.aif 是什麼」這條規矩，自己也是一個介面（只有文字）
iface.lua    同一組寫成 Lua table（跳脫區＝元表，kernel 兩個的元表有 table = "kernel"；沒有 aif-01）
iface.json   同一組寫成 JSON（跳脫區＝key ".aos"，kernel 兩個有 ".aos": {"table": "kernel"}；只有 kernel-a01／a02、proc-a01、agent-a01）
```

- **`.aif`**：只在讀介面樹（與 decl）時去掉；物件那邊不去，所以物件只有 `exec.aif` 不算有 `exec`。真的要一個叫 `x.aif` 的成員，介面寫 `x.aif.aif`。`m.aif` 與 `m/` 並排是同一個成員 `m`。同一條規則下，`.aos/table.aif` 也算 `.aos/table`。
- **只看在不在**：不分檔或夾、不讀內容、不看能不能執行；物件那邊不開檔，所以權限 000 與具名管道都沒事。介面那邊只多讀一個葉子：`.aos/table`（最多 4 KiB）。
- **表名由介面自己說（【擬】）**：介面在最上層的跳脫區放 `table`——資料夾是 `<介面>/.aos/table`，一個文字檔，一行；Lua 是元表裡的 `table`，一個字串；JSON 是 `".aos": {"table": "kernel"}`。前後空白與結尾換行不算。空的、`.`、`..`、`.aos`、帶 `/`、多於一行、不是字串（數字、table、夾）＝介面寫壞了，回 2。
- **查找**（早上第 7 段的順序不變）：介面說了表名 T，物件的跳脫區裡又有擺 T → 介面的一般成員都去 `X/.aos/T/` 找，**有擺就聽它**（那裡沒有就是沒有，不退回物件本身）；沒擺 → 看物件本身。第 ③ 步（`.meta/index`）只有 Lua 做了（`__index`），資料夾還沒做。只看最上層：巢狀節點自己的 `.aos/table` 不讀。
- **沒說表名就沒有表**：proc-a01、agent-a01 只有字面要求，不寫 `table`，成員只看物件本身。「有 `ctl`、`state`＋字面 `.aos/proc`」這種 proc 類介面也不寫，所以 `.aos/proc`（連到 `/proc/<PID>`）不會被當成表——沒有特例。
- **字面要求不走表**：`.aos/.aos/…` 永遠看物件自己的 `.aos/`；所以普通夾擺 `.aos/agent/.aos/.meta/call` 不會變成 agent。
- **表名跟著樹走**：用名字（`kernel-a01`）或路徑（`iface/kernel-a01`、`iface.lua#/kernel-a01`、`K/.aos/decl`）指介面，答案都一樣；命令列不再有第三個參數。
- **後果**：a01、a02 都寫 `kernel`，普通資料夾在 `.aos/kernel/` 擺齊 a02 的三樣，自動也合 a01，不用擺兩份；同一張表裡同名的成員只能有一個意思（純 aos 的物件本來就是這樣）；只擺了 `.aos/kernel-a01/` 這種全名夾的不算擺了表。
- **物件的 `.aos/decl`**：用同一種寫法寫自己的樹（夾、JSON 檔、一個連結、一段文字都行），也可以帶 `table`。對帳 `aos-fits K K/.aos/decl`：普通資料夾的 decl 寫了 `.aos/decl/.aos/table`＝`kernel`，就去 `K/.aos/kernel/` 對（設計檔第 7 節「普通資料夾的 decl 要對帳得先知道表名」那個洞補掉了）。宣稱對標準 `aos-fits -i K/.aos/decl kernel-a02`（`-i` 是兩棵樹互比；`table` 不算成員、不用也不比）。
- **Lua 物件**：表就是元表裡的一個子 table（`setmetatable({...}, { kernel = { exec = … } })`），照同一條走；測試有。

三種載體：

| 載體 | 成員 | 跳脫區 | 表名 | 位址寫法 |
|---|---|---|---|---|
| 資料夾 | 路徑走得到就算（連結走到底） | `.aos` | `.aos/table` 文字檔 | 路徑 |
| Lua table | 字串 key；物件那邊走一般索引，`__index` 算數 | 元表；`.meta/x` 就是 `__x` | 元表的 `table`，字串 | `檔.lua#/成員/…` |
| JSON 檔 | key；`null` 當沒有 | key `.aos` | `.aos` 裡的 `table`，字串 | `檔.json#/成員/…` |

## 怎麼檢查（家機實跑的輸出）

`aos-fits <物件> <介面>`：介面寫一個名字＝`iface/<名字>`；寫路徑或位址就照那棵樹查。回 0 合；1 不合，一行一個原因；2 用錯、介面寫壞或名字不對。

```
$ aos-fits K kernel-a02                  # K 有 exec、procs/、procs_ctl（成員擺在最上層）
-> 0
$ aos-fits proj kernel-a01               # 普通夾，.aos/kernel/exec 連到 K/exec
-> 0
$ aos-fits proj kernel-a02               # 同一張表，少兩樣
.aos/kernel/procs: missing
.aos/kernel/procs_ctl: missing
-> 1
$ aos-fits proj2 kernel-a01              # .aos/kernel/ 擺齊 exec、procs/、procs_ctl
-> 0
$ aos-fits proj2 kernel-a02
-> 0
$ aos-fits half kernel-a01               # 擺了 .aos/kernel/ 但是空的，物件本身有 exec
.aos/kernel/exec: missing
-> 1
$ aos-fits old kernel-a01                # 只有全名夾 .aos/kernel-a01/exec：不算表
exec: missing
-> 1
$ aos-fits semi kernel-a02               # 成員擺在最上層，.aos/kernel/ 只放了 exec（aos-daemon 現在這樣）
.aos/kernel/procs: missing
.aos/kernel/procs_ctl: missing
-> 1
$ aos-fits proj2 ./i-notab               # 介面只有 exec.aif、沒寫 table：不看 .aos/kernel/
exec: missing
-> 1
$ aos-fits cell ./i-proc                 # cell：ctl、state、.aos/proc -> /proc/1；介面：ctl、state＋字面 .aos/proc，沒寫 table
-> 0
$ aos-fits cell ./i-tproc                # 介面作者把表名取成 proc
.aos/proc/ctl: missing
.aos/proc/state: missing
-> 1
$ aos-fits pd pd/.aos/decl               # 普通夾的 decl 帶 .aos/table = kernel，成員在 pd/.aos/kernel/
-> 0
$ aos-fits K ./i-bad                     # .aos/table 寫了兩行
aos-fits: the interface's table name is not one plain name (one line, no '/', not '.', '..', '.aos')
-> 2
$ aos-fits K ..
aos-fits: not a valid interface name: '..'
-> 2
$ aos-fits K kernel-a01 kernel           # 第三個參數拿掉了
usage: aos-fits [-i] <object> <iface>
-> 2
```

## 跟第二版差在哪

- 跳脫區裡的 `doc`、`needs`、`each` 全拿掉。說明改放 `.aos/description`（核心不認這個字）；「先滿足 a01」改成把 a01 的葉子連進來；名冊改成另一個介面 `procs-a01`。新增 `procs-a01`、`iface/aif-01`。
- 葉子改名加 `.aif`；介面樹因此不再合它自己（`iface/kernel-a01` 對 kernel-a01：`exec: missing`）。
- 多了查找第 ① 步。表名經過三輪：先照待定題 1 的推薦做全名 `.aos/<介面名>/`；使用者否決後改成「去掉最後那段編號」＋「疊兩次的位置不當表」；使用者第 31 段之後改成現在這樣，介面自己用 `.aos/table` 說。
- 介面名參數（空字串、`.`、`..` 回 2）、`-i`、JSON 載體；位址改成 `檔#/…`；介面寫壞回 2，跟不合的 1 分開。
- Lua：不再用 `rawget`，走一般索引（`__index` 算）；只認字串 key；key `.aos` 兩邊都不算。
- 判在不在不再開檔（介面那邊只讀 `table` 一個葉子）。
- 測試從 `tests/run.py`（56 項，全部要起 kernel）換成兩批：`tests/static.sh` 115 項、`tests/real.py` 32 項。
- 有一件變差：**只跑佈局抓不到假名冊**（`procs/junk` 是文字檔），要另外 call `procs-a01` 才抓得到。第二版的 `each` 抓得到。

第一版在 commit 9bf0efa27，第二版在 5c5f77e54（12-04 傍晚公司做的）。

## 洞

「測試」＝`tests/` 裡有一項；「手動」＝家機 12-04 晚另外手打確認過。

補了：

- 沒照查找順序、Lua 不看 `__index`（複查報告 F）：測試。
- 介面樹合自己、`iface/proc-a01/.aos` 合 proc-a01（D1 前半、D2）：測試。
- Lua 的 key `.aos`、數字 key 兩邊答案不同（D5、D6）；非字串 key 當掉、`..`／`a/b` 被接成路徑、夾名結尾 `.lua`（G1、G5、G6）：測試。
- 權限 000 被說成 missing、具名管道卡住（D8、G7）：測試。
- 34 層的正常樹被判太深（G3）：測試（40 層過）；Lua 介面繞圈回 2：測試。
- 介面名是空字串、`.`、`..` 時把別的夾當介面：現在回 2：測試。
- 普通資料夾的 decl 對帳要先知道表名（設計檔第 7 節）：decl 自己帶 `table`：測試。
- `.aos/proc` 撞名：沒說表名的介面沒有表，不用特例：測試（真 kernel 起的活 proc 也測了）。

還在：

- **殭屍的夾仍合 proc-a01**：測試（`state: Z`，回 0；收屍之後才回 `.aos/proc: missing`）。
- **`procs` 是普通檔仍合 kernel-a02**：測試；call `procs-a01` 回 `not a folder`、1。
- **`.aos/.aoss` 打錯字悄悄沒查**：測試（只有一行提醒、回 0）。
- **假名冊只跑佈局抓不到**：測試（`fake` 對 kernel-a02 回 0）；call `procs-a01` 回 `junk: .aos: missing`、1。
- 寫不出「可有可無的成員」；資料夾的 `.meta/index` 沒做；JSON 讀檔是試驗用的（不認 `\u`）；Lua 介面帶自己的檢查（元表 `__call`）沒試。

表的規則帶來的（都有測試，12-04 晚家機）：

- **有擺表就聽表，所以「成員擺在最上層、`.aos/kernel/` 只放了 `exec`」的物件不合 kernel-a02**（物件與元表待定 題 2 講 aos-daemon 現在就是這樣）：回 `.aos/kernel/procs: missing`、`.aos/kernel/procs_ctl: missing`、1。這是早上題 1 甲、題 2 甲已經講過的後果（「擺了就要擺全」），不是新問題；全名那版碰不到，是因為那時的表名是 `kernel-a01`。
- **同一張表裡同名的成員只能有一個意思**：a01、a02 共用 `.aos/kernel/`，以後哪個 kernel 介面要一個意思不同的 `exec`，就得換表名。
- **介面作者把表名取成已經有意思的名字**：取 `proc`，活的 proc 的 `.aos/proc`（連到 `/proc/<PID>`）就被當成表，回 `.aos/proc/ctl: missing`、`.aos/proc/state: missing`、1（靜態與真 kernel 都測了）；取 `description`，物件的 `.aos/description` 說明檔被當成表，回 `.aos/description/len: missing`。程式不擋，只擋 `.aos`；要擋哪些名字是寫介面的規矩。
- **工作區擺 `.aos/proc -> 某隻 proc 的夾`，合 proc-a01**：字面要求只看在不在，回 0（新做法下重跑，跟上一輪一樣）。真 kernel 的 `procs_ctl add` 會拒（`does not lead into a live process`，回 1）：測試。
- **表名不讀巢狀節點的**：`sub/.aos/table` 寫了也沒用，`sub/x` 照樣在 `sub/` 底下找：測試。

第三版就有的（設計檔沒提）：

- **表是斷掉的連結＝當作沒擺**：`dl/.aos/kernel -> /nonexistent`、`dl/exec` 在，對 kernel-a01 回 0（退回物件本身）：測試。表是一個普通檔則照「有擺就聽它」回 `.aos/kernel/exec: missing`：手動。
- **`x.aif` 與 `x.aif.aif/` 並排**：成員 `x.aif` 取到的是 `x.aif` 那個文字檔，`x.aif.aif/` 底下要求的成員悄悄沒查（物件有 `x` 與空的 `x.aif/` 就回 0）：手動。
- 介面成員名帶換行：`ls` 印成 `?`，回 `a?b: missing`（明明物件有）。中文與單引號的名字沒事：手動。
- 物件是連到資料夾的連結：照樣合；斷掉的連結：回 2（打不開）：手動。
- 介面名要是一個不帶 `/` 的相對路徑，得寫 `./名字`，不然被當成 `iface/` 裡的名字。

## 家機實跑的數字（12-04 晚，Manjaro，Linux 6.18，Lua 5.4.9）

- `tests/run.sh static`：115 項全過，約 1 秒。`tests/run.sh real`（包在自己的 `systemd-run --user --scope` 裡）：32 項全過；跑完不留行程、cgroup、暫存夾。（全名時是 84、26；去掉編號那輪是 95、28。）
- 一次檢查（全名那輪量的，這輪沒重量；200 次平均，含起 Lua 約 0.4 ms）：資料夾寫的介面 3.3 ms（kernel-a01）～5.0 ms（kernel-a02），多半花在叫 `ls`；Lua、JSON 寫的介面約 0.9 ms。這輪多讀一個 `.aos/table`。

## 測試

```sh
cd proto9/experiments/iface-tree-1204
tests/run.sh static                                                  # 不用 kernel，115 項
systemd-run --user --scope --unit=iface-test-$$ tests/run.sh real    # 起 ../kernel-first-1204 的真 kernel，32 項
tests/run.sh                                                         # 兩批都跑
```

有任何一項不過就回非 0。`static` 在系統暫存開一個夾放測試用的物件與介面（測試用的介面不進 `iface/`）、跑完刪掉；`real` 借 `../kernel-first-1204/tests/lib.py`（那個夾沒動），要一棵能寫的 cgroup v2，也會用到 `../agent-first-1204/alice`。兩批都先拿掉所有 `AOS_*` 環境變數、不寫 `__pycache__`。

## 佈局

```
iface-tree-1204/
├── fits.lua          檢查本身（不管載體）：成員走一遍＋讀最上層的表名
├── aos-fits          指令：三種載體＋命令列
├── iface/            六個介面，資料夾寫的（兩個相對連結）
├── iface.lua         同一組，Lua table（五個）
├── iface.json        同一組，JSON（四個）
└── tests/
    ├── run.sh        入口
    ├── static.sh     不用 kernel 的 115 項
    └── real.py       接真 kernel 的 32 項
```

做法：fable 12-04 晚在暫存夾做的試驗（`~/.aos/scratch/pull-1204/f/`）原樣收進來，只改了路徑與測試的暫存位置、拆出入口。同晚使用者否決全名後先改成「去掉編號」；第 31 段之後再改：`fits.lua` 換成讀介面自己的 `table`（核心多一個函數 `table_name`，拿掉算種類名與特例），載體在介面那邊多一個動作 `text`（讀一個葉子的文字，只用在 `table`），`aos-fits` 拿掉第三個參數，`iface/` 的 kernel 兩個加 `.aos/table`，測試跟著改。fable 比過的另一種做法（核心認 `needs`／`each`）沒收，比較結果在設計檔第 4 節。
