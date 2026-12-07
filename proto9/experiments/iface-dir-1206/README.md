用資料夾寫 aos 介面的示範組（v0.1 規則 4、5）：5 塊介面夾，用 `proto9/py/iface-check` 跟 iface-modules-1205 的可執行介面檔對同一批東西量，答案並排比。

# 資料夾寫的介面（12-06，線 v01-dirdemo-1206）

**結論：資料夾也能當介面，`iface-check 介面夾 物件` 就量得出來。`./run.sh` 77 項全照預期（`out.txt`，約 7 秒；12-06 下午照使用者中午版 v0.1 規則 4 改過 `agent-src-layout`，見「已知的洞」第 3 條）。同一個物件用資料夾寫的介面和 iface-modules-1205 的介面檔量，有 4 處答案不同，都是故意擺的、原因都在「佈局只說得出『在不在、是檔還是夾』，而且說不出要有叫 `.exec`／`.iface` 的成員」（見下面「對不上的四處」）。** 介面夾裡的可執行檔會被真的執行；怕的話加 `--run=no`，只比佈局。

**12-07 照 aos 呼叫格式 v0.0.8 改（[spec/iface.md](../../spec/iface.md) §13）**：入口搬出 `.aos/`——`agent-src-demo/.iface`、`kernel-demo/procs/.iface`、`demo/prog/.exec`；`agent-src-layout/.aos/`（當時用來說「物件要有 `.aos` 夾」，`.exec` 住在裡面）跟著拿掉；物件 `S` 的入口改成 `S/.exec`。`iface-check` 改讀 stdout（第一行 `ok` 才算合），所以 `demo/prog`、`demo/kernel-like` 這兩個被執行就印一行的假程式，當介面時現在是「不合」（iface.md §3 第 2 條說的代價）；介面那格是檢查器時不比檔夾（§4.5 第 2 條），`Kexecdir` 兩邊都判合了；`schema-check` 判不了改印 `error: …`，`nothing-here` 量 1205 介面檔變成 2。`run.sh` 照舊 77 項全照預期，對不上的仍是 4 處（換了一處，見下表）。

依據：`proto9/spec/iface.md` §1（使用者 12-06 親手寫的 v0.1）規則 4、5，與 §4.4、§4.5；fable 12-06 報告第 4.3 節的樣子、第 5 節第 4 刀（`proto8/thinking/2026-12/06/照v0.1重想-1206.md`）。`.aos`、`.aos/.meta` 這些名字使用者之後還要定規範，這裡只照 v0.1 原文用入口名字，沒有另外發明名字（12-07 起是 `.iface`、`.exec`，不在 `.aos/` 裡）。

## 三種寫法

| 寫法 | 怎麼量 | 這裡的例子 |
|---|---|---|
| 純佈局（規則 5） | 介面夾有的，物件也要有；只比在不在、是檔還是夾 | `proc-demo/` |
| 佈局＋可執行的葉子（規則 5 再逐點跑規則 1） | 先比佈局；再把每個葉子當檢查程式：`介面夾/x 物件/x` | `proc-test/`、`agent-src-layout/`、`kernel-demo/` 的 `exec`、`procs_ctl` |
| 帶入口（規則 4） | 只跑入口：`介面夾/.iface 物件`，夾裡別的都不算 | `agent-src-demo/`（入口連到 1205 的介面檔）、`kernel-demo/procs/`（子資料夾帶入口） |

葉子都是 1205 那種兩行的介面檔：第一行 `#!` 指向 `schema-check`、第二行一份 JSON，例如 `{".aos": {"mode": "aaaxaaaaaa"}}`＝要能執行。佈局本身不看權限，所以「要能執行」得靠這種葉子說。

## 五塊長怎樣

```
iface/
├── proc-demo/                 純佈局
│   └── .aos/proc/             ← 物件要有 .aos/proc，而且是資料夾（介面夾的 .aos 是普通資料夾，12-06 晚）
├── proc-test/                 佈局＋葉子
│   ├── .aos/proc/
│   ├── ctl                    ← 葉子：#! schema-check，要能執行
│   └── state                  ← 葉子：#! schema-check，要能讀
├── kernel-demo/               佈局＋葉子＋帶入口的子資料夾
│   ├── exec                   ← 葉子：要能執行
│   ├── procs_ctl              ← 葉子：要能執行
│   └── procs/.iface           ← 入口：#! schema-check，「每個成員都合 proc-demo」（$ref 1205 的 proc-demo）
├── agent-src-demo/            只有入口
│   └── .iface -> ../../../iface-modules-1205/iface/agent-src-demo
└── agent-src-layout/          agent-src-demo 的純佈局寫法（說不出的要求比較多，見下）
    ├── llm                    ← 葉子：要能執行
    └── tools/                 ← 要是資料夾（物件要有 .exec 這件事說不出來）
demo/
├── prog/.exec                 假的「資料夾程式」：被執行就印一行 started（12-07 起當介面＝不合：stdout 不是 ok）
└── kernel-like/exec           假的 kernel exec：被執行就印一行 started a proc
```

