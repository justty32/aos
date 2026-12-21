這檔是 decl-wave2-1221 子線 kernel-a 的紀錄：proc/kernel 的 main、main-detail、exec 三頁 test/ 查了哪些、留了哪些、不合的規則、時間與驗證。

# kernel-a（proc/kernel 的 test/）

← [plan](plan.md)

## 檔

`spec/proc/kernel/test/{main,main-detail,exec}.{json,sh}`、共用 `kernel-lib.sh`、`fit/tree-test-kernel-a.sh`、`tests-kernel-a.tsv`、kernel readme.md 一列。
物件 `ka-kern`：root 底下自起的 kernel；孩子 `dt-$$-…`，trap 用 `rm --kill` 收。X 本身不停。
孩子是 sh 的 `.exec`：記 env，再用 base/req/test/fakeep.py 在相對路徑 .sock 上答 `x 7`（巢狀 sock 路徑會過 107 位元組）。另有 term（TERM 後 1 s 才結束）、quit、idle。added 的對象是自起的假端點。

## 查了

- main：exec（末行 id、1 s、ls、實例資料夾、AOS_PROC_SELF／AOS_KERNEL、無 AOS_MT_BUSY）；procs 退出碼；rm 被拒且點名 rm --kill；kill（空輸出、sock 沒了、先讓它自己結束）；target 立刻結束；add／rm 連結；只有 .exec 不收；各字 stderr 空。
- main-detail：整張表（running、stopped、sleeping、added、無此 id × start、wake、kill、sleep、rm、rm --kill、procs）；procs 127 的說明；start 帶 AOS_KERNEL、失敗仍列且 stopped；added 的 kill 送 ctl stop。
- exec：三旗標任意次序、後者勝、值含 = 與空值；kill 再 start 後 cwd、env 仍在；ls -j 的 cwd、env 名；值不外露；拒非資料夾 cwd、壞名字與重名（跑著、停了、added）、壞 --env。

## 留著

強殺要等 5 s、kernel 殺 kernel（太慢）；wake 失敗（與 start 同路）；--log（kernel-b）；restart、registry、rename；無從觀察的「可加參數」。

## 不合的規則

main.md「add and rm」：stand-in 資料夾（`@real`→T 加 `.sock`）給 `kernel add` 要以真路徑收。實測回 0，但 ls -l 的 target 與連結都是 M 不是 T（lib/proc/kernel/kerncalls.py 約 100–109 行）。沒放進測試。

## 時間與證明

- 負載 27–47（8 核）：腳本自己的 CPU（user＋sys）約 1.3、3.8、2.4 s，aos req 共約 100 次；牆鐘 7／14／10 s。fit 格在負載 35 下 10 s 逾時，所以 timeout_ms 放到 15000。估閒時約 5–6 s，沒量到閒機，請領頭量。
- 過 ka-kern（dev 環境巢狀 kernel，sock 路徑 126 字）；資料夾、已停、bare proc 在探針就不過。加一個故意錯的期望，失敗路徑 X 底下也乾淨。
- fit-test 兩次：先因 sock 路徑過長失敗（改相對 .sock），後因負載逾時，沒有乾淨的一格綠；請領頭在閒時跑。
