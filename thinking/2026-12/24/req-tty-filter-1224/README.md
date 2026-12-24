req-tty-filter-1224：關進盒子的 agent 回覆請求，印到終端機時控制字元換成 `?`，不能再動到人的終端機；接管道照舊原樣。經上層 kernel 轉（`kernel procs <id>`，幾層都算）的也擋了。

# req-tty-filter-1224

依據他的原話（12-24 08:50）：「關著的agent回覆請求是印到終端機上？三小？」。起因是 [relay-patches-1224](../relay-patches-1224/README.md) 留下的一點：回覆的位元組是盒子裡的 agent 選的，原樣印出來就能改標題、改鍵盤編碼、叫終端機回話。照 `ls` 的前例做，沒問他。第一個 commit 7344d03be；第二個補上經 kernel 轉的那條路（他 08:53「喔喔，這個確實該修」）。

## 做了什麼

- 答話的那個根關著（看呼叫的人和真的連到的地方，連結、mapping 指進去的也算），而且那一路輸出是終端機：才換。stdout、stderr 各看各的。
- 留：換行、tab、其他合法的 UTF-8（中文、emoji、U+FFFD）。
- 換成 `?`：其他 C0（ESC、CR、BS、BEL、NUL 都算）、DEL、U+0080 到 U+009F（合法 UTF-8 寫法，一個字一個 `?`）、不合法的 UTF-8（一個位元組一個 `?`，單獨的 0x80 到 0x9f 在這）。一個字切成兩次送來，還是一個字。
- CR 也換：它能回到行首，蓋掉前面印的字。代價是用 CRLF 換行的回覆，行尾多一個 `?`。
- 經沒關著的 kernel 轉（`aos req K kernel procs <id> …`，或對 `K/kernel` 說 `procs <id> …`）：呼叫的這邊照字找到 `K/kernel/procs/<id>`，看它關著沒，一層一層往下看；有一層關著就換。放在呼叫這邊，因為只有這邊知道輸出是不是終端機，回覆的格式和 kernel 都不用改，也不用重起。
- 那個夾從這邊看不到（沒這個 id、呼叫的人自己在別的盒子裡）：當作關著，也換。
- 接管道、轉到檔案、其他沒關著的：一個位元組都不變。
- 程式只有一處：`aos_req.print_reply`（字怎麼換在 `aos_plain.py`）。`aos req`、`aos call`、eca 與信箱的附掛程式都走它，原來三份一樣的寫法拿掉了。`aos` 自己說「回覆不完整」那行也過濾，因為裡面的路徑可能是盒子裡取的名字。
- 規範：base/cmd 的 req、help，base/req 的 main；handbook 的 home。

## 怎麼驗

- 新測試 `ns-tty`：`proto9/test/run <home> --only ns-tty`。舊程式 60 過 47 不過，新程式 107 過。
- 相關的：ns-box 227、eca-relay 152、base-fixes 46、mail 22、mail-pointer 24、stub-view 11、p-p9ft-sock 21，都過。fit-test 第一次 299 過 1 不過（`agent ab-agent`：機器忙，一項超過 8 秒的時限），重跑 300 過。
- 真的 kernel、真的盒子：一隻故意搗亂的 proc，和一隻正常的 agent（假模型）。搗亂的在終端機上全變 `?`，管道原樣；正常的那隻，狀態、歷史、中文問答、help 在終端機和管道看到的一樣。
- 第二個 commit：`ns-tty` 加了真的 kernel（一層、兩層、第一層就關著、K 的各種寫法、真的用 `--ns` 起的），只有第一個 commit 時 211 過 29 不過，現在 240 過；上面那幾組在新程式上再跑一次，都過（fit-test 300 過 0 不過）。真的盒子一層、兩層也試過：搗亂的變 `?`，管道原樣；正常 agent 經 `kernel procs` 問中文，兩邊一樣。
- 沒試：真的模型；人在 Windows Terminal 親眼看；整套測試。

## 還會把關著的 agent 的字印上終端機、這次沒擋的

- `kernel exec`、`kernel start` 失敗時，kernel 抄 proc 記錄檔最後幾行；`kernel kill` 一個用 `add` 掛上的 proc 時，也可能抄它的回話。讀程式看到的，沒試。
- `aos read`、`cat`、`aos-mount` 裡看盒子裡的檔：和 `cat` 一樣，原樣。
- `aos` 自己別的訊息裡的路徑（例如說資料夾被搬走那行），名字可能是盒子裡取的。
- `agent mail show` 的信、`aos-top`、eca 的畫面：任務書說不在這條線。
- 沒關著的 agent 轉述關著的 agent 的話。
- 人在同一個盒子裡面叫：照舊原樣。
- 雙向文字的控制字（U+202E 這類）是合法文字，照印：動不了終端機，但能讓一行看起來順序不對。

## 自己選了什麼（沒問他，都能改）

| 點 | 選了什麼 | 誰能改 | 改哪裡 |
|---|---|---|---|
| CR、BS、BEL | 也換成 `?` | 還不能設 | `aos_plain.py` 的 `_PLAIN` |
| 不合法的 UTF-8 | 一個位元組一個 `?` | 還不能設 | 同上 |
| 經 kernel 轉的 | 在呼叫這邊照字判斷；看不到那個夾就當作關著 | 還不能設 | `aos_req.shut_in` |
| `aos help X` | 也過濾；不合法的位元組照舊是 U+FFFD | 還不能設 | `aos_helpobj.py` |
| eca、信箱附掛程式遇到對面關掉管道 | 安靜停寫，跟 `aos req` 一樣（以前是印一串錯誤） | 還不能設 | `aos_req.print_reply` |