空資料夾 git 不收，所以 `.aos/proc/`、`tools/` 裡各放一份 `.aosm`；`.aosm` 不算佈局（[spec/iface.md](../../spec/iface.md) §4.6），對物件沒有要求。（12-06 晚以前是疊兩次 `.aos/.aos/…` 加 `.aos/README` 佔位；使用者裁定介面夾裡的 `.aos` 當普通資料夾、疊兩次退場之後，線 aosmi-impl-1206 搬了一層，`.aos/README` 會變成要求，所以換成 `.aosm`。）

## 怎麼跑

```sh
cd proto9/experiments/iface-dir-1206
./run.sh > out.txt 2>&1          # 77 項；暫存在 ~/.aos/scratch/v01-dirdemo-1206/，跑完刪掉；開頭 unset 所有 AOS_*
```

自己量一個（要先有 `AOS_HOME`，介面檔第一行才找得到 `schema-check`；測試用的暫存 AOS_HOME 這樣做）：

```sh
. ../../py/tests/aos-home.sh "$(mktemp -d)"   # 做一個暫存 AOS_HOME，export AOS_HOME
../../py/iface-check iface/agent-src-demo ../../py/alice; echo $?        # 0
../../py/iface-check iface/proc-demo ../../py/alice; echo $?             # 1：py/alice/.aos/proc: missing
../../py/iface-check --run=no demo/kernel-like iface/kernel-demo; echo $?   # 0，只比佈局，exec 沒被執行
```

`run.sh` 四節：1. 自己擺的物件（多數是故意做壞的），每個用兩種介面各量一次；2. 真的東西：`proto9/py` 的 root kernel 與它起的 `sleep`、alice、kernel-first-1204 的 good-proc，還有 `py/alice` 原始碼夾；3. 介面夾寫錯（入口不能執行、佈局裡有斷掉的連結）回 2；4. 介面夾裡的可執行檔會被執行、`--run=no`。最後列兩種介面答案不同的地方。

## 介面夾裡的可執行檔會被執行

- `iface-check demo/prog 物件`：`prog` 有入口 `.exec`，規則 4 就執行它（印 `prog: started, argument: 物件`；12-07 起答案看 stdout，這行不是 `ok`，所以算不合，回 1）。拿 agent 原始碼夾當介面，就等於帶著物件路徑起一隻 agent。加 `--run=no`：A 本身就得執行才判得了，回 2。
- `iface-check demo/kernel-like 物件`：規則 5 把 `kernel-like/exec` 當檢查程式跑（印 `started a proc`；12-07 起同上，回 1）。拿真的 kernel 夾當介面，它的 `exec` 就會真的起東西。加 `--run=no`：跳過、stderr 印一行、只比佈局，回 0。
- `run.sh` 第 4 節最後一項：拿活著的 root kernel R 當介面量它自己，加 `--run=no`，跳過 4 個節點，R/procs 前後一樣，沒起任何東西。（12-06 下午以前是 5 個：kernel 的 `.sock` 是 socket，以前在 `--run=no` 下也算「跳過」；線 base-check-1206 改成「規則 3 用不上、算過」，因為它本來就不用執行或寫入。答案、項數不變。同一次改版裡沒 x 的可讀葉子改成只是描述，這組的葉子都有 x，量的結果沒變。）

## 對不上的四處（都是故意擺的）

