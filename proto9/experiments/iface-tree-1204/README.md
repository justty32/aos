# iface-tree-1204：介面是一棵有名字的樹（第四版）

**結論：第四版照使用者第 33、34 段收窄了——被檢查的物件只有檔案系統上的東西；介面有兩種寫法，資料夾或一個 JSON 檔，意思一樣；Lua 拿掉了。能跑。** 檢查 `fits.lua` 40 行沒動；`aos-fits` 從 168 行變 160 行。`tests/run.sh` 兩批全過：不用 kernel 的 127 項、接真 kernel 的 33 項（家機 12-04 22:5x）。

## 地位

使用者 12-04 晚的原話（[aos底下與元表-1204](../../../proto8/thinking/2026-12/04/aos底下與元表-1204.md)，逐字）：

- 第 33 段：

  > 唉，所以搞到最後，就是發現aos體系，其實就應該完全，整個，全部都建立於plan9的這些檔案體系之上。至於我一直很想要的json,lua table,c++ class通用這些，看起來終究是不太適合，不過這樣也好，aos體系也算是有這樣的特色在了，如果需要這些的話就後續我們自己再去做界面規範，和相應的掛載程式，現在就先不管了。

- 第 34 段（回 main 問「原型的 Lua、JSON 兩種載體拿掉可以嗎」）：

  > 先拿掉吧。只是在界面設計這塊，我會希望我能用json去描述，不然每種界面我都要用資料夾，inode...

main 的讀法（這版照這個做，等使用者糾正）：**被檢查的物件只有檔案系統上的東西**（資料夾、檔案、連結），Lua table、JSON 當物件都拿掉；**介面有兩種寫法：資料夾，或一個 JSON 檔**，Lua 寫的介面拿掉。

誰定的：

- **使用者定的**只有四件：第 28 段「好，就疊兩次」（`.aos` 疊兩次＝字面）；第 30 段題 2（樹取代 `schema.json`、東西叫回「介面」）；第 31 段的方向（表名由介面自己在 `.aos` 裡說：「就不能kernel-a01的定義那邊，kernel-a01/.aos內說，他要用kernel當那個嗎」）；第 34 段前半句（拿掉）。
- **其餘都是【擬】**：`table` 這個字、`.aif` 的細節、`.aos/description`、decl、「可選的檢查換成介面可以被 call」、上面 main 的讀法、這版新加的「只寫名字時先找資料夾、再找 `.json`、最後 `.aif`」與「整個 `.json` 檔就是一棵介面」。

設計在 [介面寫法-1204](../../../proto8/thinking/2026-12/04/介面寫法-1204.md)、[介面寫法待定-1204](../../../proto8/thinking/2026-12/04/介面寫法待定-1204.md)（檔頭有 main 的補記）。小原型，丟掉也不可惜。

## 物件與介面

**物件：只有檔案系統。** `aos-fits` 的第一個參數只收路徑（資料夾、檔案、連結）。給它 `x.json#/k` 回 2（打不開）；給它一個 `.json` 檔，那就只是一個檔（`exec: missing`）。

**介面的兩種寫法**（同一個 kernel-a02，左右意思一樣）：

```
資料夾 iface/kernel-a02/                     一個檔 iface/kernel-a02.json
├── .aos/table          一行 kernel           { ".aos": { "table": "kernel",
├── .aos/description    說明                              "description": "..." },
├── exec.aif -> ../kernel-a01/exec.aif          "exec": "exec it: ...（抄 a01 的）",
├── procs -> ../procs-a01                       "procs": { ".aos": { "description": "..." } },
└── procs_ctl.aif                               "procs_ctl": "exec it: ..." }
```

| | 資料夾 | 一個 JSON 檔 |
|---|---|---|
| 成員 | 夾裡的名字；`NAME.aif` 算成員 `NAME` | key，照寫的算（不去 `.aif`） |
| 跳脫區 | `.aos` | key `".aos"` |
| 表名 | `.aos/table` 文字檔一行 | `".aos": {"table": "kernel"}` |
| 怎麼指 | 路徑 | `檔.json`（整個檔）、`檔.json#/成員/…`（檔裡的一棵） |

`iface/` 裡六個介面用資料夾寫；`kernel-a01`、`kernel-a02` 另外各有一個 `.json` 放在旁邊給人對照。`iface.json` 是「一個檔放好幾個介面」的寫法（`iface.json#/kernel-a02`），留著。

**只寫名字時（【擬】）**：先找 `iface/<名>/`，沒有再找 `iface/<名>.json`，最後 `iface/<名>.aif`。所以 `iface/` 裡 `kernel-a01` 這個名字拿到的是資料夾；把資料夾拿掉，同一個名字就拿到 `kernel-a01.json`（測試用一份只有 `.json` 的 `iface/` 跑過）。名字是一個不帶 `/` 的相對路徑時要寫 `./x.json`，不然被當成 `iface/` 裡的名字。

## 規則（不分寫法）

