這是 wave 2 cmd 子線的紀錄：base/cmd 的 test/ 查了與留下的規則、失敗的規則、格時間、證明。

# cmd 子線（decl-wave2-1221）

## 檔

| 規範頁 | test/ | 腳本 | 物件 |
|---|---|---|---|
| main | main.json | cmd-main.sh | aos-cmd |
| req | req.json | cmd-req.sh、cmd-ep.py（閘門、先關、六處之外的假端點；其餘用 base/req 的 fakeep.py） | aos-cmd |
| shell | shell.json | cmd-shell.sh（同時跑 cmd-shell-enter.py、cmd-shell-words.py）、cmdterm.py（pty 函式庫） | aos-cmd |

另有 cmd-lib.sh。`tests-cmd.tsv` 一列 `base/cmd	aos-cmd`。readme.md 加一列 test/，並改掉「Runnable files: none」。

## 查了

- main：write 預設（整個 stdin、覆寫、空、夾／sock／建立型夾裡不存在的名字都 2）、create/touch/mkdir/-p、rm/remove/-r/-f、wstat name=/mode=（名字含 / 為 2）、多路徑（無 metatable 整串傳、有則 2 且不動、
  一行 aos:）、aos mv（同夾 wstat 才擋、argv `a name=b`、跨夾與進夾 remove/create/wstat 任一擋、三個以上逐一查、read/stat 不擋）、exec 的字不解析、PATH 上的 aos-xyz 不是子命令。
- req：六處的次序（sock 本身、meta mapping、X/.sock、X.sock、X/.in/.out、X.in/.out）、o/e 框先印（閘門）、N 為碼、先關線不報錯、超長 sock 路徑、127／126／125 與其句子、call 兩邊都有的整句與引號、只有 req 或 exec、選了不回頭。
- shell（pty 裡打字進 sub-zsh）：進出與退出碼（exit 7、Ctrl-D）、巢狀 aos 一行不再深一層、ZDOTDIR（匯出／未匯出／沒設）、使用者 rc 被讀、暫存夾在 rc 前已刪、history 與設定檔不動、非 tty 為 2、沒 zsh 127、
  zsh 起不來 126、前綴與星號與 %2~、主題重畫後前綴還在、ls/stat 以 cwd 為目標、七字有／無 metatable、使用者的 alias／函式、command ls、builtin exec、req/call、`exec >file` 與 `builtin exec >file`、未知字不轉送、Tab 不送也不跑。

## 留著

- `.in/.out` 打不開得 126：沒人讀的 FIFO 要等 5 秒（實作），chmod 000 被當成沒入口（127）；兩者都不穩或太慢。符號連結的 .in/.out 被拒（ELOOP），規範沒寫。
- 130（Ctrl-C）、Windows、stdin 是終端機、aspect 夾提示；main-detail／help／which／decl 頁不在本線範圍。

## 失敗的規則

沒有找到。

## 時間與證明

- 機器負載 40–48：牆鐘 main 9 s、req 6 s、shell 14–21 s（超過 timeout，故用放寬 timeout 的副本證明）。CPU（user+sys）：main 3.2 s、req 2.9 s、shell 約 8 s（兩支並行，閒時牆鐘約 5 s）；閒時估整格約 11 s，略超 10 s，請領頭安靜時量。
- 通過：aos-cmd（$H/bin/aos）三檔都過（放寬 timeout 的副本）。不過：資料夾、停止的夾、aos-inst（最近的別種）三檔都在探測就失敗。
- fit-test --spec base/cmd 沒跑完：起 fixture 時卡在別線 builder 的 `eca-kernel take claude`（超過 10 分鐘），我結束了自己的那支；改直接跑 aos-decl-check --test。

## 帶隊的處置（opus）

- 驗證副本（負載 35）上 base/cmd 一格 24.5 s，shell.json 在 9.7 s 自己的 timeout 失敗；安靜時估 11 s，超過每格 10 s。
- shell 的四檔（shell.json、cmd-shell.sh、cmd-shell-enter.py、cmd-shell-words.py）與 cmdterm.py 移到 [cmd-shell/](cmd-shell/)，不跑；第 3 波的慢跑（`--slow`）做好後搬回 test/。
- 上面 shell 那列與時間是子線當時的紀錄，留著。