| 物件 | 資料夾介面 | 1205 介面檔 | 為什麼 |
|---|---|---|---|
| `nothing-here`（物件不在）（12-07 起） | 1（`missing`） | 2（`error: schema-check: …: No such file or directory`） | schema-check 打不開物件回 2（iface.md §11 第 3 條），12-07 起原因印在 stdout 第一行 `error: …`，`iface-check` 照讀成「判不了」；12-06 時原因在 stderr，讀成「不合（exit 2）」。資料夾寫法照規則 5「A 有的 B 也必須有」答不合。 |
| `Snox`（`.exec` 不能執行）、`Snoexec`（沒有 `.exec`） | 0（`agent-src-layout`） | 1（`.exec` 不能執行／`missing`） | 佈局說不出權限，也說不出「要有一個叫 `.exec` 的成員」（「已知的洞」第 3 條；介面夾頂層放 `.exec` 就成了入口）。這件事交給 `agent-src-demo/` 的入口查：它照 1205 的介面檔要 `.exec` 是能執行的檔，`Snox`、`Snoexec` 量 `agent-src-demo` 都是 1。 |
| `Snoprompts`（沒有 `prompts`） | 0（`agent-src-layout`） | 1（`prompts: missing`） | `agent-src-demo` 要 `prompts` 在、檔或夾都行；佈局寫不出「檔或夾都行」，所以 `agent-src-layout` 乾脆沒放 `prompts`，少了這條要求。要完整就得用入口（`agent-src-demo/` 就是這樣做）。 |

其餘 31 組兩邊一樣。（12-06 原本的 `Kexecdir`〔`exec` 是一個有 x 的資料夾〕12-07 起兩邊都是 0：介面那格 `exec` 是檢查器，不比檔夾，交給它判，iface.md §4.5 第 2 條。）不合的時候印的原因不全一樣：資料夾寫法逐點量，原因行多一行「哪個葉子說不合」；佈局沒過時，就不再跑葉子與入口（所以 `Kmin` 印的是佈局的 `procs: missing`、`procs_ctl: missing`，`procs/` 的入口沒跑）。

## 已知的洞

1. ~~帶入口的子資料夾，佈局不查它在不在。~~ 已補（12-06，線 v01-subentry-1206）：照 v0.1 規則 5「A 有的 B 也必須有」，帶入口的子資料夾本身仍要在物件那邊、是資料夾，佈局階段就比；比過了才只跑入口、不往裡走。所以 `Kmin` 現在多印一行 `procs: missing`，答案（1）不變。
2. 佈局說不出「檔或夾都行」，也說不出權限；這兩樣只能靠葉子（`#!` schema-check）或入口。上面 `Snoprompts`、`Snox` 兩處對不上就是這個。（12-07 起那一格是檢查器時檔夾交給它判，所以 `Kexecdir` 不再對不上。）
3. **佈局說不出「物件要有一個叫 `.exec` 或 `.iface` 的成員」。** 使用者中午版 v0.1 規則 4 讓資料夾裡的 `.exec`、`.iface` 也算入口，所以介面夾裡任何一層放了這兩個名字，那一層就變成「帶入口的子資料夾」，不再是「物件也要有這個成員」。原本 `agent-src-layout/.aos/.aos/.exec`（當時的疊兩次寫法）想說「物件要有 `.aos/.exec`」，改版後卻變成拿 `物件/.aos` 去跑它，5 項量錯（線 v01-sync-1206 記下）。12-06 下午（線 v01-dirfix-1206）把那個檔拿掉，`agent-src-layout` 只留純佈局說得出的：物件要有 `.aos` 夾、`llm`（能執行）、`tools/` 夾；「要有能執行的 `.aos/.exec`」改由 `agent-src-demo/` 的入口查。12-07 入口搬出 `.aos/` 之後物件要的是 `.exec`，`agent-src-layout/.aos/` 也拿掉了，佈局版只剩 `llm`、`tools/`。`run.sh` 用 `Snox`、`Snoexec` 把這個洞擺出來：佈局版判合、入口版判不合。12-06 晚使用者定了：加 i 只給 `.aosm`（`.aosmi`），`.ifacei`／`.execi` 不內建，這種要求以後用 `.aosm` 的設定講（[spec/iface.md](../../spec/iface.md) §4.7）；在那之前只能用入口。
4. 空資料夾要靠 `.aos/README` 這種佔位檔才進得了 git；它的名字是我隨手取的，`.aos` 底下該放什麼等使用者定規範。
5. 名字不固定的「每個成員都要合某介面」佈局寫不出來，只能用入口；這裡的入口借 1205 的 `proc-demo`（JSON `$ref`），不是借資料夾版的 `proc-demo/`（`$ref` 不能指資料夾）。
6. 葉子介面檔第二行是 JSON，放不下「第一行一句話」，用 `description` 代替（跟 1205 一樣）。
7. 入口用連結（`agent-src-demo/.iface`）時，被連到的檔裡相對路徑的 `$override`／`$ref` 從真檔所在的夾算（另外量過：連到 1205 的 `agent-demo`，它的 `$override` 照樣解得開），所以連過去不用改檔。