- **只看在不在**：不分檔或夾、不讀內容、不看能不能執行；物件那邊不開檔。介面那邊只多讀一個葉子：表名。
- **表名由介面自己說**（方向使用者定；`table` 這個字【擬】）：空的、`.`、`..`、`.aos`、帶 `/`、多於一行、不是字串＝介面寫壞了，回 2。
- **查找**：介面說了表名 T、物件的 `.aos/` 裡有 T → 成員都去 `X/.aos/T/` 找，**有擺就聽它**；沒擺看物件本身。只看最上層的表名。早上第 7 段的第 ③ 步（`.meta/index`）沒做（第三版只有 Lua 做了，跟著拿掉）。
- **沒說表名就沒有表**；**字面要求（`.aos/.aos/…`）不走表**。
- **`.aif`（【擬】）**：只在讀資料夾寫的介面時去掉；物件那邊不去。
- **物件的 `.aos/decl`（【擬】）**：用同一種寫法寫自己的樹。對帳 `aos-fits K K/.aos/decl`；宣稱對標準 `aos-fits -i K/.aos/decl kernel-a02`（`-i` 是兩棵樹互比，兩邊都可以是資料夾或 JSON；`table` 不用也不比）。

## 怎麼檢查（家機 12-04 22:5x 實跑）

`aos-fits [-i] <物件> <介面>`：回 0 合；1 不合，一行一個原因；2 用錯、打不開、介面寫壞。

```
$ aos-fits K kernel-a02                      # K 有 exec、procs/、procs_ctl
-> 0
$ aos-fits K iface/kernel-a02.json           # 同一個介面，JSON 寫的
-> 0
$ aos-fits proj kernel-a01                   # 普通夾，.aos/kernel/exec 連到 K/exec
-> 0
$ aos-fits proj iface/kernel-a02.json        # 同一張表，少兩樣
.aos/kernel/procs: missing
.aos/kernel/procs_ctl: missing
-> 1
$ aos-fits iface.json#/kernel-a02 kernel-a01 # JSON 當物件：拿掉了
aos-fits: cannot open iface.json#/kernel-a02
-> 2
$ aos-fits K/exec iface/kernel-a01.json      # 一個檔當物件：就是一個檔
exec: missing
-> 1
$ aos-fits -i iface/kernel-a01.json kernel-a02   # JSON 樹對資料夾樹
procs: missing
procs_ctl: missing
-> 1
$ aos-fits dj dj/.aos/decl.json              # decl 寫成一個 JSON 檔
notes: missing
-> 1
$ aos-fits K ./bad.json
aos-fits: ./bad.json: bad JSON near byte 12
aos-fits: cannot open ./bad.json
-> 2
```

（路徑實跑時是絕對路徑，這裡縮短了。）

## JSON 寫的介面跟資料夾寫的差在哪（實跑，只列現況）

1. **沒有連結。** 資料夾版的「先滿足 a01」是 `kernel-a02/exec.aif -> ../kernel-a01/exec.aif`，名冊是 `procs -> ../procs-a01`。JSON 版只能抄：`kernel-a02.json` 裡 `exec` 是 a01 那段字抄一份，`procs` 是 `procs-a01` 的說明抄一份。答案現在一樣（測試：11 個物件對兩種寫法的 a01、a02 答案逐一相同），但 a01 改了 a02.json 不會跟著改。可能的選項：(a) 一個值是 `"$ref"` 之類指到別的介面（要新規則）；(b) 照抄、靠人或測試對齊；(c) 要連結的介面就用資料夾寫。另外：資料夾介面的成員連到一個 `.json` 檔（`procs -> ../../iface/kernel-a02.json`），只算「`procs` 要在」，檔不會被當 JSON 讀（測試，KNOWN）。
2. **放不了程式。** `procs-a01/.aos/.meta/call` 是一支可執行的 sh；JSON 裡能寫 `".meta": {"call": "#!/bin/sh ..."}`，但那只是一段字，沒人會執行它，也不影響檢查（實跑回 0）。可能的選項：(a) 要自己檢查的介面就用資料夾寫；(b) JSON 指到一支外面的程式（又是一種連結，同第 1 點）。
3. **`.aif`。** JSON 的 key 不去 `.aif`：寫 `"exec.aif"` 就是要一個叫 `exec.aif` 的成員，K 只有 `exec` 時回 `exec.aif: missing`、1（測試，KNOWN）。JSON 裡說明本來就是值，用不到 `.aif`。可能的選項：(a) 照現在（JSON 不寫 `.aif`）；(b) 兩種寫法都去，規則比較一致，但多一條。
4. **decl 是 JSON 檔時怎麼指。** 現在看檔名結尾：`K/.aos/decl.json` 整個檔讀成介面（回 `notes: missing`、1）；同樣的內容放在 `K/.aos/decl`（沒有 `.json`）被當成一個普通檔，什麼都沒要求，回 0 加一行提醒（測試，KNOWN）。**挑最小的規則【擬】：寫成 JSON 的 decl 就叫 `.aos/decl.json`**（程式不用改，靠檔名認寫法）。別的選項：看內容開頭是不是 `{`（多一條、會猜錯）。
5. **值不是字串也不是物件。** 數字、`true`、`false`、陣列：成員照樣要有，底下什麼都不要求（陣列裡的東西不看）；`null`：當作沒寫，不要求（測試，KNOWN）。整個檔是陣列：什麼都不要求，回 0 加提醒（測試）。
6. **另外看到的**（都有測試，標 KNOWN）：
   - 第一個值後面的東西不看：`{ "exec": "x" } and then anything` 照讀。
   - 同一個 key 寫兩次，後面那個算。
   - 讀 JSON 的是一個 50 行的小讀檔器（`\u` 跳脫這版補了，含兩個字一組的；壞的 `\u` 回 2）。錯誤訊息不一定準：`{a:1}` 報的是 `a string does not end`（回 2 是對的）。
   - 一個夾名字結尾是 `.json` 照樣當資料夾（測試）。
   - 速度（200 次平均，含起 Lua）：資料夾的 kernel-a02 約 5.1 ms（多半花在叫 `ls`），`kernel-a02.json` 約 0.9 ms。

## 跟第三版差在哪

- 拿掉：Lua 整段（物件與介面兩邊、`__index`、元表當跳脫區）、`iface.lua`、JSON 當物件。
- 加上：整個 `.json` 檔當一棵介面（不用 `#`）；只寫名字時會找 `iface/<名>.json`；`iface/kernel-a01.json`、`iface/kernel-a02.json` 兩個例子；JSON 讀檔器認 `\u`、`\b`、`\f`。
- 測試：static 115 → 127（拿掉 22：Lua 那段 15、Lua 表名 2、Lua 介面 2、JSON 當物件 3；加了 34：兩種寫法答案相同 11、名字找 `.json` 與資料夾優先 5、上面第 3～6 點等 18）；real 32 → 33（拿掉只跟 Lua 有關的 1 項、另 2 項從 Lua 改成 JSON，加了 2 項 JSON 寫的介面對真 kernel 與活的 proc）。
- `fits.lua` 沒動（本來就不管寫法）。

第一、二、三版在 commit 9bf0efa27、5c5f77e54、96f625ee7。

## 洞

還在（測試有）：

- **殭屍的夾仍合 proc-a01**（只看在不在）。
- **`procs` 是普通檔仍合 kernel-a02**；call `procs-a01` 才抓到（`not a folder`）。
- **假名冊只跑佈局抓不到**（`procs/junk` 是文字檔，對 kernel-a02 回 0）；call `procs-a01` 回 `junk: .aos: missing`、1。JSON 寫的 kernel-a02 也一樣回 0，而且 JSON 裡沒地方放那支 call（上面第 2 點）。
- **`.aos/.aoss` 打錯字悄悄沒查**（只有一行提醒、回 0）。
- **有擺表就聽表**：成員在最上層、`.aos/kernel/` 只放 `exec` 的（aos-daemon 現在這樣）不合 kernel-a02。
- **表名取成已經有意思的名字**（`proc`、`description`）會把那個東西當成表。
- **表是斷掉的連結＝當作沒擺**。
- **工作區擺 `.aos/proc -> 某隻 proc 的夾` 合 proc-a01**；真 kernel 的 `procs_ctl add` 會拒。
- 寫不出「可有可無的成員」；`.meta/index`（查找第 ③ 步）沒做。
- 上面「JSON 寫的介面」第 1～6 點。

第三版手動確認過、這版沒重跑：`x.aif` 與 `x.aif.aif/` 並排時後者悄悄沒查；介面成員名帶換行時印成 `?`；物件是斷掉的連結回 2。

## 測試

```sh
cd proto9/experiments/iface-tree-1204
tests/run.sh static                                                  # 不用 kernel，127 項
systemd-run --user --scope --unit=iface-test-$$ tests/run.sh real    # 起 ../kernel-first-1204 的真 kernel，33 項
```

有一項不過就回非 0。`static` 在系統暫存開夾放測試用的物件與介面、跑完刪掉（「只寫名字找到 `.json`」那幾項把 `aos-fits`、`fits.lua` 抄進暫存夾，配一個只有 `.json` 的 `iface/`）；`real` 借 `../kernel-first-1204/tests/lib.py` 與 `../agent-first-1204/alice`（沒動），要一棵能寫的 cgroup v2。兩批都先拿掉 `AOS_*` 環境變數、不寫 `__pycache__`。家機 12-04 22:5x（Manjaro，Linux 6.18，Lua 5.4.9）兩批全過，跑完不留行程、cgroup、暫存夾。

## 佈局

```
iface-tree-1204/
├── fits.lua          檢查本身（不管寫法）：成員走一遍＋讀最上層的表名
├── aos-fits          指令：物件是路徑；介面是資料夾或 JSON
├── iface/            六個介面，資料夾寫的；kernel-a01.json、kernel-a02.json 是同樣兩個的 JSON 寫法
├── iface.json        四個介面放在一個 JSON 檔裡（用 iface.json#/名字 指）
└── tests/
    ├── run.sh        入口
    ├── static.sh     不用 kernel 的 127 項
    └── real.py       接真 kernel 的 33 項
```
